# models/like.py
from extensions import db

likes = db.Table(
    'likes',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('post_id', db.Integer, db.ForeignKey('post.id'), primary_key=True),
    db.Column('timestamp', db.DateTime, default=db.func.current_timestamp())
)


