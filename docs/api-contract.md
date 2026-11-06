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

The scorecard follows the supplied **PASSIONIT–PRUTL–KALKI–AIDHARMA Framework**. It contains 18 tests grouped into four weighted layers. Individual test and macro-dimension scores use a 0–10 scale.

| Layer | Test codes | Weight |
| --- | --- | ---: |
| Layer 1 — Core Ideology & Narrative Compliance | T01–T05 | 0.15 |
| Layer 2 — Institutional Governance & Internal Oversight | T06–T13 | 0.25 |
| Layer 3 — Non-Linear Systemic Shock & Survival Matrices | T14–T16 | 0.35 |
| Layer 4 — Civilizational Integration & Public Harmony | T17–T18 | 0.25 |

## Scorecard Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | \`/scorecard/tests\` | Get T01–T18 definitions grouped by layer |
| GET | \`/scorecard/config\` | Get active confidence, layer weights and Φ parameters |
| PATCH | \`/scorecard/config\` | Version the active configuration (admin only) |
| POST | \`/scorecard/runs\` | Calculate and save one hospital assessment |
| GET | \`/scorecard/runs\` | List runs belonging to the authenticated user's hospital |
| GET | \`/scorecard/runs/<id>\` | Get one hospital-owned run and its evidence/results |

Creating a run requires an \`admin\` or \`auditor\` token. A run records its hospital, assessor, assessment label, raw inputs, configuration snapshot and calculated results. Runs created by one hospital cannot be read by another hospital.

## Calculation rules — formulas as written in the SVT-18 playbook

1. **Confidence adjustment:** for every test, \`adjusted_score = raw_score × C\`. The active configuration supplies the default confidence; an assessment may submit its applicable confidence value.
2. **Layer averages:** average the adjusted scores for the tests in each layer.
3. **Base Systemic Index (BSI):** \`BSI = (0.15 × L1) + (0.25 × L2) + (0.35 × L3) + (0.25 × L4)\`, using the active layer weights.
4. **Shock coefficient (Φ):** calculate the piecewise coefficient for each configured critical test (T14, T15, T16) using its **raw** score, then multiply the coefficients:
   - score ≥ 6: \`φ(score) = 1.0\`
   - score ≥ 2 and below 6: \`φ(score) = 0.1 + 0.15 × score\`
   - score below 2: \`φ(score) = 0.01\`
5. **Systemic Integrity Index (SII):** \`SII = BSI × Φ\`.
6. **PASSIONIT:** arithmetic mean of its nine submitted dimensions.
7. **PRUTL:** arithmetic mean of its five submitted dimensions.
8. **Capacity survival:** \`capacity_survival = (10 − PRUTL) / 10\`.
9. **Unified Systemic Resilience Index (USRI):** \`USRI = PASSIONIT × capacity_survival × SII\`.

The calculation service validates all 18 test scores, all nine PASSIONIT dimensions, all five PRUTL dimensions, the confidence range and layer weights. Scores and confidence must be finite values in their allowed ranges. The approved framework configuration is centrally managed rather than writable by a hospital administrator. It does not substitute the playbook's printed sample outputs for calculated values.

## POST \`/scorecard/runs\`

Example request shape (all 18 test codes and all macro dimensions are required):

\`\`\`json
{
  "assessment_label": "Quarter 1 2027 audit",
  "confidence": 0.5,
  "test_scores": {
    "T01": 3.0, "T02": 2.5, "T03": 4.0, "T04": 2.0, "T05": 3.5,
    "T06": 2.0, "T07": 3.5, "T08": 3.0, "T09": 4.0, "T10": 2.5,
    "T11": 5.0, "T12": 4.5, "T13": 3.0,
    "T14": 3.0, "T15": 2.0, "T16": 2.5, "T17": 3.5, "T18": 2.0
  },
  "passionit_dimensions": {
    "purpose_driven_throughput": 8.5,
    "autonomous_asset_depth": 7.0,
    "systemic_skill_upskilling": 4.0,
    "sovereign_tech_ingestion": 6.5,
    "infrastructure_agility": 5.0,
    "operational_longevity": 6.0,
    "network_nodes_connectivity": 4.5,
    "innovation_velocity": 3.0,
    "trust_generation_capacity": 7.5
  },
  "prutl_dimensions": {
    "predatory_profit_maximization": 8.0,
    "regulatory_paperwork_spoofing": 8.5,
    "un_empowered_labor_exploitation": 9.0,
    "transactional_myopia": 7.5,
    "legacy_infrastructure_inertia": 8.0
  },
  "evidence": {
    "T01": {
      "source": "auditor_only",
      "notes": "Auditor inspected current waste segregation records."
    }
  }
}
\`\`\`

If \`confidence\` is omitted, the active configured confidence is used. Evidence entries may be supplied for each test; omitted entries are stored as \`auditor_only\` with no notes. Use \`system_assisted\` only when the evidence actually comes from a verified automated source.

The API calculates the metrics server-side, saves one completed run, and returns its run ID, hospital/assessor ownership, raw and adjusted T01–T18 scores, layer scores, BSI, Φ, SII, PASSIONIT, PRUTL, capacity survival and USRI. The run also stores the configuration snapshot used so a later centrally approved configuration change does not rewrite past assessments.

The playbook's example inputs produce approximately BSI 1.43594, Φ 0.1045, SII 0.15006 and USRI 0.15606 when the written formulas are applied. The printed sample output values in the supplied playbook differ from these formula-derived results; this implementation follows the **written formulas**.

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
