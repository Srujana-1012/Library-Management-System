from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "library_management_secret_key"


# ======================================================
# DATABASE INITIALIZATION
# ======================================================

def init_db():

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    # Admin Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        username TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    # Insert default admin only once
    cursor.execute("SELECT * FROM admin")

    if cursor.fetchone() is None:

        cursor.execute("""
        INSERT INTO admin(name, username, email, password)
        VALUES(?,?,?,?)
        """, (
            "Srujana S",
            "Srujana",
            "admin@library.com",
            "Srujana123"
        ))

    # Books Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        author TEXT NOT NULL,
        category TEXT NOT NULL,
        status TEXT DEFAULT 'Available',
        issued_to TEXT DEFAULT ''
    )
    """)

    # Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        usn TEXT UNIQUE NOT NULL,
        department TEXT NOT NULL,
        email TEXT,
        phone TEXT
    )
    """)

    # Issue History Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS issue_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        book_name TEXT,
        student_name TEXT,
        issue_date TEXT,
        return_date TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ======================================================
# LOGIN
# ======================================================

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("library.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name, username
            FROM admin
            WHERE email=? AND username=? AND password=?
        """, (email, username, password))

        admin = cursor.fetchone()

        conn.close()

        if admin:

            session["name"] = admin[0]
            session["username"] = admin[1]

            return redirect(url_for("dashboard"))

        else:
            return "Invalid Email, Username or Password"

    return render_template("login.html")

# ======================================================
# DASHBOARD
# ======================================================

@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    # Total Books
    cursor.execute("SELECT COUNT(*) FROM books")
    total_books = cursor.fetchone()[0]

    # Available Books
    cursor.execute("SELECT COUNT(*) FROM books WHERE status='Available'")
    available_books = cursor.fetchone()[0]

    # Issued Books
    cursor.execute("SELECT COUNT(*) FROM books WHERE status='Issued'")
    issued_books = cursor.fetchone()[0]

    # Total Students
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    # Recent Activity
    cursor.execute("""
        SELECT
            book_name,
            student_name,
            status,
            issue_date,
            return_date
        FROM issue_history
        ORDER BY id DESC
        LIMIT 5
    """)

    recent_activity = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        total_books=total_books,
        available_books=available_books,
        issued_books=issued_books,
        total_students=total_students,
        recent_activity=recent_activity
    )

# ======================================================
# ADD BOOK
# ======================================================

@app.route("/add_book", methods=["GET", "POST"])
def add_book():

    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        book_name = request.form["book_name"]
        author = request.form["author"]
        category = request.form["category"]

        conn = sqlite3.connect("library.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO books
            (name, author, category)
            VALUES (?, ?, ?)
        """, (book_name, author, category))

        conn.commit()
        conn.close()

        return redirect(url_for("books"))

    return render_template("add_book.html")


# ======================================================
# VIEW BOOKS
# ======================================================

@app.route("/books")
def books():

    if "username" not in session:
        return redirect(url_for("login"))

    search = request.args.get("search")

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    if search:

        cursor.execute(
            "SELECT * FROM books WHERE name LIKE ?",
            ('%' + search + '%',)
        )

    else:

        cursor.execute("SELECT * FROM books")

    books = cursor.fetchall()

    conn.close()

    return render_template(
        "books.html",
        books=books,
        username=session["username"]
    )

# ======================================================
# DELETE BOOK
# ======================================================

@app.route("/delete/<int:id>")
def delete_book(id):

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM books WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("books"))


# ======================================================
# EDIT BOOK
# ======================================================

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_book(id):

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    if request.method == "POST":

        book_name = request.form["book_name"]
        author = request.form["author"]
        category = request.form["category"]

        cursor.execute("""
            UPDATE books
            SET
                name=?,
                author=?,
                category=?
            WHERE id=?
        """, (book_name, author, category, id))

        conn.commit()
        conn.close()

        return redirect(url_for("books"))

    cursor.execute(
        "SELECT * FROM books WHERE id=?",
        (id,)
    )

    book = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_book.html",
        book=book,
        username=session["username"]
    )


