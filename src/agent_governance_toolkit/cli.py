"""Read-only, synthetic-first manifest validation and advisory reconciliation."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import os
import stat

from . import __version__
from .core import validate,evaluate,plan,report,audit_decision
from .snapshot import assemble


def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key]=value
    return out


def _read(path):
    path=Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("manifest must be a regular file")
    flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0)
    with os.fdopen(os.open(path,flags),"rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("manifest must be a regular file")
        raw=f.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("manifest too large")
    return json.loads(raw,object_pairs_hook=_unique)


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid command arguments; use --help.\n")


def main(argv=None):
    p=_SafeParser(description=__doc__)
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="mode",required=True)
    sub.add_parser("demo")
    v=sub.add_parser("validate");v.add_argument("manifest")
    e=sub.add_parser("evaluate");e.add_argument("manifest");e.add_argument("--agent",required=True);e.add_argument("--tool",required=True)
    r=sub.add_parser("report");r.add_argument("declared");r.add_argument("--observed");r.add_argument("--observed-at");r.add_argument("--now")
    s=sub.add_parser("plan");s.add_argument("declared");s.add_argument("observed");s.add_argument("--observed-at",required=True);s.add_argument("--now")
    s.add_argument("--include-identifiers",action="store_true",help="explicit detailed local plan output")
    combine=sub.add_parser("assemble", help="Assemble explicitly supplied inventory fragments")
    combine.add_argument("--input", action="append", required=True)
    combine.add_argument("--include-identifiers", action="store_true", help="explicit local full manifest output")
    args=p.parse_args(argv)
    try:
        if args.mode=="demo":
            demo={"schema_version":1,"agents":[{"id":"sample-agent","owner":"sample-owner","role":"operator","runtime":"local","enabled":True}],"tools":[{"id":"sample-tool","capability":"read","approval_required":True}],"rules":[{"agent_id":"sample-agent","tool_id":"sample-tool","effect":"allow","approval_required":False}]}
            output={"decision":asdict(evaluate(demo,"sample-agent","sample-tool")),"report":report(demo)}
        elif args.mode=="validate":
            issues=validate(_read(args.manifest))
            print(json.dumps({"valid":not issues,"issues":[asdict(i) for i in issues]},indent=2))
            return 1 if issues else 0
        elif args.mode=="assemble":
            if not 1 <= len(args.input) <= 16:
                raise ValueError("invalid fragment count")
            merged = assemble([_read(path) for path in args.input])
            output = merged if args.include_identifiers else report(merged)
        elif args.mode=="evaluate":
            output=audit_decision(evaluate(_read(args.manifest),args.agent,args.tool))
        else:
            declared=_read(args.declared)
            observed=_read(args.observed) if args.observed else None
            if args.mode=="plan":
                now=args.now if args.now is not None else datetime.now(timezone.utc).isoformat()
                result=plan(declared,observed,observed_at=args.observed_at,now=now)
                output=asdict(result) if args.include_identifiers else report(declared,observed,observed_at=args.observed_at,now=now)
            else:
                output=report(declared,observed,observed_at=args.observed_at,now=args.now)
        print(json.dumps(output,indent=2,sort_keys=True))
        return 0
    except (ValueError,OSError,RecursionError):
        print("Invalid input or stale evidence; no raw manifest logged.",file=sys.stderr)
        return 2
