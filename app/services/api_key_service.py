
import secrets
from hashlib import sha256

from app.extensions import db
from app.models.user import User


def hash_api_key(api_key):
    """Create a SHA-256 digest of the API key."""
    return sha256(api_key.encode("utf-8")).hexdigest()


def generate_api_key(user_id):
    """Generate and securely store a new API key."""
    user = db.session.get(User, user_id)

    if not user:
        raise ValueError("User not found.")

    api_key = "lf_" + secrets.token_urlsafe(32)

    user.api_key_hash = hash_api_key(api_key)
    db.session.commit()

    # The raw key is returned only once.
    return api_key


def get_user_from_api_key(api_key):
    """Find the user associated with a valid API key."""
    if not isinstance(api_key, str) or not api_key.startswith("lf_"):
        return None

    key_hash = hash_api_key(api_key)

    return User.query.filter_by(api_key_hash=key_hash).first()


def revoke_api_key(user_id):
    """Revoke the user's existing API key."""
    user = db.session.get(User, user_id)

    if not user:
        raise ValueError("User not found.")

    if not user.api_key_hash:
        return False

    user.api_key_hash = None
    db.session.commit()

    return True
