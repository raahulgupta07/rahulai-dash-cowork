# CityAgent Analytics — Future Desktop App Design

> **Status:** design / not built. Draft 2026-07-09.
> **Goal:** turn the cloud web app into an **installable local desktop app** (Mac + Windows) that
> runs all the heavy Python + data **on the user's own machine** — like the Claude desktop app —
> while keeping the same login, same UI/UX, and the same OpenRouter LLM. Sharing an agent stays
> possible via an explicit hybrid model.

---

## 1. What we want (plain)

- **Convert web → local installable app.** Double-click, it runs. Same sign-in, same UI/UX.
- **Heavy work runs local.** The time/resource-consuming parts (DuckDB queries, file ingest,
  code-exec sandbox, pandas, 45 connectors, Postgres state) run on the **user's CPU / RAM / disk** —
  not our cloud. This is the whole point: stop paying cloud compute + keep data on the user box.
- **LLM stays cloud (unchanged).** The model call goes to **OpenRouter** exactly as today. Only the
  prompt + small context leave — never the raw data. (Optional later: local LLM via Ollama = zero
  outbound.)
- **Same account login.** User signs in with the same id + password they use now.
- **Hybrid sharing.** Local/private by default; **publish an agent to the team** when the user
  explicitly chooses (data snapshot goes to a shared host, per-user Query Guard applies).

This is the **Claude-app architecture**: thin native shell + heavy work local + model in the cloud.

---

## 2. Key insight — how the Claude app actually runs local (the "aha")

macOS Activity Monitor shows a process **"Virtual Machine Service for Claude" (~4 GB)**, right next
to **"Virtual Machine Service for Docker" (~16 GB)**.

**Claude runs a small, bundled Linux VM.** Same technology as Docker Desktop's VM — but Claude ships
its **own** VM inside the app, so the user never installs Docker. Heavy/local code runs **inside that
VM**, isolated, on the user's machine.

Consequences for us:

- Claude is **not** PyInstaller-freezing everything. It runs a **real Linux VM** → it can run
  *anything*, all system deps, **100%**.
- We can do the **same**: bundle a micro-VM, run **our existing baked image** (`cityagent-analytics:dev`,
  v1.175.0) inside it — **zero code change**, **all features**, **no user Docker install**.

---

## 3. The three ways to run local (ranked)

| # | Approach | Runs all code+py? | User installs Docker? | Effort | Notes |
|---|----------|-------------------|-----------------------|--------|-------|
| 1 | **User's Docker** (our image in Docker Desktop) | ✅ 100% | ⚠️ yes | ~1 day | We have this today; just package an installer. |
| 2 | **Bundled VM** (app ships its own VM) ← **Claude does this** | ✅ 100% | ✅ no | ~2–3 wks | Best end state. Reuses our image. |
| 3 | **PyInstaller native** (freeze python, bundle each dep) | ⚠️ ~95% py | ✅ no | weeks + fights | ODBC/LibreOffice/chromium are non-python system deps → hard to bundle. |

**Decision:** ship **#1 (Docker) fast to prove value**, then build **#2 (bundled VM)** as the real
Claude-style native app. Avoid #3 (the system-dep bundling fight is not worth it).

### Will all code + Python run?

- **#1 Docker:** YES — byte-identical to the baked image.
- **#2 Bundled VM:** YES — it's a real Linux VM, same as Docker. Postgres, pgvector, ODBC, DuckDB,
  LibreOffice, chromium all run because they're already in the image.
- **#3 PyInstaller:** all **Python** runs; the 4 non-python system deps (Postgres, ODBC, LibreOffice,
  chromium) each need bundling or must stay cloud-only.

---

## 4. Chosen design — bundled-VM native app (same as Claude)

