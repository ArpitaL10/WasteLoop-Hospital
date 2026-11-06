import os
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from app import app
from models import (
    db,
    Hospital,
    Role,
    User,
    Department,
    CollectionCycle,
    WasteCategory,
    WasteBatch,
    ClassificationEvent,
    TrackingEvent,
    TreatmentRecord,
    RiskFinding,
    Prediction,
    ScorecardLayer,
    ScorecardTest,
    ScorecardRun,
    ScorecardTestResult,
    PassionitPrutlResult,
    ScorecardConfig,
)



WASTE_CATEGORIES = [
    {
        "name": "Yellow",
        "code": "YELLOW",
        "hex_color": "#FFD700",
        "description": "Biomedical waste requiring yellow-category handling and treatment.",
        "examples": "Anatomical waste, soiled waste, pharmaceutical waste, chemical waste",
        "is_biomedical": True,
    },
    {
        "name": "Red",
        "code": "RED",
        "hex_color": "#DC2626",
        "description": "Contaminated recyclable biomedical waste.",
        "examples": "Contaminated recyclable plastics and other recyclable biomedical materials",
        "is_biomedical": True,
    },
    {
        "name": "White",
        "code": "WHITE",
        "hex_color": "#F8FAFC",
        "description": "Sharps requiring puncture-proof containment.",
        "examples": "Needles, syringes with fixed needles, scalpels, blades and other sharps",
        "is_biomedical": True,
    },
    {
        "name": "Blue",
        "code": "BLUE",
        "hex_color": "#2563EB",
        "description": "Glassware and metallic implants.",
        "examples": "Contaminated glassware, medicine vials, ampoules, metallic implants",
        "is_biomedical": True,
    },
]


LAYERS = [
    {
        "layer_number": 1,
        "name": "Core Ideology & Narrative Compliance",
        "description": "Checking whether the hospital's stated safe and green healthcare image matches real-world waste containment.",
        "weight": 0.15,
    },
    {
        "layer_number": 2,
        "name": "Institutional Governance & Internal Oversight",
        "description": "Auditing internal governance, oversight, metric capture and frontline sanitation-team agency.",
        "weight": 0.25,
    },
    {
        "layer_number": 3,
        "name": "Non-Linear Systemic Shock & Survival Matrices",
        "description": "Critical bottleneck diagnostics where failures trigger major index cuts.",
        "weight": 0.35,
    },
    {
        "layer_number": 4,
        "name": "Civilizational Integration & Public Harmony",
        "description": "Measuring long-term circular design and reduction of social harm.",
        "weight": 0.25,
    },
]


