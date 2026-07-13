"""
API REST de Gerenciamento de Tarefas com Autenticação JWT
Autor: Pedro André Feitosa

Projeto de portfólio demonstrando:
- Construção de API REST com Flask
- Persistência de dados com SQLite (SQL puro, sem ORM)
- Autenticação e autorização com JWT (JSON Web Tokens)
- Hash seguro de senhas (bcrypt)
- Controle de acesso: cada usuário só acessa suas próprias tarefas
"""

from flask import Flask, request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import jwt
import datetime
from functools import wraps
import os

app = Flask(__name__)

# Em produção, essa chave deve vir de variável de ambiente (nunca hardcoded)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "chave-secreta-para-desenvolvimento")
DATABASE = os.path.join(os.path.dirname(__file__), "database.db")


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------

def get_db():
    """Retorna uma conexão SQLite por requisição (padrão recomendado no Flask)."""
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    """Cria as tabelas do banco caso não existam."""
    with app.app_context():
        db = get_db()
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            );
            """
        )
        db.commit()


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------

def token_required(f):
    """Decorator que protege rotas exigindo um JWT válido no header Authorization."""

    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get("Authorization")

        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

        if not token:
            return jsonify({"erro": "Token de autenticação ausente"}), 401

        try:
            payload = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
            current_user_id = payload["user_id"]
        except jwt.ExpiredSignatureError:
            return jsonify({"erro": "Token expirado, faça login novamente"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"erro": "Token inválido"}), 401

        return f(current_user_id, *args, **kwargs)

    return decorated


@app.route("/api/registrar", methods=["POST"])
def registrar():
    """Cria um novo usuário. Espera JSON: {"username": ..., "password": ...}"""
    data = request.get_json(silent=True)
    if not data or not data.get("username") or not data.get("password"):
        return jsonify({"erro": "username e password são obrigatórios"}), 400

    username = data["username"].strip()
    password_hash = generate_password_hash(data["password"])

    db = get_db()
    try:
        db.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, datetime.datetime.now(datetime.UTC).isoformat()),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"erro": "Esse nome de usuário já está em uso"}), 409

    return jsonify({"mensagem": f"Usuário '{username}' criado com sucesso"}), 201


@app.route("/api/login", methods=["POST"])
def login():
    """Autentica o usuário e retorna um token JWT válido por 2 horas."""
    data = request.get_json(silent=True)
    if not data or not data.get("username") or not data.get("password"):
        return jsonify({"erro": "username e password são obrigatórios"}), 400

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ?", (data["username"],)
    ).fetchone()

    if not user or not check_password_hash(user["password_hash"], data["password"]):
        return jsonify({"erro": "Usuário ou senha inválidos"}), 401

    token = jwt.encode(
        {
            "user_id": user["id"],
            "exp": datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=2),
        },
        app.config["SECRET_KEY"],
        algorithm="HS256",
    )

    return jsonify({"token": token})


# ---------------------------------------------------------------------------
# CRUD de tarefas (todas as rotas exigem autenticação)
# ---------------------------------------------------------------------------

@app.route("/api/tarefas", methods=["POST"])
@token_required
def criar_tarefa(current_user_id):
    data = request.get_json(silent=True)
    if not data or not data.get("title"):
        return jsonify({"erro": "O campo 'title' é obrigatório"}), 400

    db = get_db()
    cursor = db.execute(
        "INSERT INTO tasks (user_id, title, description, done, created_at) VALUES (?, ?, ?, 0, ?)",
        (
            current_user_id,
            data["title"],
            data.get("description", ""),
            datetime.datetime.now(datetime.UTC).isoformat(),
        ),
    )
    db.commit()

    return jsonify({"mensagem": "Tarefa criada", "id": cursor.lastrowid}), 201


@app.route("/api/tarefas", methods=["GET"])
@token_required
def listar_tarefas(current_user_id):
    db = get_db()
    tarefas = db.execute(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC", (current_user_id,)
    ).fetchall()

    return jsonify([dict(t) for t in tarefas])


@app.route("/api/tarefas/<int:tarefa_id>", methods=["GET"])
@token_required
def obter_tarefa(current_user_id, tarefa_id):
    db = get_db()
    tarefa = db.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (tarefa_id, current_user_id)
    ).fetchone()

    if tarefa is None:
        return jsonify({"erro": "Tarefa não encontrada"}), 404

    return jsonify(dict(tarefa))


@app.route("/api/tarefas/<int:tarefa_id>", methods=["PUT"])
@token_required
def atualizar_tarefa(current_user_id, tarefa_id):
    data = request.get_json(silent=True) or {}
    db = get_db()

    tarefa = db.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (tarefa_id, current_user_id)
    ).fetchone()
    if tarefa is None:
        return jsonify({"erro": "Tarefa não encontrada"}), 404

    title = data.get("title", tarefa["title"])
    description = data.get("description", tarefa["description"])
    done = int(data.get("done", tarefa["done"]))

    db.execute(
        "UPDATE tasks SET title = ?, description = ?, done = ? WHERE id = ? AND user_id = ?",
        (title, description, done, tarefa_id, current_user_id),
    )
    db.commit()

    return jsonify({"mensagem": "Tarefa atualizada"})


@app.route("/api/tarefas/<int:tarefa_id>", methods=["DELETE"])
@token_required
def deletar_tarefa(current_user_id, tarefa_id):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?", (tarefa_id, current_user_id)
    )
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"erro": "Tarefa não encontrada"}), 404

    return jsonify({"mensagem": "Tarefa removida"})


@app.route("/api/status", methods=["GET"])
def status():
    """Rota pública simples para checar se a API está no ar."""
    return jsonify({"status": "online"})


if __name__ == "__main__":
    init_db()
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug_mode, port=5000)
