from app import app
from extensions import db
from sqlalchemy import text

with app.app_context():
    conn = db.engine.connect()  # Open connection

    try:
        conn.execute(text('ALTER TABLE user ADD COLUMN education TEXT'))
        print("Added 'education' column")
    except Exception as e:
        print("Error adding 'education' column:", e)

    try:
        conn.execute(text('ALTER TABLE user ADD COLUMN area TEXT'))
        print("Added 'area' column")
    except Exception as e:
        print("Error adding 'area' column:", e)

    conn.close()  # Close connection

