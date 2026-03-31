from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from groq import Groq
import os
from functools import wraps

chat_history = []

BASE_DIR = "/home/admin/py/chat_app"

SYSTEM_PROMPT = """
You are a concise assistant.
- Answer briefly.
- Do not add unnecessary explanations.
"""

USER_MEMORY = """
User prefers short answers and no extra suggestions.
"""

SUMMARY = ""


app = Flask(__name__)
app.secret_key = "CHANGE_ME_TO_RANDOM_STRING"

USERNAME = "admin"
PASSWORD = "Dwiemiarki32!"


client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == USERNAME and password == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("chat"))

        return "Invalid credentials", 401

    return """
    <form method="post">
        <input name="username" placeholder="username"/>
        <input name="password" type="password" placeholder="password"/>
        <button type="submit">Login</button>
    </form>
    """

@app.route("/files")
@login_required
def files():
    def build_tree(path):
        tree = []
        for name in sorted(os.listdir(path)):
            full_path = os.path.join(path, name)

            if os.path.isdir(full_path):
                tree.append({
                    "name": name,
                    "type": "dir",
                    "children": build_tree(full_path)
                })
            else:
                tree.append({
                    "name": name,
                    "type": "file"
                })
        return tree

    return jsonify(build_tree(BASE_DIR))

@app.route("/")
@login_required
def home():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    return render_template("index.html")

@login_required
@app.route("/")
def index():
    return render_template("index.html")

@login_required
@app.route("/models")
def models():
    models = client.models.list()
    return jsonify([m.id for m in models.data])


@app.route("/chat", methods=["POST"])
@login_required
def chat():
    global chat_history

    user_message = request.json.get("message", "")
    model = request.json.get("model", MODEL)

    # dodaj wiadomość usera do historii
    chat_history.append({
        "role": "user",
        "content": user_message
    })

    # ograniczenie historii (ważne dla tokenów)
    MAX_HISTORY = 10
    trimmed_history = chat_history[-MAX_HISTORY:]

    # budowa promptu
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": USER_MEMORY},
        {"role": "system", "content": SUMMARY},
        *trimmed_history
    ]

    # DEBUG — pełny prompt
    print("\n===== PROMPT SENT TO MODEL =====")
    for m in messages:
        print(f"{m['role'].upper()}: {m['content']}")
    print("================================\n")

    # wywołanie modelu
    response = client.chat.completions.create(
        model=model,
        messages=messages
    )

    assistant_message = response.choices[0].message.content

    # dodaj odpowiedź asystenta do historii
    chat_history.append({
        "role": "assistant",
        "content": assistant_message
    })

    return jsonify({
        "reply": assistant_message
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5566, debug=True)

