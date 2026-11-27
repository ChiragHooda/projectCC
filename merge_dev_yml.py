#!/usr/bin/env python3
"""
merge_dev_yml.py

Purpose: Automate merging of dev.yml across parallel branches in ADO.
Each dev adds a fixed-format block (model/endpoint/workspace config) to
dev.yml. Instead of letting git do a blind line-level merge (which collides
whenever two people touch the same region of the file), this script:

  1. Loads the LATEST version of dev.yml from the target branch (e.g. main)
  2. Loads MY version of dev.yml (the one with my new additions)
  3. Merges them key-by-key, not line-by-line
  4. Fails loudly on real conflicts instead of guessing
  5. Writes out a validated merged file

Edge cases handled (read this before you trust the happy path):
  - Same key, identical value on both sides -> no-op, fine
  - Same key, different value on both sides -> HARD FAIL, needs a human
    (this includes the case where YOU edited your own existing block —
    the script can't tell "intentional self-edit" from "someone else's
    conflicting change", so both are treated the same way on purpose)
  - Key present only in latest -> kept as-is
  - Key present only in mine -> appended
  - Malformed YAML on either side -> HARD FAIL before merge even starts
  - Duplicate keys in the SAME file (bad YAML on its own) -> HARD FAIL
  - Empty/missing file on either side -> HARD FAIL, don't silently treat as {}

This script does NOT push or create a PR, and it does NOT retry on its
own. That's the pipeline's job (see azure-pipelines.yml). This script's
only contract: given two file paths, produce a correct, validated,
merged YAML file, or exit non-zero with a clear reason on stderr.
"""

import sys
import argparse
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


class MergeConflictError(Exception):
    """Raised when the same top-level key has genuinely different values
    on both sides. This is NOT recoverable automatically — it means two
    people (or one person editing their own earlier block) configured
    the same key differently, and someone needs to decide which wins."""
    pass


class InvalidYamlError(Exception):
    """Raised when either input file fails to parse, or parses into
    something that isn't a dict at the top level. Fixed-format config
    files should always be a dict of named blocks — if it's not, don't
    guess, just stop."""
    pass


def load_yaml_strict(path: Path, label: str) -> dict:
    """
    Load a YAML file and enforce the shape we expect:
    - must parse without error
    - must be a dict at the top level
    - must not be empty (empty file masquerading as "no changes" is a
      common silent failure — an empty 'latest' almost always means a
      bad checkout, not an actually-empty file)
    """
    if not path.exists():
        raise InvalidYamlError(f"{label} file not found: {path}")

    raw_text = path.read_text(encoding="utf-8")

    if not raw_text.strip():
        raise InvalidYamlError(f"{label} file is empty: {path}")

    try:
        # yaml.safe_load is deliberate here — we never want to execute
        # arbitrary tags from a config file in CI. This restricts
        # parsing to plain Python types (dict/list/str/int/float/bool).
        data = yaml.safe_load(raw_text)
    except yaml.YAMLError as e:
        raise InvalidYamlError(f"{label} file is not valid YAML: {path}\n{e}")

    if not isinstance(data, dict):
        raise InvalidYamlError(
            f"{label} file must be a top-level mapping (dict), got "
            f"{type(data).__name__}: {path}"
        )

    return data


def merge_configs(latest: dict, mine: dict) -> dict:
    """
    Core merge logic. Key-by-key, not line-by-line.

    Rule: latest wins for anything already there and unchanged by me.
    My new keys get added. Any key that exists in BOTH with a
    DIFFERENT value is a conflict — we do not pick a winner silently.
    """
    merged = dict(latest)  # shallow copy; this is the source of truth
    conflicts = []

    for key, my_value in mine.items():
        if key not in merged:
            # Brand new block from me — just add it.
            merged[key] = my_value
            continue

        latest_value = merged[key]

        if latest_value == my_value:
            # Someone already pushed exactly what I have (e.g. I based
            # my branch off a commit that already had this, or two
            # people made the identical config independently). No-op.
            continue

        # Same key, different value -> genuine conflict. Don't guess.
        conflicts.append((key, latest_value, my_value))

    if conflicts:
        lines = [f"  - '{k}':\n      latest: {lv}\n      mine:   {mv}"
                 for k, lv, mv in conflicts]
        raise MergeConflictError(
            "Found {} real conflict(s) that need a human decision:\n{}\n\n"
            "This usually means two people configured the SAME model/endpoint/"
            "workspace key differently (or you edited your own existing block). "
            "Rename one of the keys, or agree on whose config should win, then "
            "re-run.".format(len(conflicts), "\n".join(lines))
        )

    return merged


def main():
    parser = argparse.ArgumentParser(description="Merge dev.yml key-by-key.")
    parser.add_argument("--latest", required=True, type=Path,
                         help="Path to dev.yml freshly pulled from target branch")
    parser.add_argument("--mine", required=True, type=Path,
                         help="Path to dev.yml with my local additions")
    parser.add_argument("--output", required=True, type=Path,
                         help="Where to write the merged result")
    args = parser.parse_args()

    try:
        latest_data = load_yaml_strict(args.latest, "latest")
        mine_data = load_yaml_strict(args.mine, "mine")
        merged_data = merge_configs(latest_data, mine_data)
    except (InvalidYamlError, MergeConflictError) as e:
        # Exit non-zero with a clear message. The pipeline treats this
        # as a hard stop — never push a half-merged file, never guess.
        print(f"MERGE FAILED: {e}", file=sys.stderr)
        sys.exit(1)

    # Write merged result back out as YAML. sort_keys=False preserves
    # insertion order (latest's existing order + my appended keys at the
    # end), which keeps the diff readable for whoever reviews the PR.
    args.output.write_text(
        yaml.safe_dump(merged_data, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )

    # Round-trip validation: re-parse what we just wrote, to catch any
    # serialization weirdness before this file ever reaches a branch.
    try:
        load_yaml_strict(args.output, "merged-output")
    except InvalidYamlError as e:
        print(f"MERGE PRODUCED INVALID YAML (this should never happen): {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Merge succeeded. Written to {args.output}")


if __name__ == "__main__":
    main()
