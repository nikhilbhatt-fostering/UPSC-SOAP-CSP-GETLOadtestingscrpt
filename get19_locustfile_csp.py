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


# class DownloadForeignDegreeUser(HttpUser):
#     wait_time = between(1, 3)

#     @task
#     def download_foreign_degree(self):
#         token = random.choice(encrypted_values)
#         token_enc = urllib.parse.quote(token, safe="")

#         # file_name can also be randomized if you have multiple names
#         params = {"file_name": "foreign_degree1.pdf"}

#         with self.client.get(
#             f"/ngrp_api/csp_exam_get/download/foreign_degree/{token_enc}/CSP",
#             params=params,
#             headers={
#                 "accept": "application/json",
#                 "canary": "upsc-canary",
#             },
#             name="GET download/foreign_degree/:token/CSP?file_name=...",
#             catch_response=True,
#         ) as r:
#             if r.status_code != 200:
#                 r.failure(f"HTTP {r.status_code}")
#                 return

#             # If JSON is returned, validate status=true
#             try:
#                 data = r.json()
#                 if data.get("status") is not True:
#                     r.failure(f"status not true: {data.get('status')}")
#                     return
#             except Exception:
#                 # If binary (pdf/image) is returned, just ensure non-empty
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


class DownloadForeignDegreeUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def download_foreign_degree(self):
        token = random.choice(encrypted_values)

        # Avoid double encoding if token already looks URL-encoded
        if "%" in token:
            token_enc = token
        else:
            token_enc = urllib.parse.quote(token, safe="")

        # file_name can also be randomized if you have multiple names
        params = {"file_name": "foreign_degree1.pdf"}

        with self.client.get(
            f"/ngrp_api/csp_exam_get/download/foreign_degree/{token_enc}/CSP",
            params=params,
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET download/foreign_degree/:token/CSP?file_name=...",
            catch_response=True,
        ) as r:
            # Try parse JSON even for errors (404/500 often return JSON with message)
            data = None
            try:
                data = r.json()
            except Exception:
                data = None

            # ---- Non-200: extract message + fail ----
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

            # ---- 200 OK: could be JSON or binary (pdf/image) ----
            if isinstance(data, dict):
                if data.get("status") is not True:
                    r.failure(f"status not true: {data.get('status')}")
                    return
                r.success()
                return

            # Not JSON -> treat as binary file
            if not r.content:
                r.failure("Empty response body")
                return

            r.success()
