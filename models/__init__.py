# Import the SQLAlchemy instance directly from extensions (not app)
try:
    from extensions import db  # ensures no circular import
except ImportError:
    db = None  # avoids Pylance error when type-checking

# Import all model classes
from .user import User
from .post import Post
from .job import Job
from .notifications import Notification
from .comments import Comment

__all__ = ["db", "User", "Post", "Job", "Notification", "Comment"]


