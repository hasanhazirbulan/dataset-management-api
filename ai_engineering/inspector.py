"""Day 1: profile a dataset without modifying it."""
from collections import Counter

from .dataset import convert, load_csv


def infer_type(values):
    if not values:
        return "unknown"
    for kind in ("boolean", "integer", "number"):
        try:
            for value in values:
                convert(value, kind)
        except ValueError:
            continue
        return kind
    return "string"


def inspect_csv(path, target=None):
    columns, rows = load_csv(path)
    if target is not None and target not in columns:
        raise ValueError(f"Target column not found: {target}")
    profiles = {}
    for column in columns:
        values = [row[column] for row in rows if row[column] != ""]
        kind = infer_type(values)
        profile = {
            "type": kind,
            "missing": len(rows) - len(values),
            "unique": len(set(values)),
        }
        if kind in {"integer", "number"}:
            numbers = [convert(value, kind) for value in values]
            profile.update(min=min(numbers), max=max(numbers))
        profiles[column] = profile
    report = {
        "row_count": len(rows),
        "column_count": len(columns),
        "duplicate_rows": len(rows) - len({tuple(row.values()) for row in rows}),
        "columns": profiles,
    }
    if target is not None:
        counts = Counter(row[target] for row in rows if row[target] != "")
        total = sum(counts.values())
        report["target"] = {
            "name": target,
            "missing": profiles[target]["missing"],
            "classes": {label: {"count": count, "fraction": count / total}
                        for label, count in counts.items()},
        }
    return report
