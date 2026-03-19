from extensions import db
from app import app
from models.user import User   # ✅ import from models/user.py

with app.app_context():
    User.query.delete()
    db.session.commit()
    print("✅ All users deleted successfully!")

