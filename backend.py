# backend.py
# ERP Backend: Handles admin, teacher, and student authentication & database operations.
# Each user type (admin, teacher, student) has its own SQLite database file.
# Also provides per-year marks databases (marksYYYY.db) helpers.

import os
import re
import json
import sqlite3
import datetime
from typing import List, Tuple, Any, Optional

# ---------- INTERNAL STATE ----------
_last_authenticated_teacher: Optional[str] = None  # Store last logged-in teacher name

# ---------- FILE / CONNECTION HELPERS ----------
def _module_dir() -> str:
    """Return directory where this backend file resides."""
    bf = getattr(__import__(__name__), "__file__", None)
    return os.path.dirname(os.path.abspath(bf)) if bf else os.getcwd()

def _db_path(name: str) -> str:
    """Return full path to the database file (e.g. admin.db, teacher.db, student.db)."""
    return os.path.join(_module_dir(), f"{name}.db")

def _connect(dbname: str) -> sqlite3.Connection:
    """Create and return a connection to the given database name."""
    path = _db_path(dbname)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con

# ---------- ADMIN FUNCTIONS ----------
def admin_insert_default() -> Tuple[bool, str]:
    """Ensure an admin account (admin/admin123) exists."""
    try:
        con = _connect("admin")
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT
            )
        """)
        cur.execute("SELECT id FROM admin WHERE username = ?", ("admin",))
        row = cur.fetchone()
        if row:
            cur.execute("UPDATE admin SET password=? WHERE id=?", ("admin123", row["id"]))
            action = "updated"
        else:
            cur.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", "admin123"))
            action = "inserted"
        con.commit()
        con.close()
        return True, f"Default admin {action} successfully."
    except Exception as e:
        return False, f"admin_insert_default failed: {e}"

def admin_validate(username: str, password: str) -> bool:
    """Validate admin credentials (ensures table exists)."""
    try:
        con = _connect("admin")
        cur = con.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS admin (id INTEGER PRIMARY KEY, username TEXT, password TEXT)")
        cur.execute("SELECT * FROM admin WHERE username=? AND password=?", (username, password))
        result = cur.fetchone()
        con.close()
        return result is not None
    except Exception:
        return False

# ---------- TEACHER FUNCTIONS (expanded schema) ----------
def teacher_ensure_table() -> None:
    """Create the teacher table with extended columns if it doesn't exist."""
    con = _connect("teacher")
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS teacher (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            first_name TEXT,
            last_name TEXT,
            qualifications TEXT,
            email TEXT,
            phone TEXT
        )
    """)
    con.commit()
    con.close()

def teacher_insert(username: str, password: str, first_name: str = "", last_name: str = "",
                   qualifications: str = "", email: str = "", phone: str = "") -> None:
    """
    Insert or update a teacher record.
    Uses username as the unique key (INSERT OR REPLACE behavior).
    """
    teacher_ensure_table()
    con = _connect("teacher")
    cur = con.cursor()
    # Use INSERT OR REPLACE with the existing row id (if any) to preserve primary key semantics
    cur.execute("""
        INSERT OR REPLACE INTO teacher (id, username, password, first_name, last_name, qualifications, email, phone)
        VALUES (
            COALESCE((SELECT id FROM teacher WHERE username=?), NULL),
            ?,?,?,?,?,?,?
        )
    """, (username, username, password, first_name, last_name, qualifications, email, phone))
    con.commit()
    con.close()

def teacher_search(username: str, password: str) -> List[sqlite3.Row]:
    """
    Validate teacher credentials and return rows (list of sqlite3.Row).
    Also stores the last authenticated teacher username in memory.
    """
    global _last_authenticated_teacher
    teacher_ensure_table()
    con = _connect("teacher")
    cur = con.cursor()
    cur.execute("SELECT * FROM teacher WHERE username=? AND password=?", (username, password))
    rows = cur.fetchall()
    con.close()
    if rows:
        _last_authenticated_teacher = username
    return rows

def teacher_list() -> List[Tuple[Any, ...]]:
    """Return a list of teachers (id, username, first_name, last_name, qualifications)."""
    teacher_ensure_table()
    con = _connect("teacher")
    cur = con.cursor()
    cur.execute("SELECT id, username, first_name, last_name, qualifications FROM teacher ORDER BY id")
    rows = cur.fetchall()
    con.close()
    # convert Row -> tuple for compatibility
    return [tuple(r) for r in rows]

def teacher_delete(teacher_id: int) -> None:
    """Delete teacher by id."""
    teacher_ensure_table()
    con = _connect("teacher")
    cur = con.cursor()
    cur.execute("DELETE FROM teacher WHERE id=?", (teacher_id,))
    con.commit()
    con.close()

def get_last_authenticated_teacher() -> Optional[str]:
    """Return the last successfully authenticated teacher username."""
    return _last_authenticated_teacher

# ---------- STUDENT FUNCTIONS (expanded schema to match admin UI) ----------
def student_ensure_table() -> None:
    """Create the student table with an id PK and full schema used by the admin UI."""
    con = _connect("student")
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            first TEXT,
            last TEXT,
            term TEXT,
            gpa TEXT,
            attendance TEXT,
            father_name TEXT,
            mother_name TEXT,
            dob TEXT,
            official_email TEXT,
            college TEXT,
            course TEXT,
            specialization TEXT,
            year_sem TEXT,
            branch TEXT,
            section TEXT,
            class_roll_no TEXT,
            enroll_no TEXT,
            university_roll_no TEXT,
            highschool_percent TEXT,
            intermediate_percent TEXT,
            status TEXT
        )
    """)
    con.commit()
    con.close()

