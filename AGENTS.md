# AGENTS.md

## Project Overview

**Numo** is a personal expense tracking application. It allows users to record and manage their financial activity, including debits (expenses) and credits (income).

The system is designed as a full-stack application with a REST API backend and a modern frontend.

---

## Tech Stack

### Backend

- Python 3.11 - https://www.python.org/
- Flask (REST API) - https://flask.palletsprojects.com/
- flask-cors (Cross-Origin Resource Sharing)
- SQLAlchemy (ORM) - https://www.sqlalchemy.org/
- Marshmallow (Data validation) - https://marshmallow.readthedocs.io/en/latest/
- SQLite (database) - https://sqlite.org/
- Gunicorn (WSGI server, installed for production; not used by the dev container) - https://gunicorn.org/
- pytest (testing framework) - https://docs.pytest.org/
- pytest-flask (Flask testing) - https://pypi.org/project/pytest-flask/
- pytest-cov (coverage reporting) - https://pypi.org/project/pytest-cov/
- factory-boy (test data generation) - https://factoryboy.readthedocs.io/en/stable/

### Frontend

- React - https://react.dev/
- TypeScript - https://www.typescriptlang.org/
- Vite (build tool) - https://vite.dev/
- Tailwind CSS (styling) - https://tailwindcss.com/
- shadcn/ui (UI components) - https://ui.shadcn.com/
- lucide-react (icons) - https://lucide.dev/guide/react/
- Tanstack (tables) - https://tanstack.com/table/v8/docs/guide/filters

### Infrastructure

- Docker
- docker-compose

---

## Architecture

- The backend exposes a REST API.
- The frontend consumes the API.
- The backend runs inside a Docker container and listens on port `8080`.
- SQLite is used as the database for simplicity and local development.

---

## Development Environment

- The project is containerized using Docker.
- Services are orchestrated using docker-compose.
- The backend container runs the Flask development server (`flask --app wsgi:app run`), not Gunicorn.
- Flask-CORS is configured to allow requests from localhost:3000 and localhost:5173 (Vite/React dev servers).
- Backend port is configurable via `BACKEND_PORT` environment variable (default: 8080).
- Allowed origins for CORS are configurable via `ALLOWED_ORIGINS` environment variable.

### Dependencies Organization

- **requirements.txt** - Production dependencies only
- **requirements-dev.txt** - Development/testing dependencies only
- Dockerfile installs both files for complete functionality during development

---

## Database Schema

See [backend/app/models/SCHEMA.md](backend/app/models/SCHEMA.md) for complete database schema documentation.

---

## API Documentation

- **OpenAPI Specification**: See `numo.yml` for complete API specification (OpenAPI 3.0.0 format)
- The OpenAPI specification documents all 5 resources (Categories, Concepts, Places, Debits, Credits) plus the system endpoints (`/version`, `/auth/verify`)
- **IMPORTANT**: Whenever the API is modified (new endpoints, schema changes, status code changes), the `numo.yml` file MUST be updated to reflect these changes
- The specification includes request/response examples, validation rules, and error responses

---

## Documentation References

### Data Layer

- **Database Schema**: [backend/app/models/SCHEMA.md](backend/app/models/SCHEMA.md) - Complete schema documentation for all tables
- **Validation Schemas**: [backend/app/http/validation/](backend/app/http/validation/) - Marshmallow validation schemas for request/response handling

### Testing & Fixtures

- **Test Suite**: [backend/tests/](backend/tests/) - Comprehensive pytest test suite (120+ tests) achieving 80%+ code coverage
- **Test Fixtures**: [backend/tests/conftest.py](backend/tests/conftest.py) - Pytest fixtures for all models
- **Factory Helpers**: [backend/tests/factories/](backend/tests/factories/) - Factory-boy fixtures for test data generation

---

## Naming Conventions

