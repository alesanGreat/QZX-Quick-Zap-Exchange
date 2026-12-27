"""Console entry point that routes the MCP server before the command CLI.

``qzx mcp`` is a transport, not a catalog command. Routing it here keeps the
server outside the implementation digests that bind every command review.
"""

import sys


def main():
    """Run ``qzx mcp`` or delegate every other invocation to the QZX CLI."""
    if sys.argv[1:2] == ["mcp"]:
        from qzx.mcp.server import main as mcp_main

        return mcp_main(sys.argv[2:])

    from qzx import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