def insert_student(username: str, password: str,
                   first: str, last: str,
                   term: str, gpa: str, attendance: str,
                   father_name: str = "", mother_name: str = "", dob: str = "",
                   official_email: str = "", college: str = "", course: str = "",
                   specialization: str = "", year_sem: str = "", branch: str = "",
                   section: str = "", class_roll_no: str = "", enroll_no: str = "",
                   university_roll_no: str = "", highschool_percent: str = "",
                   intermediate_percent: str = "", status: str = "Active") -> None:
    """
    Safe insert-or-replace by username (username must be UNIQUE in table).
    This version asserts parameter count before executing and constructs the
    VALUES placeholder string programmatically to avoid manual counting mistakes.
    """
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()

    # Columns we will insert (exclude id because it's AUTOINCREMENT)
    cols = [
        "username", "password", "first", "last", "term", "gpa", "attendance",
        "father_name", "mother_name", "dob", "official_email", "college", "course",
        "specialization", "year_sem", "branch", "section", "class_roll_no", "enroll_no",
        "university_roll_no", "highschool_percent", "intermediate_percent", "status"
    ]

    # Build params in the exact same order as cols
    params = [
        username, password, first, last, term, gpa, attendance,
        father_name, mother_name, dob, official_email, college, course,
        specialization, year_sem, branch, section, class_roll_no, enroll_no,
        university_roll_no, highschool_percent, intermediate_percent, status
    ]

    # Safety check - provide a clear error if counts don't match
    if len(cols) != len(params):
        # This should never happen if code is copied correctly.
        raise RuntimeError(f"insert_student internal error: expected {len(cols)} params but got {len(params)}")

    # Generate the placeholders string programmatically
    placeholders = ",".join(["?"] * len(cols))

    sql = f"INSERT OR REPLACE INTO student ({','.join(cols)}) VALUES ({placeholders})"
    cur.execute(sql, tuple(params))

    con.commit()
    con.close()

def view_all_students() -> List[Tuple[Any, ...]]:
    """Return all student records as tuples (matching the table columns order)."""
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()
    cur.execute("SELECT * FROM student ORDER BY id")
    rows = cur.fetchall()
    con.close()
    return [tuple(r) for r in rows]

def delete_student(student_id: int) -> None:
    """Delete a student record by ID."""
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()
    cur.execute("DELETE FROM student WHERE id=?", (student_id,))
    con.commit()
    con.close()

def student_login(username: str, password: str) -> List[sqlite3.Row]:
    """Validate student credentials and return matching rows."""
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()
    cur.execute("SELECT * FROM student WHERE username=? AND password=?", (username, password))
    rows = cur.fetchall()
    con.close()
    return rows

# --- add near other backend helpers (e.g. after student_ensure_table) ---

def _student_db_path() -> str:
    """Return full path to student.db located next to this backend module."""
    return os.path.join(_module_dir(), "student.db")

def student_exists(username: str) -> bool:
    """Return True if a student with given username exists."""
    if not username:
        return False
    try:
        con = _connect("student")
        cur = con.cursor()
        cur.execute("SELECT id FROM student WHERE username = ?", (username,))
        found = cur.fetchone() is not None
        con.close()
        return found
    except Exception:
        return False

