
from datetime import datetime
from app.extensions import db


class URL(db.Model):

    __tablename__ = "urls"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    short_code = db.Column(
        db.String(16),
        unique=True,
        nullable=False,
        index=True
    )

    original_url = db.Column(
        db.String(2048),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    click_count = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # Password protection
    password_hash = db.Column(
        db.String(255),
        nullable=True
    )

    user = db.relationship(
        "User",
        backref="urls"
    )

    def __repr__(self):
        return f"<URL {self.short_code}>"
