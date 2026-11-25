import os
import uuid
from pathlib import Path

import pymysql
import requests
from flask import Flask, jsonify, render_template, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

app.config.update(
    SESSION_COOKIE_NAME="week5_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)


def connect_db():
    return pymysql.connect(
        unix_socket=os.environ.get(
            "DB_SOCKET", "/run/mysqld/mysqld.sock"
        ),
        user=os.environ.get("DB_USER", "week5_app"),
        password=os.environ["DB_PASSWORD"],
        database=os.environ.get("DB_NAME", "week5_chat"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def get_messages(conversation_id):
    if not conversation_id:
        return []

    connection = connect_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = %s
                ORDER BY id DESC
                LIMIT 100
                """,
                (conversation_id,),
            )
            return list(reversed(cursor.fetchall()))
    finally:
        connection.close()


def save_message(conversation_id, role, content, new=False):
    connection = connect_db()
    try:
        with connection.cursor() as cursor:
            if new:
                cursor.execute(
                    "INSERT INTO conversations (id) VALUES (%s)",
                    (conversation_id,),
                )

            cursor.execute(
                """
                INSERT INTO messages (conversation_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (conversation_id, role, content),
            )

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def ask_ollama(messages):
    url = os.environ.get(
        "OLLAMA_URL", "http://127.0.0.1:11434"
    ).rstrip("/")

    response = requests.post(
        f"{url}/api/chat",
        json={
            "model": os.environ.get(
                "OLLAMA_MODEL", "qwen2.5:0.5b"
            ),
            "messages": messages[-12:],
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


@app.get("/viikko5/")
@app.get("/week5/")
def home():
    return render_template("index.html")


@app.get("/viikko5/api/history")
@app.get("/week5/api/history")
def history():
    messages = get_messages(session.get("conversation_id"))
    return jsonify({"messages": messages})


@app.post("/viikko5/api/chat")
@app.post("/week5/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message")

    if (
        not isinstance(message, str)
        or not message.strip()
        or len(message) > 2000
    ):
        return jsonify({"error": "Enter a message (max 2000 characters)."}), 400

    message = message.strip()
    conversation_id = session.get("conversation_id")
    new_conversation = conversation_id is None

    if new_conversation:
        conversation_id = str(uuid.uuid4())

    save_message(
        conversation_id,
        "user",
        message,
        new=new_conversation,
    )
    session["conversation_id"] = conversation_id

    messages = get_messages(conversation_id)

    try:
        reply = ask_ollama(messages)
        if not reply:
            raise ValueError("Empty model response")
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return jsonify({"error": "The local model is unavailable."}), 503

    save_message(conversation_id, "assistant", reply)
    return jsonify({"reply": reply})
@app.post("/viikko5/api/new")
@app.post("/week5/api/new")
def new_chat():
    session.pop("conversation_id", None)
    return jsonify({"ok": True})


@app.get("/viikko5/health")
@app.get("/week5/health")
def health():
    version_file = Path(__file__).with_name("VERSION")
    sha = (
        version_file.read_text().strip()
        if version_file.exists()
        else "development"
    )
    return jsonify({"status": "ok", "sha": sha})
