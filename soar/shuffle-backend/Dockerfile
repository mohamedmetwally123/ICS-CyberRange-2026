# Shuffle SOAR — backend/API/workflow engine.
#
# Interface this service must provide to be a drop-in replacement:
#   - Serves the Shuffle backend API on 5001/tcp (what the frontend and
#     the experiment controller talk to).
#   - Accepts inbound webhooks for triggering workflows (used later by
#     Wazuh active-response / the experiment controller — see
#     ARCHITECTURE.md "Design Decisions" #8 for what's NOT wired up yet).
FROM ghcr.io/shuffle/shuffle-backend:latest
