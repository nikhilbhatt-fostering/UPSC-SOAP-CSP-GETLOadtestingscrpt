# import csv
# import glob
# import random
# import urllib.parse
# from locust import HttpUser, task, between

# # Load encrypted values from all urn_output_*.csv files
# encrypted_values = []

# for file in glob.glob("urn_output_*.csv"):
#     print(f"Loading: {file}")
#     with open(file, newline="") as f:
#         reader = csv.DictReader(f)
#         for row in reader:
#             val = (row.get("EncryptedValue") or "").strip()
#             if val:
#                 encrypted_values.append(val)

# if not encrypted_values:
#     raise RuntimeError("No EncryptedValue found in urn_output_*.csv files")

# print(f"Total encrypted IDs loaded: {len(encrypted_values)}")


# class ExamDetailsUser(HttpUser):
#     wait_time = between(1, 3)

#     def on_start(self):
#         # Each user picks one token (stable for that user)
#         self.token = random.choice(encrypted_values)

#     @task
#     def get_exam_details(self):
#         token_enc = urllib.parse.quote(self.token, safe="")

#         with self.client.get(
#             f"/ngrp_api/csp_exam_get/get_exam_details/{token_enc}/CSP",
#             headers={
#                 "accept": "application/json",
#                 "canary": "upsc-canary",
#             },
#             name="GET get_exam_details/:token/CSP",
#             catch_response=True,
#         ) as r:
#             if r.status_code != 200:
#                 r.failure(f"HTTP {r.status_code}")
#                 return

#             try:
#                 data = r.json()
#             except Exception as e:
#                 r.failure(f"Not JSON: {e}")
#                 return

#             if data.get("status") is not True:
#                 r.failure(f"status not true: {data.get('status')}")
#                 return

#             if data.get("response") is None:
#                 r.failure("response missing")
#                 return

#             r.success()
import csv
import glob
import random
import urllib.parse
from locust import HttpUser, task, between

# Load encrypted values from all urn_output_*.csv files
encrypted_values = []

for file in glob.glob("urn_output_*.csv"):
    print(f"Loading: {file}")
    with open(file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            val = (row.get("EncryptedValue") or "").strip()
            if val:
                encrypted_values.append(val)

if not encrypted_values:
    raise RuntimeError("No EncryptedValue found in urn_output_*.csv files")

print(f"Total encrypted IDs loaded: {len(encrypted_values)}")


class ExamDetailsUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Each user picks one token (stable for that user)
        self.token = random.choice(encrypted_values)

    @task
    def get_exam_details(self):
        # Avoid double encoding if token is already encoded
        # If token contains %XX sequences already, keep it as-is
        if "%" in self.token:
            token_enc = self.token
        else:
            token_enc = urllib.parse.quote(self.token, safe="")

        with self.client.get(
            f"/ngrp_api/csp_exam_get/get_exam_details/{token_enc}/CSP",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET get_exam_details/:token/CSP",
            catch_response=True,
        ) as r:
            # Try parse JSON (even for 404/500, many APIs return JSON message)
            data = None
            try:
                data = r.json()
            except Exception:
                data = None

            # Handle non-200 with meaningful failure reason
            if r.status_code != 200:
                msg = None

                if isinstance(data, dict):
                    msg = data.get("message") or data.get("error") or data.get("msg")
                    # some APIs keep message nested
                    if not msg and isinstance(data.get("response"), dict):
                        msg = data["response"].get("message") or data["response"].get("error")

                # fallback: small snippet of text (avoid huge spam)
                if not msg:
                    text = (r.text or "").strip()
                    msg = text[:120] if text else None

                r.failure(f"HTTP {r.status_code}" + (f" - {msg}" if msg else ""))
                return

            # If 200 but not JSON/dict -> fail
            if not isinstance(data, dict):
                r.failure("200 OK but response is not a JSON object")
                return

            # Your validations
            if data.get("status") is not True:
                r.failure(f"status not true: {data.get('status')}")
                return

            if data.get("response") is None:
                r.failure("response missing")
                return

            r.success()

