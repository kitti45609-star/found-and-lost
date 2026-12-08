
from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
from database import create_table

app = Flask(__name__)

# Demo secret key for this local college project
app.secret_key = "lostfound_demo_secret_2026"

# Demo admin login details
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

create_table()


def save_item(item_type):
    if request.method == "POST":
        item_name = request.form["item_name"]
        category = request.form["category"]
        location = request.form["location"]
        date = request.form["date"]
        description = request.form["description"]

        connection = sqlite3.connect("lostfound.db")
        connection.execute("""
            INSERT INTO items
            (item_name, category, location, date, description, item_type)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (item_name, category, location, date, description, item_type))

        connection.commit()
        connection.close()

        flash(f"{item_type} item reported successfully!", "success")
        return redirect("/items")


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/lost", methods=["GET", "POST"])
def lost():
    if request.method == "POST":
        return save_item("Lost")
    return render_template("lost.html")


@app.route("/found", methods=["GET", "POST"])
def found():
    if request.method == "POST":
        return save_item("Found")
    return render_template("found.html")


@app.route("/items")
def items():
    connection = sqlite3.connect("lostfound.db")
    items = connection.execute(
        "SELECT * FROM items ORDER BY id DESC"
    ).fetchall()
    connection.close()
    return render_template("items.html", items=items)


@app.route("/matches")
def matches():
    connection = sqlite3.connect("lostfound.db")

    matches = connection.execute("""
        SELECT lost.item_name, lost.category, lost.location,
               lost.date, found.date
        FROM items AS lost
        JOIN items AS found
        ON LOWER(TRIM(lost.item_name)) = LOWER(TRIM(found.item_name))
        AND LOWER(TRIM(lost.category)) = LOWER(TRIM(found.category))
        AND LOWER(TRIM(lost.location)) = LOWER(TRIM(found.location))
        WHERE lost.item_type = 'Lost'
        AND found.item_type = 'Found'
    """).fetchall()

    connection.close()
    return render_template("matches.html", matches=matches)


@app.route("/claim", methods=["GET", "POST"])
def claim():
    if request.method == "POST":
        item_id = request.form["item_id"]
        claimant_name = request.form["claimant_name"]
        message = request.form["message"]

        connection = sqlite3.connect("lostfound.db")

        found_item = connection.execute("""
            SELECT id FROM items
            WHERE id = ? AND item_type = 'Found'
        """, (item_id,)).fetchone()

        if found_item is None:
            connection.close()
            return "Invalid Found Item ID. Please check and try again.", 404

        connection.execute("""
            INSERT INTO claims
            (item_id, claimant_name, message, status)
            VALUES (?, ?, ?, 'Pending')
        """, (item_id, claimant_name, message))

        connection.commit()
        connection.close()

        flash("Your claim has been submitted successfully!", "success")
        return redirect("/claim")

    return render_template("claim.html")


# Admin Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect("/admin")

        return render_template(
            "login.html",
            error="Incorrect username or password."
        )

    return render_template("login.html")


# Admin Logout
@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect("/login")


# Approve or Reject Claim
@app.route("/update_claim/<int:claim_id>/<status>", methods=["POST"])
def update_claim(claim_id, status):
    if not session.get("admin_logged_in"):
        return redirect("/login")

    if status not in ["Approved", "Rejected"]:
        return "Invalid claim status.", 400

    connection = sqlite3.connect("lostfound.db")
    connection.execute(
        "UPDATE claims SET status = ? WHERE id = ?",
        (status, claim_id)
    )
    connection.commit()
    connection.close()

    return redirect("/admin")


# Admin Dashboard
@app.route("/admin")
def admin():
    if not session.get("admin_logged_in"):
        return redirect("/login")

    connection = sqlite3.connect("lostfound.db")

    total_items = connection.execute(
        "SELECT COUNT(*) FROM items"
    ).fetchone()[0]

    lost_items = connection.execute(
        "SELECT COUNT(*) FROM items WHERE item_type='Lost'"
    ).fetchone()[0]

    found_items = connection.execute(
        "SELECT COUNT(*) FROM items WHERE item_type='Found'"
    ).fetchone()[0]

    total_claims = connection.execute(
        "SELECT COUNT(*) FROM claims"
    ).fetchone()[0]

    claims = connection.execute("""
        SELECT id, item_id, claimant_name, message, status
        FROM claims ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template(
        "admin.html",
        total_items=total_items,
        lost_items=lost_items,
        found_items=found_items,
        total_claims=total_claims,
        claims=claims
    )


if __name__ == "__main__":
    app.run(debug=True)
