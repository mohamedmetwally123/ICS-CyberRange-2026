# Engineer workstation — a plain client box on ics_net for the team to
# `docker exec` into when interacting with the PLC/HMI the way a real
# engineer would (Modbus client tools, a browser-less CLI workflow).
# No server processes of its own; it's a jump box, not a service.
#
# Interface this service must provide to be a drop-in replacement:
#   - None consumed by other services — nothing on ics_net depends on
#     this container. Replace freely with any tooling image.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        iputils-ping \
        netcat-openbsd \
        curl \
        vim \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pymodbus==3.6.9

WORKDIR /root
CMD ["sleep", "infinity"]
