# ICS Cyber Range — Architecture

This document explains how every piece of the range fits together: what
each service does, which network(s) it's on, what protocol it speaks to
which other service, what interface a replacement for it would need to
implement, and every place a judgment call was made that you should
sanity-check before relying on this for a graded deliverable or a demo.

Scope of this pass: **range infrastructure only**. No attack scripts,
exploit code, or SOAR playbooks are included — those are phase 2, built
once every team member can bring this base range up locally.

---

## 1. Network topology

```
                    mgmt_net (172.20.0.0/24)
        ┌─────────────────────────────────────────────────────────┐
        │                                                         │
        │  elasticsearch   kibana        wazuh-manager ──┐        │
        │  admin-ui        controller    shuffle-backend │        │
        │                                 shuffle-frontend│        │
        │                                 shuffle-database│        │
        │                                                 │        │
        └─────────────────────────────────────────────────┼────────┘
                                                            │ (multi-homed,
                                                            │  see §5.2)
                    ics_net (172.30.0.0/24)                │
        ┌─────────────────────────────────────────────────┼────────┐
        │                                                  │        │
        │  engineer-workstation   hmi (FUXA)                │        │
        │  attacker (Kali)         │                        │        │
        │        │                 ▼                        │        │
        │        │               plc (OpenPLC) ◄── Zeek shares      │
        │        │                 │  ▲            this container's │
        │        │                 │  │            network namespace│
        │        └─────────────────┤  └── process-simulator          │
        │                          │       (Modbus slave/"plant")    │
        └──────────────────────────┼──────────────────────────┬─────┘
                                    │ (Zeek: netns-shared,      │
                                    │  no ics_net IP of its own)│ (multi-homed,
                                    │                           │  see §5.3)
                    mon_net (172.40.0.0/24)                     │
        ┌───────────────────────────────────────────────────────┼─┐
        │                                                        │ │
        │   zeek (writes to shared volume, not the network)      │ │
        │   rsyslog ◄──────────────────────────────────────────────┘
        │   filebeat ───────────────────────────────────────────► mgmt_net
        │                                                        │
        └────────────────────────────────────────────────────────┘
```

Docker Compose creates each network as an isolated bridge — a
container only reaches another container if both are attached to a
shared network. Three services are **deliberately multi-homed** across
two networks to make the telemetry pipeline actually work; each is
called out below and in "Design Decisions."

**Service discovery is by Docker DNS name (the `container_name` /
service key), not by static IP.** The subnets above exist to give each
segment a clean, predictable CIDR for firewall/IDS rules and for
reasoning about the topology — no container is pinned to a specific
address inside its subnet. If you want deterministic IPs (e.g. to
write Zeek/Wazuh rules that match on a specific attacker or PLC
address), see Design Decision #11.

---

## 2. Service inventory

