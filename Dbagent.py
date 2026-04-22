import sqlite3

DB_PATH = "school.db"

def db_agent(search_input: str) -> dict:
    """
    Takes a student name OR student ID, queries the database,
    returns all their topic-wise scores.
    No LLM. Pure database lookup.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # detect if input is a student ID (starts with S and followed by digits)
    # example: S001, S002 etc.   S
    is_id = search_input.upper().startswith("S") and search_input[1:].isdigit()
 # A = search_input.upper().startswith("S") = true
 #B =Search_input[1:].isdigit() = 
    if is_id:
        # search by student ID — guaranteed unique
        students_found = cursor.execute("""
            SELECT student_id, name, age, grade_level
            FROM students
            WHERE LOWER(student_id) = LOWER(?)
        """, (search_input,)).fetchall()

        # ID not found
        if len(students_found) == 0:
            conn.close()
            return {
                "error": f"No student found with ID '{search_input}'. Please check the ID and try again.",
                "duplicate": False
            }

    else:
        # search by name — case insensitive
        students_found = cursor.execute("""
            SELECT student_id, name, age, grade_level
            FROM students
            WHERE LOWER(name) = LOWER(?)
        """, (search_input,)).fetchall()

        # name not found
        if len(students_found) == 0:
            conn.close()
            return {
                "error": f"Student '{search_input}' not found in the database.",
                "duplicate": False
            }

        # duplicate names found — ask for student ID
        if len(students_found) > 1:
            conn.close()
            return {
                "error": f"Multiple students named '{search_input}' found. Please search using the student ID instead.",
                "duplicate": True,
                "name": search_input
            }

    # exactly one match — safe to proceed
    student      = students_found[0]
    student_id   = student[0]
    student_name = student[1]
    age          = student[2]
    grade_level  = student[3]

    # fetch all topic-wise scores using student_id
    rows = cursor.execute("""
        SELECT subject, topic, score
        FROM scores
        WHERE student_id = ?
        ORDER BY subject, topic
    """, (student_id,)).fetchall()

    conn.close()

    # build nested dict: { subject: { topic: score } }
    grades = {}
    for subject, topic, score in rows:
        if subject not in grades:
            grades[subject] = {}
        grades[subject][topic] = score

    return {
        "student_id":   student_id,
        "student_name": student_name,
        "age":          age,
        "grade_level":  grade_level,
        "grades":       grades,
        "duplicate":    False,
        "error":        None
    }


# ── Test it ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    print("=== TEST 1: search by name (lowercase) ===")
    result = db_agent("john")
    if result["error"]:
        print(result["error"])
    else:
        print(f"Found by name  : {result['student_name']} ({result['student_id']})")
        print(f"Science scores : {result['grades']['science']}")

    print("\n=== TEST 2: search by name (uppercase) ===")
    result = db_agent("JOHN")
    if result["error"]:
        print(result["error"])
    else:
        print(f"Found: {result['student_name']} — uppercase works")

    print("\n=== TEST 3: search by student ID ===")
    result = db_agent("S001")
    if result["error"]:
        print(result["error"])
    else:
        print(f"Found by ID    : {result['student_name']} ({result['student_id']})")

    print("\n=== TEST 4: search by student ID (lowercase) ===")
    result = db_agent("s001")
    if result["error"]:
        print(result["error"])
    else:
        print(f"Found by ID    : {result['student_name']} — lowercase ID works")

    print("\n=== TEST 5: name not found ===")
    result = db_agent("alex")
    print(result["error"])

    print("\n=== TEST 6: ID not found ===")
    result = db_agent("S999")
    print(result["error"])

    print("\n=== TEST 7: simulate duplicate name ===")
    # temporarily insert a duplicate john
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO students VALUES ('S099', 'john', 17, 11)")
    conn.commit()
    conn.close()

    result = db_agent("john")
    print(result["error"])
    print(f"duplicate flag : {result['duplicate']}")

    # now search by ID instead — should work
    result = db_agent("S001")
    if result["error"]:
        print(result["error"])
    else:
        print(f"Searched by ID after duplicate: found {result['student_name']}")

    # clean up duplicate
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE student_id = 'S099'")
    conn.commit()
    conn.close()
    print("Duplicate removed — database restored")