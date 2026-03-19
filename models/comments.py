from datetime import datetime
from extensions import db

# Association table for comment likes
comment_likes = db.Table(
    'comment_likes',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('comment_id', db.Integer, db.ForeignKey('comments.id'), primary_key=True)
)

class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref="comments")
    post = db.relationship("Post", backref="comments")

    liked_by = db.relationship(
        "User",
        secondary=comment_likes,
        backref="liked_comments"
    )

    def __repr__(self):
        return f"<Comment {self.id} on Post {self.post_id}>"
