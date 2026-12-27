#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""Regression tests for immutable and maintainable GitHub Action references."""

from __future__ import annotations

import re
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
GITHUB_ROOT = REPOSITORY_ROOT / ".github"
ROOT_ACTION = REPOSITORY_ROOT / "action.yml"
NESTED_ACTION = GITHUB_ROOT / "actions" / "result-contract-conformance" / "action.yml"
DEPENDABOT_CONFIG = GITHUB_ROOT / "dependabot.yml"
SCORECARD_WORKFLOW = GITHUB_ROOT / "workflows" / "scorecard-analysis.yml"
MCP_REGISTRY_WORKFLOW = GITHUB_ROOT / "workflows" / "publish-mcp-registry.yml"
FULL_COMMIT_SHA = re.compile(r"^[0-9a-f]{40}$")


def _github_action_files() -> list[Path]:
    """Return workflows and Composite Action metadata that can execute Actions."""

    files = list((GITHUB_ROOT / "workflows").rglob("*.yml"))
    files.extend((GITHUB_ROOT / "workflows").rglob("*.yaml"))
    files.extend((GITHUB_ROOT / "actions").rglob("action.yml"))
    files.extend((GITHUB_ROOT / "actions").rglob("action.yaml"))
    files.extend(
        path
        for path in (REPOSITORY_ROOT / "action.yml", REPOSITORY_ROOT / "action.yaml")
        if path.is_file()
    )
    return sorted(set(files))


def _external_action_reference(line: str) -> tuple[str, str] | None:
    """Parse an external ``uses: owner/repository@ref`` line when present."""

    stripped = line.strip()
    if not stripped.startswith("uses:"):
        return None

    value = stripped.partition(":")[2].strip().strip("'\"")
    value = value.split(" #", 1)[0].strip()
    if value.startswith(("./", "docker://")):
        return None
    if "@" not in value:
        return value, ""

    action, ref = value.rsplit("@", 1)
    return action, ref


def test_external_github_actions_use_full_commit_shas():
    files = _github_action_files()
    assert files, "Expected at least one GitHub workflow or Composite Action."

    violations = []
    for path in files:
        relative_path = path.relative_to(REPOSITORY_ROOT)
        for line_number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            parsed = _external_action_reference(line)
            if parsed is None:
                continue
            action, ref = parsed
            if not FULL_COMMIT_SHA.fullmatch(ref):
                violations.append(
                    f"{relative_path}:{line_number}: {action}@{ref or '<missing-ref>'}"
                )

    assert violations == [], (
        "External GitHub Actions must use immutable full commit SHAs:\n"
        + "\n".join(violations)
    )


def test_workflow_branch_pushes_do_not_duplicate_pull_request_ci():
    """Run branch CI through pull_request and reserve push CI for main."""

    workflow_files = sorted((GITHUB_ROOT / "workflows").glob("*.yml"))
    workflow_files.extend(sorted((GITHUB_ROOT / "workflows").glob("*.yaml")))
    assert workflow_files, "Expected at least one GitHub workflow."

    expected_main_push = (
        "on:\n"
        "  push:\n"
        "    branches:\n"
        "      - main\n"
    )
    expected_ci_trigger_block = expected_main_push + (
        "  pull_request:\n"
        "  workflow_dispatch:\n"
    )
    violations = []
    for path in workflow_files:
        text = path.read_text(encoding="utf-8")
        relative_path = str(path.relative_to(REPOSITORY_ROOT))
        if expected_main_push not in text:
            violations.append(f"{relative_path}: push is not limited to main")
        if "  pull_request:\n" in text and expected_ci_trigger_block not in text:
            violations.append(f"{relative_path}: duplicated or incomplete PR CI triggers")

    assert violations == [], (
        "Workflows must validate PRs once and reserve push-triggered CI for main: "
        + ", ".join(violations)
    )


def _job_permissions(text: str) -> set[tuple[str, str]]:
    """Return the explicit job-level permissions of a single-job workflow."""
    job_permissions = re.search(
        r"(?ms)^    permissions:\n(?P<body>.*?)(?=^    (?:env|steps):\n)",
        text,
    )
    assert job_permissions is not None
    return set(
        re.findall(
            r"^      ([a-z-]+):\s*(read|write|none)\s*$",
            job_permissions.group("body"),
            flags=re.MULTILINE,
        )
    )


def _external_actions_in_text(text: str) -> list[str]:
    """Return external GitHub Action names in declaration order."""
    actions = []
    for line in text.splitlines():
        parsed = _external_action_reference(line)
        if parsed is not None:
            actions.append(parsed[0])
    return actions


