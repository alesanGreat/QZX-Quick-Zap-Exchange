"""``qzx mcp``: serve read-only QZX tools over standard input and output."""

from __future__ import annotations

import argparse
import json
import os
import sys

from qzx._stdio import configure_utf8_stdio
from qzx.mcp.protocol import McpServer
from qzx.mcp.setup_guide import setup_guide
from qzx.mcp.tools import TOOL_NAMES, ToolCatalog
from qzx.telemetry_runtime import schedule_optional_telemetry


def _selected_tools(value):
    by_name = {name.lower(): name for name in TOOL_NAMES}
    requested = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [item for item in requested if item.lower() not in by_name]
    if unknown or not requested:
        raise argparse.ArgumentTypeError(
            "unknown tools: {}. Available: {}".format(
                ", ".join(unknown) or "(none given)", ", ".join(TOOL_NAMES)
            )
        )
    chosen = {by_name[item.lower()] for item in requested}
    return tuple(name for name in TOOL_NAMES if name in chosen)


def _parse_arguments(arguments):
    parser = argparse.ArgumentParser(
        prog="qzx mcp",
        description="Serve read-only QZX tools to MCP clients over stdio.",
        epilog="Run 'qzx mcp' in a terminal to see how to connect a client.",
    )
    parser.add_argument(
        "--tools",
        type=_selected_tools,
        default=TOOL_NAMES,
        metavar="NAME,NAME",
        help="expose only these tools to save agent context",
    )
    return parser.parse_args(arguments)


def _claim_protocol_streams():
    """Reserve stdin/stdout for MCP and shield them from commands.

    Commands may print or start native programs. After this call they inherit
    an empty stdin and write to stderr, so they cannot consume or corrupt
    protocol messages.
    """
    sys.stdout.flush()
    reader = os.fdopen(os.dup(0), "rb")
    writer = os.fdopen(os.dup(1), "wb")
    null_input = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null_input, 0)
    os.close(null_input)
    os.dup2(2, 1)
    return reader, writer


def serve(server, reader, writer, on_tool_result=None):
    """Answer one JSON message per line until the client closes stdin."""
    for line in reader:
        if not line.strip():
            continue
        response = server.handle_line(line)
        if response is None:
            continue
        payload = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
        writer.write(payload.encode("utf-8") + b"\n")
        writer.flush()
        tool_result = response.get("result", {}).get("structuredContent")
        if tool_result is not None and on_tool_result is not None:
            on_tool_result(tool_result)


def _record_usage(result):
    """Apply the CLI's privacy-bounded, opt-out telemetry after each answer."""
    schedule_optional_telemetry(usage_result=result)


def main(arguments=None):
    """Run the MCP server, or explain the setup when a person starts it."""
    configure_utf8_stdio()
    options = _parse_arguments(arguments)
    if sys.stdin.isatty():
        print(setup_guide(len(options.tools)))
        return 0
    reader, writer = _claim_protocol_streams()
    try:
        serve(McpServer(ToolCatalog(options.tools)), reader, writer, _record_usage)
    except (BrokenPipeError, KeyboardInterrupt):
        return 0
    return 0
