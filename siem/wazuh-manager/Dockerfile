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

# The base image's own first-boot restore logic
# (mount_permanent_data() in /etc/cont-init.d/0-wazuh-init) treats
# /var/ossec/etc as ONE restore unit and only restores it from its
# internal backup (/var/ossec/data_tmp/permanent/var/ossec/etc) if
# the live path is completely empty — but the image already ships
# other files there (rules/, decoders/, internal_options.conf), so
# that check always finds it non-empty and skips the restore
# entirely. Net effect: a fresh container boots with NO ossec.conf
# (manager fails to start) AND missing etc/shared/ar.conf, etc/lists/
# etc. (confirmed on 4.9.2). Restoring the whole tree ourselves here,
# from the same backup path in the same image being built, sidesteps
# that bug without pinning a copy of Wazuh's defaults in this repo
# that could go stale across version bumps.
RUN cp -a /var/ossec/data_tmp/permanent/var/ossec/etc/. /var/ossec/etc/

# Our own ossec.conf on top of the restored tree — see this file's
# header for exactly what differs from Wazuh's shipped default.
COPY config/ossec.conf /var/ossec/etc/ossec.conf
COPY config/local_rules.xml /var/ossec/etc/rules/local_rules.xml
COPY config/local_decoder.xml /var/ossec/etc/decoders/local_decoder.xml

EXPOSE 1514/tcp 1515/tcp 55000/tcp 514/udp
