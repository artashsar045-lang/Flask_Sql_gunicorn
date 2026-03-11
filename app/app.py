import logging
import os
from typing import Any, Dict, List

from flask import Flask, jsonify, request

from db import init_db_pool, get_connection


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    app = Flask(__name__)

    # Initialize DB pool on startup
    with app.app_context():
        init_db_pool()

    @app.route("/health", methods=["GET"])
    def health() -> Any:
        """
        Lightweight health endpoint for Kubernetes liveness/readiness probes.
        """
        try:
            conn = get_connection()
            conn.close()
            return jsonify({"status": "ok"}), 200
        except Exception as exc:  # noqa: BLE001
            logger.exception("Health check failed: %s", exc)
            return jsonify({"status": "error"}), 500

    @app.route("/users", methods=["GET"])
    def get_users() -> Any:
        """
        GET /users
        Returns all users from the database.
        """
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, name, email FROM users ORDER BY id")
            rows: List[Dict[str, Any]] = cursor.fetchall()
            cursor.close()
            conn.close()
            return jsonify(rows), 200
        except Exception as exc:  # noqa: BLE001
            logger.exception("Error fetching users: %s", exc)
            return jsonify({"error": "Failed to fetch users"}), 500

    @app.route("/users", methods=["POST"])
    def create_user() -> Any:
        """
        POST /users
        Body JSON: { "name": "...", "email": "..." }
        """
        payload = request.get_json(silent=True) or {}
        name = payload.get("name")
        email = payload.get("email")

        if not name or not email:
            return jsonify({"error": "Both 'name' and 'email' are required"}), 400

        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (name, email) VALUES (%s, %s)",
                (name, email),
            )
            user_id = cursor.lastrowid
            conn.commit()
            cursor.close()
            conn.close()
            return jsonify({"id": user_id, "name": name, "email": email}), 201
        except Exception as exc:  # noqa: BLE001
            logger.exception("Error creating user: %s", exc)
            return jsonify({"error": "Failed to create user"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    # For local development only. In production use gunicorn (see Dockerfile).
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    app.run(host=host, port=port)

@app.route("/")
def home():
    return {"message": "Flask AWS App Running"}