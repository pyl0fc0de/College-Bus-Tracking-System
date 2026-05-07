from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = "bus_tracking_secret"


# ---------------- DATABASE CONNECTION ----------------
def get_db():
    conn = sqlite3.connect("bus_tracking.db")
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- HOME ----------------
@app.route("/")
def home():
    return "Server is running"


@app.route("/bts")
def bts():
    return render_template("bts.html")


# ---------------- STUDENT LOGIN ----------------
@app.route("/student-login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        regno = request.form["regno"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE user_id=? AND password=? AND role='student'",
            (regno, password)
        ).fetchone()

        conn.close()

        if user:
            session["student_id"] = user["user_id"]
            return redirect(url_for("student_dashboard"))

        return "Invalid Student ID or Password"

    return render_template("student-login.html")


# ---------------- STUDENT DASHBOARD ----------------
@app.route("/student-dashboard")
def student_dashboard():

    student_id = session.get("student_id")

    if not student_id:
        return redirect(url_for("student_login"))

    conn = get_db()

    student = conn.execute("""
        SELECT name, dept, year, bus_number, stop
        FROM students
        WHERE student_id=?
    """, (student_id,)).fetchone()

    conn.close()

    return render_template(
        "student.html",
        name=student["name"],
        dept=student["dept"],
        year=student["year"],
        bus_number=student["bus_number"],
        stop=student["stop"]
    )

# ---------------- EDIT PROFILE ----------------
@app.route("/edit_profile")
def edit_profile():
    return render_template("edit_profile.html")


@app.route("/update_profile", methods=["POST"])
def update_profile():

    name = request.form["name"]
    dept = request.form["dept"]
    year = request.form["year"]

    conn = get_db()

    conn.execute(
        "UPDATE students SET name=?, dept=?, year=? WHERE student_id=?",
        (name, dept, year, session["student_id"])
    )

    conn.commit()
    conn.close()

    return redirect(url_for("student_dashboard"))

# ---------------- DRIVER LOGIN ----------------
@app.route("/driver-login", methods=["GET", "POST"])
def driver_login():

    if request.method == "POST":

        regno = request.form["regno"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE user_id=? AND password=? AND role='driver'",
            (regno, password)
        ).fetchone()

        conn.close()

        if user:
            session["driver_id"] = user["user_id"]
            return redirect(url_for("driver_dashboard"))

        return "Invalid Driver ID or Password"

    return render_template("driver-login.html")


# ---------------- DRIVER DASHBOARD (FIXED) ----------------
@app.route("/driver-dashboard")
def driver_dashboard():

    driver_id = session.get("driver_id")

    if not driver_id:
        return redirect(url_for("driver_login"))

    conn = get_db()

    # Driver details
    driver = conn.execute("""
        SELECT name, bus_number
        FROM drivers
        WHERE driver_id=?
    """, (driver_id,)).fetchone()

    # Fetch student messages for this bus
    messages = conn.execute("""
        SELECT s.name, m.message_text, m.time_sent
        FROM messages m
        JOIN students s ON m.student_id = s.student_id
        WHERE m.bus_number = ?
        ORDER BY m.time_sent DESC
    """, (driver["bus_number"],)).fetchall()

    conn.close()

    return render_template(
        "driver.html",
        name=driver["name"],
        bus_number=driver["bus_number"],
        messages=messages
    )


# ---------------- ADMIN LOGIN ----------------
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        regno = request.form["regno"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE user_id=? AND password=? AND role='admin'",
            (regno, password)
        ).fetchone()

        conn.close()

        if user:
            session["admin_id"] = user["user_id"]
            return redirect(url_for("admin_dashboard"))

        return "Invalid Admin ID or Password"

    return render_template("admin-login.html")


# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin-dashboard")
def admin_dashboard():

    admin_id = session.get("admin_id")

    if not admin_id:
        return redirect(url_for("admin_login"))

    return render_template("admin.html")


# ---------------- TRACK BUS ----------------
@app.route('/track_bus')
def track_bus():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    student_id = session["student_id"]
    conn = get_db()

    student = conn.execute("""
        SELECT bus_number
        FROM students
        WHERE student_id=?
    """, (student_id,)).fetchone()

    bus = conn.execute("""
        SELECT *
        FROM buses
        WHERE bus_number=?
    """, (student["bus_number"],)).fetchone()

    conn.close()

    return render_template("track_bus.html", bus=bus)

# ---------------- TRACK BUS ADMIN ----------------
@app.route("/track_all_buses")
def track_all_buses():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    rows = conn.execute("""
        SELECT bus_number, latitude, longitude
        FROM buses
    """).fetchall()

    conn.close()

    # convert Row objects to dict
    buses = [dict(row) for row in rows]

    return render_template("track_all_buses.html", buses=buses)



