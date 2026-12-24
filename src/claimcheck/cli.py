"""CLI entrypoint for claimcheck."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .verifier import format_report, verify_url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="claimcheck",
        description="Verify an AI agent's 'done/fixed' claim against live browser runtime evidence.",
    )
    parser.add_argument("url", help="Target URL to verify (e.g. http://localhost:3000).")
    parser.add_argument("--claim", default="Page works cleanly on desktop and mobile", help="The agent's claim to verify.")
    parser.add_argument("--expect-text", action="append", default=[], help="Text that must appear on the rendered page.")
    parser.add_argument("--expect-selector", action="append", default=[], help="CSS selector that must exist on the page.")
    parser.add_argument("--screenshots-dir", help="Optional directory to save desktop & mobile screenshots.")
    parser.add_argument("--http-only", action="store_true", help="Skip Playwright and run lightweight HTTP checks only.")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    report = verify_url(
        url=args.url,
        claim=args.claim,
        expect_text=args.expect_text,
        expect_selector=args.expect_selector,
        screenshots_dir=Path(args.screenshots_dir) if args.screenshots_dir else None,
        prefer_playwright=not args.http_only,
    )

    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_report(report))

    return 0 if report.passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
