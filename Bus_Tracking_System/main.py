import sqlite3
import os

# Connect to database
conn = sqlite3.connect("bus_tracking.db")
cursor = conn.cursor()

# Enable foreign key support
cursor.execute("PRAGMA foreign_keys = ON")

# -------------------------------
# Create tables
# -------------------------------
cursor.executescript("""
CREATE TABLE IF NOT EXISTS routes (
    route_id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_name TEXT
);

CREATE TABLE IF NOT EXISTS buses (
    bus_number TEXT PRIMARY KEY,
    route_id INTEGER,
    FOREIGN KEY (route_id) REFERENCES routes(route_id)
);

CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    name TEXT,
    dept TEXT,
    year INTEGER,
    bus_number TEXT,
    FOREIGN KEY (bus_number) REFERENCES buses(bus_number)
);

CREATE TABLE IF NOT EXISTS drivers (
    driver_id TEXT PRIMARY KEY,
    name TEXT,
    bus_number TEXT,
    FOREIGN KEY (bus_number) REFERENCES buses(bus_number)
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    role TEXT
);
""")

# -------------------------------
# Insert sample data
# -------------------------------

# Buses
bus_list = ["BusA", "BusB", "BusC", "BusD", "BusE"]
for bus in bus_list:
    cursor.execute("INSERT OR IGNORE INTO buses (bus_number) VALUES (?)", (bus,))

# Students
students = []
depts = ["CSE", "IT", "ECE", "MECH", "CIVIL"]
for i in range(1, 51):
    student_id = f"S{i:03d}"
    name = f"Student{i}"
    dept = depts[i % 5]
    year = (i % 4) + 1
    bus = bus_list[i % 5]
    students.append((student_id, name, dept, year, bus))

cursor.executemany("""
INSERT OR IGNORE INTO students (student_id, name, dept, year, bus_number)
VALUES (?, ?, ?, ?, ?)
""", students)

# Drivers
drivers = [
    ("D001", "John", "BusA"),
    ("D002", "Mike", "BusB"),
    ("D003", "David", "BusC"),
    ("D004", "Alex", "BusD"),
    ("D005", "Chris", "BusE")
]

cursor.executemany("""
INSERT OR IGNORE INTO drivers (driver_id, name, bus_number)
VALUES (?, ?, ?)
""", drivers)

# Users (login table)
users = [
    ("admin", "admin123", "admin"),
    ("S001", "pass123", "student"),
    ("S002", "pass456", "student"),
    ("D001", "driver123", "driver"),
    ("D002", "driver456", "driver")
]

cursor.executemany("""
INSERT OR IGNORE INTO users (user_id, password, role)
VALUES (?, ?, ?)
""", users)

# -------------------------------
# Commit and close
# -------------------------------
conn.commit()
conn.close()

print("Database created successfully!")
print("Database path:", os.path.abspath("bus_tracking.db"))