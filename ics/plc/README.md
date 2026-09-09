# PLC service (OpenPLC Runtime v4)

## What this is

[OpenPLC](https://github.com/Autonomy-Logic/openplc-runtime) is a
real, IEC 61131-3 PLC runtime — it compiles and executes an actual
control program (Structured Text / ladder), not a canned Modbus
register simulator. That's the point: attacks against this service are
attacks against real PLC behavior (program upload, Modbus server,
remote I/O polling), the same as they would be against a
Siemens/Allen-Bradley/Schneider unit.

This container was previously built from `thiagoralves/OpenPLC_v3`
(compiled from source at build time). That repo was **archived by
upstream in April 2026** and is no longer maintained; the project has
moved to a new v4 runtime maintained by Autonomy-Logic. This service
now pulls Autonomy-Logic's **official prebuilt image**
(`ghcr.io/autonomy-logic/openplc-runtime`), pinned via
`OPENPLC_RUNTIME_VERSION` in the top-level `.env` (default `latest`).
Since it's a prebuilt image rather than a from-source compile, the
build is fast and no longer depends on Debian's apt mirrors or a
GitHub clone succeeding — pin `OPENPLC_RUNTIME_VERSION` to a specific
tag once you've confirmed a version works, for the same reason `.env`
pins every other image version.

## This is architecturally different from v3 — read this before you look for a web UI

v3 had a browser-based web UI on port 8080 for everything: login,
program upload/compile, hardware config, Modbus slave-device setup.
**v4 has no web UI at all.** Instead:

- The runtime exposes an HTTPS REST API on **8443** (`PLC_API_PORT` in
  `.env`), authenticated with JWT. **Do not open
  `https://localhost:${PLC_API_PORT}` in a browser** — there's nothing
  there for a human to look at.
- All programming, compiling, and deploying happens through the
  **OpenPLC Editor** — a separate **desktop application**
  ([Autonomy-Logic/openplc-editor](https://github.com/Autonomy-Logic/openplc-editor)),
  which you install on your own machine (not inside a container), point
  at `https://localhost:${PLC_API_PORT}`, and use to write/compile the
  IEC 61131-3 program and push it to the running container.
- **Every team member who needs to touch the PLC's program needs the
  Editor app installed locally.** This is a real workflow change from
  v3, where anyone with a browser could do it — flag this to the team.

## Manual setup required after first boot (cannot be automated in compose)

Same underlying constraint as v3 — OpenPLC's program-loading is
inherently a runtime, Editor-driven action, and there's no compose/env
mechanism that does it for you — but the mechanism is now the desktop
Editor instead of a browser:

1. Install the OpenPLC Editor desktop app on your machine (see its
   [releases page](https://github.com/Autonomy-Logic/openplc-editor/releases)).
2. `docker compose up -d plc`, then in the Editor, connect to
   `https://localhost:${PLC_API_PORT}` (default `8443`) and complete
   whatever first-run auth the Editor prompts for.
3. Recreate the starter control program from
   `ics/plc/programs/tank_control.st` **as a new Editor v4 project** —
   the raw `.st` file is kept in this repo as reference logic only; it
   was written for v3's toolchain (`matiec`) and has not been verified
   to import cleanly into v4's project format / STruCpp toolchain. The
   logic itself (hysteresis on `%IW0`, driving `%QX0.0`/`%QX0.1`) is
   still what you want — see the file's comments for the I/O mapping.
4. In the Editor's Modbus/communication configuration, set up:
   - The PLC as a Modbus **slave/server** (so `hmi` can poll it).
   - A Modbus **remote device** pointed at `process-simulator`'s
     Docker DNS name, port `502`, mapped the same way as documented in
     the `.st` file: holding register 0 → `%IW0` (TankLevel), coils
     0/1 written from `%QX0.0`/`%QX0.1` (PumpIn/PumpOut).
5. Compile and deploy from the Editor. This pushes the compiled
   program to the container over the REST API.

Until step 5 is done, there is no logic running in the PLC at all.

**Open item, unconfirmed:** whether program upload/Modbus config can
be scripted directly against the REST API (bypassing the Editor GUI)
for reproducible, headless setup — the documented flow is
Editor-driven only. If your team needs a fresh `docker compose up` to
come up fully configured without a human running the Editor by hand,
investigate the REST API endpoints the Editor calls
(`/api/upload-file`, `/api/compilation-status`, etc.) before relying
on this for anything automated (e.g. CI, a grading harness).

**Also unconfirmed:** the default Modbus TCP port v4 listens/dials on
— v3 defaulted to 502 and this was hardcoded in `docker-compose.yml`'s
Modbus expectations elsewhere in the range (HMI, process-simulator);
confirm v4 uses the same default (or set it explicitly in the Editor)
before assuming HMI polling works out of the box.

## Ports

| Port | Protocol | Purpose |
|---|---|---|
| 8443 (host: `PLC_API_PORT`) | HTTPS | REST API — OpenPLC Editor connects here for program upload/compile/deploy and start/stop. **No browser UI.** |
| 502 | Modbus TCP | PLC acting as Modbus **server** for the HMI (and for attacker probing), once configured in the Editor |

The PLC also acts as a Modbus TCP **client** against
`process-simulator:502` once the Editor-side remote-device config
above is done — that's outbound, so it needs no published port.
