"""Storage adapters for immutable CSVs and their SQLite metadata."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from .schemas import Dataset, DatasetPage


class DatasetRepository:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        with self.connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS datasets (
                    id TEXT PRIMARY KEY, filename TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL, row_count INTEGER NOT NULL,
                    column_count INTEGER NOT NULL, created_at TEXT NOT NULL
                )
            """)

    def add(self, dataset: Dataset):
        with self.connection() as connection:
            connection.execute("""
                INSERT INTO datasets
                (id, filename, size_bytes, row_count, column_count, created_at)
                VALUES (:id, :filename, :size_bytes, :row_count, :column_count, :created_at)
            """, dataset.model_dump(mode="json"))

    def get(self, dataset_id: UUID):
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM datasets WHERE id = ?", (str(dataset_id),)
            ).fetchone()
        return Dataset(**dict(row)) if row else None

    def list(self, limit: int, offset: int):
        with self.connection() as connection:
            connection.execute("BEGIN")
            total = connection.execute("SELECT COUNT(*) FROM datasets").fetchone()[0]
            rows = connection.execute("""
                SELECT * FROM datasets ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?
            """, (limit, offset)).fetchall()
        return DatasetPage(items=[Dataset(**dict(row)) for row in rows],
                           total=total, limit=limit, offset=offset)

    def delete(self, dataset_id: UUID):
        with self.connection() as connection:
            result = connection.execute("DELETE FROM datasets WHERE id = ?", (str(dataset_id),))
            return result.rowcount == 1


class CsvRepository:
    def __init__(self, root: Path):
        self.root = root

    def path(self, dataset_id: UUID):
        return self.root / f"{dataset_id}.csv"
