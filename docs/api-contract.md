# WasteLoop Hospital — API Contract

**Project:** WasteLoop Hospital — AI-Enabled Circular Waste Management for Healthcare Systems
**Backend:** Flask
**Database:** PostgreSQL
**Frontend:** React + Vite
**API Style:** REST
**Base URL:** `/api`

---

## 1. General API Conventions

### Request Format

Requests containing data should use:

```http
Content-Type: application/json
```

### Response Format

Successful responses should follow a consistent envelope:

```json
{
  "data": {},
  "meta": {}
}
```

Error responses should follow:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message"
  },
  "meta": {}
}
```

### Authentication

Protected endpoints use:

```http
Authorization: Bearer <access_token>
```

---

# 2. Authentication & Users

| Method | Endpoint           | Purpose                          |
| ------ | ------------------ | -------------------------------- |
| POST   | `/auth/login`      | Authenticate a user              |
| POST   | `/auth/refresh`    | Refresh an access token          |
| GET    | `/auth/me`         | Get currently authenticated user |
| POST   | `/auth/users`      | Create a user                    |
| GET    | `/auth/users`      | List users                       |
| PATCH  | `/auth/users/<id>` | Update a user                    |

### POST `/auth/login`

Request:

```json
{
  "email": "user@example.com",
  "password": "password"
}
```

Response:

```json
{
  "data": {
    "access_token": "<token>",
    "refresh_token": "<token>",
    "user": {}
  },
  "meta": {}
}
```

---

# 3. Departments & Collection Cycles

| Method | Endpoint            | Purpose                   |
| ------ | ------------------- | ------------------------- |
| GET    | `/departments`      | List hospital departments |
| POST   | `/departments`      | Create a department       |
| PATCH  | `/departments/<id>` | Update a department       |
| GET    | `/cycles`           | List collection cycles    |
| POST   | `/cycles`           | Create a collection cycle |
| GET    | `/cycles/<id>`      | Get a collection cycle    |

A collection cycle represents a defined waste-collection period for a hospital department.

---

# 4. Waste Categories

| Method | Endpoint           | Purpose               |
| ------ | ------------------ | --------------------- |
| GET    | `/categories`      | List waste categories |
| GET    | `/categories/<id>` | Get category details  |

## Primary Biomedical Waste Categories

The system uses four primary biomedical-waste colour categories:

### Yellow

Subtypes:

* Anatomical Waste
* Soiled Waste
* Pharmaceutical Waste
* Chemical Waste

### Red

Subtype:

* Contaminated Recyclable Waste

### White

Subtype:

* Sharps

### Blue

Subtypes:

* Glassware
* Metallic Implants

Ordinary non-biomedical/general waste should be represented separately and should not be treated as one of the four biomedical CV classes.

---

# 5. Waste Batches

| Method | Endpoint                 | Purpose                     |
| ------ | ------------------------ | --------------------------- |
| POST   | `/batches`               | Create a waste batch        |
| GET    | `/batches`               | List/filter waste batches   |
| GET    | `/batches/<id>`          | Get batch details           |
| PATCH  | `/batches/<id>`          | Update a batch              |
| GET    | `/batches/<id>/timeline` | Get complete batch timeline |

A waste batch represents a traceable quantity of waste generated during a particular collection cycle.

Example:

```json
{
  "department_id": 1,
  "category_id": 2,
  "collection_cycle_id": 10,
  "quantity": 5.5,
  "unit": "kg"
}
```

---

# 6. DSU / Union-Find

The system uses **Disjoint Set Union (DSU)** to group related waste batches.

### DSU Grouping Rule

Two batches may be unioned when they have:

```text
Same Hospital Department
+
Same Waste Category
+
Same Collection Cycle
```

Having the same treatment destination or transport route alone is **not sufficient** for a DSU union.

| Method | Endpoint                | Purpose                                   |
| ------ | ----------------------- | ----------------------------------------- |
| GET    | `/dsu/groups`           | List DSU groups                           |
| GET    | `/dsu/find/<batch_id>`  | Find representative/root of a batch       |
| POST   | `/dsu/union`            | Union two related batches                 |
| GET    | `/dsu/group/<batch_id>` | Get the complete group containing a batch |

### POST `/dsu/union`

Request:

```json
{
  "batch_id_1": 101,
  "batch_id_2": 102
}
```

Response:

```json
{
  "data": {
    "group_id": 15,
    "representative_batch_id": 101,
    "members": [101, 102]
  },
  "meta": {}
}
```

The backend must validate the DSU grouping rule before performing the union.

---

# 7. AI Waste Classification

| Method | Endpoint                      | Purpose                             |
| ------ | ----------------------------- | ----------------------------------- |
| POST   | `/classify`                   | Classify waste using the AI model   |
| POST   | `/classify/<event_id>/verify` | Verify/correct a classification     |
| GET    | `/classify/history`           | View classification history         |
| GET    | `/classify/accuracy`          | Get classification accuracy metrics |

### POST `/classify`

The endpoint accepts waste-image information and returns the predicted biomedical waste category/subtype.

Example response:

```json
{
  "data": {
    "category": "YELLOW",
    "subtype": "SOILED",
    "confidence": 0.94
  },
  "meta": {}
}
```

The classification model should be capable of being trained/fine-tuned using hospital-waste images.

---

# 8. Waste Tracking

| Method | Endpoint               | Purpose                             |
| ------ | ---------------------- | ----------------------------------- |
| GET    | `/tracking/<batch_id>` | Get tracking history                |
| POST   | `/tracking/events`     | Record a tracking event             |
| GET    | `/tracking/live`       | Get currently active batches/events |

Tracking may represent simulated RFID/location events.

Example event:

```json
{
  "batch_id": 101,
  "event_type": "COLLECTED",
  "location": "ICU",
  "timestamp": "2026-09-17T10:30:00"
}
```

The system does not require physical RFID hardware for the project implementation.

---

# 9. Treatment & Recovery

| Method | Endpoint                | Purpose                           |
| ------ | ----------------------- | --------------------------------- |
| POST   | `/treatment`            | Record a treatment event          |
| GET    | `/treatment/<batch_id>` | Get treatment history for a batch |
| GET    | `/treatment`            | List treatment records            |

A batch may have multiple treatment records throughout its lifecycle.

Treatment information may include:

* Treatment facility
* Treatment method
* Treatment date/time
* Treatment status
* Operator
* Quantity processed

---

# 10. Risk Management

| Method | Endpoint                      | Purpose                |
| ------ | ----------------------------- | ---------------------- |
| GET    | `/risk/findings`              | List risk findings     |
| POST   | `/risk/findings/<id>/resolve` | Resolve a risk finding |
| POST   | `/risk/run-checks`            | Run risk checks        |

Risk checks may identify operational issues such as:

* Incorrect segregation
* Missing tracking events
* Delayed collection
* Missing treatment records
* Incomplete evidence
* Other configured operational anomalies

---

# 11. Predictions

| Method | Endpoint           | Purpose                   |
| ------ | ------------------ | ------------------------- |
| GET    | `/predictions`     | Get generated predictions |
| POST   | `/predictions/run` | Run prediction pipeline   |

Predictions can support:

* Waste-volume forecasting
* Collection demand
* Operational risk prediction
* Other configured predictive analytics

Prediction logic should be generated by the backend/model and not hardcoded into the frontend.

---

# 12. Circularity Intelligence

| Method | Endpoint               | Purpose                          |
| ------ | ---------------------- | -------------------------------- |
| GET    | `/circularity/summary` | Get current circularity metrics  |
| GET    | `/circularity/trends`  | Get circularity trends over time |

Circularity metrics should be derived from actual system data such as:

* Waste generated
* Waste collected
* Waste treated
* Waste recovered/recycled
* Material recovery outcomes

---

# 13. Scorecard — T01 to T18

The scorecard follows the supplied **PASSIONIT–PRUTL–KALKI–AIDHARMA Framework**.

The scorecard contains 18 tests:

```text
T01 – T18
```

The tests are organized into four layers with the following weights:

| Layer   | Weight |
| ------- | -----: |
| Layer 1 |   0.15 |
| Layer 2 |   0.25 |
| Layer 3 |   0.35 |
| Layer 4 |   0.25 |

Scores use a **0–10 scale**.

The detailed definitions and interpretation of T01–T18 are maintained in the project scoring reference document.

---

## Scorecard Endpoints

| Method | Endpoint                               | Purpose                           |
| ------ | -------------------------------------- | --------------------------------- |
| GET    | `/scorecard/tests`                     | Get configured T01–T18 tests      |
| POST   | `/scorecard/runs`                      | Create a scorecard run            |
| GET    | `/scorecard/runs`                      | List scorecard runs               |
| GET    | `/scorecard/runs/<id>`                 | Get a scorecard run               |
| POST   | `/scorecard/runs/<id>/tests/<test_id>` | Submit/update a test result       |
| POST   | `/scorecard/runs/<id>/passionit-prutl` | Calculate PASSIONIT/PRUTL results |
| GET    | `/scorecard/config`                    | Get scorecard configuration       |
| PATCH  | `/scorecard/config`                    | Update scorecard configuration    |

---

# 14. Dynamic Score Generation

**Scores must not be hardcoded in the frontend.**

The frontend must request score information from the backend API.

Example:

```http
GET /api/scorecard/runs/15
```

The backend generates/returns the current scorecard result based on the configured scoring logic and available assessment data.

Example response:

```json
{
  "data": {
    "run_id": 15,
    "tests": [
      {
        "test_id": "T01",
        "score": 7.2
      },
      {
        "test_id": "T02",
        "score": 6.8
      }
    ],
    "layers": {
      "layer_1": 7.0,
      "layer_2": 6.5,
      "layer_3": 7.4,
      "layer_4": 6.9
    }
  },
  "meta": {}
}
```

The numerical values above are only an example of the response structure. They must not be used as fixed application values.

The exact operational-data-to-test-score formulas should be treated as configurable/backend logic unless explicitly defined by the project authority.

---

# 15. Dashboard KPIs

| Method | Endpoint          | Purpose                    |
| ------ | ----------------- | -------------------------- |
| GET    | `/dashboard/kpis` | Get current dashboard KPIs |

The dashboard should retrieve KPI values from the backend rather than embedding fixed numbers in the React application.

Possible KPI groups include:

* Total waste generated
* Waste by category
* Collection status
* Treatment status
* Recovery outcomes
* Classification performance
* Risk findings
* Circularity metrics
* Scorecard metrics

---

# 16. Reports

| Method | Endpoint                      | Purpose                     |
| ------ | ----------------------------- | --------------------------- |
| GET    | `/reports/batch-ledger`       | Material/waste batch ledger |
| GET    | `/reports/risk-queue`         | Risk findings queue         |
| GET    | `/reports/forecast`           | Forecast report             |
| GET    | `/reports/circularity-impact` | Circularity impact report   |
| GET    | `/reports/scorecard/<run_id>` | Scorecard report            |

Reports should be generated from current database/system data.

---

# 17. API Development Order

Implementation should follow this order:

### Phase 1 — Core Data

```text
Authentication
Departments
Collection Cycles
Categories
Waste Batches
```

### Phase 2 — DSU

```text
DSU Groups
Find Representative
Union Batches
Group Members
```

### Phase 3 — Waste Intelligence

```text
Classification
Tracking
Treatment
Recovery
```

### Phase 4 — Intelligence

```text
Risk
Predictions
Circularity
```

### Phase 5 — Scorecard

```text
T01–T18
PASSIONIT
PRUTL
SII
USRI
```

### Phase 6 — Dashboard & Reports

```text
KPIs
Batch Ledger
Risk Queue
Forecast
Circularity Impact
Scorecard Reports
```

---

# 18. Frontend Integration Rules

The React frontend should communicate with the Flask backend through Axios.

Base URL:

```text
VITE_API_BASE_URL
```

Example:

```javascript
axios.get(`${API_BASE_URL}/dashboard/kpis`)
```

The frontend must not:

* Hardcode scorecard results
* Hardcode dashboard KPI values
* Store database credentials
* Store JWT secrets
* Implement database operations directly

The frontend should consume API responses and render the returned data.

---

# 19. Environment Variables

Backend `.env`:

```env
DATABASE_URL=postgresql://wasteloop_user:wasteloop_password@localhost:5432/wasteloop
JWT_SECRET_KEY=change-this-secret
```

Frontend `.env`:

```env
VITE_API_BASE_URL=http://localhost:5000/api
```

Actual `.env` files must not be committed to Git.

Only `.env.example` should be committed.

---

# 20. Contract Status

**Status:** Phase 0 — API contract definition

This document defines the initial endpoint contract before backend feature implementation.

Any future endpoint or schema changes should be recorded in:

```text
docs/decisions.md
```

and reflected in this API contract.
