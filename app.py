from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import time
import random
import json
import uuid
from question import QUESTION_BANK
from database import init_db, get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "quizora_secret_key_2026"

init_db()

# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")



    
# DASHBOARD PAGE
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    # DASHBOARD STATISTICS
    stats = conn.execute("""
        SELECT
            COUNT(*) AS completed,
            COALESCE(SUM(score), 0) AS total_score,
            COALESCE(ROUND(AVG(score), 1), 0) AS average_score,
            COUNT(DISTINCT category) AS categories_tried,
            COALESCE(MAX(score), 0) AS best_score
        FROM quiz_attempts
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    # RECENT ACTIVITY
    recent_activity = conn.execute("""
        SELECT
            category,
            level,
            score,
            correct_answers,
            total_questions,
            strftime('%d %b %Y, %H:%M', created_at) AS formatted_date
        FROM quiz_attempts
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 5
    """, (session["user_id"],)).fetchall()

    conn.close()

    # ACHIEVEMENT DATA
    achievements = [
        {
            "name": "Quiz Beginner",
            "description": "Complete your first quiz.",
            "icon": "🌱",
            "unlocked": stats["completed"] >= 1,
            "progress": min(stats["completed"], 1),
            "target": 1
        },
        {
            "name": "Knowledge Explorer",
            "description": "Try all 4 quiz categories.",
            "icon": "📚",
            "unlocked": stats["categories_tried"] >= 4,
            "progress": min(stats["categories_tried"], 4),
            "target": 4
        },
        {
            "name": "High Achiever",
            "description": "Get a score of at least 80.",
            "icon": "⭐",
            "unlocked": stats["best_score"] >= 80,
            "progress": min(stats["best_score"], 80),
            "target": 80
        },
        {
            "name": "Quiz Master",
            "description": "Complete 25 quizzes.",
            "icon": "💎",
            "unlocked": stats["completed"] >= 25,
            "progress": min(stats["completed"], 25),
            "target": 25
        }
    ]

    return render_template(
        "dashboard.html",
        completed=stats["completed"],
        total_score=stats["total_score"],
        average_score=stats["average_score"],
        achievements=achievements,
        recent_activity=recent_activity
    )

# LEVEL SELECTION PAGE
@app.route("/quiz/<category>")
def quiz(category):
    if "user_id" not in session:
        return redirect(url_for("login"))

    categories = ["general", "science", "technology", "mathematics"]

    if category not in categories:
        return redirect(url_for("dashboard"))

    return render_template("levels.html", category=category)


# PLAY QUIZ PAGE
@app.route("/quiz/<category>/<level>")
def play_quiz(category, level):
    if "user_id" not in session:
        return redirect(url_for("login"))

    categories = ["general", "science", "technology", "mathematics"]
    levels = ["easy", "medium", "hard"]

    if category not in categories or level not in levels:
        return redirect(url_for("dashboard"))

    conn = get_db_connection()

    
    # Cari sesi quiz yang masih berlangsung
    existing_session = conn.execute("""
        SELECT * FROM quiz_sessions
        WHERE user_id = ? AND category = ? AND level = ?
        ORDER BY created_at DESC
        LIMIT 1
    """, (session["user_id"], category, level)).fetchone()

    if existing_session:
        quiz_id = existing_session["id"]
        quiz_data = json.loads(existing_session["questions_json"])
        quiz_questions = quiz_data.get("questions", [])

        # Periksa apakah format sesi masih kompatibel
        compatible = (
            len(quiz_questions) == 10
            and all(
                isinstance(q.get("question"), dict)
                and isinstance(q.get("options"), dict)
                and isinstance(q["options"].get("id"), list)
                and isinstance(q["options"].get("en"), list)
                and isinstance(q.get("option_order"), list)
                and len(q["option_order"]) == len(q["options"]["id"])
                and len(q["options"]["id"]) == len(q["options"]["en"])
                for q in quiz_questions
            )
            and "answer_key" in quiz_data
        )

        if compatible:
            # Pertahankan waktu mulai sesi
            if "started_at" not in quiz_data:
                quiz_data["started_at"] = time.time()

                conn.execute("""
                    UPDATE quiz_sessions
                    SET questions_json = ?
                    WHERE id = ?
                """, (json.dumps(quiz_data), quiz_id))

                conn.commit()

            saved_answers = json.loads(existing_session["answers_json"])

            elapsed = int(time.time() - quiz_data["started_at"])
            remaining_seconds = max(0, 600 - elapsed)

            conn.close()

            return render_template(
                "quiz.html",
                category=category,
                level=level,
                questions=quiz_questions,
                quiz_id=quiz_id,
                saved_answers=saved_answers,
                remaining_seconds=remaining_seconds
            )

        else:
            # Hapus hanya sesi lama yang formatnya tidak kompatibel
            conn.execute("""
                DELETE FROM quiz_sessions
                WHERE id = ? AND user_id = ?
            """, (quiz_id, session["user_id"]))

            conn.commit()

    # Jika belum ada sesi, buat quiz baru
    question_list = QUESTION_BANK.get(category, {}).get(level, [])

    if len(question_list) < 10:
        conn.close()
        flash("Questions for this level are not available yet.", "error")
        return redirect(url_for("quiz", category=category))

    selected_questions = random.sample(question_list, 10)

    quiz_questions = []
    answer_key = []

    for item in selected_questions:
        option_order = list(range(len(item["options"]["id"])))
        random.shuffle(option_order)

        correct_index = item["options"]["id"].index(
            item["answer"]["id"]
        )

        quiz_questions.append({
            "question": item["question"],
            "options": item["options"],
            "option_order": option_order
        })

        answer_key.append(correct_index)

    quiz_id = str(uuid.uuid4())
    started_at = time.time()

    conn.execute("""
        INSERT INTO quiz_sessions (
            id, user_id, category, level,
            questions_json, answers_json
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        quiz_id,
        session["user_id"],
        category,
        level,
        json.dumps({
            "questions": quiz_questions,
            "answer_key": answer_key,
            "started_at": started_at
        }),
        "{}"
    ))

    conn.commit()
    conn.close()

    return render_template(
        "quiz.html",
        category=category,
        level=level,
        questions=quiz_questions,
        quiz_id=quiz_id,
        saved_answers={},
        remaining_seconds=600
    )