```
   double-click CityAgent.app / .exe
            │
            ▼
   ┌──────────────────────────────────────────────────────────┐
   │ TAURI SHELL (Rust, ~3MB) — window, tray, lifecycle       │
   │  [1] start micro-VM (if not running)                     │
   │  [2] VM loads our image (first run: import saved image)  │
   │  [3] VM runs ca-app + Postgres + Redis (our compose)     │
   │  [4] forward VM:3000 → host 127.0.0.1:3007               │
   │  [5] wait /health = ok                                   │
   │  [6] load Nuxt UI in the native window                   │
   └───────────────────────────┬──────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────┐
   │  VM (invisible Linux, on user CPU/RAM/disk)              │
   │   ca-app ┐                                               │
   │   Postgres├ ALL deps: pgvector·ODBC·DuckDB·LibreOffice·  │
   │   Redis  ┘  chromium — 100% run                          │
   │   data → VM disk image on user machine (local)           │
   └───────────────────────────┬──────────────────────────────┘
                               │ only outbound
                               ▼
                     OpenRouter (LLM, your config)
```

### Components

| # | Component | Who builds | Notes |
|---|-----------|-----------|-------|
| 1 | **Native shell** — Tauri (Rust, ~3MB) | us | window, tray, VM lifecycle. 10× smaller than Electron. |
| 2 | **VM runtime (bundled)** | OS-native | mac: `Virtualization.framework` (via libkrun / vfkit / Lima); win: WSL2 / Hyper-V. |
| 3 | **VM manager** — start/stop/port-forward helper | us | small script/binary. |
| 4 | **Our image** `cityagent-analytics:dev` (v1.175.0) | ✅ already baked | unchanged, 0 code change. |
| 5 | **Nuxt UI** | ✅ exists | points at VM `localhost:3007`. |

### Storage / identity / privacy

- **VM disk:** `~/Library/CityAgent/vm.img` (mac) — all data stays local.
- **Login:** same sign-in screen. v1 = local accounts per machine (fast, `start.sh` seeds admin).
  v2 = cloud-verified single identity (same account cloud + local, offline after first login).
- **Privacy Mode** (idea borrowed from OpenHuman): toggle that blocks all outbound. True air-gap
  only once a local LLM (Ollama) is wired.

---

## 5. Hybrid sharing (Claude-style, over the top)

**Physics of local-first:** a colleague's machine can't reach a file that only exists on yours. To
share *live data*, that data must move to a shared host. To share only the *know-how*, nothing moves.

Each agent has a mode:

```
   agent = [ ● Local ]   → runs in VM, data local, only you (default)
   agent = [ ● Shared ]  → "Publish to team": snapshot → shared host (our cloud),
                           per-user Query Guard → each teammate sees only own rows
```

Two share actions (both explicit, never silent):

- **Share know-how** → export **Agent Template** (rules / metrics / semantic layer / skills /
  persona). **Data stays 100% local.** (We already have this: `HYBRID_AGENT_TEMPLATES`, exporter
  strips data + creds.)
- **Publish to team** → push agent + a **data snapshot** to the shared host. Data does move (that's
  the cost of live team access), but only the tables the user picks, guarded per-user.

| | Local agent | Shared agent |
|---|---|---|
| compute | user machine | shared host |
| raw data | stays local | snapshot on host (with consent) |
| who uses it | only you | granted team members |
| per-user row security | n/a | ✅ Query Guard (own rows only) |
| offline | ✅ | needs host |
| LLM | OpenRouter | OpenRouter |

**We already have the two hard pieces:** **Agent Templates** (share know-how, data-free) +
**per-user Query Guard** (shared data, own-rows-only, built v1.173/174). Hybrid = wire a per-agent
**Local / Shared** toggle over them.

---

## 6. Reference projects (what to copy, what not)

| Project | Stack | Copy? |
|---------|-------|-------|
| **OpenHuman** (tinyhumansai) | Tauri + **Rust** + SQLite, local-first, Privacy Mode, 34.5k★ | Pattern ✅ (Tauri shell, packaging, Privacy Mode, sync cadence). Code ❌ (Rust). |
| **Open-CoWork** (Autonoma-Labs) | **Electron** + React + Node + SQLite, .dmg/.exe/.AppImage | Pattern ✅ (installer build scripts, permission-gated file access). Code ❌ (Node). |
| **open-webui/computer** | Python + Svelte, pip/Docker local service | Distribution model ✅ (local service + browser). Code ❌ (different app). |
| **AlanSynn/vue-tauri-fastapi-sidecar-template** | Tauri2 + Vue3 + **FastAPI** sidecar | ✅ closest to our stack — good base if we go PyInstaller path. |

