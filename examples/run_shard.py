#!/usr/bin/env python3
"""Deterministic shard runner using only the Python standard library.

Splits ``range(total_items)`` across ``total_shards`` workers using a
deterministic round-robin partition and emits a JSON summary report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import socket
import sys
from pathlib import Path
from typing import Dict, List, Optional

RUN_LABEL_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def validate_inputs(total_items: int, shard_index: int, total_shards: int, run_label: str) -> None:
    """Validate CLI parameters strictly to prevent unexpected behavior."""
    if total_items < 1:
        raise ValueError(f"total_items must be >= 1, got {total_items}")
    if total_shards < 1:
        raise ValueError(f"total_shards must be >= 1, got {total_shards}")
    if not (0 <= shard_index < total_shards):
        raise ValueError(
            f"shard_index must satisfy 0 <= shard_index < {total_shards}, got {shard_index}"
        )
    if not RUN_LABEL_PATTERN.fullmatch(run_label):
        raise ValueError(
            "run_label must match ^[A-Za-z0-9._-]{1,64}$ (alphanumeric, '.', '_', '-')"
        )


def compute_shard(total_items: int, shard_index: int, total_shards: int) -> List[int]:
    """Return the deterministically assigned item indices for ``shard_index``."""
    return [item for item in range(total_items) if item % total_shards == shard_index]


def run_shard(
    total_items: int,
    shard_index: int,
    total_shards: int,
    run_label: str = "demo",
) -> Dict[str, object]:
    """Compute a shard partition and return a structured JSON-serializable summary."""
    validate_inputs(total_items, shard_index, total_shards, run_label)
    items = compute_shard(total_items, shard_index, total_shards)
    payload = ",".join(str(x) for x in items).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()

    return {
        "run_label": run_label,
        "shard_index": shard_index,
        "total_shards": total_shards,
        "total_items": total_items,
        "assigned_count": len(items),
        "assigned_items": items,
        "checksum_sum": sum(items),
        "items_sha256": digest,
        "runner_host": socket.gethostname(),
        "platform": platform.platform(),
        "python_version": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
    }


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deterministic parallel shard runner (stdlib only)."
    )
    parser.add_argument("--total-items", type=int, required=True, help="Total items (>= 1)")
    parser.add_argument("--shard-index", type=int, required=True, help="0-based shard index")
    parser.add_argument("--total-shards", type=int, required=True, help="Total shards (>= 1)")
    parser.add_argument(
        "--run-label",
        type=str,
        default="demo",
        help="Safe alphanumeric tag for this run",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write the JSON summary",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    summary = run_shard(
        total_items=args.total_items,
        shard_index=args.shard_index,
        total_shards=args.total_shards,
        run_label=args.run_label,
    )
    rendered = json.dumps(summary, indent=2, sort_keys=True)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
