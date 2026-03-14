# teacher_page.py
# Teacher profile/dashboard only — no login UI.
# Call from Startingpage.py (or admin code):
#     teacher_page.open_teacher_window(parent, teacher_row)
from tkinter import *
from tkinter import messagebox, filedialog, ttk
import sqlite3
import os
import shutil
import backend
import datetime

# Pillow (optional). If not installed behavior falls back to initials / simple image handling.
try:
    from PIL import Image, ImageTk, ImageDraw
    _HAS_PIL = True
except Exception:
    _HAS_PIL = False

# ----------------- Helpers -----------------
def _backend_dir():
    """Return directory where backend.py resides."""
    bf = getattr(backend, "__file__", None)
    if bf:
        return os.path.dirname(os.path.abspath(bf))
    return os.getcwd()

def _assets_dir():
    """Return assets directory next to backend.py"""
    return os.path.join(_backend_dir(), "assets")

def _notices_db_path():
    return os.path.join(_backend_dir(), "notices.db")

def _list_notices():
    """Return list of rows (id, title, body, published_at) ordered desc by id."""
    p = _notices_db_path()
    if not os.path.exists(p):
        return []
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    try:
        cur.execute("SELECT id, title, body, published_at FROM notices ORDER BY id DESC")
        rows = cur.fetchall()
    except Exception:
        rows = []
    con.close()
    return rows

