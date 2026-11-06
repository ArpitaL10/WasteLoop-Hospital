from datetime import datetime

from sqlalchemy import CheckConstraint, UniqueConstraint


from extensions import db


class Hospital(db.Model):
    __tablename__ = "hospitals"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(50), unique=True, nullable=False)
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    departments = db.relationship(
        "Department",
        back_populates="hospital",
        cascade="all, delete-orphan"
    )

    users = db.relationship(
        "User",
        back_populates="hospital"
    )


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)

    users = db.relationship(
        "User",
        back_populates="role"
    )


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(
        db.Integer,
        db.ForeignKey("hospitals.id"),
        nullable=False
    )
    role_id = db.Column(
        db.Integer,
        db.ForeignKey("roles.id"),
        nullable=False
    )
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    hospital = db.relationship(
        "Hospital",
        back_populates="users"
    )

    role = db.relationship(
        "Role",
        back_populates="users"
    )


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(
        db.Integer,
        db.ForeignKey("hospitals.id"),
        nullable=False
    )
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)

    hospital = db.relationship(
        "Hospital",
        back_populates="departments"
    )

    collection_cycles = db.relationship(
        "CollectionCycle",
        back_populates="department",
        cascade="all, delete-orphan"
    )

    waste_batches = db.relationship(
        "WasteBatch",
        back_populates="department"
    )

    __table_args__ = (
        UniqueConstraint(
            "hospital_id",
            "code",
            name="uq_department_hospital_code"
        ),
    )


class CollectionCycle(db.Model):
    __tablename__ = "collection_cycles"

    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id"),
        nullable=False
    )
    name = db.Column(db.String(100), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="OPEN")

    department = db.relationship(
        "Department",
        back_populates="collection_cycles"
    )

    waste_batches = db.relationship(
        "WasteBatch",
        back_populates="collection_cycle"
    )

    __table_args__ = (
        CheckConstraint(
            "end_time >= start_time",
            name="ck_cycle_valid_time"
        ),
    )


class WasteCategory(db.Model):
    __tablename__ = "waste_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False)
    hex_color = db.Column(db.String(7), nullable=False)
    description = db.Column(db.Text)
    examples = db.Column(db.Text)
    is_biomedical = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    waste_batches = db.relationship(
        "WasteBatch",
        back_populates="category"
    )


class WasteBatch(db.Model):
    __tablename__ = "waste_batches"

    id = db.Column(db.Integer, primary_key=True)

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id"),
        nullable=False
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_categories.id"),
        nullable=False
    )

    collection_cycle_id = db.Column(
        db.Integer,
        db.ForeignKey("collection_cycles.id"),
        nullable=False
    )

    group_representative_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=True
    )

    batch_code = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False, default="kg")

    status = db.Column(
        db.String(40),
        nullable=False,
        default="GENERATED"
    )

    generated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    department = db.relationship(
        "Department",
        back_populates="waste_batches"
    )

    category = db.relationship(
        "WasteCategory",
        back_populates="waste_batches"
    )

    collection_cycle = db.relationship(
        "CollectionCycle",
        back_populates="waste_batches"
    )

    group_representative = db.relationship(
        "WasteBatch",
        remote_side=[id],
        foreign_keys=[group_representative_id]
    )

    classification_events = db.relationship(
        "ClassificationEvent",
        back_populates="batch",
        cascade="all, delete-orphan"
    )

    tracking_events = db.relationship(
        "TrackingEvent",
        back_populates="batch",
        cascade="all, delete-orphan"
    )

    treatment_records = db.relationship(
        "TreatmentRecord",
        back_populates="batch",
        cascade="all, delete-orphan"
    )

    risk_findings = db.relationship(
        "RiskFinding",
        back_populates="batch"
    )

    predictions = db.relationship(
        "Prediction",
        back_populates="batch"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity >= 0",
            name="ck_batch_quantity_nonnegative"
        ),
    )


class ClassificationEvent(db.Model):
    __tablename__ = "classification_events"

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=False
    )

    image_path = db.Column(db.Text)
    predicted_category = db.Column(db.String(50))
    predicted_subtype = db.Column(db.String(100))
    confidence = db.Column(db.Float)

    verified_category = db.Column(db.String(50))
    verified_subtype = db.Column(db.String(100))
    verified_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    verified_at = db.Column(db.DateTime)

    batch = db.relationship(
        "WasteBatch",
        back_populates="classification_events"
    )


class TrackingEvent(db.Model):
    __tablename__ = "tracking_events"

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=False
    )

    event_type = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(255))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    source = db.Column(
        db.String(50),
        nullable=False,
        default="SIMULATED"
    )

    timestamp = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    batch = db.relationship(
        "WasteBatch",
        back_populates="tracking_events"
    )


class TreatmentRecord(db.Model):
    __tablename__ = "treatment_records"

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=False
    )

    treatment_method = db.Column(db.String(100), nullable=False)
    facility_name = db.Column(db.String(150))
    quantity_processed = db.Column(db.Float)
    unit = db.Column(db.String(20), default="kg")
    status = db.Column(db.String(50), nullable=False)
    recovery_method = db.Column(db.String(100))
    recovery_quantity = db.Column(db.Float)
    notes = db.Column(db.Text)

    treated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    batch = db.relationship(
        "WasteBatch",
        back_populates="treatment_records"
    )