# ---------------- SEND MESSAGE ----------------
@app.route('/send_message', methods=['POST'])
def send_message():

    if 'student_id' not in session:
        return redirect('/student-login')

    student_id = session['student_id']
    conn = get_db()

    student = conn.execute(
        "SELECT bus_number FROM students WHERE student_id=?",
        (student_id,)
    ).fetchone()

    message = request.form.get('message', '').strip()

    if not message:
        conn.close()
        return redirect('/student-dashboard')

    conn.execute("""
        INSERT INTO messages(student_id, bus_number, message_text, time_sent)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    """, (student_id, student['bus_number'], message))

    conn.commit()
    conn.close()

    return redirect('/student-dashboard')


# ---------------- UPDATE LOCATION ----------------
@app.route('/update_location', methods=['POST'])
def update_location():

    if 'driver_id' not in session:
        return "Unauthorized", 401

    driver_id = session['driver_id']
    data = request.get_json()

    conn = get_db()

    driver = conn.execute(
        "SELECT bus_number FROM drivers WHERE driver_id=?",
        (driver_id,)
    ).fetchone()

    conn.execute("""
        INSERT OR REPLACE INTO live_location
        (bus_number, latitude, longitude, time_updated)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    """, (driver['bus_number'], data['lat'], data['lng']))

    conn.commit()
    conn.close()

    return "OK"

# ---------------- ADMIN FUNCTIONS ----------------

# ================= ADD ROUTE =================
@app.route("/add-route", methods=["GET","POST"])
def add_route():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        conn = get_db()

        # insert route
        cursor = conn.execute("""
            INSERT INTO routes(route_name)
            VALUES (?)
        """, (request.form["route_name"],))

        route_id = cursor.lastrowid

        # insert bus
        conn.execute("""
            INSERT INTO buses(bus_number,route_id)
            VALUES (?,?)
        """,(
            request.form["bus_number"],
            route_id
        ))

        conn.commit()
        conn.close()

        return redirect("/admin-dashboard")

    return render_template("add_route.html")

# ================= EDIT ROUTES =================
@app.route("/edit-routes")
def edit_routes():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    routes = conn.execute("""
        SELECT routes.route_id,
               routes.route_name,
               buses.bus_number
        FROM routes
        LEFT JOIN buses
        ON routes.route_id = buses.route_id
    """).fetchall()

    conn.close()

    return render_template("edit_route.html", routes=routes)

# ================= UPDATE ROUTE =================
@app.route("/update-route", methods=["POST"])
def update_route():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    # update route
    conn.execute("""
        UPDATE routes
        SET route_name=?
        WHERE route_id=?
    """,(
        request.form["route_name"],
        request.form["route_id"]
    ))

    # update bus
    conn.execute("""
        UPDATE buses
        SET bus_number=?
        WHERE route_id=?
    """,(
        request.form["bus_number"],
        request.form["route_id"]
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("edit_routes"))


# ================= ADD STUDENT =================
@app.route("/add-student", methods=["GET","POST"])
def add_student():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        conn = get_db()
        conn.execute("""
            INSERT INTO students
            (student_id,name,dept,year,bus_number,stop)
            VALUES (?,?,?,?,?,?)
        """,(
            request.form["student_id"],
            request.form["name"],
            request.form["dept"],
            request.form["year"],
            request.form["bus_number"],
            request.form["stop"]
        ))

        conn.commit()
        conn.close()

        return redirect("/admin-dashboard")

    return render_template("add_student.html")


# ================= EDIT STUDENTS =================
@app.route("/edit-students")
def edit_students():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()

    return render_template("edit_student.html", students=students)


# ================= UPDATE STUDENT =================
@app.route("/update-student", methods=["POST"])
def update_student():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    conn.execute("""
        UPDATE students
        SET name=?, dept=?, year=?, bus_number=?, stop=?
        WHERE student_id=?
    """,(
        request.form["name"],
        request.form["dept"],
        request.form["year"],
        request.form["bus_number"],
        request.form["stop"],
        request.form["student_id"]
    ))

    conn.commit()
    conn.close()

    return redirect("/edit-students")


# ================= ADD DRIVER =================
@app.route("/add-driver", methods=["GET","POST"])
def add_driver():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        conn = get_db()
        conn.execute("""
            INSERT INTO drivers(driver_id,name,bus_number)
            VALUES (?,?,?)
        """,(
            request.form["driver_id"],
            request.form["name"],
            request.form["bus_number"]
        ))

        conn.commit()
        conn.close()

        return redirect("/admin-dashboard")

    return render_template("add_driver.html")


# ================= EDIT DRIVERS =================
@app.route("/edit-drivers")
def edit_drivers():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    drivers = conn.execute("SELECT * FROM drivers").fetchall()
    conn.close()

    return render_template("edit_driver.html", drivers=drivers)


# ================= UPDATE DRIVER =================
@app.route("/update-driver", methods=["POST"])
def update_driver():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()

    conn.execute("""
        UPDATE drivers
        SET name=?, bus_number=?
        WHERE driver_id=?
    """,(
        request.form["name"],
        request.form["bus_number"],
        request.form["driver_id"]
    ))

    conn.commit()
    conn.close()

    return redirect("/edit-drivers")
# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('bts'))


# ---------------- RUN SERVER ----------------
if __name__ == "__main__":
    app.run(debug=True)

