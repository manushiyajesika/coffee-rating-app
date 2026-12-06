import json
import os
import sqlite3
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "coffee.db")
SEED_PATH = os.path.join(BASE_DIR, "coffee_seed.json")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS coffees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            origin TEXT NOT NULL,
            roast TEXT NOT NULL,
            rating REAL NOT NULL DEFAULT 0.0,
            votes INTEGER NOT NULL DEFAULT 0
        )
    """)

    count = cur.execute("SELECT COUNT(*) AS cnt FROM coffees").fetchone()["cnt"]
    if count == 0 and os.path.exists(SEED_PATH):
        with open(SEED_PATH, "r", encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            cur.execute(
                """
                INSERT OR IGNORE INTO coffees (id, name, origin, roast, rating, votes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    item["name"],
                    item["origin"],
                    item["roast"],
                    float(item.get("rating", 0.0)),
                    int(item.get("votes", 0)),
                ),
            )

    conn.commit()
    conn.close()


def get_leaderboard(limit=10):
    conn = get_db()
    rows = conn.execute(
        """
        SELECT id, name, origin, roast, rating, votes
        FROM coffees
        ORDER BY votes DESC, rating DESC, id ASC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/coffees", methods=["GET"])
def list_coffees():
    q = request.args.get("q", "").strip().lower()
    origin = request.args.get("origin", "").strip()
    roast = request.args.get("roast", "").strip()
    sort = request.args.get("sort", "id").strip()

    order_sql = {
        "id": "id ASC",
        "votes": "votes DESC, rating DESC, id ASC",
        "rating": "rating DESC, votes DESC, id ASC",
        "name": "name ASC",
    }.get(sort, "id ASC")

    sql = "SELECT id, name, origin, roast, rating, votes FROM coffees WHERE 1=1"
    params = []

    if q:
        sql += " AND (LOWER(name) LIKE ? OR LOWER(origin) LIKE ? OR LOWER(roast) LIKE ?)"
        like_q = f"%{q}%"
        params.extend([like_q, like_q, like_q])

    if origin and origin != "All":
        sql += " AND origin = ?"
        params.append(origin)

    if roast and roast != "All":
        sql += " AND roast = ?"
        params.append(roast)

    sql += f" ORDER BY {order_sql}"

    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    return jsonify({"coffees": [dict(r) for r in rows]})


@app.route("/api/coffees/<int:coffee_id>/vote", methods=["POST"])
def vote_coffee(coffee_id):
    data = request.get_json(silent=True) or {}
    score = data.get("score", 5.0)
    try:
        score = float(score)
        if score < 1.0 or score > 5.0:
            return jsonify({"error": "Score must be between 1 and 5"}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid score"}), 400

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute(
        "SELECT id, name, origin, roast, rating, votes FROM coffees WHERE id = ?",
        (coffee_id,),
    ).fetchone()

    if not row:
        conn.close()
        return jsonify({"error": "Coffee not found"}), 404

    old_votes = row["votes"]
    old_rating = row["rating"]
    new_votes = old_votes + 1
    new_rating = round(((old_rating * old_votes) + score) / new_votes, 1)

    cur.execute(
        "UPDATE coffees SET votes = ?, rating = ? WHERE id = ?",
        (new_votes, new_rating, coffee_id),
    )
    conn.commit()

    updated = dict(
        cur.execute(
            "SELECT id, name, origin, roast, rating, votes FROM coffees WHERE id = ?",
            (coffee_id,),
        ).fetchone()
    )
    conn.close()

    return jsonify({
        "coffee": updated,
        "leaderboard": get_leaderboard(limit=10),
    }), 200


@app.route("/api/leaderboard", methods=["GET"])
def api_leaderboard():
    return jsonify({"leaderboard": get_leaderboard(limit=10)})


init_db()

if __name__ == "__main__":
    app.run(debug=True)