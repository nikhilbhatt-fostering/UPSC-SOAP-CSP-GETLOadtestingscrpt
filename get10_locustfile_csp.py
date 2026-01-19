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


# class DownloadPhotoUser(HttpUser):
#     wait_time = between(1, 3)

#     @task
#     def download_photo(self):
#         token = random.choice(encrypted_values)
#         token_enc = urllib.parse.quote(token, safe="")

#         with self.client.get(
#             f"/ngrp_api/csp_exam_get/download/photo/{token_enc}/CSP",
#             headers={
#                 "accept": "application/json",
#                 "canary": "upsc-canary",
#             },
#             name="GET download/photo/:token/CSP",
#             catch_response=True,
#         ) as r:
#             if r.status_code != 200:
#                 r.failure(f"HTTP {r.status_code}")
#                 return

#             # If this API returns JSON:
#             try:
#                 data = r.json()
#                 if data.get("status") is not True:
#                     r.failure(f"status not true: {data.get('status')}")
#                     return
#             except Exception:
#                 # If it returns actual image bytes instead of JSON, this is OK.
#                 # Basic check: non-empty response body
#                 if not r.content:
#                     r.failure("Empty response body")
#                     return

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


class DownloadPhotoUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def download_photo(self):
        token = random.choice(encrypted_values)

        # Avoid double encoding if token already looks encoded
        if "%" in token:
            token_enc = token
        else:
            token_enc = urllib.parse.quote(token, safe="")

        with self.client.get(
            f"/ngrp_api/csp_exam_get/download/photo/{token_enc}/CSP",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET download/photo/:token/CSP",
            catch_response=True,
        ) as r:
            # Try to parse JSON for error/info message (even on 404/500)
            data = None
            try:
                data = r.json()
            except Exception:
                data = None

            # ---- Non-200: extract message and fail cleanly ----
            if r.status_code != 200:
                msg = None

                if isinstance(data, dict):
                    msg = data.get("message") or data.get("error") or data.get("msg")
                    if not msg and isinstance(data.get("response"), dict):
                        msg = data["response"].get("message") or data["response"].get("error")

                if not msg:
                    text = (r.text or "").strip()
                    msg = text[:120] if text else None

                r.failure(f"HTTP {r.status_code}" + (f" - {msg}" if msg else ""))
                return

            # ---- 200 OK: could be JSON or image bytes ----
            if isinstance(data, dict):
                # If API returns JSON success payload
                if data.get("status") is not True:
                    r.failure(f"status not true: {data.get('status')}")
                    return
                # optional: validate response field if your API uses it
                # if data.get("response") is None:
                #     r.failure("response missing")
                #     return
                r.success()
                return

            # Not JSON -> treat as file bytes (image)
            if not r.content:
                r.failure("Empty response body")
                return

            # Optional: stronger check for content-type
            # ct = (r.headers.get("Content-Type") or "").lower()
            # if "image" not in ct and "octet-stream" not in ct:
            #     r.failure(f"Unexpected Content-Type: {ct}")
            #     return

            r.success()

