"""
Flask REST API for Task Management
Instrumented with Prometheus metrics for observability.
"""
import time
import uuid
import logging
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Prometheus instrumentation
# Exposes default metrics (request count, latency, etc.) at /metrics
# ---------------------------------------------------------------------------
metrics = PrometheusMetrics(app)
metrics.info("app_info", "Flask Task API", version="1.0.0")

# Custom business metric: count of tasks created
tasks_created_total = metrics.counter(
    "tasks_created_total", "Total number of tasks created"
)

# ---------------------------------------------------------------------------
# In-memory "database" (replace with a real DB e.g. PostgreSQL in production)
# ---------------------------------------------------------------------------
TASKS = {}


def seed_data():
    for title in ["Set up CI/CD pipeline", "Write unit tests", "Deploy to Kubernetes"]:
        task_id = str(uuid.uuid4())
        TASKS[task_id] = {
            "id": task_id,
            "title": title,
            "done": False,
            "created_at": time.time(),
        }


seed_data()


# ---------------------------------------------------------------------------
# Health & readiness endpoints (used by Kubernetes probes)
# ---------------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/ready", methods=["GET"])
def ready():
    return jsonify({"status": "ready"}), 200


# ---------------------------------------------------------------------------
# REST API: /api/v1/tasks
# ---------------------------------------------------------------------------
@app.route("/api/v1/tasks", methods=["GET"])
def list_tasks():
    return jsonify(list(TASKS.values())), 200


@app.route("/api/v1/tasks/<task_id>", methods=["GET"])
def get_task(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(task), 200


@app.route("/api/v1/tasks", methods=["POST"])
@tasks_created_total
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    if not title:
        return jsonify({"error": "'title' is required"}), 400

    task_id = str(uuid.uuid4())
    task = {
        "id": task_id,
        "title": title,
        "done": bool(data.get("done", False)),
        "created_at": time.time(),
    }
    TASKS[task_id] = task
    logger.info("Created task %s", task_id)
    return jsonify(task), 201


@app.route("/api/v1/tasks/<task_id>", methods=["PUT"])
def update_task(task_id):
    task = TASKS.get(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    data = request.get_json(silent=True) or {}
    task["title"] = data.get("title", task["title"])
    task["done"] = data.get("done", task["done"])
    return jsonify(task), 200


@app.route("/api/v1/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    if task_id not in TASKS:
        return jsonify({"error": "Task not found"}), 404
    del TASKS[task_id]
    return "", 204


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(500)
def server_error(e):
    logger.exception("Internal server error")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
