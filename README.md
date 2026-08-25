# CodeAlpha Task 3 — Project Management Tool

A polished Trello/Asana-inspired collaborative project management web app built with:

- Python + Flask
- SQLite
- HTML5, CSS3, Vanilla JavaScript
- Secure password hashing
- Responsive dashboard and Kanban task board

## Features

### Required Task 3 features
- User registration and login
- Group project creation
- Project members
- Task creation and assignment
- Kanban task cards
- Drag-and-drop task status changes
- Task priorities and due dates
- Comments and communication inside tasks
- SQLite database for users, projects, tasks and comments

### Extra features
- Dashboard with project progress
- Notification center
- Demo workspace seeded automatically
- Live dashboard polling for task-count changes
- Responsive modern UI
- Health endpoint for quick testing

## Demo account

Email: `demo@codealpha.local`
Password: `demo123`

A second demo member is also created:
`alex@codealpha.local` / `demo123`

## Run on Windows

1. Install Python 3.10+.
2. Open this project folder in VS Code.
3. Open Terminal.
4. Create a virtual environment:

```bash
python -m venv venv
```

5. Activate it:

```bash
venv\Scripts\activate
```

6. Install dependencies:

```bash
pip install -r requirements.txt
```

7. Start:

```bash
python app.py
```

8. Open:

`http://127.0.0.1:5000`

Or simply double-click `run.bat`.

## Run on macOS/Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Database

SQLite is created automatically as `project_manager.db` on first launch. You do not need to create tables manually.

## Important

The included `app.secret_key` is suitable for a local internship demo. For production deployment, replace it with a strong environment variable.
