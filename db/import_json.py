"""Перенос исходных JSON-данных в SQLite."""
import argparse
import json
import sqlite3
from pathlib import Path

from .database import DEFAULT_PATH, ROOT_DIR, connect


def read_records(directory, filename):
    path = Path(directory) / filename
    with path.open(encoding="utf-8") as source:
        records = json.load(source)
    if not isinstance(records, list) or not all(
        isinstance(item, dict) for item in records
    ):
        raise ValueError(f"Ожидался список объектов: {filename}")
    return records


def import_data(data_dir=ROOT_DIR / "data", db_path=DEFAULT_PATH):
    records = {
        name: read_records(data_dir, f"{name}.json")
        for name in ("students", "categories", "achievements", "confirmations")
    }
    student_names = {item["id"]: item["name"] for item in records["students"]}
    category_names = {
        item["id"]: item["name"] for item in records["categories"]
    }
    students = [
        (s["id"], s["name"], s["group"]) for s in records["students"]
    ]
    categories = [
        (c["id"], c["name"], c.get("description", ""))
        for c in records["categories"]
    ]
    achievements = [
        (a["id"], a["student_id"], a["category_id"], a["title"],
         " ".join([a["title"], student_names[a["student_id"]],
                   category_names[a["category_id"]]]).casefold())
        for a in records["achievements"]
    ]
    confirmations = [
        (c["id"], c["achievement_id"], c["status"], c["points"])
        for c in records["confirmations"]
    ]
    schema = (ROOT_DIR / "sql" / "schema.sql").read_text(encoding="utf-8")
    with connect(db_path) as connection:
        connection.executescript(schema)
        connection.execute("BEGIN IMMEDIATE")
        tables = ("confirmations", "achievements", "categories", "students")
        for name in tables:
            connection.execute(f"DELETE FROM {name}")
        connection.executemany(
            "INSERT INTO students VALUES (?, ?, ?)", students,
        )
        connection.executemany(
            "INSERT INTO categories VALUES (?, ?, ?)", categories,
        )
        connection.executemany(
            "INSERT INTO achievements VALUES (?, ?, ?, ?, ?)", achievements,
        )
        connection.executemany(
            "INSERT INTO confirmations VALUES (?, ?, ?, ?)", confirmations,
        )
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Нарушены связи между таблицами")
    return {name: len(items) for name, items in records.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT_DIR / "data")
    parser.add_argument("--database", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args()
    try:
        counts = import_data(args.data_dir, args.database)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(1, f"Импорт не выполнен: {error}\n")
    for name, count in counts.items():
        print(f"{name}: {count}")


if __name__ == "__main__":
    main()
