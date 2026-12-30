# ICS Cyber Range

A Docker-based ICS cyber range for controlled, isolated experimentation:
a simulated industrial process (tank + PLC + HMI), full IT/OT
monitoring (Zeek, Wazuh, Elasticsearch/Kibana), and a SOAR layer
(Shuffle) — all on isolated Docker networks. No real systems are
targeted; everything here runs against containers on your own machine.

Read **[ARCHITECTURE.md](./ARCHITECTURE.md)** for what everything does
and why — this file is just setup/run instructions. It also has a
"Design Decisions and Flagged Ambiguities" section (§5) worth reading
before your first run; a few things (Wazuh/HMI/PLC configuration
specifically) need one-time manual steps that can't live in a compose
file.

Current notes doc: https://docs.google.com/document/d/141xxb9RgKmWlHbpzVuP-UmpxE4o0w4NF7yviaH_QQBU/edit?usp=sharing

---

## Prerequisites (both platforms)

- **Docker Desktop**, a recent version, with **Compose v2** (bundled
  with Docker Desktop by default — check with `docker compose version`;
  if you only have `docker-compose` with a hyphen, that's the old v1
  binary and some syntax in this repo's `docker-compose.yml`, like
  `profiles:`, won't work).
- **At least 6-8 GB of RAM allocated to Docker itself**, not just free
  on your machine. This range runs two search-engine-family services
  (Elasticsearch and Shuffle's OpenSearch) plus Wazuh, Zeek, and
  everything else — the Docker Desktop *default* memory allocation
  (often 2 GB) will not be enough and Elasticsearch/OpenSearch will
  crash-loop. See platform-specific steps below.
- Git.

**Apple Silicon (M1/M2/M3/M4) and Windows-on-ARM note:** most images
here (Wazuh, the OpenPLC build, Kali) are published for `linux/amd64`
only. Docker Desktop will run them through emulation on ARM hosts —
it works, but expect noticeably slower builds/boot times, especially
for the OpenPLC image (which compiles from source). This is a real
limitation, not a config error, if `docker compose up` seems to hang
on `plc` or `wazuh-manager` for several minutes on Apple Silicon.

---

## macOS setup

1. Install [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop/).
2. **Allocate resources:** Docker Desktop → Settings → Resources →
   Advanced. Set Memory to at least 6 GB (8 GB+ recommended if your
   Mac has 16 GB or more), CPUs to at least 4. Apply & Restart.
3. Clone the repo anywhere normal (`~/dev`, etc.) — macOS's filesystem
   works fine with Docker Desktop's bind mounts, no special path
   handling needed.
4. Continue with **"First run,"** below.

## Windows setup

1. Install **WSL2** first if you haven't
   (`wsl --install` in an admin PowerShell, then reboot).
2. Install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/)
   and make sure **"Use the WSL 2 based engine"** is enabled (Settings
   → General). This matters — the older Hyper-V backend is slower and
   some of the networking behavior this range depends on (see
   ARCHITECTURE.md §5.4) is more predictable under WSL2.
3. **Allocate resources:** with the WSL2 backend, Docker Desktop reads
   memory/CPU limits from a `.wslconfig` file rather than its own
   Resources tab. Create/edit `%UserProfile%\.wslconfig`:
   ```ini
   [wsl2]
   memory=8GB
   processors=4
   ```
   Then `wsl --shutdown` from PowerShell and restart Docker Desktop.
4. **Clone the repo inside the WSL2 filesystem, not on the Windows
   `C:\` drive.** e.g. from a WSL2 terminal (Ubuntu, etc.):
   ```bash
   cd ~
   git clone <this-repo-url>
   ```
   Cloning onto `/mnt/c/...` and bind-mounting from there works but is
   **significantly slower** (every file access crosses the Windows/
   Linux boundary) — Elasticsearch in particular will feel sluggish.
   Do all your `docker compose` commands from inside the WSL2 shell,
   in that WSL2-native path.
5. **Line endings:** before cloning, set
   `git config --global core.autocrlf false` (or `input`). This repo
   contains config files (`.zeek`, `.conf`, `.st`) that are parsed by
   Linux tooling inside containers — if Git rewrites their line
   endings to CRLF on checkout, some of those parsers will choke on
   the stray `\r`. If you already cloned with the default Windows
   `autocrlf=true`, re-clone after fixing the setting rather than
   trying to fix line endings after the fact.
6. Continue with **"First run,"** below — run all commands from your
   WSL2 terminal, not PowerShell/cmd.exe.

---

## First run

All commands below are the same on macOS and WSL2/Linux — this is the
point of running everything through Docker.

```bash
cd ICS-Exploitation-Capstone-2026

# Review .env — it ships with obvious placeholder credentials
# (changeme_*). Fine for local lab use as-is; change them if you'll
# run this anywhere less isolated.
```

### 1. Bring up storage first, and bootstrap Kibana's credential

Elasticsearch needs to be healthy before anything downstream, and
Kibana's built-in `kibana_system` user needs its password set once —
`$ELASTIC_PASSWORD` bootstraps the `elastic` superuser automatically,
but there's no environment variable that sets `kibana_system`'s
password to match (see ARCHITECTURE.md §5.10):

```bash
docker compose up -d elasticsearch
# wait for it to report healthy:
docker compose ps elasticsearch    # STATUS should say "healthy"

# set kibana_system's password to match .env's KIBANA_SYSTEM_PASSWORD:
docker compose exec elasticsearch curl -s -u elastic:changeme_elastic \
  -X POST http://localhost:9200/_security/user/kibana_system/_password \
  -H 'Content-Type: application/json' \
  -d '{"password":"changeme_kibana"}'
```
(Substitute your actual `.env` values if you changed the defaults.)

### 2. Bring up everything else

```bash
docker compose up -d
```

First run will take a while — the `plc` service builds OpenPLC from
source, and every other image is pulled fresh. Subsequent
`docker compose up -d` runs are fast.

### 3. Check it's all up

```bash
docker compose ps
```

Then open **`http://localhost:8080`** (the admin UI, or whatever you
set `ADMIN_UI_PORT` to) — it links out to every console. Individually:

| Console | Default URL | Notes |
|---|---|---|
| Admin UI | http://localhost:8080 | Start here |
| Kibana | http://localhost:5601 | Login: `elastic` / your `.env` password |
| Shuffle | http://localhost:3443 | First run prompts you to create an admin account |
| HMI (FUXA) | http://localhost:1881 | Empty until you finish the PLC setup below |
| PLC web UI (OpenPLC) | http://localhost:8081 | Login: `openplc` / `openplc` — **change this** |
| Controller status | http://localhost:9000/status | JSON health snapshot |

### 4. Finish the manual PLC setup

The PLC's control program and its link to the process simulator are
**not** automated (OpenPLC has no compose/env-driven way to do this —
see ARCHITECTURE.md §5.5-5.6). This is a five-step, ten-minute
one-time setup through the PLC's web UI at `http://localhost:8081`
(full details/rationale in **`ics/plc/README.md`**). Until you do
this, the HMI will show a PLC with no live data.

1. Log in with `openplc` / `openplc` and change the password
   immediately under **Settings**.
2. **Programs → Add new program** — upload
   `ics/plc/programs/tank_control.st` and compile it.
3. **Hardware** — select **"Generic Linux"**.
4. **Settings → Enable Modbus Server**.
5. **Slave Devices → Add new device** — Device Type
   **"Generic Modbus TCP Device"**, IP **`172.30.0.10`** (the pinned
   `process-simulator` IP — the hostname will *not* resolve here),
   port `502`. Leave Discrete Inputs / Input Registers / Holding
   Registers-Write at size `0`. Set Coils: start `0`, size `2`
   (`%QX100.0`/`%QX100.1` — PumpIn/PumpOut); Holding Registers - Read:
   start `0`, size `1` (`%IW100` — TankLevel).

### 5. Poke around

```bash
# Easiest way to watch the tank level: process-simulator logs it every
# tick (e.g. "tank_level=50.0% inflow=False outflow=False"):
docker compose logs -f process-simulator

# Jump into the engineer workstation:
docker compose exec engineer-workstation bash

# Or read the tank level (holding register 0) and pump coils (0/1)
# directly over Modbus TCP on demand — process-simulator has no
# host-published port, so this only works from a container on ics_net
# (engineer-workstation or attacker), using its pinned IP:
docker compose exec engineer-workstation python3 -c "
from pymodbus.client import ModbusTcpClient
client = ModbusTcpClient('172.30.0.10', port=502)
client.connect()
level = client.read_holding_registers(0, count=1, slave=1).registers[0]
inflow, outflow = client.read_coils(0, count=2, slave=1).bits[:2]
print(f'Tank level: {level/10:.1f}%  inflow={inflow}  outflow={outflow}')
client.close()
"

# Jump into the attacker box (idle, no scripts included yet):
docker compose exec attacker bash
```

---

## Stopping / resetting

```bash
docker compose down          # stop and remove containers, keep data
docker compose down -v       # also delete named volumes (Wazuh/Shuffle/
                              # OpenPLC/FUXA internal state) — NOT the
                              # ./data/ bind mounts, which you'd rm -rf
                              # yourself if you want a truly clean slate
```

To run the alternate HMI (ScadaBR) alongside or instead of FUXA, see
`ics/hmi/README.md`.

---

## Troubleshooting

- **Elasticsearch/OpenSearch container keeps restarting / exits
  immediately.** Almost always insufficient memory allocated to
  Docker — see the resource-allocation steps above. Check with
  `docker compose logs elasticsearch`; a `max virtual memory areas
  vm.max_map_count [...] is too low` error means you also need to
  raise `vm.max_map_count` — on Docker Desktop this is handled inside
  its Linux VM automatically in recent versions, but if you hit it:
  `docker run --rm --privileged --pid=host justincormack/nsenter1 sysctl -w vm.max_map_count=262144`.
- **Elasticsearch fails to start with a permission error on its data
  directory.** Bind-mounted `./data/siem` needs to be writable by the
  container's internal UID. On macOS/Windows (Docker Desktop's VM)
  this is usually transparent; if you hit it anyway, the lab-only
  escape hatch is `chmod -R 777 ./data/siem`.
- **A port is already in use.** Change the relevant `*_PORT` value in
  `.env` and re-run `docker compose up -d` — nothing else needs to
  change.
- **`plc` build is very slow or fails.** It compiles OpenPLC from
  source on first build (see `ics/plc/Dockerfile`) — this is slow
  under emulation on ARM Macs (see the Apple Silicon note above), and
  will break outright if upstream's `master` branch has a breaking
  change. Pin `OPENPLC_GIT_REF` in `.env` to a known-good commit once
  you've confirmed one builds.
- **HMI shows no live tank data.** You haven't finished the manual PLC
  setup yet — see step 4 above / `ics/plc/README.md`.

For anything architectural ("why does X talk to Y," "what would I need
to change to swap Z"), see `ARCHITECTURE.md`.
