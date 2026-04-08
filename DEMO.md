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

## API Endpoints (Implemented)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/users` | Create a new user |
| POST | `/api/tasks` | Create a new task |

## Validation Rules

**Create User** (`POST /api/users`):
- `name`, `email`, `role` are required and non-empty
- `email` must be a valid email format

**Create Task** (`POST /api/tasks`):
- `title` is required and non-empty
- `status` must be one of: `pending`, `in-progress`, `completed`
- `userId` must reference an existing user
