import os, json, requests

WEBHOOK = os.getenv("SLACK_WEBHOOK","")

def send(msg: str):
    if not WEBHOOK:
        return False
    try:
        requests.post(WEBHOOK, json={"text": msg}, timeout=2)
        return True
    except Exception:
        return False
