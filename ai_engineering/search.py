"""Exact top-k retrieval over labeled numeric vectors."""
from heapq import nsmallest
from math import isfinite

from .dataset import load_csv
from .maths import _vector, cosine, euclidean

METRICS = {"cosine": cosine, "euclidean": euclidean}


def search_csv(path, query, *, k=5, metric="cosine"):
    """Rank a CSV whose first column is id and remaining columns are features."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer.")
    if metric not in METRICS:
        raise ValueError(f"Unknown metric: {metric}")
    columns, rows = load_csv(path)
    if columns[0] != "id" or len(columns) < 2:
        raise ValueError("Expected an id column followed by numeric feature columns.")
    features = columns[1:]
    query = _vector(query)
    if len(query) != len(features):
        raise ValueError(f"Expected {len(features)} query coordinates.")
    if metric == "cosine" and not any(query):
        raise ValueError("Cosine similarity is undefined for a zero query vector.")

    def candidates():
        seen = set()
        for index, row in enumerate(rows, start=1):
            identifier = row["id"]
            if not identifier or identifier in seen:
                raise ValueError(f"Data row {index}: id must be nonempty and unique.")
            seen.add(identifier)
            try:
                score = METRICS[metric](query, (row[name] for name in features))
                if not isfinite(score):
                    raise ValueError("Score exceeds the finite numeric range.")
            except ValueError as error:
                raise ValueError(f"Data row {index}: {error}") from error
            order = -score if metric == "cosine" else score
            yield order, identifier, score

    results = nsmallest(min(k, len(rows)), candidates())
    return {"metric": metric, "features": features, "candidate_count": len(rows),
            "results": [{"id": identifier, "score": score}
                        for _, identifier, score in results]}
