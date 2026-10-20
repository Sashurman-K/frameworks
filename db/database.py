"""Подключение к базе данных приложения."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT_DIR / "data" / "portfolio.sqlite3"


@contextmanager
def connect(path=DEFAULT_PATH, *, read_only=False):
    path = Path(path).resolve()
    if read_only:
        connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()
