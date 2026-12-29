"""Contract and process tests for the built-in ``qzx mcp`` server."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from qzx.core.result_contract import result_contract_violations
from qzx.mcp.protocol import (
    LEGACY_VERSIONS,
    MODERN_VERSION,
    VERSION_KEY,
    McpServer,
)
from qzx.mcp.setup_guide import setup_guide
from qzx.mcp.tools import (
    TOOL_DEFINITIONS_PATH,
    TOOL_NAMES,
    ToolCatalog,
    command_arguments,
)
from scripts.sync_mcp_registry import SERVER_NAME, sync
from scripts.validate_mcp_result_contract import validate_mcp_profile


ROOT = Path(__file__).resolve().parents[1]
MODERN_META = {"_meta": {VERSION_KEY: MODERN_VERSION}}


@pytest.fixture(scope="module")
def server():
    return McpServer(ToolCatalog())


@pytest.fixture(scope="module")
def definitions():
    return {item["name"]: item for item in ToolCatalog().definitions()}


def request(method, params=None, request_id=1):
    message = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


def call(server, name, arguments, meta=None):
    return server.handle(
        request("tools/call", {"name": name, "arguments": arguments, **(meta or {})})
    )


def test_exposed_tools_are_a_reviewed_read_only_list():
    """A new entry must be a deliberate decision, so the list is pinned here."""
    assert TOOL_NAMES == (
        "analyzeComplexity",
        "calculateFileHash",
        "checkDns",
        "checkExecutable",
        "checkSslCertificate",
        "checkSystemPath",
        "checkUrlStatus",
        "compareFiles",
        "diagnoseProject",
        "diagnoseStorage",
        "diagnoseWebsite",
        "findDuplicateFiles",
        "findFiles",
        "findText",
        "findUnusedCode",
        "getDiskSpace",
        "getGitStatus",
        "getProjectTree",
        "getRamInfo",
        "getSystemInfo",
        "inspectPort",
        "listProcesses",
        "projectLanguages",
        "readFile",
        "traceCircularImports",
        "traceEnvVar",
    )


def test_every_definition_is_complete(definitions):
    for name, definition in definitions.items():
        schema = definition["inputSchema"]
        assert definition["description"].strip(), name
        assert definition["annotations"]["readOnlyHint"] is True
        assert schema["additionalProperties"] is False
        assert set(schema.get("required", [])) <= set(schema["properties"])
        for parameter in schema["properties"].values():
            assert parameter["type"] in {"string", "boolean", "integer", "number"}
            assert parameter["description"].strip()


def test_documented_tools_match_the_server():
    guide = (ROOT / "docs" / "mcp-server.md").read_text(encoding="utf-8")
    documented = {
        name
        for line in guide.splitlines()
        if line.startswith("| ")
        for name in line.split("`")[1::2]
    }
    assert documented == set(TOOL_NAMES)
    assert f"call {len(TOOL_NAMES)} QZX diagnostics" in guide


@pytest.mark.parametrize("version", LEGACY_VERSIONS)
def test_handshake_accepts_supported_revisions(server, version):
    result = server.handle(request("initialize", {"protocolVersion": version}))["result"]
    assert result["protocolVersion"] == version
    assert "Alejandro Sánchez" in result["serverInfo"]["description"]


def test_handshake_offers_its_newest_revision_to_an_unknown_client(server):
    result = server.handle(request("initialize", {"protocolVersion": "1999-01-01"}))
    assert result["result"]["protocolVersion"] == LEGACY_VERSIONS[0]


def test_discovery_serves_the_stateless_revision(server):
    result = server.handle(request("server/discover", MODERN_META))["result"]
    assert result["supportedVersions"] == [MODERN_VERSION]
    assert result["resultType"] == "complete"


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ({"jsonrpc": "2.0", "id": 1}, -32600),
        (request("resources/list"), -32601),
        (request("tools/call", {"name": "deletePath", "arguments": {}}), -32602),
        (request("tools/call", {"name": "readFile", "arguments": []}), -32602),
        (request("tools/list", {"_meta": {VERSION_KEY: "1999-01-01"}}), -32022),
    ],
)
def test_protocol_errors(server, message, code):
    assert server.handle(message)["error"]["code"] == code


def test_malformed_json_and_notifications(server):
    assert server.handle_line(b"{not json")["error"]["code"] == -32700
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/x"}) is None


@pytest.mark.parametrize("path_name", ["sample.txt", "missing.txt"])
@pytest.mark.parametrize("revision", [MODERN_VERSION, LEGACY_VERSIONS[0]])
def test_results_conform_to_the_published_profile(
    server, definitions, tmp_path, path_name, revision
):
    (tmp_path / "sample.txt").write_text("first line\nsecond line\n", encoding="utf-8")
    response = call(
        server,
        "readFile",
        {"file_path": str(tmp_path / path_name)},
        MODERN_META if revision == MODERN_VERSION else None,
    )
    violations, _warnings, _details = validate_mcp_profile(
        response, definitions["readFile"], revision
    )
    assert violations == []
    assert response["result"]["isError"] is (path_name == "missing.txt")


def test_argument_values_never_become_options(server, tmp_path):
    (tmp_path / "notes.txt").write_text("use --yolo here\n", encoding="utf-8")
    assert command_arguments("readFile", {"file_path": "--yolo"}) == [
        "--file_path=--yolo"
    ]
    found = call(
        server,
        "findText",
        {"pattern": "--yolo", "target": str(tmp_path), "recursive": "-r"},
    )["result"]
    assert found["isError"] is False
    assert "notes.txt" in found["content"][0]["text"]


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("readFile", {}),
        ("readFile", {"file_path": "x", "--yolo": True}),
        ("readFile", {"file_path": "x", "unknown": 1}),
        ("getSystemInfo", {"include_environment": True}),
    ],
)
def test_rejected_arguments_return_a_usable_error(server, tool, arguments):
    result = call(server, tool, arguments)["result"]
    assert result["isError"] is True
    assert result["structuredContent"]["error_code"] == "usage_error"
    assert result_contract_violations(result["structuredContent"]) == []


def run_server(arguments, messages, cwd):
    environment = {**os.environ, "QZX_TELEMETRY": "0"}
    environment["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-B", "-m", "qzx.launcher", "mcp", *arguments],
        input="".join(json.dumps(item) + "\n" for item in messages),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
        env=environment,
        timeout=120,
        check=False,
    )


def test_process_keeps_stdout_for_the_protocol(tmp_path):
    """Native programs started by a command must not touch protocol streams."""
    (tmp_path / "ñandú.txt").write_text("acción\n", encoding="utf-8")
    messages = [
        request("initialize", {"protocolVersion": LEGACY_VERSIONS[0]}, 1),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        request("tools/list", request_id=2),
        request(
            "tools/call",
            {"name": "getGitStatus", "arguments": {"repo_path": str(tmp_path)}},
            3,
        ),
        request(
            "tools/call",
            {
                "name": "readFile",
                "arguments": {"file_path": str(tmp_path / "ñandú.txt")},
            },
            4,
        ),
    ]
    completed = run_server(["--tools", "readFile,getGitStatus"], messages, tmp_path)
    assert completed.returncode == 0, completed.stderr
    responses = [json.loads(line) for line in completed.stdout.splitlines()]
    assert [item["id"] for item in responses] == [1, 2, 3, 4]
    names = [tool["name"] for tool in responses[1]["result"]["tools"]]
    assert names == ["getGitStatus", "readFile"]
    assert "acción" in responses[3]["result"]["content"][0]["text"]


def test_process_rejects_an_unknown_tool_selection(tmp_path):
    completed = run_server(["--tools", "deletePath"], [], tmp_path)
    assert completed.returncode == 2
    assert "deletePath" in completed.stderr
    assert completed.stdout == ""


def test_setup_guide_and_readme_show_the_same_connection_lines():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = setup_guide(len(TOOL_NAMES))
    for line in (
        "claude mcp add qzx -- qzx mcp",
        "codex mcp add qzx -- qzx mcp",
        "gemini mcp add qzx qzx mcp",
    ):
        assert line in guide
        assert line in readme


def test_registry_descriptor_is_current_and_owned():
    assert sync(check=True)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"<!-- mcp-name: {SERVER_NAME} -->" in readme
    descriptor = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert len(descriptor["description"]) <= 100
    assert len(descriptor["title"]) <= 100


def test_packaged_tool_list_matches_the_commands():
    packaged = json.loads(TOOL_DEFINITIONS_PATH.read_text(encoding="utf-8"))
    assert packaged == ToolCatalog().described(), (
        "Run 'python scripts/sync_command_index.py --write'."
    )


def test_listing_tools_does_not_import_any_command():
    """Clients give up on a slow list, so it must not load 26 command modules."""
    program = (
        "import sys\n"
        "from qzx.mcp.protocol import McpServer\n"
        "from qzx.mcp.tools import ToolCatalog\n"
        "reply = McpServer(ToolCatalog()).handle("
        "{'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})\n"
        "assert len(reply['result']['tools']) == 26, reply\n"
        "print([name for name in sys.modules if name.startswith('qzx.commands')])\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
    )
    assert completed.stdout.strip() == "[]"