# ======================================================
# ISSUE BOOK
# ======================================================

@app.route("/issue_book", methods=["GET", "POST"])
def issue_book():

    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        book_name = request.form["book_name"]
        student = request.form["student"]

        conn = sqlite3.connect("library.db")
        cursor = conn.cursor()

        # Check Book
        cursor.execute(
            "SELECT id, status FROM books WHERE name=?",
            (book_name,)
        )

        book = cursor.fetchone()

        if book is None:
            conn.close()
            return "Book not found!"

        book_id = book[0]
        status = book[1]

        # Check if already issued
        if status == "Issued":
            conn.close()
            return "This book is already issued."

        # Update Books Table
        cursor.execute("""
            UPDATE books
            SET
                status='Issued',
                issued_to=?
            WHERE id=?
        """, (student, book_id))

        # Save History
        cursor.execute("""
            INSERT INTO issue_history
            (
                book_id,
                book_name,
                student_name,
                issue_date,
                return_date,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            book_id,
            book_name,
            student,
            datetime.now().strftime("%d-%m-%Y"),
            "",
            "Issued"
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("history"))

    return render_template(
        "issue_book.html",
        username=session["username"]
    )
# ======================================================
# RETURN BOOK
# ======================================================

@app.route("/return_book/<int:id>")
def return_book(id):

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    # Update Books Table
    cursor.execute("""
        UPDATE books
        SET
            status='Available',
            issued_to=''
        WHERE id=?
    """, (id,))

    # Update Issue History
    cursor.execute("""
        UPDATE issue_history
        SET
            return_date=?,
            status='Returned'
        WHERE
            book_id=?
            AND status='Issued'
    """, (

        datetime.now().strftime("%d-%m-%Y"),
        id

    ))

    conn.commit()
    conn.close()

    return redirect(url_for("history"))
# ======================================================
# ISSUE HISTORY
# ======================================================

@app.route("/history")
def history():

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM issue_history
        ORDER BY id DESC
    """)

    history = cursor.fetchall()

    conn.close()

    return render_template(
        "history.html",
        history=history,
        username=session["username"]
    )

# ======================================================
# STUDENTS
# ======================================================

@app.route("/students")
def students():

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")

    students = cursor.fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=students,
        username=session["username"]
    )


# ======================================================
# ADD STUDENT
# ======================================================

@app.route("/add_student", methods=["GET", "POST"])
def add_student():

    if "username" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form["name"]
        usn = request.form["usn"]
        department = request.form["department"]
        email = request.form["email"]
        phone = request.form["phone"]

        conn = sqlite3.connect("library.db")
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO students
        (name, usn, department, email, phone)
        VALUES (?, ?, ?, ?, ?)
        """, (name, usn, department, email, phone))

        conn.commit()
        conn.close()

        return redirect(url_for("students"))

    return render_template(
        "add_student.html",
        username=session["username"]
    )


# ======================================================
# EDIT STUDENT
# ======================================================

@app.route("/edit_student/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    if request.method == "POST":

        name = request.form["name"]
        usn = request.form["usn"]
        department = request.form["department"]
        email = request.form["email"]
        phone = request.form["phone"]

        cursor.execute("""
        UPDATE students
        SET
            name=?,
            usn=?,
            department=?,
            email=?,
            phone=?
        WHERE id=?
        """, (name, usn, department, email, phone, id))

        conn.commit()
        conn.close()

        return redirect(url_for("students"))

    cursor.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    )

    student = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_student.html",
        student=student,
        username=session["username"]
    )


# ======================================================
# DELETE STUDENT
# ======================================================

@app.route("/delete_student/<int:id>")
def delete_student(id):

    if "username" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM students WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("students"))


# ======================================================
# LOGOUT
# ======================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ======================================================
# ERROR HANDLER (Optional)
# ======================================================

@app.errorhandler(404)
def page_not_found(error):

    return "<h2>404 - Page Not Found</h2>", 404


# ======================================================
# RUN APPLICATION
# ======================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )