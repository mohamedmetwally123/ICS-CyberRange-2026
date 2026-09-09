"""Experiment controller — v1 skeleton.

This does NOT run attacks yet (out of scope for the base range). It
exists so the range has a working orchestration point from day one:
it periodically checks that the other IT/management services are
reachable and writes a JSON snapshot to /data/results, and it exposes
that same snapshot over HTTP so the admin UI / a teammate can check
range health at a glance.

Phase 2 (attack scenarios) will extend this module rather than
replace it — see ARCHITECTURE.md for the intended shape of that work.
"""
import json
import os
import threading
import time
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify

ELASTICSEARCH_URL = os.environ.get("ELASTICSEARCH_URL", "http://elasticsearch:9200")
ELASTIC_USER = os.environ.get("ELASTIC_USER", "elastic")
ELASTIC_PASSWORD = os.environ.get("ELASTIC_PASSWORD", "")
WAZUH_API_URL = os.environ.get("WAZUH_API_URL", "https://wazuh-manager:55000")
SHUFFLE_URL = os.environ.get("SHUFFLE_URL", "http://shuffle-backend:5001")
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "30"))
RESULTS_DIR = "/data/results"

app = Flask(__name__)
_latest_status = {"initialized": False}
_status_lock = threading.Lock()


def _check(name, fn):
    started = time.monotonic()
    try:
        fn()
        return {"service": name, "ok": True, "latency_ms": round((time.monotonic() - started) * 1000, 1)}
    except Exception as exc:  # noqa: BLE001 - this is a best-effort health probe
        return {"service": name, "ok": False, "error": str(exc)}


def _poll_once():
    checks = [
        _check("elasticsearch", lambda: requests.get(
            f"{ELASTICSEARCH_URL}/_cluster/health",
            auth=(ELASTIC_USER, ELASTIC_PASSWORD),
            timeout=5,
        ).raise_for_status()),
        _check("wazuh_api", lambda: requests.get(
            f"{WAZUH_API_URL}/",
            verify=False,  # self-signed cert in this lab build
            timeout=5,
        )),
        _check("shuffle", lambda: requests.get(f"{SHUFFLE_URL}/api/v1/hello", timeout=5)),
    ]
    snapshot = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "all_ok": all(c["ok"] for c in checks),
    }
    return snapshot


def _poll_loop():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    while True:
        snapshot = _poll_once()
        with _status_lock:
            global _latest_status
            _latest_status = snapshot
        with open(os.path.join(RESULTS_DIR, "status.json"), "w") as f:
            json.dump(snapshot, f, indent=2)
        time.sleep(POLL_INTERVAL_SECONDS)


@app.get("/status")
def status():
    with _status_lock:
        return jsonify(_latest_status)


@app.get("/healthz")
def healthz():
    return jsonify({"ok": True})


if __name__ == "__main__":
    threading.Thread(target=_poll_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=9000)
