from locust import HttpUser, task, between

class IFOSMainsSubjectsUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_ifos_mains_subjects(self):
        with self.client.get(
            "/ngrp_api/csp_exam_get/get_ifos_mains_subjects",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET get_ifos_mains_subjects",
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

            # minimal validation (since you didn't paste the full schema)
            resp = data.get("response")
            if resp is None:
                r.failure("response missing")
                return

            r.success()
