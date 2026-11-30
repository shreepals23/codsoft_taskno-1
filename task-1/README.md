# Student Record Management API

REST backend built with **Django 5.2 + Django REST Framework**.
Manages Students, Courses and Enrollments with validation, search, filtering, sorting and pagination.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations records
python manage.py migrate
python manage.py test            # run tests
python manage.py runserver
```
Docker: `docker build -t student-api . && docker run -p 8000:8000 student-api`
MySQL: set `DB_ENGINE=mysql` and the `DB_*` vars (see `.env.example`), install `mysqlclient`.

## Structure
```
config/     settings (env-driven), root urls, wsgi
records/    models, serializers (validation), filters, views, pagination, exception handler, tests
```

## Endpoints (base `/api/v1/`)
| Resource | Methods |
|---|---|
| `students/`, `students/{id}/` | GET (list/detail), POST, PUT, PATCH, DELETE |
| `courses/`, `courses/{id}/` | same |
| `enrollments/`, `enrollments/{id}/` | same |
| `students/{id}/enrollments/` | GET |
| `courses/{id}/enrollments/` | GET |
| `/health/` | GET |

## Query parameters
- Search: `?search=asha`
- Filter: `?last_name=kumar&is_active=true&born_after=2000-01-01`, `?credits_min=3`, `?status=enrolled&course=1`
- Sort: `?ordering=-created_at` (comma-separate for multiple)
- Paginate: `?page=2&page_size=25` (default 10, max 100)

## Business rules
- Email unique (case-insensitive); names have no digits; DOB in the past
- Course code upper-cased, unique; credits 1-10
- One enrollment per student per course; no enrolling inactive students; course capacity enforced
- Grade (0-100) only on `completed` enrollments
- Course with enrollments cannot be deleted (409)

## Status codes
200 OK, 201 Created, 204 No Content, 400 validation, 404 not found, 405 method not allowed, 409 conflict.

Errors share one shape:
```json
{"error": {"status": 400, "code": "invalid", "message": "Invalid input data.", "details": {"email": ["..."]}}}
```

## Next steps for production
JWT authentication/permissions, rate limiting, `select_for_update` on enrollment capacity check, CI pipeline, Swagger (drf-spectacular).
