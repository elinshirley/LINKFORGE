
from datetime import datetime, timezone

from app.extensions import db


class Click(db.Model):
    __tablename__ = "clicks"

    id = db.Column(db.Integer, primary_key=True)

    url_id = db.Column(
        db.Integer,
        db.ForeignKey("urls.id"),
        nullable=False,
        index=True
    )

    clicked_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(512), nullable=True)
    referrer = db.Column(db.String(2048), nullable=True)

    def __repr__(self):
        return f"<Click {self.id} - URL {self.url_id}>"
