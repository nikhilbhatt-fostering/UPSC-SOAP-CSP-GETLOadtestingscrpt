
# import csv
# import glob
# import random
# from locust import HttpUser, task, between

# PHOTO_FILE = "/home/Phoenix/locust-test/photo.jpg"
# LIVE_PHOTO_FILE = "/home/Phoenix/locust-test/live_photo.jpg"
# SIGNATURE_FILE = "/home/Phoenix/locust-test/signature.jpg"   # <-- change path here

# # ==== Load encrypted values from all CSVs ====
# encrypted_values = []

# for file in glob.glob("urn_output_*.csv"):
#     print(f"Loading: {file}")
#     with open(file, newline="") as f:
#         reader = csv.DictReader(f)
#         for row in reader:
#             encrypted_values.append(row["EncryptedValue"])

# print(f"Total encrypted IDs loaded: {len(encrypted_values)}")


# def common_headers():
#     return {
#         "accept": "application/json",
#         "os": "Windows",
#         "lang": "en-IN",
#         "src": "Chrome",
#         "src-v": "android-10",
#         "ip": "127.0.0.1",
#         "canary": "upsc-canary",   # <-- included as you asked
#     }


# class OnboardingUser(HttpUser):
#     wait_time = between(1, 3)

#     @task
#     def upload_photo(self):
#         encrypted = random.choice(encrypted_values)
#         url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register/photo/{encrypted}"

#         with open(PHOTO_FILE, "rb") as f:
#             files = {"file": ("photo.jpg", f, "image/jpeg")}
#             with self.client.post(url, headers=common_headers(), files=files, name="UploadPhoto", catch_response=True) as resp:
#                 self._validate(resp)

#     @task
#     def upload_live_photo(self):
#         encrypted = random.choice(encrypted_values)
#         url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register_live_photo_simple/{encrypted}"

#         with open(LIVE_PHOTO_FILE, "rb") as f:
#             files = {"file": ("live_photo.jpg", f, "image/jpeg")}
#             with self.client.post(url, headers=common_headers(), files=files, name="UploadLivePhoto", catch_response=True) as resp:
#                 self._validate(resp)

#     @task
#     def upload_signature(self):
#         encrypted = random.choice(encrypted_values)

#         # API from your curl:
#         # /ngrp_api/doclib/V1/onboarding_OS/onboarding/register/signature/{encrypted}
#         url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register/signature/{encrypted}"

#         with open(SIGNATURE_FILE, "rb") as f:
#             files = {"file": ("signature.jpg", f, "image/jpeg")}
#             with self.client.post(url, headers=common_headers(), files=files, name="UploadSignature", catch_response=True) as resp:
#                 self._validate(resp)

#     def _validate(self, resp):
#         if resp.status_code != 200:
#             resp.failure(f"HTTP {resp.status_code}: {resp.text[:200]}")
#             return

#         try:
#             data = resp.json()
#         except Exception:
#             resp.failure(f"Invalid JSON: {resp.text[:200]}")
#             return

#         if data.get("status") is not True:
#             resp.failure(f"API error: {data}")
#         else:
#             resp.success()



import csv
import glob
import random
import string
from locust import HttpUser, task, between, constant_throughput

PHOTO_FILE = "/home/Phoenix/locust-test/photo.jpg"
LIVE_PHOTO_FILE = "/home/Phoenix/locust-test/live_photo.jpg"
SIGNATURE_FILE = "/home/Phoenix/locust-test/signature.jpg"
GENDER_LIST = ["Male", "Female", "Transgender"]
CATEGORY_LIST = ["Unreserved","OBC(CL)","OBC(NCL)","EWS","SC","ST"]


