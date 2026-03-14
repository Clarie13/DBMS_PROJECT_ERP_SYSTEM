import backend
rows = backend.view_all_students()
print("count:", len(rows))
if rows:
    print("example row:", rows[0])
