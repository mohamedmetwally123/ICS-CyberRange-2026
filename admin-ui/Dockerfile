# Admin UI — a static landing page linking out to every range console
# (Kibana, Shuffle, the HMI, the controller's status API — plus text
# notes for the PLC/Wazuh APIs, neither of which has a browsable web
# UI). Deliberately not a proxy or an auth layer — it's a bookmark
# page so a new team member can find everything from one URL.
FROM nginx:1.27-alpine

# nginx's docker-entrypoint envsubst-templating writes its output to
# NGINX_ENVSUBST_OUTPUT_DIR (default /etc/nginx/conf.d, meant for
# *.conf snippets) — point it at the actual webroot instead, or the
# rendered page never replaces nginx's stock default index.html.
ENV NGINX_ENVSUBST_OUTPUT_DIR=/usr/share/nginx/html

COPY templates/index.html.template /etc/nginx/templates/index.html.template

EXPOSE 80
