(*
  Starter tank-level control logic for the ICS range's simulated
  process. This is bundled into the image (st_files_default) but is
  NOT automatically compiled/activated — see ics/plc/README.md for the
  manual upload step required through the OpenPLC web UI.

  I/O mapping (bind these to the process-simulator's Modbus registers
  via OpenPLC's "Slave Devices" page — see README):
    %IW100   TankLevel   - input word,  0-1000 = 0.0-100.0% tank level
    %QX100.0 PumpIn      - output bit,  TRUE = inflow pump running
    %QX100.1 PumpOut     - output bit,  TRUE = outflow/drain pump running

  NOTE: addresses start at 100, not 0 — OpenPLC v3 reserves %IW0-99/
  %QX0.0-99.x for local hardware I/O and starts remote Slave Device
  points (this is one) at 100. Using %IW0/%QX0.0/%QX0.1 here would
  silently bind to unused local addresses instead of the simulator.

  Simple hysteresis: keep the tank between 30% and 70% by switching
  the inflow/outflow pumps on and off.
*)
PROGRAM tank_control
VAR
    TankLevel AT %IW100 : INT;
    PumpIn AT %QX100.0 : BOOL;
    PumpOut AT %QX100.1 : BOOL;
END_VAR

IF TankLevel < 300 THEN
    PumpIn := TRUE;
    PumpOut := FALSE;
ELSIF TankLevel > 700 THEN
    PumpIn := FALSE;
    PumpOut := TRUE;
END_IF;

END_PROGRAM

CONFIGURATION Config0
    RESOURCE Res0 ON PLC
        TASK task0(INTERVAL := T#100ms, PRIORITY := 0);
        PROGRAM instance0 WITH task0 : tank_control;
    END_RESOURCE
END_CONFIGURATION
