# OpenSearch — Shuffle's own workflow/app storage backend.
#
# This is intentionally separate from the range's Elasticsearch
# (storage/elasticsearch): it stores Shuffle's internal workflow
# definitions and execution history, not range telemetry. See
# ARCHITECTURE.md "Design Decisions" for why the range ends up with two
# search-engine-family services.
#
# Interface this service must provide to be a drop-in replacement:
#   - Speaks the OpenSearch/Elasticsearch HTTP API on 9200 and is
#     reachable at the hostname Shuffle's backend is configured with
#     ($SHUFFLE_OPENSEARCH_URL).
ARG SHUFFLE_OPENSEARCH_VERSION=3.2.0
FROM opensearchproject/opensearch:${SHUFFLE_OPENSEARCH_VERSION}
