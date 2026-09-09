# Experiment controller — orchestration point for the range.
#
# v1 scope: a health-check / status skeleton only (per project scope,
# attack orchestration is a later phase). It polls the other
# mgmt_net services and writes a status snapshot to ./data/results.
#
# Interface this service must provide to be a drop-in replacement:
#   - Serves HTTP on 9000 with at least a GET /status endpoint
#     returning JSON.
#   - Writes run artifacts under /data/results (bind-mounted from
#     ./data/results on the host).
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ .

EXPOSE 9000
CMD ["python", "controller.py"]
