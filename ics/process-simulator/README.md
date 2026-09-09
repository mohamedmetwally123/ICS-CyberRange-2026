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

## Tuning

`TICK_SECONDS` and `FLOW_RATE_PER_TICK` (env vars, set in
docker-compose.yml / `.env`) control how fast the tank fills/drains —
useful for making an attack's impact (e.g. forcing both pumps off, or
forcing a pump on to overflow the tank) visible on a reasonable
timescale during a demo.
