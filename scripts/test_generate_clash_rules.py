import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from generate_clash_rules import generate


class RuleGenerationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "Loon/ios_rule_script/DNS.Block.list"
        self.source.parent.mkdir(parents=True)
        self.output = self.root / "clash/ios_rule_script/DNS.Block.yaml"

    def test_mixed_list(self):
        self.source.write_text(
            "\ufeff#!name=Test\n #DOMAIN,disabled.example\n\n"
            "DOMAIN-SUFFIX, .Example.COM \ndomain-suffix,example.com\n"
            "DOMAIN,例子.com\nUSER-AGENT,TikTok*\n"
            "IP-CIDR,180.76.76.0/24\nIP-CIDR6,2001:db8::/32,no-resolve\n",
            encoding="utf-8",
        )
        warnings = StringIO()
        with redirect_stderr(warnings):
            generate(self.root)
        self.assertIn("DNS.Block.list,line=7", warnings.getvalue())
        lines = self.output.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[1], "payload:")
        self.assertEqual([json.loads(line.removeprefix("  - ")) for line in lines[2:]], [
            "DOMAIN-SUFFIX,example.com", "DOMAIN,xn--fsqu00a.com",
            "IP-CIDR,180.76.76.0/24", "IP-CIDR6,2001:db8::/32,no-resolve",
        ])

    def test_clear_list_without_removing_provider(self):
        self.source.write_text("# No enabled rules")
        generate(self.root)
        self.assertEqual(self.output.read_text().splitlines()[-1], "payload: []")

    def test_invalid_input_preserves_previous_output(self):
        self.source.write_text("DOMAIN,valid.example")
        generate(self.root)
        before = self.output.read_bytes()
        for invalid in ("IP-CIDR,broken", "DOMAIN,", "UNKNOWN,x", "DOMAIN,x,DIRECT"):
            self.source.write_text(f"# comment\n{invalid}")
            with self.assertRaisesRegex(ValueError, "DNS.Block.list:2:"):
                generate(self.root)
            self.assertEqual(self.output.read_bytes(), before)

    def test_rename_and_delete_only_generated_files(self):
        self.source.write_text("DOMAIN,example.org")
        generate(self.root)
        manual = self.output.with_name("manual.yaml")
        manual.write_text("payload: []")
        moved = self.source.parent / "social/media.list"
        moved.parent.mkdir()
        self.source.rename(moved)
        generate(self.root)
        self.assertFalse(self.output.exists())
        target = self.output.parent / "social/media.yaml"
        self.assertTrue(target.exists())
        moved.unlink()
        generate(self.root)
        self.assertFalse(target.exists())
        self.assertEqual(manual.read_text(), "payload: []")
