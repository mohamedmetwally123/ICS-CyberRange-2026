# HMI — FUXA (default). See ics/hmi/README.md for the FUXA vs ScadaBR
# decision and how to swap.
#
# Interface this service must provide to be a drop-in replacement:
#   - Acts as a Modbus TCP CLIENT against the PLC (plc:502), with tags
#     configured for read AND write (this is a control HMI, not a
#     read-only dashboard).
#   - Serves a web UI on 1881/tcp.
#   - Persists its project/tag/user config to a volume so it survives
#     container recreation (mounted at /usr/src/app/FUXA/server/_appdata).
FROM frangoteam/fuxa:latest

EXPOSE 1881
