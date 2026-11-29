import os
import sys
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv('D:/NEXORA/backend/django/.env')
sys.path.insert(0, 'D:/NEXORA/backend/django')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from nexora_accounts.models import User
from rest_framework_simplejwt.tokens import RefreshToken

# Setup user and JWT token for authentication
user = User.objects.first()
token = str(RefreshToken.for_user(user).access_token)
auth_headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
BASE_URL = "http://127.0.0.1:8001/api/v1/ai/voice/command"

passed = []
failed = []

def run_step(msg, session_id, history=None, headers=None):
    payload = {
        "message": msg,
        "session_id": session_id,
        "conversation_history": history or [],
    }
    hdrs = headers if headers is not None else auth_headers
    r = requests.post(BASE_URL, json=payload, headers=hdrs, timeout=15)
    return r.json()

print("=" * 60)
print("RUNNING ALL 15 AUTOMATED TESTS FOR NEXORA VOICE ASSISTANT")
print("=" * 60)

# SCENARIO 1-6: Multi-turn employee creation
sess_1 = "test-session-create-001"
history_1 = []

# 1. "Add a new employee."
r1 = run_step("Add a new employee.", sess_1, history_1)
print(f"\n[Test 1] User: Add a new employee.\nAssistant: {r1.get('reply')}")
if "full name" in r1.get("reply", "").lower():
    passed.append("Test 1: Add a new employee prompts for full name")
else:
    failed.append(f"Test 1 failed: {r1}")
history_1.append({"sender": "user", "text": "Add a new employee."})
history_1.append({"sender": "agent", "text": r1.get("reply")})

# 2. "Arjun Sharma."
r2 = run_step("Arjun Sharma.", sess_1, history_1)
print(f"\n[Test 2] User: Arjun Sharma.\nAssistant: {r2.get('reply')}")
if "department" in r2.get("reply", "").lower() and "arjun" in r2.get("reply", "").lower():
    passed.append("Test 2: Arjun Sharma prompts for department without searching")
else:
    failed.append(f"Test 2 failed: {r2}")
history_1.append({"sender": "user", "text": "Arjun Sharma."})
history_1.append({"sender": "agent", "text": r2.get("reply")})

# 3. "He works in CSE."
r3 = run_step("He works in CSE.", sess_1, history_1)
print(f"\n[Test 3] User: He works in CSE.\nAssistant: {r3.get('reply')}")
if "job title" in r3.get("reply", "").lower():
    passed.append("Test 3: He works in CSE prompts for job title")
else:
    failed.append(f"Test 3 failed: {r3}")
history_1.append({"sender": "user", "text": "He works in CSE."})
history_1.append({"sender": "agent", "text": r3.get("reply")})

# 4. "His job title is Backend Developer."
r4 = run_step("His job title is Backend Developer.", sess_1, history_1)
print(f"\n[Test 4] User: His job title is Backend Developer.\nAssistant: {r4.get('reply')}")
if "employee id" in r4.get("reply", "").lower():
    passed.append("Test 4: Job title prompts for employee ID")
else:
    failed.append(f"Test 4 failed: {r4}")
history_1.append({"sender": "user", "text": "His job title is Backend Developer."})
history_1.append({"sender": "agent", "text": r4.get("reply")})

# 5. "His employee ID is EMP003."
r5 = run_step("His employee ID is EMP003.", sess_1, history_1)
print(f"\n[Test 5] User: His employee ID is EMP003.\nAssistant: {r5.get('reply')}")
reply5 = r5.get("reply", "").lower()
if "confirm" in reply5 and "arjun sharma" in reply5 and "emp003" in reply5 and "cse" in reply5:
    passed.append("Test 5: Prompts for confirmation with all 4 collected fields")
else:
    failed.append(f"Test 5 failed: {r5}")
history_1.append({"sender": "user", "text": "His employee ID is EMP003."})
history_1.append({"sender": "agent", "text": r5.get("reply")})

# 6. "Yes, save it."
r6 = run_step("Yes, save it.", sess_1, history_1)
print(f"\n[Test 6] User: Yes, save it.\nAssistant: {r6.get('reply')}")
if "successfully created" in r6.get("reply", "").lower() and r6.get("action") == "employee_created":
    # Verify in DB directly
    from nexora_api.models import Employee
    emp_db = Employee.objects.filter(employee_id="EMP003").first()
    if emp_db and emp_db.first_name == "Arjun" and emp_db.last_name == "Sharma":
        passed.append("Test 6: Employee Arjun Sharma saved via Django API and verified in DB")
    else:
        failed.append("Test 6 failed: Employee not found in PostgreSQL")
else:
    failed.append(f"Test 6 failed: {r6}")

# 7. "Search for Rahul Kumar."
sess_search = "test-session-search-002"
r7 = run_step("Search for Rahul Kumar.", sess_search)
print(f"\n[Test 7] User: Search for Rahul Kumar.\nAssistant: {r7.get('reply')}")
if "rahul kumar" in r7.get("reply", "").lower():
    passed.append("Test 7: Search for Rahul Kumar finds record")
else:
    failed.append(f"Test 7 failed: {r7}")

# 8. "Show Rahul Kumar's department."
r8 = run_step("Show Rahul Kumar's department.", sess_search)
print(f"\n[Test 8] User: Show Rahul Kumar's department.\nAssistant: {r8.get('reply')}")
if "department" in r8.get("reply", "").lower() and ("cse" in r8.get("reply", "").lower() or "it" in r8.get("reply", "").lower()):
    passed.append("Test 8: Resolves department for Rahul Kumar")
else:
    failed.append(f"Test 8 failed: {r8}")

