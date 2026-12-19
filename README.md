# Healthcare Backend API

A Django REST Framework API for registering users, managing patient and doctor records, and associating doctors with patients. Authentication for protected API operations uses JSON Web Tokens (JWT).

## Features

- Email-based user registration and JWT login.
- Patient CRUD operations, restricted to the authenticated patient's owner.
- Authenticated doctor directory and creation.
- Doctor updates and deletion restricted to the user who created the doctor.
- Patient-doctor assignments with a database uniqueness constraint for each patient/doctor pair.
- PostgreSQL database configuration through environment variables.

## Technology stack

- Python
- Django
- Django REST Framework
- PostgreSQL with psycopg
- SimpleJWT
- python-decouple

Exact dependency versions are listed in [`requirements.txt`](requirements.txt).

## Project structure

```text
.
├── accounts/       # Custom user model, registration, and JWT login
├── config/         # Django settings and project URL configuration
├── doctors/        # Doctor model, serializer, views, and routes
├── mappings/       # Patient-doctor mapping model, serializer, views, and routes
├── patients/       # Patient model, serializer, views, and routes
├── manage.py
├── requirements.txt
└── .gitignore
```

Each app also contains an initial migration.

## Installation on Windows

### 1. Open a terminal in the project directory

```powershell
cd C:\path\to\heathcarebackend
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, you can allow scripts for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Create a PostgreSQL database

Ensure PostgreSQL is installed and its service is running. Open `psql` as a PostgreSQL administrator:

```powershell
psql -U postgres
```

Run SQL like the following, replacing the sample username and password with local values:

```sql
CREATE USER healthcare_user WITH PASSWORD 'replace-with-a-local-password';
CREATE DATABASE healthcare_db OWNER healthcare_user;
```

Exit `psql` with `\q`.

### 5. Configure environment variables

Create a `.env` file in the project root. The following values are placeholders; replace the database values to match your local PostgreSQL setup. Do not commit real credentials or secret keys.

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DEBUG=True
DB_NAME=healthcare_db
DB_USER=healthcare_user
DB_PASSWORD=replace-with-a-local-password
DB_HOST=127.0.0.1
DB_PORT=5432
```

`SECRET_KEY`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` are required by the current settings. `DB_HOST` and `DB_PORT` default to `127.0.0.1` and `5432`, respectively. The settings currently default `DEBUG` to `True`; configure it appropriately outside local development.

### 6. Apply migrations

```powershell
python manage.py migrate
python manage.py showmigrations
```

### 7. Start the development server

```powershell
python manage.py runserver
```

The local API base URL is `http://127.0.0.1:8000`. The Django admin route is `/admin/`; create an admin user if you need to use it:

```powershell
python manage.py createsuperuser
```

## Authentication

Registration and login are under `/api/auth/`. Registration and login do not require a bearer token. Other API endpoints require authentication.

1. Register with `POST /api/auth/register/` using `name`, `email`, and `password`. Registration enforces Django's configured password validators, including the minimum length, common-password, numeric-password, and user-attribute similarity checks.
2. Log in with `POST /api/auth/login/` using `email` and `password`.
3. Use the returned access token in protected requests:

```http
Authorization: Bearer <access-token>
```

The login endpoint returns both `access` and `refresh` tokens. No refresh-token URL is configured in the current project.

## API endpoints

All paths below are relative to `http://127.0.0.1:8000`. Except for registration and login, requests require a valid JWT bearer token.

### Accounts

| Method | Path | Behavior |
| --- | --- | --- |
| `POST` | `/api/auth/register/` | Register a user. |
| `POST` | `/api/auth/login/` | Obtain an access and refresh token pair. |

Registration request:

```json
{
  "name": "Example User",
  "email": "user@example.test",
  "password": "replace-with-a-password"
}
```

Successful registration returns the user name and email; the password is write-only and is not included in the response.

Example registration response:

```json
{
  "name": "Example User",
  "email": "user@example.test"
}
```

### Patients

| Method | Path | Behavior |
| --- | --- | --- |
| `GET` | `/api/patients/` | List patients created by the authenticated user. |
| `POST` | `/api/patients/` | Create a patient owned by the authenticated user. |
| `GET` | `/api/patients/<pk>/` | Retrieve an owned patient. |
| `PUT`, `PATCH` | `/api/patients/<pk>/` | Update an owned patient. |
| `DELETE` | `/api/patients/<pk>/` | Delete an owned patient. |

Writable patient fields are `name`, `age`, `gender`, `address`, `phone`, and optional `medical_history`. `id`, `created_by`, `created_at`, and `updated_at` are read-only; ownership is set from the authenticated user.

### Doctors

| Method | Path | Behavior |
| --- | --- | --- |
| `GET` | `/api/doctors/` | List all doctors. |
| `POST` | `/api/doctors/` | Create a doctor owned by the authenticated user. |
| `GET` | `/api/doctors/<pk>/` | Retrieve a doctor. |
| `PUT`, `PATCH` | `/api/doctors/<pk>/` | Update a doctor created by the authenticated user. |
| `DELETE` | `/api/doctors/<pk>/` | Delete a doctor created by the authenticated user. |

All doctor endpoints require authentication. The list and retrieve views are not filtered by creator, so authenticated users can view all doctors. Writable fields are `name`, `specialization`, `email`, `phone`, and `experience_years` (default `0`). `id`, timestamps, and `created_by` are read-only.

### Patient-doctor mappings

