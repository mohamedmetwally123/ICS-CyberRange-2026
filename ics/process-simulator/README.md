# Process simulator

Simulates the physical process (a water tank with an inflow and
outflow pump) as a Modbus TCP **slave**. The PLC polls it as a "remote
I/O device" — this mirrors how a real PLC talks to physically separate
field I/O over Modbus, DNP3, or a fieldbus.

## Register map (the interface contract)

| Register | Type | Address | Meaning |
|---|---|---|---|
| Tank level | Holding register (fx=3) | 0 | `0`–`1000` = `0.0%`–`100.0%`. Read-only from the PLC's perspective (the simulator owns it). |
| Inflow pump | Coil (fx=1) | 0 | `1` = inflow pump running. Written by the PLC. |
| Outflow pump | Coil (fx=1) | 1 | `1` = outflow/drain pump running. Written by the PLC. |

Any replacement for this service must expose exactly this register
map on Modbus TCP port 502 to remain a drop-in for the default PLC
program in `ics/plc/programs/tank_control.st`. A more sophisticated
physical model (nonlinear fill rate, multiple tanks, a second sensor)
is a reasonable phase-2 extension — just keep register 0 / coils 0-1
meaning what they mean here, or update the PLC program to match.

## Addressing — use the pinned IP, not the hostname

When configuring this as a Slave Device in OpenPLC's web UI, use its
pinned IP, `172.30.0.10` (`PROCESS_SIMULATOR_IP` in `.env`), not the
`process-simulator` hostname. OpenPLC v3's Slave Device polling uses
`libmodbus`, which requires a literal IP address and does not resolve
Docker DNS names — entering the hostname fails with a `libmodbus`
"Invalid argument" connection error. See `ics/plc/README.md` step 5
and `ARCHITECTURE.md` §5.11.

## Tuning

`TICK_SECONDS` and `FLOW_RATE_PER_TICK` (env vars, set in
docker-compose.yml / `.env`) control how fast the tank fills/drains —
useful for making an attack's impact (e.g. forcing both pumps off, or
forcing a pump on to overflow the tank) visible on a reasonable
timescale during a demo.

`INITIAL_LEVEL` (default `500` = 50.0%) sets the tank's starting
value. `tank_control.st`'s hysteresis only acts below 30% or above
70% — starting at the default 50% sits inside that dead band, so
nothing happens until something (a manual Modbus write, an attack)
pushes it out. `docker-compose.yml` sets this to `200` (20%) instead,
so the PLC latches `PumpIn` on immediately at boot and the tank
oscillates between 30%-70% on its own, no manual intervention needed.
