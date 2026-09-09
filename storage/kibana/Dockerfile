# Kibana — visualization for the range's Elasticsearch telemetry store.
#
# Interface this service must provide to be a drop-in replacement:
#   - Serves an HTTP UI on 5601.
#   - Reads from the Elasticsearch endpoint given in
#     $ELASTICSEARCH_HOSTS using $ELASTICSEARCH_USERNAME /
#     $ELASTICSEARCH_PASSWORD.
ARG ELASTIC_STACK_VERSION=9.5.2
FROM docker.elastic.co/kibana/kibana:${ELASTIC_STACK_VERSION}

COPY config/kibana.yml /usr/share/kibana/config/kibana.yml

EXPOSE 5601