def update_student_gpa(username: str, gpa) -> bool:
    """
    Update student's GPA.
    - username: student's username (string)
    - gpa: numeric (string/float/int) — validated to be between 0 and 10 (adjust if your scale differs)
    Returns True on success, raises ValueError for invalid input, raises Exception for DB errors.
    """
    if not username:
        raise ValueError("Username is required.")
    # validate/groom gpa
    try:
        gpa_val = float(gpa)
    except Exception:
        raise ValueError("GPA must be a number.")
    # Adjust range if your GPA scale differs (here assuming 0.0 - 10.0). Use 4.0 if you use 4-point scale.
    if not (0.0 <= gpa_val <= 10.0):
        raise ValueError("GPA must be between 0.0 and 10.0.")

    # ensure table exists
    student_ensure_table()
    if not student_exists(username):
        raise ValueError(f"Student '{username}' not found.")

    con = _connect("student")
    cur = con.cursor()
    cur.execute("UPDATE student SET gpa = ? WHERE username = ?", (str(gpa_val), username))
    con.commit()
    updated = cur.rowcount > 0
    con.close()
    return updated

def update_student_attendance(username: str, attendance) -> bool:
    """
    Update student's attendance.
    - attendance: numeric (string/float/int) — validated as percentage 0-100
    Returns True on success, raises ValueError for invalid input, raises Exception for DB errors.
    """
    if not username:
        raise ValueError("Username is required.")
    try:
        att_val = float(attendance)
    except Exception:
        raise ValueError("Attendance must be a number.")
    if not (0.0 <= att_val <= 100.0):
        raise ValueError("Attendance must be between 0 and 100.0.")

    student_ensure_table()
    if not student_exists(username):
        raise ValueError(f"Student '{username}' not found.")

    con = _connect("student")
    cur = con.cursor()
    cur.execute("UPDATE student SET attendance = ? WHERE username = ?", (str(att_val), username))
    con.commit()
    updated = cur.rowcount > 0
    con.close()
    return updated

# ---------- STUDENT INFO HELPERS ----------
def search_student_by_username(username: str) -> List[Tuple[Any, ...]]:
    """Search for a student by username and return tuple rows with selected fields."""
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()
    cur.execute("SELECT first, last, term, gpa, attendance, father_name, mother_name, dob, official_email FROM student WHERE username=?", (username,))
    rows = cur.fetchall()
    con.close()
    return [tuple(r) for r in rows]

def update_student_gpa_attendance(username: str, gpa: str, attendance: str) -> bool:
    """Update a student's GPA and attendance. Returns True if updated."""
    student_ensure_table()
    con = _connect("student")
    cur = con.cursor()
    cur.execute("UPDATE student SET gpa=?, attendance=? WHERE username=?", (gpa, attendance, username))
    con.commit()
    updated = cur.rowcount > 0
    con.close()
    return updated

# ---------- MARKS (per-year marksYYYY.db) ----------
# ---------- MARKS (per-year marksYYYY.db) - WITH COURSE FIELD ----------
import re
import json
import sqlite3
import datetime

def _marks_db_path_for_year(year: str):
    """
    Return path for marks DB for given year, e.g. marks2024.db
    placed in same directory as backend.py
    """
    s = str(year or "")
    m = re.search(r"(\d{4})", s)
    if m:
        ystr = m.group(1)
    else:
        # fallback: use sanitized string
        ystr = re.sub(r"[^\w\-]", "_", s).strip("_")
        if not ystr:
            ystr = "unknown"
    fname = f"marks{ystr}.db"
    return os.path.join(_module_dir(), fname), ystr

