"""Shared CSV loading and scalar conversion."""
import csv
import math


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = [cell.strip() for cell in next(reader, [])]
        if not columns or "" in columns or len(set(columns)) != len(columns):
            raise ValueError("CSV headers must be nonempty and unique.")
        rows = []
        for index, cells in enumerate(reader, start=1):
            if len(cells) != len(columns):
                raise ValueError(f"Data row {index}: expected {len(columns)} columns.")
            rows.append(dict(zip(columns, (cell.strip() for cell in cells))))
        return columns, rows


def convert(value, kind):
    if kind == "string":
        return value
    if kind == "integer":
        return int(value)
    if kind == "boolean":
        if value.lower() not in {"true", "false"}:
            raise ValueError("Expected true or false")
        return value.lower() == "true"
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Expected finite number")
    return number
