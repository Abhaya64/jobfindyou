# models/post.py
from extensions import db
from datetime import datetime
from models.like import likes
from models.user import User

class Post(db.Model):
    __tablename__ = "post"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=True)
    content = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    user = db.relationship("User", back_populates="posts", lazy=True)

    liked_by = db.relationship(
        "User",
        secondary=likes,
        back_populates="liked_posts"
    )