# SAVE QUIZ ANSWER
@app.route("/save-answer/<quiz_id>", methods=["POST"])
def save_answer(quiz_id):
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Please login first."}), 401

    data = request.get_json()

    if not data or "question_index" not in data or "answer" not in data:
        return jsonify({"success": False, "message": "Invalid answer data."}), 400

    try:
        question_index = int(data["question_index"])
        answer = int(data["answer"])
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Invalid answer data."}), 400

    conn = get_db_connection()

    quiz_session = conn.execute("""
        SELECT * FROM quiz_sessions
        WHERE id = ? AND user_id = ?
    """, (quiz_id, session["user_id"])).fetchone()

    if not quiz_session:
        conn.close()
        return jsonify({"success": False, "message": "Quiz session not found."}), 404

    quiz_data = json.loads(quiz_session["questions_json"])
    questions = quiz_data["questions"]

    if question_index < 0 or question_index >= len(questions):
        conn.close()
        return jsonify({"success": False, "message": "Invalid question."}), 400

    if answer < 0 or answer >= len(questions[question_index]["options"]["id"]):
        conn.close()
        return jsonify({"success": False, "message": "Invalid answer option."}), 400

    answers = json.loads(quiz_session["answers_json"])
    answers[str(question_index)] = answer

    conn.execute("""
        UPDATE quiz_sessions
        SET answers_json = ?
        WHERE id = ? AND user_id = ?
    """, (json.dumps(answers), quiz_id, session["user_id"]))

    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "Answer saved."})


