import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "templates" / "college_data.json"
DB_FILE = BASE_DIR / "college.db"


def create_database():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    with sqlite3.connect(DB_FILE) as connection:
        cursor = connection.cursor()

        # Create college information table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS college_info (
                category TEXT PRIMARY KEY,
                information TEXT NOT NULL
            )
        """)

        # Create chat history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Insert college information
        for category, information in data.items():
            cursor.execute(
                """INSERT OR REPLACE INTO college_info
                (category, information) VALUES (?, ?)""",
                (category, json.dumps(information))
            )

    print("College information saved to SQLite!")


def get_college_info(category):
    with sqlite3.connect(DB_FILE) as connection:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT information FROM college_info WHERE category = ?",
            (category,)
        )

        result = cursor.fetchone()

        if result:
            try:
                return json.loads(result[0])
            except json.JSONDecodeError:
                return result[0]

        return "Information not available."


def save_chat_history(question, answer):
    with sqlite3.connect(DB_FILE) as connection:
        cursor = connection.cursor()

        cursor.execute(
            "INSERT INTO chat_history (question, answer) VALUES (?, ?)",
            (question, answer)
        )
def get_chat_history():
    with sqlite3.connect(DB_FILE) as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT question, answer, created_at FROM chat_history ORDER BY id DESC"
        )
        return cursor.fetchall()


if __name__ == "__main__":
    create_database()