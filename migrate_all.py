from extensions import db
from app import app
from sqlalchemy import text

# Columns to add
columns_to_add = [
    ("education", "TEXT"),
    ("area", "TEXT"),
    ("full_name", "TEXT"),
    ("phone", "TEXT"),
    ("address", "TEXT"),
    ("email", "TEXT"),
    ("skills", "TEXT")
]

with app.app_context():
    with db.engine.connect() as conn:  # ✅ create a connection
        for column, col_type in columns_to_add:
            try:
                conn.execute(text(f"ALTER TABLE user ADD COLUMN {column} {col_type};"))
                print(f"Added '{column}' column")
            except Exception as e:
                print(f"Skipping '{column}': {e}")

        # Show final schema
        try:
            result = conn.execute(text("PRAGMA table_info(user);"))
            print("\nFinal User Table Schema:")
            for row in result:
                print(row)
        except Exception as e:
            print(f"Error fetching schema: {e}")





