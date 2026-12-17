
from urllib.parse import urlsplit
from flask import current_app


def validate_url(url):

    # Check whether input is provided
    if not url or not isinstance(url, str):
        return False, "URL is required."

    url = url.strip()

    # Check maximum URL length
    max_length = current_app.config["MAX_URL_LENGTH"]

    if len(url) > max_length:
        return False, "URL exceeds maximum allowed length."

    # Reject whitespace, control characters and backslashes
    if any(
        char.isspace()
        or ord(char) < 32
        or char == "\\"
        for char in url
    ):
        return False, "URL contains invalid characters."

    try:

        parsed = urlsplit(url)

        # Only HTTP and HTTPS are accepted
        if parsed.scheme.lower() not in ("http", "https"):
            return False, "Only HTTP and HTTPS URLs are allowed."

        # Hostname must exist
        if not parsed.hostname:
            return False, "URL must contain a valid hostname."

        # Reject username/password in URLs
        if parsed.username or parsed.password:
            return False, "URLs containing credentials are not allowed."

        # Validate port syntax and range
        port = parsed.port

        if port is not None and not (1 <= port <= 65535):
            return False, "Invalid port number."

        return True, None

    except ValueError:
        return False, "Invalid URL format."
