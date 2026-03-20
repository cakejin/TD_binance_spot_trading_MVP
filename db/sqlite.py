from __future__ import annotations

import sqlite3
from contextlib import contextmanager


class SqliteConnectionFactory:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()