TESTS = [
    {
        "test_code": "T01",
        "layer": 1,
        "name": "Intention Test",
        "dimension": "Execution Alignment",
        "definition": "Checks whether waste segregation is treated as an essential patient and worker safety function rather than only a legal burden.",
        "corrective_action": "Re-anchor board-level vetoes; link administrative funding directly to waste safety achievements.",
        "score": 3.0,
    },
    {
        "test_code": "T02",
        "layer": 1,
        "name": "Truth Test",
        "dimension": "Verification Sifting",
        "definition": "Checks whether reported compliance reflects the systemic reality of waste segregation.",
        "corrective_action": "Strip away self-reported metrics; deploy automated weight sensors across all waste bins.",
        "score": 2.5,
    },
    {
        "test_code": "T03",
        "layer": 1,
        "name": "Consistency Test",
        "dimension": "Adaptability Flow",
        "definition": "Checks whether segregation rules remain consistent during changing operating conditions and high-occupancy periods.",
        "corrective_action": "Install continuous video monitoring over waste disposal collection areas.",
        "score": 4.0,
    },
    {
        "test_code": "T04",
        "layer": 1,
        "name": "Transparency Test",
        "dimension": "Data Flow Integrity",
        "definition": "Checks the integrity and continuity of waste manifests and tracking records.",
        "corrective_action": "Replace all manual manifest books with an immutable blockchain-based digital ledger.",
        "score": 2.0,
    },
    {
        "test_code": "T05",
        "layer": 1,
        "name": "Trust Test",
        "dimension": "Verification Validation",
        "definition": "Checks whether trust in the system is supported by verifiable waste-handling records and safe labeling.",
        "corrective_action": "Launch open tracking portals allowing sanitary workers and inspectors to verify waste logs.",
        "score": 3.5,
    },
    {
        "test_code": "T06",
        "layer": 2,
        "name": "Respect Test",
        "dimension": "Human Suffering Monitor",
        "definition": "Checks whether sanitation workers have adequate training, tools and agency when handling biomedical waste.",
        "corrective_action": "Decentralize ward management; give sanitation workers direct veto power to reject unsegregated bins.",
        "score": 2.0,
    },
    {
        "test_code": "T07",
        "layer": 2,
        "name": "Reciprocity Test",
        "dimension": "Synchronization Equity",
        "definition": "Checks whether responsibility for waste-handling performance is matched by adequate containment resources.",
        "corrective_action": "Mandate a balanced internal resource model that funds step-by-step containment equipment across all wards.",
        "score": 3.5,
    },
    {
        "test_code": "T08",
        "layer": 2,
        "name": "Attachment Test",
        "dimension": "Cognition Isolation",
        "definition": "Checks whether management decisions are disconnected from ground-level waste handling realities.",
        "corrective_action": "Force management to complete unannounced midnight waste-room audits without handlers.",
        "score": 3.0,
    },
    {
        "test_code": "T09",
        "layer": 2,
        "name": "Desire Test",
        "dimension": "Integrity / Metric Capture",
        "definition": "Checks whether procurement incentives prioritize cheap inputs over reliable waste containment.",
        "corrective_action": "Sever supply-chain bonuses from pure cost targets; mandate minimum durability floors.",
        "score": 4.0,
    },
    {
        "test_code": "T10",
        "layer": 2,
        "name": "Ego Test",
        "dimension": "Integrity / Open Feedback",
        "definition": "Checks whether frontline staff can report segregation failures and needle-stick risks without being ignored or penalized.",
        "corrective_action": "Establish an anonymous internal reporting loop for waste containment risks.",
        "score": 2.5,
    },
    {
        "test_code": "T11",
        "layer": 2,
        "name": "Power Test",
        "dimension": "Structural Capacity",
        "definition": "Checks whether waste rules are enforced through supportive infrastructure rather than disciplinary pressure alone.",
        "corrective_action": "Shift from a punitive model to setting up automated scanning technology at the waste origin point.",
        "score": 5.0,
    },
    {
        "test_code": "T12",
        "layer": 2,
        "name": "Boundary Test",
        "dimension": "System Synthesis",
        "definition": "Checks whether departments use compatible waste classification and sorting rules.",
        "corrective_action": "Standardize a unified, machine-readable waste classification template across all departments.",
        "score": 4.5,
    },
    {
        "test_code": "T13",
        "layer": 2,
        "name": "Emotional Test",
        "dimension": "Talent Retention / Hype",
        "definition": "Checks whether visible environmental campaigns are matched by sustained investment in daily waste safety.",
        "corrective_action": "Shift budgets from superficial marketing to funding premium safety equipment for waste handlers.",
        "score": 3.0,
    },
    {
        "test_code": "T14",
        "layer": 3,
        "name": "Cockroach Starvation",
        "dimension": "Survival Runway",
        "definition": "Checks whether severe resource bottlenecks can cause waste accumulation when financial or contractor disruptions occur.",
        "corrective_action": "[CRITICAL] Set up an on-site, low-cost off-grid compact shredder and autoclave array.",
        "score": 3.0,
    },
    {
        "test_code": "T15",
        "layer": 3,
        "name": "Termite Erosion",
        "dimension": "Talent Retention / Quality",
        "definition": "Checks structural decay and the effect of high turnover of untrained waste-handling labor on quality.",
        "corrective_action": "[CRITICAL] End the reliance on temporary contract handlers; establish a permanent, well-trained team.",
        "score": 2.0,
    },
    {
        "test_code": "T16",
        "layer": 3,
        "name": "Chakra Vyuha Defense",
        "dimension": "Entrapment Matrix",
        "definition": "Checks systemic dependency and entrapment caused by dependence on a single commercial waste disposal pathway.",
        "corrective_action": "[CRITICAL] Set up on-site circular recycling lines to turn non-hazardous plastics into clean flakes.",
        "score": 2.5,
    },
    {
        "test_code": "T17",
        "layer": 4,
        "name": "Evolution Test",
        "dimension": "Dharma / Innovation",
        "definition": "Checks whether modern tracking technology is combined with zero-waste and circular goals.",
        "corrective_action": "Integrate automated AI cameras directly above waste bins to identify materials before they fall.",
        "score": 3.5,
    },
    {
        "test_code": "T18",
        "layer": 4,
        "name": "Integration Test",
        "dimension": "Root Purpose / Harmony",
        "definition": "Checks whether the waste system protects community sanitation and long-term public health through integrated circular design.",
        "corrective_action": "Redesign the entire asset path to transition the facility into a certified zero-waste circular hub.",
        "score": 2.0,
    },
]


