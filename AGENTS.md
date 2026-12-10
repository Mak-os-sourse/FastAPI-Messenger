# Agent Instructions

## About the Project

FastAPI-Messenger is a messenger built with FastAPI and React. Currently, only the backend is being implemented in this repository; the React frontend is not present yet. Do not create a frontend without a separate task.

The backend uses Python 3.13+, FastAPI, asynchronous SQLAlchemy with PostgreSQL, Redis, S3-compatible storage, and Taskiq for background tasks. The code includes an HTTP API, WebSocket messaging, authentication, users, direct and group chats, invitations, notifications, and file processing.

## Project Documentation

- [ROADMAP.md](ROADMAP.md) describes the current project status and planned work.

## Project Structure

```text
src/
├── app/
│   ├── main.py           # FastAPI application entry point
│   ├── api/v1/           # HTTP API: authentication, users, chats
│   ├── core/             # Settings, database, cache, application lifecycle
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── crud/             # Data operations and supporting tools
│   ├── deps/             # API dependencies: authentication, users, chats, files
│   ├── services/         # Application logic, notifications, avatars, security
│   ├── exc/              # Application exceptions
│   ├── aws/              # S3 connections and storage operations
│   ├── tasks/            # Taskiq broker, background tasks, and their services
│   └── websocket/        # WebSocket, routers, dispatcher, and supporting tools
└── tests/
    ├── conftest.py       # Shared fixtures and test connections
    ├── api/v1/           # HTTP API tests
    ├── crud/             # Data operation tests
    ├── services/         # Service tests
    ├── websocket/        # WebSocket tests
    └── factories/        # Test data factories
alembic/                  # Database migrations
alembic.ini               # Alembic configuration
pyproject.toml            # Dependencies and pytest, Ruff, mypy settings
uv.lock                   # Locked dependencies
Makefile                  # Application, worker, and infrastructure commands
docker-compose.yml        # Main infrastructure
docker-compose-test.yml   # Test infrastructure
settings.test.env         # Test environment settings
```

This structure describes the existing code; it is not an instruction to introduce new layers. Preserve existing names and conventions. Do not rename files or entities as a side effect of another task.

## Golden Rules

### 1. Explicit Is Better Than Implicit

- Do not invent requirements, architecture, or expected behavior on the user's behalf.
- Do not write code based on vague wording. If a task is ambiguous, stop and request a concrete specification: what needs to be done, how it should work, the constraints, and the acceptance criteria.
- Before implementation, have a clear plan grounded in the requirements and existing code. If the plan requires choosing unspecified architecture or behavior, get the user's approval first.
- Do not present assumptions as agreed decisions. Similar existing code helps explain the project, but it does not replace missing requirements.

### 2. The Human Controls Dependencies and Task Scope

- Do not manage dependencies on your own: do not install, add, remove, or update packages. Do not modify `pyproject.toml` or `uv.lock` without an explicit instruction.
- If a dependency or tool is missing, inform the user and wait for their decision. Do not use commands that automatically synchronize or install dependencies.
- Do only what was requested. Do not add features, fix adjacent issues, or perform unrelated refactoring without approval.
- Do not change configuration or start or recreate infrastructure without permission.

### 3. Clean Code Must Respect the First Two Rules

- Follow clean code principles: clear names, small cohesive functions, explicit dependencies, minimal duplication, and consistent style.
- Follow the project's existing conventions and tool settings.
- Do not invent interfaces, abstractions, additional layers, or general-purpose solutions for hypothetical future needs without a concrete requirement in the agreed task.
- Clean code principles do not justify expanding the task or making architectural decisions on your own. The first two rules take priority.

## Workflow

### 1. Clarify the Task and Do Only What Is Needed

Read the code relevant to the task. Check whether the requirements are sufficient to implement and verify the result. If not, ask questions before writing code. Form a concrete plan and make the minimum changes within the agreed scope.

### 2. Critically Review the Result

After making changes, ask yourself:

- Which explicit requirement does each change fulfill?
- Which facts from the task and the code support the chosen solution?
- Have any behavior, architecture, interfaces, or extra features been invented?
- Have dependencies, the user's work, or files outside the task scope been affected?
- Have the expected behavior and edge cases been verified?

During review, launch a read-only subagent (for example, the `explore` agent) to independently inspect the diff and relevant code. The subagent must not modify files or run state-changing commands; it may only read files, run read-only commands, and report findings.

A solution without concrete justification grounded in requirements and facts is not valid. Do not leave such code as a completed result: clarify the requirements with the user and agree on the next steps.

### 3. Check the Changes and Run Tests

- Review the diff and run the tests relevant to the task. Run a broader test suite and quality checks when necessary.
- Use the existing environment without installing or updating packages. Example commands from the project root:

  ```sh
  .venv/bin/python -m pytest src/tests
  .venv/bin/ruff check
  .venv/bin/ruff format --check src
  .venv/bin/mypy src
  ```

- For targeted checks, specify a particular test file or directory instead of all of `src/tests`.
- pytest is configured in `pyproject.toml`: sources are loaded from `src`, `pytest-asyncio` is used, and the `TEST` environment variable is set to `true`.
- Tests use PostgreSQL, Redis, and S3. Fixtures create and drop tables and clear Redis. Before running tests, confirm that connections point to an isolated test environment. If this is not confirmed, ask for clarification and do not run potentially destructive checks.
- If tests or checks cannot be run, state the reason explicitly. Do not claim that unverified results have been verified, and do not fix the environment on your own.
- In the final response, state what changed, which checks actually ran, and which limitations remain.
