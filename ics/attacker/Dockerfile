# Attacker box — Kali Linux, idle by default.
#
# Per project scope, no attack scripts/automation are included in this
# pass — this is infrastructure only (a box on ics_net the team will
# `docker exec` into to build and run scripted attacks in phase 2).
# A base set of reconnaissance/ICS-protocol tools is preinstalled so
# the team isn't starting from a completely bare shell; nothing here
# runs on its own.
#
# Interface this service must provide to be a drop-in replacement:
#   - None consumed by other services — nothing on ics_net depends on
#     this container.
ARG KALI_IMAGE=kalilinux/kali-rolling:latest
FROM ${KALI_IMAGE}

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        nmap \
        tcpdump \
        netcat-traditional \
        python3 \
        python3-pip \
        iputils-ping \
    && pip3 install --no-cache-dir --break-system-packages pymodbus==3.6.9 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /root
CMD ["sleep", "infinity"]
