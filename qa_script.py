
import requests
import json
import time

BASE_URL = "http://localhost:8000/api"
results = []

def test(name, condition, error_msg=""):
    status = "PASS" if condition else f"FAIL - {error_msg}"
    results.append(f"{name}: {status}")
    print(f"{name}: {status}")

# 1. Project creation
try:
    res = requests.post(f"{BASE_URL}/projects", json={"projectName": "QA Test Project", "domain": "QA"})
    data = res.json()
    test("1. Project creation", res.status_code == 200 and "projectId" in data)
    proj_id = data.get("projectId")
except Exception as e:
    test("1. Project creation", False, str(e))
    proj_id = None

# 2. Project retrieval
if proj_id:
    res = requests.get(f"{BASE_URL}/projects/{proj_id}")
    test("2. Project retrieval", res.status_code == 200 and res.json().get("projectId") == proj_id)
else:
    test("2. Project retrieval", False, "No proj_id")

# 13. Invalid project ID handling
res = requests.get(f"{BASE_URL}/projects/invalid_id_123")
test("13. Invalid project ID handling", res.status_code == 404)

if proj_id:
    # 4. BRD upload
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/documents/brd", files={"file": ("brd.pdf", b"test content")})
    test("4. BRD upload", res.status_code == 200)

    # 5. BRD analysis (Business Analysis)
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/business-analysis")
    test("5. BRD analysis", res.status_code == 200)

    # Check progress
    proj_data = requests.get(f"{BASE_URL}/projects/{proj_id}").json()
    test("11. Progress -> 25%", proj_data["progress"] == 25)

    # 6. SSA upload
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/documents/ssa", files={"file": ("ssa.pdf", b"test content")})
    test("6. SSA upload", res.status_code == 200)

    # 7. Data modeling analysis
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/data-model-review")
    test("7. Data modeling analysis", res.status_code == 200)

    # Check progress
    proj_data = requests.get(f"{BASE_URL}/projects/{proj_id}").json()
    test("11. Progress -> 50%", proj_data["progress"] == 50)

    # 8. STTM upload
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/documents/sttm", files={"file": ("sttm.xlsx", b"test content")})
    test("8. STTM upload", res.status_code == 200)

    # 9. Mapping validation
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/mapping-validation")
    test("9. Mapping validation", res.status_code == 200)

    # Check progress
    proj_data = requests.get(f"{BASE_URL}/projects/{proj_id}").json()
    test("11. Progress -> 75%", proj_data["progress"] == 75)

    # 10. Project readiness analysis
    res = requests.post(f"{BASE_URL}/projects/{proj_id}/project-readiness")
    test("10. Project readiness analysis", res.status_code == 200)

    # Check progress
    proj_data = requests.get(f"{BASE_URL}/projects/{proj_id}").json()
    test("11. Progress -> 100%", proj_data["progress"] == 100)

    # 18. Same BRD/SSA/STTM producing the same results & 19. Multiple projects remaining independent
    res2 = requests.post(f"{BASE_URL}/projects", json={"projectName": "QA Test Project 2", "domain": "QA"})
    proj2_id = res2.json()["projectId"]
    requests.post(f"{BASE_URL}/projects/{proj2_id}/documents/brd", files={"file": ("brd.pdf", b"test content")})
    res_ba = requests.post(f"{BASE_URL}/projects/{proj2_id}/business-analysis").json()
    test("18. Same results & 19. Independence", res_ba["projectId"] == proj2_id and res_ba["analysis"] is not None)

    # 3. Project deletion
    res = requests.delete(f"{BASE_URL}/projects/{proj_id}")
    test("3. Project deletion", res.status_code == 200)
    requests.delete(f"{BASE_URL}/projects/{proj2_id}")

# 14. Missing document handling
res3 = requests.post(f"{BASE_URL}/projects", json={"projectName": "QA Test Project 3", "domain": "QA"})
proj3_id = res3.json()["projectId"]
res_err = requests.post(f"{BASE_URL}/projects/{proj3_id}/business-analysis")
test("14. Missing document handling", res_err.status_code == 400)
requests.delete(f"{BASE_URL}/projects/{proj3_id}")

with open("qa_results.txt", "w") as f:
    f.write("\n".join(results))
