# Implementation status

## Completed implementation

- Local React/TypeScript/Vite/Tailwind/Lucide frontend and Python/FastAPI backend, persistent SQLite and project-scoped drawing storage.
- Dashboard, project library/creation/rename/deletion, workspace, takeoff, estimate and settings.
- Synthetic vector residential PDF with 23 takeoff records from shared geometry; six interior doors, one entry, six windows, walls, room flooring, linked gross drywall and basic stud estimate.
- Linked drawing/list selection, overlays, zoom, pan, fit, label/highlight/review toggles, source PDF, candidate relocation, manual counts/length/area tools.
- Quantity, price, waste, notes and review edits; dependent assembly assumptions; deterministic totals; contingency; current-value XLSX and CSV exports.
- Multi-page PDF upload/validation, cached actual-page rendering, calibration using aspect-correct page coordinates, measurement recalculation and human quantity override preservation.
- Clemson-only Qwen vision request using the existing OpenAI SDK, Chat Completions and JSON Schema output; Pydantic validation before inserts, original findings retained, all AI candidates require review, safe failures and asynchronous job polling/restart recovery.
- Windows startup launcher and logs, quick start, README, 3–5 minute and under-two-minute demo scripts.

## Verified so far

- Python backend import and compile checks pass.
- **30 backend tests pass**, covering project lifecycle, source fixture values, PDF validation/multi-page rendering, geometry, calibration, unit conversion, editing, waste/currency arithmetic, dependent assemblies, export reopening/current values/review flags, formula injection protection, missing key, malformed AI output, timeouts and safe API failures.
- TypeScript checks and production build pass.
- Windows startup dependency/build check and actual hidden service launch pass. Shutdown was verified to stop both services, including the Windows Python redirector child; restart succeeds.
- Dashboard and workspace visually inspected in the browser; actual PDF rendering and linked door markers observed.

## Browser verification

- **3 Chrome workflow tests pass**, including an example run with non-local browser requests blocked: dashboard, actual drawing, 23 records, linked row/geometry selection, zoom/pan, quantity/price edits, review approval, persistence after reload, current estimate totals and XLSX download.
- Uploaded a real sample PDF through the UI, calibrated two selected points, saved a 40-foot manual measurement, traced and saved a room polygon, and confirmed a safe AI error preserves the drawing.
- Mobile dashboard and navigation pass at 390 px with no page overflow. Dashboard and workspace screenshots were visually inspected.
- Reopened the browser-downloaded XLSX in openpyxl: 4 sheets present; the edited interior-door row contains quantity **7**, unit price **200**, extended cost **1400**.
- Example reset and browser-created test project records removed after testing.

## Live AI result — November 11, 2026

**PASSED.** Endpoint `https://llm.rcd.clemson.edu/v1`, exclusively model `qwen3.8-27b-fp8`, credential `RCD_LLM_API_KEY` in Git-ignored `backend/.env`. The supplied credential authenticated successfully. The requested greeting generated a short API-working confirmation. A real sample-image analysis returned 30 Pydantic-validated candidates.

A separate live application endpoint test used temporary isolated storage: PDF upload, real background Qwen analysis, 28 validated candidates persisted with Needs Review status and original findings, quantity/price edits, and current-value Excel export reopened successfully. Production project records were untouched; temporary verification storage was removed.

The endpoint/model are fixed; inherited OpenAI settings cannot redirect requests, and there is no other provider/model fallback. Six additional regression cases verify actual SDK routing isolation and rejection of malformed, empty or truncated chat output. All 30 backend tests, TypeScript and production build pass. Browser checks above describe the previously verified interface baseline; the interface design was preserved and only provider/configuration wording changed in this integration.

The key was checked absent from source, tests, docs and frontend build assets. No dependency changes were needed. Campus/VPN connectivity succeeded from this computer during testing; Clemson requires campus network or VPN access when off campus.

## Remaining work

No additional credential setup is needed on this computer. Keep Clemson campus/VPN connectivity available for live analysis. Use `start.bat` to launch, or rerun `backend/.venv/Scripts/python scripts/live_ai_smoke.py` to retest the greeting and synthetic drawing without changing project records.

## Known limitations

- This is a trusted local material estimating prototype, not a complete commercial takeoff system. No auth/multi-user, CAD/DWG, cloud deployment, undo/redo or PDF report.
- AI geometry is approximate; physical AI quantities remain zero pending manual calibrated tracing. Counts and coverage still require human verification.
- Source PDF is rasterized with PyMuPDF for display rather than PDF.js; high zoom may show preview pixels. Original PDF remains accessible.
- The example is explicitly prevalidated synthetic data with illustrative prices. Walls/areas are gross centerline quantities. Basic framing excludes corners, openings and intersections; no labor/equipment/overhead/permit costs are implied.
- Location correction translates geometry. Individual vertices can be replaced by deleting/retracing a measured item; vertex handles are not implemented.
- Reanalysis appends candidates after confirmation, preserving earlier records and edits. It does not automatically deduplicate.
- Deleted project drawing files remain on disk for recoverability. Single-process background jobs are marked interrupted after a restart and can be retried.
- First dependency installation needs internet. Offline use requires an initial successful setup.
- The installed Starlette test client emits an httpx deprecation warning; tests pass.
