from flask import Flask, render_template, request, redirect, session, flash, url_for
from db_config import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "student_management_secret"

serializer = URLSafeTimedSerializer(app.secret_key)
# ---------------- UPLOAD CONFIG ----------------
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form["full_name"]
        username = request.form["username"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect("/register")

        hashed_password = generate_password_hash(password)

        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("""
                INSERT INTO users(full_name, username, email, phone, password)
                VALUES(%s, %s, %s, %s, %s)
            """, (full_name, username, email, phone, hashed_password))
            conn.commit()
            flash("Registration Successful!", "success")
            return redirect("/login")
        except:
            flash("Username or Email already exists!", "danger")

        conn.close()

    return render_template("register.html")


# ---------------- HOME ----------------
@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user[5], password):
            session["user"] = username
            session["full_name"] = user[1]
            return redirect("/dashboard")
        else:
            flash("Invalid Credentials", "danger")

    return render_template("login.html")
# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students")
    total = cur.fetchone()[0]
    conn.close()

    return render_template("dashboard.html", total=total)


# ---------------- PROFILE ----------------
@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT full_name, username, email, phone ,profile_pic
        FROM users WHERE username=%s
    """, (session["user"],))
    user = cur.fetchone()
    conn.close()

    return render_template("profile.html", user=user)


# ---------------- EDIT PROFILE ----------------
@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        phone = request.form["phone"]

        # Handle image upload
        file = request.files.get("profile_pic")
        filename = None

        if file and file.filename != "":
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            cur.execute("""
                UPDATE users
                SET full_name=%s, email=%s, phone=%s, profile_pic=%s
                WHERE username=%s
            """, (full_name, email, phone, filename, session["user"]))

            # ⭐ IMPORTANT: update session so sidebar image changes
            session["profile_pic"] = filename

        else:
            cur.execute("""
                UPDATE users
                SET full_name=%s, email=%s, phone=%s
                WHERE username=%s
            """, (full_name, email, phone, session["user"]))

        conn.commit()
        conn.close()

        session["full_name"] = full_name
        flash("Profile updated successfully!", "success")
        return redirect("/profile")

    # GET request
    cur.execute("""
        SELECT full_name, email, phone, profile_pic
        FROM users WHERE username=%s
    """, (session["user"],))

    user = cur.fetchone()
    conn.close()

    return render_template("edit_profile.html", user=user)


# ---------------- CHANGE PASSWORD (LOGGED IN) ----------------
@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        current = request.form["current_password"]
        new = request.form["new_password"]
        confirm = request.form["confirm_password"]

        if new != confirm:
            flash("New passwords do not match!", "danger")
            return redirect("/change_password")

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT password FROM users WHERE username=%s",
                    (session["user"],))
        user = cur.fetchone()

        if not user or not check_password_hash(user[0], current):
            conn.close()
            flash("Current password incorrect!", "danger")
            return redirect("/change_password")

        hashed = generate_password_hash(new)
        cur.execute("UPDATE users SET password=%s WHERE username=%s",
                    (hashed, session["user"]))
        conn.commit()
        conn.close()

        flash("Password changed successfully!", "success")
        return redirect("/profile")

    return render_template("change_password.html")


# ---------------- ADD STUDENT ----------------
@app.route("/add", methods=["GET", "POST"])
def add_student():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        name = request.form["name"]
        roll = request.form["roll_no"]
        marks = request.form["marks"]

        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO students(name, roll_no, marks) VALUES(%s,%s,%s)",
                        (name, roll, marks))
            conn.commit()
            flash("Student added successfully!", "success")
        except:
            flash("Roll number already exists!", "danger")

        conn.close()
        return redirect("/add")

    return render_template("add_student.html")


# ---------------- VIEW STUDENTS ----------------
@app.route("/view")
def view_students():
    if "user" not in session:
        return redirect("/login")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students")
    students = cur.fetchall()
    conn.close()

    return render_template("view_students.html", students=students)

#----------------- Delete ----------------
@app.route('/delete/<int:id>')
def delete_student(id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM students WHERE student_id=%s",(id,))
    conn.commit()

    cursor.close()
    conn.close()

    return redirect('/view')
#----------------- Edit ------------------
@app.route("/update/<int:id>", methods=["GET","POST"])
def update_student(id):

    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        roll = request.form["roll_no"]
        marks = request.form["marks"]

        cursor.execute(
            "UPDATE students SET name=%s, roll_no=%s, marks=%s WHERE student_id=%s",
            (name, roll, marks, id)
        )

        conn.commit()
        return redirect("/view")

    # FIX HERE
    cursor.execute("SELECT * FROM students WHERE student_id=%s", (id,))
    student = cursor.fetchone()

    return render_template("edit_student.html", student=student)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")
# ---------------- EDIT PROFILE PICTURE ----------------
@app.route("/edit_profile_picture", methods=["GET", "POST"])
def edit_profile_picture():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        file = request.files.get("profile_pic")

        if file and file.filename != "":
            if allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

                conn = get_connection()
                cur = conn.cursor()
                cur.execute("""
                    UPDATE users
                    SET profile_pic=%s
                    WHERE username=%s
                """, (filename, session["user"]))
                conn.commit()
                conn.close()

                flash("Profile picture updated!", "success")
                return redirect("/profile")
            else:
                flash("Only PNG, JPG, JPEG allowed!", "danger")

    return render_template("edit_profile_picture.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)