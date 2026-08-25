from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = "codealpha-task3-demo-secret-change-in-production"
DB = "project_manager.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT DEFAULT '',
        owner_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS project_members (
        project_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        role TEXT DEFAULT 'member',
        PRIMARY KEY(project_id, user_id),
        FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'todo',
        priority TEXT NOT NULL DEFAULT 'medium',
        assignee_id INTEGER,
        due_date TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY(assignee_id) REFERENCES users(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)
    conn.commit()

    # Add a polished demo workspace on first run.
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        pw = generate_password_hash("demo123")
        conn.execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",
                     ("Demo User", "demo@codealpha.local", pw, now))
        uid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",
                     ("Alex Designer", "alex@codealpha.local", generate_password_hash("demo123"), now))
        alex = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("INSERT INTO projects(name,description,owner_id,created_at) VALUES(?,?,?,?)",
                     ("Nova Website", "Launch a clean, fast product website for the Nova team.", uid, now))
        pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute("INSERT INTO project_members(project_id,user_id,role) VALUES(?,?,?)", (pid, uid, "owner"))
        conn.execute("INSERT INTO project_members(project_id,user_id,role) VALUES(?,?,?)", (pid, alex, "member"))
        demo_tasks = [
            ("Design landing page", "Create hero section, feature cards and responsive layout.", "inprogress", "high", alex, "2026-09-02"),
            ("Build authentication", "Implement secure registration and login flow.", "todo", "high", uid, "2026-09-05"),
            ("Write launch checklist", "Prepare QA and deployment checklist.", "done", "medium", uid, "2026-08-28"),
        ]
        for t in demo_tasks:
            conn.execute("""INSERT INTO tasks(project_id,title,description,status,priority,assignee_id,due_date,created_at)
                            VALUES(?,?,?,?,?,?,?,?)""", (pid, t[0], t[1], t[2], t[3], t[4], t[5], now))
        conn.execute("INSERT INTO notifications(user_id,message,created_at) VALUES(?,?,?)",
                     (uid, "Welcome to your Nova workspace. Try moving a task between columns!", now))
        conn.commit()
    conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def current_user():
    if "user_id" not in session:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    conn.close()
    return user

def project_access(project_id):
    if "user_id" not in session:
        return False
    conn = get_db()
    row = conn.execute("""
        SELECT p.id FROM projects p
        JOIN project_members pm ON pm.project_id=p.id
        WHERE p.id=? AND pm.user_id=?
    """, (project_id, session["user_id"])).fetchone()
    conn.close()
    return row is not None

