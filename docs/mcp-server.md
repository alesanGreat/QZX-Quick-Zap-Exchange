# Connect QZX to an AI agent through MCP

QZX includes a [Model Context Protocol](https://modelcontextprotocol.io/)
server. An MCP client such as Claude Code, Codex, Gemini CLI, Cursor or VS Code
starts it for you and can then call 26 QZX diagnostics as tools. The server is
read-only, runs on your computer, and needs no account or API key.

## Connect a client

Install QZX first with `python -m pip install --upgrade qzx`, then run the line
for your client:

```bash
claude mcp add qzx -- qzx mcp
codex mcp add qzx -- qzx mcp
gemini mcp add qzx qzx mcp
```

For any other client, add this to its MCP configuration file:

```json
{
  "mcpServers": {
    "qzx": { "command": "qzx", "args": ["mcp"] }
  }
}
```

VS Code names the outer key `servers` instead of `mcpServers`.

To run the server without installing QZX first, use
[`uvx`](https://docs.astral.sh/uv/) as the command and `["qzx", "mcp"]` as the
arguments.

Run `qzx mcp` in a terminal to see these instructions again. If a desktop
application cannot find `qzx`, give it the full path that
`python -c "import shutil; print(shutil.which('qzx'))"` prints.

## Try it

Ask your agent:

> Use QZX to diagnose this project. Report the most important observed problem
> and one next step. Do not modify any file.

## Available tools

| Task | Tools |
|---|---|
| Understand a project | `diagnoseProject`, `getProjectTree`, `projectLanguages`, `getGitStatus` |
| Review code | `analyzeComplexity`, `findUnusedCode`, `traceCircularImports`, `traceEnvVar` |
| Read and find files | `readFile`, `findFiles`, `findText`, `compareFiles`, `calculateFileHash` |
| Free up disk space | `diagnoseStorage`, `findDuplicateFiles`, `getDiskSpace` |
| Inspect this computer | `getSystemInfo`, `getRamInfo`, `listProcesses`, `inspectPort`, `checkExecutable`, `checkSystemPath` |
| Check a website | `diagnoseWebsite`, `checkDns`, `checkSslCertificate`, `checkUrlStatus` |

Every tool definition uses some of the agent's context. Expose only the ones
you need with `--tools`:

```bash
claude mcp add qzx -- qzx mcp --tools diagnoseProject,getProjectTree,findText
```

## What the server can and cannot do

- It exposes a fixed list of read-only commands. Commands that write, delete,
  deploy or stop processes are not available through MCP.
- It can read any file that your user account can read. It is not a sandbox, so
  connect it only to an agent you trust with that access.
- The four website tools connect to the host the agent asks for. The other tools
  do not need the network.
- `getSystemInfo` never returns environment-variable values through MCP.
- Tool results stay between QZX and your MCP client. The optional
  [CLI telemetry](telemetry.md) counts command names, never arguments or results,
  and `QZX_TELEMETRY=0` turns it off.

## Read a result

Each tool returns one [QZX Result Contract v1](result-contract-v1.md) object in
`structuredContent` and the same JSON as text. `success: true` means that the
check completed, not that it found no problems. When a check cannot complete,
`isError` is `true` and `message` explains what to correct.

The server supports MCP revisions 2026-07-28, 2025-11-25 and 2025-06-18 over
standard input and output.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.
