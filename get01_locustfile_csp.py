from locust import HttpUser, task, between

class MasterDataUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_master_data(self):
        with self.client.get(
            "/ngrp_api/csp_exam_get/getMasterData",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET getMasterData",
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
            # basic presence checks (adjust keys if needed)
            if not isinstance(resp.get("education_status_list"), list):
                r.failure("education_status_list missing/not list")
                return
            if not isinstance(resp.get("exam_type_list"), list):
                r.failure("exam_type_list missing/not list")
                return

            r.success()
