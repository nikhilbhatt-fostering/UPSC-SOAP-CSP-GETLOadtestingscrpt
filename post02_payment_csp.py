import json
from locust import HttpUser, task, constant_throughput

def safe_snippet(text: str, limit: int = 300) -> str:
    if not text:
        return ""
    return text.replace("\n", " ").replace("\r", " ").strip()[:limit]


def parse_json_safely(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None


class UPSCPayResponseUser(HttpUser):
    host = "https://upsconline.nic.in"

    # Total RPS ≈ users * TARGET_RPS_PER_USER
    TARGET_RPS_PER_USER = 1.0
    wait_time = constant_throughput(TARGET_RPS_PER_USER)

    headers = {
        "accept": "application/json",
        "canary": "upsc-canary",
    }

    @task
    def pay_response(self):
        with self.client.post(
            url="/ngrp_api/payment_csp/pay-response",
            data="",  # empty body as per curl
            headers=self.headers,
            name="/payment_csp/pay-response",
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
