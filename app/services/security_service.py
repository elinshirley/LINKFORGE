
from werkzeug.security import generate_password_hash, check_password_hash


def hash_link_password(password):
    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty.")

    if len(password) < 4:
        raise ValueError("Password must contain at least 4 characters.")

    if len(password) > 128:
        raise ValueError("Password cannot exceed 128 characters.")

    return generate_password_hash(password)


def verify_link_password(password, password_hash):
    if not password_hash:
        return True

    if not isinstance(password, str):
        return False

    return check_password_hash(password_hash, password)
