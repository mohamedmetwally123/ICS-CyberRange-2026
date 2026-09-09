# PLC — OpenPLC Runtime v3, built from source per the upstream
# project's own Docker instructions (there is no official pre-built
# image on Docker Hub as of this writing — see ARCHITECTURE.md
# "Design Decisions" #5).
#
# Interface this service must provide to be a drop-in replacement:
#   - Exposes a Modbus TCP SERVER on 502/tcp for HMI/SCADA clients to
#     poll (this is what monitoring/filebeat and ics/hmi rely on).
#   - Acts as a Modbus TCP CLIENT/master polling process-simulator:502
#     for field I/O (configured manually — see ics/plc/README.md).
#   - Serves a web UI on 8080/tcp for program upload/compile and
#     slave-device configuration, protected by $OPENPLC_USER /
#     $OPENPLC_PASSWORD (set via the web UI on first login — OpenPLC
#     does not currently take these as env vars, see README).
#   - Persists its program/config database under /docker_persistent
#     (mounted as the openplc_data named volume).
FROM debian:trixie-20251020

ARG OPENPLC_GIT_REF=master

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch ${OPENPLC_GIT_REF} \
    https://github.com/thiagoralves/OpenPLC_v3.git /workdir

WORKDIR /workdir

RUN mkdir /docker_persistent
VOLUME /docker_persistent

# Mirrors upstream's own Dockerfile build steps (thiagoralves/OpenPLC_v3
# /Dockerfile) so persistent program/config state lives outside the
# image, on the /docker_persistent volume.
RUN ./install.sh docker \
    && touch /docker_persistent/mbconfig.cfg \
    && touch /docker_persistent/persistent.file \
    && mkdir /docker_persistent/st_files \
    && cp /workdir/webserver/openplc.db /docker_persistent/openplc.db \
    && mv /workdir/webserver/openplc.db /workdir/webserver/openplc_default.db \
    && cp /workdir/webserver/dnp3.cfg /docker_persistent/dnp3.cfg \
    && mv /workdir/webserver/dnp3.cfg /workdir/webserver/dnp3_default.cfg \
    && cp -r /workdir/webserver/st_files/ /docker_persistent/st_files/ \
    && mv /workdir/webserver/st_files /workdir/webserver/st_files_default \
    && cp /workdir/webserver/active_program /docker_persistent/active_program \
    && mv /workdir/webserver/active_program /workdir/webserver/active_program_default \
    && ln -s /docker_persistent/mbconfig.cfg /workdir/webserver/mbconfig.cfg \
    && ln -s /docker_persistent/persistent.file /workdir/webserver/persistent.file \
    && ln -s /docker_persistent/openplc.db /workdir/webserver/openplc.db \
    && ln -s /docker_persistent/dnp3.cfg /workdir/webserver/dnp3.cfg \
    && ln -s /docker_persistent/st_files /workdir/webserver/st_files \
    && ln -s /docker_persistent/active_program /workdir/webserver/active_program

COPY programs/tank_control.st /workdir/webserver/st_files_default/tank_control.st

EXPOSE 8080 502

ENTRYPOINT ["./start_openplc.sh"]
