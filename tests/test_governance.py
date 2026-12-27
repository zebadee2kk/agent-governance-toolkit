from copy import deepcopy
from dataclasses import replace
import json
import unittest
from agent_governance_toolkit.core import validate,evaluate,manifest_digest,plan,verify_plan,report

NOW="2026-01-01T12:00:00Z"
OBS="2026-01-01T11:00:00Z"

def manifest():
    return {"schema_version":1,"agents":[{"id":"synthetic-agent","owner":"synthetic-owner","role":"reviewer","runtime":"sandbox","enabled":True}],"tools":[{"id":"synthetic-tool","capability":"read","approval_required":False}],"rules":[]}

def allow(m,approval=False):
    m["rules"].append({"agent_id":"synthetic-agent","tool_id":"synthetic-tool","effect":"allow","approval_required":approval})
    return m


class GovernanceTests(unittest.TestCase):
    def test_valid_and_default_deny(self):
        m=manifest()
        self.assertEqual(validate(m),())
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").reason,"default_deny")

    def test_explicit_allow_and_deny_precedence(self):
        m=allow(manifest())
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").status,"allow")
        m["rules"].append({"agent_id":"synthetic-agent","tool_id":"synthetic-tool","effect":"deny","approval_required":False})
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").reason,"explicit_deny")

    def test_requires_review(self):
        m=allow(manifest(),True)
        d=evaluate(m,"synthetic-agent","synthetic-tool")
        self.assertEqual(d.status,"review")
        self.assertTrue(d.requires_human_approval)
        m=allow(manifest());m["tools"][0]["approval_required"]=True
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").status,"review")

    def test_disabled_unknown_and_invalid_denied(self):
        m=allow(manifest());m["agents"][0]["enabled"]=False
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").reason,"agent_disabled")
        self.assertEqual(evaluate(manifest(),"unknown","synthetic-tool").reason,"unknown_reference")
        m["agents"][0]["owner"]=None
        self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").reason,"invalid_manifest")

    def test_malformed_types_never_crash(self):
        for m in (None,[],{"schema_version":True},manifest()|{"schema_version":True},manifest()|{"agents":None},manifest()|{"rules":[[]]},manifest()|{"tools":[{"id":[],"capability":{},"approval_required":None}]},manifest()|{"rules":[{"agent_id":[],"tool_id":{},"effect":[],"approval_required":False}]}):
            with self.subTest(m=m):
                self.assertTrue(validate(m))
                self.assertEqual(evaluate(m,"synthetic-agent","synthetic-tool").status,"deny")

    def test_unknown_fields_no_echo(self):
        m=manifest();m["agents"][0]["secret_value"]="SYNTHETIC_UNTRUSTED_SECRET"
        problems=validate(m)
        self.assertTrue(problems)
        self.assertNotIn("SYNTHETIC_UNTRUSTED_SECRET",str(problems))
        self.assertNotIn("SYNTHETIC_UNTRUSTED_SECRET",json.dumps(report(m)))

    def test_duplicate_id(self):
        m=manifest();m["agents"].append(m["agents"][0].copy())
        self.assertIn("duplicate_id",{i.code for i in validate(m)})

    def test_invalid_reference(self):
        m=allow(manifest());m["rules"][0]["tool_id"]="unknown"
        self.assertIn("unknown_reference",{i.code for i in validate(m)})

    def test_digest_stable_for_reordered_records(self):
        m=manifest();m["agents"].append({"id":"second","owner":"owner","role":"reviewer","runtime":"sandbox","enabled":False})
        other=deepcopy(m);other["agents"].reverse()
        self.assertEqual(manifest_digest(m),manifest_digest(other))

    def test_no_drift(self):
        m=manifest();p=plan(m,deepcopy(m),observed_at=OBS,now=NOW)
        self.assertEqual(p.changes,())
        self.assertTrue(verify_plan(p,m,deepcopy(m),now=NOW))

    def test_diff_and_binding(self):
        declared=allow(manifest());observed=manifest();observed["agents"][0]["enabled"]=False
        p=plan(declared,observed,observed_at=OBS,now=NOW)
        self.assertEqual([(x.section,x.action) for x in p.changes],[("agents","different"),("rules","missing")])
        self.assertTrue(verify_plan(p,declared,observed,now=NOW))
        self.assertFalse(verify_plan(replace(p,binding="tampered"),declared,observed,now=NOW))
        observed["agents"][0]["enabled"]=True
        self.assertFalse(verify_plan(p,declared,observed,now=NOW))

    def test_plan_refuses_ambiguous_manifests(self):
        ambiguous=manifest();ambiguous["agents"].append(ambiguous["agents"][0]|{"enabled":False})
        for declared,observed in ((ambiguous,manifest()),(manifest(),ambiguous)):
            with self.subTest(declared=declared is ambiguous),self.assertRaises(ValueError):
                plan(declared,observed,observed_at=OBS,now=NOW)

    def test_binding_covers_manifest_content_as_well_as_changes(self):
        first=manifest();second=manifest();second["agents"][0]["owner"]="another-owner"
        a,b=(plan(m,deepcopy(m),observed_at=OBS,now=NOW) for m in (first,second))
        self.assertEqual(a.changes,b.changes)
        self.assertNotEqual(a.binding,b.binding)

    def test_plan_and_report_do_not_change_their_inputs(self):
        declared=allow(manifest());declared["agents"].insert(0,declared["agents"][0]|{"id":"z-agent"})
        observed=manifest()
        before=deepcopy((declared,observed))
        candidate=plan(declared,observed,observed_at=OBS,now=NOW)
        verify_plan(candidate,declared,observed,now=NOW)
        report(declared,observed,observed_at=OBS,now=NOW)
        self.assertEqual((declared,observed),before)

    def test_stale_or_future_observation(self):
        for ts in ("2025-12-20T12:00:00Z","2026-01-02T12:00:00Z","2026-01-01"):
            with self.subTest(ts=ts),self.assertRaises(ValueError):
                plan(manifest(),manifest(),observed_at=ts,now=NOW)

    def test_report_coverage_not_runtime_verification(self):
        m=manifest()
        self.assertEqual(report(m)["coverage"],"unknown")
        self.assertEqual(report(m,m,observed_at=OBS,now=NOW)["coverage"],"snapshot_only_not_runtime_verified")
        self.assertNotIn("synthetic-agent",json.dumps(report(m,m,observed_at=OBS,now=NOW)))
        self.assertEqual(report(m,m,observed_at="2024-01-01T00:00:00Z",now=NOW)["state"],"stale_or_invalid_observation")

    def test_invalid_observed(self):
        self.assertEqual(report(manifest(),{},observed_at=OBS,now=NOW)["state"],"invalid_observed")

    def test_advisory_event_is_safe_even_for_invalid_decision(self):
        from agent_governance_toolkit.core import audit_decision,Decision
        result=audit_decision(evaluate(allow(manifest(),True),"synthetic-agent","synthetic-tool"))
        self.assertEqual(result["status"],"review")
        self.assertNotIn("synthetic",json.dumps(result))
        result=audit_decision(Decision("SYNTHETIC_BAD","SYNTHETIC_BAD",False))
        self.assertEqual(result["reason"],"invalid_decision")
        self.assertNotIn("SYNTHETIC",json.dumps(result))
        self.assertEqual(audit_decision(None)["status"],"deny")

    def test_extreme_timestamp_does_not_crash_report(self):
        self.assertEqual(report(manifest(),manifest(),observed_at="0001-01-01T00:00:00+23:00",now=NOW)["state"],"stale_or_invalid_observation")


    def test_freshness_policy_bound_to_plan(self):
        m=manifest()
        p=plan(m,m,observed_at=OBS,now=OBS,max_age_seconds=1)
        self.assertTrue(verify_plan(p,m,m,now=OBS))
        self.assertFalse(verify_plan(p,m,m,now=NOW))
        self.assertFalse(verify_plan(p,m,m,now=OBS,max_age_seconds=86400))
        self.assertFalse(verify_plan(replace(p,max_age_seconds=86400),m,m,now=OBS))

    def test_cli_bad_arguments_do_not_echo_marker(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from agent_governance_toolkit.cli import main
        sink=StringIO()
        with redirect_stderr(sink), self.assertRaises(SystemExit):
            main(["demo","--SYNTHETIC_PRIVATE_MARKER"])
        self.assertNotIn("SYNTHETIC_PRIVATE_MARKER",sink.getvalue())

    def test_cli_regular_file_only(self):
        from tempfile import TemporaryDirectory
        from agent_governance_toolkit.cli import _read
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):_read(temp)
