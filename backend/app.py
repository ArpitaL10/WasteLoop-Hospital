from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return "WasteLoop Hospital Backend is running"

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "WasteLoop backend is running"
    })

if __name__ == "__main__":
    app.run(debug=True)