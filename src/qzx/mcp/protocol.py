"""Dependency-free MCP message handling for a tools-only server.

Two protocol eras are served by the same process: revision 2026-07-28, where
each request carries its version in ``_meta``, and the earlier revisions that
open with an ``initialize`` handshake.
"""

from __future__ import annotations

import json

from qzx import __version__
from qzx.mcp.tools import UnknownToolError

MODERN_VERSION = "2026-07-28"
LEGACY_VERSIONS = ("2025-11-25", "2025-06-18")
VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
SERVER_INFO_KEY = "io.modelcontextprotocol/serverInfo"
# The tool list only changes when QZX is upgraded, which restarts the server.
LIST_TTL_MS = 3_600_000

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
UNSUPPORTED_PROTOCOL_VERSION = -32022

SERVER_INFO = {
    "name": "qzx",
    "title": "QZX — Quick Zap Exchange",
    "version": __version__,
    "description": (
        "Read-only project, file, system and website diagnostics. "
        "Created and maintained by Alejandro Sánchez."
    ),
    "websiteUrl": "https://qzx.yumbale.com/en/",
}
INSTRUCTIONS = (
    "QZX runs the same read-only diagnostics on Windows, Linux and macOS. "
    "Start with diagnoseProject for an unfamiliar codebase, diagnoseStorage "
    "when a disk is filling up, or diagnoseWebsite for a DNS, TLS or HTTP "
    "problem. Prefer absolute paths: relative ones resolve against the "
    "directory where the client started this server. success: true means the "
    "check completed, not that it found no problems; read its findings."
)


class ProtocolError(Exception):
    """A JSON-RPC error that must be returned to the client."""

    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


def _error_response(request_id, error):
    body = {"code": error.code, "message": error.message}
    if error.data is not None:
        body["data"] = error.data
    return {"jsonrpc": "2.0", "id": request_id, "error": body}


class McpServer:
    """Answer MCP messages with the tools of one catalog."""

    def __init__(self, catalog):
        self._catalog = catalog
        self._methods = {
            "server/discover": self._discover,
            "initialize": self._initialize,
            "ping": lambda params: {},
            "tools/list": self._list_tools,
            "tools/call": self._call_tool,
        }

    def handle_line(self, line):
        """Return one response object for a raw line, or ``None``."""
        try:
            message = json.loads(line)
        except (UnicodeDecodeError, ValueError):
            return _error_response(None, ProtocolError(PARSE_ERROR, "Parse error"))
        return self.handle(message)

    def handle(self, message):
        """Return one response object, or ``None`` for a notification."""
        if not isinstance(message, dict) or not isinstance(message.get("method"), str):
            return _error_response(
                None, ProtocolError(INVALID_REQUEST, "Invalid request")
            )
        if "id" not in message:
            return None
        try:
            result = self._dispatch(message["method"], message.get("params"))
        except ProtocolError as error:
            return _error_response(message["id"], error)
        except Exception as error:  # noqa: BLE001 - the server must survive a tool bug
            detail = f"Internal error: {type(error).__name__}"
            return _error_response(
                message["id"], ProtocolError(INTERNAL_ERROR, detail)
            )
        return {"jsonrpc": "2.0", "id": message["id"], "result": result}

    def _dispatch(self, method, params):
        params = {} if params is None else params
        if not isinstance(params, dict):
            raise ProtocolError(INVALID_PARAMS, "params must be an object")
        modern = _is_modern(params)
        handler = self._methods.get(method)
        if handler is None:
            raise ProtocolError(METHOD_NOT_FOUND, f"Method not found: {method}")
        result = handler(params)
        if modern:
            result = {
                "resultType": "complete",
                **result,
                "_meta": {SERVER_INFO_KEY: SERVER_INFO},
            }
        return result

    def _discover(self, params):
        return {
            "supportedVersions": [MODERN_VERSION],
            "capabilities": {"tools": {}},
            "instructions": INSTRUCTIONS,
            "ttlMs": LIST_TTL_MS,
            "cacheScope": "public",
        }

    def _initialize(self, params):
        requested = params.get("protocolVersion")
        return {
            "protocolVersion": (
                requested if requested in LEGACY_VERSIONS else LEGACY_VERSIONS[0]
            ),
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
            "instructions": INSTRUCTIONS,
        }

    def _list_tools(self, params):
        return {
            "tools": self._catalog.definitions(),
            "ttlMs": LIST_TTL_MS,
            "cacheScope": "public",
        }

    def _call_tool(self, params):
        name = params.get("name")
        arguments = params.get("arguments")
        arguments = {} if arguments is None else arguments
        if not isinstance(name, str) or not isinstance(arguments, dict):
            raise ProtocolError(
                INVALID_PARAMS, "tools/call needs a tool name and object arguments"
            )
        try:
            result = self._catalog.call(name, arguments)
        except UnknownToolError as error:
            raise ProtocolError(INVALID_PARAMS, str(error)) from error
        text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        return {
            "content": [{"type": "text", "text": text}],
            "structuredContent": result,
            "isError": result["success"] is not True,
        }


def _is_modern(params):
    """Classify the request era and reject versions this server cannot serve."""
    meta = params.get("_meta")
    requested = meta.get(VERSION_KEY) if isinstance(meta, dict) else None
    if requested is None:
        return False
    if requested != MODERN_VERSION:
        raise ProtocolError(
            UNSUPPORTED_PROTOCOL_VERSION,
            "Unsupported protocol version",
            {
                "supported": [MODERN_VERSION, *LEGACY_VERSIONS],
                "requested": requested,
            },
        )
    return True
