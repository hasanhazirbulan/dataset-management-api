"""Coordinate metadata, file lifecycle, and the existing Day 01–04 algorithms."""
import csv
import os
from datetime import datetime, timezone
from pathlib import PurePosixPath
from tempfile import NamedTemporaryFile
from threading import RLock
from typing import BinaryIO
from uuid import UUID, uuid4

from ai_engineering.dataset import load_csv
from ai_engineering.inspector import inspect_csv
from ai_engineering.search import search_csv
from ai_engineering.validation import validate_csv

from .repositories import CsvRepository, DatasetRepository
from .schemas import Dataset, SearchRequest, ValidationRequest

MAX_UPLOAD = 5_000_000


class DatasetError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


class DatasetService:
    def __init__(self, metadata: DatasetRepository, files: CsvRepository):
        self.metadata = metadata
        self.files = files
        self.lock = RLock()

    def upload(self, raw_name: str, stream: BinaryIO):
        filename = PurePosixPath(raw_name.replace("\\", "/")).name
        if not filename.lower().endswith(".csv"):
            raise DatasetError(415, "Upload a .csv file.")
        if len(filename) > 255 or any(ord(char) < 32 for char in filename):
            raise DatasetError(400, "Invalid filename.")

        dataset_id = uuid4()
        destination = self.files.path(dataset_id)
        size = 0
        with NamedTemporaryFile(dir=self.files.root, suffix=".tmp") as stage:
            while chunk := stream.read(64 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD:
                    raise DatasetError(413, "CSV exceeds 5 MB (5,000,000 bytes).")
                if b"\x00" in chunk:
                    raise DatasetError(400, "CSV contains a null byte.")
                stage.write(chunk)
            stage.flush()
            try:
                columns, rows = load_csv(stage.name)
            except (ValueError, csv.Error) as error:
                raise DatasetError(400, f"Malformed CSV: {error}") from error
            dataset = Dataset(id=dataset_id, filename=filename, size_bytes=size,
                              row_count=len(rows), column_count=len(columns),
                              created_at=datetime.now(timezone.utc))
            with self.lock:
                os.link(stage.name, destination)
                try:
                    self.metadata.add(dataset)
                except Exception:
                    destination.unlink()
                    raise
        return dataset

    def get(self, dataset_id: UUID):
        dataset = self.metadata.get(dataset_id)
        if dataset is None:
            raise DatasetError(404, "Dataset not found.")
        return dataset

    def list(self, limit: int, offset: int):
        return self.metadata.list(limit, offset)

    def delete(self, dataset_id: UUID):
        with self.lock:
            self.get(dataset_id)
            path = self.files.path(dataset_id)
            tombstone = path.with_suffix(".deleting")
            os.replace(path, tombstone)
            try:
                self.metadata.delete(dataset_id)
            except Exception:
                os.replace(tombstone, path)
                raise
            tombstone.unlink()

    def analyze(self, dataset_id, operation, *args, **kwargs):
        with self.lock:
            self.get(dataset_id)
            try:
                return operation(self.files.path(dataset_id), *args, **kwargs)
            except (ValueError, OverflowError) as error:
                raise DatasetError(422, str(error)) from error

    def profile(self, dataset_id, target):
        return self.analyze(dataset_id, inspect_csv, target)

    def validate(self, dataset_id, contract: ValidationRequest):
        return self.analyze(dataset_id, validate_csv, contract.model_dump(exclude_unset=True))

    def search(self, dataset_id, request: SearchRequest):
        return self.analyze(dataset_id, search_csv, request.query, k=request.k, metric=request.metric)