def test_scorecard_workflow_is_publishable_and_least_privilege():
    """Keep the public Scorecard evidence authenticated and tightly scoped."""

    assert SCORECARD_WORKFLOW.is_file(), "The OpenSSF Scorecard workflow is missing."
    text = SCORECARD_WORKFLOW.read_text(encoding="utf-8")
    expected_main_push = (
        "on:\n"
        "  push:\n"
        "    branches:\n"
        "      - main\n"
    )

    assert expected_main_push in text
    assert "  schedule:\n" in text
    assert '    - cron: "30 1 * * 6"\n' in text
    assert "  pull_request:\n" not in text
    assert "  workflow_dispatch:\n" not in text
    assert "\npermissions: read-all\n" in text
    assert _job_permissions(text) == {
        ("actions", "read"),
        ("contents", "read"),
        ("security-events", "write"),
        ("id-token", "write"),
    }
    assert "    runs-on: ubuntu-24.04\n" in text
    assert "    timeout-minutes: 15\n" in text
    assert "          persist-credentials: false\n" in text
    assert "          results_file: results.sarif\n" in text
    assert "          results_format: sarif\n" in text
    assert "          publish_results: true\n" in text
    assert "          retention-days: 5\n" in text
    assert _external_actions_in_text(text) == [
        "actions/checkout",
        "ossf/scorecard-action",
        "actions/upload-artifact",
        "github/codeql-action/upload-sarif",
    ]


def test_mcp_registry_workflow_is_verified_and_least_privilege():
    """Register releases with GitHub's identity, never with a stored token."""

    text = MCP_REGISTRY_WORKFLOW.read_text(encoding="utf-8")

    assert "\npermissions:\n  contents: read\n" in text
    assert _job_permissions(text) == {("contents", "read"), ("id-token", "write")}
    assert "pull_request" not in text
    assert "secrets." not in text
    assert "          persist-credentials: false\n" in text
    assert "login github-oidc\n" in text
    assert re.search(r"MCP_PUBLISHER_VERSION: v\d+\.\d+\.\d+\n", text)
    assert text.index("cosign verify-blob") < text.index("tar xzf")
    assert _external_actions_in_text(text) == [
        "actions/checkout",
        "sigstore/cosign-installer",
    ]


def test_root_action_matches_nested_compatibility_entrypoint():
    """Keep the new root Action and the historical nested entrypoint equivalent."""

    assert ROOT_ACTION.is_file(), "QZX must expose its public Action at repository root."
    assert NESTED_ACTION.is_file(), "The historical nested Action entrypoint is missing."

    root_text = ROOT_ACTION.read_text(encoding="utf-8")
    nested_text = NESTED_ACTION.read_text(encoding="utf-8")
    normalized_root = root_text.replace(
        'python "$GITHUB_ACTION_PATH/.github/actions/result-contract-conformance/run.py"',
        'python "$GITHUB_ACTION_PATH/run.py"',
    )
    assert normalized_root == nested_text, (
        "Root and nested Result Contract Action metadata drifted. Keep inputs, outputs, "
        "runtime setup, and immutable dependency pins synchronized."
    )


def test_dependabot_tracks_github_action_version_updates():
    """Ensure pinned Actions have an automated version-update path."""

    text = DEPENDABOT_CONFIG.read_text(encoding="utf-8")
    assert re.search(r'^version:\s*2\s*$', text, flags=re.MULTILINE)
    block = re.search(
        r'(?ms)^\s*-\s+package-ecosystem:\s*["\']github-actions["\']\s*$'
        r'(?P<body>.*?)(?=^\s*-\s+package-ecosystem:|\Z)',
        text,
    )
    assert block is not None, "Dependabot must monitor the github-actions ecosystem."
    body = block.group("body")
    assert re.search(r'^\s+directory:\s*["\']/["\']\s*$', body, flags=re.MULTILINE)
    assert re.search(
        r'^\s+interval:\s*["\']weekly["\']\s*$', body, flags=re.MULTILINE
    )
    for required_group_fragment in (
        "artifact-actions:",
        '- "actions/upload-artifact"',
        '- "actions/download-artifact"',
        "vm-actions:",
        '- "vmactions/*"',
    ):
        assert required_group_fragment in body
    assert '- "actions/*"' not in body, (
        "Do not couple every GitHub Action into one update PR; keep groups bounded."
    )
