#!/usr/bin/env python3
"""Import a help-safe app projection; optionally record a reviewed baseline."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from validate_app_evidence import EVIDENCE, ACKNOWLEDGEMENTS, validate_projection


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--acknowledge-current",
        action="store_true",
        help="Record current hashes after a human has reviewed the projection-to-atom mappings.",
    )
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error(f"source does not exist: {args.source}")
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.source, EVIDENCE)
    _projection, facts = validate_projection()
    if args.acknowledge_current:
        payload = {
            "schema_version": 1,
            "facts": {
                key: {"reviewed_hash": value[0], "atoms": value[1]}
                for key, value in sorted(facts.items())
            },
        }
        ACKNOWLEDGEMENTS.write_text(
            json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    print(f"Imported {len(facts)} app facts")


if __name__ == "__main__":
    main()
