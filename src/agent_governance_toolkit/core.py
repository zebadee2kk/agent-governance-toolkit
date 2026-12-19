"""Agent manifest validation, advisory policy, and read-only reconciliation.

This library evaluates declared data; it is not a runtime authorization engine,
remote inspector, credential store, or deployment executor.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import hashlib
import json
import re

_ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")
_FIELDS={
    "agents": {"id","owner","role","runtime","enabled"},
    "tools": {"id","capability","approval_required"},
    "rules": {"agent_id","tool_id","effect","approval_required"},
}


@dataclass(frozen=True)
class Issue:
    code: str
    section: str
    index: int | None = None


def _ident(value):
    return isinstance(value,str) and bool(_ID.fullmatch(value))


def validate(manifest) -> tuple[Issue,...]:
    """Return deterministic safe error codes, never raw values or identifiers."""
    problems=[]
    if not isinstance(manifest,dict):
        return (Issue("invalid_manifest","root"),)
    if set(manifest)!={"schema_version",*_FIELDS}:
        problems.append(Issue("invalid_root_fields","root"))
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version")!=1:
        problems.append(Issue("unsupported_schema","root"))
    identifiers={"agents":set(),"tools":set()}
    rules=set()
    for section,required in _FIELDS.items():
        entries=manifest.get(section)
        if not isinstance(entries,list) or len(entries)>10_000:
            problems.append(Issue("invalid_collection",section))
            continue
        for index,record in enumerate(entries):
            if not isinstance(record,dict) or set(record)!=required:
                problems.append(Issue("invalid_record_fields",section,index))
                continue
            if section=="agents":
                if not all(_ident(record[k]) for k in ("id","owner","role","runtime")) or type(record["enabled"]) is not bool:
                    problems.append(Issue("invalid_agent",section,index))
                    continue
                if record["id"] in identifiers[section]:
                    problems.append(Issue("duplicate_id",section,index))
                identifiers[section].add(record["id"])
            elif section=="tools":
                if not _ident(record["id"]) or not _ident(record["capability"]) or type(record["approval_required"]) is not bool:
                    problems.append(Issue("invalid_tool",section,index))
                    continue
                if record["id"] in identifiers[section]:
                    problems.append(Issue("duplicate_id",section,index))
                identifiers[section].add(record["id"])
            else:
                a,t,e=record["agent_id"],record["tool_id"],record["effect"]
                if not _ident(a) or not _ident(t) or not isinstance(e,str) or e not in {"allow","deny"} or type(record["approval_required"]) is not bool:
                    problems.append(Issue("invalid_rule",section,index))
                    continue
                if a not in identifiers["agents"] or t not in identifiers["tools"]:
                    problems.append(Issue("unknown_reference",section,index))
                key=(a,t,e)
                if key in rules:
                    problems.append(Issue("duplicate_rule",section,index))
                rules.add(key)
    return tuple(problems)


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    requires_human_approval: bool


def evaluate(manifest,agent_id:str,tool_id:str) -> Decision:
    """Advisory decision only; external enforcement and real approval remain separate."""
    if validate(manifest):
        return Decision("deny","invalid_manifest",False)
    if not _ident(agent_id) or not _ident(tool_id):
        return Decision("deny","invalid_reference",False)
    agents={x["id"]:x for x in manifest["agents"]}
    tools={x["id"]:x for x in manifest["tools"]}
    if agent_id not in agents or tool_id not in tools:
        return Decision("deny","unknown_reference",False)
    if not agents[agent_id]["enabled"]:
        return Decision("deny","agent_disabled",False)
    rules=[x for x in manifest["rules"] if x["agent_id"]==agent_id and x["tool_id"]==tool_id]
    if any(x["effect"]=="deny" for x in rules):
        return Decision("deny","explicit_deny",False)
    allows=[x for x in rules if x["effect"]=="allow"]
    if not allows:
        return Decision("deny","default_deny",False)
    if tools[tool_id]["approval_required"] or any(x["approval_required"] for x in allows):
        return Decision("review","approval_required",True)
    return Decision("allow","explicit_allow",False)


def audit_decision(decision:Decision):
    """Emit a fixed-schema advisory observation; no identities or evidence values."""
    reasons={"invalid_manifest","invalid_reference","unknown_reference","agent_disabled","explicit_deny","default_deny","approval_required","explicit_allow"}
    status=decision.status if isinstance(decision,Decision) and isinstance(decision.status,str) else None
    reason=decision.reason if isinstance(decision,Decision) and isinstance(decision.reason,str) else None
    if (status, reason) not in {( "deny", r) for r in reasons-{"approval_required","explicit_allow"}} | {("review","approval_required"),("allow","explicit_allow")} or type(decision.requires_human_approval) is not bool or decision.requires_human_approval!=(status=="review"):
        return {"schema_version":1,"event":"advisory_decision","status":"deny","reason":"invalid_decision","requires_human_approval":False}
    return {"schema_version":1,"event":"advisory_decision","status":status,"reason":reason,"requires_human_approval":decision.requires_human_approval}


def _canonical(manifest):
    """Canonicalize semantic sets; reject invalid input before hashing."""
    if validate(manifest):
        raise ValueError("invalid manifest")
    return {"schema_version":1,"agents":sorted(manifest["agents"],key=lambda x:x["id"]),
            "tools":sorted(manifest["tools"],key=lambda x:x["id"]),
            "rules":sorted(manifest["rules"],key=lambda x:(x["agent_id"],x["tool_id"],x["effect"]))}


def _sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("utf-8")).hexdigest()


def manifest_digest(manifest):
    return _sha(_canonical(manifest))


def _timestamp(value):
    if not isinstance(value,str) or len(value)>40:
        raise ValueError("invalid snapshot timestamp")
    if re.search(r"[.,]\d{7,}", value):
        raise ValueError("timestamp precision exceeds microseconds")
    try:
        stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError:
        raise ValueError("invalid snapshot timestamp") from None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timezone-aware timestamp required")
    try:
        return stamp.astimezone(timezone.utc)
    except (OverflowError, ValueError):
        raise ValueError("timestamp outside supported UTC range") from None


@dataclass(frozen=True)
class Change:
    section: str
    identity: tuple[str,...]
    action: str
    fields: tuple[str,...]


@dataclass(frozen=True)
class Plan:
    declared_digest: str
    observed_digest: str
    observed_at: str
    max_age_seconds: int
    changes: tuple[Change,...]
    binding: str


def _row_key(section,row):
    return (row["id"],) if section!="rules" else (row["agent_id"],row["tool_id"],row["effect"])


def _binding(declared,observed,stamp,changes,max_age_seconds):
    return _sha({"declared":declared,"observed":observed,"observed_at":stamp,"max_age_seconds":max_age_seconds,"changes":[asdict(c) for c in changes]})


def plan(declared,observed,*,observed_at:str,now:str|None=None,max_age_seconds:int=86400) -> Plan:
    """Produce only a proposed plan; bound it to exact manifests and recorded freshness."""
    if type(max_age_seconds) is not int or not 1<=max_age_seconds<=30*86400:
        raise ValueError("invalid snapshot age policy")
    stamp=_timestamp(observed_at)
    current=_timestamp(now) if now is not None else datetime.now(timezone.utc)
    age=(current-stamp).total_seconds()
    if age<0 or age>max_age_seconds:
        raise ValueError("stale or future observation")
    d=_canonical(declared);o=_canonical(observed)
    changes=[]
    for section in _FIELDS:
        lhs={_row_key(section,row):row for row in d[section]}
        rhs={_row_key(section,row):row for row in o[section]}
        for key in sorted(lhs.keys()|rhs.keys()):
            if key not in rhs:
                changes.append(Change(section,key,"missing",()))
            elif key not in lhs:
                changes.append(Change(section,key,"unexpected",()))
            else:
                fields=tuple(sorted(k for k in lhs[key] if lhs[key][k]!=rhs[key][k]))
                if fields:
                    changes.append(Change(section,key,"different",fields))
    a,b,s=_sha(d),_sha(o),stamp.isoformat()
    return Plan(a,b,s,max_age_seconds,tuple(changes),_binding(a,b,s,changes,max_age_seconds))


def verify_plan(candidate:Plan,declared,observed,*,now:str|None=None,max_age_seconds:int|None=None) -> bool:
    """Recompute instead of trusting an old plan; never performs a change."""
    if not isinstance(candidate,Plan):
        return False
    try:
        if max_age_seconds is not None and max_age_seconds != candidate.max_age_seconds:
            return False
        fresh=plan(declared,observed,observed_at=candidate.observed_at,now=now,max_age_seconds=candidate.max_age_seconds)
        return fresh==candidate
    except ValueError:
        return False


def report(declared,observed=None,*,observed_at:str|None=None,now:str|None=None):
    """Report aggregate validation and coverage; no user-supplied IDs or raw manifests."""
    errors=validate(declared)
    if errors:
        return {"schema_version":1,"state":"invalid_declared","issue_codes":sorted({x.code for x in errors}),"coverage":"unknown"}
    if observed is None or observed_at is None:
        return {"schema_version":1,"state":"incomplete_evidence","coverage":"unknown",
                "declared_counts":{s:len(declared[s]) for s in _FIELDS}}
    if validate(observed):
        return {"schema_version":1,"state":"invalid_observed","coverage":"unknown"}
    try:
        result=plan(declared,observed,observed_at=observed_at,now=now)
    except ValueError:
        return {"schema_version":1,"state":"stale_or_invalid_observation","coverage":"unknown"}
    counts={s:{"missing":0,"unexpected":0,"different":0} for s in _FIELDS}
    for change in result.changes:
        counts[change.section][change.action]+=1
    return {"schema_version":1,"state":"drift_present" if result.changes else "declared_matches_observed",
            "coverage":"snapshot_only_not_runtime_verified","declared_counts":{s:len(declared[s]) for s in _FIELDS},
            "observed_counts":{s:len(observed[s]) for s in _FIELDS},"changes":counts}
