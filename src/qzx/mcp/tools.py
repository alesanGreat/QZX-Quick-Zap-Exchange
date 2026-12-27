"""Read-only QZX commands exposed as MCP tools."""

from __future__ import annotations

import json

from qzx.core.cli_rendering import json_compatible
from qzx.core.command_loader import CommandLoader
from qzx.core.result_contract import ensure_result_contract

# Explicit opt-in: a new command never becomes a tool by accident. The list is
# short on purpose because every definition spends the agent's context.
LOCAL_TOOLS = (
    "analyzeComplexity",
    "calculateFileHash",
    "checkExecutable",
    "checkSystemPath",
    "compareFiles",
    "diagnoseProject",
    "diagnoseStorage",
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
NETWORK_TOOLS = (
    "checkDns",
    "checkSslCertificate",
    "checkUrlStatus",
    "diagnoseWebsite",
)
TOOL_NAMES = tuple(sorted(LOCAL_TOOLS + NETWORK_TOOLS, key=str.lower))

# Parameters that an agent should not control through this server: terminal
# colors would corrupt matches, and environment values may contain secrets.
FIXED_ARGUMENTS = {
    "findText": {"colored": False},
    "getSystemInfo": {"include_environment": False},
}

# Portable structural core of QZX Result Contract v1.
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "success": {"type": "boolean"},
        "message": {"type": "string", "minLength": 1, "pattern": "\\S"},
        "error": {"type": "string", "minLength": 1, "pattern": "\\S"},
        "error_code": {"type": "string", "pattern": "^[a-z][a-z0-9_]*$"},
    },
    "required": ["success", "message"],
}

_JSON_TYPES = {
    "bool": "boolean",
    "int": "integer",
    "float": "number",
    "str": "string",
}


class UnknownToolError(ValueError):
    """The requested tool is not exposed by this server."""


def _declared_type(parameter):
    declared = parameter.get("type")
    if declared is None:
        default = parameter.get("default")
        declared = "str" if default is None else type(default)
    return declared.__name__ if isinstance(declared, type) else str(declared)


def _property_schema(parameter):
    schema = {
        "type": _JSON_TYPES.get(_declared_type(parameter), "string"),
        "description": parameter["description"],
    }
    if parameter.get("default") is not None:
        schema["default"] = parameter["default"]
    return schema


def input_schema(command):
    """Derive one strict JSON Schema from the command's own metadata."""
    fixed = FIXED_ARGUMENTS.get(command.name, {})
    exposed = [item for item in command.parameters if item["name"] not in fixed]
    schema = {
        "type": "object",
        "properties": {item["name"]: _property_schema(item) for item in exposed},
        "additionalProperties": False,
    }
    required = [item["name"] for item in exposed if item.get("required")]
    if required:
        schema["required"] = required
    return schema


def _argument_text(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def command_arguments(name, arguments):
    """Encode tool arguments as ``--name=value`` so data never becomes a flag."""
    values = {**arguments, **FIXED_ARGUMENTS.get(name, {})}
    return [
        f"--{key}={_argument_text(value)}"
        for key, value in values.items()
        if value is not None
    ]


class ToolCatalog:
    """Describe and call the exposed commands."""

    def __init__(self, names=TOOL_NAMES):
        self.names = tuple(names)
        self._loader = CommandLoader()

    def definitions(self):
        """Return every tool definition in a deterministic order."""
        return [self._definition(name) for name in self.names]

    def _definition(self, name):
        command = self._loader.get_command(name)
        return {
            "name": name,
            "description": command.description,
            "inputSchema": input_schema(command),
            "outputSchema": OUTPUT_SCHEMA,
            "annotations": {
                "readOnlyHint": True,
                "destructiveHint": False,
                "openWorldHint": name in NETWORK_TOOLS,
            },
        }

    def call(self, name, arguments):
        """Invoke one exposed command and return its strict JSON result."""
        if name not in self.names:
            raise UnknownToolError(f"Unknown tool: {name}")
        hidden = sorted(set(arguments) & set(FIXED_ARGUMENTS.get(name, {})))
        if hidden:
            return _hidden_argument_result(name, hidden)
        command = self._loader.get_command(name)
        result = command.invoke(command_arguments(name, arguments))
        return json_compatible(ensure_result_contract(result))


def _hidden_argument_result(name, hidden):
    message = f"{name} does not accept {', '.join(hidden)} through MCP."
    return {
        "success": False,
        "error": message,
        "error_code": "usage_error",
        "message": message,
    }
