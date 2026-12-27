"""Terminal guidance for people who run ``qzx mcp`` by hand."""

from qzx._build_info import ATTRIBUTION

_GUIDE = """QZX MCP server: {count} read-only tools for AI agents.

An MCP client starts this command for you. Connect one:

  Claude Code   claude mcp add qzx -- qzx mcp
  Codex CLI     codex mcp add qzx -- qzx mcp
  Gemini CLI    gemini mcp add qzx qzx mcp

Any other client (Claude Desktop, Cursor, ...):

  {{"mcpServers": {{"qzx": {{"command": "qzx", "args": ["mcp"]}}}}}}

VS Code names the outer key "servers" instead of "mcpServers".
To run it without installing QZX first, use "uvx" with "qzx", "mcp".

Guide: https://qzx.yumbale.com/en/ai-agent-quickstart
{attribution}"""


def setup_guide(tool_count):
    """Return the connection help shown in an interactive terminal."""
    return _GUIDE.format(count=tool_count, attribution=ATTRIBUTION)
