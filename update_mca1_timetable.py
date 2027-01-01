import sqlite3

conn = sqlite3.connect("campus.db")
cursor = conn.cursor()

cursor.execute("DELETE FROM timetable")

mca1_timetable = [
    ("monday", "11:10 AM - 12:10 PM", "OOSE", "218"),
    ("monday", "12:10 PM - 1:10 PM", "Artificial Intelligence", "218"),
    ("monday", "1:50 PM - 2:50 PM", "Data Structure", "220"),
    ("monday", "2:50 PM - 3:50 PM", "DBMS", "219"),

    ("tuesday", "10:00 AM - 11:00 AM", "Internet Programming", "115"),
    ("tuesday", "11:10 AM - 12:10 PM", "OOSE", "218"),
    ("tuesday", "12:10 PM - 1:10 PM", "Artificial Intelligence", "218"),
    ("tuesday", "1:50 PM - 2:50 PM", "Data Structure", "218"),
    ("tuesday", "2:50 PM - 3:50 PM", "UHV", "218"),
    ("tuesday", "4:00 PM - 5:00 PM", "DBMS", "218"),

    ("wednesday", "11:10 AM - 12:10 PM", "DM", "218"),
    ("wednesday", "12:10 PM - 1:10 PM", "Self Study", "-"),
    ("wednesday", "1:50 PM - 2:50 PM", "OOSE", "218"),
    ("wednesday", "2:50 PM - 3:50 PM", "Statistics", "218"),
    ("wednesday", "4:00 PM - 5:00 PM", "UHV", "218"),

    ("thursday", "11:10 AM - 12:10 PM", "Artificial Intelligence", "218"),
    ("thursday", "12:10 PM - 1:10 PM", "Data Structure", "218"),
    ("thursday", "1:50 PM - 2:50 PM", "Statistics", "218"),
    ("thursday", "2:50 PM - 3:50 PM", "Internet Programming", "218"),

    ("friday", "11:10 AM - 12:10 PM", "Statistics", "218"),
    ("friday", "12:10 PM - 1:10 PM", "DM", "218"),
    ("friday", "1:50 PM - 2:50 PM", "Artificial Intelligence", "218"),
    ("friday", "2:50 PM - 3:50 PM", "DBMS", "218")
]

cursor.executemany(
    "INSERT INTO timetable (day, class_time, subject, room) VALUES (?, ?, ?, ?)",
    mca1_timetable
)

conn.commit()
conn.close()

print("MCA-I timetable successfully updated!")