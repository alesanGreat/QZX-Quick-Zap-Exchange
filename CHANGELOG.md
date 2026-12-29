# Changelog

This file distinguishes released package history from work in the development
checkout. Changing this file does not publish a package or create a release.

## Unreleased

## 0.2.2.0.22 — 2026-12-28

<!-- qzx-release-summary-en:
This Alpha release makes QZX lighter for AI agents. The MCP server now returns its list of 26 tools without loading any command: on a busy Windows PC the wait fell from about 10 seconds to 0.04, so clients no longer give up on it. Every result also stops repeating the same description of the Alpha stage. In JSON and MCP results, meta.command_maturity now has only stage, plus note when there is one; terminal output omits it. The complete record is still in qzx help and qzx listCommands. The 89 CLI commands and the 26 MCP tools keep their names and parameters.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha hace a QZX más ligero para los agentes de IA. El servidor MCP entrega su lista de 26 herramientas sin cargar ningún comando: en una PC con Windows muy ocupada, la espera bajó de unos 10 segundos a 0,04, y los clientes ya no la abandonan. Además, los resultados dejan de repetir la misma descripción de la etapa Alpha. En los resultados JSON y MCP, meta.command_maturity contiene sólo stage, y note cuando existe; la salida de terminal lo omite. El registro completo sigue en qzx help y qzx listCommands. Los 89 comandos de la CLI y las 26 herramientas MCP conservan sus nombres y parámetros.
-->

### Changed

- Results carry a compact `meta.command_maturity`: `stage`, and `note` when there
  is one. It was the same eight fields in every answer. Terminal output no longer
  prints it. Programs that read its other fields can use `qzx help <command>`.

### Fixed

- `qzx mcp` answers `tools/list` from a packaged file instead of importing 26
  commands. On a busy Windows PC, Claude Code could stop waiting and show no tools.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.21 — 2026-12-28

<!-- qzx-release-summary-en:
This Alpha release fixes optional telemetry that was cut off before it could be sent. When a command starts a delivery, QZX now waits up to 2 seconds for the answer and ends as soon as it arrives. Before, it waited 0.35 seconds, less than one secure request needs from a cold start. A delivery starts once for each new version and once for each 10-day usage summary, with pauses between retries; other commands do not wait. QZX sends the same information as before, and QZX_TELEMETRY=0 still turns it off. The 89 CLI commands and the 26 MCP tools keep their names and parameters.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha corrige la telemetría opcional, que se cortaba antes de poder enviarse. Cuando un comando inicia un envío, QZX espera ahora hasta 2 segundos la respuesta y termina en cuanto llega. Antes esperaba 0,35 segundos, menos de lo que necesita una petición segura al arrancar. Hay un envío por cada versión nueva y otro por cada resumen de uso de 10 días, con pausas entre reintentos; los demás comandos no esperan. QZX envía la misma información que antes, y QZX_TELEMETRY=0 la sigue desactivando. Los 89 comandos de la CLI y las 26 herramientas MCP conservan sus nombres y parámetros.
-->

### Fixed

- Telemetry reports are no longer cut off. A command that starts a delivery waits
  up to 2 seconds for the answer instead of 0.35, less than one HTTPS request needs
  from a cold start. Other commands do not wait.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.20 — 2026-12-28

<!-- qzx-release-summary-en:
This Alpha release fixes listSystemServices on Windows and Linux. On a Windows that is not in English, QZX could answer with an empty list when PowerShell was slow; it now reads the services in any language. On Linux systems without systemd or OpenRC, QZX asked every script in /etc/init.d for its status, including rcS, which ignores the request and starts the boot sequence. QZX now skips the boot and shutdown scripts, as the Linux service command does. One script that does not answer in time no longer cancels the whole list; it appears in the errors field. The 89 CLI commands and the 26 MCP tools keep their names and parameters.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha corrige listSystemServices en Windows y Linux. En un Windows que no está en inglés, QZX podía responder con una lista vacía cuando PowerShell tardaba; ahora lee los servicios en cualquier idioma. En sistemas Linux sin systemd ni OpenRC, QZX pedía el estado a cada script de /etc/init.d, incluido rcS, que ignora la petición e inicia la secuencia de arranque. Ahora QZX omite los scripts de arranque y apagado, igual que el comando service de Linux. Un script que no responde a tiempo ya no anula la lista completa; aparece en el campo errors. Los 89 comandos de la CLI y las 26 herramientas MCP conservan sus nombres y parámetros.
-->

