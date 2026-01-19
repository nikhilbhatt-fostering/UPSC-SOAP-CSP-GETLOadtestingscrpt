from locust import HttpUser, task, between

class CentersUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_main_centers(self):
        with self.client.get(
            "/ngrp_api/csp_exam_get/main_centers",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET main_centers",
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

            resp = data.get("response") or {}
            centers = resp.get("main_centers_list")

            if not isinstance(centers, list) or len(centers) == 0:
                r.failure("main_centers_list missing/empty/not list")
                return

            # Optional: validate the first item has expected keys
            first = centers[0]
            required_keys = {"centre_code", "centre_name", "exam_code"}
            if not isinstance(first, dict) or not required_keys.issubset(first.keys()):
                r.failure(f"Unexpected item structure: {first}")
                return

            r.success()
