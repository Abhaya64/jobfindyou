# models/user.py
from extensions import db
from flask_login import UserMixin
from models.like import likes  # association table

class User(db.Model, UserMixin):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(120), nullable=True)
    education = db.Column(db.String(120), nullable=True)
    area = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.String(200), nullable=True)
    skills = db.Column(db.String(500), nullable=True)
    photo = db.Column(db.String(200), nullable=True)  # <- add photo field

    # Relationship to posts
    posts = db.relationship("Post", back_populates="user", lazy=True)

    # Many-to-many likes
    liked_posts = db.relationship(
        "Post",
        secondary=likes,
        back_populates="liked_by"
    )