SAMPLE_SCORES = {
    item["test_code"]: item["score"]
    for item in TESTS
}

def seed_realistic_batches():
    departments = Department.query.order_by(Department.id).all()
    cycles = CollectionCycle.query.order_by(CollectionCycle.id).all()
    categories = WasteCategory.query.order_by(WasteCategory.id).all()

    if not departments or not cycles or not categories:
        print("Required master data is missing.")
        return

    # Skip departments without a configured collection cycle. Without this
    # filter the generation loop could repeatedly select an ineligible
    # department and never advance its created counter.
    departments = [
        department for department in departments
        if any(cycle.department_id == department.id for cycle in cycles)
    ]
    if not departments:
        print("No departments with collection cycles are available.")
        return

    existing_codes = {
        batch.batch_code
        for batch in WasteBatch.query.all()
    }

    target_batches = 80
    current_batches = WasteBatch.query.count()
    batches_to_create = max(0, target_batches - current_batches)

    if batches_to_create == 0:
        print("Batch target already reached.")
        return

    category_weights = {
        1: 0.40,
        2: 0.30,
        3: 0.20,
        4: 0.10,
    }

    created = 0
    batch_number = 1

    while created < batches_to_create:
        department = departments[(created) % len(departments)]

        department_cycles = [
            cycle
            for cycle in cycles
            if cycle.department_id == department.id
        ]

        if not department_cycles:
            continue

        cycle = department_cycles[
            created % len(department_cycles)
        ]

        category = categories[
            created % len(categories)
        ]

        batch_code = f"WB-DEMO-{batch_number:03d}"
        batch_number += 1

        if batch_code in existing_codes:
            continue

        category_factor = category_weights.get(category.id, 0.25)

        daily_benchmark_kg = 77862
        demo_scale = 0.00015

        base_quantity = daily_benchmark_kg * demo_scale * category_factor

        variation = 0.80 + ((created % 7) * 0.05)
        quantity = round(base_quantity * variation, 2)

        batch = WasteBatch(
            batch_code=batch_code,
            department_id=department.id,
            category_id=category.id,
            collection_cycle_id=cycle.id,
            quantity=quantity,
            unit="kg",
            status="GENERATED",
            generated_at=datetime.utcnow(),
        )

        db.session.add(batch)
        existing_codes.add(batch_code)
        created += 1

    db.session.commit()

    print(f"Benchmark-based demo batches created: {created}")
    print(f"Total waste batches: {WasteBatch.query.count()}")


def get_or_create(model, filters, values):
    instance = model.query.filter_by(**filters).first()

    if instance:
        return instance, False

    instance = model(**values)
    db.session.add(instance)
    db.session.flush()

    return instance, True