### Fixed

- `listSystemServices` no longer runs `rcS`, `rc`, `halt`, `reboot`, `single` and
  similar files in `/etc/init.d`. On Debian-based systems with SysV init, `rcS`
  ignores its argument and runs the start scripts again. With an administrator
  account, this could repeat part of the boot sequence.
- When PowerShell does not answer and Windows is not in English,
  `listSystemServices` now reads the translated `sc.exe` output. Before, it
  reported success with zero services. An unreadable answer is now an error.
- An init script that takes more than three seconds is reported in `errors`, and
  the other services are still listed. Before, the command returned no list.

### Changed

- The README opens with the QZX hummingbird and the reason to use QZX.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.19 — 2026-12-27

<!-- qzx-release-summary-en:
This Alpha release makes QZX gentler with the websites it contacts. The auditRepository command now checks the links of each site one at a time, with a pause, and at most 40 links per site in one audit. Links it does not check appear in a separate list instead of being reported as broken. When telemetry cannot be delivered, QZX now waits before it tries again, instead of sending one more request with every command. The 89 CLI commands and the 26 MCP tools keep their names and parameters.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha hace que QZX trate con más calma a los sitios web que consulta. El comando auditRepository revisa ahora los enlaces de cada sitio de uno en uno, con una pausa, y como máximo 40 enlaces por sitio en cada auditoría. Los enlaces que no revisa aparecen en una lista aparte, sin contarlos como rotos. Cuando la telemetría no se puede entregar, QZX espera antes de volver a intentarlo, en vez de enviar otra petición con cada comando. Los 89 comandos de la CLI y las 26 herramientas MCP conservan sus nombres y parámetros.
-->

### Changed

- `auditRepository` sends one request at a time to each site, with 1.25 seconds
  between requests, so a site receives fewer than 50 per minute. Before, up to
  eight requests ran at once against the same site. Different sites are still
  checked in parallel. An audit with many links to one site takes longer.
- One audit checks at most 40 links per site. The remaining links, and those of
  a site that answers HTTP 429, are listed in `details.unchecked_links` with the
  reason, and the message states how many there are.
- Links that differ only in their `#section` are requested once.

### Fixed

- Telemetry that is not confirmed waits one minute before the second attempt,
  then fifteen minutes, six hours, and one day between later attempts. Before,
  every QZX command repeated the request, even after the server answered 429.
- A site that answers HTTP 429 no longer makes its links count as broken.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.18 — 2026-12-27

<!-- qzx-release-summary-en:
This Alpha release fixes runScript inside Linux containers. When a script reached its time limit and had started other processes, QZX could stop with an internal error instead of returning the timeout result. This happened in containers whose first process does not clean up finished processes, such as Docker without the --init option. QZX now reads the real state of each process and reports that everything stopped. The 89 CLI commands and the 26 MCP tools are unchanged.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha corrige runScript dentro de contenedores Linux. Cuando un script llegaba a su límite de tiempo y había iniciado otros procesos, QZX podía detenerse con un error interno en vez de devolver el resultado de tiempo agotado. Ocurría en contenedores cuyo primer proceso no limpia los procesos terminados, como Docker sin la opción --init. Ahora QZX lee el estado real de cada proceso e informa que todo se detuvo. Los 89 comandos de la CLI y las 26 herramientas MCP no cambian.
-->

### Fixed

- `runScript` returns its `script_timeout` result in Linux containers without an
  init that reaps orphans. Killed descendants stay there as zombies, and asking
  the kernel about the reaped script leader failed with `EINVAL`. A zombie now
  counts as stopped, because it no longer runs.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.17 — 2026-12-26

