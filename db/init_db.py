import psycopg2
import os

# Connect via Unix socket or TCP based on env (works in Docker init & pods)
def _connect():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", None),  # None => local socket if running during init
        database=os.getenv("POSTGRES_DB", "librarydb"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "postgres123")
    )

conn = _connect()
cur = conn.cursor()

# Users table
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
);
""")

# Books table (with history fields)
cur.execute("""
CREATE TABLE IF NOT EXISTS books (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    is_borrowed INTEGER NOT NULL DEFAULT 0,
    borrowed_by TEXT,
    borrow_date TIMESTAMP NULL,
    return_date TIMESTAMP NULL,
    CONSTRAINT uq_books UNIQUE (title, author)
);
""")

# Seed users
cur.execute("""
INSERT INTO users (username, password, role)
VALUES ('admin','1234','admin')
ON CONFLICT (username) DO NOTHING;
""")
cur.execute("""
INSERT INTO users (username, password, role)
VALUES ('ahmed','1111','user')
ON CONFLICT (username) DO NOTHING;
""")

# Seed books
seed_books = [
    ('Python Basics', 'Mark Lutz'),
    ('Flask Web Development', 'Miguel Grinberg'),
    ('Clean Code', 'Robert C. Martin'),
    ('Automate the Boring Stuff', 'Al Sweigart'),
]
for title, author in seed_books:
    cur.execute("""
        INSERT INTO books (title, author)
        VALUES (%s, %s)
        ON CONFLICT (title, author) DO NOTHING;
    """, (title, author))

conn.commit()
cur.close()
conn.close()
print("✅ PostgreSQL schema created and seed data inserted.")
