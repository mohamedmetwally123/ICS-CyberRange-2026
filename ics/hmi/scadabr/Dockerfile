# Alternate HMI — ScadaBR (NOT built/started by default; see
# ../README.md for the FUXA vs ScadaBR tradeoff and how to swap).
#
# ScadaBR ships as a WAR file deployed into Tomcat rather than as a
# maintained container image — there is no trustworthy official Docker
# Hub image to pin here, so this Dockerfile is a stub: it stands up
# Tomcat and expects you to drop a ScadaBR .war build into
# ics/hmi/scadabr/scadabr.war before building. See
# https://sourceforge.net/projects/scadabr/ or
# https://github.com/ScadaBR for source/builds — verify authenticity
# and license before using anything you download.
#
# Interface this service must provide to be a drop-in replacement:
#   - Acts as a Modbus TCP CLIENT against the PLC (plc:502) with
#     read/write tag points.
#   - Serves a web UI on 8080/tcp (mapped to host as $SCADABR_PORT).
#   - Persists project/point config to a volume.
FROM tomcat:9-jdk11-temurin

# Uncomment once you've placed a verified scadabr.war next to this
# Dockerfile:
# COPY scadabr.war /usr/local/tomcat/webapps/ScadaBR.war

EXPOSE 8080
