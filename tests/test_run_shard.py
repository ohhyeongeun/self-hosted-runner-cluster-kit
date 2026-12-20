#!/usr/bin/env python3
"""Unit tests for examples/run_shard.py, hardware profiles, and workflow template security checks."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "examples"))

import run_shard  # noqa: E402

WORKFLOW_DIR = REPO_ROOT / "templates" / "workflows"
PROFILES_DIR = REPO_ROOT / "profiles"
EXPECTED_WORKFLOWS = {
    "dual-pc-profiled-jobs.yml",
    "parallel-jobs.yml",
    "runner-healthcheck.yml",
    "rattle-shard-check.yml",
}
PINNED_ACTION_RE = re.compile(r"uses:\s+([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)@([0-9a-f]{40})\b")
ANY_USES_RE = re.compile(r"^\s*-?\s*uses:\s+(\S+)", re.MULTILINE)
UNSAFE_RUN_INTERPOLATION_RE = re.compile(r"\$\{\{\s*(inputs|matrix)\.")
FORBIDDEN_PROFILE_KEYS = {"device_id", "product_id", "hostname", "serial", "mac_address"}


def extract_run_blocks(text: str) -> list[str]:
    """Extract shell commands inside YAML ``run:`` lines/blocks without PyYAML."""
    lines = text.splitlines()
    blocks: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("run:"):
            indent = len(line) - len(stripped)
            after = stripped[len("run:"):].strip()
            if after in ("|", ">", "|-", ">-", "|+", ">+"):
                collected = []
                i += 1
                while i < len(lines):
                    nxt = lines[i]
                    if nxt.strip() == "":
                        collected.append(nxt)
                        i += 1
                        continue
                    nxt_indent = len(nxt) - len(nxt.lstrip())
                    if nxt_indent > indent:
                        collected.append(nxt)
                        i += 1
                    else:
                        break
                blocks.append("\n".join(collected))
                continue
            blocks.append(after)
        i += 1
    return blocks


class TestRunShard(unittest.TestCase):
    def test_partition_is_disjoint_and_complete(self) -> None:
        total_items = 25
        total_shards = 2
        seen: list[int] = []
        counts: list[int] = []
        for idx in range(total_shards):
            part = run_shard.compute_shard(total_items, idx, total_shards)
            self.assertGreaterEqual(len(part), 1)
            counts.append(len(part))
            seen.extend(part)
        self.assertEqual(sorted(seen), list(range(total_items)))
        self.assertLessEqual(max(counts) - min(counts), 1)

    def test_single_shard_gets_all_items(self) -> None:
        self.assertEqual(run_shard.compute_shard(5, 0, 1), [0, 1, 2, 3, 4])

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            run_shard.validate_inputs(0, 0, 2, "ok")
        with self.assertRaises(ValueError):
            run_shard.validate_inputs(10, 0, 0, "ok")
        with self.assertRaises(ValueError):
            run_shard.validate_inputs(10, 2, 2, "ok")
        with self.assertRaises(ValueError):
            run_shard.validate_inputs(10, -1, 2, "ok")
        with self.assertRaises(ValueError):
            run_shard.validate_inputs(10, 0, 2, "bad label; rm -rf /")

    def test_cli_json_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "summary.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "examples" / "run_shard.py"),
                    "--total-items",
                    "10",
                    "--shard-index",
                    "1",
                    "--total-shards",
                    "2",
                    "--run-label",
                    "unit_test-01",
                    "--output",
                    str(out_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(out_path.read_text(encoding="utf-8"))
            stdout_data = json.loads(proc.stdout)
            self.assertEqual(data, stdout_data)
            self.assertEqual(data["assigned_items"], [1, 3, 5, 7, 9])
            self.assertEqual(data["assigned_count"], 5)
            self.assertEqual(data["run_label"], "unit_test-01")
            self.assertEqual(len(data["items_sha256"]), 64)


class TestHardwareProfiles(unittest.TestCase):
    def test_profiles_are_valid_and_sanitized(self) -> None:
        pc_a = json.loads((PROFILES_DIR / "pc-a-fx505gm.json").read_text(encoding="utf-8"))
        pc_b = json.loads((PROFILES_DIR / "pc-b-samsung-950qed.json").read_text(encoding="utf-8"))

        for prof in (pc_a, pc_b):
            keys_lower = {k.lower() for k in prof.keys()}
            self.assertFalse(keys_lower & FORBIDDEN_PROFILE_KEYS)
            self.assertFalse(prof["constraints"]["rattle_direct_build_supported"])

        self.assertEqual(pc_a["profile_id"], "pc-a")
        self.assertEqual(
            set(pc_a["runner"]["labels"]),
            {"pc-a", "gpu", "storage", "heavy", "experiment"},
        )
        self.assertEqual(pc_b["profile_id"], "pc-b")
        self.assertEqual(
            set(pc_b["runner"]["labels"]),
            {"pc-b", "cpu", "fast-cpu", "light", "experiment"},
        )
        self.assertTrue(pc_b["runner"]["ephemeral_mandatory"])
        self.assertTrue(pc_b["runner"]["post_job_cleanup_required"])


class TestWorkflowSecurityTemplates(unittest.TestCase):
    def test_expected_templates_exist(self) -> None:
        found = {p.name for p in WORKFLOW_DIR.glob("*.yml")}
        self.assertTrue(
            EXPECTED_WORKFLOWS.issubset(found),
            f"Missing templates: {EXPECTED_WORKFLOWS - found}",
        )

    def test_all_templates_follow_hardening_rules(self) -> None:
        templates = sorted(WORKFLOW_DIR.glob("*.yml"))
        self.assertGreaterEqual(len(templates), 4)

        for wf in templates:
            content = wf.read_text(encoding="utf-8")
            with self.subTest(workflow=wf.name):
                self.assertIn("workflow_dispatch:", content)
                self.assertNotRegex(content, re.compile(r"^\s*pull_request\s*:", re.MULTILINE))
                self.assertNotRegex(content, re.compile(r"^\s*pull_request_target\s*:", re.MULTILINE))
                self.assertIn("permissions: {}", content)
                self.assertIn("contents: read", content)
                self.assertIn("if: github.event.repository.private == true", content)
                self.assertIn("persist-credentials: false", content)
                self.assertIn("timeout-minutes:", content)
                self.assertIn("concurrency:", content)

                # Every third-party action must be pinned to a full 40-char commit SHA
                all_uses = ANY_USES_RE.findall(content)
                self.assertGreaterEqual(len(all_uses), 1)
                for ref in all_uses:
                    self.assertRegex(
                        ref,
                        r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$",
                        f"Action not pinned to 40-char SHA in {wf.name}: {ref}",
                    )
                self.assertTrue(PINNED_ACTION_RE.search(content))

                # No direct inputs.* or matrix.* interpolation inside run: shell commands
                for block in extract_run_blocks(content):
                    self.assertIsNone(
                        UNSAFE_RUN_INTERPOLATION_RE.search(block),
                        f"Unsafe expression interpolation inside run: block of {wf.name}:\n{block}",
                    )

    def test_rattle_template_targets_isolated_label(self) -> None:
        content = (WORKFLOW_DIR / "rattle-shard-check.yml").read_text(encoding="utf-8")
        for label in ("self-hosted", "linux", "x64", "rattle"):
            self.assertIn(f"- {label}", content)

    def test_profiled_template_routes_gpu_and_light_workers(self) -> None:
        content = (WORKFLOW_DIR / "dual-pc-profiled-jobs.yml").read_text(encoding="utf-8")
        for label in ("gpu", "storage", "fast-cpu", "light"):
            self.assertIn(f"- {label}", content)
        self.assertIn("if: always()", content)
        self.assertIn("rm -rf", content)


if __name__ == "__main__":
    unittest.main()