- Use `snake_case` for database fields.
- Use `_at` suffix for timestamps (e.g., `credited_at`, `expensed_at`).
- Use plural resource names in database tables (e.g., `debits`, `credits`, `categories`).
- Keep naming consistent between backend and frontend when possible.

---

## API Guidelines

- Follow REST conventions.
- Use JSON for request/response bodies.
- Use proper HTTP status codes (201 for POST, 200 for GET/PUT, 204 for DELETE, 400/404/409 for errors).
- Keep endpoints resource-oriented (e.g., `/debits`, `/credits`, `/categories`).
- Use Marshmallow schemas for request validation.
- Always update `numo.yml` OpenAPI specification when making API changes.

---

## Authentication (Session Cookie + Basic Auth)

The API uses [Flask-HTTPAuth](https://flask-httpauth.readthedocs.io/en/latest/) and accepts two authentication methods on every protected endpoint:

- **Session cookie** (frontend): `POST /auth/login` sets the `numo_session` cookie (signed Flask session, `HttpOnly`, `SameSite=Lax`, `Secure` unless `APP_ENV=development`)
- **HTTP Basic Auth** (cURL/scripts): `Authorization: Basic ...` header. If present, it takes precedence over the cookie

### Backend Implementation

- **Credentials**: Stored in environment variables `NUMO_USERNAME` and `NUMO_PASSWORD` (defaults: both `admin`)
- **Auth Module**: [backend/app/http/auth.py](backend/app/http/auth.py) - Credential verification (constant-time) and session helpers
- **Verification**: `@auth.verify_password` validates Basic Auth credentials or, when there is no `Authorization` header, the session cookie
- **Session**: Stores only the username and a fingerprint of the configured credentials (never the password). Changing `NUMO_USERNAME`/`NUMO_PASSWORD` or `NUMO_SECRET_KEY` invalidates all sessions
- **CSRF**: Cookie-authenticated `POST`/`PUT`/`PATCH`/`DELETE` requests must carry an `Origin` header listed in `ALLOWED_ORIGINS`, otherwise they get 401
- **Auth Endpoints**: `POST /auth/login`, `POST /auth/logout` (public) and `GET /auth/verify` (protected) in [backend/app/routes/system.py](backend/app/routes/system.py)
- **Protection**: All endpoints except `GET /version`, `POST /auth/login` and `POST /auth/logout` are protected with `@auth.login_required`
- **Public Endpoint**: `GET /version` (health check) remains public for monitoring

### Frontend Implementation

- **AuthContext**: [frontend/src/contexts/AuthContext.tsx](frontend/src/contexts/AuthContext.tsx) - Exposes `status` (`loading`/`authenticated`/`unauthenticated`/`disconnected`), `username`, `login()` and `logout()`
- **LoginModal**: [frontend/src/components/Auth/LoginModal.tsx](frontend/src/components/Auth/LoginModal.tsx) - Modal form for credential entry
- **API Client**: [frontend/src/services/apiClient.ts](frontend/src/services/apiClient.ts) - Sends every request with `credentials: 'include'` so the browser attaches the cookie
- **Credentials Storage**: None. The frontend **never stores credentials** (no localStorage/sessionStorage); the session lives in the `HttpOnly` cookie, which JavaScript cannot read

### Usage

1. **First Load**: Frontend calls `GET /auth/verify`; with a valid cookie the user goes straight to the app
2. **Login**: Otherwise the LoginModal is shown and posts the credentials to `POST /auth/login`
3. **Requests**: The browser sends the session cookie automatically
4. **401 Handling**: Any 401 (expired session, changed password) sends the user back to the LoginModal
5. **Logout**: "Cerrar sesión" in the header menu calls `POST /auth/logout`

### Environment Variables

```bash
# Backend
NUMO_USERNAME=admin          # Username (default: admin)
NUMO_PASSWORD=secret123      # Password (default: admin)
NUMO_SECRET_KEY=...          # Signs the session cookie. If unset, a random key is used and sessions are lost on restart
NUMO_SESSION_DAYS=30         # Session lifetime in days (default: 30)
```

### Testing with cURL

```bash
# Without auth → 401 Unauthorized
curl http://localhost:8080/debits

# With valid auth → 200 OK
curl -H "Authorization: Basic $(echo -n 'admin:secret123' | base64)" http://localhost:8080/debits

# Session cookie (what the frontend does)
curl -c cookies.txt -H 'Content-Type: application/json' -d '{"username":"admin","password":"secret123"}' http://localhost:8080/auth/login
curl -b cookies.txt http://localhost:8080/debits

# Health check (no auth required)
curl http://localhost:8080/version
```

---

## Frontend Guidelines

- Use functional React components.
- Prefer TypeScript types/interfaces for all data structures.
- Use Tailwind for styling (avoid custom CSS unless necessary).
- Use shadcn/ui components when possible.
- Use lucide-react for icons.

---

## Database Schema Changes

When modifying SQLAlchemy models that alter the database structure, you **MUST** document all changes in [backend/app/models/DB_CHANGES.md](backend/app/models/DB_CHANGES.md):

### Process for Database Changes

1. **Modify the SQLAlchemy model** in the appropriate file under `backend/app/models/`
2. **Document the change** in `DB_CHANGES.md`:
   - Include the date (YYYY-MM-DD)
   - Describe the change in plain English
   - Provide the exact SQL query needed
   - Include the migration command (typically `docker-compose down -v && docker-compose up -d --build`)
   - List all files modified across the codebase
3. **Update related files**:
   - OpenAPI specification (`numo.yml`)
   - Schema documentation (`backend/app/models/SCHEMA.md`)
   - Validation schemas if needed
   - Controller routes if needed
4. **Add/update tests** to cover the new behavior
5. **Recreate the database** using docker-compose with `-v` flag to clear volumes

### SQL Migration Notes

- **SQLite limitation**: Cannot use `ALTER COLUMN` to change constraints. Solution: recreate the table with new structure
- **SQLite table recreation pattern**:
  1. Create new table with updated schema (`CREATE TABLE table_new (...)`)
  2. Copy data from old table (`INSERT INTO table_new SELECT * FROM table`)
  3. Drop old table (`DROP TABLE table`)
  4. Rename new table (`ALTER TABLE table_new RENAME TO table`)
  5. Wrap entire migration in `BEGIN/COMMIT` transaction
- Document migrations in `DB_CHANGES.md` with:
  - Date (YYYY-MM-DD)
  - Complete sqlite3 command with SQL migration script wrapped in a transaction
  - Example format:

    ````
    **2026-06-03**

    ```sql
    sqlite3 numo.db "
    BEGIN;
    CREATE TABLE table_new (...);
    INSERT INTO table_new SELECT * FROM table;
    DROP TABLE table;
    ALTER TABLE table_new RENAME TO table;
    COMMIT;
    "
    ````

    ```

    ```

  - After committing, recreate the database: `docker-compose down -v && docker-compose up -d --build`
- Test migrations thoroughly before considering them complete

### Example

See `backend/app/models/DB_CHANGES.md` for the complete example of making `debit.place_id` nullable.

---

## Notes for AI Assistants

- Prefer simple, maintainable solutions over complex abstractions.
- Keep the project lightweight (avoid unnecessary dependencies).
- Follow existing patterns in the codebase before introducing new ones.
- Ensure consistency in naming and structure across backend and frontend.
- **Always update `numo.yml` OpenAPI specification when modifying API endpoints, schemas, or status codes**.
- **Always document database changes in `backend/app/models/DB_CHANGES.md` when modifying models**.
- Run the test suite with `docker-compose exec -T backend pytest tests/ -v --cov=app` to verify changes.
- Aim for maintaining 80%+ code coverage with comprehensive test cases.
