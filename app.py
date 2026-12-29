import os
import sqlite3
import uuid
from functools import wraps
from urllib.parse import quote
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "vaayuputhra-holidays-secret-2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "vaayuputhra.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

DEFAULT_OWNER_INFO = {
    "brand": "Vaayuputhra Holidays",
    "kannada_brand": "ವಾಯುಪುತ್ರ ಹಾಲಿಡೇಸ್",
    "name": "AJAY",
    "phone_display": "+91 9686061906",
    "phone_raw": "919686061906",
    "email": "Ajaygowdaajju1989@gmail.com",
    "banner_image": "images/vaayuputhra_banner.png",
    "profile_image": "images/ajay_owner.jpg",
}

DEFAULT_PLACES = [
    (
        "Mysore Local Sightseeing",
        "Local Tour",
        "1 Day (8–10 Hrs)",
        "Explore all iconic Mysore attractions in comfort: Mysore Palace, Sri Chamarajendra Zoo, Chamundi Hills, St. Philomena's Church, Jaganmohan Palace, and Brindavan Gardens (KRS).",
        "Palace • Zoo • Chamundi Hills • KRS",
        "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Bangalore Airport Drop & Pickup",
        "Airport Transfer",
        "3–3.5 Hours",
        "On-time, stress-free pickup and drop between Mysore and Kempegowda International Airport (BLR) with experienced highway drivers and clean AC Sedans & SUVs.",
        "24/7 Service • Punctual • AC Cabs",
        "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Madikeri (Coorg)",
        "Hill Station",
        "2 Days / 1 Night",
        "Discover the Scotland of India — Abbey Falls, Raja's Seat, Dubare Elephant Camp, Talacauvery, Golden Temple (Namdroling Monastery), and lush coffee plantations.",
        "Abbey Falls • Raja's Seat • Coffee Estates",
        "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Ooty (Udhagamandalam)",
        "Hill Station",
        "2–3 Days",
        "Scenic Nilgiri hills getaway covering Bandipur forest drive, Botanical Garden, Ooty Lake, Doddabetta Peak, Tea Factory, and Coonoor sightseeing.",
        "Tea Gardens • Ooty Lake • Doddabetta",
        "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Chikkamagaluru",
        "Hill Station",
        "2 Days / 1 Night",
        "Misty Western Ghats escape to Mullayanagiri Peak, Baba Budangiri, Hebbe Falls, Hirekolale Lake, Belur & Halebidu heritage temples.",
        "Mullayanagiri • Waterfalls • Coffee Trails",
        "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Kerala Tour Packages",
        "Multi-Day Tour",
        "3–5 Days",
        "Complete God's Own Country experience including Kochi, Alleppey backwaters & houseboats, Athirappilly Falls, and scenic coastal drives.",
        "Backwaters • Houseboats • Beaches",
        "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Munnar",
        "Hill Station",
        "2–3 Days",
        "Breathtaking rolling tea estates, Eravikulam National Park, Mattupetty Dam, Top Station, and serene misty viewpoints in Kerala.",
        "Tea Plantations • Eravikulam • Echo Point",
        "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=900&q=80",
    ),
    (
        "Wayanad",
        "Hill Station",
        "2 Days / 1 Night",
        "Lush green forests, Edakkal Caves, Banasura Sagar Dam, Soochipara Waterfalls, and Pookode Lake — just a scenic drive from Mysore.",
        "Edakkal Caves • Banasura Dam • Wildlife",
        "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=900&q=80",
    ),
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_owner_info():
    """Load owner details (including dynamically uploaded profile photo) from SQLite."""
    conn = get_db()
    row = conn.execute("SELECT * FROM site_settings WHERE id = 1").fetchone()
    conn.close()
    if row:
        return {
            "brand": row["brand"],
            "kannada_brand": row["kannada_brand"],
            "name": row["owner_name"],
            "phone_display": row["phone_display"],
            "phone_raw": row["phone_raw"],
            "email": row["email"],
            "banner_image": row["banner_image"],
            "profile_image": row["profile_image"],
        }
    return DEFAULT_OWNER_INFO.copy()


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS owners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS site_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            brand TEXT NOT NULL,
            kannada_brand TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            phone_display TEXT NOT NULL,
            phone_raw TEXT NOT NULL,
            email TEXT NOT NULL,
            banner_image TEXT NOT NULL,
            profile_image TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS places (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            duration TEXT,
            description TEXT,
            highlights TEXT,
            image_url TEXT NOT NULL,
            is_uploaded INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            traveler_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            destination TEXT NOT NULL,
            travel_date TEXT,
            vehicle_type TEXT,
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    if cur.execute("SELECT COUNT(*) FROM owners").fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO owners (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("ajay123")),
        )

    if cur.execute("SELECT COUNT(*) FROM site_settings").fetchone()[0] == 0:
        cur.execute(
            """
            INSERT INTO site_settings
            (id, brand, kannada_brand, owner_name, phone_display, phone_raw, email, banner_image, profile_image)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEFAULT_OWNER_INFO["brand"],
                DEFAULT_OWNER_INFO["kannada_brand"],
                DEFAULT_OWNER_INFO["name"],
                DEFAULT_OWNER_INFO["phone_display"],
                DEFAULT_OWNER_INFO["phone_raw"],
                DEFAULT_OWNER_INFO["email"],
                DEFAULT_OWNER_INFO["banner_image"],
                DEFAULT_OWNER_INFO["profile_image"],
            ),
        )

    if cur.execute("SELECT COUNT(*) FROM places").fetchone()[0] == 0:
        cur.executemany(
            """
            INSERT INTO places (name, category, duration, description, highlights, image_url, is_uploaded)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            DEFAULT_PLACES,
        )

    conn.commit()
    conn.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def owner_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("owner_logged_in"):
            flash("Please log in as the owner to access the dashboard.", "warning")
            return redirect(url_for("owner_login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def index():
    owner = get_owner_info()
    conn = get_db()
    category = request.args.get("category", "All")
    if category and category != "All":
        places = conn.execute(
            "SELECT * FROM places WHERE category = ? ORDER BY id ASC", (category,)
        ).fetchall()
    else:
        places = conn.execute("SELECT * FROM places ORDER BY id ASC").fetchall()
    categories = [
        row["category"]
        for row in conn.execute("SELECT DISTINCT category FROM places ORDER BY category").fetchall()
    ]
    conn.close()
    return render_template(
        "index.html",
        owner=owner,
        places=places,
        categories=categories,
        selected_category=category,
    )


@app.route("/inquire", methods=["POST"])
def inquire():
    owner = get_owner_info()
    traveler_name = request.form.get("traveler_name", "").strip()
    phone = request.form.get("phone", "").strip()
    destination = request.form.get("destination", "").strip()
    travel_date = request.form.get("travel_date", "").strip()
    vehicle_type = request.form.get("vehicle_type", "Sedan (Toyota Etios)").strip()
    message = request.form.get("message", "").strip()

    if not traveler_name or not phone or not destination:
        flash("Please fill in your name, phone number, and destination.", "danger")
        return redirect(url_for("index") + "#booking")

    conn = get_db()
    conn.execute(
        """
        INSERT INTO inquiries (traveler_name, phone, destination, travel_date, vehicle_type, message)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (traveler_name, phone, destination, travel_date, vehicle_type, message),
    )
    conn.commit()
    conn.close()

    wa_text = (
        f"Hello {owner['name']} ({owner['brand']}),%0A"
        f"I would like to book a trip!%0A"
        f"Name: {quote(traveler_name)}%0A"
        f"Phone: {quote(phone)}%0A"
        f"Destination: {quote(destination)}%0A"
        f"Travel Date: {quote(travel_date or 'Flexible')}%0A"
        f"Vehicle: {quote(vehicle_type)}%0A"
        f"Notes: {quote(message or 'None')}"
    )
    wa_url = f"https://wa.me/{owner['phone_raw']}?text={wa_text}"
    return redirect(wa_url)


@app.route("/owner/login", methods=["GET", "POST"])
def owner_login():
    owner = get_owner_info()
    if session.get("owner_logged_in"):
        return redirect(url_for("owner_dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        conn = get_db()
        owner_row = conn.execute(
            "SELECT * FROM owners WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if owner_row and check_password_hash(owner_row["password_hash"], password):
            session["owner_logged_in"] = True
            session["owner_username"] = owner_row["username"]
            flash(f"Welcome back, {owner['name']}!", "success")
            return redirect(url_for("owner_dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template("login.html", owner=owner)


@app.route("/owner/logout")
def owner_logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/owner/dashboard")
@owner_required
def owner_dashboard():
    owner = get_owner_info()
    conn = get_db()
    places = conn.execute("SELECT * FROM places ORDER BY id DESC").fetchall()
    inquiries = conn.execute("SELECT * FROM inquiries ORDER BY id DESC").fetchall()
    conn.close()
    return render_template(
        "owner_dashboard.html",
        owner=owner,
        places=places,
        inquiries=inquiries,
    )


@app.route("/owner/profile-photo", methods=["POST"])
@owner_required
def update_profile_photo():
    photo = request.files.get("profile_photo")
    if not photo or photo.filename == "":
        flash("Please choose an image file to upload.", "danger")
        return redirect(url_for("owner_dashboard"))

    if not allowed_file(photo.filename):
        flash("Invalid image format. Please upload PNG, JPG, JPEG, or WEBP.", "danger")
        return redirect(url_for("owner_dashboard"))

    ext = photo.filename.rsplit(".", 1)[1].lower()
    filename = f"owner_profile_{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    photo.save(save_path)
    new_rel_path = f"uploads/{filename}"

    conn = get_db()
    old_row = conn.execute("SELECT profile_image FROM site_settings WHERE id = 1").fetchone()
    if old_row and old_row["profile_image"].startswith("uploads/"):
        old_path = os.path.join(BASE_DIR, "static", old_row["profile_image"])
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass

    conn.execute(
        "UPDATE site_settings SET profile_image = ? WHERE id = 1",
        (new_rel_path,),
    )
    conn.commit()
    conn.close()

    flash("Owner profile photo updated! It is now live on the front page.", "success")
    return redirect(url_for("owner_dashboard"))


@app.route("/owner/places/add", methods=["POST"])
@owner_required
def add_place():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "Hill Station").strip()
    duration = request.form.get("duration", "").strip()
    description = request.form.get("description", "").strip()
    highlights = request.form.get("highlights", "").strip()
    image_url_input = request.form.get("image_url", "").strip()
    image_file = request.files.get("image_file")

    if not name:
        flash("Place name is required.", "danger")
        return redirect(url_for("owner_dashboard"))

    is_uploaded = 0
    final_image = image_url_input

    if image_file and image_file.filename != "":
        if allowed_file(image_file.filename):
            ext = image_file.filename.rsplit(".", 1)[1].lower()
            filename = f"{uuid.uuid4().hex}_{secure_filename(image_file.filename)}"
            if not filename.endswith(f".{ext}"):
                filename = f"{filename}.{ext}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image_file.save(save_path)
            final_image = f"uploads/{filename}"
            is_uploaded = 1
        else:
            flash("Invalid image format. Please upload PNG, JPG, JPEG, or WEBP.", "danger")
            return redirect(url_for("owner_dashboard"))

    if not final_image:
        final_image = "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=900&q=80"

    conn = get_db()
    conn.execute(
        """
        INSERT INTO places (name, category, duration, description, highlights, image_url, is_uploaded)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, category, duration, description, highlights, final_image, is_uploaded),
    )
    conn.commit()
    conn.close()

    flash(f"'{name}' added successfully with its image!", "success")
    return redirect(url_for("owner_dashboard"))


@app.route("/owner/places/delete/<int:place_id>", methods=["POST"])
@owner_required
def delete_place(place_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM places WHERE id = ?", (place_id,)).fetchone()
    if row:
        if row["is_uploaded"]:
            path = os.path.join(BASE_DIR, "static", row["image_url"])
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
        conn.execute("DELETE FROM places WHERE id = ?", (place_id,))
        conn.commit()
        flash(f"Deleted '{row['name']}'.", "info")
    conn.close()
    return redirect(url_for("owner_dashboard"))


@app.route("/owner/credentials", methods=["POST"])
@owner_required
def update_credentials():
    new_username = request.form.get("new_username", "").strip()
    new_password = request.form.get("new_password", "").strip()
    if not new_username or not new_password:
        flash("Both username and password are required.", "danger")
        return redirect(url_for("owner_dashboard"))

    conn = get_db()
    conn.execute(
        "UPDATE owners SET username = ?, password_hash = ? WHERE username = ?",
        (new_username, generate_password_hash(new_password), session.get("owner_username")),
    )
    conn.commit()
    conn.close()
    session["owner_username"] = new_username
    flash("Owner username and password updated successfully!", "success")
    return redirect(url_for("owner_dashboard"))


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)
