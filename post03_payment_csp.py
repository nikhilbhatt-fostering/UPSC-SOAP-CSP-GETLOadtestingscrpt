import csv
import glob
import random
import json
from locust import HttpUser, task, constant_throughput, events

# =========================
# Load URNs from CSV files
# =========================
URN_COLUMN = "EncryptedValue"  # from your urn_output_*.csv
urn_values = []

for file in glob.glob("urn_output_*.csv"):
    print(f"Loading URNs from: {file}")
    with open(file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            val = (row.get(URN_COLUMN) or "").strip()
            if val:
                urn_values.append(val)

if not urn_values:
    raise RuntimeError("No URNs loaded. Ensure urn_output_*.csv has column 'EncryptedValue'.")

print(f"Total URNs loaded: {len(urn_values)}")


@events.test_start.add_listener
def _(environment, **kwargs):
    if not urn_values:
        raise RuntimeError("URN list is empty. Aborting test.")


def safe_snippet(text: str, limit: int = 300) -> str:
    if not text:
        return ""
    return text.replace("\n", " ").replace("\r", " ").strip()[:limit]


def parse_json_safely(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None


class UPSCDoubleVerificationUser(HttpUser):
    host = "https://upsconline.nic.in"

    # Total RPS ≈ users * TARGET_RPS_PER_USER
    TARGET_RPS_PER_USER = 1.0
    wait_time = constant_throughput(TARGET_RPS_PER_USER)

    headers = {
        "accept": "application/json",
        "Content-Type": "application/json",
        "canary": "upsc-canary",
    }

    @task
    def double_verification(self):
        urn = random.choice(urn_values)

        payload = {
            "name": "string",
            "application_id": 0,
            "exam_code": "string",
            "amount": 0,
        }

        with self.client.post(
            url=f"/ngrp_api/payment_csp/doubleVerfication/{urn}",
            json=payload,
            headers=self.headers,
            name="/payment_csp/doubleVerfication/[urn]",
            catch_response=True,
        ) as resp:
            # Fail ONLY on 5xx
            if 500 <= resp.status_code <= 599:
                body = resp.text or ""
                body_json = parse_json_safely(body)

                msg_parts = [f"5xx Server Error: HTTP {resp.status_code}"]
                if isinstance(body_json, dict):
                    for k in ("message", "error", "detail", "msg", "status"):
                        if body_json.get(k):
                            msg_parts.append(f"{k}={body_json[k]}")
                            break

                snippet = safe_snippet(body, 300)
                if snippet:
                    msg_parts.append(f"body='{snippet}'")

                resp.failure(" | ".join(msg_parts))
            else:
                resp.success()
