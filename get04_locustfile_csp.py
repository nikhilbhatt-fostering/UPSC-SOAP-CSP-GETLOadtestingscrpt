import random
from locust import HttpUser, task, between

class ServiceListUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_service_list(self):
        is_indian_citizen = random.choice([True, False])
        is_disabled = random.choice([True, False])

        # convert Python booleans to lowercase "true"/"false" like your curl
        params = {
            "is_indian_citizen": str(is_indian_citizen).lower(),
            "is_disabled": str(is_disabled).lower(),
        }

        with self.client.get(
            "/ngrp_api/csp_exam_get/get_service_list",
            params=params,
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET get_service_list (varies flags)",
            catch_response=True,
        ) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return

            try:
                data = r.json()
            except Exception as e:
                r.failure(f"Not JSON: {e}")
                return

            if data.get("status") is not True:
                r.failure(f"status not true: {data.get('status')}")
                return

            # Optional: basic check that response has something expected
            resp = data.get("response") or {}
            if not isinstance(resp, dict):
                r.failure("response missing/not object")
                return

            r.success()
