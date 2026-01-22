import csv
import glob
import random
import json
from locust import HttpUser, task, constant_throughput, events


# =========================
# Load URNs from CSV files
# =========================
URN_COLUMN = "EncryptedValue"  # as you told earlier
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
    raise RuntimeError(
        "No URNs loaded. Ensure urn_output_*.csv exists and has column 'EncryptedValue'."
    )

print(f"Total URNs loaded: {len(urn_values)}")


@events.test_start.add_listener
def _(environment, **kwargs):
    if not urn_values:
        raise RuntimeError("URN list is empty. Aborting test.")


def safe_snippet(text: str, limit: int = 300) -> str:
    if not text:
        return ""
    text = text.replace("\n", " ").replace("\r", " ").strip()
    return text[:limit]


def parse_json_safely(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None


class UPSCPaymentUser(HttpUser):
    host = "https://upsconline.nic.in"

    # Constant throughput per user (total RPS ≈ users * this value)
    TARGET_RPS_PER_USER = 1.0
    wait_time = constant_throughput(TARGET_RPS_PER_USER)

    headers = {
        "accept": "application/json",
        "Content-Type": "application/json",
        "canary": "upsc-canary",
    }

    @task
    def pay_request(self):
        urn = random.choice(urn_values)

        payload = {
            "name": "string",
            "application_id": 0,
            "exam_code": "string",
            "amount": 0,
        }

        with self.client.post(
            url=f"/ngrp_api/payment_csp/pay-request/{urn}",
            json=payload,
            headers=self.headers,
            name="/payment_csp/pay-request/[urn]",
            catch_response=True,
        ) as resp:
            # ✅ Fail ONLY on 5xx
            if 500 <= resp.status_code <= 599:
                body = resp.text or ""
                body_json = parse_json_safely(body)

                # Build a clean, useful failure message
                msg_parts = [f"5xx Server Error: HTTP {resp.status_code}"]

                # Try extracting common error fields if JSON
                if isinstance(body_json, dict):
                    for k in ("message", "error", "detail", "msg", "status"):
                        if k in body_json and body_json[k]:
                            msg_parts.append(f"{k}={body_json[k]}")
                            break

                # Always include short body snippet for debugging
                snippet = safe_snippet(body, 300)
                if snippet:
                    msg_parts.append(f"body='{snippet}'")

                resp.failure(" | ".join(msg_parts))
            else:
                # Anything else (2xx/3xx/4xx) treated as success, as requested
                resp.success()
