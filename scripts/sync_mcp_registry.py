#!/usr/bin/env python
"""Generate the MCP Registry descriptor from the QZX product manifest.

``server.json`` lets MCP clients discover the built-in ``qzx mcp`` server. The
registry proves ownership by finding ``SERVER_NAME`` in the README that PyPI
publishes, so the name here and the README marker must stay identical.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PRODUCT_MANIFEST_PATH = (
    PROJECT_ROOT / "src" / "qzx" / "resources" / "product-manifest.json"
)
OUTPUT_PATH = PROJECT_ROOT / "server.json"
SCHEMA_URL = (
    "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
)
SERVER_NAME = "io.github.alesanGreat/qzx"
DESCRIPTION = "Read-only project, file, system and website diagnostics for AI agents."


def build_server(manifest):
    """Return the registry document for the published package."""
    version = manifest["channels"]["published"]["version"]
    urls = manifest["urls"]
    return {
        "$schema": SCHEMA_URL,
        "name": SERVER_NAME,
        "title": manifest["product"]["full_name"],
        "description": DESCRIPTION,
        "version": version,
        "websiteUrl": urls["site_origin"] + "/en/ai-agent-quickstart",
        "repository": {"url": urls["repository"], "source": "github"},
        "packages": [
            {
                "registryType": "pypi",
                "identifier": "qzx",
                "version": version,
                "runtimeHint": "uvx",
                "packageArguments": [{"type": "positional", "value": "mcp"}],
                "transport": {"type": "stdio"},
            }
        ],
    }


def render_server(manifest):
    """Return canonical UTF-8/LF JSON text."""
    return json.dumps(build_server(manifest), indent=2, ensure_ascii=False) + "\n"


def sync(*, check, output_path=OUTPUT_PATH):
    """Write the descriptor, or report whether it is already current."""
    manifest = json.loads(PRODUCT_MANIFEST_PATH.read_text(encoding="utf-8"))
    expected = render_server(manifest).encode("utf-8")
    if output_path.exists() and output_path.read_bytes() == expected:
        print("server.json is synchronized with product-manifest.json.")
        return True
    if check:
        print("server.json is stale or missing.")
        return False
    output_path.write_bytes(expected)
    print("server.json synchronized with product-manifest.json.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail instead of rewriting when server.json is stale or missing.",
    )
    return 0 if sync(check=parser.parse_args().check) else 1


if __name__ == "__main__":
    raise SystemExit(main())
