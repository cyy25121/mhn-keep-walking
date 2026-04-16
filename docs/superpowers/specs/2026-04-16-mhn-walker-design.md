# MHN Walker — Design Spec

**Date**: 2026-04-16
**Status**: Draft → awaiting user review
**Author**: brainstorming session

## Summary

A local web application that simulates GPS location on an iOS 17+ device via `pymobiledevice3`, with a browser-based map UI. Primary use case: Monster Hunter Now. Supports three modes — Teleport, Walk simulation, and Joystick — selectable in the UI.

## Goals

- Set simulated GPS on an iOS 17+ iPhone over USB, using `pymobiledevice3` developer services.
- Provide three modes of movement:
  - **Teleport** — instant set to clicked location.
  - **Walk** — interpolated movement along a path at a configurable speed (walk/run/bike), with optional snap-to-road via OSRM.
  - **Joystick** — real-time keyboard or virtual-joystick control at ~10 Hz.
- Show current simulated position live on the map.
- Save favorite locations and routes (SQLite).
- Apply jitter (position ±1–3 m, speed ±10 %) to reduce triviality of anti-cheat detection.

## Non-Goals

- Multi-device control.
- iOS < 17 support.
- Simulating sensors other than GPS (step counter, barometer, etc. — `pymobiledevice3` cannot reach these).
- Remote / multi-user access (localhost only).
- Cross-platform host support — macOS only.

## Tech Choices

| Concern | Choice | Rationale |
| --- | --- | --- |
| Host OS | macOS | Matches developer environment; `pymobiledevice3` well-tested on Darwin. |
| Runtime | Python 3.11+ | `pymobiledevice3` is Python-native. |
| Web backend | FastAPI + uvicorn | Async, WebSocket support, low overhead. |
| Frontend | Vanilla JS + Leaflet | No build step; map library is mature and free. |
| Map tiles | OpenStreetMap | No API key, sufficient for personal use. |
| Routing | OSRM (public demo, optional self-host) | Free, good road network; fallback to free-polyline on failure. |
| Device I/O | `pymobiledevice3` Python API (in-process) | Low latency for joystick mode; avoids repeated CLI process spawn. |
| Tunnel | `pymobiledevice3 lockdown start-tunnel` subprocess (sudo) | iOS 17+ requires tunnel transport; no pure-Python sudo-free path. |
| Persistence | SQLite (single file) | Zero-setup, sufficient for favorites. |

## Architecture

```
┌─────────────────────────────────────────┐
│  Browser (Leaflet + OSM + Vanilla JS)   │
│  Right sidebar layout (all-in-one):     │
│   – top status bar (tunnel/device)      │
│   – map (left)                          │
│   – sidebar: mode tabs, controls,       │
│     speed, favorites list               │
└───────────────────┬─────────────────────┘
                    │  REST + WebSocket
┌───────────────────▼─────────────────────┐
│  FastAPI app (uvicorn, 127.0.0.1 only)  │
│  ├─ routes/          HTTP endpoints     │
│  ├─ ws/              WebSocket (live)   │
│  ├─ simulator/       engines (3 modes)  │
│  ├─ device/          DVT session mgr    │
│  ├─ routing/         OSRM client        │
│  ├─ storage/         SQLite DAO         │
│  └─ tunnel/          tunnel subprocess  │
│                       supervisor (sudo) │
└───────────────────┬─────────────────────┘
                    │  RemoteXPC (tunnel)
              ┌─────▼──────┐
              │  iPhone    │
              └────────────┘
```

### Module responsibilities

**`tunnel/`** — Supervises `sudo pymobiledevice3 lockdown start-tunnel` subprocess. Health-checks RSD every 5 s. Auto-restarts once on failure. Exposes `get_rsd()`.

