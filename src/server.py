from flask import Flask, request, jsonify
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import math

app = Flask(__name__)

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                ingredient TEXT NOT NULL,
                weight_kg REAL NOT NULL,
                simulated INTEGER NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "message": "Smart Inventory Server"
    })


@app.route("/inventory", methods=["POST"])
def receive_inventory():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid data"}), 400

    required = ["device_id", "ingredient", "weight_kg", "simulated"]

    if not all(field in data for field in required):
        return jsonify({"error": "Missing fields"}), 400

    weight = data["weight_kg"]

    if (
        type(weight) not in (int, float)
        or not math.isfinite(weight)
        or weight < 0
        or type(data["simulated"]) is not bool
        or not isinstance(data["device_id"], str)
        or not isinstance(data["ingredient"], str)
    ):
        return jsonify({"error": "Invalid field values"}), 400

    timestamp = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO inventory_readings
            (device_id, ingredient, weight_kg, simulated, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["device_id"],
            data["ingredient"],
            weight,
            int(data["simulated"]),
            timestamp
        ))

    print(f"Saved reading at {timestamp}: {data}")

    return jsonify({
        "status": "success",
        "timestamp": timestamp
    }), 200


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5001)
