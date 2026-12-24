---
name: claimcheck
description: Verify that a claimed UI or bug fix actually works in headless Chromium (desktop + 375px mobile) with zero console errors or overflow.
---

Before declaring a web UI task complete, run:
`claimcheck <url> --claim "<what you fixed>" --expect-text "<visible text>"`
If `claimcheck` exits with code 2 (`FAIL`), fix every reported failure and re-run until `PASS`.
