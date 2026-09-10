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

# The base image's default source is just http.kali.org, a geo-based
# redirector to a rotating pool of community mirrors — when the mirror
# it lands you on is down (observed: kali.download returning 503),
# apt-get update fails outright with no automatic fallback. Listing
# several known-good mirrors here (deb822's URIs field accepts multiple
# space-separated values, tried in order) makes the build resilient to
# any single mirror being down, instead of a one-off retry.
RUN sed -i \
        -e 's|^URIs:.*|URIs: http://http.kali.org/kali/ http://mirrors.ocf.berkeley.edu/kali/ http://mirror.us.cdn-perfprod.com/kali/|' \
        /etc/apt/sources.list.d/kali.sources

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
