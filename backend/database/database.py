import json
import sqlite3
from pathlib import Path
from backend.config import DATABASE_PATH


def connect(path: Path | str = DATABASE_PATH) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def initialize(path: Path | str = DATABASE_PATH) -> None:
    with connect(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL,
            people_count INTEGER NOT NULL, faces_count INTEGER NOT NULL,
            detected_text TEXT NOT NULL, detected_colors TEXT NOT NULL,
            image_path TEXT, processed_path TEXT, audio_path TEXT, message TEXT NOT NULL,
            processing_ms REAL NOT NULL)""")


def save_analysis(result: dict, image_path: str, processed_path: str, audio_path: str | None = None,
                  path: Path | str = DATABASE_PATH) -> int:
    with connect(path) as db:
        cursor = db.execute("""INSERT INTO analyses(timestamp,people_count,faces_count,detected_text,
            detected_colors,image_path,processed_path,audio_path,message,processing_ms)
            VALUES(?,?,?,?,?,?,?,?,?,?)""", (result["timestamp"], result["people_detected"],
            result["faces_detected"], json.dumps(result["text_detected"], ensure_ascii=False),
            json.dumps(result["colors"], ensure_ascii=False), image_path, processed_path,
            audio_path, result["message"], result["processing_ms"]))
        return int(cursor.lastrowid)


def history(limit: int = 20, path: Path | str = DATABASE_PATH) -> list[dict]:
    with connect(path) as db:
        rows = db.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    output = []
    for row in rows:
        item = dict(row)
        item["detected_text"] = json.loads(item["detected_text"])
        item["detected_colors"] = json.loads(item["detected_colors"])
        output.append(item)
    return output