| Method | Path | Behavior |
| --- | --- | --- |
| `GET` | `/api/mappings/` | Return mappings for patients owned by the authenticated user (`200`). |
| `POST` | `/api/mappings/` | Assign a doctor to a patient owned by the authenticated user (`201`). |
| `GET` | `/api/mappings/<id>/` | Treat `id` as a patient ID and return that patient's assigned doctors (`200`), if the patient belongs to the authenticated user. |
| `DELETE` | `/api/mappings/<id>/` | Treat `id` as a mapping ID and delete the mapping only if its patient belongs to the authenticated user (`204`). |

The `GET` and `DELETE` detail operations intentionally share the same URL pattern; `id` has a different meaning for each method. A mapping request accepts `patient` and `doctor` IDs. `assigned_by` is read-only and set by the server. The doctor does not have to have been created by the user making the assignment. Duplicate assignments and invalid foreign-key IDs are rejected with HTTP 400. The database also enforces uniqueness for each patient/doctor pair.

Duplicate assignments return HTTP `400`. After deleting the last mapping, the mapping-list endpoint returns HTTP `200` with an empty JSON array (`[]`).

## Example requests and responses

### Login

```json
{
  "email": "user@example.test",
  "password": "replace-with-a-password"
}
```

Response shape (token values are placeholders):

```json
{
  "refresh": "<refresh-token>",
  "access": "<access-token>"
}
```

### Create a patient

```json
{
  "name": "Example Patient",
  "age": 42,
  "gender": "unspecified",
  "address": "Example address",
  "phone": "000-000-0000",
  "medical_history": ""
}
```

The response contains the patient fields plus server-generated `id`, `created_by`, `created_at`, and `updated_at`.

Example patient response:

```json
{
  "id": 1,
  "name": "Example Patient",
  "age": 42,
  "gender": "unspecified",
  "address": "Example address",
  "phone": "000-000-0000",
  "medical_history": "",
  "created_at": "2026-01-01T10:00:00+05:30",
  "updated_at": "2026-01-01T10:00:00+05:30",
  "created_by": 1
}
```

### Assign a doctor to a patient

```json
{
  "patient": 1,
  "doctor": 2
}
```

The response contains `id`, `patient`, `doctor`, `assigned_by`, and `created_at`. The IDs above are examples; use existing records accessible in your database.

Example mapping response:

```json
{
  "id": 1,
  "patient": 1,
  "doctor": 2,
  "assigned_by": 1,
  "created_at": "2026-01-01T10:00:00+05:30"
}
```

## Error handling and validation

- Invalid serializer input, invalid foreign-key IDs, and duplicate patient-doctor assignments return HTTP `400` with field or non-field error details.
- Unauthenticated requests to protected endpoints are rejected with HTTP `401`.
- Missing or non-owned patient and mapping detail records return HTTP `404` through the owner-filtered querysets/lookups.
- Attempts to update or delete another user's doctor return HTTP `403`.
- Registration requires a name, a valid unique email, and a password that passes the configured Django password validators.
- Patient age and doctor experience years are non-negative integer fields; doctor email addresses and user email addresses are unique.
- Standard Django REST Framework errors are used; no project-specific global error response format is configured.

## Security notes

- JWT authentication is configured as the default DRF authentication mechanism, and protected views require an authenticated user.
- Patient records and mapping operations are scoped by patient ownership.
- Doctor create operations assign the authenticated user as creator; only that creator may update or delete the doctor.
- User passwords are stored through Django's password hashing APIs.
- `.env` files and virtual environments are excluded by `.gitignore`.
- `SECRET_KEY` must be supplied through the environment; no committed fallback is used. The current settings default `DEBUG=True` and only allow local hosts. Review these settings before any non-local deployment; production deployment configuration is not included in this repository.

## API testing with `curl.exe` on Windows

Use `curl.exe` explicitly in PowerShell. Replace placeholder values and IDs with your own local test data. These examples do not contain real credentials or tokens.

Register:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/auth/register/ -H "Content-Type: application/json" --data-raw '{"name":"Example User","email":"user@example.test","password":"replace-with-a-password"}'
```

Login:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/auth/login/ -H "Content-Type: application/json" --data-raw '{"email":"user@example.test","password":"replace-with-a-password"}'
```

List the authenticated user's patients:

```powershell
curl.exe http://127.0.0.1:8000/api/patients/ -H "Authorization: Bearer <access-token>"
```

Create a doctor:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/doctors/ -H "Authorization: Bearer <access-token>" -H "Content-Type: application/json" --data-raw '{"name":"Example Doctor","specialization":"General Practice","email":"doctor@example.test","phone":"000-000-0000","experience_years":5}'
```

Create a mapping:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/mappings/ -H "Authorization: Bearer <access-token>" -H "Content-Type: application/json" --data-raw '{"patient":1,"doctor":2}'
```

List mappings:

```powershell
curl.exe http://127.0.0.1:8000/api/mappings/ -H "Authorization: Bearer <access-token>"
```

List doctors assigned to patient `2`:

```powershell
curl.exe http://127.0.0.1:8000/api/mappings/2/ -H "Authorization: Bearer <access-token>"
```

Delete mapping `1`:

```powershell
curl.exe -X DELETE http://127.0.0.1:8000/api/mappings/1/ -H "Authorization: Bearer <access-token>"
```

## Repository safety and verification

The current `.gitignore` excludes `.env` and `.env.*`, `venv/`, `.venv/`, Python cache/compiled files, `db.sqlite3`, and common VS Code, IDE, and OS metadata. Keep real environment files, credentials, and tokens out of version control.

Useful local verification commands:

```powershell
python manage.py check
python manage.py showmigrations
python -m pip check
```

## Future improvements

- Add a token refresh route if clients need refresh-token renewal.
- Move production-specific settings (secret key, debug mode, allowed hosts, and database configuration) into deployment-safe environment configuration.
- Add API schema/documentation tooling and CI checks.