def seed_reference_data():
    categories = {}

    for data in WASTE_CATEGORIES:
        category, _ = get_or_create(
            WasteCategory,
            {"code": data["code"]},
            data,
        )
        categories[data["code"]] = category

    layers = {}

    for data in LAYERS:
        layer, _ = get_or_create(
            ScorecardLayer,
            {"layer_number": data["layer_number"]},
            data,
        )
        layers[data["layer_number"]] = layer

    tests = {}

    for data in TESTS:
        test, _ = get_or_create(
            ScorecardTest,
            {"test_code": data["test_code"]},
            {
                "layer_id": layers[data["layer"]].id,
                "test_code": data["test_code"],
                "name": data["name"],
                "dimension": data["dimension"],
                "definition": data["definition"],
                "corrective_action": data["corrective_action"],
            },
        )
        tests[data["test_code"]] = test

    config, _ = get_or_create(
        ScorecardConfig,
        {"is_active": True},
        {
            "confidence": 0.5,
            "critical_tests": ["T14", "T15", "T16"],
            "phi_thresholds": {
                "strong_threshold": 6.0,
                "formula_threshold": 2.0,
                "formula_base": 0.1,
                "formula_slope": 0.15,
                "critical_multiplier": 0.01,
            },
            "layer_weights": {
                "L1": 0.15,
                "L2": 0.25,
                "L3": 0.35,
                "L4": 0.25,
            },
        },
    )

    return categories, layers, tests, config


