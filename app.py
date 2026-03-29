import os
from flask import Flask, render_template, request
import mysql.connector

app = Flask(__name__)

def get_db():
    return mysql.connector.connect(
        host=os.environ.get("MYSQLHOST"),
        user=os.environ.get("MYSQLUSER"),
        password=os.environ.get("MYSQLPASSWORD"),
        database=os.environ.get("MYSQLDATABASE"),
        port=int(os.environ.get("MYSQLPORT", 3306)),
        auth_plugin="mysql_native_password",
        use_pure=True
    )

# HOME
@app.route('/')
def home():
    return render_template('home.html')

# ADD MEMBER
@app.route('/add_member', methods=['GET', 'POST'])
def add_member():
    msg      = ""
    msg_type = ""
    if request.method == 'POST':
        try:
            conn   = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO member (name, email, phone, member_type) VALUES (%s,%s,%s,%s)",
                (request.form.get('name'),
                 request.form.get('email'),
                 request.form.get('phone'),
                 request.form.get('member_type'))
            )
            conn.commit()
            cursor.close()
            conn.close()
            msg      = "Member added successfully!"
            msg_type = "success"
        except Exception as e:
            msg      = "Error: " + str(e)
            msg_type = "error"
    return render_template('add_member.html', msg=msg, msg_type=msg_type)

# ADD BOOK
@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    msg      = ""
    msg_type = ""
    if request.method == 'POST':
        try:
            conn   = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO book (title, genre, publisher, year, copies_available) VALUES (%s,%s,%s,%s,%s)",
                (request.form.get('title'),
                 request.form.get('genre'),
                 request.form.get('publisher'),
                 request.form.get('year'),
                 1)
            )
            conn.commit()
            cursor.close()
            conn.close()
            msg      = "Book added successfully!"
            msg_type = "success"
        except Exception as e:
            msg      = "Error: " + str(e)
            msg_type = "error"
    return render_template('add_book.html', msg=msg, msg_type=msg_type)

# ISSUE BOOK
@app.route('/issue_book', methods=['GET', 'POST'])
def issue_book():
    msg      = ""
    msg_type = ""
    members  = []
    books    = []
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT member_id, name FROM member")
        members = cursor.fetchall()
        cursor.execute("SELECT book_id, title, copies_available FROM book WHERE copies_available > 0")
        books = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        msg      = "Error loading data: " + str(e)
        msg_type = "error"

    if request.method == 'POST':
        try:
            conn   = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO issue (member_id, book_id, issue_date, due_date, status) VALUES (%s,%s,CURDATE(),DATE_ADD(CURDATE(), INTERVAL 14 DAY),'issued')",
                (request.form.get('member_id'),
                 request.form.get('book_id'))
            )
            cursor.execute(
                "UPDATE book SET copies_available = copies_available - 1 WHERE book_id = %s",
                (request.form.get('book_id'),)
            )
            conn.commit()
            cursor.close()
            conn.close()
            msg      = "Book issued successfully!"
            msg_type = "success"
        except Exception as e:
            msg      = "Error: " + str(e)
            msg_type = "error"

    return render_template('issue_book.html', members=members, books=books,
                           msg=msg, msg_type=msg_type)

# RETURN BOOK
@app.route('/return_book', methods=['GET', 'POST'])
def return_book():
    msg      = ""
    msg_type = ""
    issued   = []
    fine_amt = None
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.issue_id, m.name, b.title, i.due_date
            FROM issue i
            JOIN member m ON i.member_id = m.member_id
            JOIN book   b ON i.book_id   = b.book_id
            WHERE i.status = 'issued'
        """)
        issued = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        msg      = "Error loading data: " + str(e)
        msg_type = "error"

    if request.method == 'POST':
        try:
            issue_id = request.form.get('issue_id')
            conn     = get_db()
            cursor   = conn.cursor()

            cursor.execute("SELECT book_id FROM issue WHERE issue_id = %s", (issue_id,))
            book_id = cursor.fetchone()[0]

            cursor.execute(
                "UPDATE issue SET return_date = CURDATE(), status = 'returned' WHERE issue_id = %s",
                (issue_id,)
            )
            cursor.execute(
                "UPDATE book SET copies_available = copies_available + 1 WHERE book_id = %s",
                (book_id,)
            )
            conn.commit()

            cursor.execute("SELECT fine_amount FROM fine WHERE issue_id = %s", (issue_id,))
            fine_row = cursor.fetchone()
            if fine_row:
                fine_amt = fine_row[0]
                msg      = f"Book returned. Fine of ₹{fine_amt} generated for late return."
                msg_type = "warning"
            else:
                msg      = "Book returned successfully! No fine."
                msg_type = "success"

            cursor.close()
            conn.close()
        except Exception as e:
            msg      = "Error: " + str(e)
            msg_type = "error"

    return render_template('return_book.html', issued=issued,
                           msg=msg, msg_type=msg_type, fine_amt=fine_amt)

# VIEW ISSUED
@app.route('/view_issued')
def view_issued():
    data = []
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.issue_id, m.name, b.title,
                   i.issue_date, i.due_date,
                   i.return_date, i.status
            FROM issue i
            JOIN member m ON i.member_id = m.member_id
            JOIN book   b ON i.book_id   = b.book_id
            ORDER BY i.issue_date DESC
        """)
        data = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception as e:
        data = []
    return render_template('view_issued.html', data=data)

if __name__ == '__main__':
    app.run(debug=False, use_reloader=False)