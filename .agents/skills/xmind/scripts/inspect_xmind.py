#!/usr/bin/env python3
"""Inspect XMind sheets, topics, notes, links, and resources without extracting the archive."""

import argparse
from collections import Counter
import json
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile


def xml_topic(element):
    topic = {"id": element.get("id"), "title": element.findtext("{*}title", "")}
    href = element.get("{http://www.w3.org/1999/xlink}href") or element.get("href")
    if href:
        topic["href"] = href
    if element.get("branch"):
        topic["branch"] = element.get("branch")
    if element.get("style-id"):
        topic["styleId"] = element.get("style-id")

    notes = element.find("{*}notes")
    if notes is not None:
        topic["notes"] = {
            "plain": {"content": notes.findtext("{*}plain", "")},
        }
        rich = notes.find("{*}html")
        if rich is not None:
            topic["notes"]["realHTML"] = {"content": ElementTree.tostring(rich, encoding="unicode")}
    image = element.find("{*}img")
    if image is not None and image.get("src"):
        topic["image"] = dict(image.attrib)

    for group in element.findall("{*}children/{*}topics"):
        kind = group.get("type", "attached")
        items = topic.setdefault("children", {}).setdefault(kind, [])
        items.extend(xml_topic(child) for child in group.findall("{*}topic"))
    return topic


def read_sheets(archive, members):
    if "content.json" in members:
        sheets = json.loads(archive.read("content.json"))
        if not isinstance(sheets, list) or not sheets:
            raise ValueError("content.json must contain a non-empty sheet list")
        return "content.json", sheets
    if "content.xml" not in members:
        raise ValueError("missing content.json and content.xml")

    sheets = []
    document = ElementTree.fromstring(archive.read("content.xml"))
    for sheet in document.findall("{*}sheet"):
        root = sheet.find("{*}topic")
        if root is None:
            raise ValueError("a content.xml sheet has no root topic")
        sheets.append({
            "id": sheet.get("id"),
            "title": sheet.findtext("{*}title", ""),
            "rootTopic": xml_topic(root),
            "relationships": [dict(item.attrib) for item in sheet.findall("{*}relationships/{*}relationship")],
        })
    if not sheets:
        raise ValueError("content.xml contains no sheets")
    return "content.xml", sheets


def walk_topic(node, branch="root"):
    if not isinstance(node, dict):
        raise ValueError("each topic must be an object")
    yield node, branch
    children = node.get("children", {})
    if not isinstance(children, dict):
        raise ValueError("topic children must be grouped by branch type")
    for kind, items in children.items():
        if not isinstance(items, list):
            raise ValueError("each branch must contain a topic list")
        for child in items:
            yield from walk_topic(child, kind)


def verify_crc(archive):
    for member in archive.infolist():
        try:
            with archive.open(member) as stream:
                while stream.read(1024 * 1024):
                    pass
        except Exception as error:
            raise ValueError(f"ZIP CRC verification failed for {member.filename!r}: {error}") from error


def inspect(archive, selected_sheet):
    members = set(archive.namelist())
    source, sheets = read_sheets(archive, members)
    declared = None
    if "manifest.json" in members:
        manifest = json.loads(archive.read("manifest.json"))
        if not isinstance(manifest, dict) or not isinstance(manifest.get("file-entries"), dict):
            raise ValueError("manifest.json has no file-entries object")
        declared = set(manifest["file-entries"])
    stats = []
    identifiers = Counter()
    internal_links = []
    resources = set()
    for sheet in sheets:
        if not isinstance(sheet, dict) or "rootTopic" not in sheet:
            raise ValueError(f"a {source} sheet has no root topic")
        nodes = list(walk_topic(sheet["rootTopic"]))
        for node, _ in nodes:
            if node.get("id"):
                identifiers[node["id"]] += 1
            href = node.get("href") or ""
            if href.startswith("xmind:#"):
                internal_links.append({"from": node.get("id"), "target": unquote(href[7:])})
            image = node.get("image") or {}
            for resource in (href, image.get("src") or ""):
                if resource.startswith("xap:"):
                    resources.add(unquote(resource[4:]).lstrip("/"))
        stats.append({
            "id": sheet.get("id"),
            "title": sheet.get("title"),
            "rootTitle": sheet["rootTopic"].get("title"),
            "topics": len(nodes),
            "branches": dict(Counter(branch for _, branch in nodes)),
            "notes": sum(bool(node.get("notes")) for node, _ in nodes),
            "richNotes": sum("realHTML" in (node.get("notes") or {}) for node, _ in nodes),
        })

    report = {
        "contentSource": source,
        "alsoContainsLegacyXml": source == "content.json" and "content.xml" in members,
        "sheets": stats,
        "internalLinks": len(internal_links),
        "unresolvedOrAmbiguousLinks": [link for link in internal_links if identifiers[link["target"]] != 1],
        "embeddedResources": len(resources),
        "missingResources": sorted(resources - members),
    }
    if declared is not None:
        report["missingManifestMembers"] = sorted(declared - members)
        report["undeclaredResources"] = sorted(resources - declared)
    if selected_sheet is not None:
        matches = [sheet for sheet in sheets if selected_sheet in (sheet.get("id"), sheet.get("title"))]
        if len(matches) != 1:
            raise ValueError("select one sheet by its unique title or ID")
        report["sheetContent"] = matches[0]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--sheet", help="include the contents of one sheet selected by title or ID")
    parser.add_argument("--verify-crc", action="store_true", help="read all ZIP members and verify their CRCs")
    args = parser.parse_args()
    try:
        with ZipFile(args.source) as archive:
            if args.verify_crc:
                verify_crc(archive)
            report = inspect(archive, args.sheet)
            if args.verify_crc:
                report["archiveCrc"] = "passed"
    except (OSError, BadZipFile, ValueError, ElementTree.ParseError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
