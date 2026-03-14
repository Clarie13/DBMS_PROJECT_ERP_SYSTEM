# admin_page.py
# Admin dashboard: Students | Teachers | Courses | Reports | Notices
# Works with backend.py for students & teachers. Manages notices.db next to backend module.

from tkinter import *
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
import sqlite3
import os
import datetime
import re
import backend
import csv
import statistics
import json

# ---------- helper paths for notices DB ----------
def _backend_dir():
    bf = getattr(backend, "__file__", None)
    if bf:
        return os.path.dirname(os.path.abspath(bf))
    return os.getcwd()

def _notices_db_path():
    return os.path.join(_backend_dir(), "notices.db")

def _ensure_notices_table():
    p = _notices_db_path()
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            body TEXT,
            published_at TEXT
        )
    """)
    con.commit()
    con.close()

def _insert_notice(title, body):
    p = _notices_db_path()
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("INSERT INTO notices (title, body, published_at) VALUES (?, ?, ?)",
                (title, body, datetime.datetime.now().isoformat()))
    con.commit()
    con.close()

def _list_notices():
    p = _notices_db_path()
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("SELECT id, title, body, published_at FROM notices ORDER BY id DESC")
    rows = cur.fetchall()
    con.close()
    return rows

def _delete_notice(nid):
    p = _notices_db_path()
    con = sqlite3.connect(p)
    cur = con.cursor()
    cur.execute("DELETE FROM notices WHERE id=?", (nid,))
    con.commit()
    con.close()

# ---------- main dashboard ----------
def open_admin_dashboard(parent, admin_username=None):
    """
    Open admin dashboard as Toplevel window.
    parent: the Tk root from starting page (must not be None).
    """
    if parent is None:
        raise ValueError("open_admin_dashboard requires a parent Tk instance")

    # Ensure backend tables exist
    try:
        if hasattr(backend, "admin_insert_default"):
            backend.admin_insert_default()
    except Exception:
        pass
    try:
        if hasattr(backend, "teacher_ensure_table"):
            backend.teacher_ensure_table()
    except Exception:
        pass
    try:
        if hasattr(backend, "student_ensure_table"):
            backend.student_ensure_table()
    except Exception:
        pass

    try:
        _ensure_notices_table()
    except Exception:
        pass

    # hide parent while dashboard is shown
    try:
        parent.withdraw()
    except Exception:
        pass

    win = Toplevel(parent)
    win.title("Admin Dashboard - SDMS")
    win.geometry("1150x720")
    win.minsize(900, 520)
    win.config(bg="#f5f9ff")

    def on_close():
        try:
            parent.deiconify()
        except Exception:
            pass
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)

    # ---------- layout containers ----------
    topbar = Frame(win, bg="#f5f9ff", height=72)
    topbar.pack(fill="x", padx=10, pady=(8,6))
    topbar.pack_propagate(False)

    content_wrap = Frame(win, bg="#f5f9ff")
    content_wrap.pack(fill="both", expand=True, padx=10, pady=6)

    # frames to swap
    students_frame = Frame(content_wrap, bg="#f5f9ff")
    teachers_frame = Frame(content_wrap, bg="#f5f9ff")
    courses_frame  = Frame(content_wrap, bg="#f5f9ff")
    reports_frame  = Frame(content_wrap, bg="#f5f9ff")
    notices_frame  = Frame(content_wrap, bg="#f5f9ff")

    active_frame = None
    def show_frame(frame):
        nonlocal active_frame
        if active_frame:
            active_frame.pack_forget()
        frame.pack(fill="both", expand=True)
        active_frame = frame

    # small helper to clear a frame
    def _clear_frame(frame):
        for w in frame.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass

    # ---------- STUDENTS VIEW ----------
    def build_students_view(frame):
        _clear_frame(frame)

        # left column: scrollable form + stats
        left = Frame(frame, bg="#f5f9ff", width=380)
        left.pack(side="left", fill="y", padx=(0,10))
        left.pack_propagate(False)

        stats = Frame(left, bg="white", bd=1)
        stats.pack(fill="x", pady=(6,8))
        Label(stats, text="Quick Stats", bg="white", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=8, pady=6)
        try:
            total_students = len(backend.view_all_students())
        except Exception:
            total_students = 0
        lbl_count = Label(stats, text=f"Students: {total_students}", bg="white", font=("Segoe UI", 10))
        lbl_count.pack(anchor="w", padx=8, pady=(0,8))

        # scrollable form inside left
        form_container = Frame(left, bg="#f5f9ff")
        form_container.pack(fill="both", expand=True)

        canvas = Canvas(form_container, bg="#f5f9ff", highlightthickness=0)
        vscroll = Scrollbar(form_container, orient=VERTICAL, command=canvas.yview)
        inner = Frame(canvas, bg="#f5f9ff")

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vscroll.set)

        canvas.pack(side="left", fill="both", expand=True)
        vscroll.pack(side="right", fill="y")

        # bind mousewheel when over canvas
        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        def _bind_mousewheel(e):
            canvas.bind("<MouseWheel>", _on_mousewheel)
        def _unbind_mousewheel(e):
            canvas.unbind("<MouseWheel>")

        canvas.bind("<Enter>", _bind_mousewheel)
        canvas.bind("<Leave>", _unbind_mousewheel)

        # form fields (map label -> StringVar)
        fields = {}
        def _add_field(label_text, default=""):
            var = StringVar(value=default)
            Label(inner, text=label_text, bg="#f5f9ff").pack(anchor="w", pady=(6,0), padx=6)
            Entry(inner, textvariable=var, width=32).pack(anchor="w", padx=6)
            fields[label_text] = var
            return var

        # fields (order chosen to match UI)
        _add_field("Username")
        _add_field("Password")
        _add_field("First Name")
        _add_field("Last Name")
        _add_field("Term")
        _add_field("GPA")
        _add_field("Attendance")
        _add_field("Father Name")
        _add_field("Mother Name")
        _add_field("D.O.B.")
        _add_field("Official Email")
        _add_field("College", "Graphic Era (Deemed to be University)")
        _add_field("Course", "BACHELOR OF TECHNOLOGY")
        _add_field("Specialization")
        _add_field("Year/Sem")
        _add_field("Branch", "CSE")
        _add_field("Section")
        _add_field("Class Roll No.")
        _add_field("Enroll No.")
        _add_field("University Roll No.")
        _add_field("HighSchool %")
        _add_field("Intermediate %")
        _add_field("Status", "Active")

        def clear_form():
            for v in fields.values():
                v.set("")

        # --------- functions that use fields and listbox must be inside this scope ---------
        def refresh_students_list():
            listbox.delete(0, END)
            try:
                rows = backend.view_all_students()
                for r in rows:
                    display = f"{r[0]} | {r[1]} | {r[3]} {r[4]} | Term: {r[5]} | GPA: {r[6]}"
                    listbox.insert(END, display)
            except Exception as e:
                messagebox.showerror("Error", f"Could not load students:\n{e}")

        def add_student_cmd():
            vals = {k: v.get().strip() for k, v in fields.items()}
            # required fields
            required = ["Username", "Password", "First Name", "Last Name", "Section", "Year/Sem"]
            missing = [f for f in required if not vals.get(f)]
            if missing:
                messagebox.showwarning("Missing", f"Required fields missing: {', '.join(missing)}")
                return

            # extract 4-digit year when present, else use raw Year/Sem
            m = re.search(r"(\d{4})", vals["Year/Sem"])
            year_val = m.group(1) if m else vals["Year/Sem"]

            try:
                backend.insert_student(
                    vals["Username"], vals["Password"],
                    vals["First Name"], vals["Last Name"],
                    vals["Term"], vals["GPA"], vals["Attendance"],
                    vals["Father Name"], vals["Mother Name"], vals["D.O.B."],
                    vals["Official Email"], vals["College"], vals["Course"],
                    vals["Specialization"], vals["Year/Sem"], vals["Branch"],
                    vals["Section"], vals["Class Roll No."], vals["Enroll No."],
                    vals["University Roll No."], vals["HighSchool %"], vals["Intermediate %"], vals["Status"]
                )

                # upsert marks entry in per-year marks DB (backend handles file creation)
                try:
                    if hasattr(backend, "upsert_marks_entry"):
                        ok = backend.upsert_marks_entry(year_val,
                                                       vals["Username"],
                                                       vals["First Name"],
                                                       vals["Last Name"],
                                                       vals["Section"],
                                                       course=vals.get("Course", ""),
                                                       marks={})
                    else:
                        ok = backend._upsert_marks_entry(year_val,
                                                        vals["Username"],
                                                        vals["First Name"],
                                                        vals["Last Name"],
                                                        vals["Section"],
                                                        vals.get("Course", ""),
                                                        marks={})
                    if not ok:
                        messagebox.showwarning("Marks DB", "Student added but could not create/update marks DB entry.")
                except Exception as e:
                    messagebox.showwarning("Marks DB", f"Student added but marks DB error: {e}")

                messagebox.showinfo("Success", "Student added/updated.")
                refresh_students_list()
                try:
                    lbl_count.config(text=f"Students: {len(backend.view_all_students())}")
                except Exception:
                    pass
                clear_form()
            except Exception as e:
                messagebox.showerror("Error", f"Insert failed:\n{e}")

        def delete_selected():
            sel = listbox.curselection()
            if not sel:
                messagebox.showerror("Error", "Select a record to delete!")
                return
            entry = listbox.get(sel[0])
            try:
                sid = int(entry.split("|")[0].strip())
            except Exception:
                messagebox.showerror("Error", "Unable to parse selected entry id.")
                return
            if not messagebox.askyesno("Confirm", "Delete this student?"):
                return
            try:
                backend.delete_student(sid)
                messagebox.showinfo("Deleted", "Record deleted successfully!")
                refresh_students_list()
                try:
                    lbl_count.config(text=f"Students: {len(backend.view_all_students())}")
                except Exception:
                    pass
            except Exception as e:
                messagebox.showerror("Error", f"Delete failed:\n{e}")

        def load_selected_student():
            sel = listbox.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select a student to load into form")
                return
            entry = listbox.get(sel[0])
            try:
                sid = int(entry.split("|")[0].strip())
            except Exception:
                messagebox.showerror("Error", "Unable to parse selected entry id.")
                return
            try:
                rows = backend.view_all_students()
                row = next((r for r in rows if r[0] == sid), None)
                if not row:
                    messagebox.showerror("Error", "Selected student not found in DB")
                    return
                # mapping: tuple indices -> form labels
                mapping = [
                    (1, "Username"), (2, "Password"), (3, "First Name"), (4, "Last Name"),
                    (5, "Term"), (6, "GPA"), (7, "Attendance"), (8, "Father Name"),
                    (9, "Mother Name"), (10, "D.O.B."), (11, "Official Email"), (12, "College"),
                    (13, "Course"), (14, "Specialization"), (15, "Year/Sem"), (16, "Branch"),
                    (17, "Section"), (18, "Class Roll No."), (19, "Enroll No."), (20, "University Roll No."),
                    (21, "HighSchool %"), (22, "Intermediate %"), (23, "Status")
                ]
                for idx, label in mapping:
                    val = row[idx] if row[idx] is not None else ""
                    fields[label].set(str(val))
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load student:\n{e}")

        def update_selected_student():
            vals = {k: v.get().strip() for k, v in fields.items()}
            if not vals["Username"]:
                messagebox.showwarning("Missing", "Username is required to update")
                return

            try:
                backend.insert_student(
                    vals["Username"], vals["Password"],
                    vals["First Name"], vals["Last Name"],
                    vals["Term"], vals["GPA"], vals["Attendance"],
                    vals["Father Name"], vals["Mother Name"], vals["D.O.B."],
                    vals["Official Email"], vals["College"], vals["Course"],
                    vals["Specialization"], vals["Year/Sem"], vals["Branch"],
                    vals["Section"], vals["Class Roll No."], vals["Enroll No."],
                    vals["University Roll No."], vals["HighSchool %"], vals["Intermediate %"], vals["Status"]
                )
            except Exception as e:
                messagebox.showerror("Error", f"Update failed:\n{e}")
                return

            # upsert marks DB if Year/Sem and Section present
            if vals.get("Year/Sem") and vals.get("Section"):
                m = re.search(r"(\d{4})", vals["Year/Sem"])
                year_val = m.group(1) if m else vals["Year/Sem"]
                try:
                    if hasattr(backend, "upsert_marks_entry"):
                        ok = backend.upsert_marks_entry(year_val,
                                                       vals["Username"],
                                                       vals["First Name"],
                                                       vals["Last Name"],
                                                       vals["Section"],
                                                       course=vals.get("Course", ""),
                                                       marks={})
                    else:
                        ok = backend._upsert_marks_entry(year_val,
                                                        vals["Username"],
                                                        vals["First Name"],
                                                        vals["Last Name"],
                                                        vals["Section"],
                                                        vals.get("Course", ""),
                                                        marks={})
                    if not ok:
                        messagebox.showwarning("Marks DB", "Student updated but could not update marks DB entry.")
                except Exception as exc:
                    # show detailed message but don't revert student update
                    messagebox.showerror("Marks DB Error", f"Student updated but marks DB upsert failed:\n{exc}")

            messagebox.showinfo("Updated", "Student record updated.")
            refresh_students_list()

        # Add / Clear buttons
        Button(inner, text="Add Student", bg="#007acc", fg="white", command=add_student_cmd).pack(pady=(8,6))
        Button(inner, text="Clear", bg="gray", fg="white", command=clear_form).pack()

        # right side: search + list + controls
        right = Frame(frame, bg="#f5f9ff")
        right.pack(side="left", fill="both", expand=True)

        search_row = Frame(right, bg="#f5f9ff")
        search_row.pack(fill="x", pady=(2,6))
        Label(search_row, text="Search username:", bg="#f5f9ff").pack(side="left")
        search_var = StringVar()
        Entry(search_row, textvariable=search_var, width=30).pack(side="left", padx=6)

        listbox = Listbox(right)
        listbox.pack(fill="both", expand=True, padx=6, pady=(0,6))
        s2 = Scrollbar(right, command=listbox.yview)
        s2.pack(side="right", fill="y")
        listbox.config(yscrollcommand=s2.set)

        def do_search():
            q = search_var.get().strip().lower()
            listbox.delete(0, END)
            try:
                rows = backend.view_all_students()
                for r in rows:
                    display = f"{r[0]} | {r[1]} | {r[3]} {r[4]} | Term: {r[5]} | GPA: {r[6]}"
                    if not q or q in str(r[1]).lower() or q in display.lower():
                        listbox.insert(END, display)
            except Exception as e:
                messagebox.showerror("Error", f"Search failed:\n{e}")

        Button(search_row, text="Search", command=do_search).pack(side="left", padx=6)

        controls = Frame(right, bg="#f5f9ff")
        controls.pack(fill="x", pady=(6,8))

        # Add control buttons (View All, Delete, Load, Update)
        btn_frame = Frame(controls, bg="#f5f9ff")
        btn_frame.pack(fill="x")
        Button(btn_frame, text="View All", bg="green", fg="white", command=refresh_students_list).pack(side="left", padx=6)
        Button(btn_frame, text="Delete Selected", bg="red", fg="white", command=delete_selected).pack(side="left", padx=6)
        Button(btn_frame, text="Load Selected", bg="#0e7", fg="black", command=load_selected_student).pack(side="left", padx=6)
        Button(btn_frame, text="Update Selected", bg="#007acc", fg="white", command=update_selected_student).pack(side="left", padx=6)

        refresh_students_list()

    # ---------- TEACHERS VIEW ----------
    def build_teachers_view(frame):
        _clear_frame(frame)

        left = Frame(frame, bg="#f5f9ff", width=360)
        left.pack(side="left", fill="y", padx=(0,10)); left.pack_propagate(False)

        Label(left, text="Add Teacher", bg="#f5f9ff", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=6, pady=(0,6))

        t_username = StringVar()
        t_password = StringVar()
        t_first = StringVar()
        t_last = StringVar()
        t_qual = StringVar()
        t_email = StringVar()
        t_phone = StringVar()

        def _label_entry(parent, label_text, var):
            Label(parent, text=label_text, bg="#f5f9ff").pack(anchor="w", padx=6, pady=(6,0))
            Entry(parent, textvariable=var, width=32).pack(anchor="w", padx=6)

        _label_entry(left, "Username", t_username)
        _label_entry(left, "Password", t_password)
        _label_entry(left, "First Name", t_first)
        _label_entry(left, "Last Name", t_last)
        _label_entry(left, "Qualifications", t_qual)
        _label_entry(left, "Official Email", t_email)
        _label_entry(left, "Phone", t_phone)

        def clear_teacher_form():
            t_username.set(""); t_password.set(""); t_first.set(""); t_last.set("")
            t_qual.set(""); t_email.set(""); t_phone.set("")

        def add_teacher_cmd():
            u = t_username.get().strip(); p = t_password.get().strip()
            if not u or not p:
                messagebox.showwarning("Missing", "Username and Password required")
                return
            try:
                backend.teacher_insert(u, p,
                                       first_name=t_first.get().strip(),
                                       last_name=t_last.get().strip(),
                                       qualifications=t_qual.get().strip(),
                                       email=t_email.get().strip(),
                                       phone=t_phone.get().strip())
                messagebox.showinfo("Success", "Teacher added/updated.")
                clear_teacher_form()
                refresh_teacher_list()
            except Exception as e:
                messagebox.showerror("Error", f"Insert failed:\n{e}")

        Button(left, text="Add Teacher", bg="#007acc", fg="white", command=add_teacher_cmd).pack(pady=(8,6))
        Button(left, text="Clear", bg="gray", fg="white", command=clear_teacher_form).pack()

        # right: list and search
        right = Frame(frame, bg="#f5f9ff")
        right.pack(side="left", fill="both", expand=True)

        search_row = Frame(right, bg="#f5f9ff")
        search_row.pack(fill="x", pady=(2,6))
        Label(search_row, text="Search username:", bg="#f5f9ff").pack(side="left")
        tsearch = StringVar()
        Entry(search_row, textvariable=tsearch, width=30).pack(side="left", padx=6)

        tlist = Listbox(right)
        tlist.pack(fill="both", expand=True, padx=6, pady=(0,6))
        sb = Scrollbar(right, command=tlist.yview)
        sb.pack(side="right", fill="y")
        tlist.config(yscrollcommand=sb.set)

        def refresh_teacher_list():
            tlist.delete(0, END)
            try:
                rows = backend.teacher_list()
                for r in rows:
                    tid = r[0]; uname = r[1]; fn = r[2] or ""; ln = r[3] or ""; quals = r[4] or ""
                    display = f"{tid} | {uname} | {fn} {ln} | {quals}"
                    tlist.insert(END, display)
            except Exception as e:
                messagebox.showerror("Error", f"Could not load teachers:\n{e}")

        def do_tsearch():
            q = tsearch.get().strip().lower()
            tlist.delete(0, END)
            try:
                rows = backend.teacher_list()
                for r in rows:
                    tid = r[0]; uname = r[1]; fn = r[2] or ""; ln = r[3] or ""; quals = r[4] or ""
                    display = f"{tid} | {uname} | {fn} {ln} | {quals}"
                    if not q or q in uname.lower() or q in display.lower():
                        tlist.insert(END, display)
            except Exception as e:
                messagebox.showerror("Error", f"Search failed:\n{e}")

        Button(search_row, text="Search", command=do_tsearch).pack(side="left", padx=6)

        btns = Frame(right, bg="#f5f9ff")
        btns.pack(fill="x", pady=(6,8))

        def delete_teacher_selected():
            sel = tlist.curselection()
            if not sel:
                messagebox.showerror("Error", "Select a teacher to delete")
                return
            ent = tlist.get(sel[0])
            try:
                tid = int(ent.split("|")[0].strip())
            except Exception:
                messagebox.showerror("Error", "Unable to parse id")
                return
            if not messagebox.askyesno("Confirm", "Delete selected teacher?"):
                return
            try:
                backend.teacher_delete(tid)
                refresh_teacher_list()
            except Exception as e:
                messagebox.showerror("Error", f"Delete failed: {e}")

        def load_selected_teacher():
            sel = tlist.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select a teacher to load into form")
                return
            ent = tlist.get(sel[0])
            try:
                tid = int(ent.split("|")[0].strip())
            except Exception:
                messagebox.showerror("Error", "Unable to parse selected id")
                return
            try:
                p = backend._db_path("teacher")
                con = sqlite3.connect(p)
                con.row_factory = sqlite3.Row
                cur = con.cursor()
                cur.execute("SELECT * FROM teacher WHERE id=?", (tid,))
                row = cur.fetchone()
                con.close()
                if not row:
                    messagebox.showerror("Error", "Teacher not found in DB")
                    return
                t_username.set(row["username"] or "")
                t_password.set(row["password"] or "")
                t_first.set(row["first_name"] or "")
                t_last.set(row["last_name"] or "")
                t_qual.set(row["qualifications"] or "")
                t_email.set(row["email"] or "")
                t_phone.set(row["phone"] or "")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load teacher:\n{e}")

        def update_selected_teacher():
            u = t_username.get().strip(); p = t_password.get().strip()
            if not u:
                messagebox.showwarning("Missing", "Username required")
                return
            try:
                backend.teacher_insert(u, p,
                                       first_name=t_first.get().strip(),
                                       last_name=t_last.get().strip(),
                                       qualifications=t_qual.get().strip(),
                                       email=t_email.get().strip(),
                                       phone=t_phone.get().strip())
                messagebox.showinfo("Updated", "Teacher record updated.")
                refresh_teacher_list()
            except Exception as e:
                messagebox.showerror("Error", f"Update failed:\n{e}")

        Button(btns, text="View All", bg="green", fg="white", command=refresh_teacher_list).pack(side="left", padx=6)
        Button(btns, text="Delete Selected", bg="red", fg="white", command=delete_teacher_selected).pack(side="left", padx=6)
        Button(btns, text="Load Selected", bg="#0e7", fg="black", command=load_selected_teacher).pack(side="left", padx=6)
        Button(btns, text="Update Selected", bg="#007acc", fg="white", command=update_selected_teacher).pack(side="left", padx=6)

        refresh_teacher_list()

    # ---------- COURSES VIEW (informational) ----------
    def build_courses_view(frame):
        _clear_frame(frame)

        container = Frame(frame, bg="#f5f9ff")
        container.pack(fill="both", expand=True)

        canvas = Canvas(container, bg="#f5f9ff", highlightthickness=0)
        vscroll = Scrollbar(container, orient=VERTICAL, command=canvas.yview)
        inner = Frame(canvas, bg="#f5f9ff")

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vscroll.set)

        canvas.pack(side="left", fill="both", expand=True)
        vscroll.pack(side="right", fill="y")

        def section_block(parent, title, desc, rows):
            sec = Frame(parent, bg="#f5f9ff")
            sec.pack(fill="x", pady=(12, 8), padx=12)

            Label(sec, text=title, bg="#f5f9ff", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0,6))
            Label(sec, text=desc, bg="#f5f9ff", justify=LEFT, wraplength=980, font=("Segoe UI", 10)).pack(anchor="w", pady=(0,8))

            header = Frame(sec, bg="#f5f9ff")
            header.pack(fill="x")
            Label(header, text="Stream", bg="#e9f3fb", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
            Label(header, text="Popular Courses", bg="#e9f3fb", font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="nsew", padx=2, pady=2)
            Label(header, text="Key Career Prospects", bg="#e9f3fb", font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="nsew", padx=2, pady=2)
            header.grid_columnconfigure(0, weight=1); header.grid_columnconfigure(1, weight=3); header.grid_columnconfigure(2, weight=2)

            tbl = Frame(sec, bg="#f5f9ff")
            tbl.pack(fill="x", pady=(6,0))
            for i, (c1, c2, c3) in enumerate(rows):
                Label(tbl, text=c1, anchor="nw", justify=LEFT, bg="#f5f9ff", font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="nw", padx=6, pady=6)
                Label(tbl, text=c2, anchor="nw", justify=LEFT, wraplength=520, bg="#f5f9ff", font=("Segoe UI", 10)).grid(row=i, column=1, sticky="nw", padx=6, pady=6)
                Label(tbl, text=c3, anchor="nw", justify=LEFT, wraplength=320, bg="#f5f9ff", font=("Segoe UI", 10)).grid(row=i, column=2, sticky="nw", padx=6, pady=6)
            tbl.grid_columnconfigure(0, weight=1); tbl.grid_columnconfigure(1, weight=3); tbl.grid_columnconfigure(2, weight=2)

        science_desc = ("Science students have options in engineering, medical, and pure sciences, "
                        "and are also eligible for many courses in other streams like management and law.")
        science_rows = [
            ("PCM (Physics, Chemistry, Maths)",
            "B.Tech/B.E. (CS, Mechanical, Civil etc.), B.Arch, B.Sc. (Physics, Chemistry, Mathematics, IT, Data Science), BCA",
            "Engineer, Architect, Software Developer, Data Analyst, Scientist, Pilot, IT Consultant"),
            ("PCB (Physics, Chemistry, Biology)",
            "MBBS, BDS, BAMS, BHMS, B.Sc. Nursing, B.Pharm, BPT (Physiotherapy), B.Sc. (Biological sciences)",
            "Doctor, Dentist, Surgeon, Nurse, Pharmacist, Physiotherapist, Research Assistant")
        ]

        commerce_desc = ("Commerce students can pursue careers in accounting, finance, business management, and related fields.")
        commerce_rows = [
            ("Degrees",
            "B.Com, B.Com (Hons), BBA, BMS, BA (Economics), Integrated BBA+MBA",
            "Accountant, Financial Analyst, Bank Officer, Business Manager"),
            ("Professional Certifications",
            "CA, CS, CMA, CFA, CFP",
            "Chartered Accountant, Company Secretary, Financial Planner")
        ]

        arts_desc = ("Arts students have a wide array of options in social sciences, media, design, and law.")
        arts_rows = [
            ("Degrees",
            "BA (Psychology, History, Political Science, English), BJMC, BFA, B.Des, BSW",
            "Journalist, Designer, Social Worker, Teacher, Content Writer"),
            ("Integrated / Management",
            "BA LLB (5-year), BBA, Hotel Management (BHM)",
            "Lawyer, Manager, Event Manager")
        ]

        all_desc = ("Short-term diplomas and vocational courses are available across streams. Integrated programs and professional diplomas help build skills.")
        all_rows = [
            ("Diplomas & Vocational",
            "IT diplomas, Web Design, Fashion Design, Graphic Design, Digital Marketing, Event Management",
            "Web Developer, Designer, Marketer, Event Planner"),
            ("Integrated Programs",
            "Integrated BBA+MBA, BCA+MCA, B.Tech+M.Tech",
            "Higher managerial and specialist roles")
        ]

        section_block(inner, "For Science Students", science_desc, science_rows)
        section_block(inner, "For Commerce Students", commerce_desc, commerce_rows)
        section_block(inner, "For Arts / Humanities Students", arts_desc, arts_rows)
        section_block(inner, "For All Streams", all_desc, all_rows)

        Frame(inner, height=20, bg="#f5f9ff").pack(fill="x")


    # ---------- REPORTS VIEW (full) ----------
    def build_reports_view(frame):
        _clear_frame(frame)

        container = Frame(frame, bg="#f5f9ff")
        container.pack(fill="both", expand=True, padx=12, pady=12)

        header = Frame(container, bg="#f5f9ff")
        header.pack(fill="x")
        Label(header, text="ERP Reports & Stats", bg="#f5f9ff", font=("Segoe UI", 16, "bold")).pack(anchor="w")

        # summary area (top)
        summary = Frame(container, bg="white", bd=1, relief="solid")
        summary.pack(fill="x", pady=(12, 10))
        summary.pack_propagate(False)
        Label(summary, text="Quick Summary", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=8, pady=6)

        # details area with two columns
        details = Frame(container, bg="#f5f9ff")
        details.pack(fill="both", expand=True)

        left = Frame(details, bg="#f5f9ff", width=420)
        left.pack(side="left", fill="y", padx=(0,10)); left.pack_propagate(False)

        right = Frame(details, bg="#f5f9ff")
        right.pack(side="left", fill="both", expand=True)

        # listbox on right to show breakdowns / logs
        Label(right, text="Breakdowns / Details", bg="#f5f9ff", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        breakdown_list = Listbox(right)
        breakdown_list.pack(fill="both", expand=True, padx=6, pady=(6,8))
        sb = Scrollbar(right, command=breakdown_list.yview); sb.pack(side="right", fill="y")
        breakdown_list.config(yscrollcommand=sb.set)

        # helper to compute stats
        def compute_stats():
            total_students = 0
            total_teachers = 0
            total_notices = 0
            avg_gpa = "N/A"
            avg_attendance = "N/A"
            status_counts = {}
            teacher_qual_counts = {}

            # students
            try:
                srows = backend.view_all_students() or []
                total_students = len(srows)
                gpas = []
                atts = []
                for r in srows:
                    try:
                        g = r[6]
                        if g is not None and str(g).strip() != "":
                            gpas.append(float(str(g).strip()))
                    except Exception:
                        pass
                    try:
                        a = r[7]
                        if a is not None and str(a).strip() != "":
                            at = str(a).strip().rstrip("%")
                            atts.append(float(at))
                    except Exception:
                        pass
                    try:
                        status = r[22] if len(r) > 22 else (r[-1] if r else "Unknown")
                        status = str(status).strip() or "Unknown"
                    except Exception:
                        status = "Unknown"
                    status_counts[status] = status_counts.get(status, 0) + 1

                if gpas:
                    avg_gpa = round(statistics.mean(gpas), 2)
                if atts:
                    avg_attendance = round(statistics.mean(atts), 2)
            except Exception as exc:
                breakdown_list.insert(END, f"Error reading students: {exc}")

            # teachers
            try:
                trows = backend.teacher_list() or []
                total_teachers = len(trows)
                for tr in trows:
                    qual = ""
                    try:
                        qual = tr[4] or ""
                    except Exception:
                        qual = ""
                    qual = str(qual).strip() or "Unspecified"
                    teacher_qual_counts[qual] = teacher_qual_counts.get(qual, 0) + 1
            except Exception as exc:
                breakdown_list.insert(END, f"Error reading teachers: {exc}")

            # notices
            try:
                nrows = _list_notices() or []
                total_notices = len(nrows)
            except Exception as exc:
                breakdown_list.insert(END, f"Error reading notices: {exc}")

            return {
                "total_students": total_students,
                "total_teachers": total_teachers,
                "total_notices": total_notices,
                "avg_gpa": avg_gpa,
                "avg_attendance": avg_attendance,
                "status_counts": status_counts,
                "teacher_qual_counts": teacher_qual_counts
            }

        # UI update for summary display
        stat_vars = {}
        labels_frame = Frame(summary, bg="white")
        labels_frame.pack(fill="x", padx=8, pady=(0,8))

        def _make_stat_row(parent, title, varname, col=0):
            f = Frame(parent, bg="white")
            f.grid(row=0, column=col, sticky="w", padx=8, pady=6)
            Label(f, text=title + ":", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left")
            stat_vars[varname] = Label(f, text="...", bg="white", font=("Segoe UI", 10))
            stat_vars[varname].pack(side="left", padx=(6,0))

        _make_stat_row(labels_frame, "Total Students", "total_students", col=0)
        _make_stat_row(labels_frame, "Total Teachers", "total_teachers", col=1)
        _make_stat_row(labels_frame, "Total Notices", "total_notices", col=2)
        _make_stat_row(labels_frame, "Avg GPA", "avg_gpa", col=3)
        _make_stat_row(labels_frame, "Avg Attendance", "avg_attendance", col=4)

        # controls
        ctl_frame = Frame(container, bg="#f5f9ff")
        ctl_frame.pack(fill="x", pady=(8,0))

        def refresh_report():
            breakdown_list.delete(0, END)
            data = compute_stats()
            stat_vars["total_students"].config(text=str(data["total_students"]))
            stat_vars["total_teachers"].config(text=str(data["total_teachers"]))
            stat_vars["total_notices"].config(text=str(data["total_notices"]))
            stat_vars["avg_gpa"].config(text=str(data["avg_gpa"]))
            stat_vars["avg_attendance"].config(text=str(data["avg_attendance"]))

            breakdown_list.insert(END, f"Students: {data['total_students']}")
            breakdown_list.insert(END, f"Teachers: {data['total_teachers']}")
            breakdown_list.insert(END, f"Notices: {data['total_notices']}")
            breakdown_list.insert(END, " ")
            breakdown_list.insert(END, f"Average GPA: {data['avg_gpa']}")
            breakdown_list.insert(END, f"Average Attendance: {data['avg_attendance']}")
            breakdown_list.insert(END, " ")
            breakdown_list.insert(END, "Student Status Breakdown:")
            for st, cnt in sorted(data["status_counts"].items(), key=lambda x: -x[1]):
                breakdown_list.insert(END, f"  {st}: {cnt}")
            breakdown_list.insert(END, " ")
            breakdown_list.insert(END, "Teacher Qualifications (top entries):")
            for qual, cnt in sorted(data["teacher_qual_counts"].items(), key=lambda x: -x[1])[:8]:
                breakdown_list.insert(END, f"  {qual}: {cnt}")
            breakdown_list.insert(END, " ")
            breakdown_list.insert(END, "Tip: Use 'Export CSV' to save these stats to a file.")

        def export_csv():
            data = compute_stats()
            rows = []
            rows.append(["metric", "value"])
            rows.append(["total_students", data["total_students"]])
            rows.append(["total_teachers", data["total_teachers"]])
            rows.append(["total_notices", data["total_notices"]])
            rows.append(["avg_gpa", data["avg_gpa"]])
            rows.append(["avg_attendance", data["avg_attendance"]])
            rows.append([])
            rows.append(["student_status", "count"])
            for k, v in data["status_counts"].items():
                rows.append([k, v])
            rows.append([])
            rows.append(["teacher_qualification", "count"])
            for k, v in data["teacher_qual_counts"].items():
                rows.append([k, v])

            try:
                bd = _backend_dir()
                fname = f"erp_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                fpath = os.path.join(bd, fname)
                with open(fpath, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    for r in rows:
                        writer.writerow(r)
                messagebox.showinfo("Exported", f"Report exported to:\n{fpath}")
            except Exception as e:
                messagebox.showerror("Export Failed", f"Could not export CSV:\n{e}")

        Button(ctl_frame, text="Refresh", bg="#007acc", fg="white", command=refresh_report).pack(side="left", padx=(4,6))
        Button(ctl_frame, text="Export CSV", bg="#0ea0e6", fg="white", command=export_csv).pack(side="left", padx=6)

        refresh_report()

    # ---------- NOTICES VIEW ----------
    def build_notices_view(frame):
        _clear_frame(frame)

        left = Frame(frame, bg="#f5f9ff", width=380)
        left.pack(side="left", fill="y", padx=(0,10)); left.pack_propagate(False)

        Label(left, text="Publish Notice", bg="#f5f9ff", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=6, pady=(4,6))
        n_title = StringVar()
        Label(left, text="Title", bg="#f5f9ff").pack(anchor="w", padx=6)
        Entry(left, textvariable=n_title, width=40).pack(anchor="w", padx=6)
        Label(left, text="Body", bg="#f5f9ff").pack(anchor="w", padx=6, pady=(6,0))
        n_body = Text(left, width=40, height=10)
        n_body.pack(anchor="w", padx=6)

        def publish_notice():
            t = n_title.get().strip()
            b = n_body.get("1.0", "end").strip()
            if not t or not b:
                messagebox.showwarning("Missing", "Title and body required")
                return
            try:
                _insert_notice(t, b)
                messagebox.showinfo("Published", "Notice published successfully.")
                n_title.set(""); n_body.delete("1.0", "end")
                refresh_notices()
            except Exception as e:
                messagebox.showerror("Error", f"Publish failed: {e}")

        Button(left, text="Publish Notice", bg="#007acc", fg="white", command=publish_notice).pack(pady=(8,6))
        Button(left, text="Clear", bg="gray", fg="white", command=lambda: (n_title.set(""), n_body.delete("1.0","end"))).pack()

        right = Frame(frame, bg="#f5f9ff")
        right.pack(side="left", fill="both", expand=True)
        Label(right, text="Published Notices", bg="#f5f9ff", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=6, pady=(6,0))
        nl = Listbox(right)
        nl.pack(fill="both", expand=True, padx=6, pady=(4,6))
        s3 = Scrollbar(right, command=nl.yview); s3.pack(side="right", fill="y"); nl.config(yscrollcommand=s3.set)

        def refresh_notices():
            nl.delete(0, END)
            try:
                rows = _list_notices()
                for r in rows:
                    display = f"{r[0]} | {r[1]} | {str(r[3])[:19]}"
                    nl.insert(END, display)
            except Exception as e:
                messagebox.showerror("Error", f"Could not load notices:\n{e}")

        def view_notice():
            sel = nl.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select a notice to view")
                return
            entry = nl.get(sel[0])
            nid = int(entry.split("|")[0].strip())
            try:
                rows = _list_notices()
                for r in rows:
                    if r[0] == nid:
                        top = Toplevel(win); top.title("Notice - " + r[1]); top.geometry("600x400")
                        Label(top, text=r[1], font=("Segoe UI", 12, "bold")).pack(pady=8)
                        st = ScrolledText(top, wrap=WORD); st.pack(fill="both", expand=True, padx=8, pady=8)
                        st.insert("1.0", f"Published at: {r[3]}\n\n{r[2]}"); st.config(state=DISABLED)
                        return
                messagebox.showerror("Error", "Notice not found")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load notice: {e}")

        def delete_notice_cmd():
            sel = nl.curselection()
            if not sel:
                messagebox.showwarning("Select", "Select a notice to delete")
                return
            nid = int(nl.get(sel[0]).split("|")[0].strip())
            if not messagebox.askyesno("Confirm", "Delete this notice?"): return
            try:
                _delete_notice(nid)
                refresh_notices()
            except Exception as e:
                messagebox.showerror("Error", f"Delete failed: {e}")

        btnf = Frame(right, bg="#f5f9ff"); btnf.pack(fill="x", pady=(6,8))
        Button(btnf, text="View", bg="green", fg="white", command=view_notice).pack(side="left", padx=6)
        Button(btnf, text="Delete", bg="red", fg="white", command=delete_notice_cmd).pack(side="left", padx=6)

        refresh_notices()

    # ---------- topbar tiles (buttons) ----------
    def make_tile(parent, text, builder_name):
        def _on_click():
            mapping = {
                "students": (students_frame, build_students_view),
                "teachers": (teachers_frame, build_teachers_view),
                "courses":  (courses_frame, build_courses_view),
                "reports":  (reports_frame, build_reports_view),
                "notices":  (notices_frame, build_notices_view),
            }
            frame, builder = mapping[builder_name]
            show_frame(frame)
            # lazy build
            if not getattr(frame, "_built", False):
                builder(frame)
                frame._built = True
        b = Button(parent, text=text, bg="#0ea0e6", fg="white", font=("Segoe UI", 11, "bold"),
                   relief="flat", command=_on_click)
        b.pack(side="left", padx=8, ipadx=12, ipady=8)
        return b

    make_tile(topbar, "Students", "students")
    make_tile(topbar, "Teachers", "teachers")
    make_tile(topbar, "Courses", "courses")
    make_tile(topbar, "Reports", "reports")
    make_tile(topbar, "Notices", "notices")

    # show students by default
    show_frame(students_frame)
    build_students_view(students_frame)
    students_frame._built = True

    # bottom logout
    foot = Frame(win, bg="#f5f9ff")
    foot.pack(fill="x", side="bottom", pady=8)
    Button(foot, text="Logout", width=12, bg="red", fg="white", command=on_close).pack(side="right", padx=12)

    try:
        win.focus_force()
    except Exception:
        pass

    return win

# end of file