class RiskFinding(db.Model):
    __tablename__ = "risk_findings"

    id = db.Column(db.Integer, primary_key=True)

    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=True
    )

    risk_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(30),
        nullable=False,
        default="OPEN"
    )

    detected_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    resolved_at = db.Column(db.DateTime)
    resolution_notes = db.Column(db.Text)

    batch = db.relationship(
        "WasteBatch",
        back_populates="risk_findings"
    )


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)

    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("waste_batches.id"),
        nullable=True
    )

    prediction_type = db.Column(
        db.String(100),
        nullable=False
    )

    predicted_value = db.Column(db.Float)
    confidence = db.Column(db.Float)
    prediction_data = db.Column(db.JSON)

    generated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    batch = db.relationship(
        "WasteBatch",
        back_populates="predictions"
    )


class ScorecardLayer(db.Model):
    __tablename__ = "scorecard_layers"

    id = db.Column(db.Integer, primary_key=True)
    layer_number = db.Column(db.Integer, unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    weight = db.Column(db.Float, nullable=False)

    tests = db.relationship(
        "ScorecardTest",
        back_populates="layer",
        cascade="all, delete-orphan"
    )


class ScorecardTest(db.Model):
    __tablename__ = "scorecard_tests"

    id = db.Column(db.Integer, primary_key=True)

    layer_id = db.Column(
        db.Integer,
        db.ForeignKey("scorecard_layers.id"),
        nullable=False
    )

    test_code = db.Column(
        db.String(10),
        unique=True,
        nullable=False
    )

    name = db.Column(db.String(150), nullable=False)
    dimension = db.Column(db.String(200))
    definition = db.Column(db.Text)
    corrective_action = db.Column(db.Text)

    layer = db.relationship(
        "ScorecardLayer",
        back_populates="tests"
    )

    results = db.relationship(
        "ScorecardTestResult",
        back_populates="test"
    )


class ScorecardRun(db.Model):
    __tablename__ = "scorecard_runs"

    id = db.Column(db.Integer, primary_key=True)

    # Nullable for legacy illustrative records created before tenant isolation.
    # New assessment runs must always receive a hospital_id.
    hospital_id = db.Column(
        db.Integer,
        db.ForeignKey("hospitals.id"),
        nullable=True,
        index=True
    )
    assessed_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )
    assessment_label = db.Column(db.String(150))
    calculation_snapshot = db.Column(db.JSON)

    data_source = db.Column(
        db.String(30),
        nullable=False,
        default="manual_assessment"
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="DRAFT"
    )

    confidence = db.Column(db.Float)

    bsi = db.Column(db.Float)
    sii = db.Column(db.Float)
    passionit = db.Column(db.Float)
    prutl = db.Column(db.Float)
    usri = db.Column(db.Float)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    test_results = db.relationship(
        "ScorecardTestResult",
        back_populates="run",
        cascade="all, delete-orphan"
    )

    passionit_prutl_result = db.relationship(
        "PassionitPrutlResult",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan"
    )


class ScorecardTestResult(db.Model):
    __tablename__ = "scorecard_test_results"

    id = db.Column(db.Integer, primary_key=True)

    run_id = db.Column(
        db.Integer,
        db.ForeignKey("scorecard_runs.id"),
        nullable=False
    )

    test_id = db.Column(
        db.Integer,
        db.ForeignKey("scorecard_tests.id"),
        nullable=False
    )

    evidence_source = db.Column(
        db.String(30),
        nullable=False
    )

    suggested_score = db.Column(
        db.Float,
        nullable=True
    )

    score = db.Column(
        db.Float,
        nullable=True
    )
    adjusted_score = db.Column(db.Float, nullable=True)

    evidence_notes = db.Column(db.Text)

    run = db.relationship(
        "ScorecardRun",
        back_populates="test_results"
    )

    test = db.relationship(
        "ScorecardTest",
        back_populates="results"
    )

    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "test_id",
            name="uq_scorecard_run_test"
        ),
        CheckConstraint(
            "suggested_score IS NULL OR "
            "(suggested_score >= 0 AND suggested_score <= 10)",
            name="ck_suggested_score_range"
        ),
        CheckConstraint(
            "score IS NULL OR "
            "(score >= 0 AND score <= 10)",
            name="ck_final_score_range"
        ),
        CheckConstraint(
            "evidence_source IN ('auditor_only', 'system_assisted')",
            name="ck_evidence_source"
        ),
    )


class PassionitPrutlResult(db.Model):
    __tablename__ = "passionit_prutl_results"

    id = db.Column(db.Integer, primary_key=True)

    run_id = db.Column(
        db.Integer,
        db.ForeignKey("scorecard_runs.id"),
        nullable=False,
        unique=True
    )

    passionit_score = db.Column(db.Float)
    prutl_score = db.Column(db.Float)
    capacity_survival = db.Column(db.Float)
    usri = db.Column(db.Float)

    calculated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    run = db.relationship(
        "ScorecardRun",
        back_populates="passionit_prutl_result"
    )


class ScorecardConfig(db.Model):
    __tablename__ = "scorecard_configs"

    id = db.Column(db.Integer, primary_key=True)

    confidence = db.Column(
        db.Float,
        nullable=False,
        default=0.5
    )

    critical_tests = db.Column(
        db.JSON,
        nullable=False
    )

    phi_thresholds = db.Column(
        db.JSON,
        nullable=False
    )

    layer_weights = db.Column(
        db.JSON,
        nullable=False
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )