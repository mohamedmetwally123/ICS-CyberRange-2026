# Elasticsearch — telemetry storage for the range.
#
# Interface this service must provide to be a drop-in replacement:
#   - Accepts HTTP on 9200 speaking the Elasticsearch/OpenSearch
#     document + bulk index API (what Filebeat and the controller use).
#   - Basic-auth user "elastic" with the password in $ELASTIC_PASSWORD.
# See ARCHITECTURE.md "storage" section for the full contract.
ARG ELASTIC_STACK_VERSION=9.5.2
FROM docker.elastic.co/elasticsearch/elasticsearch:${ELASTIC_STACK_VERSION}

COPY config/elasticsearch.yml /usr/share/elasticsearch/config/elasticsearch.yml

EXPOSE 9200 9300
