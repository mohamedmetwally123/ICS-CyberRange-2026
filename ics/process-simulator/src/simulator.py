"""Process simulator — a simulated water tank exposed as a Modbus TCP
slave ("field I/O") for the PLC to poll as a remote device.

Model is deliberately simple (linear fill/drain, no real fluid
dynamics) — the point of this service is to give attacks against the
PLC/HMI a visible, measurable process impact, not to be a high-fidelity
plant model. See README.md in this directory for the register map.
"""
import logging
import os
import threading
import time

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.server import StartTcpServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("process-simulator")

MODBUS_PORT = int(os.environ.get("MODBUS_PORT", "502"))
TICK_SECONDS = float(os.environ.get("TICK_SECONDS", "1"))
FLOW_RATE_PER_TICK = int(os.environ.get("FLOW_RATE_PER_TICK", "10"))
INITIAL_LEVEL = int(os.environ.get("INITIAL_LEVEL", "500"))

LEVEL_MIN = 0
LEVEL_MAX = 1000  # 0-1000 represents 0.0%-100.0% tank level

FX_COILS = 1
FX_HOLDING_REGISTERS = 3

# di=discrete inputs, co=coils, hr=holding registers, ir=input registers.
# Only coils (pump commands, written by the PLC) and holding register 0
# (tank level, read by the PLC) are used in this v1 point list.
store = ModbusSlaveContext(
    di=ModbusSequentialDataBlock(0, [0] * 16),
    co=ModbusSequentialDataBlock(0, [0] * 16),
    hr=ModbusSequentialDataBlock(0, [INITIAL_LEVEL] * 16),
    ir=ModbusSequentialDataBlock(0, [0] * 16),
)
context = ModbusServerContext(slaves=store, single=True)


def physics_loop():
    level = store.getValues(FX_HOLDING_REGISTERS, 0, count=1)[0]
    while True:
        time.sleep(TICK_SECONDS)
        coils = store.getValues(FX_COILS, 0, count=2)
        inflow_on, outflow_on = bool(coils[0]), bool(coils[1])

        if inflow_on:
            level += FLOW_RATE_PER_TICK
        if outflow_on:
            level -= FLOW_RATE_PER_TICK
        level = max(LEVEL_MIN, min(LEVEL_MAX, level))

        store.setValues(FX_HOLDING_REGISTERS, 0, [level])
        log.info("tank_level=%.1f%% inflow=%s outflow=%s", level / 10, inflow_on, outflow_on)


if __name__ == "__main__":
    threading.Thread(target=physics_loop, daemon=True).start()
    log.info("Modbus TCP server listening on 0.0.0.0:%d", MODBUS_PORT)
    StartTcpServer(context=context, address=("0.0.0.0", MODBUS_PORT))
