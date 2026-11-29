from __future__ import annotations

import json
import logging
import os
import re
import threading
from typing import Any
import psycopg
import requests
from pydantic import BaseModel, Field

from app.services.llm_service import llm_service
from app.services.semantic_search_service import semantic_search_service

logger = logging.getLogger(__name__)

DJANGO_API_BASE = "http://127.0.0.1:8000/api"

# Strictly permitted navigation targets
SAFE_ROUTES = {
    "dashboard": "/",
    "home": "/",
    "workspace": "/",
    "customers": "/customers",
    "clients": "/customers",
    "employees": "/employees",
    "employee": "/employees",
    "staff": "/employees",
    "team": "/employees",
    "departments": "/departments",
    "department": "/departments",
    "projects": "/projects",
    "project": "/projects",
    "documents": "/documents",
    "document": "/documents",
    "docs": "/documents",
    "ai assistant": "/documents",
    "rag": "/documents",
    "support": "/support",
    "tickets": "/support",
    "ticket": "/support",
    "support tickets": "/support",
}


class VoiceCommandRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Voice command or transcript from the user")
    user_context: dict[str, Any] | None = Field(default=None, description="Authenticated user metadata")
    conversation_history: list[dict[str, Any]] | None = Field(default=None, description="Recent conversation turns in the active session")
    session_id: str | None = Field(default=None, description="Active session ID")


class VoiceCommandResponse(BaseModel):
    reply: str
    action: str | None = None  # e.g., "navigate", "data_retrieved", "employee_created", "employee_updated"
    action_data: dict[str, Any] | None = None
    tool_executed: str | None = None