# FINISH QUIZ
@app.route("/finish-quiz/<quiz_id>", methods=["POST"])
def finish_quiz(quiz_id):
    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    conn = get_db_connection()

    quiz_session = conn.execute("""
        SELECT * FROM quiz_sessions
        WHERE id = ? AND user_id = ?
    """, (quiz_id, session["user_id"])).fetchone()

    if not quiz_session:
        conn.close()
        return jsonify({
            "success": False,
            "message": "Quiz session not found."
        }), 404

    quiz_data = json.loads(quiz_session["questions_json"])
    answers = json.loads(quiz_session["answers_json"])

    answer_key = quiz_data["answer_key"]
    quiz_questions = quiz_data["questions"]

    total_questions = len(answer_key)
    correct_answers = 0
    review_data = []

    # Siapkan data Review Answers
    for index, question in enumerate(quiz_questions):
        correct_index = answer_key[index]
        user_index = answers.get(str(index))

        is_correct = user_index == correct_index

        if is_correct:
            correct_answers += 1

        review_data.append({
            "number": index + 1,
            "question": question["question"],
            "options": question["options"],
            "option_order": question["option_order"],
            "user_answer": user_index,
            "correct_answer": correct_index,
            "is_correct": is_correct
        })

    wrong_answers = total_questions - correct_answers
    score = round((correct_answers / total_questions) * 100)

    category = quiz_session["category"]
    level = quiz_session["level"]

    # Simpan hasil quiz
    conn.execute("""
        INSERT INTO quiz_attempts (
            user_id, category, level,
            score, correct_answers, total_questions
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        category,
        level,
        score,
        correct_answers,
        total_questions
    ))

    # Hapus sesi quiz yang sudah selesai
    conn.execute("""
        DELETE FROM quiz_sessions
        WHERE id = ? AND user_id = ?
    """, (quiz_id, session["user_id"]))

    conn.commit()
    conn.close()

    return render_template(
        "result.html",
        score=score,
        correct=correct_answers,
        wrong=wrong_answers,
        total=total_questions,
        category=category,
        level=level,
        review_data=review_data
    )
    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    conn = get_db_connection()

    quiz_session = conn.execute("""
        SELECT * FROM quiz_sessions
        WHERE id = ? AND user_id = ?
    """, (quiz_id, session["user_id"])).fetchone()

    if not quiz_session:
        conn.close()
        return jsonify({
            "success": False,
            "message": "Quiz session not found."
        }), 404

    quiz_data = json.loads(quiz_session["questions_json"])
    answers = json.loads(quiz_session["answers_json"])

    answer_key = quiz_data["answer_key"]
    total_questions = len(answer_key)

    
    correct_answers = 0

    for index, correct_answer in enumerate(answer_key):
        user_answer = answers.get(str(index))

        if user_answer is not None and user_answer == correct_answer:
            correct_answers += 1

    wrong_answers = total_questions - correct_answers
    score = round((correct_answers / total_questions) * 100)

    category = quiz_session["category"]
    level = quiz_session["level"]

    # Simpan hasil quiz
    conn.execute("""
        INSERT INTO quiz_attempts (
            user_id, category, level,
            score, correct_answers, total_questions
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        category,
        level,
        score,
        correct_answers,
        total_questions
    ))

    # Hapus sesi quiz yang sudah selesai
    conn.execute("""
        DELETE FROM quiz_sessions
        WHERE id = ? AND user_id = ?
    """, (quiz_id, session["user_id"]))

    conn.commit()
    conn.close()

    return render_template(
        "result.html",
        score=score,
        correct=correct_answers,
        wrong=wrong_answers,
        total=total_questions,
        category=category,
        level=level
    )


# REGISTER PAGE
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users (full_name, email, username, password)
                VALUES (?, ?, ?, ?)
            """, (full_name, email, username, hashed_password))

            conn.commit()
            flash("Account created successfully!", "success")
            return redirect(url_for("login"))

        except Exception:
            flash("Email or username is already registered!", "error")

        finally:
            conn.close()

    return render_template("register.html")

# LOGIN PAGE
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email_or_username = request.form["email_or_username"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE email = ? OR username = ?
        """, (email_or_username, email_or_username)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            flash("Login successful! Welcome to Quizora.", "success")
            return redirect(url_for("dashboard"))

        else:
            flash("Incorrect email/username or password.", "error")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )