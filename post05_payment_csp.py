import csv
import glob
import random
import json
from locust import HttpUser, task, constant_throughput, events

# =====================================================
# trx_data source (best effort):
# 1) If you have trx_data CSVs, put them like: trx_output_*.csv
#    with column name "trx_data" (or change TRX_COLUMN)
# 2) Else: fallback values (so script still runs)
# =====================================================
TRX_COLUMN = "trx_data"
trx_values = []

for file in glob.glob("trx_output_*.csv"):
    print(f"Loading trx_data from: {file}")
    with open(file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            val = (row.get(TRX_COLUMN) or "").strip()
            if val:
                trx_values.append(val)

if trx_values:
    print(f"Total trx_data loaded: {len(trx_values)}")
else:
    print("No trx_output_*.csv found (or empty). Using fallback trx_data values.")
    trx_values = [
        "jdnwwwwwwwnmdw",
        "dummy_trx_data_001",
        "dummy_trx_data_002",
    ]


@events.test_start.add_listener
def _(environment, **kwargs):
    if not trx_values:
        raise RuntimeError("trx_data list is empty. Aborting test.")


def safe_snippet(text: str, limit: int = 300) -> str:
    if not text:
        return ""
    return text.replace("\n", " ").replace("\r", " ").strip()[:limit]


def parse_json_safely(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None


class UPSCRedirectPaymentTestingUser(HttpUser):
    host = "https://upsconline.nic.in"

    # Total RPS ≈ users * TARGET_RPS_PER_USER
    TARGET_RPS_PER_USER = 1.0
    wait_time = constant_throughput(TARGET_RPS_PER_USER)

    headers = {
        "accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
        "canary": "upsc-canary",
    }

    @task
    def redirect_payment_testing(self):
        trx_data = random.choice(trx_values)

        # IMPORTANT: form-urlencoded body
        form_body = {"trx_data": trx_data}

        with self.client.post(
            url="/ngrp_api/payment_csp/redirect_payment_testing",
            data=form_body,
            headers=self.headers,
            name="/payment_csp/redirect_payment_testing",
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