@app.context_processor
def inject_globals():
    user = current_user()
    unread = 0
    if user:
        conn = get_db()
        unread = conn.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",
                              (user["id"],)).fetchone()[0]
        conn.close()
    return {"current_user": user, "unread_notifications": unread}

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Please enter a name, valid email and password of at least 6 characters.", "error")
            return render_template("register.html")
        conn = get_db()
        try:
            conn.execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",
                         (name,email,generate_password_hash(password),datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            session["user_id"] = user_id
            flash("Account created. Welcome to your workspace!", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    projects = conn.execute("""
        SELECT p.*, u.name owner_name,
        (SELECT COUNT(*) FROM tasks t WHERE t.project_id=p.id) task_count,
        (SELECT COUNT(*) FROM tasks t WHERE t.project_id=p.id AND t.status='done') done_count
        FROM projects p JOIN users u ON u.id=p.owner_id
        JOIN project_members pm ON pm.project_id=p.id
        WHERE pm.user_id=? ORDER BY p.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("dashboard.html", projects=projects)

@app.route("/project/create", methods=["POST"])
@login_required
def create_project():
    name = request.form.get("name","").strip()
    description = request.form.get("description","").strip()
    if not name:
        flash("Project name is required.", "error")
        return redirect(url_for("dashboard"))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_db()
    conn.execute("INSERT INTO projects(name,description,owner_id,created_at) VALUES(?,?,?,?)",
                 (name,description,session["user_id"],now))
    pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute("INSERT INTO project_members(project_id,user_id,role) VALUES(?,?,?)",
                 (pid,session["user_id"],"owner"))
    conn.commit()
    conn.close()
    flash("Project created successfully.", "success")
    return redirect(url_for("project", project_id=pid))

@app.route("/project/<int:project_id>")
@login_required
def project(project_id):
    if not project_access(project_id):
        flash("You do not have access to that project.", "error")
        return redirect(url_for("dashboard"))
    conn = get_db()
    project_row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    tasks = conn.execute("""
        SELECT t.*, u.name assignee_name
        FROM tasks t LEFT JOIN users u ON u.id=t.assignee_id
        WHERE t.project_id=? ORDER BY t.id DESC
    """, (project_id,)).fetchall()
    members = conn.execute("""
        SELECT u.id,u.name,u.email,pm.role FROM users u
        JOIN project_members pm ON pm.user_id=u.id WHERE pm.project_id=?
        ORDER BY pm.role DESC,u.name
    """, (project_id,)).fetchall()
    all_users = conn.execute("SELECT id,name,email FROM users ORDER BY name").fetchall()
    conn.close()
    return render_template("project.html", project=project_row, tasks=tasks, members=members, all_users=all_users)

@app.route("/project/<int:project_id>/task", methods=["POST"])
@login_required
def create_task(project_id):
    if not project_access(project_id):
        return redirect(url_for("dashboard"))
    title = request.form.get("title","").strip()
    if not title:
        flash("Task title is required.", "error")
        return redirect(url_for("project", project_id=project_id))
    status = request.form.get("status","todo")
    priority = request.form.get("priority","medium")
    if status not in ("todo","inprogress","done"): status = "todo"
    if priority not in ("low","medium","high"): priority = "medium"
    assignee = request.form.get("assignee_id") or None
    due_date = request.form.get("due_date") or None
    description = request.form.get("description","").strip()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_db()
    conn.execute("""INSERT INTO tasks(project_id,title,description,status,priority,assignee_id,due_date,created_at)
                    VALUES(?,?,?,?,?,?,?,?)""",
                 (project_id,title,description,status,priority,assignee,due_date,now))
    if assignee and int(assignee) != session["user_id"]:
        conn.execute("INSERT INTO notifications(user_id,message,created_at) VALUES(?,?,?)",
                     (assignee, f'You were assigned "{title}".', now))
    conn.commit()
    conn.close()
    return redirect(url_for("project", project_id=project_id))

@app.route("/task/<int:task_id>/status", methods=["POST"])
@login_required
def update_status(task_id):
    new_status = request.form.get("status","todo")
    if new_status not in ("todo","inprogress","done"):
        return jsonify({"ok":False,"error":"Invalid status"}), 400
    conn = get_db()
    task = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not task or not project_access(task["project_id"]):
        conn.close()
        return jsonify({"ok":False,"error":"Access denied"}), 403
    conn.execute("UPDATE tasks SET status=? WHERE id=?", (new_status,task_id))
    conn.commit()
    conn.close()
    return jsonify({"ok":True})

@app.route("/task/<int:task_id>/comment", methods=["POST"])
@login_required
def add_comment(task_id):
    body = request.form.get("body","").strip()
    conn = get_db()
    task = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not task or not project_access(task["project_id"]):
        conn.close()
        return jsonify({"ok":False,"error":"Access denied"}), 403
    if not body:
        conn.close()
        return jsonify({"ok":False,"error":"Comment cannot be empty"}), 400
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO comments(task_id,user_id,body,created_at) VALUES(?,?,?,?)",
                 (task_id,session["user_id"],body,now))
    conn.commit()
    comment = conn.execute("""
        SELECT c.*,u.name FROM comments c JOIN users u ON u.id=c.user_id
        WHERE c.id=last_insert_rowid()
    """).fetchone()
    conn.close()
    return jsonify({"ok":True,"comment":dict(comment)})

@app.route("/task/<int:task_id>/comments")
@login_required
def get_comments(task_id):
    conn = get_db()
    task = conn.execute("SELECT project_id FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not task or not project_access(task["project_id"]):
        conn.close()
        return jsonify({"ok":False}), 403
    rows = conn.execute("""
        SELECT c.id,c.body,c.created_at,u.name FROM comments c
        JOIN users u ON u.id=c.user_id WHERE c.task_id=? ORDER BY c.id
    """, (task_id,)).fetchall()
    conn.close()
    return jsonify({"ok":True,"comments":[dict(r) for r in rows]})

@app.route("/project/<int:project_id>/member", methods=["POST"])
@login_required
def add_member(project_id):
    if not project_access(project_id):
        return redirect(url_for("dashboard"))
    user_id = request.form.get("user_id")
    if not user_id:
        return redirect(url_for("project", project_id=project_id))
    conn = get_db()
    try:
        conn.execute("INSERT INTO project_members(project_id,user_id,role) VALUES(?,?,?)",
                     (project_id,int(user_id),"member"))
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        p = conn.execute("SELECT name FROM projects WHERE id=?", (project_id,)).fetchone()
        conn.execute("INSERT INTO notifications(user_id,message,created_at) VALUES(?,?,?)",
                     (int(user_id), f'You were added to project "{p["name"]}".', now))
        conn.commit()
        flash("Team member added.", "success")
    except sqlite3.IntegrityError:
        flash("That person is already in the project.", "error")
    finally:
        conn.close()
    return redirect(url_for("project", project_id=project_id))

@app.route("/notifications")
@login_required
def notifications():
    conn = get_db()
    rows = conn.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC",
                        (session["user_id"],)).fetchall()
    conn.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (session["user_id"],))
    conn.commit()
    conn.close()
    return render_template("notifications.html", notifications=rows)

@app.route("/api/project/<int:project_id>/stats")
@login_required
def project_stats(project_id):
    if not project_access(project_id):
        return jsonify({"ok":False}), 403
    conn = get_db()
    rows = conn.execute("SELECT status,COUNT(*) c FROM tasks WHERE project_id=? GROUP BY status",
                        (project_id,)).fetchall()
    conn.close()
    stats = {"todo":0,"inprogress":0,"done":0}
    for r in rows: stats[r["status"]] = r["c"]
    return jsonify({"ok":True,"stats":stats})

@app.route("/health")
def health():
    return jsonify({"status":"ok","application":"CodeAlpha Project Management Tool"})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