| Service | Subdirectory | Network(s) | Listens on | Talks to |
|---|---|---|---|---|
| `elasticsearch` | `storage/elasticsearch` | mgmt_net | 9200/tcp (HTTP) | — |
| `kibana` | `storage/kibana` | mgmt_net | 5601/tcp (HTTP) | elasticsearch:9200 |
| `wazuh-manager` | `siem/wazuh-manager` | mgmt_net, mon_net | 1514/tcp, 1515/tcp, 55000/tcp, 514/udp | — |
| `shuffle-database` | `soar/shuffle-database` | mgmt_net | 9200/tcp (internal) | — |
| `shuffle-backend` | `soar/shuffle-backend` | mgmt_net | 5001/tcp | shuffle-database:9200, Docker socket |
| `shuffle-frontend` | `soar/shuffle-frontend` | mgmt_net | 80/tcp, 443/tcp | shuffle-backend:5001 |
| `admin-ui` | `admin-ui` | mgmt_net | 80/tcp (HTTP) | — (static links only) |
| `controller` | `controller` | mgmt_net | 9000/tcp (HTTP) | elasticsearch:9200, wazuh-manager:55000, shuffle-backend:5001 |
| `engineer-workstation` | `ics/engineer-workstation` | ics_net | — (idle client) | plc:502, hmi:1881 (manually, via exec) |
| `plc` | `ics/plc` | ics_net | 502/tcp (Modbus server), 8080/tcp (web UI) | process-simulator:502 (as Modbus client, once configured) |
| `hmi` | `ics/hmi/fuxa` | ics_net | 1881/tcp (HTTP) | plc:502 (as Modbus client) |
| `scadabr` *(alt HMI, not started by default)* | `ics/hmi/scadabr` | ics_net | 8080/tcp (HTTP) | plc:502 (as Modbus client) |
| `process-simulator` | `ics/process-simulator` | ics_net (pinned to `172.30.0.10`, see §5.11) | 502/tcp (Modbus server) | — |
| `attacker` | `ics/attacker` | ics_net | — (idle) | anything on ics_net |
| `zeek` | `monitoring/zeek` | *(shares `plc`'s netns — see §5.4)* | — | writes to shared volume only |
| `rsyslog` | `monitoring/rsyslog` | ics_net, mon_net | 514/udp, 514/tcp | wazuh-manager:514/udp |
| `filebeat` | `monitoring/filebeat` | mon_net, mgmt_net | — | elasticsearch:9200 |

---

## 3. Per-service detail

### 3.1 Storage — Elasticsearch + Kibana (`storage/`)

The range's single telemetry warehouse and dashboarding layer. Every
log source in the range (Wazuh alerts/archives, raw syslog, Zeek
network logs) ends up here via Filebeat, indexed as
`ics-range-<source>-<date>`.

**Replacement interface:** Elasticsearch must accept HTTP on 9200
speaking the Elasticsearch/OpenSearch bulk-index API with basic auth
(`elastic` user). Kibana must read from whatever's in
`$ELASTICSEARCH_HOSTS` and serve a UI on 5601.

### 3.2 SIEM — Wazuh manager (`siem/wazuh-manager`)

Runs Wazuh's detection **engine** only (no bundled indexer/dashboard —
see Design Decision #1). It:

- Accepts Wazuh agent traffic on 1514/tcp (data) and 1515/tcp
  (enrollment) — not pre-enrolled with any host in this pass, see
  Design Decision #7.
- Accepts syslog on 514/udp from `rsyslog` and runs it through Wazuh's
  decoders/rules to generate alerts.
- Writes `alerts.json` / `archives.json` under `/var/ossec/logs`,
  which Filebeat tails and ships to Elasticsearch.
- Serves its REST API on 55000/tcp for the controller / Shuffle to
  query.

**Replacement interface:** accept syslog on 514/udp, optionally accept
Wazuh-protocol agents on 1514/1515, and produce a JSON-lines alert
stream under a path Filebeat can be pointed at (or ship directly to
Elasticsearch itself, which would let you drop it from
`monitoring/filebeat/config/filebeat.yml`).

### 3.3 SOAR — Shuffle (`soar/`)

Three containers mirroring Shuffle's own reference compose file:
`shuffle-database` (an OpenSearch instance holding Shuffle's own
workflow/execution state — unrelated to the range's Elasticsearch, see
Design Decision #1), `shuffle-backend` (API + workflow engine),
`shuffle-frontend` (web UI). **Orborus (the workflow execution worker)
is intentionally not included** — see Design Decision #8.

`shuffle-backend`'s connection to `shuffle-database` needs two things
that are easy to omit and fail in confusing ways if you do:
`SHUFFLE_OPENSEARCH_SKIPSSL_VERIFY=true` (OpenSearch's self-signed
demo cert is only valid for `node-0.example.com`/`localhost`, not the
Docker DNS name `shuffle-database` — full TLS verification fails with
an x509 hostname mismatch), and `SHUFFLE_OPENSEARCH_USERNAME` /
`SHUFFLE_OPENSEARCH_PASSWORD` (`shuffle-database` has security
enabled with `$SHUFFLE_OPENSEARCH_ADMIN_PASSWORD`; without credentials
the backend gets a plain-text 401 body it can't JSON-parse, logged as
a cryptic `invalid character 'U' looking for beginning of value`).
Both are set in `docker-compose.yml`'s `shuffle-backend` block.

**Replacement interface:** whatever you swap in needs to (a) accept
webhook triggers so Wazuh/the controller can kick off a playbook, and
(b) provide a UI or API for the team to author playbooks. Nothing else
in the range depends on Shuffle's internals.

### 3.4 Admin UI (`admin-ui`)

A single static page (nginx + `envsubst` templating from `.env` values)
linking out to Kibana, Shuffle, the HMI, the PLC web UI, and the
controller's status endpoint. Not a proxy, not an auth layer — just a
bookmark page so a new team member has one URL to start from.

### 3.5 Experiment controller (`controller`)

**v1 scope is a health-check skeleton, not an attack orchestrator** —
see the project's stated scope. It's a small Flask app that polls
Elasticsearch, the Wazuh API, and Shuffle every 30s, writes a JSON
snapshot to `./data/results/status.json`, and serves the same snapshot
over `GET /status`. This establishes the one place phase-2 attack
scripting will live, without building ahead of what was asked for.

**Replacement interface:** none of the other services depend on the
controller. Anything that serves `GET /status` as JSON and writes to
`/data/results` is compatible with the admin-ui link and the stated
data-persistence layout.

### 3.6 Engineer workstation (`ics/engineer-workstation`)

A plain client box on `ics_net` (Python + `pymodbus` + basic network
tools) for the team to `docker exec -it engineer-workstation bash`
into and interact with the PLC/HMI the way an engineer would from the
command line. It runs no server process and nothing depends on it —
freely replaceable with any tooling image, or extended later with a
GUI (VNC/noVNC) if the team wants a truer "workstation" feel.

### 3.7 PLC — OpenPLC Runtime v3 (`ics/plc`)

A real IEC 61131-3 PLC runtime (compiles and executes actual
Structured Text logic), not a canned register simulator — see
`ics/plc/README.md` for the full picture, including the **manual
post-boot steps required** (program upload/compile, enabling the
Modbus server, and configuring `process-simulator` as a polled remote
slave device). A starter control program
(`ics/plc/programs/tank_control.st`) is included and baked into the
image, but is not auto-loaded — OpenPLC has no compose/env-driven way
to do that.

**Replacement interface:** expose a Modbus TCP **server** on 502 for
the HMI to poll, and (optionally, to keep the process-simulator
integration working) act as a Modbus TCP **client** against
`process-simulator:502` reading holding register 0 and writing coils
0-1 per the register map in `ics/process-simulator/README.md`. Serve
*some* web UI on 8080 if you want the admin-ui link to keep working
(not a hard requirement — nothing else depends on it).

### 3.8 HMI — FUXA (default) / ScadaBR (alternate) (`ics/hmi/`)

Real tag-based read/write screens (not a read-only dashboard) via
Modbus TCP client against the PLC. See `ics/hmi/README.md` for the
full FUXA vs. ScadaBR writeup and the swap procedure — short version:
FUXA is the default because it's actively maintained with an official
Docker image and a lighter footprint; ScadaBR is kept as a structured,
half-finished alternative (Tomcat base ready, WAR intentionally not
bundled — see Design Decision #9) to prove the swap path is real.
Like OpenPLC, FUXA's security/tag configuration is a one-time manual
step through its own web UI on first run (no env-var bootstrap exists
for it) — see `ics/hmi/README.md` "First-run setup."

**Replacement interface:** Modbus TCP client against `plc:502` with
read **and** write tag bindings, serving a web UI on whatever port you
map in `.env`.

### 3.9 Process simulator (`ics/process-simulator`)

The "physical plant": a simulated water tank exposed as a Modbus TCP
**slave**, polled by the PLC as remote field I/O. See
`ics/process-simulator/README.md` for the exact register map (holding
register 0 = tank level, coils 0/1 = inflow/outflow pump). This is
where attack **impact** becomes observable — e.g. an attacker forcing
both pumps off, or forcing the inflow pump on, has a visible,
measurable effect on the simulated level that the team can score
later.

**Replacement interface:** Modbus TCP server on 502 with that same
register map, or update `ics/plc/programs/tank_control.st` to match a
different one.

This is the one service with a pinned static IP (`172.30.0.10`) rather
than Docker DNS — required because OpenPLC v3's Slave Device polling
uses `libmodbus`, which needs a literal IP. See §5.11.

### 3.10 Attacker — Kali (`ics/attacker`)

Idle Kali Linux container on `ics_net` with `nmap`, `tcpdump`, and
`pymodbus` preinstalled. **No attack scripts are included by design**
— this is infrastructure for phase 2, not an attack. Nothing depends
on it; nothing it depends on except plain network reachability to the
rest of `ics_net`.

The base image's default apt source (`http.kali.org`) is a geo-based
redirector to a rotating pool of community mirrors; when it lands on a
down mirror the build fails with "Unable to locate package" for
everything, with no automatic retry. `ics/attacker/Dockerfile` lists
several known-good mirrors directly (deb822's `URIs:` field tries each
in order) so a single bad mirror doesn't break the build.

### 3.11 Zeek (`monitoring/zeek`)

Passive network sensor. See Design Decision #4 for why this does
**not** simply join `ics_net` like a normal service — it shares the
`plc` container's network namespace instead, so it sees genuine
PLC-bound traffic (Modbus polling, attacker recon/exploitation against
the PLC, engineer-workstation activity) without depending on Docker
bridge port mirroring, which doesn't exist. Logs (`conn.log`,
`modbus.log`, etc., in JSON) go to `./data/pcap`.

**Replacement interface:** write JSON-lines network logs to a path
Filebeat is pointed at. If you want to preserve full-`ics_net`
visibility rather than PLC-centric visibility, see Design Decision #4
for what that would take.

### 3.12 rsyslog (`monitoring/rsyslog`)

Standard syslog collector, listening on 514/udp+tcp, reachable from
`ics_net` (Design Decision #3). Writes a local copy under
`./data/logs/rsyslog/<hostname>/<program>.log` for Filebeat, and
forwards everything on to `wazuh-manager:514/udp` for detection.

**Replacement interface:** accept syslog on 514, write to a path
Filebeat can read, and/or forward to Wazuh's syslog listener.

### 3.13 Filebeat (`monitoring/filebeat`)

Ships rsyslog output, Wazuh's `alerts.json`/`archives.json`, and
Zeek's JSON logs into Elasticsearch. This is the one piece that must
be multi-homed onto both `mon_net` (to read what rsyslog/Zeek wrote)
and `mgmt_net` (to reach Elasticsearch) — see Design Decision #2.

---

## 4. Data flow

**Telemetry, at rest:**
`process-simulator` (physics) ⇄ `plc` (control logic) ⇄ `hmi`
(operator view/control) — all Modbus TCP, all on `ics_net`.

**Telemetry, in motion (what gets recorded and where it ends up):**

1. Network traffic to/from the PLC → captured by `zeek` → JSON logs in
   `./data/pcap` → tailed by `filebeat` → indexed into Elasticsearch as
   `ics-range-zeek-*`.
2. Syslog from any `ics_net` host that's configured to send it →
   `rsyslog` → (a) local copy in `./data/logs/rsyslog/...` → tailed by
   `filebeat` → `ics-range-rsyslog-*`, and (b) forwarded to
   `wazuh-manager` for rule matching.
3. Wazuh rule matches → `alerts.json` / `archives.json` under
   `./data/logs/wazuh/` → tailed by `filebeat` → `ics-range-wazuh-*`.
4. All of the above → visible in Kibana (`http://localhost:$KIBANA_PORT`).

**Response (SOAR), once wired up (see Design Decision #8):** a Wazuh
alert (or the controller, or a person) calls a Shuffle webhook →
Shuffle runs a playbook. What that playbook actually *does* (e.g. a
scripted response action) needs an execution worker (Orborus), which
this pass deliberately leaves out.

**Experiment status:** the `controller` independently polls
Elasticsearch/Wazuh/Shuffle and writes `./data/results/status.json`,
visible at `http://localhost:$CONTROLLER_PORT/status`. This is the
seam where phase-2 attack orchestration and scoring will attach.

---

## 5. Design decisions and flagged ambiguities

Everything below is a place where the prompt was underspecified, where
Docker networking forced a real engineering tradeoff, or where a step
genuinely can't be automated in `docker-compose.yml` and needs a
human. Read this section before you assume something "just works."

### 5.1 Wazuh vs. Elasticsearch/Kibana split

The prompt listed "Wazuh (SIEM)" and "Elasticsearch+Kibana (storage)"
as separate boxes. Taken literally, the standard *official* Wazuh
deployment bundles its own indexer (OpenSearch-based) and dashboard,
which would mean **two** parallel search clusters in an already
container-heavy range. Instead, this build runs the Wazuh **manager**
only and has it write `alerts.json`/`archives.json` to disk, which
Filebeat ships into the range's one Elasticsearch/Kibana. **Confirm
this is what you want** — the alternative (full Wazuh indexer +
dashboard stack, `wazuh-docker`'s official compose) is a bigger but
more "stock" deployment; happy to switch if your rubric expects the
canonical Wazuh dashboard specifically.

### 5.2 Wazuh manager is multi-homed (mgmt_net + mon_net)

For `rsyslog` (which needs to be reachable from `ics_net`) to forward
matched events to Wazuh for analysis, Wazuh has to be reachable from
`mon_net`. This is a deliberate segmentation exception — in a stricter
real deployment, this cross-segment hop would go through a jump host
or data diode instead of a direct multi-homed container. Flagging so
it's a decision, not an accident.

### 5.3 rsyslog and Filebeat are multi-homed

Same reasoning as above, twice more: `rsyslog` needs to be reachable
*from* `ics_net` (where the things sending it syslog live) *and* reach
`wazuh-manager` on `mon_net`. `filebeat` needs to read what `rsyslog`/
`zeek` wrote (`mon_net`) and reach Elasticsearch (`mgmt_net`). No
container in this range is attached to all three networks — these
three are the minimum multi-homing needed to make the pipeline
function at all. If your team wants stricter one-network-per-container
segmentation, the fix is a dedicated relay/jump container per hop
(more containers, same data flow).

### 5.4 There's no "switch" container, and Zeek doesn't just sit on ics_net

The diagram called out a switch on the ICS network, presumably to give
Zeek a mirror/SPAN port. **A Docker bridge network behaves like a real
unmanaged L2 switch**: it forwards unicast frames only to the
destination port. A third container simply joined to `ics_net` in
promiscuous mode will see broadcast/ARP traffic, but will **not** see,
say, the attacker's Modbus TCP session against the PLC, because the
bridge never sends that traffic out Zeek's port. That would make the
range's core "collect telemetry on an attack" goal silently fail for
anything but broadcast noise.

The fix used here: Zeek runs with `network_mode: "service:plc"`,
sharing the PLC container's network namespace outright, so it sees
literally everything in and out of the PLC's own interface — which is
also the traffic that matters most (attacks against the PLC, HMI/
simulator polling of the PLC, engineer-workstation activity against
it). **The tradeoff:** Zeek won't see traffic that never touches the
PLC (e.g. the attacker port-scanning the HMI directly without
touching the PLC). If your team wants full-`ics_net` visibility, the
options are: (a) a second Zeek instance netns-sharing with the HMI
too, or (b) on a Linux Docker host only, `tcpdump -i <bridge-iface>`
in the host's root network namespace (not reproducible on macOS/
Windows Docker Desktop, since containers there run inside a hidden
Linux VM you don't have direct bridge access to) — flagging this as a
real cross-platform limitation, not just a config knob.

### 5.5 OpenPLC's ladder/ST program isn't auto-loaded

See `ics/plc/README.md` §"Manual setup required." OpenPLC compiles
and activates a program through its web UI (or its internal SQLite
DB), and there's no supported compose/env-driven way to do this at
container start without depending on OpenPLC internals that could
break across versions. A starter program is bundled in the image and
in this repo; **uploading and compiling it is a one-time manual step**
per environment.

### 5.6 The PLC ↔ process-simulator link is also manual

Same root cause: OpenPLC's "Slave Devices" (remote Modbus polling)
configuration lives in its web UI / SQLite DB, not a config file this
build can template. Until that one-time setup is done (`ics/plc/
README.md` step 5), the PLC's control logic runs against a local,
always-zero register rather than the simulator's real tank level.

### 5.7 No Wazuh agents are pre-enrolled on any host

Enrolling a native Wazuh agent on an `ics_net` host (e.g.
`engineer-workstation`) would require Wazuh to be reachable from
`ics_net` too — i.e. multi-homing it a third way, further eroding
segmentation. This pass keeps Wazuh off `ics_net` entirely and relies
on `rsyslog`-forwarded syslog for ICS-side telemetry instead. **Decide
with the team**: if you want native agent-based monitoring on ICS
hosts specifically, that's a straightforward change (add `ics_net` to
`wazuh-manager`'s `networks:` list, install/enroll an agent on the
target container) but it's a segmentation tradeoff worth making
deliberately.

### 5.8 Shuffle's Orborus (execution worker) is not included

Orborus is what actually *runs* the actions inside a Shuffle
playbook, and it needs access to the Docker socket to spin up app
containers on demand — a meaningfully larger blast radius (anything
that can create arbitrary containers can, in practice, escalate to the
host). It's left out of this pass; without it, you can build and
trigger workflows in the Shuffle UI, but action steps won't execute.
**Also unaddressed:** exactly what should trigger Shuffle (a Wazuh
active-response hook? the controller calling a webhook directly?) and
what the first playbook should do — genuinely needs your input once
you're ready to design phase-2 response logic.

### 5.9 ScadaBR has no trustworthy pinned image

Unlike FUXA, there's no actively maintained official Docker image for
ScadaBR — it's normally hand-built as a WAR deployed into Tomcat from
sources of varying provenance. `ics/hmi/scadabr/Dockerfile` is a stub
for exactly this reason: it stands up Tomcat and expects *you* to
supply a `scadabr.war` you've verified yourself, rather than this
build silently trusting an unverified third-party binary.

### 5.10 Elastic Stack / Wazuh credential bootstrap needs one manual step

Setting `ELASTIC_PASSWORD` gets Elasticsearch's built-in `elastic`
superuser password set on first boot, but **does not** set the
`kibana_system` user's password to match `$KIBANA_SYSTEM_PASSWORD` —
Elasticsearch has no env var for that. You need to set it once after
Elasticsearch's first boot (exact command is in `README.md`
"First-run setup"). Everything here also runs with **relaxed
security** appropriate for an isolated local lab (single-node ES,
TLS disabled between range services, obvious placeholder passwords in
the checked-in `.env`) — do not point this range at anything but an
isolated Docker network, and rotate the passwords before any
less-isolated use.

**`WAZUH_API_USER` / `WAZUH_API_PASSWORD` in `.env` are placeholders
this build never actually applies.** `wazuh/wazuh-manager` (manager
only, no indexer/certs-generator) has no env-var-driven API user
bootstrap — that only exists in Wazuh's full multi-container stack.
The manager's real, baked-in default API credentials are **`wazuh` /
`wazuh`**, and this image ships no `wazuh-passwords-tool` to rotate
them (that binary lives in the fuller stack, not this trimmed image).
Treat this as a real weak-default-credential issue, not just an
isolated-lab inconvenience — if you need this locked down, look at
scripting a password change directly against the API
(`PUT /security/users/<id>`) after first boot rather than relying on
an env var this image doesn't read.

**Also confirmed: `wazuh/wazuh-manager:4.9.2` publishes `amd64` only**
(no `arm64` manifest), so on Apple Silicon Docker Desktop runs it
under QEMU emulation. That emulation appears to break the image's own
first-boot config restore: `mount_permanent_data()` in
`/etc/cont-init.d/0-wazuh-init` treats `/var/ossec/etc` as one unit
and only restores it from the image's internal backup
(`/var/ossec/data_tmp/permanent/...`) if the live path is completely
empty — but the image already ships other files there (rules/,
decoders/, internal_options.conf), so the check always finds it
non-empty and skips the restore. Net effect: a fresh container boots
with no `ossec.conf` at all and the manager process never starts,
even though the container itself reports "Up." `siem/wazuh-manager/
Dockerfile` now restores that tree explicitly at build time (`RUN cp
-a /var/ossec/data_tmp/permanent/var/ossec/etc/. /var/ossec/etc/`)
before laying `config/ossec.conf` on top, sidestepping the bug rather
than depending on it being fixed upstream. **Separately**,
`config/local_rules.xml` had an empty `<group>` block, which Wazuh
also rejects outright (`Error loading the rules`) — this had gone
unnoticed because the manager never got far enough to load it before
the `ossec.conf` bug was fixed. It now has a genuinely inert
placeholder `<rule>` so the file is valid while still carrying no real
detection content (see that file's own header).

### 5.11 No static container IPs are pinned — except `process-simulator`

Every container is reachable by Docker DNS name and has no fixed IP
within its subnet, with one deliberate exception: `process-simulator`
is pinned to `172.30.0.10` (`PROCESS_SIMULATOR_IP` in `.env`). OpenPLC
v3's Slave Device polling uses `libmodbus`, which requires a literal
IP address and does not resolve Docker DNS names — entering
`process-simulator` as the device's IP in OpenPLC's web UI fails
immediately with a `libmodbus` "Invalid argument" connection error.
Every other Modbus client in the range (`hmi`, `engineer-workstation`)
uses `pymodbus`, which resolves Docker DNS fine, so this pin is scoped
to just the one service with a hard IP-literal requirement rather than
pinning the whole range.

For everything else, leaving IPs unpinned keeps the range robust to
service additions/removals (no IP bookkeeping to update), but if your
team wants to write Zeek/Wazuh detection rules or firewall policy that
match on a specific IP (e.g. "alert if anything but 172.30.0.20
writes to the PLC's coils"), you'll want to add explicit
`networks.<net>.ipv4_address` entries per service — straightforward to
add later, not done here to avoid unnecessary fragility in a range
that's expected to change shape.

---

## 6. Data persistence

| Host path | Written by | Contents |
|---|---|---|
| `./data/siem` | `elasticsearch` | Elasticsearch index data (the actual telemetry warehouse) |
| `./data/results` | `controller` | JSON status snapshots now; experiment/attack run results in phase 2 |
| `./data/logs` | `rsyslog`, `wazuh-manager` | Raw syslog (`./data/logs/rsyslog/`) and Wazuh alerts/archives (`./data/logs/wazuh/`) |
| `./data/pcap` | `zeek` | Zeek's structured (JSON) network logs — `conn.log`, `modbus.log`, etc. Named `pcap` for the raw-capture-artifact role it plays; raw `.pcap` capture can be added later by pointing Zeek at `-w` output into the same directory. |

Everything else stateful (Wazuh's internal `/var/ossec/data`, Shuffle's
OpenSearch data, OpenPLC's program/config DB, FUXA's project/tag DB)
lives in named Docker volumes rather than bind mounts, since the
prompt didn't call out host-visible paths for those and named volumes
sidestep the file-ownership/permission quirks bind mounts have on
macOS/Windows Docker Desktop (see `README.md`).

---

## 7. Modularity — the contract every service follows

1. **One subdirectory, one Dockerfile, per service.** Even thin
   wrappers around a vendor image (Elasticsearch, Kibana, Shuffle) get
   their own directory so `docker compose build <service>` is uniform
   across the whole range and there's always a home for future
   customization.
2. **Only network-visible interfaces are load-bearing.** Nothing
   reaches into another service's volume, container internals, or
   filesystem layout — every cross-service dependency in this document
   is a protocol + port (Modbus TCP, HTTP, syslog, the Beats output
   protocol), never "expects file X to exist in container Y."
3. **Every port, version, and credential is in `.env`.** Swapping an
   image version or moving a port is a one-line change in one file,
   never a hunt across Dockerfiles.
4. **Every service's replacement contract is written down** — see each
   subsection in §3 above, and the per-service `README.md` files for
   the two components (PLC, HMI, process-simulator) where the contract
   has real technical substance (a specific register map, specific
   manual setup steps).

When you swap a component, update this document's §2/§3 entries for
it — that's the part of "modular" a compose file alone can't give you.
