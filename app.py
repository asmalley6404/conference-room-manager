import os
import re

from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required

# Configure application
app = Flask(__name__)
app.secret_key = "Send flash message."

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///conferencerooms.db")


def get_menu():
    buildings = db.execute("""
        SELECT buildings.id, buildings.building, rooms.id AS room_id, rooms.room_number
        FROM buildings
        LEFT JOIN rooms ON buildings.id = rooms.building_id
        ORDER BY buildings.id, rooms.room_number
    """)

    menu = {}
    for row in buildings:
        b = row["building"]
        if b not in menu:
            menu[b] = []
        if row["room_number"]:
            menu[b].append({"room_id": row["room_id"], "room_number": row["room_number"]})
    return menu



@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
def index():
    
    return render_template("index.html", menu=get_menu())


@app.route("/room/<int:room_id>")
def room_view(room_id):
    room = db.execute("SELECT * FROM rooms WHERE id = ?", room_id)
    devices = db.execute("SELECT * FROM devices WHERE room_id = ?", room_id)
    links = db.execute("SELECT * FROM room_links WHERE room_id = ?", room_id)
    
    building = None
    if room:
        building = db.execute("SELECT * FROM buildings WHERE id = ?", room[0]["building_id"])
        building = building[0] if building else None

    if not room:
        return apology("Room not found", 404)

    return render_template("room.html", room=room[0], devices=devices, links=links, building=building, menu=get_menu())


@app.route("/room/<int:room_id>/device/add", methods=["GET", "POST"])
def add_device(room_id):
    room = db.execute("SELECT * FROM rooms WHERE id = ?", room_id)
    if not room:
        return apology("Room not found", 404)

    if request.method == "POST":
        device_name = request.form.get("device_name")
        ip_address = request.form.get("ip_address").strip()
        hostname = request.form.get("hostname").strip().upper()

        # Basic validation
        if not device_name:
            flash("Device name is required.")
            return redirect(request.url)

        # IP address pattern validation (allow 'DHCP' or IPv4)
        if ip_address and ip_address.upper() != "DHCP":
            ip_pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
            if not re.match(ip_pattern, ip_address):
                flash("Invalid IP address format.")
                return redirect(request.url)

            # Check for IP conflicts
            existing = db.execute("SELECT * FROM devices WHERE ip_address = ?", ip_address)
            if existing:
                flash("That IP address is already assigned to another device.")
                return redirect(request.url)
            
        # Check for Hostname conflicts    
        if hostname:
            existing_hostname = db.execute("SELECT * FROM devices WHERE hostname = ?", hostname)
            if existing_hostname:
                flash("That hostname is already assigned to another device.")
                return redirect(request.url)


        # Insert new device
        db.execute("""
            INSERT INTO devices (room_id, device_name, ip_address, hostname)
            VALUES (?, ?, ?, ?)
        """, room_id, device_name, ip_address, hostname)

        flash("Device added successfully.")
        return redirect(url_for("room_view", room_id=room_id))

    return render_template("deviceadd.html", room=room[0], menu=get_menu())


@app.route("/room/<int:room_id>/device/delete", methods=["POST"])
def delete_devices(room_id):
    delete_ids = request.form.getlist("delete_ids")

    if delete_ids:
        # Delete all selected device IDs
        for device_id in delete_ids:
            db.execute("DELETE FROM devices WHERE id = ?", device_id)
        flash(f"{len(delete_ids)} device(s) deleted.")

    return redirect(url_for("room_view", room_id=room_id))

