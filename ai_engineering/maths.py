"""Day 3: numerical primitives for feature engineering."""
from math import fsum, hypot, isfinite, sqrt


def _vector(values):
    vector = tuple(float(value) for value in values)
    if not vector or not all(map(isfinite, vector)):
        raise ValueError("Vectors must be nonempty and contain only finite values.")
    return vector


def _pairs(left, right):
    return tuple(zip(_vector(left), _vector(right), strict=True))


def mean(values):
    vector = _vector(values)
    return fsum(value / len(vector) for value in vector)


def variance(values, *, sample=False):
    vector = _vector(values)
    divisor = len(vector) - int(sample)
    if divisor <= 0:
        raise ValueError("Sample variance requires at least two values.")
    center = mean(vector)
    return fsum((value - center) ** 2 / divisor for value in vector)


def stddev(values, *, sample=False):
    return sqrt(variance(values, sample=sample))


def zscore(values):
    vector = _vector(values)
    center, spread = mean(vector), stddev(vector)
    if spread == 0:
        return (0.0,) * len(vector)
    return tuple((value - center) / spread for value in vector)


def minmax(values):
    vector = _vector(values)
    low, high = min(vector), max(vector)
    if low == high:
        return (0.0,) * len(vector)
    scale = max(abs(low), abs(high))
    scaled_low, scaled_high = low / scale, high / scale
    return tuple((value / scale - scaled_low) / (scaled_high - scaled_low)
                 for value in vector)


def dot(left, right):
    return fsum(a * b for a, b in _pairs(left, right))


def euclidean(left, right):
    return hypot(*(a - b for a, b in _pairs(left, right)))


def cosine(left, right):
    a, b = zip(*_pairs(left, right))
    scale_a, scale_b = max(map(abs, a)), max(map(abs, b))
    if not scale_a or not scale_b:
        raise ValueError("Cosine similarity is undefined for a zero vector.")
    unit_a = tuple(value / scale_a for value in a)
    unit_b = tuple(value / scale_b for value in b)
    value = dot(unit_a, unit_b) / (hypot(*unit_a) * hypot(*unit_b))
    return max(-1.0, min(1.0, value))
