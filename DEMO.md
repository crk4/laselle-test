# Python Developer Test Project - Demo

## Architecture

```
React Frontend (port 5173)
    ↓
Node.js Backend (port 3000) – API Gateway
    ↓
Python Backend (port 8080) – Data Source (FastAPI)
```

---

## 1. Dashboard Overview

The main dashboard displays health status, aggregate statistics (total users, tasks by status), the users list, and the tasks list with filter buttons.

![Dashboard Overview](docs/images/01-dashboard.png)

---

## 2. Create User & Create Task Forms

The **Add New User** form (name, email, role) and the **Add New Task** form (title, status, assign to user). Both forms validate input and show success/error feedback that auto-dismisses after 3 seconds.

![Create Forms](docs/images/02-create-forms.png)

---

## 3. Health Check Endpoint

The Node.js gateway health endpoint (`localhost:3000/health`) confirms both the Node.js backend and the Python backend are running.

![Health Check](docs/images/03-health-check.png)

---

## 4. Structured Request Logging

The Python backend logs every HTTP request with method, path, status code, and response time in milliseconds.

![Request Logging](docs/images/04-request-logging.png)

---

## Implemented Features

| # | Requirement | Status |
|---|---|---|
| 2.1 | POST /api/users - Create user with validation | Done |
| 2.2 | POST /api/tasks - Create task with status & userId validation | Done |
| 2.4 | Structured request logging middleware | Done |

---

## Technical Implementation

### POST `/api/users` - Create User

**Request Body:**

```json
{
  "name": "Alice Williams",
  "email": "alice@example.com",
  "role": "developer"
}
```

**Success Response** (201 Created):

```json
{
  "id": 4,
  "name": "Alice Williams",
  "email": "alice@example.com",
  "role": "developer"
}
```

**Validation (Pydantic + Custom):**

| Rule | Error (400) |
|---|---|
| Missing `name`, `email`, or `role` | `name: Field required; email: Field required` |
| Empty or blank field value | `name: Value error, name must not be empty` |
| Invalid email format | `email: Value error, Invalid email format` |
| Duplicate email (case-insensitive) | `A user with email 'alice@example.com' already exists` |

**Implementation Details:**

- `CreateUserRequest` Pydantic model with `@field_validator` for blank-check and email regex
- `DataStore.create_user()` checks for duplicate email (case-insensitive) before inserting
- Auto-generates unique ID by incrementing from the max existing ID
- Thread-safe via `RLock`
- `RequestValidationError` handler converts FastAPI's default 422 to 400 with readable messages

**Files Changed:**

| Layer | File | Change |
|---|---|---|
| Python Backend | `python-backend/app/main.py` | Added `CreateUserRequest` model, `DataStore.create_user()`, `POST /api/users` endpoint, validation exception handler |
| Node.js Gateway | `node-backend/utils/httpClient.js` | Added `detail` field extraction for FastAPI error responses; handles array-of-objects format for validation errors |
| React Frontend | `react-frontend/src/services/api.js` | Added `createUser()` API function |
| React Frontend | `react-frontend/src/components/CreateUserForm.jsx` | New form component with name, email, role fields, client-side validation, success/error feedback with 3s auto-dismiss |
| React Frontend | `react-frontend/src/App.jsx` | Integrated `CreateUserForm`, added `handleCreateUser` handler that refreshes user list and stats after creation |

---

### POST `/api/tasks` - Create Task

**Request Body:**

```json
{
  "title": "Write unit tests",
  "status": "pending",
  "userId": 1
}
```

**Success Response** (201 Created):

```json
{
  "id": 4,
  "title": "Write unit tests",
  "status": "pending",
  "userId": 1
}
```

**Validation (Pydantic + Custom):**

| Rule | Error (400) |
|---|---|
| Missing `title`, `status`, or `userId` | `status: Field required; userId: Field required` |
| Empty or blank title | `title: Value error, title must not be empty` |
| Invalid status value | `status: Value error, status must be one of: completed, in-progress, pending` |
| `userId` does not exist | `User with id 999 does not exist` |
| Duplicate title for same user (case-insensitive) | `A task with title 'Write unit tests' already exists for this user` |

**Implementation Details:**

- `CreateTaskRequest` Pydantic model with `@field_validator` for blank-check and status enum validation
- `DataStore.create_task()` validates userId exists and checks for duplicate title+userId before inserting
- Same title is allowed for different users
- Auto-generates unique ID by incrementing from the max existing ID
- Thread-safe via `RLock`

**Files Changed:**

| Layer | File | Change |
|---|---|---|
| Python Backend | `python-backend/app/main.py` | Added `CreateTaskRequest` model, `DataStore.create_task()`, `POST /api/tasks` endpoint |
| React Frontend | `react-frontend/src/services/api.js` | Added `createTask()` API function |
| React Frontend | `react-frontend/src/components/CreateTaskForm.jsx` | New form component with title, status dropdown, user assignment dropdown, client-side validation, success/error feedback with 3s auto-dismiss |
| React Frontend | `react-frontend/src/App.jsx` | Integrated `CreateTaskForm`, added `handleCreateTask` handler that refreshes task list and stats after creation |

---

### Structured Request Logging (Middleware)

**Log Format:**

```
2026-04-08 10:24:33  INFO   GET /api/users  200  0.6ms
2026-04-08 10:24:33  WARNING  POST /api/tasks  400  2.0ms
```

**Implementation Details:**

- FastAPI `@app.middleware("http")` wraps every request
- Logs: HTTP method, request path, response status code, duration in milliseconds
- 2xx/3xx responses logged at `INFO` level
- 4xx/5xx responses logged at `WARNING` level
- Unhandled exceptions logged at `ERROR` with full traceback
- Configured via Python `logging` module with consistent timestamp format
