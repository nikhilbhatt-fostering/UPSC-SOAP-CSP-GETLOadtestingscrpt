from locust import HttpUser, task, between

class PreCentersUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_pre_centers(self):
        with self.client.get(
            "/ngrp_api/csp_exam_get/get_pre_centers",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET get_pre_centers",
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

            if data.get("response") is None:
                r.failure("response missing")
                return

            r.success()
