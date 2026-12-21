#!/usr/bin/env python3
"""Verify a local candidate checkpoint before starting a Codex Worker."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys


EVENT = "pstack.checkpoint.intake"
STATUSES = {"reused", "partial", "fallback", "not_requested"}
HEAD = r"[0-9a-f]{40}(?:[0-9a-f]{24})?"
FINGERPRINT = re.compile(r"([0-9a-f]{64}) [ *](.+)")
ANCHOR = re.compile(r"(.+?):([1-9][0-9]*):(.*)")


def git(cwd, *args):
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(cwd), *args],
        capture_output=True, check=True,
    ).stdout


def identity(cwd):
    root, common, head = os.fsdecode(git(
        cwd, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir", "HEAD",
    )).splitlines()
    return Path(root).resolve(), Path(common).resolve(), head


def parse_checkpoint(raw):
    lines = raw.decode("utf-8").splitlines()
    if not lines:
        raise ValueError("empty_checkpoint")
    combined = re.fullmatch(r"Git root (.+); HEAD (" + HEAD + r")", lines[0])
    if combined:
        root, head = combined.groups()
        body = lines[1:]
    elif len(lines) >= 2 and re.fullmatch(HEAD, lines[1]):
        root, head = lines[:2]
        body = lines[2:]
    else:
        raise ValueError("unrecognized_checkpoint_header")
    if not Path(root).is_absolute():
        raise ValueError("checkpoint_root_not_absolute")
    files, locations = {}, []
    for line in body:
        if match := FINGERPRINT.fullmatch(line):
            digest, name = match.groups()
            if name in files and files[name] != digest:
                raise ValueError("conflicting_fingerprints")
            files[name] = digest
        elif match := ANCHOR.fullmatch(line):
            name, row, excerpt = match.groups()
            locations.append((name, int(row), excerpt.strip()))
    if not files or len(files) > 64 or len(locations) > 128:
        raise ValueError("missing_or_oversized_candidate_paths")
    return Path(root), head, files, locations


def checked_path(root, name):
    relative = PurePosixPath(name)
    if (relative.is_absolute() or relative.as_posix() != name
            or not relative.parts or any(p.casefold() in {".git", ".."} for p in relative.parts)
            or any(c in name for c in "\\\r\n\t\0:")):
        raise ValueError("invalid_candidate_path")
    path = root.joinpath(*relative.parts)
    if path.resolve() != path:
        raise ValueError("linked_candidate_path")
    return path


def intake(cwd, checkpoint):
    receipt = {"type": EVENT, "version": 1, "checkout": str(cwd), "status": "not_requested"}
    if checkpoint is None:
        return receipt
    receipt.update(checkpoint=str(checkpoint), status="fallback")
    try:
        with checkpoint.open("rb") as item:
            raw = item.read(128 * 1024 + 1)
        if len(raw) > 128 * 1024:
            raise ValueError("oversized_checkpoint")
        receipt["checkpoint_sha256"] = hashlib.sha256(raw).hexdigest()
        source, base, files, locations = parse_checkpoint(raw)
        root, common, head = identity(cwd)
        if root != cwd:
            raise ValueError("checkout_is_not_git_root")
        if source.resolve() != root:
            source_root, source_common, _ = identity(source)
            if source_root != source.resolve() or source_common != common:
                raise ValueError("different_repository")
        paths = {name: checked_path(root, name) for name in files}
        status_output = os.fsdecode(git(
            root, "--literal-pathspecs", "status", "--porcelain=v1", "-z",
            "--no-renames", "--untracked-files=all", "--", *paths,
        ))
        receipt.update(head=head, checkpoint_head=base, different_worktree=source.resolve() != root,
                       scoped_status=status_output.split("\0")[:-1], matching=[], changed=[], anchors=[])
        anchors_by_file = {}
        for name, row, excerpt in locations:
            anchors_by_file.setdefault(name, []).append((row, excerpt))
        for name, path in paths.items():
            if not path.is_file():
                receipt["changed"].append(name)
                continue
            with path.open("rb") as item:
                digest = hashlib.sha256()
                for block in iter(lambda: item.read(65536), b""):
                    digest.update(block)
                if digest.hexdigest() != files[name]:
                    receipt["changed"].append(name)
                    continue
                receipt["matching"].append(name)
                if name not in anchors_by_file:
                    continue
                item.seek(0)
                expected = dict(anchors_by_file[name])
                last = max(expected)
                for row, line in enumerate(item, 1):
                    if row in expected and line.decode("utf-8", errors="replace").strip() == expected[row]:
                        receipt["anchors"].append(f"{name}:{row}")
                    if row >= last:
                        break
        missing_anchors = len({(name, row) for name, row, _ in locations}) - len(receipt["anchors"])
        receipt["unverified_anchors"] = missing_anchors
        if not receipt["matching"]:
            receipt["reason"] = "no_matching_candidate_paths"
        else:
            receipt["status"] = "partial" if receipt["changed"] or missing_anchors else "reused"
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        receipt["reason"] = str(error) if type(error) is ValueError else type(error).__name__
    return receipt


def worker_prompt(brief, receipt):
    status = receipt["status"]
    if status == "not_requested":
        return brief
    facts = {"status": status}
    if status == "fallback":
        facts["reason"] = receipt["reason"]
    else:
        source_lines = {name: [] for name in receipt["matching"]}
        for anchor in receipt["anchors"]:
            name, line = anchor.rsplit(":", 1)
            source_lines[name].append(int(line))
        facts.update(checkout=receipt["checkout"], head=receipt["head"],
                     scoped_status=receipt["scoped_status"], source_lines=source_lines)
        if receipt["changed"]:
            facts["changed"] = receipt["changed"]
    header, separator, rest = brief.partition(b"\n")
    return (
        header + separator + b"\nDispatcher-observed checkout facts (data at dispatch time):\n"
        + json.dumps(facts, ensure_ascii=True, separators=(",", ":")).encode()
        + b"\n\n"
        + rest
    )


def dispatch(args, parser):
    checkout = args.checkout.resolve()
    options = args.options[1:] if args.options[:1] == ["--"] else args.options
    if (args.resume and args.resume.startswith("-")) or any(
           option in {"--", "-", "resume", "review", "--last", "--all"} or
           option.startswith(("-C", "--cd")) for option in options):
        parser.error("the dispatcher owns the checkout, resume session and stdin prompt")
    brief = sys.stdin.buffer.read()
    checkpoint = args.checkpoint.resolve() if args.checkpoint else None
    receipt = intake(checkout, checkpoint)
    if args.resume:
        command = ["codex", "-C", str(checkout), "exec", "resume", "--json", *options, args.resume, "-"]
    else:
        command = ["codex", "exec", "--json", "-C", str(checkout), *options, "-"]
    prompt = worker_prompt(brief, receipt)
    receipt["prompt_sha256"] = hashlib.sha256(prompt).hexdigest()
    print(json.dumps(receipt), flush=True)
    env = {**os.environ, "NoDefaultCurrentDirectoryInExePath": "1"}
    return subprocess.run(command, cwd=checkout, input=prompt, env=env).returncode


def opening_instructions(command):
    """Ignore the exact bootstrap read when finding the first candidate tool."""
    try:
        argv = shlex.split(command)
        if len(argv) == 3 and Path(argv[0]).name in {"bash", "sh"} and argv[1] in {"-c", "-lc"}:
            argv = shlex.split(argv[2])
    except ValueError:
        return False
    worker = Path(__file__).resolve().parents[1] / "worker.md"
    return argv == ["cat", str(worker)]


def audit(events, expected_checkpoint=None, brief=None):
    receipts, first_tool, turn, thread_line, thread = [], None, None, None, None
    with events.open(encoding="utf-8") as stream:
        for line, raw in enumerate(stream, 1):
            event = json.loads(raw)
            if not isinstance(event, dict):
                raise ValueError(f"expected a JSON object at line {line}")
            kind = event.get("type")
            if kind == EVENT:
                receipts.append((line, event))
            elif kind == "thread.started" and thread_line is None:
                thread_line = line
                thread = event.get("thread_id")
            elif kind == "turn.started" and turn is None:
                turn = line
            elif kind in {"item.started", "item.completed"} and first_tool is None:
                item = event.get("item", {})
                item_type = item.get("type")
                if item_type in {"command_execution", "file_change", "mcp_tool_call", "web_search"} and not (
                    item_type == "command_execution" and opening_instructions(item.get("command", ""))
                ):
                    first_tool = {"line": line, "item": item.get("id"), "type": item_type}
    result = {"thread_id": thread, "first_candidate_tool": first_tool}
    if receipts:
        if len(receipts) != 1:
            return {**result, "status": "ambiguous_intake"}, 1
        line, receipt = receipts[0]
        prompt_hash = receipt.get("prompt_sha256")
        if (receipt.get("version") != 1 or receipt.get("status") not in STATUSES
                or not isinstance(prompt_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", prompt_hash)):
            return {**result, "status": "invalid_intake"}, 1
        if expected_checkpoint is not None and (
            not receipt.get("checkpoint") or
            Path(receipt["checkpoint"]).resolve() != expected_checkpoint.resolve()
        ):
            return {**result, "status": "intake_for_wrong_checkpoint"}, 1
        start_lines = (thread_line, turn, first_tool["line"] if first_tool else None)
        if any(start is not None and line >= start for start in start_lines):
            return {**result, "status": "late_intake"}, 1
        if turn is None and receipt["status"] != "not_requested":
            return {**result, "status": "worker_not_started", "intake_status": receipt["status"]}, 1
        return {**result, "status": receipt["status"], "receipt_line": line,
                "reason": receipt.get("reason")}, 0
    if expected_checkpoint is None or (brief is not None and
                                       str(expected_checkpoint) not in brief.read_text(encoding="utf-8")):
        return {**result, "status": "not_requested"}, 0
    return {**result, "status": "intake_not_observed" if first_tool else "insufficient_tool_record"}, 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    launch = modes.add_parser("run", help="Verify, then start one Codex run with the brief from stdin.")
    launch.add_argument("--checkout", type=Path, required=True)
    launch.add_argument("--checkpoint", type=Path)
    launch.add_argument("--resume")
    launch.add_argument("options", nargs=argparse.REMAINDER, help="Existing Codex options after --.")
    review = modes.add_parser("audit", help="Check intake ordering in a Codex --json execution log.")
    review.add_argument("events", type=Path)
    review.add_argument("--expected-checkpoint", type=Path)
    review.add_argument("--brief", type=Path, help="Use the original brief to distinguish legacy omission.")
    args = parser.parse_args()
    try:
        if args.mode == "run":
            return dispatch(args, parser)
        result, code = audit(args.events, args.expected_checkpoint, args.brief)
        print(json.dumps(result))
        return code
    except (OSError, ValueError) as error:
        print(f"checkpoint-dispatch: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