# ==== Load encrypted values from all CSVs ====
encrypted_values = []
for file in glob.glob("urn_output_*.csv"):
    print(f"Loading: {file}")
    with open(file, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            encrypted_values.append(row["EncryptedValue"])

print(f"Total encrypted IDs loaded: {len(encrypted_values)}")


def common_headers():
    return {
        "accept": "application/json",
        "os": "Windows",
        "lang": "en-IN",
        "src": "Chrome",
        "src-v": "android-10",
        "ip": "127.0.0.1",
        "canary": "upsc-canary",
    }


def rand_name(n=8):
    return "".join(random.choices(string.ascii_uppercase, k=n))


def validate_status_True(resp):
    """For the upload APIs that return {"status": True/False}."""
    if resp.status_code != 200:
        resp.failure(f"HTTP {resp.status_code}: {resp.text[:200]}")
        return False

    try:
        data = resp.json()
    except Exception:
        resp.failure(f"Invalid JSON: {resp.text[:200]}")
        return False

    if data.get("status") is not True:
        resp.failure(f"API error: {data}")
        return False

    resp.success()
    return True


class OnboardingUser(HttpUser):
    wait_time = constant_throughput(100)

    def on_start(self):
        # Pick one encrypted id per user session
        self.encrypted = random.choice(encrypted_values)

        # Track which of first 3 APIs succeeded
        self.done_photo = False
        self.done_live = False
        self.done_sign = False

        # Ensure lock_caf runs only once after all 3 are done
        self.lock_done = False

    @task(3)
    def upload_photo(self):
        if self.done_photo or self.lock_done:
            return

        url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register/photo/{self.encrypted}"
        with open(PHOTO_FILE, "rb") as f:
            files = {"file": ("photo.jpg", f, "image/jpeg")}
            with self.client.post(url, headers=common_headers(), files=files, name="UploadPhoto", catch_response=True) as resp:
                if validate_status_True(resp):
                    self.done_photo = True

    @task(3)
    def upload_live_photo(self):
        if self.done_live or self.lock_done:
            return

        url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register_live_photo_simple/{self.encrypted}"
        with open(LIVE_PHOTO_FILE, "rb") as f:
            files = {"file": ("live_photo.jpg", f, "image/jpeg")}
            with self.client.post(url, headers=common_headers(), files=files, name="UploadLivePhoto", catch_response=True) as resp:
                if validate_status_True(resp):
                    self.done_live = True

    @task(3)
    def upload_signature(self):
        if self.done_sign or self.lock_done:
            return

        url = f"/ngrp_api/doclib/V1/onboarding_OS/onboarding/register/signature/{self.encrypted}"
        with open(SIGNATURE_FILE, "rb") as f:
            files = {"file": ("signature.jpg", f, "image/jpeg")}
            with self.client.post(url, headers=common_headers(), files=files, name="UploadSignature", catch_response=True) as resp:
                if validate_status_True(resp):
                    self.done_sign = True

    @task(1)
    def lock_caf(self):
        """
        This will be *attempted* randomly by Locust, but it will only actually run
        when the first 3 have succeeded.
        """
        if self.lock_done:
            return

        # Gate: only fire after all 3 uploads are successful
        if not (self.done_photo and self.done_live and self.done_sign):
            return

        url = f"/ngrp_api/csp_exam_post/lock_caf/{self.encrypted}/CSP"
        headers = {
            "accept": "application/json",
            "Content-Type": "application/json",
            "canary": "upsc-canary",
        }

        payload = {"exam_code":"CSP","exam_year":2026,"exam_name":"Civil Services (Preliminary) Examination: 2026 (for Civil Services and Indian Forest Service Examination)","preidentity":{"same_as_board":True,"f_nm":rand_name(8),"cf_nm":"ARJUN","m_nm":"SOAP TEST UPSC","cm_nm":"SOAP TEST UPSC","l_nm":"VERMA","cl_nm":"VERMA","b_f_nm":"ARJUN","cb_f_nm":"ARJUN","b_m_nm":"SOAP TEST UPSC","cb_m_nm":"SOAP TEST UPSC","b_l_nm":"VERMA","cb_l_nm":"VERMA","fath_nm":"SARTHAK SOAP TEST UPSC ANAND","cfath_nm":"SARTHAK SOAP TEST UPSC ANAND","guar_nm":None,"cguar_nm":None,"moth_nm":"ANAND SOAP TEST UPSC ANAND","cmoth_nm":"ANAND SOAP TEST UPSC ANAND","dob":"03/01/1993","cdob":"03/01/1993","g_id":1,"cg_id":1,"gazt_doc":False,"gazetteDoc_consent":False,"gst_id":None,"gdist_id":None,"gdist_nm":None,"gissued_on":None,"gn_no":None,"i_on":"02/01/2026","g_nm":"Male","gst_nm":None},"identity":{"is_boardExam":"India","state_id":7,"cstate_id":7,"country_id":None,"country_nm":None,"other_country_nm":None,"forignEducateBoard_nm":None,"eb_id":1,"ceb_id":1,"otherEducationalBoardName":None,"eb_yr":2014,"ceb_yr":2014,"cert_no":"0301141713098","ccert_no":"0301141713098","cert_issue_dt":"07/07/2014","ccert_issue_dt":"07/07/2014","dob":"03/01/1993","r_no":"0301141713","cr_no":"0301141713","gradesys_id":1,"gpa_id":None,"marks":8,"bc_doc":True,"is_dec":True,"school_udise_code":"5120701802","school_name":"GIC GAJRAULA","state_nm":"Delhi","eb_nm":"Central Board of Secondary Education","gradesys_nm":"CGPA/ Scale 10"},"pid_card":{"is_pid":True,"pid":5,"no":"QInwrCOiHd4qP+KWaVDlKrmq+CkT3PCJWRRSXFijFLyKD/3TTQMJQ3qW4+5iJMoDr2fC4EsQ6LnQ5C82atELON4HIk4uY14NovkaHSRkOJbtvUgsTNxkcol4Fv3j8FehKFHkY0PVyeF/YPJP5oD+TJ/Kuhin2+Q+lLnzI9na+KXa0MmxraNnzcrXogWj9D5ildpJ4GTrxY18twnStFktcbOkdklooSG0NCmNFGMOqR3P5j242Cv4796Np8bSZXk79W0a+DRIdHhhV2qIjjgcA3C1rhkeizTiaNBqEN0aHV/Vm/0Bpb3Sw/27EU8JUAYOizMfluPySxtZR78V9zjMsA==","pid_doc":True,"issued_on":"07/07/2018","exp_dt":None,"utc":"02/01/2026","i_on":"02/01/2026","pid_verification":False,"pnm":"Photo ID card issued by  Central/State Government"},"personal_profile":{"is_min":False,"min_grp_id":None,"nationalityid":1,"mothertongue":4,"oth_mothertongue":None,"dom_sid":8,"mari_id":1,"spou_nati_id":None,"spou_nati_nm":None,"bp_id":1,"bp_details":{"i_bp":{"st_id":8,"dist_id":212,"twn":"Karnal","po":"Karnal","pin":132001,"cn":"India","dist_nm":"Karnal","st_nm":"Haryana"},"f_bp":None},"dci":{"alt_email_id":None,"alt_mob_no":None,"alt_wts_no":None},"dopt":None,"min_grp_nm":None,"nationalitynm":"Citizen of India","mothertongnm":"Hindi","dom_snm":"Haryana","mari_nm":"Unmarried","bp_nm":"Indian"},"community":{"cat_id":4,"is_obc_cl":None,"com_det":None,"caste_dt":None,"ser_post":None,"cat_nm":"Unreserved"},"parents":{"father":{"nm":"SARTHAK SOAP TEST UPSC ANAND","status":1,"death_y":None,"occup_id":3,"occup_nm":"Business","oth_occup":None,"income":500000,"nat_id":1,"ori_st_id":8,"ori_dis_id":212,"for_dis_nm":None,"statnm":"Alive","nat_nm":"Citizen of India","ori_st_nm":"Haryana","ori_dis_nm":"Karnal"},"mother":{"nm":"ANAND SOAP TEST UPSC ANAND","status":1,"death_y":None,"occup_id":5,"occup_nm":"Homemaker","oth_occup":None,"income":0,"nat_id":1,"ori_st_id":8,"ori_dis_id":212,"for_dis_nm":None,"statnm":"Alive","nat_nm":"Citizen of India","ori_st_nm":"Haryana","ori_dis_nm":"Karnal"}},"disability":{"is_":0,"is_dis":False,"pwd":None,"pwbd":None,"pwbd_rec_status":False,"pwbd_rec_exams":None,"exam_recm":None,"exam_recm_dtl":None},"address":{"is_same_as_c":True,"c":{"add":"Karnal","s_id":8,"d_id":212,"city":"Karnal","pin":132001,"npo":"Karnal","s_nm":"Haryana","d_nm":"Karnal"},"p":None,"is_f_add_same_as_c":True,"is_f_add_same_as_p":False,"f_add":{"add":"Karnal","s_id":8,"d_id":212,"city":"Karnal","pin":132001,"npo":"Karnal","s_nm":"Haryana","d_nm":"Karnal"},"is_m_add_same_as_c":False,"is_m_add_same_as_p":False,"is_m_add_same_as_f":True,"m_add":{"add":"Karnal","s_id":8,"d_id":212,"city":"Karnal","pin":132001,"npo":"Karnal","s_nm":"Haryana","d_nm":"Karnal"}},"qualification":{"qualification":[{"q_id":1,"oth_q_nm":None,"q_lvl_status":1,"edu_frm_id":1,"edu_frm_nm":"India","country_id":None,"country_nm":None,"oth_country_nm":None,"ded_id":None,"ct_nm":None,"ps_id":8,"ps_nm":None,"cert_dt":"22/02/2019","r_no":"123456","stream":None,"oth_stream_nm":None,"intragratedcourseid":None,"intragratedcourseName":None,"graduateStream":None,"graduateStream_name":None,"sub":"A,b,c,d,e","board":1,"board_nm":None,"otherboardName":None,"unv_id":None,"unv_id_nm":None,"college":"Keenable","medium":23,"gradesys_id":1,"gradesys_nm":"CGPA/ Scale 10","gpa_id":None,"marks":9,"join_dt":None,"compl_dt":None,"abroad_degree_status":False,"q_nm":"Higher Secondary (10+2)","q_lvl_statnm":"Completed","boanm":"Central Board of Secondary Education","unv_nm":None,"medinm":"English"},{"q_id":4,"oth_q_nm":None,"q_lvl_status":1,"edu_frm_id":1,"edu_frm_nm":"India","country_id":None,"country_nm":None,"oth_country_nm":None,"ded_id":None,"ct_nm":None,"ps_id":8,"ps_nm":None,"cert_dt":"22/02/2022","r_no":"123456","stream":4,"oth_stream_nm":None,"intragratedcourseid":None,"intragratedcourseName":None,"graduateStream":2,"graduateStream_name":None,"sub":"A,b,c,d,e","board":None,"board_nm":None,"otherboardName":None,"unv_id":704,"unv_id_nm":None,"college":"Keenable","medium":23,"gradesys_id":1,"gradesys_nm":"CGPA/ Scale 10","gpa_id":None,"marks":9,"join_dt":None,"compl_dt":None,"abroad_degree_status":False,"q_nm":"Graduate","q_lvl_statnm":"Completed","boanm":None,"unv_nm":"Kurukshetra University, Kurukshetra- 136 119, Haryana.","medinm":"English"}]},"achievements":{"is_achive":True,"prizes":"Karate Championship","sports":"Football Championship","position":"Prefact, Student Council Vice President","ext_corr":"Database Management And Optimisation"},"employments":{"is_self":True,"self":[{"emply_nature":"Vaibhav","mon_inc":30000,"from_date":"12/12/2021","status":1,"to_date":None,"employer_nm":"Keenablekeenable","post_place":"F-250 Sector 11f-250 Sector 11","remarks":None}],"is_n_self":True,"n_self":[{"employer_typ":999,"desig":"Manager","mnth_renum":1500,"employment_typ":1,"employment_typ_nm":None,"employer_nm":"Keenable","from_date":"20/09/2022","status":0,"to_date":"20/09/2023","exp_typ":1,"work_sup_admin_nm":"None","work_sup_admin":2,"post_place":"Sector 11","duties":"Khdedigeu Dgjhd","employer_tnm":"Others","employment_tnm":"Permanent","exp_tnm":"Teaching","work_sup_admnm":"Management Level"}]},"exam_history":{"debr_st":False,"debr_dtl":None,"exam_his_st":False,"exam_history":None},"docs":{"pid":True,"pid_insert_ist":"2026-01-02 23:23:22","s3_pid_url":"s3://ngrp-candidates/261875396939/id_card/id_card.jpg","bc":True,"bc_insert_ist":"2026-01-03 14:17:31","s3_bc_url":"s3://ngrp-candidates/261875396939/board_certificate/board_certificate.pdf","photo_insert_ist":"2026-01-06 12:22:38","s3_photo_url":"s3://ngrp-candidates/261875396939/photo/photo.jpg","s":True,"s3_s_url":"s3://ngrp-candidates/261875396939/signature/signature.jpg","s_insert_ist":"2026-01-03 14:37:31","live_photo":True,"live_photo_webcam_ist":"2026-01-04 15:33:17","s3_live_photo_url":"s3://ngrp-candidates/261875396939/live_photo/live_photo.jpg","p":True},"mobile_number":"7818902323","email_id":"nikubhatt111@gmail.com"}

        with self.client.post(url, headers=headers, json=payload, name="LockCAF", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}: {resp.text[:200]}")
                return
            resp.success()
            self.lock_done = True
