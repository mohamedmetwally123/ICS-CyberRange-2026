# PLC service (OpenPLC Runtime v3)

## What this is

[OpenPLC](https://github.com/thiagoralves/OpenPLC_v3) is a real,
IEC 61131-3 PLC runtime — it compiles and executes an actual control
program (Structured Text / ladder), not a canned Modbus register
simulator. That's the point: attacks against this service are attacks
against real PLC behavior (program upload, Modbus server, remote I/O
polling), the same as they would be against a Siemens/Allen-Bradley/
Schneider unit.

This container is built directly from OpenPLC's upstream source (there
is no official pre-built Docker Hub image), pinned via `OPENPLC_GIT_REF`
in the top-level `.env` (default `master`). **Pin this to a specific
commit SHA once you've confirmed a build works**, since `master` is a
moving target and could change under you.

Note: as of this writing, upstream OpenPLC has begun pointing users at
a v4 runtime as the successor to v3. v3 was used here because it's
better documented and has a larger base of existing ICS-range
tutorials/write-ups to draw attack scenarios from — re-evaluate this
choice if v4 matures before your later phases.

## Manual setup required after first boot (cannot be automated in compose)

OpenPLC's program-loading and remote-I/O behavior is inherently a
runtime, web-UI-driven action — there is no config file or API call in
this v1 build that does it for you. After `docker compose up -d plc`:

1. Open the PLC web UI at `http://localhost:${PLC_WEBUI_PORT}` (default
   `8081`). First login is `openplc` / `openplc` — **change this
   immediately** in Settings (there's no env var for it; OpenPLC stores
   it in its SQLite DB on the `openplc_data` volume).
2. Go to **Programs → Add new program**, upload
   `/webserver/st_files_default/tank_control.st` (baked into the image;
   also present in this repo at `ics/plc/programs/tank_control.st`),
   and compile it. Compile errors here usually mean the upstream
   `install.sh docker` build didn't produce a working `matiec`
   toolchain — check the build logs.
3. Go to **Hardware** and set it to compile against **"Generic Linux"**
   or the ESP32/user-defined layout that exposes `%IW0`, `%QX0.0`, and
   `%QX0.1` matching the program above.
4. Go to **Settings → Enable Modbus Server** so the PLC exposes its
   memory over Modbus TCP on 502 for the HMI to poll.
5. Go to **Slave Devices → Add new device**, set **Device Type** to
   **"Generic Modbus TCP Device"** (not a serial/Arduino type — this is
   a TCP slave), IP Address **`172.30.0.10`** (`process-simulator`'s
   pinned IP — see below, **do not** use the `process-simulator`
   hostname here), port `502`. Leave Discrete Inputs, Input Registers,
   and Holding Registers - Write all at size `0` (unused), and set:
   - Coils: start `0`, size `2` — the PLC will write these from
     `%QX100.0` (PumpIn) / `%QX100.1` (PumpOut)
   - Holding Registers - Read: start `0`, size `1` — the PLC will read
     this into `%IW100` (TankLevel)

   **Addresses start at 100, not 0**: OpenPLC v3 reserves
   `%IW0-99`/`%QX0.0-99.x` for local hardware I/O and assigns remote
   Slave Device points (this one) starting at 100 — the "Add new
   device" page shows this live in its section headers
   (`%QX100.0`, `%IW100`, etc.) before you even save. `tank_control.st`
   is written to match this (`%IW100`/`%QX100.0`/`%QX100.1`) — if you
   write your own program instead, use the addresses OpenPLC actually
   shows you on that page, not `%IW0`/`%QX0.0`/`%QX0.1`.

   **Why the IP literal, not the hostname:** OpenPLC v3's Slave Device
   polling uses `libmodbus`, which requires a literal IP and does not
   resolve Docker DNS names — entering `process-simulator` here fails
   immediately with a `libmodbus` "Invalid argument" connection error,
   endlessly retrying. `process-simulator` is pinned to `172.30.0.10`
   in `docker-compose.yml`/`.env` (`PROCESS_SIMULATOR_IP`) specifically
   so this address stays valid across rebuilds — see `ARCHITECTURE.md`
   §5.11.

Until step 5 is done, the PLC's logic runs against whatever `%IW0`
happens to hold locally (0) — it will not reflect the simulated tank.
**This is flagged in ARCHITECTURE.md as an open item** — if your team
wants this fully automated (e.g. by scripting OpenPLC's internal
SQLite DB or its HTTP endpoints at container start), that's a
reasonable phase-2 improvement but wasn't done here to avoid depending
on OpenPLC internals that could change across versions.

## Ports

| Port | Protocol | Purpose |
|---|---|---|
| 8080 (host: `PLC_WEBUI_PORT`) | HTTP | Web UI: program upload, hardware/slave-device config |
| 502 | Modbus TCP | PLC acting as Modbus **server** for the HMI (and for attacker probing) |

The PLC also acts as a Modbus TCP **client** against
`process-simulator:502` once step 5 above is done — that's outbound,
so it needs no published port.