# ----------------- Main window builder -----------------
def open_teacher_window(parent, teacher_row=None, teacher_name=None):
    """
    Open the teacher profile as a Toplevel child of `parent`.

    Accepts either:
      - teacher_row: a sequence/tuple-like row (id, username, password, first_name, last_name, qualifications, email, phone)
      - OR teacher_name: a username string; the function will lookup the full row in teacher.db

    If both are provided, teacher_row takes precedence.
    """
    if parent is None:
        raise ValueError("open_teacher_window(parent, ...) requires a parent Tk instance.")

    # If caller provided a username instead of a row, try to load the full row from teacher.db
    if teacher_row is None and teacher_name:
        try:
            teacher_db = os.path.join(os.path.dirname(os.path.abspath(backend.__file__)), "teacher.db")
            con = sqlite3.connect(teacher_db)
            con.row_factory = sqlite3.Row
            cur = con.cursor()
            cur.execute(
                "SELECT id, username, password, first_name, last_name, qualifications, email, phone "
                "FROM teacher WHERE username = ?",
                (teacher_name.strip(),)
            )
            row = cur.fetchone()
            con.close()
            if row:
                teacher_row = tuple(row)
            else:
                messagebox.showerror("Error", f"Teacher '{teacher_name}' not found in database.")
                return None
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load teacher data:\n{e}")
            return None

    if not teacher_row:
        raise ValueError("open_teacher_window requires teacher_row or teacher_name to locate the teacher.")

    # safe accessor
    def get(idx, default=""):
        try:
            v = teacher_row[idx]
            return "" if v is None else str(v)
        except Exception:
            return default

    # Extract fields (must match backend teacher schema)
    tid            = get(0)
    username       = get(1)
    first_name     = get(3)
    last_name      = get(4)
    qualifications = get(5)
    email          = get(6)
    phone          = get(7)

    # hide parent while window active
    try:
        parent.withdraw()
    except Exception:
        pass

    win = Toplevel(parent)
    win.title(f"Teacher Profile - {first_name} {last_name}".strip())
    win.geometry("980x720")
    win.minsize(720, 480)
    win.config(bg="#f5f9ff")

    # keep refs to images to avoid GC
    win._images = {}

    def on_close():
        try:
            parent.deiconify()
        except Exception:
            pass
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)

    # ---------------- TOP BAR (logo left, info right) ----------------
    top_frame = Frame(win, bg="#0fa2e6", height=70)
    top_frame.pack(fill="x", side="top")
    top_frame.pack_propagate(False)

    # LEFT: Graphic Era logo (assets/graphic_era.jpg preferred)
    logo_frame = Frame(top_frame, bg="#0fa2e6")
    logo_frame.pack(side="left", padx=10, pady=6)

    assets_dir = _assets_dir()
    logo_candidates = ["2.png", "graphic_era.png", "logo.jpg", "logo.png"]
    logo_path = None
    for c in logo_candidates:
        p = os.path.join(assets_dir, c)
        if os.path.exists(p):
            logo_path = p
            break

    if _HAS_PIL and logo_path:
        try:
            img = Image.open(logo_path).convert("RGBA")
            target_w = 180
            ratio = target_w / float(img.width)
            target_h = int(img.height * ratio)
            img = img.resize((target_w, target_h), Image.LANCZOS)
            logo_img = ImageTk.PhotoImage(img)
            win._images["logo"] = logo_img
            logo_label = Label(logo_frame, image=logo_img, bg="#0fa2e6")
            logo_label.pack()
        except Exception:
            Label(logo_frame, text="Graphic Era", bg="#0fa2e6", fg="white", font=("Segoe UI", 16, "bold")).pack(padx=6, pady=6)
    else:
        Label(logo_frame, text="Graphic Era", bg="#0fa2e6", fg="white", font=("Segoe UI", 16, "bold")).pack(padx=6, pady=6)

    # RIGHT: teacher name + username
    right_info = Frame(top_frame, bg="#0fa2e6")
    right_info.pack(side="right", padx=12, pady=6)
    Label(right_info, text=f"{first_name} {last_name}".strip(),
          bg="#0fa2e6", fg="white", font=("Segoe UI", 12, "bold")).pack(anchor="e")
    Label(right_info, text=username, bg="#0fa2e6", fg="white", font=("Segoe UI", 9)).pack(anchor="e", pady=(0,4))

    # ---------------- MAIN CONTENT ----------------
    main = Frame(win, bg="#f5f9ff")
    main.pack(fill="both", expand=True, padx=12, pady=12)

    # Left column: profile card and details
    left_col = Frame(main, bg="#f5f9ff")
    left_col.pack(side="left", fill="y", padx=(0,12), pady=4)

    profile_card = Frame(left_col, bg="#0691d7", width=320, height=220)
    profile_card.pack(fill="x")
    profile_card.pack_propagate(False)

    # ---------------- Avatar + Upload (for teacher) ----------------
    avatar_canvas = Canvas(profile_card, width=110, height=110, bg="#0691d7", highlightthickness=0)
    avatar_canvas.create_oval(5,5,105,105, fill="#ffffff", outline="#ffffff")
    avatar_canvas.pack(pady=(16,6))

    # Where to save teacher uploaded photos
    teacher_photos_dir = os.path.join(assets_dir, "teacher_photos")
    os.makedirs(teacher_photos_dir, exist_ok=True)
    saved_photo_path = os.path.join(teacher_photos_dir, f"{username}.png")

    def draw_avatar_from_image(pil_image):
        """pil_image: RGBA sized 100x100 (circular mask applied). Draw at offset (5,5)."""
        try:
            tkimg = ImageTk.PhotoImage(pil_image)
            avatar_canvas.delete("avatar_img")
            avatar_canvas.create_image(5, 5, anchor="nw", image=tkimg, tags="avatar_img")
            win._images["avatar"] = tkimg
        except Exception:
            draw_initials()

    def draw_initials():
        avatar_canvas.delete("avatar_img")
        initials = (first_name[:1] + last_name[:1]).upper() if first_name or last_name else "T"
        avatar_canvas.create_text(55,55, text=initials, font=("Segoe UI", 24, "bold"), fill="#0691d7", tags="avatar_img")

    # Try to load previously saved photo, else fallback to assets/teacher_default.png or initials
    if os.path.exists(saved_photo_path) and _HAS_PIL:
        try:
            img = Image.open(saved_photo_path).convert("RGBA")
            img = img.resize((100,100), Image.LANCZOS)
            draw_avatar_from_image(img)
        except Exception:
            draw_initials()
    else:
        default_path = os.path.join(assets_dir, "teacher_default.png")
        if _HAS_PIL and os.path.exists(default_path):
            try:
                aimg = Image.open(default_path).convert("RGBA")
                min_side = min(aimg.width, aimg.height)
                leftc = (aimg.width - min_side)//2
                topc = (aimg.height - min_side)//2
                aimg = aimg.crop((leftc, topc, leftc + min_side, topc + min_side))
                aimg = aimg.resize((100, 100), Image.LANCZOS)
                mask = Image.new("L", (100,100), 0)
                draw_mask = ImageDraw.Draw(mask)
                draw_mask.ellipse((0,0,99,99), fill=255)
                circ = Image.new("RGBA", (100,100), (255,255,255,0))
                circ.paste(aimg, (0,0), mask=mask)
                draw_avatar_from_image(circ)
            except Exception:
                draw_initials()
        else:
            draw_initials()

    # Upload button (below avatar) for teacher
    def upload_photo():
        filetypes = [("Image files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("All files", "*.*")]
        src = filedialog.askopenfilename(title="Select your photo", filetypes=filetypes)
        if not src:
            return
        try:
            if _HAS_PIL:
                img = Image.open(src).convert("RGBA")
                min_side = min(img.width, img.height)
                leftc = (img.width - min_side)//2
                topc = (img.height - min_side)//2
                img = img.crop((leftc, topc, leftc + min_side, topc + min_side))
                img = img.resize((100,100), Image.LANCZOS)
                mask = Image.new("L", (100,100), 0)
                draw_mask = ImageDraw.Draw(mask)
                draw_mask.ellipse((0,0,99,99), fill=255)
                circ = Image.new("RGBA", (100,100), (255,255,255,0))
                circ.paste(img, (0,0), mask=mask)
                circ.save(saved_photo_path, format="PNG")
                draw_avatar_from_image(circ)
                messagebox.showinfo("Uploaded", "Photo uploaded and saved successfully.")
            else:
                dst = saved_photo_path
                shutil.copy(src, dst)
                messagebox.showinfo("Uploaded", "Photo copied to teacher_photos.\nInstall Pillow (pip install pillow) for circular cropping.")
                try:
                    tkimg = PhotoImage(file=dst)
                    avatar_canvas.delete("avatar_img")
                    avatar_canvas.create_image(5,5, anchor="nw", image=tkimg, tags="avatar_img")
                    win._images["avatar"] = tkimg
                except Exception:
                    draw_initials()
        except Exception as e:
            messagebox.showerror("Upload failed", f"Could not upload photo:\n{e}")

    upload_btn = Button(profile_card, text="Upload Photo", command=upload_photo, bg="white")
    upload_btn.pack(pady=(0,6))

    # Teacher name & id labels below avatar
    Label(profile_card, text=f"{first_name} {last_name}".strip(),
          bg="#0691d7", fg="white", font=("Segoe UI", 14, "bold")).pack(pady=(6,0))
    Label(profile_card, text=username, bg="#0691d7", fg="white", font=("Segoe UI", 9)).pack()
    Label(profile_card, text=str(tid), bg="#0691d7", fg="white", font=("Segoe UI", 9)).pack(pady=(2,10))

    # Info Card
    info_card = Frame(left_col, bg="white", bd=1, relief="flat")
    info_card.pack(fill="x", pady=(14,6))
    info_card_inner = Frame(info_card, bg="white", padx=12, pady=12)
    info_card_inner.pack(fill="both", expand=True)

    Label(info_card_inner, text="Details", bg="white", font=("Segoe UI", 12, "bold")).pack(pady=(0,8))

    def info_row(label_text, value_text):
        row = Frame(info_card_inner, bg="white")
        row.pack(fill="x", pady=6)
        Label(row, text=f"{label_text} :", bg="white", font=("Segoe UI", 10)).pack(side="left")
        Label(row, text=value_text, bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=12)

    info_row("Qualifications", qualifications)
    info_row("Email", email)
    info_row("Phone", phone)

    # Right column: tiles and content area (Profile / Courses / Update)
    right_col = Frame(main, bg="#f5f9ff")
    right_col.pack(side="left", fill="both", expand=True)

    tiles = Frame(right_col, bg="#f5f9ff")
    tiles.pack(fill="x", pady=(0,6))

    content_area = Frame(right_col, bg="#f5f9ff")
    content_area.pack(fill="both", expand=True)

    # utility to clear content area
    def clear_content():
        for w in content_area.winfo_children():
            w.destroy()

    # -------------------- Profile view --------------------
    def show_profile():
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        Label(box, text="Profile Summary", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        details = Frame(box, bg="white")
        details.pack(fill="both", expand=True, pady=(8,0))
        txt = (
            f"Name: {first_name} {last_name}\n"
            f"Username: {username}\n"
            f"Qualifications: {qualifications}\n"
            f"Email: {email}\n"
            f"Phone: {phone}\n"
        )
        Label(details, text=txt, justify=LEFT, bg="white", font=("Segoe UI", 10)).pack(anchor="w")

    # -------------------- Courses view (informational) --------------------
    def show_courses():
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        Label(box, text="Courses (informational)", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        Label(box, text="This section describes streams and common courses. It's informational — not editable.", bg="white").pack(anchor="w", pady=(8,0))

    # -------------------- Circular (notices) view --------------------
    def show_circular():
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        Label(box, text="Circulars / Notices", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        nl_frame = Frame(box, bg="white")
        nl_frame.pack(fill="both", expand=True, pady=(8,0))

        listbox = Listbox(nl_frame)
        listbox.pack(side="left", fill="both", expand=True)
        sb = Scrollbar(nl_frame, command=listbox.yview)
        sb.pack(side="right", fill="y")
        listbox.config(yscrollcommand=sb.set)

        try:
            rows = _list_notices()
            for r in rows:
                display = f"{r['id']} | {r['title']} | {str(r['published_at'])[:19]}"
                listbox.insert(END, display)
        except Exception:
            pass

        def open_notice(evt=None):
            sel = listbox.curselection()
            if not sel:
                return
            entry = listbox.get(sel[0])
            try:
                nid = int(entry.split("|")[0].strip())
            except Exception:
                return
            rows = _list_notices()
            notice = next((r for r in rows if r["id"] == nid), None)
            if not notice:
                messagebox.showerror("Error", "Notice not found")
                return
            top = Toplevel(win)
            top.title("Notice - " + notice["title"])
            top.geometry("700x450")
            Label(top, text=notice["title"], font=("Segoe UI", 12, "bold")).pack(pady=8)
            st = Text(top, wrap=WORD)
            st.pack(fill="both", expand=True, padx=8, pady=8)
            st.insert("1.0", f"Published at: {notice['published_at']}\n\n{notice['body']}")
            st.config(state=DISABLED)

        listbox.bind("<Double-Button-1>", open_notice)
        Button(box, text="View Selected", command=open_notice, bg="#0ea0e6", fg="white").pack(pady=(8,0))

    # -------------------- Update Marks view --------------------
    def show_update_marks():
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)

        Label(box, text="Update Student Marks (GPA)", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        frm = Frame(box, bg="white")
        frm.pack(fill="x", pady=(8,6))

        # Filtering options (Year, Course, Term) - re-use logic like attendance
        Label(frm, text="Year:", bg="white").grid(row=0, column=0, padx=6, sticky="w")
        year_var = StringVar()
        year_cb = ttk.Combobox(frm, textvariable=year_var, state="readonly", width=12)
        year_cb.grid(row=0, column=1, padx=6)

        Label(frm, text="Course:", bg="white").grid(row=0, column=2, padx=6, sticky="w")
        course_var = StringVar()
        course_cb = ttk.Combobox(frm, textvariable=course_var, state="readonly", width=20)
        course_cb.grid(row=0, column=3, padx=6)

        Label(frm, text="Term:", bg="white").grid(row=0, column=4, padx=6, sticky="w")
        term_var = StringVar()
        term_cb = ttk.Combobox(frm, textvariable=term_var, state="readonly", width=10)
        term_cb.grid(row=0, column=5, padx=6)

        load_btn = Button(frm, text="Load Students", bg="#0ea0e6", fg="white")
        load_btn.grid(row=0, column=6, padx=8)

        # Student list
        list_frame = Frame(box, bg="white")
        list_frame.pack(fill="both", expand=True, pady=(8,6))

        cols = ("id", "username", "first", "last", "year", "course", "section", "gpa")
        tree = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="extended")
        for c in cols:
            tree.heading(c, text=c.title())
            tree.column(c, width=110, anchor="w")
        tree.column("username", width=140)
        tree.column("gpa", width=80, anchor="center")
        tree.pack(side="left", fill="both", expand=True)
        sb = Scrollbar(list_frame, orient="vertical", command=tree.yview)
        sb.pack(side="right", fill="y")
        tree.configure(yscrollcommand=sb.set)

        # controls
        ctl = Frame(box, bg="white")
        ctl.pack(fill="x", pady=(8,0))
        select_all_var = IntVar()

        def toggle_all_marks():
            if select_all_var.get():
                tree.selection_set(tree.get_children())
            else:
                tree.selection_remove(tree.get_children())

        Checkbutton(ctl, text="Select All", bg="white", variable=select_all_var, command=toggle_all_marks).pack(side="left", padx=6)
        Label(ctl, text="New GPA:", bg="white").pack(side="left", padx=8)
        new_gpa_var = StringVar()
        Entry(ctl, textvariable=new_gpa_var, width=8).pack(side="left")

        def update_selected_gpa():
            val = new_gpa_var.get().strip()
            if not val:
                messagebox.showwarning("Missing", "Enter GPA value.")
                return
            try:
                g = float(val)
            except Exception:
                messagebox.showerror("Invalid", "GPA must be a number.")
                return

            sels = tree.selection()
            if not sels:
                messagebox.showwarning("Select", "Select one or more students.")
                return

            failed = []
            for item in sels:
                uname = tree.item(item, "values")[1]
                try:
                    backend.update_student_gpa(uname, g)
                    tree.set(item, "gpa", str(g))
                except Exception as e:
                    failed.append(f"{uname}: {e}")

            if failed:
                messagebox.showerror("Partial Failure", "Some updates failed:\n" + "\n".join(failed))
            else:
                messagebox.showinfo("Success", "GPA updated for selected students.")

        Button(ctl, text="Update GPA (Selected)", bg="#0ea0e6", fg="white", command=update_selected_gpa).pack(side="left", padx=10)

        # collect filter values based on student DB
        def collect_filters_for_marks():
            years = set(); courses = set(); terms = set()
            try:
                rows = backend.view_all_students() or []
                for r in rows:
                    # indices from your schema
                    # r[15] = year_sem, r[13] = course, r[5] = term
                    year_sem = r[15] if len(r) > 15 else ""
                    course = r[13] if len(r) > 13 else ""
                    term = r[5] if len(r) > 5 else ""
                    if year_sem and str(year_sem).strip():
                        years.add(str(year_sem).strip())
                    if course and str(course).strip():
                        courses.add(str(course).strip())
                    if term and str(term).strip():
                        terms.add(str(term).strip())
            except Exception:
                pass
            return [""] + sorted(years), [""] + sorted(courses), [""] + sorted(terms)

        yvals, cvals, tvals = collect_filters_for_marks()
        year_cb["values"] = yvals
        course_cb["values"] = cvals
        term_cb["values"] = tvals

        def load_students_for_marks():
            for i in tree.get_children():
                tree.delete(i)
            sel_y = year_var.get().strip()
            sel_c = course_var.get().strip()
            sel_t = term_var.get().strip()
            try:
                rows = backend.view_all_students() or []
                for r in rows:
                    sid = r[0]; uname = r[1]; first = r[3] if len(r) > 3 else ""; last = r[4] if len(r) > 4 else ""
                    term = r[5] if len(r) > 5 else ""; gpa = r[6] if len(r) > 6 else ""; course = r[13] if len(r) > 13 else ""
                    year_sem = r[15] if len(r) > 15 else ""; section = r[17] if len(r) > 17 else ""
                    if sel_y and sel_y != str(year_sem): continue
                    if sel_c and sel_c != str(course): continue
                    if sel_t and sel_t != str(term): continue
                    tree.insert("", "end", values=(sid, uname, first, last, year_sem, course, section, gpa))
            except Exception as e:
                messagebox.showerror("Error", f"Could not load students:\n{e}")

        load_btn.config(command=load_students_for_marks)

    # -------------------- Update Attendance view (filter bar) --------------------
    def show_update_attendance():
        clear_content()

        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)

        Label(box, text="Update Student Attendance", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        # --- Filter bar ---
        filter_frame = Frame(box, bg="white")
        filter_frame.pack(fill="x", pady=(8,6))

        Label(filter_frame, text="Year:", bg="white").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        year_var = StringVar()
        year_cb = ttk.Combobox(filter_frame, textvariable=year_var, state="readonly", width=12)
        year_cb.grid(row=0, column=1, padx=6)

        Label(filter_frame, text="Course:", bg="white").grid(row=0, column=2, padx=6, pady=4, sticky="w")
        course_var = StringVar()
        course_cb = ttk.Combobox(filter_frame, textvariable=course_var, state="readonly", width=20)
        course_cb.grid(row=0, column=3, padx=6)

        Label(filter_frame, text="Semester / Term:", bg="white").grid(row=0, column=4, padx=6, pady=4, sticky="w")
        sem_var = StringVar()
        sem_cb = ttk.Combobox(filter_frame, textvariable=sem_var, state="readonly", width=12)
        sem_cb.grid(row=0, column=5, padx=6)

        load_btn = Button(filter_frame, text="Load Students", bg="#0ea0e6", fg="white")
        load_btn.grid(row=0, column=6, padx=10, pady=4)

        # --- Student list (Treeview) ---
        list_frame = Frame(box, bg="white")
        list_frame.pack(fill="both", expand=True, pady=(8,6))

        cols = ("id", "username", "first", "last", "year_sem", "course", "section", "attendance")
        tree = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="extended")
        for c in cols:
            tree.heading(c, text=c.replace("_", " ").title())
            tree.column(c, width=110, anchor="w")
        tree.column("username", width=140)
        tree.column("attendance", width=90, anchor="center")
        tree.pack(side="left", fill="both", expand=True)

        sb = Scrollbar(list_frame, orient="vertical", command=tree.yview)
        sb.pack(side="right", fill="y")
        tree.configure(yscrollcommand=sb.set)

        # small controls under list
        ctl_frame = Frame(box, bg="white")
        ctl_frame.pack(fill="x", pady=(8,0))

        select_all_var = IntVar(value=0)
        def toggle_select_all():
            if select_all_var.get():
                tree.selection_set(tree.get_children())
            else:
                tree.selection_remove(tree.get_children())

        Checkbutton(ctl_frame, text="Select All", bg="white", variable=select_all_var, command=toggle_select_all).pack(side="left", padx=6)

        Label(ctl_frame, text="New Attendance (%):", bg="white").pack(side="left", padx=(12,6))
        new_att_var = StringVar()
        Entry(ctl_frame, textvariable=new_att_var, width=10).pack(side="left")

        def update_selected_attendance():
            val = new_att_var.get().strip()
            if not val:
                messagebox.showwarning("Missing", "Enter the attendance value to set.")
                return
            # basic numeric validation
            try:
                f = float(val)
            except Exception:
                messagebox.showerror("Invalid", "Attendance must be a number (0-100).")
                return
            if not (0 <= f <= 100):
                messagebox.showerror("Invalid", "Attendance must be between 0 and 100.")
                return

            sels = tree.selection()
            if not sels:
                messagebox.showwarning("Select", "Select one or more students to update.")
                return

            failed = []
            for item in sels:
                row = tree.item(item, "values")
                username_here = row[1]
                try:
                    backend.update_student_attendance(username_here, f)
                    tree.set(item, "attendance", str(f))
                except Exception as e:
                    failed.append(f"{username_here}: {e}")

            if failed:
                messagebox.showerror("Partial Failure", "Some updates failed:\n" + "\n".join(failed))
            else:
                messagebox.showinfo("Success", "Attendance updated for selected students.")

        Button(ctl_frame, text="Update Attendance (Selected)", bg="#0ea0e6", fg="white", command=update_selected_attendance).pack(side="left", padx=(12,6))

        # --- Helpers: populate filter comboboxes with detected values from students DB ---
        def _collect_filter_values():
            years = set()
            courses = set()
            sems = set()
            try:
                srows = backend.view_all_students() or []
                for r in srows:
                    # r is tuple aligned with student table; use indices from your schema
                    # idx 15 -> year_sem, idx 13 -> course, idx 5 -> term, idx 17 -> section
                    year_sem = r[15] if len(r) > 15 else ""
                    course = r[13] if len(r) > 13 else ""
                    term = r[5] if len(r) > 5 else ""
                    if year_sem and str(year_sem).strip():
                        years.add(str(year_sem).strip())
                    if course and str(course).strip():
                        courses.add(str(course).strip())
                    if term and str(term).strip():
                        sems.add(str(term).strip())
            except Exception:
                pass

            return [""] + sorted(years), [""] + sorted(courses), [""] + sorted(sems)

        # fill comboboxes
        try:
            yvals, cvals, svals = _collect_filter_values()
            year_cb["values"] = yvals
            course_cb["values"] = cvals
            sem_cb["values"] = svals
        except Exception:
            year_cb["values"] = [""]
            course_cb["values"] = [""]
            sem_cb["values"] = [""]

        # load students matching filters
        def load_students():
            # clear tree
            for it in tree.get_children():
                tree.delete(it)
            sel_year = year_var.get().strip()
            sel_course = course_var.get().strip()
            sel_sem = sem_var.get().strip()

            try:
                rows = backend.view_all_students() or []
                for r in rows:
                    sid = r[0] if len(r) > 0 else ""
                    uname = r[1] if len(r) > 1 else ""
                    first = r[3] if len(r) > 3 else ""
                    last = r[4] if len(r) > 4 else ""
                    term = r[5] if len(r) > 5 else ""
                    attendance = r[7] if len(r) > 7 else ""
                    course = r[13] if len(r) > 13 else ""
                    year_sem = r[15] if len(r) > 15 else ""
                    section = r[17] if len(r) > 17 else ""

                    ok = True
                    if sel_year:
                        if sel_year != str(year_sem).strip():
                            ok = False
                    if sel_course and sel_course != str(course).strip():
                        ok = False
                    if sel_sem and sel_sem != str(term).strip():
                        ok = False

                    if not ok:
                        continue

                    tree.insert("", "end", values=(sid, uname, first, last, year_sem, course, section, attendance))
            except Exception as e:
                messagebox.showerror("Error", f"Could not load students:\n{e}")

        load_btn.config(command=load_students)

        # initial load left empty (teacher can filter then press Load Students)

    # ---------------- Tile generator (Profile, Courses, Update Marks, Update Attendance, Circular) ----------------
    def make_tile(parent, text, callback):
        t = Frame(parent, bg="#0ea0e6", height=90)
        t.pack(side="left", expand=True, fill="both", padx=6)
        t.pack_propagate(False)
        b = Button(t, text=text, bg="#0ea0e6", fg="white", font=("Segoe UI", 12, "bold"),
                   relief="flat", command=callback)
        b.pack(expand=True, fill="both")
        return t

    # create tiles
    make_tile(tiles, "Profile", show_profile)
    make_tile(tiles, "Courses", show_courses)
    make_tile(tiles, "Update Marks", show_update_marks)
    make_tile(tiles, "Update Attendance", show_update_attendance)
    make_tile(tiles, "Circular", show_circular)

    # show default view
    show_profile()

    # ---------------- Bottom logout (only) ----------------
    bottom_frame = Frame(win, bg="#f5f9ff")
    bottom_frame.pack(fill="x", side="bottom", pady=8)
    Button(bottom_frame, text="Logout", width=15, bg="red", fg="white", command=on_close).pack(side="right", padx=12)

    try:
        win.focus_force()
    except Exception:
        pass

    return win
