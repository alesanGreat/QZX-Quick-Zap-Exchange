"""Public paths that may change after a release without changing the package.

``main`` can move ahead of the release tag only through these paths. The parity
verifier and the private release coordinator share this single rule.
"""

from __future__ import annotations

_DIRECTORIES = ("docs/", "tests/")
# Keep the list exact: other files beside these are part of the sdist.
EXACT_PATHS = frozenset(
    {
        ".github/FUNDING.yml",
        ".github/workflows/publish-mcp-registry.yml",
        "README.md",
        "scripts/public_surface_parity_artifacts.py",
        "scripts/public_surface_parity_flow.py",
        "scripts/public_surface_parity_helpers.py",
        "scripts/smoke_installed_distribution.py",
        "scripts/unpackaged_paths.py",
        "scripts/verify_public_surface_parity.py",
    }
)


def may_change_after_release(path):
    """Return whether a repository path can change without a new version."""
    return path in EXACT_PATHS or path.startswith(_DIRECTORIES)