**`device/`** — Manages `DvtSecureSocketProxyService` + `LocationSimulation` instances. Single public surface: `set_location(lat, lng)`, `clear_location()`. Handles known iOS 17 reconnect issue (#572) with retry-and-rebuild strategy.

**`simulator/`** — Three engines behind a shared `IEngine` interface (`start`, `stop`, `update`):
- `TeleportEngine` — one-shot, stateless.
- `WalkEngine` — interpolates along a resolved path at target speed (~1 Hz), applies jitter.
- `JoystickEngine` — maintains `(lat, lng, heading)`, 10 Hz tick, consumes WS input.

Only one engine runs at a time; mode switch serialized via `asyncio.Lock`.

**`routing/`** — OSRM HTTP client. Input: waypoint list + mode (`polyline` | `snap`). Output: polyline + distance + duration. Falls back to free polyline if snap fails (with user notice).

**`storage/`** — SQLite. Two tables: `favorite_locations (id, name, lat, lng, created_at)`, `favorite_routes (id, name, mode, waypoints_json, created_at)`.

**`routes/` + `ws/`** — FastAPI REST for commands + state; one WebSocket `/ws/position` pushing current simulated coordinates to the UI.

## Data Flow

### Teleport
```
UI click → POST /api/teleport {lat,lng}
        → TeleportEngine.set(lat,lng)
        → device.set_location(lat,lng)
        → ws.broadcast({lat,lng})
```

### Walk
```
UI submit → POST /api/walk/start {waypoints, mode, speed}
         → routing.resolve(waypoints, mode) → List[LatLng]
         → WalkEngine.run():
             for pt in interpolated_path(1Hz):
                 pt = apply_jitter(pt)
                 device.set_location(pt)
                 ws.broadcast(pt)
                 sleep(1 / rate)
```
Supports pause / resume / stop. Auto-stops at last waypoint.

### Joystick
```
Keyboard / UI joystick → WS {heading, speed_step}
                      → JoystickEngine (10 Hz tick):
                          current += heading × speed × dt
                          current = apply_jitter(current)
                          device.set_location(current)
                          ws.broadcast(current)
```
Keybindings (default): arrow keys / WASD for heading; space toggles walk / run / bike.

## UI Layout

Chosen: **Option A — right sidebar all-in-one**.

- **Top status bar**: tunnel / device / DVT chips (green/amber/red), device model + iOS version.
- **Map (left, main)**: Leaflet map, click to set waypoint or teleport target. Shows current simulated position as a live marker, planned path as a polyline.
- **Right sidebar** (fixed width, ~280 px):
  - Mode tabs: Teleport / Walk / Joystick.
  - Mode-specific controls (waypoints list, speed pills, Start / Stop).
  - Favorites section below (locations + routes). Click to apply, star to save, X to delete.
- **Joystick mode**: when active, replaces waypoint list with a virtual joystick + speed display.

## Error Handling

**Tunnel lifecycle**
- Not started automatically. User clicks Connect; UI surfaces that sudo password will be required.
- Password read via prompt field, passed to `sudo -S` via stdin, cleared from memory immediately.
- Supervisor pings RSD every 5 s; after 2 consecutive failures, auto-restart once; if that fails, prompt user to reconnect.
- On app shutdown (`atexit` + SIGINT/SIGTERM handler) the subprocess is terminated.

**Device detach / reattach**
- `usbmux` subscriber watches device events.
- Detach → engine stops, WS pushes `device_disconnected`, DVT session torn down.
- Reattach → if tunnel still alive, rebuild DVT session automatically (no new sudo prompt).

**DVT instability (issue #572)**
- Each `set_location()` wrapped in try/except. 3 consecutive failures → rebuild `DvtSecureSocketProxyService`. Another 3 failures → cold-restart tunnel.
- Walk/Joystick engines pause during reconnect and resume from last coordinate on success.

**Routing failures**
- OSRM timeout or error → user is notified (non-silent) and walk mode falls back to free-polyline with the fallback explicitly marked in the UI.

**Input validation**
- Latitude ∈ [-90, 90], longitude ∈ [-180, 180], speed ≤ 50 km/h.
- Teleport distance > 10 km from last position → UI warning dialog ("this may be detected as anomalous; continue?").

**Concurrency**
- At most one engine runs. Mode switch uses `asyncio.Lock`; `start(new)` awaits `stop(current)` atomically.

**Security**
- uvicorn binds 127.0.0.1 only.
- sudo password held as a local string, cleared right after `Popen` writes it; never logged or persisted.

## Anti-Cheat Scope

**In scope** — position jitter (±1–3 m) applied in Walk + Joystick modes only (not Teleport — jitter there adds no realism), speed noise (±10 %) in Walk mode, snap-to-road routing, speed cap (50 km/h), large-teleport confirmation.

**Out of scope** — anything not exposed through `pymobiledevice3` location simulation: step counter, barometer, motion sensors, device time, Wi-Fi / cell fingerprint. If the game cross-validates GPS against these, this tool cannot defeat that. This limitation is documented in the user-facing README.

## Testing Strategy

### Unit (pytest, fully mocked)
- `simulator/` — each engine with a spy `DeviceClient`; assert correct coordinate sequences, timing, jitter distribution (statistical test over 1000 samples).
- `routing/` — OSRM client happy/error paths via `respx`.
- `storage/` — CRUD on in-memory SQLite.

### Integration (no device)
- `device/` — fake RSD; verify reconnect state machine (3 failures → rebuild DVT; further failures → request tunnel restart).
- `tunnel/` — mock `subprocess`; verify health-check / restart / giveup state transitions.
- FastAPI routes + WS — `httpx.AsyncClient` + `websockets`; engines use mock device.

### Manual smoke (real iPhone, documented, not in CI)
`docs/manual-smoke.md` checklist covers: teleport accuracy, walk-500m on both routing modes, joystick continuity, unplug/replug recovery, tunnel kill/recover.

### Tooling & coverage
- `pytest`, `pytest-asyncio`, `respx`, `coverage`.
- Targets: `simulator/` ≥ 90 %, `device/` ≥ 80 %, `routing/` `storage/` ≥ 85 %, overall ≥ 80 %.
- CI runs unit + integration only (no device required).

### Not tested
- Leaflet frontend interactions — covered by manual smoke.
- `pymobiledevice3` internals — treated as black box.

## Open Questions / Known Risks

1. **pymobiledevice3 API drift** — `LocationSimulation` import path or signature may change between releases. Mitigation: pin exact version in `pyproject.toml` and include one integration test that fails loudly on API mismatch.
2. **Issue #572 may intensify on new iOS point-releases** — if the reconnect strategy becomes insufficient, consider falling back to CLI-per-call (slower) for affected versions.
3. **OSRM public demo** may rate-limit personal heavy use — provide a `.env` switch to self-host later.
4. **MHN Terms of Service** — this tool is for personal / educational use on the user's own device. Use at your own risk; the project should carry a clear disclaimer in the README.

## File / Directory Skeleton (proposed)

```
mhn-walker/
├── pyproject.toml
├── README.md
├── docs/
│   ├── manual-smoke.md
│   └── superpowers/specs/2026-04-16-mhn-walker-design.md  ← this file
├── src/mhn_walker/
│   ├── __main__.py              # uvicorn entrypoint
│   ├── app.py                   # FastAPI app + lifespan
│   ├── config.py
│   ├── tunnel/
│   │   ├── supervisor.py
│   │   └── sudo.py
│   ├── device/
│   │   ├── client.py            # DVT + LocationSimulation wrapper
│   │   └── reconnect.py
│   ├── simulator/
│   │   ├── base.py              # IEngine
│   │   ├── teleport.py
│   │   ├── walk.py
│   │   ├── joystick.py
│   │   └── jitter.py
│   ├── routing/
│   │   └── osrm.py
│   ├── storage/
│   │   ├── db.py
│   │   └── favorites.py
│   ├── routes/
│   │   ├── teleport.py
│   │   ├── walk.py
│   │   ├── joystick.py
│   │   └── favorites.py
│   └── ws/
│       └── position.py
├── web/                         # static frontend
│   ├── index.html
│   ├── app.js
│   └── style.css
└── tests/
    ├── unit/
    └── integration/
```