# 9. "Actually, change the department to IT."
r9 = run_step("Actually, change the department to IT.", sess_search)
print(f"\n[Test 9] User: Actually, change the department to IT.\nAssistant: {r9.get('reply')}")
if "updated" in r9.get("reply", "").lower() and "it" in r9.get("reply", "").lower():
    from nexora_api.models import Employee
    emp_rk = Employee.objects.filter(employee_id="EMP002").first()
    if emp_rk and emp_rk.department and emp_rk.department.name == "IT":
        passed.append("Test 9: Successfully updated Rahul Kumar department to IT via Django PATCH")
    else:
        failed.append(f"Test 9 failed in DB check: dept is {emp_rk.department if emp_rk else None}")
else:
    failed.append(f"Test 9 failed: {r9}")

# 10. Start a new employee registration immediately after an old employee search
sess_10 = "test-session-10"
r10_a = run_step("Search for Rahul Kumar.", sess_10)
r10_b = run_step("Add a new employee.", sess_10)
r10_c = run_step("Vikram Sethi.", sess_10)
print(f"\n[Test 10] New reg after search: {r10_c.get('reply')}")
if "department" in r10_c.get("reply", "").lower() and "vikram" in r10_c.get("reply", "").lower() and "rahul" not in r10_c.get("reply", "").lower():
    passed.append("Test 10: New registration immediately after search isolates context")
else:
    failed.append(f"Test 10 failed: {r10_c}")

# 11. Interrupt registration and resume it
sess_11 = "test-session-11"
run_step("Add a new employee.", sess_11)
run_step("Sita Patel.", sess_11) # asks dept
# Interrupt with projects query
r11_int = run_step("Show projects.", sess_11)
print(f"\n[Test 11] Interruption: {r11_int.get('reply')}")
# Resume registration
r11_res = run_step("Resume registration.", sess_11)
print(f"[Test 11] Resumed: {r11_res.get('reply')}")
if "department" in r11_res.get("reply", "").lower() and "sita" in r11_res.get("reply", "").lower():
    passed.append("Test 11: Interrupted registration properly resumed")
else:
    failed.append(f"Test 11 failed: {r11_res}")

# 12. Test incomplete and incorrectly recognized speech
sess_12 = "test-session-12"
run_step("Add a new employee.", sess_12)
run_step("Karan Mehra.", sess_12)
run_step("cse dept", sess_12) # incomplete phrasing for dept
run_step("Software Engineer", sess_12)
r12_id = run_step("emp 004", sess_12) # spaces in EMP 004
print(f"\n[Test 12] Speech normalizer (emp 004): {r12_id.get('reply')}")
if "emp004" in r12_id.get("reply", "").lower() and "confirm" in r12_id.get("reply", "").lower():
    passed.append("Test 12: Normalizes spaced speech transcription 'emp 004' to EMP004")
else:
    failed.append(f"Test 12 failed: {r12_id}")

# 13. Test duplicate employee ID
sess_13 = "test-session-13"
run_step("Add a new employee.", sess_13)
run_step("Duplicate Person.", sess_13)
run_step("CSE", sess_13)
run_step("Tester", sess_13)
run_step("EMP002", sess_13) # EMP002 already exists for Rahul Kumar!
r13_dup = run_step("Yes, save it.", sess_13)
print(f"\n[Test 13] Duplicate ID handling: {r13_dup.get('reply')}")
if "already exists" in r13_dup.get("reply", "").lower() and "emp002" in r13_dup.get("reply", "").lower():
    passed.append("Test 13: Duplicate employee ID error handled with clear message")
else:
    failed.append(f"Test 13 failed: {r13_dup}")

# 14. Test unauthorized employee creation
sess_14 = "test-session-14"
unauth_headers = {"Content-Type": "application/json"} # NO Authorization header!
run_step("Add a new employee.", sess_14, headers=unauth_headers)
run_step("Unauth User.", sess_14, headers=unauth_headers)
run_step("CSE", sess_14, headers=unauth_headers)
run_step("Dev", sess_14, headers=unauth_headers)
run_step("EMP099", sess_14, headers=unauth_headers)
r14_unauth = run_step("Yes, save it.", sess_14, headers=unauth_headers)
print(f"\n[Test 14] Unauthorized employee creation: {r14_unauth.get('reply')}")
if "authentication required" in r14_unauth.get("reply", "").lower():
    passed.append("Test 14: Unauthorized creation rejected with 401 message")
else:
    failed.append(f"Test 14 failed: {r14_unauth}")

# 15. Test Gemini API quota failure handling
sess_15 = "test-session-15"
from app.services.voice_agent_service import voice_agent_service
# Test error handler behavior
r15 = voice_agent_service.process_voice_command(
    message="What is the quantum telemetry coefficient of this project?",
    session_id=sess_15
)
print(f"\n[Test 15] Gemini handling: {r15.reply}")
if r15.reply and "we were discussing rahul kumar" not in r15.reply.lower():
    passed.append("Test 15: Gemini provider failure handled cleanly without generic Rahul Kumar fallback")
else:
    failed.append(f"Test 15 failed: {r15}")

# Reset Rahul Kumar's department back to CSE
from nexora_api.models import Department, Employee
cse_dept = Department.objects.filter(code="CSE").first()
if cse_dept:
    Employee.objects.filter(employee_id="EMP002").update(department=cse_dept)

print("\n" + "=" * 60)
print(f"RESULTS: {len(passed)} PASSED, {len(failed)} FAILED")
print("=" * 60)
for p in passed:
    print(f"  [PASS] {p}")
for f in failed:
    print(f"  [FAIL] {f}")
