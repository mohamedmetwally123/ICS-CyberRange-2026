# rsyslog — syslog collector for ics_net hosts.
#
# Interface this service must provide to be a drop-in replacement:
#   - Accepts syslog on 514/udp and 514/tcp.
#   - Writes received logs under /var/log/rsyslog (bind-mounted to
#     ./data/logs/rsyslog), since that's what monitoring/filebeat tails.
#   - Forwards everything it receives on to wazuh-manager:514/udp.
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends rsyslog \
    && rm -rf /var/lib/apt/lists/*

COPY config/rsyslog.conf /etc/rsyslog.conf

EXPOSE 514/udp 514/tcp

CMD ["rsyslogd", "-n"]
