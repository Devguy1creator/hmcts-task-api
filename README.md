# HMCTS Caseworker Task Management API

A small REST API for HMCTS caseworkers to manage their tasks. Built with **Flask**, **SQLAlchemy**, and **SQLite**, with **pytest** for tests.

This repository is the backend for the HMCTS DTS Developer Technical Test. The companion frontend repository contains a vanilla JavaScript interface that consumes this API.

## Requirements

- Python 3.10 or newer
- pip

## Setup

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run the API

```bash
python app.py
```

The API listens on `http://localhost:5000` and persists data to `tasks.db` in the project root. To change the port set the `PORT` environment variable. To use a different database set `DATABASE_URL` (any SQLAlchemy-compatible URI).

## Run the tests

```bash
pytest -v
```

All tests run against an in-memory SQLite database, so they require no setup and leave nothing behind on disk.

## API endpoints

| Method | Path                       | Description                  | Success status |
| ------ | -------------------------- | ---------------------------- | -------------- |
| POST   | `/tasks`                   | Create a task                | `201`          |
| GET    | `/tasks`                   | List all tasks               | `200`          |
| GET    | `/tasks/{id}`              | Retrieve a task by ID        | `200`          |
| PATCH  | `/tasks/{id}/status`       | Update a task's status       | `200`          |
| DELETE | `/tasks/{id}`              | Delete a task                | `204`          |
| GET    | `/health`                  | Health check                 | `200`          |

### Task fields

| Field         | Type              | Required | Notes                                    |
| ------------- | ----------------- | -------- | ---------------------------------------- |
| `title`       | string            | yes      | Up to 200 characters                     |
| `description` | string            | no       | Free text                                |
| `status`      | string            | yes      | `pending`, `in_progress`, `completed`    |
| `due_date`    | string (ISO 8601) | yes      | e.g. `2026-06-20T17:00:00`               |

### Example: create a task

Request:

```http
POST /tasks
Content-Type: application/json

{
  "title": "Review case file 123",
  "description": "Initial review and triage",
  "status": "pending",
  "due_date": "2026-06-20T17:00:00"
}
```

Response (`201 Created`):

```json
{
  "id": 1,
  "title": "Review case file 123",
  "description": "Initial review and triage",
  "status": "pending",
  "due_date": "2026-06-20T17:00:00",
  "created_at": "2026-06-11T10:42:11.123456"
}
```

### Example: update a task's status

```http
PATCH /tasks/1/status
Content-Type: application/json

{
  "status": "in_progress"
}
```

### Error responses

Errors are returned as JSON with an `error` field:

```json
{ "error": "title is required" }
```

| Status | Meaning                                       |
| ------ | --------------------------------------------- |
| `400`  | Invalid request body, missing or bad fields   |
| `404`  | Task not found                                |
| `405`  | HTTP method not allowed on this path          |

## Design notes

- **Application factory.** `create_app()` allows the test suite to inject an in-memory database without polluting global state.
- **Validation.** Title, status, and due date are validated explicitly; status is constrained to a fixed vocabulary; due date must be valid ISO 8601.
- **Errors.** A small set of error handlers convert HTTP errors into a consistent JSON shape.
- **CORS.** Enabled so the frontend can be served from a different origin in local development.
- **Persistence.** SQLite was chosen for zero-setup persistence; the same code runs unchanged against Postgres or MySQL by swapping `DATABASE_URL`.

## Possible next steps if extending

- Authentication and authorisation (e.g. JWT) so each caseworker only sees their own tasks
- Pagination, sorting, and filtering on `GET /tasks`
- An audit log for status changes
- OpenAPI specification served at `/docs`
- Containerisation via Docker and deployment to a cloud provider
