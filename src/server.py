
from flask import Flask, request, jsonify, render_template
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import math

BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "dashboard" / "templates"),
    static_folder=str(BASE_DIR / "dashboard" / "static")
)

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:

        # Existing inventory table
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

        # New sensor measurements table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                raw_adc INTEGER NOT NULL,
                sma_adc REAL NOT NULL,
                ema_adc REAL NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sensor_device
            ON sensor_readings(device_id, id)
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

    required = [
        "device_id", "ingredient",
        "weight_kg", "simulated"
    ]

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
            (device_id, ingredient, weight_kg,
             simulated, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["device_id"],
            data["ingredient"],
            weight,
            int(data["simulated"]),
            timestamp
        ))

    print(f"Saved inventory reading: {data}")

    return jsonify({
        "status": "success",
        "timestamp": timestamp
    }), 200


@app.route("/sensor", methods=["POST"])
def receive_sensor():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid data"}), 400

    required = [
        "device_id", "raw_adc",
        "sma_adc", "ema_adc"
    ]

    if not all(field in data for field in required):
        return jsonify({"error": "Missing fields"}), 400

    if (
        not isinstance(data["device_id"], str)
        or not data["device_id"].strip()
        or type(data["raw_adc"]) is not int
    ):
        return jsonify({"error": "Invalid field values"}), 400

    for field in ["raw_adc", "sma_adc", "ema_adc"]:
        value = data[field]

        if (
            type(value) not in (int, float)
            or not -8388608 <= value <= 8388607
        ):
            return jsonify({
                "error": f"Invalid {field}"
            }), 400

    timestamp = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO sensor_readings
            (device_id, raw_adc, sma_adc,
             ema_adc, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["device_id"],
            data["raw_adc"],
            data["sma_adc"],
            data["ema_adc"],
            timestamp
        ))

    print(f"Saved sensor reading: {data}")

    return jsonify({
        "status": "success",
        "timestamp": timestamp
    }), 200


@app.route("/sensor/latest", methods=["GET"])
def latest_sensor():
    device_id = request.args.get("device_id", "shelf_001")

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        reading = conn.execute("""
            SELECT * FROM sensor_readings
            WHERE device_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (device_id,)).fetchone()

    if reading is None:
        return jsonify({"error": "No readings found"}), 404

    return jsonify(dict(reading))


@app.route("/sensor/history", methods=["GET"])
def sensor_history():
    device_id = request.args.get("device_id", "shelf_001")
    limit = request.args.get("limit", 100, type=int)
    limit = max(1, min(limit, 10000))

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        readings = conn.execute("""
            SELECT * FROM sensor_readings
            WHERE device_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (device_id, limit)).fetchall()

    return jsonify([dict(row) for row in reversed(readings)])


@app.route("/inventory/latest", methods=["GET"])
def latest_inventory():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        readings = conn.execute("""
            SELECT * FROM inventory_readings
            WHERE id IN (
                SELECT MAX(id)
                FROM inventory_readings
                GROUP BY device_id, ingredient, simulated
            )
            ORDER BY device_id, ingredient, simulated
        """).fetchall()

    return jsonify([dict(row) for row in readings])

@app.route("/dashboard")
def dashboard():
    return render_template("index.html")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5001)
