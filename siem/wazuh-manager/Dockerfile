# Wazuh manager — detection engine for the range.
#
# NOTE ON ARCHITECTURE: this deliberately runs the Wazuh MANAGER only,
# not the official Wazuh indexer/dashboard stack. Alerts and archives
# are written to disk as JSON (alerts.json / archives.json) and shipped
# by Filebeat into the range's own Elasticsearch/Kibana (see
# monitoring/filebeat). This keeps a single storage/visualization layer
# for the whole range instead of two parallel OpenSearch clusters.
# See ARCHITECTURE.md "Design Decisions" #1 for the reasoning, and flag
# this with the team if you'd rather run Wazuh's own indexer+dashboard.
#
# Interface this service must provide to be a drop-in replacement:
#   - Accepts Wazuh agent connections on 1514/tcp (data) and 1515/tcp
#     (enrollment).
#   - Accepts syslog on 514/udp (forwarded from monitoring/rsyslog).
#   - Serves the Wazuh REST API on 55000/tcp, authenticated with
#     $WAZUH_API_USER / $WAZUH_API_PASSWORD.
#   - Writes alerts.json / archives.json under /var/ossec/logs/alerts
#     and /var/ossec/logs/archives in Wazuh's standard JSON-per-line
#     format, since that's the format monitoring/filebeat parses.
ARG WAZUH_MANAGER_VERSION=4.9.2
FROM wazuh/wazuh-manager:${WAZUH_MANAGER_VERSION}

COPY config/local_rules.xml /var/ossec/etc/rules/local_rules.xml
COPY config/local_decoder.xml /var/ossec/etc/decoders/local_decoder.xml

# Make sure alerts AND archives (all events, not just alerts) are
# emitted as JSON so Filebeat has a structured document to ship. These
# sed substitutions target the default ossec.conf shipped in the base
# image; if a future base image reformats that file, this becomes a
# no-op rather than a build failure — CONFIRM after first boot that
# /var/ossec/etc/ossec.conf actually has jsonout_output=yes and
# logall_json=yes, and that alerts.json / archives.json appear under
# /var/ossec/logs (flagged in ARCHITECTURE.md "Design Decisions" #1).
RUN sed -i \
    -e 's/<jsonout_output>no<\/jsonout_output>/<jsonout_output>yes<\/jsonout_output>/' \
    -e 's/<logall_json>no<\/logall_json>/<logall_json>yes<\/logall_json>/' \
    /var/ossec/etc/ossec.conf || true

EXPOSE 1514/tcp 1515/tcp 55000/tcp 514/udp
