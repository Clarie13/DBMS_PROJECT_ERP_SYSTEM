# student_page.py
# Student profile/dashboard only — no login UI.
# Call from Startingpage.py:
#     student_page.open_student_window(parent, student_row)

from tkinter import *
from tkinter import messagebox, filedialog, ttk
import sqlite3
import os
import shutil
import backend

# Pillow (optional, recommended). If not available code will still work with limited features.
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
def open_student_window(parent, student_row):
    """
    Open the student profile as a Toplevel child of `parent`.
    Expects student_row to follow the schema:
    (id, username, password, first, last, term, gpa, attendance,
     father_name, mother_name, dob, official_email, college, course, specialization,
     year_sem, branch, section, class_roll_no, enroll_no, university_roll_no,
     highschool_percent, intermediate_percent, status)
    """
    if parent is None:
        raise ValueError("open_student_window(parent, student_row) requires a parent Tk instance.")
    if not student_row:
        raise ValueError("open_student_window requires a non-empty student_row.")

    # safe accessor
    def get(idx, default=""):
        try:
            v = student_row[idx]
            return "" if v is None else str(v)
        except Exception:
            return default

    # Extract fields (must match backend schema)
    sid            = get(0)
    username       = get(1)
    first_name     = get(3)
    last_name      = get(4)
    term           = get(5)
    gpa            = get(6)
    attendance     = get(7)
    father         = get(8)
    mother         = get(9)
    dob            = get(10)
    official_email = get(11)
    college        = get(12)
    course         = get(13)
    specialization = get(14)
    year_sem       = get(15)
    branch         = get(16)
    section        = get(17)
    class_roll     = get(18)
    enroll_no      = get(19)
    uni_roll       = get(20)
    highschool_pct = get(21)
    intermediate_pct = get(22)
    status         = get(23)

    # hide parent while window active
    try:
        parent.withdraw()
    except Exception:
        pass

    win = Toplevel(parent)
    win.title(f"Student Profile - {first_name} {last_name}".strip())
    win.geometry("980x720")
    win.minsize(720, 480)
    win.config(bg="#f5f9ff")

    # container to keep references to PhotoImage objects (prevent GC)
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

    # LEFT: Graphic Era logo (assets/graphic_era.jpg)
    logo_frame = Frame(top_frame, bg="#0fa2e6")
    logo_frame.pack(side="left", padx=10, pady=6)

    assets_dir = _assets_dir()
    logo_path = os.path.join(assets_dir, "2.png")

    if _HAS_PIL and os.path.exists(logo_path):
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

    # RIGHT: student name + username (no top logout per request)
    right_info = Frame(top_frame, bg="#0fa2e6")
    right_info.pack(side="right", padx=12, pady=6)
    Label(right_info, text=f"{first_name} {last_name}".strip(),
          bg="#0fa2e6", fg="white", font=("Segoe UI", 12, "bold")).pack(anchor="e")
    Label(right_info, text=username, bg="#0fa2e6", fg="white", font=("Segoe UI", 9)).pack(anchor="e", pady=(0,4))

    # ---------------- MAIN CONTENT ----------------
    main = Frame(win, bg="#f5f9ff")
    main.pack(fill="both", expand=True, padx=12, pady=12)

    # Left column: profile card and ID card
    left_col = Frame(main, bg="#f5f9ff")
    left_col.pack(side="left", fill="y", padx=(0,12), pady=4)

    profile_card = Frame(left_col, bg="#0691d7", width=320, height=220)
    profile_card.pack(fill="x")
    profile_card.pack_propagate(False)

    # ---------------- Avatar + Upload (no logo behind) ----------------
    avatar_canvas = Canvas(profile_card, width=110, height=110, bg="#0691d7", highlightthickness=0)
    avatar_canvas.create_oval(5,5,105,105, fill="#ffffff", outline="#ffffff")
    avatar_canvas.pack(pady=(16,6))

    # Where to save user uploaded photos
    user_photos_dir = os.path.join(assets_dir, "user_photos")
    os.makedirs(user_photos_dir, exist_ok=True)
    saved_photo_path = os.path.join(user_photos_dir, f"{username}.png")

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
        initials = (first_name[:1] + last_name[:1]).upper() if first_name or last_name else "S"
        avatar_canvas.create_text(55,55, text=initials, font=("Segoe UI", 24, "bold"), fill="#0691d7", tags="avatar_img")

    # Try to load previously saved user photo, else fallback to assets/2.png, else initials
    if os.path.exists(saved_photo_path) and _HAS_PIL:
        try:
            img = Image.open(saved_photo_path).convert("RGBA")
            img = img.resize((100,100), Image.LANCZOS)
            draw_avatar_from_image(img)
        except Exception:
            draw_initials()
    else:
        avatar_path = os.path.join(assets_dir, "2.png")
        if _HAS_PIL and os.path.exists(avatar_path):
            try:
                aimg = Image.open(avatar_path).convert("RGBA")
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

    # Upload button (below avatar)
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
                messagebox.showinfo("Uploaded", "Photo copied to user_photos.\nInstall Pillow (pip install pillow) for circular cropping.")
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

    # Student name & id labels below avatar
    Label(profile_card, text=f"{first_name} {last_name}".strip(),
          bg="#0691d7", fg="white", font=("Segoe UI", 14, "bold")).pack(pady=(6,0))
    Label(profile_card, text=username, bg="#0691d7", fg="white", font=("Segoe UI", 9)).pack()
    Label(profile_card, text=str(sid), bg="#0691d7", fg="white", font=("Segoe UI", 9)).pack(pady=(2,10))

    # ID Card
    id_card = Frame(left_col, bg="white", bd=1, relief="flat")
    id_card.pack(fill="x", pady=(14,6))
    id_card_inner = Frame(id_card, bg="white", padx=12, pady=12)
    id_card_inner.pack(fill="both", expand=True)

    Label(id_card_inner, text="ID Card", bg="white", font=("Segoe UI", 12, "bold")).pack(pady=(0,8))

    def id_row(label_text, value_text):
        row = Frame(id_card_inner, bg="white")
        row.pack(fill="x", pady=6)
        Label(row, text=f"{label_text} :", bg="white", font=("Segoe UI", 10)).pack(side="left")
        Label(row, text=value_text, bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=12)

    id_row("Father Name", father)
    id_row("Mother Name", mother)
    id_row("D.O.B.", dob)
    id_row("Official Email", official_email)
    id_row("College", college)
    id_row("Course", course)
    id_row("Specialization", specialization)
    id_row("Year/Sem", year_sem)
    id_row("Branch", branch)
    id_row("Section", section)
    id_row("Class Roll No.", class_roll)
    id_row("Enroll No.", enroll_no)
    id_row("University Roll No.", uni_roll)
    id_row("HighSchool %", highschool_pct)
    id_row("Intermediate %", intermediate_pct)
    id_row("Status", status)

    # Right column: tiles and content area
    right_col = Frame(main, bg="#f5f9ff")
    right_col.pack(side="left", fill="both", expand=True)

    tiles = Frame(right_col, bg="#f5f9ff")
    tiles.pack(fill="x", pady=(0,6))

    content_area = Frame(right_col, bg="#f5f9ff")
    content_area.pack(fill="both", expand=True)

    def clear_content():
        for w in content_area.winfo_children():
            w.destroy()

    # Academic view
    def show_academic():
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        Label(box, text="Academic Summary", bg="white", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        cols = ("term", "gpa", "attendance")
        tv = ttk.Treeview(box, columns=cols, show="headings", height=5)
        tv.heading("term", text="Term")
        tv.heading("gpa", text="GPA")
        tv.heading("attendance", text="Attendance (%)")
        tv.column("term", width=120, anchor="center")
        tv.column("gpa", width=80, anchor="center")
        tv.column("attendance", width=120, anchor="center")
        tv.pack(fill="x", pady=(8,0))

        tv.insert("", "end", values=(term or year_sem or "-", gpa or "-", attendance or "-"))

        details = Frame(box, bg="white")
        details.pack(fill="both", expand=True, pady=(12,0))
        Label(details, text="Detailed Info (read-only)", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        info_txt = (
            f"Name: {first_name} {last_name}\n"
            f"Username: {username}\n"
            f"Term / Year-Sem: {term or year_sem}\n"
            f"GPA: {gpa}\n"
            f"Attendance: {attendance}\n"
            f"Course: {course}\n"
            f"Branch: {branch}\n"
        )
        lbl = Label(details, text=info_txt, justify=LEFT, bg="white", font=("Segoe UI", 10))
        lbl.pack(anchor="w", pady=(6,0))

    # Circular (notices)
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

        btns = Frame(box, bg="white")
        btns.pack(fill="x", pady=(8,0))
        Button(btns, text="View Selected", command=open_notice, bg="#0ea0e6", fg="white").pack(side="left", padx=6)

    # ----------------- NEW: Fee view (dummy fee structure) -----------------
    def show_fee():
        """
        Simple fee view that displays ONLY the total amount calculated from course.
        Uses the same `course` and `year_sem` variables available in the module.
        """
        clear_content()
        box = Frame(content_area, bg="white", bd=1, relief="solid", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        Label(box, text="Fee Details", bg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")

        # base fees by course (canonical keys, adjust as you want)
        base_by_course = {
            "BTECH": 60000,
            "BCA": 45000,
            "MCA": 70000,
            "BBA": 40000,
            "MBA": 90000,
        }

        # normalize course string to lookup (simple cleaning)
        course_key = str(course or "").strip().upper()
        # handle common variants
        if "BTECH" in course_key or "B.TECH" in course_key or "B.TECH" in course_key.replace(" ", ""):
            lookup = "BTECH"
        elif "BCA" in course_key:
            lookup = "BCA"
        elif "MCA" in course_key:
            lookup = "MCA"
        elif "BBA" in course_key:
            lookup = "BBA"
        elif "MBA" in course_key:
            lookup = "MBA"
        else:
            lookup = None

        base_fee = base_by_course.get(lookup, 30000)  # default base if course not recognized

        # small year-based modifier (optional): older years slightly higher (demo only)
        try:
            # try to extract first integer year-like token
            yr_token = None
            import re
            m = re.search(r"(\d{4}|\d+)", str(year_sem or ""))
            if m:
                yr_token = int(m.group(1))
            if yr_token and yr_token > 1:
                # small adjustment: ₹(yr-1)*250 (demo)
                add = max(0, (yr_token - 1) * 250)
            else:
                add = 0
        except Exception:
            add = 0

        total = base_fee + add

        # display centered total
        disp = Frame(box, bg="white")
        disp.pack(pady=(18,10))
        Label(disp, text="Total Fee", bg="white", font=("Segoe UI", 11)).pack()
        Label(disp, text=f"₹ {total:,}", bg="white", font=("Segoe UI", 20, "bold")).pack(pady=(6,0))

        # copy button
        def copy_total():
            try:
                win.clipboard_clear()
                win.clipboard_append(str(total))
                messagebox.showinfo("Copied", f"Total ₹{total:,} copied to clipboard.")
            except Exception as e:
                messagebox.showerror("Error", f"Could not copy:\n{e}")

        btns = Frame(box, bg="white")
        btns.pack(fill="x", pady=(12,0))
        Button(btns, text="Copy Total", bg="#0ea0e6", fg="white", command=copy_total).pack(side="left", padx=6)


    # Tile generator
    def make_tile(parent, text, callback):
        t = Frame(parent, bg="#0ea0e6", height=90)
        t.pack(side="left", expand=True, fill="both", padx=6)
        t.pack_propagate(False)
        b = Button(t, text=text, bg="#0ea0e6", fg="white", font=("Segoe UI", 12, "bold"),
                   relief="flat", command=callback)
        b.pack(expand=True, fill="both")
        return t

    # Create tiles and default view
    make_tile(tiles, "Academic", show_academic)
    # replaced placeholder lambda with full fee view
    make_tile(tiles, "Fee", show_fee)
    make_tile(tiles, "Circular", show_circular)
    show_academic()

    # ---------------- Bottom logout (only) ----------------
    bottom_frame = Frame(win, bg="#f5f9ff")
    bottom_frame.pack(fill="x", side="bottom", pady=8)
    Button(bottom_frame, text="Logout", width=15, bg="red", fg="white", command=on_close).pack(side="right", padx=12)

    try:
        win.focus_force()
    except Exception:
        pass

    return win