<!-- qzx-release-summary-en:
This Alpha release adds a built-in, read-only MCP server. Claude Code, Codex, Gemini CLI, Cursor, VS Code and other MCP clients can connect with one line, "qzx mcp", and use 26 QZX diagnostics as tools for projects, files, disk space, processes, ports and websites. The server runs locally, needs no account or API key, and cannot modify your files. The 89 CLI commands are unchanged.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha incorpora un servidor MCP propio de solo lectura. Claude Code, Codex, Gemini CLI, Cursor, VS Code y otros clientes MCP se conectan con una línea, "qzx mcp", y usan 26 diagnósticos de QZX como herramientas para proyectos, archivos, espacio en disco, procesos, puertos y sitios web. El servidor se ejecuta en tu equipo, no necesita cuenta ni clave de API y no puede modificar tus archivos. Los 89 comandos de la CLI no cambian.
-->

### Built-in MCP server

- `qzx mcp` serves 26 read-only commands over standard input and output. For
  example, `claude mcp add qzx -- qzx mcp` connects Claude Code.
- The tool list is fixed: commands that write, delete, deploy or stop processes
  are not available through MCP. Arguments are passed as data, so a value can
  never turn into a safety-bypass option.
- `getSystemInfo` never returns environment-variable values through MCP.
- `--tools NAME,NAME` exposes only the tools you need and saves agent context.
- MCP revisions 2026-07-28, 2025-11-25 and 2025-06-18 are supported. Every result
  carries the QZX Result Contract v1 in `structuredContent`.
- Running `qzx mcp` in a terminal prints the connection instructions. The full
  guide is `docs/mcp-server.md`.

### Fixed

- `compareFiles` reports `windows-1252` when a short text reads the same in that
  encoding. With chardet 7.8 a file containing only "café" was reported as
  `windows-1250`. The compared text does not change.

### Maintenance

- The Java interoperability example moves to Jackson 3.3.1, and the README no
  longer describes the paged `readFile` as unreleased.
- The release workflow runs the test suite on Windows before anything reaches
  PyPI.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.16 — 2026-12-12

<!-- qzx-release-summary-en:
This Alpha refresh leaves the public 89-command surface unchanged and brings every official SDK interoperability example up to its current release: Apache Maven 3.10.3 in the Java wrapper, the Java SDK 2.2.0 with Jackson 3.3.0, the Go SDK v1.9.0, ModelContextProtocol.Core 2.4.1 in C#, and the TypeScript SDK 2.5.0 with cross-spawn 7.1.2. It also lifts the pinned CI actions to setup-python 7.1.0, setup-java 6.1.0 and codeql upload-sarif 4.39.1, and clears the open Dependabot advisories on the example lockfiles.
-->
<!-- qzx-release-summary-es:
Esta actualización Alpha deja intacta la superficie pública de 89 comandos y lleva cada ejemplo de interoperabilidad con los SDK oficiales a su versión vigente: Apache Maven 3.10.3 en el wrapper de Java, el SDK de Java 2.2.0 con Jackson 3.3.0, el SDK de Go v1.9.0, ModelContextProtocol.Core 2.4.1 en C#, y el SDK de TypeScript 2.5.0 con cross-spawn 7.1.2. Además sube los actions fijados del CI a setup-python 7.1.0, setup-java 6.1.0 y codeql upload-sarif 4.39.1, y cierra los avisos abiertos de Dependabot en los lockfiles de los ejemplos.
-->

### Dependency refresh (2026-12-12)

- The official MCP TypeScript SDK v2 evidence example moves to
  `@modelcontextprotocol/client` 2.5.0 and `@modelcontextprotocol/server` 2.5.0;
  the regenerated lock also lifts the transitive `cross-spawn` to 7.1.2, which
  clears the open Dependabot advisory on that lockfile.
- The official MCP Python SDK v2 evidence example takes `opentelemetry-api`
  1.46.1, and the Windows-only `pywin32==312` pin keeps its verified hashes after
  the lock regeneration that Dependabot dropped.
- The Java SDK v2 example pins Apache Maven 3.10.3 in its wrapper; the 3.9.9
  distribution URL no longer resolves, which failed every Java interop smoke job.