def seed_operational_data(categories, seed_passwords):
    hospital, _ = get_or_create(
        Hospital,
        {"code": "WLH-001"},
        {
            "name": "WasteLoop Demo Hospital",
            "code": "WLH-001",
            "address": "Pune, Maharashtra, India",
        },
    )

    roles = {}

    role_data = [
        ("admin", "Full system administrator"),
        ("staff", "Hospital staff member"),
        ("handler", "Waste handling and collection staff"),
        ("auditor", "Audit and compliance user"),
    ]

    for name, description in role_data:
        role, _ = get_or_create(
            Role,
            {"name": name},
            {
                "name": name,
                "description": description,
            },
        )
        roles[name] = role

    users = {}

    user_data = [
        ("WasteLoop Administrator", "admin@wasteloop.local", "admin"),
        ("Hospital Staff", "staff@wasteloop.local", "staff"),
        ("Waste Handler", "handler@wasteloop.local", "handler"),
        ("Scorecard Auditor", "auditor@wasteloop.local", "auditor"),
    ]

    for name, email, role_name in user_data:
        user, _ = get_or_create(
            User,
            {"email": email},
            {
                "hospital_id": hospital.id,
                "role_id": roles[role_name].id,
                "name": name,
                "email": email,
                "password_hash": generate_password_hash(seed_passwords[role_name]),
                "is_active": True,
            },
        )
        users[email] = user

    admin = users["admin@wasteloop.local"]
    auditor = users["auditor@wasteloop.local"]

    departments_data = [
        ("EMERGENCY", "Emergency Department"),
        ("OT", "Operation Theatre"),
        ("LAB", "Laboratory"),
        ("WARD", "General Ward"),
    ]

    departments = {}

    for code, name in departments_data:
        department, _ = get_or_create(
            Department,
            {
                "hospital_id": hospital.id,
                "code": code,
            },
            {
                "hospital_id": hospital.id,
                "name": name,
                "code": code,
                "description": f"{name} waste-generation department.",
            },
        )
        departments[code] = department

    now = datetime.utcnow()

    cycles = {}

    for code, department in departments.items():
        cycle, _ = get_or_create(
            CollectionCycle,
            {
                "department_id": department.id,
                "name": "Morning Collection",
            },
            {
                "department_id": department.id,
                "name": "Morning Collection",
                "start_time": now - timedelta(hours=2),
                "end_time": now + timedelta(hours=2),
                "status": "OPEN",
            },
        )
        cycles[code] = cycle

    batch_data = [
        ("WB-001", "EMERGENCY", "YELLOW", 12.5),
        ("WB-002", "EMERGENCY", "YELLOW", 9.2),
        ("WB-003", "OT", "RED", 7.8),
        ("WB-004", "LAB", "WHITE", 3.4),
        ("WB-005", "LAB", "BLUE", 5.6),
        ("WB-006", "WARD", "RED", 11.1),
    ]

    batches = {}

    for batch_code, department_code, category_code, quantity in batch_data:
        batch, _ = get_or_create(
            WasteBatch,
            {"batch_code": batch_code},
            {
                "department_id": departments[department_code].id,
                "category_id": categories[category_code].id,
                "collection_cycle_id": cycles[department_code].id,
                "batch_code": batch_code,
                "quantity": quantity,
                "unit": "kg",
                "status": "COLLECTED",
                "generated_at": now - timedelta(hours=1),
            },
        )
        batches[batch_code] = batch

    for batch in batches.values():
        if batch.group_representative_id is None:
            batch.group_representative_id = batch.id

    classification_data = [
        ("WB-001", "Yellow", "Soiled", 0.94),
        ("WB-002", "Yellow", "Pharmaceutical", 0.91),
        ("WB-003", "Red", "Contaminated Recyclable", 0.96),
        ("WB-004", "White", "Sharps", 0.98),
        ("WB-005", "Blue", "Glassware", 0.93),
        ("WB-006", "Red", "Contaminated Recyclable", 0.89),
    ]

    for batch_code, category, subtype, confidence in classification_data:
        if not ClassificationEvent.query.filter_by(
            batch_id=batches[batch_code].id
        ).first():
            db.session.add(
                ClassificationEvent(
                    batch_id=batches[batch_code].id,
                    image_path=f"/uploads/{batch_code}.jpg",
                    predicted_category=category,
                    predicted_subtype=subtype,
                    confidence=confidence,
                    verified_category=category,
                    verified_subtype=subtype,
                    verified_by=auditor.id,
                    created_at=now - timedelta(minutes=45),
                    verified_at=now - timedelta(minutes=40),
                )
            )

    tracking_data = [
        ("WB-001", "GENERATED", "Emergency Department"),
        ("WB-001", "COLLECTED", "Emergency Collection Point"),
        ("WB-003", "GENERATED", "Operation Theatre"),
        ("WB-003", "COLLECTED", "OT Collection Point"),
        ("WB-004", "GENERATED", "Laboratory"),
        ("WB-004", "COLLECTED", "Lab Collection Point"),
    ]

    for batch_code, event_type, location in tracking_data:
        if not TrackingEvent.query.filter_by(
            batch_id=batches[batch_code].id,
            event_type=event_type,
            location=location,
        ).first():
            db.session.add(
                TrackingEvent(
                    batch_id=batches[batch_code].id,
                    event_type=event_type,
                    location=location,
                    source="SIMULATED",
                    timestamp=now - timedelta(minutes=30),
                )
            )

    treatment_data = [
        ("WB-001", "Autoclave", "Demo Treatment Facility", 12.0, "COMPLETED", None, None),
        ("WB-003", "Autoclave", "Demo Treatment Facility", 7.5, "COMPLETED", "Plastic recovery", 5.8),
        ("WB-004", "Sharps Treatment", "Demo Treatment Facility", 3.2, "COMPLETED", None, None),
        ("WB-005", "Disinfection", "Demo Treatment Facility", 5.4, "COMPLETED", "Glass recovery", 4.7),
    ]

    for batch_code, method, facility, quantity, status, recovery_method, recovery_quantity in treatment_data:
        if not TreatmentRecord.query.filter_by(
            batch_id=batches[batch_code].id,
            treatment_method=method,
        ).first():
            db.session.add(
                TreatmentRecord(
                    batch_id=batches[batch_code].id,
                    treatment_method=method,
                    facility_name=facility,
                    quantity_processed=quantity,
                    unit="kg",
                    status=status,
                    recovery_method=recovery_method,
                    recovery_quantity=recovery_quantity,
                    notes="Illustrative demonstration treatment record.",
                    treated_at=now - timedelta(minutes=15),
                )
            )

    risk_data = [
        ("WB-003", "CLASSIFICATION_MISMATCH", "MEDIUM", "Predicted and verified classification should be monitored."),
        ("WB-004", "SHARPS_HANDLING", "HIGH", "Sharps batch requires puncture-proof containment and verified treatment."),
    ]

    for batch_code, risk_type, severity, description in risk_data:
        if not RiskFinding.query.filter_by(
            batch_id=batches[batch_code].id,
            risk_type=risk_type,
        ).first():
            db.session.add(
                RiskFinding(
                    batch_id=batches[batch_code].id,
                    risk_type=risk_type,
                    severity=severity,
                    description=description,
                    status="OPEN",
                    detected_at=now - timedelta(minutes=10),
                )
            )

    prediction_data = [
        ("WB-001", "NEXT_COLLECTION_QUANTITY", 14.2, 0.82),
        ("WB-003", "RECOVERY_QUANTITY", 6.1, 0.79),
        ("WB-004", "RISK_SCORE", 7.4, 0.88),
    ]

    for batch_code, prediction_type, predicted_value, confidence in prediction_data:
        if not Prediction.query.filter_by(
            batch_id=batches[batch_code].id,
            prediction_type=prediction_type,
        ).first():
            db.session.add(
                Prediction(
                    batch_id=batches[batch_code].id,
                    prediction_type=prediction_type,
                    predicted_value=predicted_value,
                    confidence=confidence,
                    prediction_data={
                        "source": "illustrative_seed",
                        "generated_for_demo": True,
                    },
                    generated_at=now,
                )
            )

    db.session.flush()

    return hospital, admin, auditor


