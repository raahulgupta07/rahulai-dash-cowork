# P3 — Open Terminal client + flag — RESULT (partial: client done)

**Status:** P3.4 (REST client) + P3.5 (flag) DONE + live-proven against the real
Open Terminal image. P3.1 (trimmed fork image) + P3.3 (compose service + egress
lock) still TODO. Flag `HYBRID_TERMINAL_EXEC` (default OFF). Nothing wired into the
app yet → zero behavior change.

## Clarification resolved
open-terminal = ONE standalone MIT project (github.com/open-webui/open-terminal),
just hosted under the open-webui org namespace. NOT full OpenWebUI. Python/FastAPI,
`pip install open-terminal`, images alpine ~230MB / slim ~430MB / latest ~4GB.
"Inside OpenWebUI" vs "standalone" = same binary, different caller. We use it
standalone with CityAgent as the caller; will vendor a trimmed fork (`cityagent-
terminal`) built from PyPI on python:slim (no ghcr/OpenWebUI image at deploy).

## Real REST API (extracted from the running image's /openapi.json)
```
POST   /execute                     body {command, cwd?, env?}  ?wait&tail  → {process_id/id, status, exit_code, output[]}
GET    /execute/{id}/status         ?wait&offset&tail                        → {status, exit_code, output[]}
DELETE /execute/{id}                                                          → kill
POST   /files/write                 body {path, content}
GET    /files/read                  ?path&start_line&end_line
GET    /files/{list,glob,grep,display}
Auth: Bearer OPEN_TERMINAL_API_KEY
```
- Non-blocking: /execute returns process_id + status:running; poll /status?wait=N.
- Runs as OS user `user`, home `/home/user`. Absolute `/home/<uid>` = permission
  denied → **workspace paths are home-relative** (`reports/<user>/<report>`); real
  per-user OS isolation comes from OPEN_TERMINAL_MULTI_USER + per-identity API key.
- `output` = list of {type, data} events (PTY, has \r\n), NOT a plain string.

## Client — app/ai/code_execution/terminal_client.py
`TerminalClient`: health · execute · poll_status · run_to_completion (poll loop) ·
run_in_workspace (`cd ws && cmd`) · kill · write_file/read_file + ws variants ·
workspace_for/ensure_workspace · output_text(kind) · succeeded(). Fail-soft:
transport/5xx → `TerminalUnavailable` (callers fall back in-process). Never imports
app models. **Credential-free by contract** (docstring invariant: only data files).

## Live proof (against ghcr open-terminal image on ca-network)
```
health: True
workspace: reports/u_rahul/rpt_test          (→ /home/user/reports/u_rahul/rpt_test)
write analyze.py: ok
run python3 analyze.py: exit 0, status done, stdout "TOTAL 212"   ← pandas ran in sandbox
read out.csv: "region,rev\nW,124\nE,88"
error case (raise KeyError): exit 1, succeeded False,
  stderr = full traceback "KeyError: 'Revenue'"                    ← self-heal input for P4/P6
```

## Remaining P3 (infra)
```
[ ] 3.1 vendor trimmed fork → Dockerfile FROM python:3.12-slim + pip install
        open-terminal + pandas/numpy/duckdb/openpyxl/matplotlib/python-pptx
        → build cityagent-terminal:dev (~300-400MB, no OpenWebUI/ghcr)
[ ] 3.2 egress lock: separate `internal: true` docker network (no internet);
        MULTI_USER=true; mem/pids caps; read-only root except /home
[ ] 3.3 compose: add `terminal` service + app env OPEN_TERMINAL_URL/API_KEY
        (file-only; activates at next bake — no recreate now, keeps P1/P2 hot-cp alive)
```

## Flag
`HYBRID_TERMINAL_EXEC` 3-place in hybrid_flags.py. OFF or sandbox-unreachable →
in-process path, byte-identical.

## P3 INFRA — DONE (2026-07-09)
- **3.1 trimmed image built** — `open-terminal/Dockerfile.cityagent`: FROM
  python:3.12-slim + `pip install open-terminal pandas numpy duckdb pyarrow
  openpyxl python-pptx matplotlib`. Image `cityagent-terminal:dev` = **1.06GB**
  (vs 4GB upstream `latest`; no node/ffmpeg/LaTeX/docker-cli). PyPI-sourced — NO
  OpenWebUI/ghcr image at deploy. (Further trim: drop matplotlib ≈ -400MB.)
  4GB ghcr `latest` removed from local.
- **3.2 egress lock proven** — ran the image on a `--internal` docker network,
  `curl https://example.com` → `HTTP 000, exit 6` (no route). Sandbox can't
  phone home / SSRF / exfil. + MULTI_USER=true, mem_limit 2g, pids_limit 512.
- **3.3 compose wired** — `terminal` service in docker-compose.build.yaml on
  `terminal-net` (`internal: true`), volume `ca_terminal_data:/home`, no `ports`,
  no `depends_on`. App joined `terminal-net` + env OPEN_TERMINAL_URL/API_KEY.
  `docker compose config` VALID. File-only → activates at next bake/recreate
  (NOT recreated now, to keep P1/P2/P3-client hot-cp changes alive).
- **client proven against OUR image** — health True; analysis libs all import
  (pandas/pyarrow/openpyxl/pptx/matplotlib); `python3 a.py` → exit 0, `LIBS_OK 6`.

## Remaining before P3 fully live
- Set `OPEN_TERMINAL_API_KEY` in `.env` (prod auth; empty = dev no-auth).
- Bake (activates the app's terminal-net membership + env). Until then the
  client is tested by pointing OPEN_TERMINAL_URL at a manually-run container.
- Then P4 wires uploaded-file analysis → terminal, flag ON.