- The Java SDK v2 example moves to `io.modelcontextprotocol.sdk:mcp` 2.2.0
  with Jackson 3.3.0 pinned together for the parsing modules; its recorded
  dependency tree is regenerated and the real client/server interop smoke
  still passes.
- The Go SDK example moves to `go-sdk` v1.9.0, the C# example to
  `ModelContextProtocol.Core` 2.4.1 with a regenerated lock file, and
  the preserved evidence names follow each new SDK version.
- The Go SDK evidence example now builds each result through
  `server.AddTool` with an explicit `mcp.CallToolResult`, because go-sdk v1.9.0
  stops attaching `structuredContent` to a typed result whose `isError` is true;
  the example README and its regression test record that boundary.
- GitHub Actions pins move to `actions/setup-python` 7.1.0,
  `actions/setup-java` 6.1.0, `github/codeql-action/upload-sarif` 4.39.1
  and the vmactions VM actions (FreeBSD 1.6.0, OpenBSD 1.4.9, OmniOS
  1.3.8, Solaris 1.4.2), including the public adoption example.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.15 — 2026-10-08

<!-- qzx-release-summary-en:
This Alpha release makes QZX faster and cheaper for agents and its adoption telemetry more trustworthy: listProcesses drops from about a minute to about a second on Windows by reading one native system snapshot, now reports real sampled CPU usage and returns the 25 busiest processes by default; getCurrentUser is several times faster; piped --json output is compact (15–30% fewer bytes) while terminals and --json-pretty stay indented; file commands pointed at a directory suggest the right directory command; and CI detection plus activation schema 2 keep scanners, sandboxes and release watchers from being counted as people. The 89-command public surface is unchanged.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha hace a QZX más rápido y barato para agentes, y más confiable su telemetría de adopción: listProcesses pasa de cerca de un minuto a cerca de un segundo en Windows al leer una sola instantánea nativa del sistema, ahora informa CPU real muestreada y devuelve por defecto los 25 procesos más activos; getCurrentUser es varias veces más rápido; la salida --json por pipe es compacta (15–30 % menos bytes) mientras la terminal y --json-pretty siguen indentadas; los comandos de archivo que reciben un directorio sugieren el comando de directorio adecuado; y la detección de CI más el esquema 2 de activación evitan contar escáneres, sandboxes y vigilantes de releases como personas. La superficie pública de 89 comandos no cambia.
-->

### Faster, agent-friendly output

- `listProcesses` on Windows reads one native `NtQuerySystemInformation` process
  snapshot instead of letting psutil take a full system snapshot per field and per
  protected process; a 624-process listing went from about 55 s to about 1.3 s.
  Other platforms and any native failure keep the psutil path.
- `listProcesses` CPU is now real: two readings 0.5 s apart replace psutil's
  always-zero first reading, Windows' "System Idle Process" no longer tops the
  ranking, and the result declares `cpu_sample_seconds`, `cpu_percent_scale` and
  `collection_method`. The default `limit` is 25 (`0` lists every process).
- `getCurrentUser` filters processes by owner before measuring memory
  (about 5 s to under 1 s on Windows).
- `--json` output written to a pipe or file is compact single-line JSON; a terminal
  still gets indented JSON, and `--json-pretty` always indents. Parsed results are
  identical.
- File-content commands that receive a directory now suggest `projectLanguages`,
  `findFiles` or `listFiles` in their remediation.

### Telemetry reliability

- Detect CI providers that publish a URL, version or build number (for example
  `JENKINS_URL`, `TEAMCITY_VERSION`, `BITBUCKET_BUILD_NUMBER`) by presence; their
  values are never sent. Add Travis, AppVeyor, Drone, Semaphore, Bitrise and
  CodeBuild boolean markers.
- Version-activation schema 2 adds `interactive` (stdin plus stdout or stderr on
  a TTY) and `container` (well-known container markers) as single booleans. No
  arguments, paths, environment values or terminal content are collected.
- Document the server-side automation evidence that separates ephemeral cohorts
  and release followers from external adoption counts.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.14 — 2026-10-03

