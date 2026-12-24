# claimcheck

**English** | [Türkçe](README.tr.md)

**An independent runtime referee that verifies AI coding agents' "done / fixed" claims with real browser evidence.**

AI coding agents frequently say *"Fixed the mobile overflow and added the checkout button!"*—while the button is off-screen at 375px or an uncaught `TypeError` broke the page.

`claimcheck` does not ask another LLM to guess from the diff. It actually opens the live app in headless Chromium (desktop `1280x800` + mobile `375x812`), checks horizontal overflow, console/page errors, failed network requests, and expected UI elements, and returns a crisp **PASS / FAIL** verdict with optional screenshots.

## Quick Start

```bash
pip install -e ".[browser]"
playwright install chromium

claimcheck http://localhost:3000 \
  --claim "Fixed mobile header and added Pricing CTA" \
  --expect-text "Pricing" \
  --expect-selector "a.cta" \
  --screenshots-dir ./evidence
```

Exits with code `0` on `PASS` and `2` on `FAIL`—ready for Claude Code hooks and CI gates.

## License

MIT
