
from sqlalchemy import text

from app import create_app
from app.extensions import db


app = create_app()

with app.app_context():

    with db.engine.begin() as connection:

        users = connection.execute(
            text("SELECT id, email FROM users ORDER BY id")
        ).fetchall()

        if len(users) != 1:
            raise RuntimeError(
                "Expected exactly one registered user. "
                "Migration stopped without changing ownership."
            )

        owner_id = users[0].id

        columns = connection.execute(
            text("PRAGMA table_info(urls)")
        ).fetchall()

        column_names = [column[1] for column in columns]

        if "user_id" not in column_names:
            connection.execute(
                text(
                    "ALTER TABLE urls "
                    "ADD COLUMN user_id INTEGER "
                    "REFERENCES users(id)"
                )
            )

        connection.execute(
            text(
                "UPDATE urls SET user_id = :owner_id "
                "WHERE user_id IS NULL"
            ),
            {"owner_id": owner_id}
        )

        remaining = connection.execute(
            text("SELECT COUNT(*) FROM urls WHERE user_id IS NULL")
        ).scalar()

        if remaining:
            raise RuntimeError(
                "Some URLs still have no owner. Migration stopped."
            )

    print("Ownership migration completed successfully.")
    print(f"Assigned existing URLs to: {users[0].email}")