<!-- qzx-release-summary-en:
This Alpha release closes the post-0.2.2.0.13 security and interoperability maintenance line: it repairs cross-platform CI, removes current dependency vulnerabilities, hardens strict JSON evidence transport, refreshes official MCP SDK reference evidence, and updates pinned CI actions without changing QZX's 89-command public surface.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha cierra la línea de mantenimiento de seguridad e interoperabilidad posterior a 0.2.2.0.13: repara el CI multiplataforma, elimina las vulnerabilidades actuales de dependencias, endurece el transporte de evidencia JSON estricta, actualiza la evidencia de referencia de los SDK oficiales de MCP y renueva las Actions fijadas sin cambiar la superficie pública de 89 comandos de QZX.
-->

### Security, interoperability, and CI hardening

- Repair the cross-platform validation matrix, including macOS Unix-socket fixtures,
  build-backend prerequisites, isolated network fixtures, and Golden Core command
  count assertions.
- Remove the current dependency vulnerability set: upgrade PyJWT to 2.15.1,
  raise Go's `golang.org/x/sys` security floor, and pin the Java MCP reference to
  MCP SDK 2.0.1 with Jackson 3.1.7 and SLF4J 2.0.20.
- Harden Result Contract JSON evidence with explicit UTF-8 byte transport, one
  interoperable leading BOM, unpaired-surrogate rejection, and a deterministic
  QZX nesting limit across supported CPython versions.
- Refresh the official MCP Python and TypeScript reference integrations to SDK
  2.2.0 while preserving MCP 2026-07-28 evidence, hash-locked Python dependencies,
  and dynamically verified TypeScript package provenance.
- Refresh pinned GitHub Actions for Node, Java, CodeQL SARIF upload, and the
  FreeBSD/OpenBSD/OmniOS/Solaris VM runners while retaining immutable commit-SHA
  pins.
- Preserve the existing 89-command public QZX surface and keep release/package
  compatibility claims aligned with the evidence actually generated by CI.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.13 — 2026-09-27

<!-- qzx-release-summary-en:
This Alpha release materializes the accumulated post-0.2.2.0.12 development work into the public package: it decomposes large command, evidence, and release-validation flows into focused modules, strengthens filesystem and project-analysis behavior, and keeps QZX's public command surface coherent while expanding regression coverage.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha materializa en el paquete público el trabajo de desarrollo acumulado después de 0.2.2.0.12: descompone flujos grandes de comandos, evidencia y validación de releases en módulos enfocados, refuerza el comportamiento del sistema de archivos y del análisis de proyectos, y mantiene coherente la superficie pública de comandos de QZX mientras amplía la cobertura de regresión.
-->

### Materialize the current development line

- Publish the accumulated development line after 0.2.2.0.12, including the
  focused workflow splits across file, system, development, evidence, packaging,
  and public-surface validation code.
- Strengthen path identity, repository auditing, project-language analysis,
  scaffold/tool probing, administrative-state detection, and related
  cross-platform filesystem behavior.
- Consolidate telemetry/runtime handling, native project-language build support,
  source-distribution packaging, generated documentation, and the tests that
  verify those contracts.
- Preserve QZX's canonical public command vocabulary while making the internal
  implementation and release evidence easier to validate independently.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.12 — 2026-09-25

<!-- qzx-release-summary-en:
This Alpha release completes a broad internal command refactor without changing QZX's 89-command public inventory, strengthens filesystem permission safety, and makes the Windows test harness deterministic without restrictive ACL fixtures.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha completa una amplia refactorización interna de comandos sin cambiar el inventario público de 89 comandos de QZX, refuerza la seguridad de permisos del sistema de archivos y vuelve determinista el entorno de pruebas de Windows sin fixtures con ACL restrictivos.
-->

### Smaller command units with the same public surface

- Split large file, network, and system command implementations into focused
  internal workflow modules while preserving their documented command names and
  result contracts.
- Complete the content-first `detectFileType` extraction and keep its bounded
  sampling, optional libmagic refinement, and extension evidence covered by the
  existing regression suite.
- Regenerate the canonical command reference from runtime metadata so source and
  documentation describe the same 89-command inventory.

### Safer permission and Windows test boundaries

- Refuse `changePermissions` modes that would remove the owner's required
  read/write access or directory traversal instead of allowing QZX to lock its
  own caller out.
