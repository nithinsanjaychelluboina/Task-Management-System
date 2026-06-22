from flask import Flask, request, jsonify, render_template
import sqlite3
import os

app = Flask(__name__, static_folder='static', template_folder='templates')

# Try to use MySQL if available/configured, otherwise fall back to SQLite for local runs.
use_mysql = False
mysql = None
sqlite_conn = None

try:
    from flask_mysqldb import MySQL
    app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
    app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
    app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', '')
    app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', '')

    # Require at least DB name and password to enable MySQL; otherwise fall back to SQLite
    if not (app.config['MYSQL_DB'] and app.config['MYSQL_PASSWORD']):
        raise RuntimeError('MySQL not fully configured')

    mysql = MySQL(app)
    use_mysql = True
except Exception:
    # SQLite fallback
    sqlite_conn = sqlite3.connect('tasks.db', check_same_thread=False)
    c = sqlite_conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT,
            due_time TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    sqlite_conn.commit()
    # If an older DB exists without the due_time column, try to add it.
    try:
        c.execute("ALTER TABLE tasks ADD COLUMN due_time TEXT")
        sqlite_conn.commit()
    except Exception:
        # ignore if column already exists or cannot be added
        pass


def get_conn():
    return mysql.connection if use_mysql else sqlite_conn


@app.route('/')
def index():
    return render_template('index.html')


# -------------------------------
# CREATE TASK
# -------------------------------
@app.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    title = data.get('title')
    description = data.get('description')
    status = data.get('status', 'todo')
    time = data.get('time')

    conn = get_conn()
    cursor = conn.cursor()

    if use_mysql:
        cursor.execute(
            "INSERT INTO tasks (title, description, status, due_time) VALUES (%s, %s, %s, %s)",
            (title, description, status, time)
        )
        conn.commit()
    else:
        cursor.execute(
            "INSERT INTO tasks (title, description, status, due_time) VALUES (?, ?, ?, ?)",
            (title, description, status, time)
        )
        conn.commit()

    cursor.close()
    return jsonify({"message": "Task created"}), 201


# -------------------------------
# FETCH TASKS (with filtering & sorting)
# -------------------------------
@app.route('/tasks', methods=['GET'])
def get_tasks():
    status = request.args.get('status')
    sort = request.args.get('sort', 'asc')

    base = "SELECT id, title, description, status, due_time, created_at FROM tasks"
    params = []
    if status:
        base += " WHERE status = %s" if use_mysql else " WHERE status = ?"
        params.append(status)

    base += f" ORDER BY created_at {sort.upper()}"

    conn = get_conn()
    cursor = conn.cursor()
    if params:
        cursor.execute(base, tuple(params))
    else:
        cursor.execute(base)

    rows = cursor.fetchall()
    cursor.close()

    result = []
    for task in rows:
        result.append({
            "id": task[0],
            "title": task[1],
            "description": task[2],
            "status": task[3],
            "time": task[4],
            "created_at": str(task[5])
        })

    return jsonify(result)


# -------------------------------
# UPDATE TASK
# -------------------------------
@app.route('/tasks/<int:id>', methods=['PUT'])
def update_task(id):
    data = request.get_json()
    title = data.get('title')
    description = data.get('description')
    status = data.get('status')
    time = data.get('time')

    conn = get_conn()
    cursor = conn.cursor()

    if use_mysql:
        cursor.execute(
            "UPDATE tasks SET title=%s, description=%s, status=%s, due_time=%s WHERE id=%s",
            (title, description, status, time, id)
        )
        conn.commit()
    else:
        cursor.execute(
            "UPDATE tasks SET title=?, description=?, status=?, due_time=? WHERE id=?",
            (title, description, status, time, id)
        )
        conn.commit()

    cursor.close()
    return jsonify({"message": "Task updated"})


# -------------------------------
# DELETE TASK
# -------------------------------
@app.route('/tasks/<int:id>', methods=['DELETE'])
def delete_task(id):
    conn = get_conn()
    cursor = conn.cursor()

    if use_mysql:
        cursor.execute("DELETE FROM tasks WHERE id=%s", (id,))
        conn.commit()
    else:
        cursor.execute("DELETE FROM tasks WHERE id=?", (id,))
        conn.commit()

    cursor.close()
    return jsonify({"message": "Task deleted"})


# -------------------------------
# RUN APP
# -------------------------------
if __name__ == '__main__':
    app.run(debug=True)