def seed_scorecard_data(tests, auditor):
    run = ScorecardRun.query.filter_by(
        data_source="illustrative"
    ).first()

    if run:
        return run

    confidence = 0.5

    run = ScorecardRun(
        data_source="illustrative",
        status="COMPLETED",
        confidence=confidence,
    )

    db.session.add(run)
    db.session.flush()

    for test_code, raw_score in SAMPLE_SCORES.items():
        test = tests[test_code]

        result = ScorecardTestResult(
            run_id=run.id,
            test_id=test.id,
            evidence_source="auditor_only",
            suggested_score=None,
            score=raw_score,
            evidence_notes="Illustrative reference score from the supplied SVT-18 scorecard.",
        )

        db.session.add(result)

    passionit = 5.78
    prutl = 8.20
    sii = 0.36
    capacity_survival = (10.0 - prutl) / 10.0
    usri = passionit * capacity_survival * sii

    run.bsi = 1.58
    run.sii = sii
    run.passionit = passionit
    run.prutl = prutl
    run.usri = round(usri, 3)

    db.session.add(
        PassionitPrutlResult(
            run_id=run.id,
            passionit_score=passionit,
            prutl_score=prutl,
            capacity_survival=capacity_survival,
            usri=round(usri, 3),
        )
    )

    return run


def main():
    seed_roles = ("admin", "staff", "handler", "auditor")
    seed_passwords = {
        role: os.getenv(f"WASTELOOP_{role.upper()}_SEED_PASSWORD", "")
        for role in seed_roles
    }
    invalid_roles = [
        role for role, password in seed_passwords.items()
        if len(password) < 16
    ]
    if invalid_roles:
        raise RuntimeError(
            "Set a unique WASTELOOP_<ROLE>_SEED_PASSWORD of at least "
            "16 characters for every demo role in .env before seeding."
        )

    with app.app_context():
        try:
            categories, layers, tests, config = seed_reference_data()

            hospital, admin, auditor = seed_operational_data(
                categories,
                seed_passwords
            )

            seed_scorecard_data(tests, auditor)

            seed_realistic_batches()

            db.session.commit()

            print()
            print("========================================")
            print("WasteLoop Hospital seed completed")
            print("========================================")
            print(f"Waste categories : {WasteCategory.query.count()}")
            print(f"Scorecard layers : {ScorecardLayer.query.count()}")
            print(f"Scorecard tests  : {ScorecardTest.query.count()}")
            print(f"Hospitals        : {Hospital.query.count()}")
            print(f"Departments      : {Department.query.count()}")
            print(f"Cycles           : {CollectionCycle.query.count()}")
            print(f"Waste batches    : {WasteBatch.query.count()}")
            print(f"Classifications  : {ClassificationEvent.query.count()}")
            print(f"Tracking events  : {TrackingEvent.query.count()}")
            print(f"Treatments       : {TreatmentRecord.query.count()}")
            print(f"Risk findings    : {RiskFinding.query.count()}")
            print(f"Predictions      : {Prediction.query.count()}")
            print(f"Scorecard runs   : {ScorecardRun.query.count()}")
            print()
            print("Seed is safe to run again.")
            print("Existing reference/demo records will not be duplicated.")
            print("========================================")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    main()