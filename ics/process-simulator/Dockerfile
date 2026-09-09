# Process simulator — the "physical plant" of the range: a simulated
# water tank with an inflow and outflow pump.
#
# Interface this service must provide to be a drop-in replacement:
#   - Exposes a Modbus TCP SERVER (slave) on 502/tcp representing field
#     I/O, polled by the PLC as a remote slave device:
#       holding register 0 : tank level, 0-1000 = 0.0-100.0%
#       coil 0              : inflow pump command  (written by the PLC)
#       coil 1              : outflow pump command (written by the PLC)
#   - Updates the tank-level register on its own on a fixed tick based
#     on current pump-coil state (this is where "physics" lives).
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ .

EXPOSE 502
CMD ["python", "simulator.py"]
