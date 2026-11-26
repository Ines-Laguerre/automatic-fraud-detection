"""Access to the fraud database."""

from sqlalchemy import create_engine, text


def check_connection(database_url: str) -> str:
    """Return the name of the database reached with this URL."""
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return connection.execute(text("SELECT current_database()")).scalar_one()
    finally:
        engine.dispose()
