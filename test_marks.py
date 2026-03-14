# test_marks.py
import backend, os, json, sqlite3
p = os.path.join(os.path.dirname(backend.__file__), "marks2024.db")
print("DB path:", p)
print("exists:", os.path.exists(p))
ok = backend.upsert_marks_entry("2024", "debug_user", "Debug", "User", "A", course="BTECH", marks={"m1":90}, raise_on_error=True)
print("upsert ok:", ok)
ent = backend.get_marks_entry("2024", "debug_user")
print("entry:", ent)
# inspect schema:
con = sqlite3.connect(p)
cur = con.cursor()
cur.execute("PRAGMA table_info(marks)")
print("schema:", cur.fetchall())
con.close()
