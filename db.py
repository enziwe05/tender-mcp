import sqlite3

conn = sqlite3.connect("tenders.db")

conn.execute("""
    CREATE TABLE IF NOT EXISTS tenders (
        ocid TEXT PRIMARY KEY,
        title TEXT,
        status TEXT,
        description TEXT,
        buyer TEXT,
        closing_date TEXT,
        category TEXT,
        province TEXT
    )
""")

conn.commit()
conn.close()