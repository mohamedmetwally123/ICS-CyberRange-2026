# Admin UI — a static landing page linking out to every range console
# (Kibana, Shuffle, the HMI, the PLC web UI, the controller's status
# API). Deliberately not a proxy or an auth layer — it's a bookmark
# page so a new team member can find everything from one URL.
FROM nginx:1.27-alpine

COPY templates/index.html.template /etc/nginx/templates/index.html.template

EXPOSE 80
