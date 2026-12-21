#!/usr/bin/env python3
"""Build a single-sheet XMind file from a UTF-8 JSON topic tree."""

import argparse
import io
import json
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def build_topic(spec):
    if not isinstance(spec, dict):
        raise ValueError("each topic must be an object")
    unknown = spec.keys() - {"title", "note", "folded", "children"}
    if unknown:
        raise ValueError(f"unknown topic fields: {', '.join(sorted(unknown))}")
    children = spec.get("children", [])
    folded = spec.get("folded", False)
    note = spec.get("note")
    if not isinstance(children, list) or not isinstance(folded, bool):
        raise ValueError("children must be a list and folded must be a boolean")
    if note is not None and not isinstance(note, str):
        raise ValueError("note must be a string")

    topic = {
        "id": str(uuid4()),
        "class": "topic",
        "title": required_text(spec.get("title"), "title"),
        "structureClass": "org.xmind.ui.logic.right",
    }
    if note:
        topic["notes"] = {"plain": {"content": note}}
    if children:
        topic["children"] = {"attached": [build_topic(child) for child in children]}
        if folded:
            topic["branch"] = "folded"
    return topic


def build_archive(spec):
    if not isinstance(spec, dict) or spec.keys() != {"sheet", "root"}:
        raise ValueError("input must contain exactly sheet and root")
    content = [{
        "id": str(uuid4()),
        "revisionId": str(uuid4()),
        "class": "sheet",
        "title": required_text(spec["sheet"], "sheet"),
        "rootTopic": build_topic(spec["root"]),
    }]
    metadata = {"dataStructureVersion": "3", "layoutEngineVersion": "5"}
    manifest = {"file-entries": {"content.json": {}, "metadata.json": {}}}
    files = {"content.json": content, "metadata.json": metadata, "manifest.json": manifest}
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, json.dumps(data, ensure_ascii=False).encode("utf-8"))
    return output.getvalue(), files


def write_archive(path, data, expected):
    with path.open("xb") as output:
        try:
            output.write(data)
            output.flush()
            with ZipFile(path) as archive:
                if archive.testzip() or any(
                    json.loads(archive.read(name)) != value for name, value in expected.items()
                ):
                    raise ValueError("XMind read-back verification failed")
        except (OSError, ValueError, BadZipFile):
            output.close()
            path.unlink(missing_ok=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".xmind":
            raise ValueError("output must end in .xmind")
        data, expected = build_archive(json.loads(args.source.read_text(encoding="utf-8-sig")))
        write_archive(args.output, data, expected)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
