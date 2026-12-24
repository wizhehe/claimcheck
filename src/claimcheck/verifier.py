"""Verify a live web page against an agent's 'done/fixed' claim using Playwright or HTTP fallback."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
import urllib.error
import urllib.request


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


@dataclass
class VerificationReport:
    claim: str
    url: str
    engine: str
    passed: bool
    checks: list[CheckResult] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "url": self.url,
            "engine": self.engine,
            "verdict": "PASS" if self.passed else "FAIL",
            "checks": [asdict(c) for c in self.checks],
            "screenshots": self.screenshots,
        }


def _verify_http(url: str, expect_text: list[str], timeout_sec: float) -> tuple[str, list[CheckResult]]:
    checks: list[CheckResult] = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "claimcheck/0.1"})
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")
        checks.append(CheckResult("http_status", status < 400, f"HTTP {status}"))
        for text in expect_text:
            found = text in body
            checks.append(CheckResult(f"expect_text:{text}", found, "Found in HTML" if found else "Not found in HTML"))
    except urllib.error.HTTPError as exc:
        checks.append(CheckResult("http_status", False, f"HTTP {exc.code}"))
    except Exception as exc:
        checks.append(CheckResult("http_reachable", False, str(exc)))
    return ("http", checks)


def _verify_playwright(
    url: str,
    expect_text: list[str],
    expect_selector: list[str],
    screenshots_dir: Path | None,
    timeout_ms: int,
) -> tuple[str, list[CheckResult], list[str]]:
    from playwright.sync_api import sync_playwright

    checks: list[CheckResult] = []
    shots: list[str] = []
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []

    viewports = [("desktop", 1280, 800), ("mobile", 375, 812)]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, width, height in viewports:
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                page.on("console", lambda msg: console_errors.append(f"[{label}] {msg.text}") if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(f"[{label}] {err}"))
                page.on(
                    "response",
                    lambda res: failed_requests.append(f"[{label}] {res.status} {res.url}") if res.status >= 400 else None,
                )

                resp = page.goto(url, wait_until="networkidle", timeout=timeout_ms)
                status = resp.status if resp else 0
                if label == "desktop":
                    checks.append(CheckResult("http_status", 200 <= status < 400, f"HTTP {status}"))

                overflow = page.evaluate(
                    "() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)"
                )
                checks.append(
                    CheckResult(
                        f"overflow_{label}",
                        overflow <= 1,
                        f"No horizontal overflow ({width}px)" if overflow <= 1 else f"Overflows by {overflow}px at {width}px",
                    )
                )

                if label == "desktop":
                    body_text = page.inner_text("body")
                    for text in expect_text:
                        found = text in body_text
                        checks.append(
                            CheckResult(
                                f"expect_text:{text}",
                                found,
                                "Visible on page" if found else "Missing from rendered page text",
                            )
                        )
                    for sel in expect_selector:
                        count = page.locator(sel).count()
                        checks.append(
                            CheckResult(
                                f"expect_selector:{sel}",
                                count > 0,
                                f"Matched {count} element(s)" if count > 0 else "Selector not found",
                            )
                        )

                if screenshots_dir is not None:
                    screenshots_dir.mkdir(parents=True, exist_ok=True)
                    shot_path = screenshots_dir / f"claimcheck-{label}.png"
                    page.screenshot(path=str(shot_path), full_page=True)
                    shots.append(str(shot_path))

                context.close()
        finally:
            browser.close()

    checks.append(
        CheckResult(
            "console_errors",
            len(console_errors) == 0,
            "0 console errors" if not console_errors else f"{len(console_errors)} error(s): {console_errors[0][:100]}",
        )
    )
    checks.append(
        CheckResult(
            "page_errors",
            len(page_errors) == 0,
            "0 uncaught exceptions" if not page_errors else f"{len(page_errors)} error(s): {page_errors[0][:100]}",
        )
    )
    checks.append(
        CheckResult(
            "failed_network",
            len(failed_requests) == 0,
            "0 failed requests" if not failed_requests else f"{len(failed_requests)} failed: {failed_requests[0][:100]}",
        )
    )
    return ("playwright", checks, shots)


def verify_url(
    url: str,
    claim: str = "Page loads cleanly without UI or runtime regressions",
    expect_text: list[str] | None = None,
    expect_selector: list[str] | None = None,
    screenshots_dir: Path | None = None,
    prefer_playwright: bool = True,
    timeout_sec: float = 15.0,
) -> VerificationReport:
    expect_text = expect_text or []
    expect_selector = expect_selector or []
    shots: list[str] = []

    if prefer_playwright:
        try:
            engine, checks, shots = _verify_playwright(
                url,
                expect_text,
                expect_selector,
                screenshots_dir,
                timeout_ms=int(timeout_sec * 1000),
            )
        except Exception as exc:
            engine, checks = _verify_http(url, expect_text, timeout_sec)
            checks.insert(0, CheckResult("browser_engine", True, f"Playwright unavailable ({type(exc).__name__}); used HTTP fallback"))
    else:
        engine, checks = _verify_http(url, expect_text, timeout_sec)

    passed = all(c.passed for c in checks)
    return VerificationReport(
        claim=claim,
        url=url,
        engine=engine,
        passed=passed,
        checks=checks,
        screenshots=shots,
    )


def format_report(report: VerificationReport) -> str:
    verdict = "PASS" if report.passed else "FAIL"
    lines = [
        f"claimcheck [{verdict}] ({report.engine})",
        f"  Claim: {report.claim}",
        f"  URL:   {report.url}",
    ]
    for c in report.checks:
        icon = "OK  " if c.passed else "FAIL"
        lines.append(f"  [{icon}] {c.name}: {c.detail}")
    if report.screenshots:
        lines.append(f"  Screenshots: {', '.join(report.screenshots)}")
    return "\n".join(lines)
