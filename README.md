# WasteLoop Hospital
### AI-Assisted Biomedical Waste Tracking and Circular Healthcare Operations

WasteLoop Hospital is a software project for managing biomedical-waste workflows across hospital departments. The current repository contains a Flask backend, PostgreSQL data models, authenticated REST endpoints, and a Disjoint Set Union (DSU) grouping workflow. Sensor/RFID inputs are simulated; no custom hardware is required.

> **Project status:** Backend foundation and API workflows are present. Computer-vision inference, frontend integration, deployment, and end-to-end validation should be treated as in progress until verified in the application.

## What is implemented in this repository

- **Authentication and roles:** JWT-protected routes and role-based access for administrative, staff, and handler operations.
- **Hospital structure:** Models for hospitals, users, roles, and departments.
- **Collection operations:** Collection cycles and waste batches, with validation for required fields, non-negative quantities, and department/cycle consistency.
- **Waste traceability:** Data models for classification events, tracking events, treatment records, risk findings, and prediction records.
- **DSU grouping:** A union-find service with representative lookup, path compression, grouping, and automatic union checks for batches sharing a department, waste category, and collection cycle.
- **API contract:** See [docs/api-contract.md](docs/api-contract.md).
- **Engineering decisions:** See [docs/decisions.md](docs/decisions.md).

## Technology

- Python and Flask
- Flask-JWT-Extended
- Flask-SQLAlchemy and Flask-Migrate
- PostgreSQL
- Docker Compose

## Repository structure

```text
.
├── backend/
│   ├── app.py
│   ├── auth.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes/
│   ├── services/
│   ├── migrations/
│   └── requirements.txt
├── docs/
│   ├── api-contract.md
│   ├── auth-test.http
│   └── decisions.md
├── frontend/
├── docker-compose.yml
├── .env.example
└── .gitignore
```

## Local setup

### 1. Configure environment

Create a local `.env` file from the supplied template:

```bash
cp .env.example .env
```

Set the database URL and a strong JWT secret in `.env`. Do not commit real credentials.

### 2. Start PostgreSQL

From the repository root:

```bash
docker compose up -d
```

### 3. Install backend dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

### 4. Run database migrations

Use the Flask application configured in this repository. Initialize migrations only if the migrations directory does not already exist; otherwise apply the committed migrations:

```bash
flask --app app db upgrade
```

### 5. Seed illustrative demo data (optional)

Before running the seed script, set four different random passwords (at least 16 characters) for the admin, staff, handler, and auditor demo users in the root `.env` file. The seed script refuses to use a shared hardcoded password.

From the `backend/` directory:

```bash
python seed.py
```

Seeded records and scorecard values are illustrative demonstration data, not measured hospital observations. The batch generator also contains a benchmark constant that requires source attribution or replacement before any real-world interpretation.

### 6. Run backend tests

From the `backend/` directory:

```bash
pip install -r requirements-dev.txt
pytest -q
```

### 7. Run the backend

```bash
python app.py
```

The backend's root endpoint should return a simple running message. The public health endpoint is exposed at `/api/health`.

## DSU grouping rule

A newly created batch is eligible for automatic grouping with existing batches when all three fields match:

1. `department_id`
2. `category_id`
3. `collection_cycle_id`

A manual union endpoint is also present for authenticated users. The DSU logic is intended to reduce repeated group lookups for related waste batches; it does not replace regulatory segregation or treatment rules.

## Important engineering notes

- Tracking data is marked as simulated in the data model. Do not describe the project as connected to physical RFID hardware.
- A classification-event schema exists, but do not claim a trained image-classification model is integrated unless the inference code and model weights are added and tested.
- Debug mode is disabled by default. Enable it only for isolated local development; never expose the Flask development server publicly.
- **Hospital data isolation (security branch):** Department, collection-cycle, batch, timeline, and DSU endpoints now derive hospital scope from the authenticated, active database user. Client-supplied hospital IDs cannot switch a user into another tenant. Cross-hospital batch reads, writes, cycle creation, and DSU unions are rejected. The integration suite exercises two hospitals and currently passes in CI (14 tests). Review [the security branch pull request](../../pull/2) before merging.
- The revised seed script requires new per-role passwords for newly created demo users. Existing demo users in a database seeded with the old shared password are not automatically rotated by `get_or_create`; reset those accounts or recreate the local demo database before reusing it.
- Scorecard data is not yet tenant-owned in the schema: `ScorecardRun` currently has no `hospital_id`. Keep scorecard/report endpoints unavailable until ownership, queries, and tests are added for hospital scope.
- Continue production-readiness tests for seed-account lifecycle, database failure handling, migration upgrades, and full end-to-end frontend/backend workflows.
- The seed script includes illustrative fixed scorecard examples and a benchmark-derived batch quantity constant. Keep these clearly labeled as synthetic until every underlying data source is documented and validated.
- Review the DSU grouping endpoint's group-membership query with transitive test cases before relying on it for operational reporting.

## Further documentation

- [API contract](docs/api-contract.md)
- [Architecture and implementation decisions](docs/decisions.md)
- [Authentication request examples](docs/auth-test.http)

---
Built as an academic software engineering project exploring traceable biomedical-waste workflows and circular healthcare operations.
