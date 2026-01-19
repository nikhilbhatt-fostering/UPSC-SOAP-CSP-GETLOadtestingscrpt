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


# class DownloadEwsStatusDocsUser(HttpUser):
#     wait_time = between(1, 3)

#     @task
#     def download_ews_status_docs(self):
#         token = random.choice(encrypted_values)
#         token_enc = urllib.parse.quote(token, safe="")

#         with self.client.get(
#             f"/ngrp_api/csp_exam_get/download/ews_status_docs/{token_enc}/CSP",
#             headers={
#                 "accept": "application/json",
#                 "canary": "upsc-canary",
#             },
#             name="GET download/ews_status_docs/:token/CSP",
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


class DownloadEwsStatusDocsUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def download_ews_status_docs(self):
        token = random.choice(encrypted_values)
        token_enc = urllib.parse.quote(token, safe="")

        with self.client.get(
            f"/ngrp_api/csp_exam_get/download/ews_status_docs/{token_enc}/CSP",
            headers={
                "accept": "application/json",
                "canary": "upsc-canary",
            },
            name="GET download/ews_status_docs/:token/CSP",
            catch_response=True,
        ) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
                return

            # If JSON is returned, validate status=true
            try:
                data = r.json()
                if data.get("status") is not True:
                    r.failure(f"status not true: {data.get('status')}")
                    return
            except Exception:
                # If binary (pdf/image) is returned, just ensure non-empty
                if not r.content:
                    r.failure("Empty response body")
                    return

            r.success()

