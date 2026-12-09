"""Schema, permission-boundary, and skill-reference tests for Phase E2 subagents."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "engineering-router" / "scripts"))

from resolve_route import load_matrix  # noqa: E402
from validate_plugin import parse_agent_frontmatter  # noqa: E402

EXPECTED_AGENTS = {
    "product-researcher",
    "requirements-engineer",
    "system-architect",
    "software-implementer",
    "ui-design-engineer",
    "security-integration-reviewer",
    "acceptance-auditor",
}
WRITE_AGENTS = {"software-implementer", "ui-design-engineer"}
READ_ONLY_AGENTS = EXPECTED_AGENTS - WRITE_AGENTS


class EngineeringAgentsTests(unittest.TestCase):
    """Verifies E2 agent configurations, role isolation, and router alignment."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(
            (ROOT / "schemas" / "agent-frontmatter.schema.json").read_text(encoding="utf-8")
        )
        cls.matrix = load_matrix()
        cls.known_capabilities = {c["id"] for c in cls.matrix["capabilities"]}
        cls.known_providers = {c["provider"] for c in cls.matrix["capabilities"]}
        cls.agents_dir = ROOT / "agents"
        cls.parsed_agents: dict[str, tuple[dict, str]] = {}
        for md in sorted(cls.agents_dir.glob("*.md")):
            fm, err = parse_agent_frontmatter(md)
            if err:
                raise AssertionError(f"Failed parsing {md.name}: {err}")
            body = md.read_text(encoding="utf-8").split("---", 2)[2]
            cls.parsed_agents[md.stem] = (fm, body)

    def test_exact_seven_specialist_agents_present(self) -> None:
        self.assertEqual(set(self.parsed_agents.keys()), EXPECTED_AGENTS)
        self.assertEqual(list(self.agents_dir.glob("*/*.md")), [])

    def test_frontmatter_schema_and_verified_tools(self) -> None:
        allowed_keys = set(self.schema["properties"].keys())
        required_keys = set(self.schema["required"])
        verified_tools = set(self.schema["properties"]["tools"]["items"]["enum"])
        valid_models = set(self.schema["properties"]["model"]["enum"])
        valid_policies = set(self.schema["properties"]["commandExecutionPolicy"]["enum"])

        for stem, (fm, _) in self.parsed_agents.items():
            self.assertEqual(fm["name"], stem)
            self.assertTrue(required_keys.issubset(fm.keys()))
            self.assertTrue(set(fm.keys()).issubset(allowed_keys))
            self.assertIs(fm["subagent"], True)
            self.assertIs(fm["mainAgent"], False)
            self.assertIn(fm["model"], valid_models)
            self.assertIn(fm["commandExecutionPolicy"], valid_policies)
            self.assertGreaterEqual(len(fm["tools"]), 1)
            self.assertEqual(len(fm["tools"]), len(set(fm["tools"])))
            for tool in fm["tools"]:
                self.assertIn(tool, verified_tools, f"Unverified tool {tool} in {stem}")
            for skill_rel in fm.get("skills", []):
                self.assertTrue(
                    (ROOT / skill_rel / "SKILL.md").is_file(),
                    f"Missing skill path {skill_rel} in {stem}",
                )

    def test_strict_separation_of_implementers_and_read_only_roles(self) -> None:
        for name in WRITE_AGENTS:
            fm, _ = self.parsed_agents[name]
            self.assertIn("write_file", fm["tools"])
            self.assertIn("edit_file", fm["tools"])
            self.assertEqual(fm["commandExecutionPolicy"], "sandbox")

        for name in READ_ONLY_AGENTS:
            fm, _ = self.parsed_agents[name]
            self.assertNotIn("write_file", fm["tools"], f"{name} must not have write_file")
            self.assertNotIn("edit_file", fm["tools"], f"{name} must not have edit_file")

    def test_acceptance_auditor_hard_isolation(self) -> None:
        fm, body = self.parsed_agents["acceptance-auditor"]
        self.assertEqual(set(fm["tools"]), {"read_file", "send_message"})
        self.assertEqual(fm["commandExecutionPolicy"], "off")
        self.assertIs(fm["inheritMcp"], False)
        self.assertIn("Independent Acceptance Auditor", body)

    def test_permission_tiers_distinguish_strict_readonly_vs_sandboxed_reviewer(self) -> None:
        for strict_ro in ("requirements-engineer", "acceptance-auditor"):
            fm, _ = self.parsed_agents[strict_ro]
            self.assertEqual(set(fm["tools"]), {"read_file", "send_message"})
            self.assertEqual(fm["commandExecutionPolicy"], "off")
            self.assertIs(fm["inheritMcp"], False)

        for no_shell_mcp in ("product-researcher", "system-architect"):
            fm, _ = self.parsed_agents[no_shell_mcp]
            self.assertEqual(fm["commandExecutionPolicy"], "off")
            self.assertNotIn("run_command", fm["tools"])
            self.assertIs(fm["inheritMcp"], True)
            self.assertNotIn("call_mcp_tool", fm["tools"])

        rev_fm, rev_body = self.parsed_agents["security-integration-reviewer"]
        self.assertEqual(rev_fm["commandExecutionPolicy"], "sandbox")
        self.assertIs(rev_fm["inheritMcp"], False)
        self.assertEqual(set(rev_fm["tools"]), {"read_file", "run_command", "send_message"})
        self.assertNotIn("call_mcp_tool", rev_fm["tools"])
        self.assertIn("behaviourally non-editing", rev_body.lower())
        self.assertIn("git status --porcelain", rev_body)

    def test_no_agent_declares_invalid_call_mcp_tool(self) -> None:
        for stem, (fm, _) in self.parsed_agents.items():
            self.assertNotIn(
                "call_mcp_tool",
                fm["tools"],
                f"{stem}.md must rely on inheritMcp rather than call_mcp_tool in tools:",
            )

    def test_agent_bodies_avoid_workspace_relative_router_paths(self) -> None:
        for stem, (_, body) in self.parsed_agents.items():
            self.assertNotIn(
                "skills/engineering-router/",
                body,
                f"{stem}.md body must not hardcode CWD-relative skills/engineering-router/ paths",
            )

    def test_agent_bodies_reference_valid_router_capabilities(self) -> None:
        # Ensure backticked skill/MCP/subagent IDs mentioned in agent instructions exist in routing-matrix.json.
        verified_tools = set(self.schema["properties"]["tools"]["items"]["enum"])
        for stem, (_, body) in self.parsed_agents.items():
            tokens = re.findall(r"`((?:subagent:)?[a-z0-9][a-z0-9_-]{2,})`", body)
            for tok in tokens:
                if (
                    tok in verified_tools
                    or tok in self.known_providers
                    or tok in {"engineering-router", "acceptance-auditor", "subagent"}
                ):
                    continue
                is_skill_ref = "-" in tok and tok.startswith(
                    (
                        "nodejs-",
                        "modern-",
                        "write-",
                        "ml-",
                        "supabase-",
                        "test-",
                        "systematic-",
                        "verification-",
                        "differential-",
                        "supply-",
                        "rust-",
                        "code-",
                        "spec-",
                        "property-",
                        "architecture-",
                        "api-",
                        "figma-",
                        "vercel-",
                        "emil-",
                        "chrome-",
                        "requesting-",
                        "receiving-",
                    )
                )
                is_mcp_or_subagent_ref = tok.startswith(("context7_", "parallel_", "figma_", "subagent:"))
                if is_skill_ref or is_mcp_or_subagent_ref:
                    self.assertIn(
                        tok,
                        self.known_capabilities,
                        f"Dangling capability reference `{tok}` in {stem}.md",
                    )


if __name__ == "__main__":
    unittest.main()
