
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE_PATH = INSTANCE_DIR / "linkforge.db"


class Config:

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-only-secret"
    )

    SQLALCHEMY_DATABASE_URI = (
        f"sqlite:///{DATABASE_PATH.as_posix()}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAX_CONTENT_LENGTH = 16 * 1024

    URL_CODE_LENGTH = 7

    MAX_URL_LENGTH = 2048
