import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agent_governance_toolkit.cli import main
from agent_governance_toolkit.core import evaluate, validate
from agent_governance_toolkit.snapshot import assemble


def fragments():
    return [
        {"schema_version":1, "agents":[{"id":"sample-agent","owner":"sample-owner","role":"operator","runtime":"local","enabled":True}], "tools":[], "rules":[]},
        {"schema_version":1, "agents":[], "tools":[{"id":"sample-tool","capability":"read","approval_required":True}],
         "rules":[{"agent_id":"sample-agent","tool_id":"sample-tool","effect":"allow","approval_required":False}]}
    ]


class SnapshotTests(unittest.TestCase):
    def test_references_across_fragments_and_stable_order(self):
        parts=fragments()
        merged=assemble(parts)
        self.assertEqual(merged,assemble(parts[::-1]))
        self.assertEqual(validate(merged),())
        self.assertEqual(evaluate(merged,"sample-agent","sample-tool").status,"review")
        self.assertEqual(evaluate(merged,"sample-agent","unknown").status,"deny")

    def test_duplicate_identity_fails_even_if_identical(self):
        parts=fragments()
        with self.assertRaises(ValueError):
            assemble(parts+[parts[0]])

    def test_unknown_reference_extra_fields_and_bad_version(self):
        parts=fragments()
        with self.assertRaises(ValueError):
            assemble(parts[1:])
        for key,value in (("schema_version",True),("secret","fixture")):
            data=fragments()
            data[0][key]=value
            with self.assertRaises(ValueError):
                assemble(data)

    def test_duplicate_rule_and_no_grant_from_assembly(self):
        data=fragments()
        data[1]["rules"]=data[1]["rules"]*2
        with self.assertRaises(ValueError):
            assemble(data)
        data=fragments()
        data[1]["rules"]=[]
        self.assertEqual(evaluate(assemble(data),"sample-agent","sample-tool").status,"deny")

    def test_default_aggregate_and_explicit_export(self):
        with TemporaryDirectory() as d:
            paths=[]
            for i,part in enumerate(fragments()):
                p=Path(d)/f"fixture-{i}.json"
                p.write_text(json.dumps(part))
                paths.extend(["--input",str(p)])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["assemble",*paths]),0)
                self.assertNotIn("sample-agent",out.getvalue())
                self.assertNotIn("sample-owner",out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["assemble",*paths,"--include-identifiers"]),0)
                self.assertEqual(json.loads(out.getvalue()),assemble(fragments()))

    def test_fragment_count_bound(self):
        with self.assertRaises(ValueError):
            assemble([])
        with self.assertRaises(ValueError):
            assemble(fragments()*9)
