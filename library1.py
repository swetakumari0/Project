import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import hashlib
from datetime import datetime, timedelta
import os

DB_FILE = "library.db"

# ---------------------------
# Utility / DB layer
# ---------------------------
def get_db_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    first_time = not os.path.exists(DB_FILE)
    conn = get_db_conn()
    c = conn.cursor()
    # Users table: role -> 'admin' or 'student'
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT,
        role TEXT NOT NULL CHECK(role IN ('admin','student'))
    );

    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT,
        isbn TEXT UNIQUE,
        total_copies INTEGER DEFAULT 1,
        available_copies INTEGER DEFAULT 1,
        added_on TEXT
    );

    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        issue_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        return_date TEXT,
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)
    conn.commit()

    # If first time, add a default admin and sample data
    if first_time:
        pw_admin = hash_password("admin123")
        pw_student = hash_password("student123")
        try:
            c.execute("INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                      ("admin", pw_admin, "Library Admin", "admin"))
            c.execute("INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                      ("student1", pw_student, "Student One", "student"))
            # sample books

            
            sample_books = [
                ("Introduction to Algorithms", "CLRS", "9780262033848", 3),
                ("Clean Code", "Robert C. Martin", "9780132350884", 2),
                ("Learning Python", "Mark Lutz", "9781449355739", 1),
            ]
            for title, author, isbn, copies in sample_books:
                c.execute("INSERT INTO books (title, author, isbn, total_copies, available_copies, added_on) VALUES (?, ?, ?, ?, ?, ?)",
                          (title, author, isbn, copies, copies, datetime.now().isoformat()))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def verify_login(username, password):
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    if row["password_hash"] == hash_password(password):
        return {"id": row["id"], "username": row["username"], "full_name": row["full_name"], "role": row["role"]}
    return None

# Book CRUD
def add_book(title, author, isbn, copies):
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("INSERT INTO books (title, author, isbn, total_copies, available_copies, added_on) VALUES (?, ?, ?, ?, ?, ?)",
              (title, author, isbn, copies, copies, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def update_book(book_id, title, author, isbn, total_copies):
    conn = get_db_conn()
    c = conn.cursor()
    # adjust available_copies respecting previous totals
    c.execute("SELECT total_copies, available_copies FROM books WHERE id = ?", (book_id,))
    r = c.fetchone()
    if not r:
        conn.close()
        raise ValueError("Book not found")
    prev_total = r["total_copies"]
    prev_available = r["available_copies"]
    # New available = prev_available + (new_total - prev_total)
    new_available = prev_available + (total_copies - prev_total)
    if new_available < 0:
        new_available = 0
    c.execute("UPDATE books SET title=?, author=?, isbn=?, total_copies=?, available_copies=? WHERE id=?",
              (title, author, isbn, total_copies, new_available, book_id))
    conn.commit()
    conn.close()

def delete_book(book_id):
    conn = get_db_conn()
    c = conn.cursor()
    # Simple check: don't delete if issued
    c.execute("SELECT COUNT(*) as cnt FROM issues WHERE book_id = ? AND return_date IS NULL", (book_id,))
    if c.fetchone()["cnt"] > 0:
        conn.close()
        raise ValueError("Cannot delete book while it's issued to someone")
    c.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()

def search_books(query):
    conn = get_db_conn()
    c = conn.cursor()
    q = f"%{query}%"
    c.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?",
              (q, q, q))
    rows = c.fetchall()
    conn.close()
    return rows

# Issue / Return
def issue_book(book_id, user_id, days=14):
    conn = get_db_conn()
    c = conn.cursor()
    # check availability
    c.execute("SELECT available_copies FROM books WHERE id = ?", (book_id,))
    r = c.fetchone()
    if not r or r["available_copies"] <= 0:
        conn.close()
        raise ValueError("Book not available")
    issue_date = datetime.now()
    due_date = issue_date + timedelta(days=days)
    c.execute("INSERT INTO issues (book_id, user_id, issue_date, due_date) VALUES (?, ?, ?, ?)",
              (book_id, user_id, issue_date.isoformat(), due_date.isoformat()))
    c.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()

def return_book(issue_id):
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("SELECT book_id, return_date FROM issues WHERE id = ?", (issue_id,))
    r = c.fetchone()
    if not r:
        conn.close()
        raise ValueError("Issue record not found")
    if r["return_date"] is not None:
        conn.close()
        raise ValueError("Book already returned")
    c.execute("UPDATE issues SET return_date = ? WHERE id = ?", (datetime.now().isoformat(), issue_id))
    c.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id = ?", (r["book_id"],))
    conn.commit()
    conn.close()

# Reports
def get_issued_books():
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("""SELECT issues.id as issue_id, books.title, users.username, issues.issue_date, issues.due_date, issues.return_date
                 FROM issues JOIN books ON issues.book_id = books.id
                 JOIN users ON issues.user_id = users.id
                 ORDER BY issues.issue_date DESC""")
    rows = c.fetchall()
    conn.close()
    return rows

def get_overdue_books():
    conn = get_db_conn()
    c = conn.cursor()
    now = datetime.now().isoformat()
    c.execute("""SELECT issues.id as issue_id, books.title, users.username, issues.issue_date, issues.due_date
                 FROM issues JOIN books ON issues.book_id = books.id
                 JOIN users ON issues.user_id = users.id
                 WHERE issues.return_date IS NULL AND issues.due_date < ?
                 ORDER BY issues.due_date ASC""", (now,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_user_issues(user_id):
    conn = get_db_conn()
    c = conn.cursor()
    c.execute("""SELECT issues.id as issue_id, books.title, issues.issue_date, issues.due_date, issues.return_date
                 FROM issues JOIN books ON issues.book_id = books.id
                 WHERE issues.user_id = ?
                 ORDER BY issues.issue_date DESC""", (user_id,))
    rows = c.fetchall()
    conn.close()
    return rows

# ---------------------------
# GUI layer (Tkinter)
# ---------------------------
class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("900x600")
        self.resizable(False, False)
        self.current_user = None

        # Frames
        self.frames = {}
        for F in (LoginFrame, AdminDashboard, StudentDashboard):
            frame = F(self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginFrame")

    def show_frame(self, name):
        frame = self.frames[name]
        frame.tkraise()

    def login_success(self, user):
        self.current_user = user
        if user["role"] == "admin":
            self.frames["AdminDashboard"].refresh()
            self.show_frame("AdminDashboard")
        else:
            self.frames["StudentDashboard"].refresh()
            self.show_frame("StudentDashboard")
        # Notify about due/overdue
        self.notify_user_on_login()

    def logout(self):
        self.current_user = None
        self.show_frame("LoginFrame")

    def notify_user_on_login(self):
        # Admin sees overdue count
        if self.current_user["role"] == "admin":
            overdue = get_overdue_books()
            if overdue:
                messagebox.showwarning("Overdue Alert", f"There are {len(overdue)} overdue book(s). Check Reports.")
        else:
            # student: show their overdue items
            issues = get_user_issues(self.current_user["id"])
            overdue_count = 0
            for it in issues:
                if it["return_date"] is None and datetime.fromisoformat(it["due_date"]) < datetime.now():
                    overdue_count += 1
            if overdue_count:
                messagebox.showwarning("Overdue", f"You have {overdue_count} overdue book(s). Please return them.")

class LoginFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        lbl = ttk.Label(self, text="Library Management System", font=("Helvetica", 20))
        lbl.pack(pady=20)

        frm = ttk.Frame(self)
        frm.pack(pady=10)

        ttk.Label(frm, text="Username:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.username_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self.username_var).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frm, text="Password:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.password_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self.password_var, show="*").grid(row=1, column=1, padx=5, pady=5)

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Login", command=self.do_login).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Quit", command=self.master.destroy).pack(side="left", padx=5)

        # helper: quick credentials info
        notes = ttk.Label(self, text="Default admin: admin/admin123  |  student: student1/student123", foreground="gray")
        notes.pack(pady=8)

    def do_login(self):
        user = verify_login(self.username_var.get().strip(), self.password_var.get().strip())
        if user:
            self.username_var.set("")
            self.password_var.set("")
            self.master.login_success(user)
        else:
            messagebox.showerror("Login failed", "Invalid username or password")

# ---------------------------
# Admin dashboard
# ---------------------------
class AdminDashboard(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        header = ttk.Frame(self)
        header.pack(fill="x", pady=8)
        ttk.Label(header, text="Admin Dashboard", font=("Helvetica", 16)).pack(side="left", padx=10)
        ttk.Button(header, text="Logout", command=self.master.logout).pack(side="right", padx=10)

        content = ttk.Notebook(self)
        content.pack(expand=True, fill="both", padx=10, pady=10)

        # Tabs
        self.tab_manage_books = ttk.Frame(content)
        self.tab_manage_users = ttk.Frame(content)
        self.tab_issue_return = ttk.Frame(content)
        self.tab_reports = ttk.Frame(content)

        content.add(self.tab_manage_books, text="Manage Books")
        content.add(self.tab_manage_users, text="Manage Users")
        content.add(self.tab_issue_return, text="Issue / Return")
        content.add(self.tab_reports, text="Reports")

        self.build_manage_books()
        self.build_manage_users()
        self.build_issue_return()
        self.build_reports()

    def refresh(self):
        # refresh lists
        self.load_books()
        self.load_users()
        self.load_issues()
        self.populate_reports()

    # Manage Books tab:
    def build_manage_books(self):
        frm = ttk.Frame(self.tab_manage_books)
        frm.pack(fill="both", expand=True, padx=8, pady=8)

        left = ttk.Frame(frm)
        left.pack(side="left", fill="y", padx=8)

        ttk.Label(left, text="Books").pack(anchor="w")
        self.books_list = tk.Listbox(left, width=40, height=20)
        self.books_list.pack(side="left", fill="y")
        self.books_list.bind("<<ListboxSelect>>", self.on_book_select)
        scrollbar = ttk.Scrollbar(left, orient="vertical", command=self.books_list.yview)
        scrollbar.pack(side="left", fill="y")
        self.books_list.config(yscrollcommand=scrollbar.set)

        right = ttk.Frame(frm)
        right.pack(side="left", fill="both", expand=True, padx=8)

        form = ttk.Frame(right)
        form.pack(anchor="n", pady=10)

        ttk.Label(form, text="Title:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.b_title = tk.StringVar()
        ttk.Entry(form, textvariable=self.b_title, width=40).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form, text="Author:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.b_author = tk.StringVar()
        ttk.Entry(form, textvariable=self.b_author, width=40).grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form, text="ISBN:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.b_isbn = tk.StringVar()
        ttk.Entry(form, textvariable=self.b_isbn, width=40).grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(form, text="Copies:").grid(row=3, column=0, sticky="e", padx=5, pady=5)
        self.b_copies = tk.IntVar(value=1)
        ttk.Entry(form, textvariable=self.b_copies, width=10).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        btns = ttk.Frame(right)
        btns.pack(anchor="n", pady=10)
        ttk.Button(btns, text="Add Book", command=self.add_book_cmd).pack(side="left", padx=5)
        ttk.Button(btns, text="Update Book", command=self.update_book_cmd).pack(side="left", padx=5)
        ttk.Button(btns, text="Delete Book", command=self.delete_book_cmd).pack(side="left", padx=5)
        ttk.Button(btns, text="Refresh", command=self.load_books).pack(side="left", padx=5)

    def load_books(self):
        self.books_list.delete(0, tk.END)
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT id, title, author, isbn, available_copies, total_copies FROM books ORDER BY title")
        for row in c.fetchall():
            display = f"{row['id']}. {row['title']} — {row['author']} (ISBN:{row['isbn']}) [Avail {row['available_copies']}/{row['total_copies']}]"
            self.books_list.insert(tk.END, display)
        conn.close()

    def on_book_select(self, event):
        sel = self.books_list.curselection()
        if not sel: return
        idx_text = self.books_list.get(sel[0])
        # parse id from start "N. "
        book_id = int(idx_text.split(".")[0])
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM books WHERE id = ?", (book_id,))
        r = c.fetchone()
        conn.close()
        if r:
            self.selected_book_id = book_id
            self.b_title.set(r["title"])
            self.b_author.set(r["author"])
            self.b_isbn.set(r["isbn"])
            self.b_copies.set(r["total_copies"])

    def add_book_cmd(self):
        try:
            title = self.b_title.get().strip()
            if not title:
                raise ValueError("Title required")
            add_book(title, self.b_author.get().strip(), self.b_isbn.get().strip(), int(self.b_copies.get()))
            messagebox.showinfo("Success", "Book added")
            self.load_books()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def update_book_cmd(self):
        try:
            if not hasattr(self, "selected_book_id"):
                raise ValueError("Select a book first")
            update_book(self.selected_book_id, self.b_title.get().strip(), self.b_author.get().strip(), self.b_isbn.get().strip(), int(self.b_copies.get()))
            messagebox.showinfo("Success", "Book updated")
            self.load_books()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_book_cmd(self):
        try:
            if not hasattr(self, "selected_book_id"):
                raise ValueError("Select a book first")
            if not messagebox.askyesno("Confirm", "Delete this book?"):
                return
            delete_book(self.selected_book_id)
            messagebox.showinfo("Deleted", "Book deleted")
            self.load_books()
            # clear fields
            self.b_title.set("")
            self.b_author.set("")
            self.b_isbn.set("")
            self.b_copies.set(1)
            delattr(self, "selected_book_id")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # Manage Users tab (simple)
    def build_manage_users(self):
        frm = ttk.Frame(self.tab_manage_users)
        frm.pack(fill="both", expand=True, padx=8, pady=8)

        top = ttk.Frame(frm)
        top.pack(anchor="n", pady=6)
        ttk.Button(top, text="Add Student", command=self.add_student_dialog).pack(side="left", padx=5)
        ttk.Button(top, text="Refresh", command=self.load_users).pack(side="left", padx=5)

        self.users_list = tk.Listbox(frm, height=20)
        self.users_list.pack(fill="both", expand=True, padx=8, pady=8)
        self.load_users()

    def load_users(self):
        self.users_list.delete(0, tk.END)
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT id, username, full_name, role FROM users ORDER BY role, username")
        for r in c.fetchall():
            self.users_list.insert(tk.END, f"{r['id']}. {r['username']} ({r['full_name']}) - {r['role']}")
        conn.close()

    def add_student_dialog(self):
        username = simpledialog.askstring("New Student", "Username:")
        if not username: return
        full = simpledialog.askstring("Full name", "Full name:")
        pw = simpledialog.askstring("Password", "Password for this student:", show="*")
        if not pw:
            messagebox.showerror("Error", "Password required")
            return
        try:
            conn = get_db_conn()
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                      (username, hash_password(pw), full or "", "student"))
            conn.commit()
            conn.close()
            messagebox.showinfo("Added", "Student added")
            self.load_users()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # Issue / Return tab
    def build_issue_return(self):
        frm = ttk.Frame(self.tab_issue_return)
        frm.pack(fill="both", expand=True, padx=8, pady=8)

        left = ttk.Frame(frm)
        left.pack(side="left", fill="y", padx=8)
        ttk.Label(left, text="Users").pack(anchor="w")
        self.ir_users = tk.Listbox(left, width=30, height=15,exportselection=False)
        self.ir_users.pack(side="left", fill="y")
        scrollbar = ttk.Scrollbar(left, orient="vertical", command=self.ir_users.yview)
        scrollbar.pack(side="left", fill="y")
        self.ir_users.config(yscrollcommand=scrollbar.set)

        middle = ttk.Frame(frm)
        middle.pack(side="left", fill="y", padx=8)
        ttk.Label(middle, text="Books").pack(anchor="w")
        self.ir_books = tk.Listbox(middle, width=50, height=15,exportselection=False)
        self.ir_books.pack()
        self.ir_books.bind("<Double-Button-1>", lambda e: self.issue_selected())
        ttk.Label(middle, text="(Double-click a book to issue)").pack()

        right = ttk.Frame(frm)
        right.pack(side="left", fill="both", expand=True, padx=8)
        ttk.Button(right, text="Refresh Lists", command=self.load_issues).pack(pady=6)
        ttk.Label(right, text="Selected user's issued books:").pack(anchor="w")
        self.ir_user_issues = tk.Listbox(right, height=10)
        self.ir_user_issues.pack(fill="both", expand=True)
        ttk.Button(right, text="Return Selected Issue", command=self.return_selected_issue).pack(pady=6)

        self.load_issues()

    def load_issues(self):
        # load users
        self.ir_users.delete(0, tk.END)
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT id, username FROM users WHERE role='student' ORDER BY username")
        users = c.fetchall()
        for u in users:
            self.ir_users.insert(tk.END, f"{u['id']}. {u['username']}")
        # load available books
        self.ir_books.delete(0, tk.END)
        c.execute("SELECT id, title, author, available_copies FROM books ORDER BY title")
        books = c.fetchall()
        for b in books:
            self.ir_books.insert(tk.END, f"{b['id']}. {b['title']} — {b['author']} (Avail: {b['available_copies']})")
        conn.close()
        # bind selection
        self.ir_users.bind("<<ListboxSelect>>", lambda e: self.load_selected_user_issues())

    def get_selected_user_id(self):
        sel = self.ir_users.curselection()
        if not sel: return None
        text = self.ir_users.get(sel[0])
        return int(text.split(".")[0])

    def get_selected_book_id(self):
        sel = self.ir_books.curselection()
        if not sel: return None
        text = self.ir_books.get(sel[0])
        return int(text.split(".")[0])

    def issue_selected(self):
        user_id = self.get_selected_user_id()
        book_id = self.get_selected_book_id()
        if not user_id or not book_id:
            messagebox.showerror("Error", "Select a user and a book")
            return
        # ask for days
        days = simpledialog.askinteger("Days", "Issue for how many days?", initialvalue=14, minvalue=1, maxvalue=365)
        if days is None:
            return
        try:
            issue_book(book_id, user_id, days)
            messagebox.showinfo("Issued", "Book issued successfully")
            self.load_issues()
            self.load_books()  # refresh book lists in other tab
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def load_selected_user_issues(self):
        self.ir_user_issues.delete(0, tk.END)
        uid = self.get_selected_user_id()
        if not uid: return
        rows = get_user_issues(uid)
        for r in rows:
            rt = r["return_date"] or "Not returned"
            due = datetime.fromisoformat(r["due_date"]).strftime("%Y-%m-%d")
            self.ir_user_issues.insert(tk.END, f"{r['issue_id']}. {r['title']} — Due: {due} — {rt}")

    def return_selected_issue(self):
        sel = self.ir_user_issues.curselection()
        if not sel:
            messagebox.showerror("Error", "Select an issued record")
            return
        text = self.ir_user_issues.get(sel[0])
        issue_id = int(text.split(".")[0])
        try:
            return_book(issue_id)
            messagebox.showinfo("Returned", "Book returned successfully")
            self.load_issues()
            self.load_books()
        except Exception as e:
            messagebox.showerror("Error", str(e))


    # Reports tab
    def build_reports(self):
        frm = ttk.Frame(self.tab_reports)
        frm.pack(fill="both", expand=True, padx=8, pady=8)
        top = ttk.Frame(frm)
        top.pack(anchor="n", pady=6)
        ttk.Button(top, text="Issued Books Report", command=self.show_issued_report).pack(side="left", padx=6)
        ttk.Button(top, text="Overdue Report", command=self.show_overdue_report).pack(side="left", padx=6)
        ttk.Button(top, text="Export Issued CSV", command=self.export_issued_csv).pack(side="left", padx=6)

        self.report_box = tk.Text(frm, wrap="word")
        self.report_box.pack(fill="both", expand=True, pady=8)

    def populate_reports(self):
        self.report_box.delete("1.0", tk.END)

    def show_issued_report(self):
        rows = get_issued_books()
        self.report_box.delete("1.0", tk.END)
        self.report_box.insert(tk.END, "Issued Books Report\n\n")
        for r in rows:
            issue_date = datetime.fromisoformat(r["issue_date"]).strftime("%Y-%m-%d")
            due_date = datetime.fromisoformat(r["due_date"]).strftime("%Y-%m-%d")
            ret = r["return_date"]
            ret_txt = datetime.fromisoformat(ret).strftime("%Y-%m-%d") if ret else "Not returned"
            self.report_box.insert(tk.END, f"Issue ID {r['issue_id']}: {r['title']} -> {r['username']} | Issued: {issue_date} | Due: {due_date} | Returned: {ret_txt}\n")

    def show_overdue_report(self):
        rows = get_overdue_books()
        self.report_box.delete("1.0", tk.END)
        self.report_box.insert(tk.END, "Overdue Books Report\n\n")
        for r in rows:
            issue_date = datetime.fromisoformat(r["issue_date"]).strftime("%Y-%m-%d")
            due_date = datetime.fromisoformat(r["due_date"]).strftime("%Y-%m-%d")
            self.report_box.insert(tk.END, f"Issue ID {r['issue_id']}: {r['title']} -> {r['username']} | Issued: {issue_date} | Due: {due_date}\n")

    def export_issued_csv(self):
        import csv
        rows = get_issued_books()
        fn = "issued_report.csv"
        with open(fn, "w", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Issue ID", "Title", "Username", "Issue Date", "Due Date", "Return Date"])
            for r in rows:
                writer.writerow([r["issue_id"], r["title"], r["username"], r["issue_date"], r["due_date"], r["return_date"] or ""])
        messagebox.showinfo("Exported", f"Issued report exported to {fn}")

# ---------------------------
# Student Dashboard
# ---------------------------
class StudentDashboard(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        header = ttk.Frame(self)
        header.pack(fill="x", pady=8)
        ttk.Label(header, text="Student Portal", font=("Helvetica", 16)).pack(side="left", padx=10)
        ttk.Button(header, text="Logout", command=self.master.logout).pack(side="right", padx=10)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        search_frame = ttk.Frame(body)
        search_frame.pack(fill="x", pady=6)
        ttk.Label(search_frame, text="Search Books:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        ttk.Entry(search_frame, textvariable=self.search_var, width=60).pack(side="left", padx=5)
        ttk.Button(search_frame, text="Search", command=self.do_search).pack(side="left", padx=5)
        ttk.Button(search_frame, text="Refresh All", command=self.load_all_books).pack(side="left", padx=5)

        self.results = tk.Listbox(body, height=18)
        self.results.pack(fill="both", expand=True, padx=6, pady=6)
        self.results.bind("<Double-Button-1>", lambda e: self.show_book_details())

        bottom = ttk.Frame(body)
        bottom.pack(fill="x", pady=6)
        ttk.Button(bottom, text="My Issued Books", command=self.show_my_issues).pack(side="left", padx=5)

    def refresh(self):
        self.load_all_books()

    def do_search(self):
        q = self.search_var.get().strip()
        if not q:
            messagebox.showinfo("Info", "Enter a search term")
            return
        rows = search_books(q)
        self.results.delete(0, tk.END)
        for r in rows:
            self.results.insert(tk.END, f"{r['id']}. {r['title']} — {r['author']} (Avail: {r['available_copies']})")

    def load_all_books(self):
        self.results.delete(0, tk.END)
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT id, title, author, available_copies FROM books ORDER BY title")
        for r in c.fetchall():
            self.results.insert(tk.END, f"{r['id']}. {r['title']} — {r['author']} (Avail: {r['available_copies']})")
        conn.close()

    def show_book_details(self):
        sel = self.results.curselection()
        if not sel: return
        text = self.results.get(sel[0])
        book_id = int(text.split(".")[0])
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM books WHERE id = ?", (book_id,))
        r = c.fetchone()
        conn.close()
        if r:
            avail = r["available_copies"]
            info = f"Title: {r['title']}\nAuthor: {r['author']}\nISBN: {r['isbn']}\nAvailable copies: {avail}\n\n"
            if avail > 0:
                if messagebox.askyesno("Book Details", info + "Would you like to request issue?"):
                    # student cannot directly issue — we'll simulate a request by asking admin days or auto issue?
                    # For simplicity, auto-issue to logged-in student (with confirmation)
                    if messagebox.askyesno("Confirm", "Confirm issue this book to yourself?"):
                        try:
                            issue_book(book_id, self.master.current_user["id"], days=14)
                            messagebox.showinfo("Issued", "Book issued to you for 14 days")
                            self.load_all_books()
                        except Exception as e:
                            messagebox.showerror("Error", str(e))
            else:
                messagebox.showinfo("Book Details", info + "No copies available.")

    def show_my_issues(self):
        rows = get_user_issues(self.master.current_user["id"])
        if not rows:
            messagebox.showinfo("My Issues", "You have no issued books")
            return
        s = ""
        for r in rows:
            due = datetime.fromisoformat(r["due_date"]).strftime("%Y-%m-%d")
            returned = r["return_date"] and datetime.fromisoformat(r["return_date"]).strftime("%Y-%m-%d") or "Not returned"
            s += f"Issue {r['issue_id']}: {r['title']} | Due: {due} | Returned: {returned}\n"
        messagebox.showinfo("My Issued Books", s)

# ---------------------------
# App entrypoint
# ---------------------------
if __name__ == "__main__":
    init_db()
    app = LibraryApp()
    app.mainloop()