class VoiceAgentService:
    def __init__(self) -> None:
        self.db_host = os.getenv("POSTGRES_HOST", "127.0.0.1")
        self.db_port = int(os.getenv("POSTGRES_PORT", "15432"))
        self.db_name = os.getenv("POSTGRES_DB", "nexora")
        self.db_user = os.getenv("POSTGRES_USER", "nexora_user")
        self.db_pass = os.getenv("POSTGRES_PASSWORD", "nexora_password")
        self.session_entities: dict[str, dict[str, Any]] = {}

    def _get_db_connection(self):
        try:
            return psycopg.connect(
                dbname=self.db_name,
                user=self.db_user,
                password=self.db_pass,
                host=self.db_host,
                port=self.db_port,
                connect_timeout=3,
            )
        except Exception as e:
            logger.warning(f"Failed to connect to PostgreSQL ({self.db_host}:{self.db_port}): {e}")
            return None

    def _query_db_direct(self, table: str, search_query: str = "", columns: list[str] | None = None) -> list[dict[str, Any]]:
        conn = self._get_db_connection()
        if not conn:
            return []

        try:
            with conn.cursor() as cur:
                if table == "nexora_api_employee":
                    cur.execute("""
                        SELECT e.id, e.employee_id, e.first_name, e.last_name, e.email, e.job_title, e.is_active, d.name as dept_name
                        FROM nexora_api_employee e
                        LEFT JOIN nexora_api_department d ON e.department_id = d.id
                    """)
                    rows = cur.fetchall()
                    result = []
                    for r in rows:
                        result.append({
                            "id": r[0],
                            "employee_id": r[1],
                            "first_name": r[2],
                            "last_name": r[3],
                            "email": r[4],
                            "job_title": r[5],
                            "is_active": r[6],
                            "department_name": r[7] or "",
                        })
                    return result
                elif table == "nexora_api_department":
                    cur.execute("SELECT id, name, code FROM nexora_api_department")
                    rows = cur.fetchall()
                    return [{"id": r[0], "name": r[1], "code": r[2]} for r in rows]
                elif table == "nexora_api_customer":
                    cur.execute("SELECT id, company_name, contact_name, email, plan_tier, region, is_active FROM nexora_api_customer")
                    rows = cur.fetchall()
                    return [
                        {
                            "id": r[0], "company_name": r[1], "contact_name": r[2], "email": r[3],
                            "plan_tier": r[4], "region": r[5], "is_active": r[6],
                        }
                        for r in rows
                    ]
                elif table == "nexora_api_project":
                    cur.execute("SELECT id, project_code, name, status, priority, progress, description FROM nexora_api_project")
                    rows = cur.fetchall()
                    return [
                        {
                            "id": r[0], "project_code": r[1], "name": r[2], "status": r[3],
                            "priority": r[4], "completion_percentage": r[5], "description": r[6] or "",
                        }
                        for r in rows
                    ]
                elif table == "nexora_api_supportticket":
                    cur.execute("SELECT id, ticket_number, subject, description, priority, status FROM nexora_api_supportticket")
                    rows = cur.fetchall()
                    return [
                        {
                            "id": r[0], "ticket_number": r[1], "subject": r[2], "description": r[3] or "",
                            "priority": r[4], "status": r[5],
                        }
                        for r in rows
                    ]
                elif table == "nexora_api_task":
                    cur.execute("SELECT id, title, description, priority, status, due_date FROM nexora_api_task")
                    rows = cur.fetchall()
                    return [
                        {
                            "id": r[0], "title": r[1], "description": r[2] or "",
                            "priority": r[3], "status": r[4], "due_date": str(r[5]) if r[5] else None,
                        }
                        for r in rows
                    ]
        except Exception as e:
            logger.warning(f"DB query error on {table}: {e}")
        finally:
            conn.close()
        return []

    def _django_get(self, endpoint: str, auth_token: str | None = None, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        # First attempt via Django REST API
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}" if not auth_token.startswith("Bearer ") else auth_token

        url = f"{DJANGO_API_BASE}/{endpoint.lstrip('/')}"
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=3)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data
                if isinstance(data, dict) and "results" in data:
                    return data["results"]
                return [data]
        except Exception as exc:
            logger.warning(f"Django API {url} error: {exc}")

        # Seamless database fallback for reads
        if "employees" in endpoint:
            return self._query_db_direct("nexora_api_employee")
        elif "departments" in endpoint:
            return self._query_db_direct("nexora_api_department")
        elif "customers" in endpoint:
            return self._query_db_direct("nexora_api_customer")
        elif "projects" in endpoint:
            return self._query_db_direct("nexora_api_project")
        elif "support-tickets" in endpoint:
            return self._query_db_direct("nexora_api_supportticket")
        elif "tasks" in endpoint:
            return self._query_db_direct("nexora_api_task")

        return []

    def _django_post(self, endpoint: str, data: dict[str, Any], auth_token: str | None = None) -> tuple[int, Any]:
        """Performs authenticated POST against Django REST API."""
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}" if not auth_token.startswith("Bearer ") else auth_token

        url = f"{DJANGO_API_BASE}/{endpoint.lstrip('/')}"
        try:
            resp = requests.post(url, headers=headers, json=data, timeout=5)
            try:
                res_data = resp.json()
            except Exception:
                res_data = {"text": resp.text}
            return resp.status_code, res_data
        except Exception as exc:
            logger.warning(f"Django POST API {url} error: {exc}")
            return 500, {"error": str(exc)}

    def _django_patch(self, endpoint: str, data: dict[str, Any], auth_token: str | None = None) -> tuple[int, Any]:
        """Performs authenticated PATCH against Django REST API."""
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}" if not auth_token.startswith("Bearer ") else auth_token

        url = f"{DJANGO_API_BASE}/{endpoint.lstrip('/')}"
        try:
            resp = requests.patch(url, headers=headers, json=data, timeout=5)
            try:
                res_data = resp.json()
            except Exception:
                res_data = {"text": resp.text}
            return resp.status_code, res_data
        except Exception as exc:
            logger.warning(f"Django PATCH API {url} error: {exc}")
            return 500, {"error": str(exc)}

    def _resolve_department(self, dept_name_or_code: str, auth_token: str | None = None) -> tuple[int | None, str]:
        """Resolves department name/code to ID and canonical name."""
        raw = dept_name_or_code.strip()
        if not raw:
            return None, ""
        clean = re.sub(r'\b(department|dept|the)\b', '', raw, flags=re.IGNORECASE).strip()
        lower_clean = clean.lower()

        depts = self._django_get("/departments/", auth_token=auth_token)
        for d in depts:
            d_name = str(d.get("name", "")).strip()
            d_code = str(d.get("code", "")).strip()
            if (
                lower_clean == d_name.lower()
                or lower_clean == d_code.lower()
                or (lower_clean == "it" and d_name.upper() == "IT")
                or (lower_clean == "cse" and d_name.upper() == "CSE")
                or lower_clean in d_name.lower()
            ):
                return d.get("id"), d_name

        # If not found and auth_token is present, create new department in Django
        if auth_token and len(clean) >= 2:
            code = clean.upper().replace(" ", "_")[:20]
            name = clean.title() if len(clean) > 4 else clean.upper()
            status, res = self._django_post("/departments/", {"name": name, "code": code}, auth_token=auth_token)
            if status in (200, 201) and isinstance(res, dict) and "id" in res:
                return res["id"], res.get("name", name)

        return None, clean

    def execute_tool(self, tool_name: str, args: dict[str, Any], auth_token: str | None = None) -> dict[str, Any]:
        """Executes safe controlled enterprise tools."""
        if tool_name == "navigate_to_page":
            target = str(args.get("page_name", "")).strip().lower()
            route = SAFE_ROUTES.get(target)
            if not route:
                for k, v in SAFE_ROUTES.items():
                    if k in target:
                        route = v
                        break

            if route:
                return {
                    "success": True,
                    "action": "navigate",
                    "route": route,
                    "destination": target,
                    "message": f"Opening {target.capitalize()} page."
                }
            return {
                "success": False,
                "message": f"I couldn't find an authorized page named '{target}'. Available pages include Dashboard, Customers, Employees, Departments, Projects, Documents, and Support."
            }

        elif tool_name == "create_employee":
            first_name = str(args.get("first_name", "")).strip()
            last_name = str(args.get("last_name", "")).strip()
            employee_id = re.sub(r'\s+', '', str(args.get("employee_id", "")).strip().upper())
            job_title = str(args.get("job_title", "")).strip()
            dept_input = str(args.get("department", "")).strip()
            email = str(args.get("email", "")).strip()

            if not first_name:
                return {"success": False, "error": "First name is required."}
            if not employee_id:
                return {"success": False, "error": "Employee ID is required."}
            if not job_title:
                return {"success": False, "error": "Job title is required."}

            if not email:
                email = f"{employee_id.lower()}@nexora.com"

            dept_id = None
            dept_name = ""
            if dept_input:
                dept_id, dept_name = self._resolve_department(dept_input, auth_token=auth_token)

            payload = {
                "employee_id": employee_id,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "job_title": job_title,
                "department": dept_id,
                "is_active": True,
            }

            status_code, resp_data = self._django_post("/employees/", payload, auth_token=auth_token)
            if status_code == 201:
                return {
                    "success": True,
                    "employee": resp_data,
                    "message": f"Employee {first_name} {last_name}".strip() + f" ({employee_id}) has been successfully created."
                }
            elif status_code == 400:
                err_msg = "Validation error."
                if isinstance(resp_data, dict):
                    if "employee_id" in resp_data:
                        err_msg = f"An employee with ID {employee_id} already exists."
                    elif "email" in resp_data:
                        err_msg = f"An employee with email {email} already exists."
                    else:
                        err_msg = str(resp_data)
                return {"success": False, "status_code": 400, "error": err_msg}
            elif status_code == 401:
                return {"success": False, "status_code": 401, "error": "Authentication required to create an employee. Please sign in to your NEXORA account."}
            else:
                return {"success": False, "status_code": status_code, "error": f"Failed to create employee (status {status_code}): {resp_data}"}

        elif tool_name == "update_employee":
            emp_id_or_name = str(args.get("employee_id_or_name") or args.get("employee_id") or args.get("name") or "").strip()
            employees = self._django_get("/employees/", auth_token=auth_token)
            target_emp = None
            clean_lookup = re.sub(r'\s+', '', emp_id_or_name.upper())

            for e in employees:
                e_id_clean = re.sub(r'\s+', '', str(e.get("employee_id", "")).upper())
                full = f"{e.get('first_name', '')} {e.get('last_name', '')}".strip().lower()
                if (
                    (clean_lookup and clean_lookup == e_id_clean)
                    or (emp_id_or_name.lower() in full)
                    or (emp_id_or_name.lower() == e.get("first_name", "").lower())
                ):
                    target_emp = e
                    break

            if not target_emp:
                return {"success": False, "error": f"No employee found matching '{emp_id_or_name}'."}

            update_payload: dict[str, Any] = {}
            if "department" in args and args["department"]:
                d_id, d_name = self._resolve_department(str(args["department"]), auth_token=auth_token)
                if d_id:
                    update_payload["department"] = d_id
            if "job_title" in args and args["job_title"]:
                update_payload["job_title"] = str(args["job_title"]).strip()
            if "email" in args and args["email"]:
                update_payload["email"] = str(args["email"]).strip()
            if "phone_number" in args and args["phone_number"]:
                update_payload["phone_number"] = str(args["phone_number"]).strip()

            if not update_payload:
                return {"success": False, "error": "No valid fields provided to update."}

            pk = target_emp.get("id")
            status_code, resp_data = self._django_patch(f"/employees/{pk}/", update_payload, auth_token=auth_token)
            if status_code == 200:
                emp_name = f"{resp_data.get('first_name', '')} {resp_data.get('last_name', '')}".strip()
                dept_name = resp_data.get("department_name") or "updated"
                return {
                    "success": True,
                    "employee": resp_data,
                    "message": f"Successfully updated {emp_name}'s details. Department: {dept_name}."
                }
            elif status_code == 401:
                return {"success": False, "status_code": 401, "error": "Authentication required to update an employee."}
            else:
                return {"success": False, "status_code": status_code, "error": f"Failed to update employee: {resp_data}"}

        elif tool_name == "search_employees":
            raw_q = str(args.get("query", "")).strip().lower()
            q = re.sub(r'^(search for|find|show me|look for|who is)\s+', '', raw_q).strip()

            employees = self._django_get("/employees/", auth_token=auth_token)
            if q:
                matches = [
                    e for e in employees
                    if q in e.get("first_name", "").lower()
                    or q in e.get("last_name", "").lower()
                    or q in f"{e.get('first_name', '')} {e.get('last_name', '')}".lower()
                    or q in e.get("email", "").lower()
                    or q in e.get("job_title", "").lower()
                    or q in e.get("employee_id", "").lower()
                    or q in str(e.get("department_name", "")).lower()
                ]
                if not matches:
                    stopwords = {"in", "on", "at", "the", "a", "an", "and", "or", "of", "to", "for", "records", "employee", "employees", "staff", "team", "show", "matching"}
                    tokens = [w for w in q.split() if len(w) > 2 and w not in stopwords]
                    for token in tokens:
                        token_matches = [
                            e for e in employees
                            if token in e.get("first_name", "").lower()
                            or token in e.get("last_name", "").lower()
                            or token in e.get("job_title", "").lower()
                            or token in str(e.get("department_name", "")).lower()
                        ]
                        if token_matches:
                            matches = token_matches
                            break
            else:
                matches = employees[:5]

            simplified = [
                {
                    "name": f"{e.get('first_name', '')} {e.get('last_name', '')}".strip(),
                    "email": e.get("email"),
                    "job_title": e.get("job_title"),
                    "department": e.get("department_name"),
                    "employee_id": e.get("employee_id"),
                    "is_active": e.get("is_active"),
                }
                for e in matches[:5]
            ]
            return {"count": len(simplified), "employees": simplified, "search_term": q}

        elif tool_name == "search_projects":
            raw_q = str(args.get("query", "")).strip().lower()
            q = re.sub(r'^(search for|find|show me|look for)\s+', '', raw_q).strip()

            projects = self._django_get("/projects/", auth_token=auth_token)
            if q:
                matches = [
                    p for p in projects
                    if q in p.get("name", "").lower()
                    or q in p.get("project_code", "").lower()
                    or q in p.get("description", "").lower()
                ]
            else:
                matches = projects[:5]

            simplified = [
                {
                    "name": p.get("name"),
                    "code": p.get("project_code"),
                    "status": p.get("status_display") or p.get("status"),
                    "priority": p.get("priority_display") or p.get("priority"),
                    "completion": p.get("completion_percentage"),
                }
                for p in matches[:5]
            ]
            return {"count": len(simplified), "projects": simplified, "search_term": q}

        elif tool_name == "search_tasks":
            raw_q = str(args.get("query", "")).strip().lower()
            q = re.sub(r'^(search for|find|show me|look for)\s+', '', raw_q).strip()

            tasks = self._django_get("/tasks/", auth_token=auth_token)
            if q:
                matches = [
                    t for t in tasks
                    if q in t.get("title", "").lower()
                    or q in t.get("description", "").lower()
                    or q in str(t.get("assigned_to_name", "")).lower()
                ]
            else:
                matches = tasks[:5]

            simplified = [
                {
                    "title": t.get("title"),
                    "status": t.get("status_display") or t.get("status"),
                    "priority": t.get("priority_display") or t.get("priority"),
                    "assigned_to": t.get("assigned_to_name"),
                    "due_date": t.get("due_date"),
                }
                for t in matches[:5]
            ]
            return {"count": len(simplified), "tasks": simplified, "search_term": q}

        elif tool_name == "search_customers":
            raw_q = str(args.get("query", "")).strip().lower()
            q = re.sub(r'^(search for|find|show me|look for)\s+', '', raw_q).strip()

            customers = self._django_get("/customers/", auth_token=auth_token)
            if q:
                matches = [
                    c for c in customers
                    if q in c.get("company_name", "").lower()
                    or q in c.get("contact_name", "").lower()
                    or q in c.get("email", "").lower()
                ]
            else:
                matches = customers[:5]

            simplified = [
                {
                    "company_name": c.get("company_name"),
                    "contact_name": c.get("contact_name"),
                    "plan": c.get("plan_tier"),
                    "region": c.get("region"),
                    "is_active": c.get("is_active"),
                }
                for c in matches[:5]
            ]
            return {"count": len(simplified), "customers": simplified, "search_term": q}

        elif tool_name == "search_support_tickets":
            raw_q = str(args.get("query", "")).strip().lower()
            q = re.sub(r'^(search for|find|show me|look for)\s+', '', raw_q).strip()

            tickets = self._django_get("/support-tickets/", auth_token=auth_token)
            if q:
                matches = [
                    t for t in tickets
                    if q in t.get("subject", "").lower()
                    or q in t.get("description", "").lower()
                    or q in t.get("ticket_number", "").lower()
                ]
            else:
                matches = tickets[:5]

            simplified = [
                {
                    "number": t.get("ticket_number"),
                    "subject": t.get("subject"),
                    "status": t.get("status_display") or t.get("status"),
                    "priority": t.get("priority_display") or t.get("priority"),
                    "customer": t.get("customer_name"),
                }
                for t in matches[:5]
            ]
            return {"count": len(simplified), "tickets": simplified, "search_term": q}

        elif tool_name == "search_documents":
            q = str(args.get("query", "")).strip()
            try:
                res = semantic_search_service.search(query=q, limit=3)
                results = [
                    {
                        "filename": r.get("filename"),
                        "text": (r.get("text") or "")[:200] + "...",
                        "score": r.get("score"),
                    }
                    for r in res.get("results", [])
                ]
                return {"count": len(results), "documents": results}
            except Exception as e:
                return {"count": 0, "documents": [], "error": str(e)}

        elif tool_name == "get_employee_details":
            name_or_id = str(args.get("name_or_id") or args.get("query") or args.get("employee_id") or "").strip().lower()
            clean_lookup = re.sub(r'\s+', '', name_or_id.upper())
            employees = self._django_get("/employees/", auth_token=auth_token)
            found = None
            for e in employees:
                e_full = f"{e.get('first_name', '')} {e.get('last_name', '')}".lower()
                e_id_clean = re.sub(r'\s+', '', str(e.get("employee_id", "")).upper())
                if (
                    clean_lookup == e_id_clean
                    or name_or_id in e_full
                    or name_or_id in e.get("first_name", "").lower()
                    or name_or_id in e.get("last_name", "").lower()
                ):
                    found = e
                    break
            if found:
                dept = found.get("department_name") or "General"
                return {
                    "found": True,
                    "employee": {
                        "name": f"{found.get('first_name', '')} {found.get('last_name', '')}".strip(),
                        "employee_id": found.get("employee_id"),
                        "email": found.get("email"),
                        "job_title": found.get("job_title"),
                        "department": dept,
                        "is_active": found.get("is_active", True),
                    },
                    "message": f"{found.get('first_name')} {found.get('last_name')} is a {found.get('job_title')} in the {dept} department."
                }
            return {"found": False, "message": f"No employee found matching '{name_or_id}'."}

        elif tool_name == "get_project_details":
            name_or_code = str(args.get("name_or_code") or args.get("query") or "").strip().lower()
            projects = self._django_get("/projects/", auth_token=auth_token)
            found = None
            for p in projects:
                p_name = str(p.get("name", "")).lower()
                p_code = str(p.get("project_code", "")).lower()
                if name_or_code in p_name or name_or_code in p_code:
                    found = p
                    break
            if found:
                status = found.get("status_display") or found.get("status") or "Active"
                return {
                    "found": True,
                    "project": {
                        "name": found.get("name"),
                        "code": found.get("project_code"),
                        "status": status,
                        "priority": found.get("priority_display") or found.get("priority"),
                        "completion": found.get("completion_percentage"),
                        "description": found.get("description"),
                    },
                    "message": f"Project {found.get('name')} ({found.get('project_code')}) is {status} with {found.get('completion_percentage', 0)}% completion."
                }
            return {"found": False, "message": f"No project found matching '{name_or_code}'."}

        elif tool_name == "get_my_pending_tasks":
            tasks = self._django_get("/tasks/", auth_token=auth_token)
            pending = [
                t for t in tasks
                if str(t.get("status", "")).upper() not in ("COMPLETED", "DONE", "CLOSED")
            ]
            simplified = [
                {
                    "title": t.get("title"),
                    "priority": t.get("priority_display") or t.get("priority"),
                    "status": t.get("status_display") or t.get("status"),
                    "due_date": t.get("due_date"),
                }
                for t in pending[:5]
            ]
            return {"count": len(simplified), "tasks": simplified}

        elif tool_name == "get_dashboard_summary":
            employees = self._django_get("/employees/", auth_token=auth_token)
            customers = self._django_get("/customers/", auth_token=auth_token)
            projects = self._django_get("/projects/", auth_token=auth_token)
            tickets = self._django_get("/support-tickets/", auth_token=auth_token)
            return {
                "total_employees": len(employees),
                "total_customers": len(customers),
                "total_projects": len(projects),
                "total_support_tickets": len(tickets),
            }

        return {"error": f"Tool '{tool_name}' is not recognized."}

    def _extract_search_name(self, msg: str) -> str:
        """Extract a person name / search keyword from a natural language query."""
        m = re.search(r"(?:search\s+for|find|who\s+is|look\s+for|details\s+of|named?|called?)\s+([A-Za-z][A-Za-z\s\-\.]{1,30})", msg, re.IGNORECASE)
        raw = m.group(1).strip() if m else msg.strip()
        raw = re.split(r"\b(in|on|at|from|with|and|then|records?|directory|details?|profile|matching)\b", raw, flags=re.IGNORECASE)[0].strip()
        stopwords = {"the", "a", "an", "employee", "employees", "staff", "team", "member", "members", "person", "records", "record", "show", "me", "find", "search", "for"}
        tokens = [w for w in raw.split() if w.lower() not in stopwords]
        if tokens:
            return " ".join(tokens)
        return raw

    def _fallback_intent_resolver(self, lower_msg: str, clean_msg: str, auth_token: str | None) -> VoiceCommandResponse | None:
        """Deterministic enterprise tool executor for searches and metrics."""
        # 1. Customer searches
        if "customer" in lower_msg or "client" in lower_msg or "company" in lower_msg:
            target = clean_msg
            for remove_word in ["search for", "find", "show me", "look for", "customer", "customers", "clients"]:
                target = re.sub(remove_word, "", target, flags=re.IGNORECASE).strip()
            target = target.strip()

            c_data = self.execute_tool("search_customers", {"query": target}, auth_token)
            count = c_data.get("count", 0)
            custs = c_data.get("customers", [])
            if count > 0:
                names = ", ".join([c["company_name"] for c in custs[:2]])
                return VoiceCommandResponse(
                    reply=f"Found {count} matching customer{'s' if count != 1 else ''}: {names}.",
                    action="data_retrieved",
                    action_data=c_data,
                    tool_executed="search_customers",
                )
            return VoiceCommandResponse(
                reply=f"No customers found matching '{target}'.",
                action="data_retrieved",
                action_data=c_data,
                tool_executed="search_customers",
            )

        # 2. Project searches
        if "project" in lower_msg:
            target = clean_msg
            for remove_word in ["search for", "find", "show me", "look for", "project", "projects"]:
                target = re.sub(remove_word, "", target, flags=re.IGNORECASE).strip()
            target = target.strip()

            p_data = self.execute_tool("search_projects", {"query": target}, auth_token)
            count = p_data.get("count", 0)
            projs = p_data.get("projects", [])
            if count > 0:
                names = ", ".join([p["name"] for p in projs[:2]])
                return VoiceCommandResponse(
                    reply=f"Found {count} project{'s' if count != 1 else ''}: {names}.",
                    action="data_retrieved",
                    action_data=p_data,
                    tool_executed="search_projects",
                )
            return VoiceCommandResponse(
                reply=f"No projects found matching '{target}'.",
                action="data_retrieved",
                action_data=p_data,
                tool_executed="search_projects",
            )

        # 3. Employee searches
        m_emp = re.search(r'(?:search|find|show|look for|who is|who\'s|details of|tell me about)\s+(?:(?:for|the|an|a)\s+)?(?:employee|team member|staff)?\s*([a-zA-Z][a-zA-Z\s\-\.]{1,30})', lower_msg)
        has_search_verb = bool(re.search(r'\b(search|find|look up|look for|fetch|get me|pull up|who is|who\'s|tell me about)\b', lower_msg))
        is_employee_context = (
            "employee" in lower_msg or "team" in lower_msg or "staff" in lower_msg
            or "colleague" in lower_msg or "member" in lower_msg
        )
        if (is_employee_context and has_search_verb) or m_emp:
            target = self._extract_search_name(clean_msg)
            e_data = self.execute_tool("search_employees", {"query": target}, auth_token)
            count = e_data.get("count", 0)
            emps = e_data.get("employees", [])

            if count > 0:
                names = ", ".join([f"{e['name']} ({e.get('job_title') or 'Staff'})" for e in emps[:2]])
                more = f" and {count - 2} more" if count > 2 else ""
                return VoiceCommandResponse(
                    reply=f"Found {count} employee{'s' if count != 1 else ''}: {names}{more}.",
                    action="data_retrieved",
                    action_data=e_data,
                    tool_executed="search_employees",
                )
            else:
                return VoiceCommandResponse(
                    reply=f"I couldn't find any employee profiles matching '{target}'.",
                    action="data_retrieved",
                    action_data=e_data,
                    tool_executed="search_employees",
                )

        # 4. Support ticket searches
        if "ticket" in lower_msg or "support" in lower_msg:
            t_data = self.execute_tool("search_support_tickets", {"query": clean_msg}, auth_token)
            count = t_data.get("count", 0)
            return VoiceCommandResponse(
                reply=f"Found {count} support ticket records in your workspace.",
                action="data_retrieved",
                action_data=t_data,
                tool_executed="search_support_tickets",
            )

        # 5. Document / Policy searches
        if "document" in lower_msg or "policy" in lower_msg or "doc" in lower_msg:
            d_data = self.execute_tool("search_documents", {"query": clean_msg}, auth_token)
            count = d_data.get("count", 0)
            return VoiceCommandResponse(
                reply=f"Found {count} document sections matching your search in the knowledge base.",
                action="data_retrieved",
                action_data=d_data,
                tool_executed="search_documents",
            )

        # 6. Dashboard / Overview
        if "summary" in lower_msg or "metrics" in lower_msg or "stats" in lower_msg or "overview" in lower_msg:
            s_data = self.execute_tool("get_dashboard_summary", {}, auth_token)
            return VoiceCommandResponse(
                reply=f"Your NEXORA workspace has {s_data.get('total_employees', 0)} employees, {s_data.get('total_customers', 0)} customers, {s_data.get('total_projects', 0)} projects, and {s_data.get('total_support_tickets', 0)} support tickets.",
                action="data_retrieved",
                action_data=s_data,
                tool_executed="get_dashboard_summary",
            )

        return None

    def _hydrate_entities_from_history(self, conversation_history: list[dict[str, Any]], last_entities: dict[str, Any], auth_token: str | None) -> None:
        """Re-populates session entity memory from conversation history turns."""
        if last_entities.get("last_employee"):
            return

        employees = self._django_get("/employees/", auth_token=auth_token)
        if not employees:
            return

        for turn in reversed((conversation_history or [])[-10:]):
            if turn.get("sender") != "agent":
                continue
            text = (turn.get("text") or "").lower()
            for emp in employees:
                fname = (emp.get("first_name") or "").lower()
                lname = (emp.get("last_name") or "").lower()
                full = f"{fname} {lname}".strip()
                if full and full in text:
                    dept = emp.get("department_name") or "General"
                    last_entities["last_employee"] = {
                        "name": f"{emp.get('first_name', '')} {emp.get('last_name', '')}".strip(),
                        "employee_id": emp.get("employee_id"),
                        "email": emp.get("email"),
                        "job_title": emp.get("job_title"),
                        "department": dept,
                        "is_active": emp.get("is_active", True),
                    }
                    return

    def _build_reply_from_tool_result(self, tool_name: str, tool_result: dict[str, Any], user_msg: str) -> str:
        """Constructs natural spoken reply directly from tool output."""
        if tool_name == "create_employee":
            if tool_result.get("success"):
                return tool_result.get("message", "Employee created successfully.")
            return f"Failed to create employee: {tool_result.get('error', 'Unknown error')}."

        if tool_name == "update_employee":
            if tool_result.get("success"):
                return tool_result.get("message", "Employee updated successfully.")
            return f"Failed to update employee: {tool_result.get('error', 'Unknown error')}."

        if tool_name == "search_employees":
            count = tool_result.get("count", 0)
            emps = tool_result.get("employees", [])
            if count == 0:
                term = tool_result.get("search_term", "")
                return f"I couldn't find any employees matching '{term}'. Try a different spelling or search by department."
            names = ", ".join([f"{e['name']} ({e.get('job_title') or 'Staff'})" for e in emps[:2]])
            more = f" and {count - 2} more" if count > 2 else ""
            return f"Found {count} employee{'s' if count != 1 else ''}: {names}{more}."

        if tool_name == "get_employee_details":
            if tool_result.get("found"):
                emp = tool_result.get("employee", {})
                return (
                    f"{emp.get('name')} is a {emp.get('job_title', 'team member')} "
                    f"in the {emp.get('department', 'General')} department. "
                    f"Employee ID: {emp.get('employee_id')}."
                )
            return tool_result.get("message", "Employee not found.")

        if tool_name == "search_customers":
            count = tool_result.get("count", 0)
            custs = tool_result.get("customers", [])
            if count == 0:
                return "No customers found matching your search."
            names = ", ".join([c["company_name"] for c in custs[:2]])
            return f"Found {count} customer{'s' if count != 1 else ''}: {names}."

        if tool_name == "search_projects":
            count = tool_result.get("count", 0)
            projs = tool_result.get("projects", [])
            if count == 0:
                return "No projects found matching your search."
            names = ", ".join([p["name"] for p in projs[:2]])
            return f"Found {count} project{'s' if count != 1 else ''}: {names}."

        if tool_name == "search_tasks":
            count = tool_result.get("count", 0)
            tasks = tool_result.get("tasks", [])
            if count == 0:
                return "No tasks found matching your search."
            titles = ", ".join([t["title"] for t in tasks[:2]])
            return f"Found {count} task{'s' if count != 1 else ''}: {titles}."

        if tool_name == "search_support_tickets":
            count = tool_result.get("count", 0)
            return f"Found {count} support ticket{'s' if count != 1 else ''} in your workspace."

        if tool_name == "search_documents":
            count = tool_result.get("count", 0)
            return f"Found {count} document section{'s' if count != 1 else ''} matching your search."

        if tool_name == "get_my_pending_tasks":
            count = tool_result.get("count", 0)
            tasks = tool_result.get("tasks", [])
            if count == 0:
                return "You currently have no pending tasks."
            titles = ", ".join([f"{t['title']} ({t.get('priority', '')})" for t in tasks[:2]])
            more = f" and {count - 2} more" if count > 2 else ""
            return f"You have {count} pending task{'s' if count != 1 else ''}: {titles}{more}."

        if tool_name == "get_dashboard_summary":
            return (
                f"Your NEXORA workspace has {tool_result.get('total_employees', 0)} employees, "
                f"{tool_result.get('total_customers', 0)} customers, "
                f"{tool_result.get('total_projects', 0)} projects, and "
                f"{tool_result.get('total_support_tickets', 0)} support tickets."
            )

        if tool_name == "get_project_details":
            if tool_result.get("found"):
                p = tool_result.get("project", {})
                return (
                    f"Project {p.get('name')} ({p.get('code')}) is {p.get('status', 'active')} "
                    f"with {p.get('completion', 0)}% completion."
                )
            return tool_result.get("message", "Project not found.")

        msg = tool_result.get("message")
        if msg:
            return msg
        count = tool_result.get("count", 0)
        return f"Found {count} records matching your request."

    def _extract_registration_slots(self, text: str, reg: dict[str, Any]) -> None:
        """Extracts employee registration slots from spoken natural English."""
        text_clean = re.sub(r'[.,!?]+$', '', text).strip()
        lower = text_clean.lower()
        known_depts = ("cse", "engineering", "it", "information technology", "sales", "marketing", "hr", "finance")

        # 1. Employee ID: "EMP003", "emp 003", "EMP-003", "ID is EMP003", "emp 004"
        m_id = re.search(r'\b(?:id(?:\s+is)?|employee\s+id(?:\s+is)?|use)?\s*(EMP\s*[\-_]?\s*\d+|\bE\d{3,5}\b)', text_clean, re.IGNORECASE)
        if m_id:
            reg["employee_id"] = re.sub(r'[\s\-_]+', '', m_id.group(1).upper())

        # 2. Department: "CSE", "Engineering", "IT", "cse dept", "in CSE", "department is CSE"
        clean_dept_candidate = re.sub(r'\b(department|dept|in|the|works|is)\b', '', text_clean, flags=re.IGNORECASE).strip()
        if clean_dept_candidate.lower() in known_depts:
            cand = clean_dept_candidate.strip()
            reg["department"] = cand.upper() if len(cand) <= 3 else cand.title()
        else:
            m_dept = re.search(r'\b(?:department\s+is|works\s+in|dept\s+is|in\s+the|in)\s+([A-Za-z0-9\s]+?)(?:\s+department|\s+dept|\s+as|\s+with|\.|$)', text_clean, re.IGNORECASE)
            if m_dept:
                cand = m_dept.group(1).strip()
                if cand.lower() in known_depts:
                    reg["department"] = cand.upper() if len(cand) <= 3 else cand.title()

        # 3. Full Name
        if not reg.get("full_name"):
            m_name = re.search(r'\b(?:named?|called?|name\s+is|his\s+name\s+is|her\s+name\s+is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)', text_clean)
            if m_name:
                full = m_name.group(1).strip()
                reg["full_name"] = full
                parts = full.split()
                reg["first_name"] = parts[0]
                reg["last_name"] = " ".join(parts[1:]) if len(parts) > 1 else ""
            else:
                words = [w.strip(".,!?") for w in text_clean.split()]
                if (
                    1 <= len(words) <= 3
                    and not any(w.lower() in ("cse", "it", "engineering", "emp", "add", "new", "employee", "yes", "save", "confirm", "search", "who", "what") for w in words)
                    and all(re.match(r'^[A-Za-z\.\-]+$', w) for w in words)
                ):
                    full = " ".join([w.capitalize() for w in words])
                    reg["full_name"] = full
                    reg["first_name"] = words[0].capitalize()
                    reg["last_name"] = " ".join([w.capitalize() for w in words[1:]]) if len(words) > 1 else ""

        # Multi-attribute sentence: e.g. "Rahul Kumar works in the CSE department."
        m_multi = re.search(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(?:works\s+in|is\s+in)\s+(?:the\s+)?([A-Za-z]+)\s+department', text_clean)
        if m_multi:
            full = m_multi.group(1).strip()
            reg["full_name"] = full
            parts = full.split()
            reg["first_name"] = parts[0]
            reg["last_name"] = " ".join(parts[1:]) if len(parts) > 1 else ""
            dept_word = m_multi.group(2).strip()
            reg["department"] = dept_word.upper() if len(dept_word) <= 3 else dept_word.title()

        # 4. Job Title
        m_title = re.search(r'\b(?:job\s+title\s+is|title\s+is|role\s+is|position\s+is|as\s+a|as\s+an)\s+([A-Za-z\s]+?)(?:\s+in|\s+with|\s+and|\.|$)', text_clean, re.IGNORECASE)
        if m_title:
            cand = m_title.group(1).strip()
            if cand.lower() not in known_depts:
                reg["job_title"] = cand.title()
        elif reg.get("full_name") and reg.get("department") and not reg.get("job_title"):
            has_dept_indicator = any(d in lower for d in known_depts) or "department" in lower or "dept" in lower
            if not m_id and not has_dept_indicator:
                clean_role = re.sub(r'^(his|her|the|he\s+is\s+a|she\s+is\s+a)?\s*(job\s+title\s+is|role\s+is|title\s+is)?\s*', '', text_clean, flags=re.IGNORECASE).strip()
                if clean_role and len(clean_role) > 1:
                    reg["job_title"] = clean_role.title()

    def _handle_employee_registration(
        self,
        clean_msg: str,
        lower_msg: str,
        last_entities: dict[str, Any],
        auth_token: str | None,
    ) -> VoiceCommandResponse:
        """Handles multi-turn conversational registration state machine."""
        reg = last_entities.setdefault("registration", {
            "step": "collecting",
            "full_name": None,
            "first_name": None,
            "last_name": None,
            "department": None,
            "job_title": None,
            "employee_id": None,
            "email": None,
        })
        last_entities["active_flow"] = "create_employee"

        # Check for explicit cancellation
        if any(w in lower_msg for w in ("cancel registration", "cancel", "don't save", "never mind", "forget it", "stop")):
            last_entities["active_flow"] = None
            last_entities["registration"] = None
            return VoiceCommandResponse(reply="Employee registration has been cancelled. How else can I assist you?")

        # Check for corrections during registration
        if "actually" in lower_msg or "change" in lower_msg:
            if "department" in lower_msg or "dept" in lower_msg:
                m_cdept = re.search(r'(?:to|is)\s+([A-Za-z0-9]+)', lower_msg)
                if m_cdept:
                    d_val = m_cdept.group(1).strip()
                    reg["department"] = d_val.upper() if len(d_val) <= 3 else d_val.title()
            if "title" in lower_msg or "role" in lower_msg:
                m_ctitle = re.search(r'(?:to|is)\s+([A-Za-z\s]+)$', lower_msg)
                if m_ctitle:
                    reg["job_title"] = m_ctitle.group(1).strip().title()
            if "id" in lower_msg or "employee id" in lower_msg:
                m_cid = re.search(r'(?:to|is|use)\s*(EMP\s*[\-_]?\s*\d+|\w+\d+)', clean_msg, re.IGNORECASE)
                if m_cid:
                    reg["employee_id"] = re.sub(r'[\s\-_]+', '', m_cid.group(1).upper())

        # If currently in confirmation step
        if reg.get("step") == "confirming":
            if any(w in lower_msg for w in ("yes", "save", "save it", "confirm", "proceed", "go ahead", "sure", "create it")):
                tool_args = {
                    "first_name": reg.get("first_name", ""),
                    "last_name": reg.get("last_name", ""),
                    "department": reg.get("department", ""),
                    "job_title": reg.get("job_title", ""),
                    "employee_id": reg.get("employee_id", ""),
                    "email": reg.get("email") or f"{reg.get('employee_id', 'emp').lower()}@nexora.com",
                }
                res = self.execute_tool("create_employee", tool_args, auth_token=auth_token)

                if res.get("success"):
                    last_entities["active_flow"] = None
                    last_entities["registration"] = None
                    created = res.get("employee", {})
                    last_entities["last_employee"] = {
                        "name": f"{created.get('first_name', '')} {created.get('last_name', '')}".strip() or reg.get("full_name"),
                        "employee_id": created.get("employee_id") or reg.get("employee_id"),
                        "email": created.get("email"),
                        "job_title": created.get("job_title") or reg.get("job_title"),
                        "department": created.get("department_name") or reg.get("department"),
                        "is_active": True,
                    }
                    return VoiceCommandResponse(
                        reply=f"Employee {reg.get('full_name')} has been successfully created.",
                        action="employee_created",
                        action_data=res,
                        tool_executed="create_employee",
                    )
                else:
                    if res.get("status_code") == 400:
                        reg["step"] = "collecting"
                        reg["employee_id"] = None
                        return VoiceCommandResponse(
                            reply=f"Failed to create employee: {res.get('error')}. What employee ID would you like to use instead?"
                        )
                    elif res.get("status_code") == 401:
                        return VoiceCommandResponse(
                            reply="Authentication required to create an employee. Please sign in to your NEXORA account."
                        )
                    else:
                        return VoiceCommandResponse(
                            reply=f"Failed to save employee: {res.get('error', 'Server error')}. Would you like to try again or cancel?"
                        )

        # Extract slots from the user input
        self._extract_registration_slots(clean_msg, reg)

        # Determine next missing field in orderly sequence
        fn = reg.get("first_name") or reg.get("full_name") or "they"

        if not reg.get("full_name"):
            return VoiceCommandResponse(reply="Sure! Let's add a new employee. What is their full name?")

        if not reg.get("department"):
            return VoiceCommandResponse(reply=f"Which department does {fn} belong to?")

        if not reg.get("job_title"):
            return VoiceCommandResponse(reply=f"What is {fn}'s job title?")

        if not reg.get("employee_id"):
            return VoiceCommandResponse(reply="What is the employee ID?")

        # All 4 required fields collected -> prompt confirmation
        reg["step"] = "confirming"
        return VoiceCommandResponse(
            reply=f"Please confirm: {reg['full_name']}, {reg['employee_id']}, {reg['department']}, {reg['job_title']}. Should I save this employee?"
        )

    def process_voice_command(
        self,
        message: str,
        auth_token: str | None = None,
        user_context: dict[str, Any] | None = None,
        conversation_history: list[dict[str, Any]] | None = None,
        session_id: str | None = None,
    ) -> VoiceCommandResponse:
        clean_msg = message.strip()
        lower_msg = clean_msg.lower()

        if not clean_msg:
            return VoiceCommandResponse(reply="I didn't hear anything. Could you please speak or type your request?")

        # Session and Entity Memory
        sess_id = session_id or (user_context.get("email") if user_context else "default_session")
        if sess_id not in self.session_entities:
            self.session_entities[sess_id] = {}
        last_entities = self.session_entities[sess_id]

        # Hydrate entities from conversation history if empty
        if not last_entities.get("last_employee") and conversation_history:
            self._hydrate_entities_from_history(conversation_history, last_entities, auth_token)

        # 1. Active Employee Registration Flow (Highest Priority if Active)
        if last_entities.get("active_flow") == "create_employee":
            # Allow user to interrupt registration with an explicit search or navigation
            is_explicit_search = bool(re.search(r'\b(search\s+for|find\s+employee|who\s+is|show\s+projects|show\s+customers|show\s+tickets|show\s+documents|list\s+projects)\b', lower_msg))
            is_explicit_nav = any(lower_msg.startswith(p) for p in ("open ", "go to ", "take me to ", "show "))
            if is_explicit_search or is_explicit_nav:
                # Save interrupted registration for seamless resumption
                last_entities["interrupted_registration"] = last_entities.pop("registration")
                last_entities["active_flow"] = None
            else:
                return self._handle_employee_registration(clean_msg, lower_msg, last_entities, auth_token)

        # 2. Trigger New Employee Registration Intent
        create_employee_triggers = (
            "add a new employee",
            "add new employee",
            "add an employee",
            "add employee",
            "create a new employee",
            "create an employee",
            "create employee",
            "create employee record",
            "register a new employee",
            "register an employee",
            "register employee",
            "i want to add someone",
            "i want to add an employee",
            "new employee",
            "register someone",
        )
        if any(trig in lower_msg for trig in create_employee_triggers):
            # Clear old search context so Rahul Kumar lookup NEVER overrides new registration
            last_entities.pop("last_employee", None)
            last_entities.pop("last_search_list", None)
            last_entities["active_flow"] = "create_employee"
            last_entities["registration"] = {
                "step": "collecting",
                "full_name": None,
                "first_name": None,
                "last_name": None,
                "department": None,
                "job_title": None,
                "employee_id": None,
                "email": None,
            }
            return self._handle_employee_registration(clean_msg, lower_msg, last_entities, auth_token)

        # 3. Resume Interrupted Employee Registration
        if "interrupted_registration" in last_entities and any(w in lower_msg for w in ("resume registration", "continue registration", "continue employee")):
            last_entities["registration"] = last_entities.pop("interrupted_registration")
            last_entities["active_flow"] = "create_employee"
            return self._handle_employee_registration(clean_msg, lower_msg, last_entities, auth_token)

        # 4. Quick Deterministic Navigation
        for nav_key, route in SAFE_ROUTES.items():
            if (
                f"open {nav_key}" in lower_msg
                or f"go to {nav_key}" in lower_msg
                or f"show {nav_key}" in lower_msg
                or f"take me to {nav_key}" in lower_msg
                or lower_msg == f"open {nav_key}"
                or lower_msg == nav_key
            ):
                readable_name = nav_key.capitalize()
                return VoiceCommandResponse(
                    reply=f"Sure! Opening the {readable_name} page for you.",
                    action="navigate",
                    action_data={"route": route, "page": nav_key},
                    tool_executed="navigate_to_page",
                )

        # 5. Employee Update Intent ("Actually, change the department to IT", "Change his department to IT")
        if any(p in lower_msg for p in ("change the department to", "change department to", "change his department to", "change her department to", "update department to", "set department to")):
            target_emp = last_entities.get("last_employee")
            m_new_dept = re.search(r'(?:to|is)\s+([A-Za-z0-9\s]+?)(?:\s+department|\.|$)', lower_msg)
            new_dept_str = m_new_dept.group(1).strip() if m_new_dept else "IT"

            if target_emp and target_emp.get("employee_id"):
                res = self.execute_tool(
                    "update_employee",
                    {"employee_id": target_emp["employee_id"], "department": new_dept_str},
                    auth_token=auth_token,
                )
                if res.get("success"):
                    target_emp["department"] = new_dept_str.upper() if len(new_dept_str) <= 3 else new_dept_str.title()
                    return VoiceCommandResponse(
                        reply=f"Successfully updated {target_emp.get('name')}'s department to {target_emp['department']}.",
                        action="employee_updated",
                        action_data=res,
                        tool_executed="update_employee",
                    )
                else:
                    return VoiceCommandResponse(reply=res.get("error", "Failed to update department."))

        # 6. Contextual Follow-up & Pronoun Resolution
        cached_emp = last_entities.get("last_employee")
        if cached_emp:
            emp_name = cached_emp.get("name", "The employee")
            emp_dept = cached_emp.get("department", "their department")
            emp_email = cached_emp.get("email", "")
            emp_title = cached_emp.get("job_title", "Staff")
            emp_id = cached_emp.get("employee_id", "")

            # Department questions
            if any(p in lower_msg for p in ("department", "which department", "what department", "where does he work", "where does she work", "show rahul kumar's department")):
                return VoiceCommandResponse(
                    reply=f"{emp_name} works in the {emp_dept} department as a {emp_title}.",
                    action="data_retrieved",
                    action_data={"employee": cached_emp},
                    tool_executed="get_employee_details",
                )
            # Email / Contact questions
            if any(p in lower_msg for p in ("email", "contact", "reach him", "reach her", "mail")):
                return VoiceCommandResponse(
                    reply=f"{emp_name}'s email address is {emp_email}.",
                    action="data_retrieved",
                    action_data={"employee": cached_emp},
                    tool_executed="get_employee_details",
                )
            # Designation / Role questions
            if any(p in lower_msg for p in ("job title", "title", "designation", "role", "what does he do", "what does she do")):
                return VoiceCommandResponse(
                    reply=f"{emp_name} is a {emp_title} in the {emp_dept} department.",
                    action="data_retrieved",
                    action_data={"employee": cached_emp},
                    tool_executed="get_employee_details",
                )
            # Employee ID questions
            if any(p in lower_msg for p in ("employee id", "emp id", "id number")):
                return VoiceCommandResponse(
                    reply=f"{emp_name}'s employee ID is {emp_id}.",
                    action="data_retrieved",
                    action_data={"employee": cached_emp},
                    tool_executed="get_employee_details",
                )

        # 7. Disambiguation selection from previous search list
        cached_list = last_entities.get("last_search_list")
        if cached_list and isinstance(cached_list, list) and len(cached_list) > 1:
            if "first" in lower_msg or "1st" in lower_msg:
                chosen = cached_list[0]
                last_entities["last_employee"] = chosen
                return VoiceCommandResponse(
                    reply=f"Here is {chosen['name']}: {chosen.get('job_title', 'Staff')} in {chosen.get('department', 'General')} (ID: {chosen.get('employee_id')}).",
                    action="data_retrieved",
                    action_data={"employee": chosen},
                    tool_executed="get_employee_details",
                )
            if "second" in lower_msg or "2nd" in lower_msg:
                chosen = cached_list[1]
                last_entities["last_employee"] = chosen
                return VoiceCommandResponse(
                    reply=f"Here is {chosen['name']}: {chosen.get('job_title', 'Staff')} in {chosen.get('department', 'General')} (ID: {chosen.get('employee_id')}).",
                    action="data_retrieved",
                    action_data={"employee": chosen},
                    tool_executed="get_employee_details",
                )
            for cand in cached_list:
                cand_name = cand.get("name", "").lower()
                cand_parts = cand_name.split()
                if cand_name in lower_msg or (len(cand_parts) > 1 and cand_parts[-1] in lower_msg):
                    last_entities["last_employee"] = cand
                    return VoiceCommandResponse(
                        reply=f"Here is {cand['name']}: {cand.get('job_title', 'Staff')} in {cand.get('department', 'General')} (ID: {cand.get('employee_id')}).",
                        action="data_retrieved",
                        action_data={"employee": cand},
                        tool_executed="get_employee_details",
                    )

        # 8. Pending Tasks Intent
        if any(p in lower_msg for p in ("pending task", "my task", "tasks assigned to me", "what tasks")):
            t_data = self.execute_tool("get_my_pending_tasks", {}, auth_token)
            count = t_data.get("count", 0)
            tasks = t_data.get("tasks", [])
            if count > 0:
                titles = ", ".join([f"{t['title']} ({t['priority']})" for t in tasks[:2]])
                more = f" and {count - 2} more" if count > 2 else ""
                return VoiceCommandResponse(
                    reply=f"You have {count} pending task{'s' if count != 1 else ''}: {titles}{more}.",
                    action="data_retrieved",
                    action_data=t_data,
                    tool_executed="get_my_pending_tasks",
                )
            return VoiceCommandResponse(
                reply="You currently have no pending tasks.",
                action="data_retrieved",
                action_data=t_data,
                tool_executed="get_my_pending_tasks",
            )

        # 9. Deterministic Entity Searches (Employees, Customers, Projects, Tickets)
        resolved = self._fallback_intent_resolver(lower_msg, clean_msg, auth_token)
        if resolved:
            if resolved.tool_executed == "search_employees" and resolved.action_data:
                emps = resolved.action_data.get("employees", [])
                if emps:
                    last_entities["last_employee"] = emps[0]
                    last_entities["last_search_list"] = emps
            elif resolved.tool_executed == "search_projects" and resolved.action_data:
                projs = resolved.action_data.get("projects", [])
                if projs:
                    last_entities["last_project"] = projs[0]
            elif resolved.tool_executed == "search_customers" and resolved.action_data:
                custs = resolved.action_data.get("customers", [])
                if custs:
                    last_entities["last_customer"] = custs[0]
            return resolved

        # 10. Multi-Turn Gemini LLM Reasoning for complex/conversational queries
        user_info_str = ""
        if user_context:
            user_info_str = f"Current User: {user_context.get('first_name', '')} {user_context.get('last_name', '')} (Role: {user_context.get('role', 'User')}, Email: {user_context.get('email', '')})"

        history_lines = []
        if conversation_history:
            for turn in conversation_history[-6:]:
                role = "User" if turn.get("sender") == "user" else "Assistant"
                history_lines.append(f"{role}: {turn.get('text', '')}")
        history_str = "\n".join(history_lines) if history_lines else "None"

        active_context_summary = []
        if last_entities.get("last_employee"):
            active_context_summary.append(f"Last Referenced Employee: {last_entities['last_employee'].get('name')} (Dept: {last_entities['last_employee'].get('department')}, Title: {last_entities['last_employee'].get('job_title')})")
        if last_entities.get("last_project"):
            active_context_summary.append(f"Last Referenced Project: {last_entities['last_project'].get('name')}")
        if last_entities.get("last_customer"):
            active_context_summary.append(f"Last Referenced Customer: {last_entities['last_customer'].get('company_name')}")
        active_context_str = "\n".join(active_context_summary) if active_context_summary else "None"

        system_prompt = f"""You are the NEXORA Intelligent Voice Assistant.
{user_info_str}

ACTIVE ENTITIES IN CONTEXT:
{active_context_str}

RECENT CONVERSATION HISTORY:
{history_str}

CRITICAL INSTRUCTIONS:
- You are a natural, professional enterprise voice assistant.
- Understand pronouns ('he', 'him', 'his', 'she', 'her', 'that project', 'it') using ACTIVE ENTITIES and RECENT HISTORY.
- Understand corrections ('No, I meant Rahul Kumar', 'Change department to IT').
- Keep spoken replies CONCISE, NATURAL, and PROFESSIONAL (1 to 2 sentences max).
- Available tools:
  1. `navigate_to_page(page_name)`: Allowed: dashboard, customers, employees, departments, projects, documents, support.
  2. `create_employee(first_name, last_name, department, job_title, employee_id, email)`: Register a new employee.
  3. `update_employee(employee_id_or_name, department, job_title, email)`: Update existing employee record.
  4. `search_employees(query)`: Search team members, names, job titles, or emails.
  5. `get_employee_details(name_or_id)`: Retrieve full profile and department of an employee.
  6. `search_projects(query)`: Search enterprise projects.
  7. `get_project_details(name_or_code)`: Detailed status, completion %, priority, description of a project.
  8. `search_tasks(query)`: Search assigned tasks.
  9. `get_my_pending_tasks()`: Summary of pending/in-progress tasks.
  10. `search_customers(query)`: Search client companies.
  11. `search_documents(query)`: Search company policy/documentation/knowledge base.
  12. `search_support_tickets(query)`: Search support tickets.
  13. `get_dashboard_summary()`: Summary of platform metrics.

If a tool is required, respond with ONLY a JSON block:
{{"tool": "tool_name", "args": {{"query": "keyword"}}}}
Otherwise, respond directly with a conversational sentence.
"""

        try:
            client = llm_service._ensure_client()
            _gemini_result: dict[str, Any] = {}
            _gemini_error: list[Exception] = []

            def _call_gemini() -> None:
                try:
                    _r = client.models.generate_content(
                        model=llm_service.model,
                        contents=f"User voice input: {clean_msg}",
                        config={
                            "system_instruction": system_prompt,
                            "temperature": 0.2,
                            "max_output_tokens": 300,
                        },
                    )
                    _gemini_result["text"] = (_r.text or "").strip()
                except Exception as _e:
                    _gemini_error.append(_e)

            _t = threading.Thread(target=_call_gemini, daemon=True)
            _t.start()
            _t.join(timeout=8)

            if _gemini_error:
                err = _gemini_error[0]
                err_str = str(err).lower()
                if "429" in err_str or "quota" in err_str or "resourceexhausted" in err_str:
                    logger.warning(f"Gemini quota exceeded: {err}")
                    return VoiceCommandResponse(
                        reply="Gemini API quota is currently exceeded. Operating in direct enterprise mode."
                    )
                raise err

            if not _gemini_result:
                raise TimeoutError("Gemini call exceeded timeout")

            raw_reply = _gemini_result.get("text", "")

            # Robust JSON extraction
            json_str = None
            if "```json" in raw_reply:
                start = raw_reply.find("```json") + 7
                end = raw_reply.find("```", start)
                json_str = raw_reply[start:end if end != -1 else len(raw_reply)].strip()
            elif "{" in raw_reply and "}" in raw_reply:
                start = raw_reply.find("{")
                end = raw_reply.rfind("}") + 1
                json_str = raw_reply[start:end].strip()

            if json_str:
                try:
                    tool_call = json.loads(json_str)
                except Exception:
                    tool_call = None

                if tool_call:
                    tool_name = tool_call.get("tool")
                    args = tool_call.get("args", {})
                    if tool_name:
                        tool_result = self.execute_tool(tool_name, args, auth_token=auth_token)

                        if tool_name in ("search_employees", "get_employee_details"):
                            emp = tool_result.get("employee") or (tool_result.get("employees")[0] if tool_result.get("employees") else None)
                            if emp:
                                last_entities["last_employee"] = emp
                        elif tool_name in ("create_employee", "update_employee"):
                            emp = tool_result.get("employee")
                            if emp:
                                last_entities["last_employee"] = emp

                        if tool_name == "navigate_to_page":
                            if tool_result.get("success"):
                                return VoiceCommandResponse(
                                    reply=tool_result.get("message", "Navigating now."),
                                    action="navigate",
                                    action_data={"route": tool_result.get("route"), "page": tool_result.get("destination")},
                                    tool_executed="navigate_to_page",
                                )
                            return VoiceCommandResponse(
                                reply=tool_result.get("message", "Unable to open that page."),
                                tool_executed="navigate_to_page",
                            )

                        spoken_answer = self._build_reply_from_tool_result(tool_name, tool_result, clean_msg)
                        return VoiceCommandResponse(
                            reply=spoken_answer,
                            action="data_retrieved",
                            action_data=tool_result,
                            tool_executed=tool_name,
                        )

            if raw_reply and not raw_reply.startswith("{") and not raw_reply.startswith("```"):
                return VoiceCommandResponse(reply=raw_reply)

        except TimeoutError:
            logger.warning("Gemini call timed out")
            return VoiceCommandResponse(reply="I am taking a moment to process. Please try again.")

        except Exception as exc:
            err_str = str(exc).lower()
            if "429" in err_str or "quota" in err_str:
                return VoiceCommandResponse(reply="Gemini API quota is currently exceeded. Operating in direct enterprise mode.")
            logger.warning(f"Gemini processing error: {exc}")

        return VoiceCommandResponse(
            reply="I'm ready to help. You can ask me to add an employee, search team members, check projects, or navigate the platform."
        )


voice_agent_service = VoiceAgentService()
