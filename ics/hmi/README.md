# HMI service — FUXA vs ScadaBR

## Requirement

The HMI needed to be a real tag-based read/write control screen, not a
read-only telemetry dashboard — the same class of tool a plant
operator would actually use to start/stop pumps and acknowledge
alarms, since that's what makes attacks against it (unauthorized
setpoint changes, spoofed operator actions) meaningful to study.

## Candidates considered

**[FUXA](https://github.com/frangoteam/FUXA)** (frangoteam) — Node.js/
Angular, actively maintained, Modbus TCP/RTU + S7 + OPC-UA + BACnet
client support, a modern drag-and-drop screen editor, real tag-based
read/write bindings, alarms, and trends. Official Docker image
(`frangoteam/fuxa`) published straight from the project.

**[ScadaBR](https://sourceforge.net/projects/scadabr/)** — a Brazilian
fork of the older Mango Automation platform, Java/Tomcat-based. Also
Modbus-capable with real read/write points, and has a longer track
record in Latin American academic ICS-security literature. Development
is much slower/more sporadic than FUXA's, the UI is dated, it's a
heavier JVM/Tomcat footprint, and — notably — there is no actively
maintained official Docker image, only scattered community WAR builds
of uncertain provenance.

## Decision: FUXA (default)

FUXA is the default for this range:

- Actively maintained with an official, versioned Docker image — lower
  risk of the image silently disappearing or shipping something
  untrusted.
- Lighter container (Node.js) than a JVM+Tomcat stack.
- Genuine tag-based read/write, not just visualization, which is the
  hard requirement here.
- A clean HTTP/WebSocket API of its own, useful later if the
  experiment controller needs to script HMI-side actions (e.g.
  simulating an operator response) rather than only PLC-side ones.

ScadaBR is kept in the repo as a structured, ready-to-finish
alternative (`ics/hmi/scadabr/`) specifically so the "swap the HMI
without touching the rest of the range" requirement is real and not
just a claim — see below.

## First-run setup

FUXA has no environment-variable-driven credential bootstrap — like
OpenPLC, its user/security configuration is a one-time step through
its own web UI, not something `docker-compose.yml` can set for you:

1. Open `http://localhost:${HMI_PORT}` (default `1881`).
2. By default FUXA's security is off (anyone can view/edit). Go to
   **Settings → Security** to enable authentication and create an
   admin user/password if you want the HMI itself access-controlled
   — worth doing before any attack scenario that specifically targets
   HMI credentials.
3. Add a Modbus TCP device pointing at `plc` (its Docker DNS name)
   port `502`, and add tags matching the register map in
   `ics/process-simulator/README.md` (holding register 0 = tank
   level, coils 0/1 = pump commands) to build a live tank screen.

## How to swap

Because both live behind the same interface contract (Modbus TCP
client against `plc:502`, web UI on a single port, tag config on its
own volume), swapping is a compose-level change only:

1. Finish `ics/hmi/scadabr/Dockerfile` (drop in a verified `scadabr.war`
   — see the comments in that file).
2. In `docker-compose.yml`, either:
   - run both side by side: `docker compose --profile scadabr up scadabr`
     (it's already defined, just not started by default), or
   - fully swap: remove/comment the `hmi` (FUXA) service block and
     drop the `profiles: ["scadabr"]` line from the `scadabr` block so
     it starts by default instead.
3. Nothing in `monitoring/`, `siem/`, or `ics/plc` needs to change —
   both HMIs talk to the PLC the same way (Modbus TCP client), and
   neither is a dependency of anything else in the range.
