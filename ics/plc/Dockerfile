# PLC — OpenPLC Runtime v4 (Autonomy-Logic), a real IEC 61131-3 PLC
# runtime, not a canned Modbus register simulator.
#
# v4 has an official prebuilt image (unlike v3, which had to be
# compiled from source — see ARCHITECTURE.md §5.5/§5.6 and
# ics/plc/README.md for what that build-from-source requirement used
# to cost, and what changed here).
#
# Interface this service must provide to be a drop-in replacement:
#   - Acts as a Modbus TCP SERVER for HMI/SCADA clients to poll, and
#     as a Modbus TCP CLIENT/master polling process-simulator:502 for
#     field I/O (both configured through the OpenPLC Editor desktop
#     app's project — see ics/plc/README.md; there is no web UI here).
#   - Serves its REST API (used by the OpenPLC Editor for
#     upload/compile/start/stop) on 8443/tcp over HTTPS with JWT auth.
#   - Persists its runtime state under /var/run/runtime (mounted as
#     the openplc_data named volume).
ARG OPENPLC_RUNTIME_VERSION=latest
FROM ghcr.io/autonomy-logic/openplc-runtime:${OPENPLC_RUNTIME_VERSION}
