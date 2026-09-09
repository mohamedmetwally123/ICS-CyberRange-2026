# Filebeat — ships rsyslog, Wazuh alert/archive, and Zeek logs to the
# range's Elasticsearch.
#
# Interface this service must provide to be a drop-in replacement:
#   - Reads plain-text/JSON log files under /data/logs and /data/pcap
#     (both bind-mounted read-only from the host ./data directories)
#     and ships them to the Elasticsearch endpoint in
#     $ELASTICSEARCH_URL, authenticated with $ELASTIC_USER /
#     $ELASTIC_PASSWORD.
ARG ELASTIC_STACK_VERSION=9.5.2
FROM docker.elastic.co/beats/filebeat:${ELASTIC_STACK_VERSION}

USER root
COPY --chown=root:root config/filebeat.yml /usr/share/filebeat/filebeat.yml
RUN chmod go-w /usr/share/filebeat/filebeat.yml
