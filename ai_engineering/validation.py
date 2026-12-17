"""Day 2: validate normalized CSV cells against a JSON contract."""
from .dataset import convert, load_csv

KINDS = {"string", "integer", "number", "boolean"}
FLAGS = {"required", "unique"}
BOUNDS = {"min", "max"}


def check_schema(schema):
    if not isinstance(schema, dict) or set(schema) - {"columns", "allow_extra"}:
        raise ValueError("The schema accepts only columns and allow_extra.")
    columns = schema.get("columns")
    if not isinstance(columns, dict) or not columns:
        raise ValueError("columns must be a nonempty object.")
    if type(schema.get("allow_extra", False)) is not bool:
        raise ValueError("allow_extra must be a boolean.")
    for name, rules in columns.items():
        if not name or name != name.strip() or not isinstance(rules, dict):
            raise ValueError(f"Invalid column definition: {name!r}")
        kind = rules.get("type")
        if (not isinstance(kind, str) or kind not in KINDS
                or set(rules) - (FLAGS | BOUNDS | {"type", "allowed"})):
            raise ValueError(f"Invalid rule: {name}")
        if any(type(rules.get(flag, False)) is not bool for flag in FLAGS):
            raise ValueError(f"required and unique must be booleans: {name}")
        for bound in BOUNDS & rules.keys():
            if kind not in {"integer", "number"} or type(rules[bound]) not in {int, float}:
                raise ValueError(f"Invalid numeric bound: {name}.{bound}")
        if "min" in rules and "max" in rules and rules["min"] > rules["max"]:
            raise ValueError(f"min exceeds max: {name}")
        if "allowed" in rules:
            allowed = rules["allowed"]
            expected = {"integer": (int,), "number": (int, float),
                        "boolean": (bool,), "string": (str,)}[kind]
            if not isinstance(allowed, list) or not allowed or any(
                type(item) not in expected for item in allowed
            ):
                raise ValueError(f"Invalid allowed list: {name}")
    return columns


def validate_csv(path, schema):
    rules_by_column = check_schema(schema)
    columns, rows = load_csv(path)
    errors = []

    def issue(column, code, row=None):
        errors.append({"row": row, "column": column, "code": code})

    for column, rules in rules_by_column.items():
        if column not in columns:
            if rules.get("required", False):
                issue(column, "missing_column")
            continue
        seen = set()
        for index, row in enumerate(rows, start=1):
            raw = row[column]
            if raw == "":
                if rules.get("required", False):
                    issue(column, "required", index)
                continue
            try:
                value = convert(raw, rules["type"])
            except ValueError:
                issue(column, "type", index)
                continue
            if "min" in rules and value < rules["min"]:
                issue(column, "min", index)
            if "max" in rules and value > rules["max"]:
                issue(column, "max", index)
            if "allowed" in rules and value not in rules["allowed"]:
                issue(column, "allowed", index)
            if rules.get("unique", False):
                if value in seen:
                    issue(column, "unique", index)
                seen.add(value)

    if not schema.get("allow_extra", False):
        for column in columns:
            if column not in rules_by_column:
                issue(column, "extra_column")
    return {"valid": not errors, "row_count": len(rows), "errors": errors}