def _ensure_marks_table(year_field):
    """
    Create marks DB for year (if missing) and create table `marks`.
    Also ensure schema migration: if `course` column is missing, add it.
    Returns (db_path, year_string)
    """
    p, ystr = _marks_db_path_for_year(year_field)
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            year TEXT,
            first_name TEXT,
            last_name TEXT,
            section TEXT,
            marks TEXT,
            created_at TEXT,
            updated_at TEXT
        )
    """)
    con.commit()

    # --- Migration: ensure 'course' column exists (add if missing) ---
    try:
        cur.execute("PRAGMA table_info(marks)")
        cols = [row[1] for row in cur.fetchall()]
        if "course" not in cols:
            # Add the course column without destroying data
            cur.execute("ALTER TABLE marks ADD COLUMN course TEXT")
            con.commit()
    except Exception:
        # non-fatal; just continue
        pass

    con.close()
    return p, ystr


def _upsert_marks_entry(year_field, username, first_name="", last_name="", section="", course="", marks=None, raise_on_error=False):
    """
    Insert or update a marks row for the given username in that year's marks DB.
    - course: new parameter (string), stored in marks table
    - marks parameter can be a dict (will be JSON-dumped) or a string.
    Returns True on success, False on error (or raises if raise_on_error=True).
    """
    if not username:
        raise ValueError("username is required for marks upsert")
    con = None
    try:
        p, ystr = _ensure_marks_table(year_field)
        con = sqlite3.connect(p)
        cur = con.cursor()
        now = datetime.datetime.now().isoformat()

        # prepare marks string
        if marks is None:
            marks_text = json.dumps({})
        elif isinstance(marks, dict):
            marks_text = json.dumps(marks)
        else:
            marks_text = str(marks)

        # update first; if no row updated then insert
        cur.execute("""
            UPDATE marks
               SET year=?, first_name=?, last_name=?, section=?, course=?, marks=?, updated_at=?
             WHERE username=?
        """, (ystr, first_name, last_name, section, course, marks_text, now, username))

        if cur.rowcount == 0:
            cur.execute("""
                INSERT INTO marks (username, year, first_name, last_name, section, course, marks, created_at, updated_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (username, ystr, first_name, last_name, section, course, marks_text, now, now))

        con.commit()
        return True
    except Exception:
        import traceback, sys
        traceback.print_exc(file=sys.stderr)
        if raise_on_error:
            raise
        return False
    finally:
        try:
            if con:
                con.close()
        except Exception:
            pass

def _get_marks_entry(year_field, username):
    """
    Return the marks entry (as dict) for a username in the given year DB.
    Returns a dict with columns or None if not found.
    """
    if not username:
        return None
    p, _ = _ensure_marks_table(year_field)
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM marks WHERE username=?", (username,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    # parse marks JSON if possible
    try:
        m = json.loads(row["marks"]) if row["marks"] else {}
    except Exception:
        m = row["marks"]
    return {
        "id": row["id"],
        "username": row["username"],
        "year": row["year"],
        "first_name": row["first_name"],
        "last_name": row["last_name"],
        "section": row["section"],
        "course": row["course"],
        "marks": m,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"]
    }

def _list_marks_for_year(year_field):
    """
    Return list of marks entries (as dicts) for a given year DB, ordered by id.
    Each dict includes the new 'course' field.
    """
    p, _ = _ensure_marks_table(year_field)
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM marks ORDER BY id")
    rows = cur.fetchall()
    con.close()
    out = []
    for r in rows:
        try:
            m = json.loads(r["marks"]) if r["marks"] else {}
        except Exception:
            m = r["marks"]
        out.append({
            "id": r["id"],
            "username": r["username"],
            "year": r["year"],
            "first_name": r["first_name"],
            "last_name": r["last_name"],
            "section": r["section"],
            "course": r["course"],
            "marks": m,
            "created_at": r["created_at"],
            "updated_at": r["updated_at"]
        })
    return out

def _delete_marks_for_username(year_field, username):
    """
    Delete marks entry for username in the given year DB. Returns True if row deleted.
    """
    if not username:
        return False
    p, _ = _ensure_marks_table(year_field)
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("DELETE FROM marks WHERE username=?", (username,))
    deleted = cur.rowcount > 0
    con.commit()
    con.close()
    return deleted

# Public wrappers (if you prefer to call these from outside)
def marks_ensure_table(year_field):
    return _ensure_marks_table(year_field)

def upsert_marks_entry(year_field, username, first_name="", last_name="", section="", course="", marks=None, raise_on_error=False):
    return _upsert_marks_entry(year_field, username, first_name, last_name, section, course, marks, raise_on_error)

def get_marks_entry(year_field, username):
    return _get_marks_entry(year_field, username)

def list_marks_for_year(year_field):
    return _list_marks_for_year(year_field)

def delete_marks_for_username(year_field, username):
    return _delete_marks_for_username(year_field, username)

# ---------- INIT / UTILITY ----------
def ensure_all_defaults() -> None:
    """Ensure admin table and default admin exist (also ensures teacher/student tables)."""
    admin_insert_default()
    teacher_ensure_table()
    student_ensure_table()

if __name__ == "__main__":
    ok, msg = admin_insert_default()
    print("Admin Default Setup:", msg)
    teacher_ensure_table()
    student_ensure_table()
