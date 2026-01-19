from locust import HttpUser, task, between

class OptionalSubjectUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def get_csm_optional_subject(self):
        with self.client.get(
            "/ngrp_api/csp_exam_get/get_csm_optional_subject",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET get_csm_optional_subject",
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
            subjects = resp.get("mains_optional_subject_list")

            if not isinstance(subjects, list) or len(subjects) == 0:
                r.failure("mains_optional_subject_list missing/empty/not list")
                return

            first = subjects[0]
            required_keys = {"exam_code", "id", "nm"}
            if not isinstance(first, dict) or not required_keys.issubset(first.keys()):
                r.failure(f"Unexpected item structure: {first}")
                return

            r.success()
