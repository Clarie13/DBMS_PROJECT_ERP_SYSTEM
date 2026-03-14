# Startingpage.py
# GEU-style portal: full background + right-side login card + 3-DB auth (admin -> teacher -> student)

from tkinter import *
from tkinter import messagebox
import os
import random
import string
from tkinter import filedialog
import shutil
from PIL import Image, ImageTk, ImageDraw

# your modules (must be importable)
import backend
import admin_page
import teacher_page
import student_page

# ========= SETTINGS =========
BG_IMAGE_PATH = "assets/graphic_era.jpg"
LOGO_PATH     = "assets/2.png"
WINDOW_MIN_W, WINDOW_MIN_H = 1100, 640

CARD_W = 460
CARD_BG   = "#eaf5fb"   # card header/strip color
CARD_BODY = "#f4f8fb"   # card body
PRIMARY       = "#1588d4"
PRIMARY_HOVER = "#1073b3"
DANGER        = "#e53935"
TEXT          = "#1b2a38"

# Optional: Pillow for smooth resizes (still runs without it)
_PIL_OK = False
try:
    from PIL import Image, ImageTk  # type: ignore
    _PIL_OK = True
except Exception:
    _PIL_OK = False

# ========= APP ROOT =========
root = Tk()
root.title("SDMS - Opening Page")
root.minsize(WINDOW_MIN_W, WINDOW_MIN_H)

# High-DPI (safe no-op if unsupported)
try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# Canvas fills window; we paint background onto it
canvas = Canvas(root, highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)

# Keep image references alive
_bg_img_ref = None
_logo_img_ref = None

