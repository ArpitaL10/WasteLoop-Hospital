import os

from flask import Flask, jsonify
from flask_migrate import Migrate
from dotenv import load_dotenv

from extensions import db, jwt
from routes.auth import auth_bp
from auth import require_role
from routes.cycles import cycles_bp
from routes.batches import batches_bp
from routes.departments import departments_bp
from routes.dsu import dsu_bp
from routes.scorecard import scorecard_bp

load_dotenv()

app = Flask(__name__)

database_url = os.getenv("DATABASE_URL")
jwt_secret = os.getenv("JWT_SECRET_KEY")

if not database_url:
    raise RuntimeError("DATABASE_URL must be set in the repository-root .env file.")
if not jwt_secret or len(jwt_secret) < 32:
    raise RuntimeError("JWT_SECRET_KEY must be set to a random value of at least 32 characters.")

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = jwt_secret

db.init_app(app)
jwt.init_app(app)
migrate = Migrate(app, db)

app.register_blueprint(auth_bp)
app.register_blueprint(departments_bp)
app.register_blueprint(cycles_bp)
app.register_blueprint(batches_bp)
app.register_blueprint(dsu_bp)
app.register_blueprint(scorecard_bp)


@app.route("/")
def home():
    return "WasteLoop Hospital Backend is running"


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "WasteLoop backend is running"
    }), 200


@app.route("/api/test/admin", methods=["GET"])
@require_role("admin")
def admin_test():
    return jsonify({
        "status": "ok",
        "message": "Admin access granted"
    }), 200


if __name__ == "__main__":
    debug_enabled = os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"}
    app.run(debug=debug_enabled)
