from flask import Flask, render_template, request, jsonify
import os
import pymysql

app = Flask(__name__)

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DB", "student_task_manager"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "charset": "utf8mb4",
    "autocommit": True,
}


def get_connection():
    return pymysql.connect(**MYSQL_CONFIG)


def init_db():
    try:
        setup_conn = pymysql.connect(
            host=MYSQL_CONFIG["host"],
            user=MYSQL_CONFIG["user"],
            password=MYSQL_CONFIG["password"],
            port=MYSQL_CONFIG["port"],
            charset="utf8mb4",
            autocommit=True,
        )
        with setup_conn.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS student_task_manager")
            cursor.execute("USE student_task_manager")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(150) NOT NULL,
                    subject VARCHAR(100) NOT NULL,
                    description TEXT,
                    due_date DATE,
                    priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
                    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
                """
            )
        setup_conn.close()
    except Exception as exc:
        print("Database init error:", exc)


init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    try:
        conn = get_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(
                """
                SELECT * FROM tasks
                ORDER BY CASE WHEN due_date IS NULL THEN 1 ELSE 0 END, due_date ASC,
                FIELD(priority, 'High', 'Medium', 'Low') ASC, created_at DESC
                """
            )
            tasks = cursor.fetchall()
        conn.close()
        return jsonify(tasks)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    subject = (data.get("subject") or "").strip()
    description = (data.get("description") or "").strip()
    due_date = data.get("due_date") or None
    priority = (data.get("priority") or "Medium").strip()
    status = (data.get("status") or "Pending").strip()

    if not title or not subject:
        return jsonify({"error": "Title and subject are required."}), 400

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO tasks (title, subject, description, due_date, priority, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (title, subject, description, due_date, priority, status),
            )
            task_id = cursor.lastrowid
            conn.commit()
        conn.close()
        return jsonify({"id": task_id, "message": "Task created successfully."}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    fields = []
    values = []

    for field in ["title", "subject", "description", "due_date", "priority", "status"]:
        if field in data:
            if field in ["title", "subject", "description", "priority", "status"]:
                values.append((data.get(field) or "").strip())
            else:
                values.append(data.get(field))
            fields.append(f"{field} = %s")

    if not fields:
        return jsonify({"error": "No valid task fields to update."}), 400

    values.append(task_id)
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                f"UPDATE tasks SET {', '.join(fields)} WHERE id = %s",
                tuple(values),
            )
            conn.commit()
        conn.close()
        return jsonify({"message": "Task updated successfully."})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            conn.commit()
        conn.close()
        return jsonify({"message": "Task deleted successfully."})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/stats")
def stats():
    try:
        conn = get_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT status, COUNT(*) AS count FROM tasks GROUP BY status")
            status_stats = cursor.fetchall()
            cursor.execute("SELECT priority, COUNT(*) AS count FROM tasks GROUP BY priority")
            priority_stats = cursor.fetchall()
        conn.close()
        return jsonify({"status": status_stats, "priority": priority_stats})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    app.run(debug=True, host="0.0.0.0", port=port)
