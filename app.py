"""HMCTS Caseworker Task Management API.

A small Flask application providing a REST API for caseworkers to
create, retrieve, update the status of, and delete tasks. Data is
stored in SQLite via SQLAlchemy.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from flask import Flask, abort, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy


VALID_STATUSES: frozenset[str] = frozenset({"pending", "in_progress", "completed"})
MAX_TITLE_LENGTH: int = 200


def create_app(database_uri: str | None = None) -> Flask:
    """Application factory. Allows tests to inject an in-memory database."""
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        database_uri
        or os.environ.get("DATABASE_URL", "sqlite:///tasks.db")
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    CORS(app)
    db.init_app(app)
    register_routes(app)
    with app.app_context():
        db.create_all()
    return app


db = SQLAlchemy()


class Task(db.Model):
    """Represents a single caseworker task."""

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(MAX_TITLE_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending")
    due_date = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


def parse_due_date(raw: Any) -> datetime:
    """Parse an ISO 8601 due date. Raises ValueError on invalid input."""
    if not raw:
        raise ValueError("due_date is required")
    if not isinstance(raw, str):
        raise ValueError("due_date must be an ISO 8601 string")
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("due_date must be a valid ISO 8601 datetime") from exc


def validate_status(status: Any) -> str:
    if status not in VALID_STATUSES:
        raise ValueError(
            f"status must be one of {sorted(VALID_STATUSES)}"
        )
    return status


def register_routes(app: Flask) -> None:
    @app.errorhandler(400)
    def _bad_request(err):  # noqa: ANN001
        return jsonify({"error": str(err.description)}), 400

    @app.errorhandler(404)
    def _not_found(err):  # noqa: ANN001
        return jsonify({"error": "Task not found"}), 404

    @app.errorhandler(405)
    def _method_not_allowed(err):  # noqa: ANN001
        return jsonify({"error": "Method not allowed"}), 405

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"})

    @app.route("/tasks", methods=["POST"])
    def create_task():
        data = request.get_json(silent=True) or {}

        title = (data.get("title") or "").strip()
        if not title:
            abort(400, description="title is required")
        if len(title) > MAX_TITLE_LENGTH:
            abort(400, description=f"title must be {MAX_TITLE_LENGTH} characters or fewer")

        try:
            status = validate_status(data.get("status", "pending"))
            due_date = parse_due_date(data.get("due_date"))
        except ValueError as exc:
            abort(400, description=str(exc))

        description = data.get("description")
        if description is not None and not isinstance(description, str):
            abort(400, description="description must be a string")

        task = Task(
            title=title,
            description=description,
            status=status,
            due_date=due_date,
        )
        db.session.add(task)
        db.session.commit()
        return jsonify(task.to_dict()), 201

    @app.route("/tasks", methods=["GET"])
    def list_tasks():
        tasks = Task.query.order_by(Task.due_date.asc()).all()
        return jsonify([t.to_dict() for t in tasks])

    @app.route("/tasks/<int:task_id>", methods=["GET"])
    def get_task(task_id: int):
        task = Task.query.get_or_404(task_id)
        return jsonify(task.to_dict())

    @app.route("/tasks/<int:task_id>/status", methods=["PATCH"])
    def update_status(task_id: int):
        task = Task.query.get_or_404(task_id)
        data = request.get_json(silent=True) or {}
        try:
            task.status = validate_status(data.get("status"))
        except ValueError as exc:
            abort(400, description=str(exc))
        db.session.commit()
        return jsonify(task.to_dict())

    @app.route("/tasks/<int:task_id>", methods=["DELETE"])
    def delete_task(task_id: int):
        task = Task.query.get_or_404(task_id)
        db.session.delete(task)
        db.session.commit()
        return "", 204


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