# ========= IMAGE HELPERS =========
def load_image(path, width=None, height=None):
    """
    Load an image from path.
    If Pillow available and width/height provided, resize smoothly.
    Fallback to Tk PhotoImage (PNG/GIF) with basic subsample.
    """
    if not os.path.exists(path):
        return None

    if _PIL_OK:
        try:
            img = Image.open(path)
            if width and height:
                img = img.resize((width, height), Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            pass

    try:
        img = PhotoImage(file=path)
        # crude downscale if target size given
        if width and height and (img.width() > width or img.height() > height):
            fx = max(1, img.width() // max(1, width))
            fy = max(1, img.height() // max(1, height))
            img = img.subsample(fx, fy)
        return img
    except Exception:
        return None

# ========= LOGIN CARD UI =========
card = Frame(canvas, bg=CARD_BODY, highlightthickness=0)

# header strip
card_header = Frame(card, bg=CARD_BG, height=90)
card_header.pack(fill="x")

# logo inside header
logo_label = Label(card_header, bg=CARD_BG, bd=0)
logo_label.pack(side="left", padx=16, pady=10)

def set_logo():
    global _logo_img_ref
    max_h = 64  # fits nicely in header
    _logo_img_ref = load_image(LOGO_PATH, height=max_h, width=None)
    if _logo_img_ref:
        logo_label.configure(image=_logo_img_ref)
    else:
        logo_label.configure(text="LOGO", fg=TEXT, font=("Segoe UI", 14, "bold"))

# body
body = Frame(card, bg=CARD_BODY)
body.pack(fill="both", padx=18, pady=(14, 16))

def make_entry_row(parent, label_text, show=None):
    row = Frame(parent, bg=CARD_BODY)
    row.pack(fill="x", pady=8)
    Label(row, text=label_text, bg=CARD_BODY, fg=TEXT,
          font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=4)
    var = StringVar()
    ent = Entry(row, textvariable=var, font=("Segoe UI", 11), bd=0, relief="flat",
                highlightthickness=1, highlightcolor="#c7d5e2",
                highlightbackground="#c7d5e2", show=show)
    ent.pack(fill="x", ipady=8, padx=2, pady=(3, 0))
    return var, ent

user_var, user_entry = make_entry_row(body, "User ID")
pass_var, pass_entry = make_entry_row(body, "Password", show="*")

# simple captcha row
captcha_row = Frame(body, bg=CARD_BODY)
captcha_row.pack(fill="x", pady=8)

cap_var = StringVar()
cap_display = Label(captcha_row, text="", font=("Consolas", 16, "bold"),
                    bg="#e8f1fb", fg="#1b3f6b", width=8, anchor="center")
cap_display.pack(side="left", padx=(0, 8))

def gen_captcha(n=6):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def refresh_captcha():
    cap = gen_captcha(6)
    cap_display.config(text=cap)
    cap_var.set("")

Button(captcha_row, text="↻", width=3, bg="#d6e9f9", fg="#0d3d6e",
       activebackground="#c5def5", activeforeground="#0d3d6e",
       bd=0, relief="flat", command=refresh_captcha, cursor="hand2").pack(side="left", padx=(0, 8))

Entry(captcha_row, textvariable=cap_var, font=("Segoe UI", 11), bd=0, relief="flat",
      highlightthickness=1, highlightcolor="#c7d5e2",
      highlightbackground="#c7d5e2").pack(side="left", fill="x", expand=True)

# status + actions
status = Label(body, text="", bg=CARD_BODY, fg="#4b5b6b", font=("Segoe UI", 9))
status.pack(anchor="w", pady=(4, 0))

# ========= LOGIN HANDLER =========
def on_login():
    username = user_var.get().strip()
    password = pass_var.get().strip()

    if not username:
        status.config(text="Enter User ID", fg=DANGER); user_entry.focus_set(); return
    if not password:
        status.config(text="Enter Password", fg=DANGER); pass_entry.focus_set(); return

    # Captcha check (if displayed)
    shown_cap = cap_display.cget("text")
    if shown_cap and cap_var.get().strip() != shown_cap:
        status.config(text="Captcha mismatch", fg=DANGER); return

    status.config(text="Checking credentials...", fg="#0c7a2e")
    root.update_idletasks()

    # Hide root while we open role windows; if something fails we'll deiconify
    try:
        root.withdraw()
    except Exception:
        pass

    try:
        # 1) Admin
        try:
            # admin_validate internally ensures default admin exists
            if hasattr(backend, "admin_validate") and callable(backend.admin_validate):
                if backend.admin_validate(username, password):
                    messagebox.showinfo("Login", "Logged in as Admin")
                    # open admin dashboard (admin_page expects parent root)
                    try:
                        admin_page.open_admin_dashboard(root)
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to open admin dashboard:\n{e}")
                        try: root.deiconify()
                        except: pass
                    return
        except Exception as e:
            messagebox.showerror("Admin check error", str(e))
            try: root.deiconify()
            except: pass
            return

        # 2) Teacher
        try:
            if hasattr(backend, "teacher_search") and callable(backend.teacher_search):
                trows = backend.teacher_search(username, password)
                if trows:
                    messagebox.showinfo("Login", "Logged in as Teacher")
                    try:
                        # teacher_page.open_teacher_window(parent, teacher_name)
                        teacher_page.open_teacher_window(root, teacher_name=username)
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to open teacher dashboard:\n{e}")
                        try: root.deiconify()
                        except: pass
                    return
        except Exception as e:
            messagebox.showerror("Teacher check error", str(e))
            try: root.deiconify()
            except: pass
            return

        # 3) Student
        try:
            if hasattr(backend, "student_login") and callable(backend.student_login):
                srows = backend.student_login(username, password)
                if srows:
                    messagebox.showinfo("Login", "Logged in as Student")
                    try:
                        # student_page expects (parent, student_row)
                        student_page.open_student_window(root, srows[0])
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to open student dashboard:\n{e}")
                        try: root.deiconify()
                        except: pass
                    return
        except Exception as e:
            messagebox.showerror("Student check error", str(e))
            try: root.deiconify()
            except: pass
            return

        # No match
        status.config(text="Invalid credentials. Please try again.", fg=DANGER)
        try:
            root.deiconify()
        except Exception:
            pass

    except Exception as e:
        # any unexpected error: restore root and show message
        try:
            root.deiconify()
        except Exception:
            pass
        status.config(text=f"Error: {e}", fg=DANGER)


Button(body, text="LOGIN", font=("Segoe UI", 11, "bold"),
       bg=PRIMARY, fg="white", activebackground=PRIMARY_HOVER,
       activeforeground="white", bd=0, relief="flat", cursor="hand2",
       padx=10, pady=10, width=20, command=on_login).pack(pady=(10, 6))

links = Frame(body, bg=CARD_BODY)
links.pack(fill="x", pady=(8, 0))
Label(links, text="Forgot password ?", fg=PRIMARY, bg=CARD_BODY,
      cursor="hand2", font=("Segoe UI", 9, "underline")).pack(side="left", padx=4)
Label(links, text="Forgot ID ?", fg=PRIMARY, bg=CARD_BODY,
      cursor="hand2", font=("Segoe UI", 9, "underline")).pack(side="left", padx=12)


# ========= LAYOUT / DRAW =========
def layout_card():
    """Place the card responsively on the right side."""
    w = root.winfo_width()
    h = root.winfo_height()
    card_w = min(CARD_W, int(w * 0.42))
    card_h = min(max(420, int(h * 0.70)), h - 80)
    card.configure(width=card_w, height=card_h)
    # Right side, vertically centered
    card.place(x=w - card_w - 40, y=h // 2 - card_h // 2)

def paint_background():
    """Draw (and if PIL available, resize) the background to canvas size."""
    global _bg_img_ref
    w = root.winfo_width()
    h = root.winfo_height()
    if w < 2 or h < 2:
        root.after(50, paint_background)
        return

    if _PIL_OK:
        _bg_img_ref = load_image(BG_IMAGE_PATH, width=w, height=h)
    else:
        if _bg_img_ref is None:
            _bg_img_ref = load_image(BG_IMAGE_PATH)

    canvas.delete("bg")
    if _bg_img_ref:
        if _PIL_OK:
            canvas.create_image(0, 0, image=_bg_img_ref, anchor="nw", tags="bg")
        else:
            cx, cy = w // 2, h // 2
            canvas.create_image(cx, cy, image=_bg_img_ref, anchor="center", tags="bg")

    # ensure the card is positioned after background draw
    layout_card()

def on_resize(_=None):
    paint_background()
    layout_card()

# Init
set_logo()
refresh_captcha()
card.place(x=0, y=0)  # temporary until first layout pass

# Bindings & initial paint/layout
root.bind("<Configure>", on_resize)
root.bind("<Return>", lambda e: on_login())
root.bind("<Escape>", lambda e: root.destroy())
root.update_idletasks()
paint_background()
layout_card()

root.mainloop()
