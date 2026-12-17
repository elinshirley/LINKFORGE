
import secrets
import string
import re

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.url import URL
from app.services.security_service import hash_link_password


CHARACTERS = string.ascii_letters + string.digits

RESERVED_CODES = {
    "api", "dashboard", "analytics", "login", "register",
    "logout", "health", "static", "favicon",
}


def generate_short_code():
    length = current_app.config["URL_CODE_LENGTH"]
    return "".join(secrets.choice(CHARACTERS) for _ in range(length))


def validate_custom_alias(alias):
    if not isinstance(alias, str):
        return False, "Custom alias must be text."

    alias = alias.strip().lower()

    if not alias:
        return False, "Custom alias cannot be empty."

    if not 3 <= len(alias) <= 16:
        return False, "Custom alias must contain 3 to 16 characters."

    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", alias):
        return False, "Use only lowercase letters, numbers and hyphens."

    if alias in RESERVED_CODES:
        return False, "This alias is reserved. Please choose another."

    return True, None


def create_short_url(
    original_url,
    user_id,
    custom_alias=None,
    expires_at=None,
    password=None
):
    password_hash = None

    if password is not None and password != "":
        password_hash = hash_link_password(password)

    if custom_alias is not None:
        custom_alias = custom_alias.strip().lower()

        is_valid, error = validate_custom_alias(custom_alias)

        if not is_valid:
            raise ValueError(error)

        existing_url = URL.query.filter_by(
            short_code=custom_alias
        ).first()

        if existing_url:
            raise ValueError("This custom alias is already taken.")

        new_url = URL(
            short_code=custom_alias,
            original_url=original_url,
            user_id=user_id,
            expires_at=expires_at,
            password_hash=password_hash
        )

        db.session.add(new_url)

        try:
            db.session.commit()
            return new_url

        except IntegrityError:
            db.session.rollback()
            raise ValueError("This custom alias is already taken.")

    max_attempts = 10

    for attempt in range(max_attempts):
        short_code = generate_short_code()

        new_url = URL(
            short_code=short_code,
            original_url=original_url,
            user_id=user_id,
            expires_at=expires_at,
            password_hash=password_hash
        )

        db.session.add(new_url)

        try:
            db.session.commit()
            return new_url

        except IntegrityError:
            db.session.rollback()

    raise RuntimeError(
        "Unable to generate a unique short code. Please try again."
    )
