import logging
import re
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from typing import List, Optional
from threading import RLock
import os

logger = logging.getLogger("app")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-5s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

DEFAULT_PORT = 8080


class User(BaseModel):
    id: int
    name: str
    email: str
    role: str


class Task(BaseModel):
    id: int
    title: str
    status: str
    userId: int


class UsersResponse(BaseModel):
    users: List[User]
    count: int


class TasksResponse(BaseModel):
    tasks: List[Task]
    count: int


class UsersStats(BaseModel):
    total: int


class TasksStats(BaseModel):
    total: int
    pending: int
    inProgress: int
    completed: int


class StatsResponse(BaseModel):
    users: UsersStats
    tasks: TasksStats


class CreateUserRequest(BaseModel):
    name: str
    email: str
    role: str

    @field_validator("name", "email", "role")
    @classmethod
    def must_not_be_blank(cls, v: str, info) -> str:
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} must not be empty")
        return v.strip()

    @field_validator("email")
    @classmethod
    def must_be_valid_email(cls, v: str) -> str:
        pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
        if not re.match(pattern, v.strip()):
            raise ValueError("Invalid email format")
        return v.strip()


VALID_TASK_STATUSES = {"pending", "in-progress", "completed"}


class CreateTaskRequest(BaseModel):
    title: str
    status: str
    userId: int

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("title must not be empty")
        return v.strip()

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, v: str) -> str:
        if v not in VALID_TASK_STATUSES:
            raise ValueError(
                f"status must be one of: {', '.join(sorted(VALID_TASK_STATUSES))}"
            )
        return v


class HealthResponse(BaseModel):
    status: str
    message: str


class DataStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._users: List[User] = [
            User(id=1, name="John Doe", email="john@example.com", role="developer"),
            User(id=2, name="Jane Smith", email="jane@example.com", role="designer"),
            User(id=3, name="Bob Johnson", email="bob@example.com", role="manager"),
        ]
        self._tasks: List[Task] = [
            Task(id=1, title="Implement authentication", status="pending", userId=1),
            Task(id=2, title="Design user interface", status="in-progress", userId=2),
            Task(id=3, title="Review code changes", status="completed", userId=3),
        ]

    def get_users(self) -> List[User]:
        with self._lock:
            return list(self._users)

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        with self._lock:
            for user in self._users:
                if user.id == user_id:
                    return user
        return None

    def create_user(self, name: str, email: str, role: str) -> User:
        with self._lock:
            if any(u.email.lower() == email.lower() for u in self._users):
                raise ValueError(f"A user with email '{email}' already exists")
            max_id = max((u.id for u in self._users), default=0)
            user = User(id=max_id + 1, name=name, email=email, role=role)
            self._users.append(user)
            return user

    def create_task(self, title: str, status: str, user_id: int) -> Task:
        with self._lock:
            if not any(u.id == user_id for u in self._users):
                raise ValueError(f"User with id {user_id} does not exist")
            if any(
                t.title.lower() == title.lower() and t.userId == user_id
                for t in self._tasks
            ):
                raise ValueError(
                    f"A task with title '{title}' already exists for this user"
                )
            max_id = max((t.id for t in self._tasks), default=0)
            task = Task(id=max_id + 1, title=title, status=status, userId=user_id)
            self._tasks.append(task)
            return task

    def get_tasks(self, status: str = "", user_id: str = "") -> List[Task]:
        with self._lock:
            filtered: List[Task] = []
            for task in self._tasks:
                match_status = not status or task.status == status
                match_user_id = True
                if user_id:
                    try:
                        uid = int(user_id)
                        match_user_id = task.userId == uid
                    except ValueError:
                        match_user_id = False
                if match_status and match_user_id:
                    filtered.append(task)
            return filtered

    def get_stats(self) -> StatsResponse:
        with self._lock:
            users_total = len(self._users)
            tasks_total = len(self._tasks)
            pending = in_progress = completed = 0
            for task in self._tasks:
                if task.status == "pending":
                    pending += 1
                elif task.status == "in-progress":
                    in_progress += 1
                elif task.status == "completed":
                    completed += 1

            return StatsResponse(
                users=UsersStats(total=users_total),
                tasks=TasksStats(
                    total=tasks_total,
                    pending=pending,
                    inProgress=in_progress,
                    completed=completed,
                ),
            )


store = DataStore()
app = FastAPI(title="Python Backend Test Project")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        field = err["loc"][-1] if err.get("loc") else "unknown"
        errors.append(f"{field}: {err['msg']}")
    return JSONResponse(
        status_code=400,
        content={"detail": "; ".join(errors)},
    )


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        logger.error(
            "%s %s  500  %.1fms  (unhandled exception)",
            request.method,
            request.url.path,
            duration_ms,
            exc_info=True,
        )
        raise

    duration_ms = (time.perf_counter() - start) * 1000
    log = logger.warning if response.status_code >= 400 else logger.info
    log(
        "%s %s  %d  %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", message="Python backend is running")


@app.get("/api/users", response_model=UsersResponse)
async def get_users() -> UsersResponse:
    users = store.get_users()
    return UsersResponse(users=users, count=len(users))


@app.get("/api/users/{user_id}", response_model=User)
async def get_user_by_id(user_id: int) -> User:
    user = store.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/api/users", response_model=User, status_code=201)
async def create_user(body: CreateUserRequest) -> User:
    try:
        return store.create_user(name=body.name, email=body.email, role=body.role)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/tasks", response_model=TasksResponse)
async def get_tasks(status: str = "", userId: str = "") -> TasksResponse:  # noqa: N803
    tasks = store.get_tasks(status=status, user_id=userId)
    return TasksResponse(tasks=tasks, count=len(tasks))


@app.post("/api/tasks", response_model=Task, status_code=201)
async def create_task(body: CreateTaskRequest) -> Task:
    try:
        return store.create_task(
            title=body.title, status=body.status, user_id=body.userId
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/stats", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    return store.get_stats()


def get_port() -> int:
    port_str = os.getenv("PORT", str(DEFAULT_PORT))
    try:
        return int(port_str)
    except ValueError:
        return DEFAULT_PORT


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=get_port(), reload=False)
