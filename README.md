<div align="center">

# NEXORA

### AI-Powered Enterprise Operations & Intelligence Platform

**A modular enterprise workspace for business operations, team coordination, document intelligence, and AI-assisted knowledge retrieval.**

<br />

<img src="https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=next.js&logoColor=white" alt="Next.js" />
<img src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React" />
<img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
<img src="https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white" alt="Django" />
<img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
<img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
<img src="https://img.shields.io/badge/Qdrant-Vector%20Search-DC244C?style=for-the-badge" alt="Qdrant" />
<img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />

<br /><br />

<img src="https://skillicons.dev/icons?i=nextjs,react,ts,tailwind,python,django,fastapi,postgres,mongodb,redis,nodejs,docker,git,github,vscode&theme=dark" alt="NEXORA technology stack" />

<br /><br />

[Overview](#-overview) ·
[Features](#-implemented-foundation) ·
[Architecture](#-architecture) ·
[Technology](#-technology-stack) ·
[Structure](#-repository-structure) ·
[Setup](#-local-development-setup) ·
[APIs](#-django-api-reference) ·
[AI/RAG](#-ai-and-rag-pipeline) ·
[Voice](#-voice-assistant) ·
[Security](#-security-and-known-gaps) ·
[Testing](#-testing-and-verification) ·
[Roadmap](#-roadmap)

</div>

---

## 📌 Overview

NEXORA is an AI-powered enterprise operations platform designed to bring core business workflows, organizational data, document intelligence, and team collaboration into one workspace.

The project is organized as a set of services with distinct responsibilities:

- **Next.js frontend** — user-facing workspace and application interface.
- **Django REST Framework** — core business data, user accounts, authentication, and REST APIs.
- **FastAPI** — AI, document processing, embedding, and retrieval service.
- **Node.js + Socket.IO** — realtime service.
- **PostgreSQL, MongoDB, Redis, and Qdrant** — structured data and supporting infrastructure.

### Implementation status policy

This README separates what is present in the inspected code from what still needs verification or development.

- **Implemented in inspected source** means the relevant model, route, configuration, or service code was found.
- **Configured** means the dependency or setting exists, but end-to-end behavior may still need testing.
- **Needs verification** means the code or runtime behavior has not yet been fully audited.
- **Planned** means it is a product direction, not a claim that the feature is complete.

A folder, dependency, UI component, or README entry alone is not proof that a feature works end to end.

## ✨ Implemented foundation

The following items are supported by the Django source inspected during the project review.

| Area | Current implementation | Status |
|---|---|---|
| User accounts | Custom email-based Django user model with UUID primary keys | Implemented |
| User roles | `EMPLOYEE`, `MANAGER`, `ADMIN` role choices | Implemented in model |
| Authentication | Django REST Framework with SimpleJWT authentication configured globally | Configured |
| Default API protection | `IsAuthenticated` configured as the default DRF permission | Configured |
| Departments | Department model and list/detail API views | Implemented |
| Employees | Employee model and list/detail API views | Implemented |
| Customers | Customer model, subscription tier and customer metrics | Implemented |
| Support tickets | Ticket model with status, priority, category and assignment fields | Implemented |
| Projects | Project model with manager, customer, budget, status and progress | Implemented |
| Tasks | Task model with project, assignee, priority, due date and hour tracking | Implemented |
| Documents | Document model with file metadata and related project/customer/user | Implemented |
| API validation | Model serializers with field-level and object-level validation | Implemented |
| Health endpoint | Django health view checks database connectivity | Implemented |
| AI service | FastAPI application and document/RAG service foundation | Present; verify runtime |
| Realtime service | Node.js service package with Express and Socket.IO dependencies | Present; verify runtime |
| Voice assistant | Frontend and backend voice-related source files are present | Needs end-to-end verification |

### Important scope note

The inspected Django API views use generic list/create and retrieve/update/destroy views. This provides CRUD behavior, but it does not by itself establish complete enterprise workflows, role-specific authorization, audit logging, pagination, search, or production readiness.

---

## 🧭 Product capabilities

NEXORA is being developed around these functional areas:

| Capability | Description | Status |
|---|---|---|
| Account management | Email-based user identity and role field | Implemented foundation |
| Employee directory | Employee records and department relationship | Django model/API implemented |
| Departments | Department records and employee count | Django model/API implemented |
| Customer management | Customer profile, plan tier, contract dates and usage fields | Django model/API implemented |
| Support operations | Ticket creation, priority, status, assignment and satisfaction | Django model/API implemented |
| Project management | Project ownership, customer relationship, budget and progress | Django model/API implemented |
| Task management | Project tasks, employee assignment, deadlines and effort | Django model/API implemented |
| Document management | Document metadata, upload field, project/customer relationship | Django model/API implemented |
| Document intelligence | Extraction, chunking, embeddings and retrieval | AI foundation; verify end to end |
| Voice assistant | Voice interface and enterprise command handling | Needs end-to-end verification |
| Realtime collaboration | Socket.IO service | Needs end-to-end verification |
| Analytics | Operational metrics and dashboards | Verify data-backed implementation |
| Audit logging | Traceable record of sensitive operations | Not confirmed in inspected files |

---

## 🏛️ Architecture

### High-level architecture

```mermaid
flowchart TB
    USER[Employees / Managers / Admins]
    WEB[Next.js + React + TypeScript]
    DJ[Django REST Framework]
    AI[FastAPI AI Service]
    RT[Node.js + Socket.IO]

    PG[(PostgreSQL)]
    MO[(MongoDB)]
    RD[(Redis)]
    QD[(Qdrant)]
    EMB[Sentence Transformers]
    GEM[Google Gemini API]

    USER --> WEB
    WEB -->|REST / JSON| DJ
    WEB -->|AI requests| AI
    WEB <-->|Realtime events| RT

    DJ --> PG
    DJ -. configured integration .-> MO
    DJ -. configured integration .-> RD

    AI --> EMB
    EMB --> QD
    AI --> QD
    AI --> GEM
    AI -. configured integration .-> RD
```

### Service responsibilities

| Service | Responsibility |
|---|---|
| Next.js | Pages, layouts, frontend interactions and API consumption |
| Django REST Framework | User accounts, core business models, validation and REST endpoints |
| FastAPI | Document processing, embeddings, retrieval and AI integrations |
| Realtime service | Socket.IO connections and event delivery |
| PostgreSQL | Primary relational business database |
| MongoDB | Additional document-oriented data store where used |
| Redis | Cache or supporting service where configured |
| Qdrant | Vector storage and similarity retrieval |
| Sentence Transformers | Text embedding generation |
| Gemini | Language-model responses when configured and available |

### Data ownership principles

- PostgreSQL should remain the authoritative store for relational business records.
- Qdrant stores vectors and retrieval metadata; it should not replace the original document or business record.
- AI and realtime services must not bypass business authorization.
- Frontend visibility controls are not a substitute for backend permissions.
- Redis and MongoDB should only be used for clearly defined workloads.

---

## 🧰 Technology stack

Versions below reflect the dependency manifests previously inspected during development. Check the current manifests before upgrading or changing versions.

| Technology | Version / configuration | Purpose |
|---|---|---|
| Next.js | `^15.5.26` | Frontend application |
| React | `19.1.0` | UI rendering |
| TypeScript | `5.7.3` | Frontend type safety |
| Tailwind CSS | `3.4.17` | Styling |
| Django | `5.2.17` | Core backend |
| Django REST Framework | `3.18.1` | REST APIs |
| SimpleJWT | `5.5.1` | JWT authentication |
| FastAPI | `0.115.6` | AI service |
| Uvicorn | `0.34.0` | ASGI server |
| Sentence Transformers | `3.3.1` | Embedding generation |
| Qdrant client | `1.12.1` | Vector database client |
| Express | `4.21.2` | Realtime service HTTP layer |
| Socket.IO | `4.8.1` | Realtime communication |
| PostgreSQL | Compose service configured | Relational database |
| MongoDB | Compose service configured | Document database |
| Redis | Compose service configured | Cache / supporting service |
| Qdrant | Compose service configured | Vector database |
| Docker Compose | Project service orchestration | Local infrastructure |

Other integrations such as Google Gemini, file parsing libraries, and frontend utility packages are defined by the respective service requirements and package manifests.

**Dependency rule:** Do not upgrade packages simply to use the latest version. First inspect the lockfile/requirements, check compatibility, and make one justified change at a time.

---

## 🗂️ Repository structure

The following structure reflects directories and service files identified during the project inspection. Some nested frontend and FastAPI paths may contain additional modules.

```text
NEXORA/
├── frontend/
│   ├── package.json
│   └── Next.js application source
│
├── backend/
│   ├── django/
│   │   ├── config/
│   │   ├── nexora_accounts/
│   │   ├── nexora_api/
│   │   │   ├── models.py
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── migrations/
│   │   ├── documents/
│   │   ├── static/
│   │   ├── templates/
│   │   └── requirements.txt
│   │
│   └── fastapi/
│       ├── app/
│       │   ├── main.py
│       │   ├── routes/
│       │   └── service modules
│       └── requirements.txt
│
├── services/
│   └── realtime/
│       ├── src/
│       │   └── server.js
│       └── package.json
│
├── docker-compose configuration
├── .gitignore
└── README.md
```

**Note:** The `backend/django/documents/` directory exists in the inspected tree, but `documents` was not listed in `INSTALLED_APPS` in the inspected Django settings. The active `Document` model and its CRUD views were found in `nexora_api`. Verify the purpose of the separate directory before treating it as an active Django app.

Do not create, rename, or move folders just to match this illustrative tree. The checked-out repository is the source of truth.

---

## 🚀 Local development setup

These instructions are for Windows 10/11 using VS Code and PowerShell.

### Prerequisites

- Git
- VS Code
- Node.js and npm versions compatible with the frontend manifest
- Python compatible with the installed backend dependencies
- Docker Desktop with the Linux engine enabled
- A Google Gemini API key for live Gemini requests

### 1. Open the repository

```powershell
cd D:\NEXORA
code .
```

Check the current Git state before editing:

```powershell
git status --short
git log -1 --oneline
```

Preserve existing changes. Do not reset, clean, or overwrite local work as part of setup.

### 2. Start Docker Desktop

Start Docker Desktop and wait until its engine is running.

The Compose configuration previously reported these services:

- `postgres`
- `mongodb`
- `redis`
- `qdrant`

From the repository root:

```powershell
docker compose config --services
docker compose up -d postgres mongodb redis qdrant
docker compose ps
```

If Docker reports that the engine or named pipe is unavailable, open Docker Desktop and confirm the Linux engine is running. Do not delete Docker volumes to fix a startup issue.

### 3. Activate the existing Python environment

If the project already has a compatible `.venv`, reuse it:

```powershell
cd D:\NEXORA
.\.venv\Scripts\Activate.ps1
python --version
```

If the environment does not exist, create one using a Python version supported by both backend requirements files:

```powershell
py -0p
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

The Python version shown above is an example; use a version compatible with the installed dependencies and your project configuration.

### 4. Install Django dependencies and run checks

```powershell
cd D:\NEXORA
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/django/requirements.txt
cd backend\django
python manage.py check
python manage.py migrate
python manage.py runserver
```

Django development server:

`http://127.0.0.1:8000`

Admin interface:

`http://127.0.0.1:8000/admin/`

Create a development administrator only when required:

```powershell
python manage.py createsuperuser
```

### 5. Start FastAPI

Open a second VS Code terminal:

```powershell
cd D:\NEXORA
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/fastapi/requirements.txt
cd backend\fastapi
uvicorn app.main:app --reload --port 8001
```

FastAPI documentation:

`http://127.0.0.1:8001/docs`

If the two Python requirements files have incompatible dependencies, use separate virtual environments rather than forcing incompatible versions into one environment.

### 6. Start the realtime service

Open a third terminal:

```powershell
cd D:\NEXORA\services\realtime
npm install
npm run dev
```

Confirm the actual port and health route in the realtime server source and package configuration. Do not assume a port from this README if the code specifies another value.

### 7. Start the frontend

Open a fourth terminal:

```powershell
cd D:\NEXORA\frontend
npm install
npm run dev
```

Frontend development URL:

`http://localhost:3000`

Check the frontend environment configuration to ensure browser requests use the correct Django, FastAPI, and realtime URLs.

### Local service reference

| Service | Development address | Notes |
|---|---|---|
| Frontend | `http://localhost:3000` | Next.js development server |
| Django | `http://127.0.0.1:8000` | Core API |
| Django Admin | `http://127.0.0.1:8000/admin/` | Admin interface |
| FastAPI docs | `http://127.0.0.1:8001/docs` | OpenAPI UI |
| Realtime | Verify service configuration | Port and health route must match source |

These are local development addresses, not production deployment URLs.

---

## 🔐 Environment variables and secrets

Each service may load a different environment file. Inspect the source code to confirm the exact filename and variable names before creating or changing environment configuration.

Typical configuration categories include:

| Category | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django signing and security |
| `DJANGO_DEBUG` | Development/production debug mode |
| `DJANGO_ALLOWED_HOSTS` | Allowed hostnames |
| `USE_SQLITE` | Selects SQLite fallback when enabled |
| `POSTGRES_DB` | PostgreSQL database name |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_HOST` | Database host |
| `POSTGRES_PORT` | Database port |
| `JWT_ACCESS_MINUTES` | JWT access-token lifetime |
| `JWT_REFRESH_DAYS` | JWT refresh-token lifetime |
| `CORS_ALLOWED_ORIGINS` | Allowed browser origins |
| `GEMINI_API_KEY` | Gemini authentication |
| `GEMINI_MODEL` | Gemini model selection, if configured |
| Qdrant settings | Vector database URL and collection |
| Redis settings | Redis connection |
| MongoDB settings | MongoDB connection |
| Frontend API settings | Browser-accessible service URLs |

Use only the exact variable names read by the application. The table is a guide to configuration categories, not a guarantee that every variable is consumed by every service.

### Secret handling

- Never commit `.env` files or real API keys.
- Keep `.env.example` files limited to placeholder values.
- Use different credentials for development and production.
- Never expose Django secret keys, database passwords, Gemini keys, or JWT signing secrets in frontend code.
- Rotate any credential that has been accidentally committed or shared.
- Do not paste secrets into terminal output, screenshots, issue trackers, or chat.

---

## 🔑 Authentication and user roles

### Custom user model

The Django project uses:

`AUTH_USER_MODEL = "nexora_accounts.User"`

The custom user model includes:

- UUID primary key.
- Unique email address as the login identifier.
- Optional employee ID.
- First name and last name.
- Department and job title fields.
- Phone number.
- Active/staff flags.
- Date joined and updated timestamp.
- Role choices: `EMPLOYEE`, `MANAGER`, and `ADMIN`.

The custom manager uses Django's password hashing through `set_password()` and supports superuser creation.

### JWT configuration

The inspected Django settings configure:

| Setting | Current value |
|---|---|
| Authentication class | SimpleJWT `JWTAuthentication` |
| Default permission | `IsAuthenticated` |
| Access token lifetime | 30 minutes |
| Refresh token lifetime | 7 days |
| Refresh token rotation | Disabled |
| Token blacklist app | Installed |
| Authorization header | `Bearer` |

### Role-based authorization: important distinction

The user model contains role choices, but the inspected business CRUD views do not declare role-specific permission classes. They inherit the global `IsAuthenticated` default unless another configuration or override applies.

Therefore:

- JWT authentication is configured.
- Authenticated access is the default.
- The presence of a `role` field does not automatically enforce role-based authorization.
- Each sensitive operation still needs server-side role and object-level permission checks.
- Do not describe the business APIs as fully role-secured until those checks are implemented and tested.

### Superuser and application role consistency

The custom `create_superuser()` manager sets Django's `is_staff` and `is_superuser` flags. The custom application `role` is a separate field. Ensure administrator creation and permission logic keep these concepts consistent.

---

## 🧩 Django API reference

The inspected `nexora_api/urls.py` defines one health route and collection/detail routes for seven business resources.

The exact prefix depends on how `nexora_api.urls` is included in `config/urls.py`. The paths below are relative to that include.

### Health

| Method | Path | Purpose | Access |
|---|---|---|---|
| GET | `health/` | Returns Django service and database status | Public (`AllowAny`) |

The health view runs `SELECT 1` against the configured database and returns the service status.

### Business resources

Each collection endpoint uses `ListCreateAPIView`; each detail endpoint uses `RetrieveUpdateDestroyAPIView`.

| Resource | Collection path | Detail path |
|---|---|---|
| Employees | `employees/` | `employees/<int:pk>/` |
| Departments | `departments/` | `departments/<int:pk>/` |
| Customers | `customers/` | `customers/<int:pk>/` |
| Support tickets | `support-tickets/` | `support-tickets/<int:pk>/` |
| Projects | `projects/` | `projects/<int:pk>/` |
| Tasks | `tasks/` | `tasks/<int:pk>/` |
| Documents | `documents/` | `documents/<int:pk>/` |

### Methods provided by the generic views

| Endpoint type | Methods |
|---|---|
| Collection | GET, POST |
| Detail | GET, PUT, PATCH, DELETE |

The generic views provide standard CRUD behavior. Custom workflow actions, search, filtering, pagination, and role-specific access must be verified separately.

### Model overview

| Model | Important relationships and fields |
|---|---|
| `Department` | Unique name/code, description, department head, active flag |
| `Employee` | Unique employee ID/email, optional department relationship, job title, phone |
| `Customer` | Company/contact details, plan tier, contract dates, NPS, usage and device counts |
| `SupportTicket` | Customer, ticket number, category, priority, status, assigned employee, due date |
| `Project` | Project code, optional customer, optional project manager, status, priority, budget, progress |
| `Task` | Project, task code, optional assigned employee, status, priority, due date, estimated/actual hours |
| `Document` | Document code, file, type/category, optional project/customer/uploader, version and visibility flags |

### Serializer validation found in the inspected source

- Customer NPS score is limited to 0–10.
- Customer contract end date is checked against the supplied start date.
- Support-ticket customer satisfaction is limited to 1–5.
- Support-ticket due dates in the past are rejected.
- Resolving or closing a ticket sets `resolved_at` when it is not already set.
- Project codes are trimmed and uppercased.
- Project progress is limited to 0–100.
- Project budget cannot be negative.
- Project end date cannot be before its start date.
- A completed project must have 100% progress.
- Task codes are trimmed and uppercased.
- Estimated and actual task hours cannot be negative.
- Task due dates cannot be after the related project's end date.
- Document serializer exposes a file URL and related display fields.

These validations are implemented in serializers, but should also be covered by automated tests. Some cross-field validation should be hardened for partial updates.

### API behavior and query efficiency

The inspected list/detail views use `select_related()` for relevant foreign-key relationships, including department, customer, employee, project manager, and document uploader relationships.

Pagination, filtering, search, ordering, and role-specific query scoping were not confirmed in the inspected views.

---

## 🤖 AI and RAG pipeline

NEXORA's AI service is designed to process organizational documents and retrieve relevant passages for user questions.

### AI foundation identified during development

| Component | Current project configuration |
|---|---|
| AI API | FastAPI |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Embedding dimension | 384 |
| Vector database | Qdrant |
| Collection name | `nexora_documents` |
| Default chunk size | 1,000 |
| Default chunk overlap | 150 |
| LLM integration | Google Gemini |

Confirm the active values in the current FastAPI settings and service code before changing collection configuration or indexing data.

### RAG workflow

```mermaid
flowchart TD
    FILE[Uploaded document]
    VALIDATE[Validate file and access]
    EXTRACT[Extract PDF / DOCX / TXT text]
    CHUNK[Split into overlapping chunks]
    EMBED[Generate 384-dimensional embeddings]
    STORE[(Qdrant)]
    QUESTION[User question]
    RETRIEVE[Retrieve relevant passages]
    GENERATE[Gemini response]
    SOURCES[Answer and source metadata]
    UI[Frontend response]

    FILE --> VALIDATE --> EXTRACT --> CHUNK --> EMBED --> STORE
    QUESTION --> RETRIEVE
    STORE --> RETRIEVE
    RETRIEVE --> GENERATE --> SOURCES --> UI
```

### Expected processing stages

1. Receive a supported document.
2. Validate file size, extension, MIME type, and user access.
3. Extract text from the supported format.
4. Split text into chunks with overlap.
5. Generate embeddings.
6. Store vectors and document metadata in Qdrant.
7. Accept a user question.
8. Retrieve relevant passages.
9. Apply authorization filtering before exposing retrieved content.
10. Generate an answer using the retrieved context and configured LLM.
11. Return answer text and source metadata where available.

### RAG security and quality requirements

- Enforce document permissions before retrieval.
- Treat document text as untrusted input.
- Do not let retrieved content override system or application instructions.
- Return an insufficient-evidence response when context does not support an answer.
- Include source references only when backed by actual retrieval metadata.
- Handle invalid API keys, provider timeouts, quota errors, and service failures.
- Avoid logging sensitive document contents.
- Track indexing status and recover from failed indexing jobs.
- Prevent duplicate indexing where practical.
- Test retrieval quality with representative questions and expected source documents.

### Gemini quota and configuration note

Previous development work encountered Gemini API configuration errors and a `429 RESOURCE_EXHAUSTED` quota response. A local fallback for selected commands does not restore Gemini quota or provide equivalent general-purpose LLM behavior.

Keep the API key server-side. After changing environment configuration, restart the FastAPI process and verify the key without printing it.

---

## 🎙️ Voice assistant

Voice-assistant-related frontend and backend files are present in the project. The feature is still subject to end-to-end verification.

The source tree identified voice-related components and services, including:

- A frontend voice assistant component.
- A voice assistant panel and waveform component.
- Frontend voice service and type definitions.
- Backend voice-agent and voice-agent-service modules.

### Intended experience

The voice assistant is intended to help users interact with permitted workspace features through speech, such as navigating to a module or searching enterprise records.

Example command ideas:

| Example phrase | Intended action |
|---|---|
| `Open employees` | Navigate to the employee page |
| `Open projects` | Navigate to the projects page |
| `Search for Rahul` | Search records within the user's permitted scope |
| `Show my pending tasks` | Retrieve the signed-in user's pending tasks |

These examples describe intended interactions. Confirm each command against the current intent parser, registered actions, API integration, and permissions before advertising it as supported.

### Voice verification checklist

- [ ] Assistant opens and closes correctly.
- [ ] Browser microphone permission is requested explicitly.
- [ ] Recording state is visible to the user.
- [ ] User can stop microphone capture.
- [ ] Speech recognition works in supported browsers.
- [ ] Speech output works after a user interaction.
- [ ] Commands navigate to real routes.
- [ ] Search results use authenticated backend APIs.
- [ ] Unauthorized requests are rejected.
- [ ] Gemini quota/provider failures are handled without false success messages.
- [ ] Audio is not captured in the background without clear user action.

### Voice security

Business-data lookups must use the same authorization rules as normal workspace APIs. Do not rely on frontend role checks or a voice-specific shortcut to access private records.

If a development fallback queries PostgreSQL directly, review it carefully: direct database access can bypass Django permissions and object-level authorization. Prefer authorized Django API operations or a shared service that enforces the same policy.

Cross-device mobile-to-laptop pairing, QR pairing, continuous listening, and realtime audio transport should not be described as supported unless the full workflow has been implemented and tested.

---

## ⚡ Realtime service

The repository contains a Node.js realtime service with Express and Socket.IO dependencies.

### Responsibilities

The realtime service is intended to provide event delivery for workspace experiences such as notifications and collaboration.

### Production requirements

- Authenticate Socket.IO connections.
- Authorize room joins and subscriptions.
- Scope events to the correct user, team, or organization.
- Do not broadcast private business records to all connected clients.
- Validate event payloads.
- Apply rate limits where appropriate.
- Handle disconnects and reconnects.
- Avoid trusting client-supplied user IDs or role names.
- Test unauthorized room joins and event subscriptions.

The presence of Socket.IO dependencies does not prove that all event types, rooms, or authorization flows are complete. Verify the current realtime server implementation before documenting specific events as available.

---

## 🖥️ Frontend and workspace

The frontend uses Next.js, React, TypeScript, and Tailwind CSS according to the inspected package manifest.

### Frontend responsibilities

- Render the workspace and navigation.
- Provide forms and data tables for business modules.
- Call backend APIs through configured service clients.
- Display validation and permission errors.
- Show loading, empty, and error states.
- Provide responsive layouts.
- Present AI and voice interactions without bypassing backend authorization.

### UI quality checklist

- [ ] Desktop and mobile layouts are usable.
- [ ] Sidebar and navigation work at supported breakpoints.
- [ ] Light/dark theme behavior is consistent where implemented.
- [ ] Keyboard focus is visible.
- [ ] Forms validate inputs and display server errors.
- [ ] Tables handle loading, empty, and error states.
- [ ] Destructive actions require confirmation.
- [ ] Buttons and links perform their stated actions.
- [ ] Dashboard metrics come from real API responses.
- [ ] No demo or mock values are presented as live business data.

Do not list screens, charts, or workflows as complete solely because a design or component exists. Verify each screen against its API integration.

---

## 🛡️ Security and known gaps

The following findings are based on the Django settings, models, serializers, views, and routes inspected during the audit.

### Current configuration

| Area | Inspected configuration |
|---|---|
| Django secret | Environment variable with a development fallback |
| Debug mode | Defaults to `True` |
| Allowed hosts | Environment-driven; local defaults |
| DRF authentication | SimpleJWT |
| Default DRF permission | `IsAuthenticated` |
| Access-token lifetime | 30 minutes |
| Refresh-token lifetime | 7 days |
| Refresh rotation | Disabled |
| Token blacklist | App installed |
| CORS | Environment-driven allowed origins |
| Password validation | Django similarity, minimum length, common password and numeric password validators |
| Custom user | `nexora_accounts.User` |

### Priority security work

1. **Production secret management:** Remove reliance on the development `SECRET_KEY` fallback in production. Fail startup if a production secret is missing.
2. **Debug mode:** Explicitly set `DJANGO_DEBUG=False` in production.
3. **Role authorization:** Add and test role-specific permissions for sensitive business operations. A role field alone is not authorization.
4. **Object-level access:** Restrict employee, customer, project, task, support-ticket, and document records to the correct user/team scope.
5. **Document uploads:** Add file size, extension, MIME/content validation, safe storage, and download authorization.
6. **Document ownership:** Review whether uploader and visibility fields can be changed through update requests.
7. **Ticket numbering:** The current ticket number is based on the latest record ID. Concurrent creation can cause collisions; use a database-safe sequence or retry-safe generation strategy.
8. **Cross-field validation:** Harden contract date validation for partial updates and test all update combinations.
9. **Refresh-token policy:** Decide whether refresh-token rotation and blacklist behavior should be enabled, then test logout and refresh invalidation.
10. **CORS and hosts:** Restrict allowed origins and hosts to the real deployment environment.
11. **Audit logging:** Record sensitive changes such as role updates, account deactivation, document access, and administrative operations.
12. **Realtime authorization:** Verify authentication and authorization for every room and event.

### Additional model/serializer observations

- `ProjectSerializer` validates progress between 0 and 100, and requires 100% progress for completed projects.
- The model itself does not show a database constraint enforcing the progress upper bound.
- Customer NPS is validated in the serializer, not by a database constraint in the inspected model.
- The document model records file size and extension, but file type and maximum upload size validation were not visible in the inspected serializer/model code.
- Support-ticket resolution sets a timestamp when resolving/closing; reopening behavior should be explicitly defined and tested.
- The separate `documents` directory was not listed in `INSTALLED_APPS` in the inspected settings. Confirm whether it is legacy, a service package, or intended to become an installed app.

These are review findings and recommended fixes, not a claim that every issue has already caused a production incident.

---

## 🧪 Testing and verification

Run checks from the correct service directory and Python environment. Record actual output; do not describe a test as passing until it has run successfully.

### Django

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
cd backend\django
python manage.py check
python manage.py showmigrations
python manage.py migrate --check
python manage.py test
```

### FastAPI

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m compileall backend/fastapi/app
cd backend\fastapi
uvicorn app.main:app --port 8001
```

Open `http://127.0.0.1:8001/docs` and test the registered routes with non-sensitive sample data.

### Frontend

```powershell
cd D:\NEXORA\frontend
npm run lint
npm run build
```

Run only scripts that exist in the current `package.json`. If a script fails because of a framework-version mismatch, inspect the installed version and script definition before changing dependencies.

### Realtime service

```powershell
cd D:\NEXORA\services\realtime
npm run
```

Inspect the available scripts, then run the relevant development, test, and health checks.

### Integration checklist

- [ ] Docker services start and report healthy.
- [ ] PostgreSQL connection works.
- [ ] Django system checks pass.
- [ ] Migrations are consistent.
- [ ] Login and JWT-protected requests work.
- [ ] Unauthenticated requests are rejected by protected endpoints.
- [ ] Role-restricted operations are tested for every role.
- [ ] Object-level access prevents cross-user data exposure.
- [ ] Document upload and download permissions are tested.
- [ ] FastAPI starts and exposes the expected routes.
- [ ] Embedding output dimension matches the Qdrant collection.
- [ ] RAG retrieval returns relevant authorized context.
- [ ] Gemini provider failures are handled safely.
- [ ] Frontend lint and production build pass.
- [ ] Realtime connections and room subscriptions enforce authorization.
- [ ] Voice capture and stop behavior work in supported browsers.
- [ ] No secrets are tracked by Git.

---

## 🛣️ Roadmap

The roadmap below prioritizes reliability and security before adding more features.

### Phase 1 — Stabilize the foundation

- [ ] Confirm the actual service startup commands.
- [ ] Verify Docker Compose health.
- [ ] Run Django, FastAPI, frontend, and realtime checks.
- [ ] Remove development-only defaults from production configuration.
- [ ] Document exact environment variables.

### Phase 2 — Authentication and authorization

- [ ] Define a role-permission matrix.
- [ ] Enforce permissions on all sensitive API operations.
- [ ] Add object-level access checks.
- [ ] Review token refresh and logout behavior.
- [ ] Add authorization tests for each role.

### Phase 3 — Business workflows

- [ ] Add pagination, filtering, and search where required.
- [ ] Define project/task status transitions.
- [ ] Harden ticket number generation.
- [ ] Harden contract date and partial-update validation.
- [ ] Add audit history for sensitive changes.

### Phase 4 — Documents and AI

- [ ] Validate uploaded files.
- [ ] Track indexing status and failures.
- [ ] Enforce document permissions during retrieval.
- [ ] Add source-grounded answer tests.
- [ ] Handle provider quota and timeout errors.
- [ ] Add evaluation for retrieval relevance.

### Phase 5 — Frontend and realtime

- [ ] Verify all workspace screens against live APIs.
- [ ] Add consistent loading, empty, and error states.
- [ ] Test responsive behavior.
- [ ] Authenticate realtime connections.
- [ ] Authorize private rooms and event delivery.
- [ ] Verify voice assistant actions and data access.

### Phase 6 — Production readiness

- [ ] Automated test suite and CI checks.
- [ ] Dependency and security review.
- [ ] Production Docker configuration.
- [ ] Logging, metrics, and monitoring.
- [ ] Backup and restore procedure.
- [ ] Deployment and rollback documentation.

---

## 🧯 Troubleshooting

### Docker engine is unavailable

```powershell
docker version
docker compose ps
```

Start Docker Desktop and confirm the Linux engine is running. Do not delete volumes as a first troubleshooting step.

### Django cannot connect to PostgreSQL

- Check that the PostgreSQL Compose service is running.
- Verify database name, user, password, host, and port.
- When Django runs on Windows, the database host is usually the published localhost port.
- When Django runs inside Compose, use the database service name.
- Check the active `USE_SQLITE` setting.
- Never print database passwords while debugging.

### FastAPI cannot load an environment variable

- Confirm the expected variable name in the source.
- Confirm which `.env` file the process loads.
- Restart Uvicorn after changing environment values.
- Check the active Python environment.
- Never print API keys in logs or shared output.

### Gemini returns `429 RESOURCE_EXHAUSTED`

The provider has rejected the request because of quota or rate limits. Check the provider project, model access, billing/quota configuration, and retry policy. A local fallback only supports the intents explicitly implemented in that fallback.

### Qdrant dimension mismatch

- Confirm the embedding model.
- Confirm that generated vectors have 384 dimensions.
- Confirm the collection's vector configuration.
- Do not delete or recreate collections without backing up data and verifying the migration plan.

### Frontend cannot reach Django or FastAPI

- Check the frontend API base URL.
- Confirm the backend is running.
- Check CORS configuration.
- Inspect browser network errors.
- Remember that Docker-internal hostnames are not automatically reachable from the browser.

### A README command or path does not exist

Inspect the current package scripts, Compose service names, Django URL configuration, and source tree. Update this README to match the code instead of creating guessed files or commands.

---

## 🤝 Development workflow

1. Start from the repository root.
2. Run `git status --short` and preserve local changes.
3. Inspect the relevant source files before editing.
4. Identify the expected behavior and authorization rules.
5. Make one focused change at a time.
6. Run the relevant tests and checks.
7. Review the diff before committing.
8. Update documentation when behavior or configuration changes.

### Coding assistant instructions

When using a coding assistant, give it this project context:

> You are working on the existing NEXORA repository. Inspect the current source code, Git status, package manifests, Python requirements, environment examples, and relevant tests before changing anything. Do not invent routes, model fields, package versions, or files. Preserve all existing user changes. Explain the proposed change, make a focused implementation, run the relevant checks, and report actual results. Enforce backend authorization for all business data. Never expose or commit secrets.

---

## 📦 Data and backups

- A Git clone does not include local database contents or Docker volumes.
- Create development users with Django's management commands.
- Use fake customer and employee records for demos and tests.
- Back up PostgreSQL and Qdrant data before destructive operations.
- Keep credentials and private documents outside the repository.
- Do not assume that local users, tokens, or uploaded documents exist on another machine.

---

## ✅ Definition of done

A feature is complete only when:

- The implementation exists in the source code.
- The expected API or UI behavior has been verified.
- Server-side validation is in place.
- Authentication and authorization are enforced.
- Data persists correctly.
- Loading, empty, success, and error states are handled.
- Relevant tests or repeatable verification steps pass.
- No secrets are exposed.
- Documentation matches the actual implementation.
- Existing features continue to work.

Use clear status labels in future documentation: **Implemented**, **Configured**, **Needs verification**, or **Planned**.

---

## 🌟 Vision

NEXORA aims to become a unified enterprise workspace where teams can manage operations, coordinate projects, work with organizational documents, and retrieve knowledge through secure AI-powered experiences.

The goal is more than a visually polished dashboard: it is a maintainable, secure, testable platform with reliable data flows, clear service boundaries, and useful AI capabilities.

<div align="center">

**NEXORA — Connect your operations. Empower your teams. Turn knowledge into action.**

</div>