- Replace permission-denial fixtures that mutate real ACLs or revoke runner
  access with injected failure boundaries.
- Use inherited Windows temporary-directory permissions, normalize the long
  temporary path, and clear Git-created read-only file attributes only during
  teardown so temporary repositories clean up reliably without restrictive ACLs.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.11 — 2026-09-25

<!-- qzx-release-summary-en:
This Alpha release makes adoption evidence auditable instead of speculative: QZX adds privacy-bounded 10-day usage summaries, an explainable Human Evidence Score, and aggregate Top-10 command usage/performance reporting while preserving strict opt-out and never transmitting command arguments, terminal content, paths, keystrokes, or pointer coordinates.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha vuelve auditable la evidencia de adopción en vez de especulativa: QZX añade resúmenes de uso acotados a bloques de 10 días, un Human Evidence Score explicable y reportes agregados Top-10 de uso/rendimiento de comandos, preservando el opt-out estricto y sin transmitir argumentos, contenido de terminal, rutas, teclas ni coordenadas del puntero.
-->

### Auditable human-use evidence without behavioral surveillance

- Aggregate command executions locally by UTC day and emit at most one closed,
  globally aligned 10-day `usage_window` when QZX next runs.
- Keep only canonical command names, invocation counts, accumulated/max command
  duration and coarse TTY/foreground/recent-input counters; never send arguments,
  terminal input/output, paths, file content, key values, pointer coordinates,
  trajectories, clicks or raw HID events.
- Add bounded cross-process locking so concurrent agents do not silently lose
  local usage counts; if the lock is busy, QZX skips telemetry rather than
  delaying the command.
- Add Human Evidence Score v1 in the private admin with explicit dimensions for
  external origin, interactivity, coarse presence, persistence, version
  continuity and reserved independent verification. Recurrence alone cannot
  promote an installation to a human tier.
- Add the latest closed-window Top 10 commands by use and by average duration,
  including maximum duration and sample count so isolated spikes remain visible.
- Extend the canonical `qzx-adoption-status.cmd` contract to surface the same
  human-evidence and command-usage aggregates without credentials or manual SQL.
- Preserve existing `version_first_run` ingestion for older clients and keep
  telemetry failure fully non-fatal.

QZX — Quick Zap Exchange, created and maintained by Alejandro Sánchez.

## 0.2.2.0.10 — 2026-09-24

<!-- qzx-release-summary-en:
This Alpha release improves QZX for agent workflows with bounded and resumable file reading, a runnable Python starter, richer creator discovery, and dramatically faster projectLanguages analysis through an optional Rust/Tokei native engine while preserving the universal Python package path on platforms without a native wheel.
-->
<!-- qzx-release-summary-es:
Esta versión Alpha mejora QZX para flujos de agentes con lectura de archivos acotada y reanudable, un starter Python ejecutable, mejor descubrimiento del creador y un análisis projectLanguages mucho más rápido mediante un motor nativo opcional Rust/Tokei, preservando la ruta universal del paquete Python en plataformas sin wheel nativo.
-->

### Faster project language analysis without sacrificing universal installs

- Use Tokei 15 through a Rust/PyO3 `cp311-abi3` backend for `projectLanguages`
  when a native wheel is available, replacing the former Pygments-heavy hot path
  while preserving exact QZX accounting and the existing Python fallback.
- Build native wheels for Windows x64, Linux x64, macOS Intel and Apple Silicon,
  while continuing to publish the universal `py3-none-any` wheel and source
  distribution so users are never required to install Rust.
- Support batch/one-pass analysis for composition reports and keep the local
  development native cache outside Dropbox, fingerprinted by the Rust sources.
- Preserve parity between native and reference scans for files, bytes and line
  counts; the measured workspace composition path dropped from roughly 50.7
  seconds before the optimization to about 1.9 seconds in final validation.

### Faithful, bounded file reading and creator discovery (development only)

- Replace `readFile`'s unbounded whole-file default with a 64 KiB source-byte
  page, optional line limits, strict BOM-aware Unicode and explicit legacy
  encodings. Undecodable text fails instead of returning corrupted success.
