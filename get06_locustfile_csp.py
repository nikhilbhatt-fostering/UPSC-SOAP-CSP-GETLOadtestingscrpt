import random
from locust import HttpUser, task, between

class InterviewMediumUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def language_medium_for_interview_test(self):
        params = {
            "exempted_for_indian_lang_paper": random.choice(["true", "false"])
        }

        with self.client.get(
            "/ngrp_api/csp_exam_get/language_medium_for_interveiw_test",
            params=params,
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET language_medium_for_interveiw_test (random true/false)",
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
            mediums = resp.get("interview_medium")

            if not isinstance(mediums, list) or len(mediums) == 0:
                r.failure("interview_medium missing/empty/not list")
                return

            r.success()
