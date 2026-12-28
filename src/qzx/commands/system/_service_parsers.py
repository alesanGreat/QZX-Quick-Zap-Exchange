"""Native service-manager parsers for listSystemServices."""

from __future__ import annotations

import re


def parse_openrc_status(stdout):
    services = []
    pattern = re.compile(
        r"^\s*([A-Za-z0-9_.@:+-]+)\s+\[\s*([A-Za-z]+)\s*\]"
    )
    for line in stdout.splitlines():
        match = pattern.match(line)
        if not match:
            continue
        name, state = match.groups()
        services.append(
            {
                "name": name,
                "display_name": name,
                "status": (
                    "running"
                    if state.lower() in {"started", "starting"}
                    else "stopped"
                ),
            }
        )
    return services


# sc.exe translates its labels with Windows, but not the state names.
_SC_STATE = re.compile(
    r":\s*\d+\s+(RUNNING|STOPPED|PAUSED|(?:START|STOP|CONTINUE|PAUSE)_PENDING)\b"
)


def parse_sc_query(stdout):
    """Read sc.exe records by their layout, in any Windows language."""
    services = []
    current = None
    for line in stdout.splitlines():
        if not line.strip():
            current = None
            continue
        indented = line[0].isspace()
        if current is None:
            if not indented and ":" in line:
                current = line.split(":", 1)[1].strip()
            continue
        state = _SC_STATE.search(line) if indented else None
        if state:
            services.append(
                {
                    "name": current,
                    "display_name": current,
                    "status": "running" if state.group(1) == "RUNNING" else "stopped",
                }
            )
            current = None
    return services