**Verdict:** don't fork OpenHuman/Open-CoWork wholesale — their value is a Rust/Node agent engine
we'd throw away (we have our own Python agent loop, Query Guard, 45 connectors, Templates). **Copy the
pattern + packaging** and run **our image in a bundled VM** instead.

**Steal specifically:**
- from **OpenHuman**: Tauri shell + auto-updater, Privacy Mode toggle, background sync cadence.
- from **Open-CoWork**: native installer build scripts (.dmg/.exe/.AppImage), permission-gated local
  file UX.
- from **neither**: their agent engine / DB — we keep ours.

---

## 7. Build plan (phases)

### Phase 0 — Docker local (ship now, prove value) · ~1 day
- `docker-compose.local.yaml` (image-based, localhost bind, persistent volumes)
- `install.sh` (mac/linux) + `install.ps1` (windows): gen keys → load image → up → open browser
- launcher (double-click: up + open browser) + README
- image delivery: `docker save` → tar **or** registry pull
- **Result:** installable local app, all features, local compute. Cost: user needs Docker Desktop.

### Phase 1 — Prove the VM · ~2–3 days
- Pick VM runtime: mac `Virtualization.framework` (via libkrun / vfkit / Lima)
- Script: start VM → load `cityagent-analytics:dev` → run → forward port
- Verify `localhost:3007` works, all features, from a VM (no Docker Desktop)

### Phase 2 — Wrap in native shell · ~3–5 days
- Tauri app: on launch runs the VM, loads Nuxt UI; lifecycle start-on-open / stop-on-quit; tray icon
- First-run: import image + gen keys + seed admin
- `.dmg` / `.exe` installer

### Phase 3 — Windows + polish · ~1 wk
- Windows backend: WSL2 / Hyper-V
- Auto-update (Tauri), code-sign (Apple notarize $99/yr + Windows cert ~$200/yr)
- Image delivery: bundle in installer OR pull on first run

### Phase 4 — Hybrid + privacy · ~days (reuses our code)
- Per-agent **Local / Shared** toggle + **Publish to team** (reuses Templates + Query Guard)
- **Privacy Mode** toggle
- Optional **Ollama** local LLM (zero outbound)

---

## 8. Toolchain / inputs

- **Toolchain:** Rust + Tauri CLI · a VM lib (libkrun / vfkit / Lima on mac, WSL2 on win) · PyInstaller
  only if the native #3 path is ever taken.
- **Reuse (0 build):** baked image v1.175.0 · Nuxt UI · login + auth · admin seed · Agent Templates ·
  Query Guard · `docker-compose.build.yaml`.
- **Assets:** app icon · Apple Developer cert · Windows code-sign cert.
- **Effort to signed native app, all features, no user Docker:** ~2–3 weeks.
- **Installer size:** ≈ image size (like Claude's ~4 GB VM).

---

## 9. Honest constraints

- **Bundled VM installer is large** (≈ image size). Ship image via registry pull to keep the
  installer small, or accept a big installer (Claude ships ~4 GB).
- **Connectors (PBI/Fabric) still call their own clouds** — that's the *data source*, not the app
  leaking. Uploads / DuckDB / state = 100% local.
- **True zero-outbound** needs a local LLM (Ollama). Until then, the LLM prompt leaves (raw data does
  not).
- **Sharing live data always moves data** — by physics. Default local; publish is explicit + guarded.

---

## 10. Open decisions

1. **Fastest-first or native-first?** Docker installer now (Phase 0, needs user Docker) then VM native,
   **or** straight to VM native (Phases 1–3, no user Docker).
2. **Mac only first, or Mac + Windows together?** Mac VM is simpler; Windows adds WSL2 work.
3. **Login for v1:** local accounts per machine (fastest) or cloud-verified single identity (Phase 3).
4. **Image delivery:** bundle in installer vs registry pull on first run.

---

## One-line summary

**Same design as Claude = Tauri native shell + a bundled micro-VM (Apple Virtualization.framework /
WSL2) running our existing v1.175.0 image.** All code + Python run 100% (real Linux VM, like Docker),
the user installs nothing, everything runs local, only the OpenRouter LLM call goes out — plus a
hybrid **Local / Publish-to-team** model over our existing Agent Templates + Query Guard.
