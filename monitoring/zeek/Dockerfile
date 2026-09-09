# Zeek — network sensor.
#
# Deliberately has no independent network attachment in
# docker-compose.yml: it runs with `network_mode: "service:plc"` so it
# sees all traffic to/from the PLC container specifically. See
# ARCHITECTURE.md "Design Decisions" #4 for why a Zeek container
# simply joined to ics_net would NOT see inter-container Modbus
# traffic (Linux bridge unicast-forwarding semantics), and what a
# broader-visibility setup would require.
#
# Interface this service must provide to be a drop-in replacement:
#   - Writes structured, JSON-lines network logs (conn.log,
#     modbus.log, dns.log, etc.) to /zeek/logs, since that's what
#     monitoring/filebeat tails.
ARG ZEEK_VERSION=7.0.4
FROM zeek/zeek:${ZEEK_VERSION}

COPY config/local.zeek /usr/local/zeek/share/zeek/site/local.zeek

WORKDIR /zeek/logs

ENTRYPOINT ["zeek"]
CMD ["-i", "eth0", "local"]
