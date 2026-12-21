#!/usr/bin/env python3
"""Inventory feedback sources and check the links in a feedback ledger."""

import argparse
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import re
import sys


def load(path):
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def text_present(value):
    return isinstance(value, str) and bool(value.strip())


def index_rows(rows, label):
    if not isinstance(rows, list):
        raise ValueError(f"{label} must be an array")
    index = {}
    for position, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not text_present(row.get("id")):
            raise ValueError(f"{label} row {position} needs a string id")
        key = row["id"]
        if key in index:
            raise ValueError(f"duplicate {label} id: {key}")
        index[key] = row
    return index


@contextmanager
def open_log(path):
    if path.suffix != ".zst":
        with path.open(encoding="utf-8-sig") as file:
            yield file
        return
    try:
        from compression import zstd
    except ImportError as error:
        raise ValueError("reading a .zst log requires Python 3.14 with compression.zstd") from error
    try:
        with zstd.open(path, mode="rt", encoding="utf-8-sig") as file:
            yield file
    except (zstd.ZstdError, EOFError) as error:
        raise ValueError(f"cannot decompress log: {error}") from error


def attachment_slots(record):
    if record.get("type") != "event_msg":
        return None
    payload = record["payload"]
    event = payload.get("type")
    if event == "item_completed" and payload["item"].get("type") == "UserMessage":
        return [f"content[{i}]" for i, block in enumerate(payload["item"]["content"])
                if block.get("type") != "text"]
    if event == "user_message":
        return [f"{field}[{i}]" for field in ("images", "local_images")
                for i, _ in enumerate(payload.get(field) or [])]
    return None


def read_log(path, source_id, first, last):
    items = []
    last_read = 0
    with open_log(path) as file:
        for line_number, line in enumerate(file, 1):
            if line_number < first:
                continue
            if last is not None and line_number > last:
                break
            last_read = line_number
            if not line.strip():
                continue
            try:
                slots = attachment_slots(json.loads(line))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise ValueError(f"cannot parse log line {line_number}: {error}") from error
            if slots is None:
                continue
            key = f"{source_id}:L{line_number}"
            items.append({"id": key, "source": source_id, "line": line_number, "kind": "message"})
            items.extend({"id": f"{key}:A{i}", "source": source_id, "line": line_number,
                          "slot": slot, "kind": "attachment"} for i, slot in enumerate(slots, 1))
    if last is not None and last_read < last:
        raise ValueError(f"log ends before requested last_line {last}")
    if not items:
        raise ValueError("no supported user message events in the requested range")
    return items, last_read


def inventory(manifest):
    requested = index_rows(load(manifest), "source")
    if not requested:
        raise ValueError("provide at least one source")
    result = {"sources": [], "items": [], "source_errors": []}
    for key, spec in requested.items():
        try:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError("source id must use letters, digits, underscores or hyphens")
            if not text_present(spec.get("path")):
                raise ValueError("missing source path")
            path = (manifest.parent / spec["path"]).resolve()
            if not path.is_file():
                raise ValueError(f"file not found: {path}")
            kind = spec.get("kind")
            if kind == "evidence":
                if "first_line" in spec or "last_line" in spec:
                    raise ValueError("line ranges apply only to Codex logs")
                items = [{"id": key, "source": key, "kind": "evidence"}]
                window = {}
            elif kind == "codex":
                first, last = spec.get("first_line", 1), spec.get("last_line")
                if type(first) is not int or first < 1 or (last is not None and (
                        type(last) is not int or last < first)):
                    raise ValueError("expected 1 <= first_line <= last_line")
                items, end = read_log(path, key, first, last)
                window = {"first_line": first, "last_line": end}
            else:
                raise ValueError("kind must be codex or evidence")
        except (OSError, ValueError) as error:
            result["source_errors"].append({"id": key, "error": str(error)})
            continue
        result["sources"].append({"id": key, "path": str(path), "kind": kind, **window})
        result["items"].extend(items)
    return result, bool(result["source_errors"])


def verify(inventory_path, ledger_path):
    source_inventory, ledger = load(inventory_path), load(ledger_path)
    items = index_rows(source_inventory["items"], "inventory item")
    dispositions = index_rows(ledger["dispositions"], "disposition")
    issues = index_rows(ledger["issues"], "issue")
    errors = []
    unreadable = []
    referenced = set()
    if not items:
        errors.append("inventory contains no source items")
    for key in sorted(items.keys() - dispositions.keys()):
        errors.append(f"source lacks a disposition: {key}")
    for key, row in dispositions.items():
        if key not in items:
            errors.append(f"unknown source in dispositions: {key}")
        status = row.get("status")
        if status == "recorded":
            links = row.get("issues")
            if not isinstance(links, list) or not links or not all(text_present(x) for x in links):
                errors.append(f"recorded source needs at least one issue id: {key}")
                continue
            for issue in sorted(set(links) - issues.keys()):
                errors.append(f"source {key} refers to unknown issue: {issue}")
            if key in items:
                referenced.update(links)
        elif status in ("excluded", "unreadable"):
            if not text_present(row.get("reason")):
                errors.append(f"source {key} requires a reason for {status}")
            if row.get("issues"):
                errors.append(f"source {key} has issue links despite status {status}")
            if status == "unreadable":
                unreadable.append(key)
        else:
            errors.append(f"invalid source status: {key}")

    required = ("trigger", "scope", "requirement", "acceptance")
    for key, issue in issues.items():
        if key not in referenced:
            errors.append(f"issue has no source: {key}")
        status = issue.get("status")
        if status in ("covered", "proposed"):
            fields = (*required, "target")
        elif status == "deferred":
            fields = (*required, "reason")
        elif status == "superseded":
            fields = (*required, "superseded_by")
        else:
            errors.append(f"invalid issue status: {key}")
            fields = required
        for field in fields:
            if not text_present(issue.get(field)):
                errors.append(f"issue {key} needs {field}")
        if status == "superseded":
            seen = {key}
            cursor = issue
            while cursor.get("status") == "superseded":
                successor = cursor.get("superseded_by")
                if not text_present(successor) or successor not in issues or successor in seen:
                    errors.append(f"invalid replacement chain from {key}")
                    break
                seen.add(successor)
                cursor = issues[successor]

    result = {"source_items": len(items), "issues": len(issues),
              "dispositions": dict(Counter(str(row.get("status")) for row in dispositions.values())),
              "source_errors": source_inventory["source_errors"], "unreadable": unreadable,
              "errors": errors}
    return result, bool(result["source_errors"] or unreadable or errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("inventory", help="index the sources specified in a JSON manifest")
    plan.add_argument("manifest", type=Path)
    check = commands.add_parser("verify", help="check coverage and references against an inventory")
    check.add_argument("inventory", type=Path)
    check.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inventory":
            result, failed = inventory(args.manifest)
        else:
            result, failed = verify(args.inventory, args.ledger)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"feedback-check: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
