import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents" / "skills" / "b2b-sales-outreach-agent"
SCRIPT = SKILL / "scripts" / "outreach.py"
SPEC = importlib.util.spec_from_file_location("outreach_skill_runtime", SCRIPT)
RUNTIME = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNTIME)


class SkillRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.starter = SKILL / "assets" / "starter"
        self.config_path = self.starter / "organization.example.json"
        self.config = RUNTIME.read_json(self.config_path)
        self.payload = RUNTIME.read_json(self.starter / "payload.example.json")

    def test_config_and_payload(self):
        self.assertEqual(RUNTIME.validate_config(self.config, self.config_path), [])
        self.assertEqual(RUNTIME.validate_payload(self.config, self.payload, "example-batch"), [])

    def test_duplicate_email_is_rejected(self):
        payload = copy.deepcopy(self.payload)
        index = {name: position for position, name in enumerate(payload["fields"])}
        payload["rows"][1][index["Public Contact"]] = payload["rows"][0][index["Public Contact"]]
        errors = RUNTIME.validate_payload(self.config, payload, "example-batch")
        self.assertTrue(any(error.startswith("duplicate email:") for error in errors))

    def test_non_contact_mailbox_is_rejected(self):
        payload = copy.deepcopy(self.payload)
        index = {name: position for position, name in enumerate(payload["fields"])}
        payload["rows"][0][index["Public Contact"]] = "noreply@alpha.example"
        errors = RUNTIME.validate_payload(self.config, payload, "example-batch")
        self.assertTrue(any("blocked non-contact mailbox" in error for error in errors))

    def test_unapproved_template_blocks_prepare(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "template is not approved"):
                RUNTIME.render_campaign(self.config, self.config_path, self.payload, "example-batch", directory)

    def test_approved_template_renders_two_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            config = copy.deepcopy(self.config)
            registry = RUNTIME.read_json(self.starter / "template_registry.example.json")
            registry["default_template"]["approved"] = True
            for group in registry["groups"].values():
                group["approved"] = True
            (temporary / "templates").mkdir()
            (temporary / "templates" / "generic.html").write_text(
                (self.starter / "templates" / "generic.html").read_text(encoding="utf-8"), encoding="utf-8"
            )
            RUNTIME.save_json(temporary / "template_registry.json", registry)
            config["templates"] = {"registry": "template_registry.json"}
            RUNTIME.save_json(temporary / "organization.json", config)
            manifest = RUNTIME.render_campaign(
                config,
                temporary / "organization.json",
                self.payload,
                "example-batch",
                temporary / "output",
            )
            self.assertEqual(manifest["eligible_count"], 2)
            self.assertEqual(len({item["email"] for item in manifest["entries"]}), 2)


if __name__ == "__main__":
    unittest.main()
