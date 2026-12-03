# Tiger Construction — AI Takeoff & Estimating

A locally running React/TypeScript + FastAPI application for reviewing residential construction material takeoffs. It combines selectable drawing geometry, calibrated manual measurements, editable material prices, review states and real Excel/CSV exports.

**Start:** double-click `start.bat`, open [localhost:5173](http://localhost:5173), and choose **Explore Example Takeoff**. See [QUICK_START.md](QUICK_START.md) and [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

## Included

- Dashboard, project creation/library, PDF upload, page navigation, drawing workspace, takeoff table, estimate and settings.
- A programmatically generated 3-bedroom/2-bath vector PDF and **23 prevalidated example records**, from the same source geometry. No live AI claim. Every record has source geometry; drywall and framing retain their parent wall.
- Zoom/pan, bidirectional selection, category highlights/legend, labels, review flag toggle, candidate relocation, manual count markers, length and polygon tools.
- Aspect-correct calibration in original PDF coordinates, feet/inches/meters conversion, dependent quantity recalculation and review flags.
- SQLite persistence, quantity/price/waste edits, category/status/search filters, sorting, review approval/rejection and deterministic material cost calculations.
- A Clemson-hosted Qwen Chat Completions vision integration with JSON Schema output and Pydantic validation, asynchronous local jobs, status polling, original findings retained, restart recovery and safe errors.
- A four-sheet XLSX workbook: Project Summary, Material Takeoff, Review Flags, Assumptions. CSV export includes current values. Both protect against spreadsheet formula injection.

## Data and calculation contracts

Geometry is normalized to the entire page; measurement multiplies normalized x and y by the original page width and height before Euclidean or shoelace arithmetic. Calibration is stored as feet per PDF point. Area uses scale squared. Editing a measured quantity explicitly detaches its measurement and preserves the human override. Recalibration updates traced items and their dependent assemblies, marks them Needs Review, and leaves explicit overrides alone.

Extended material cost is base quantity × (1 + waste % / 100) × unit price. Currency uses decimal half-up rounding per line. Rejected items are omitted from material subtotals but retained in exports with their status. Contingency is separate and editable. No tax, labor, equipment, overhead or permits are silently applied.

AI geometry is approximate candidate geometry. AI wall/room areas and lengths are **never** used as calibrated physical quantities. Printed dimensions can supply calculated quantities. Missing measurements require review. Confidence is an uncalibrated heuristic. All AI candidates start Needs Review. No API failure substitutes example results into uploaded drawings.

The example uses gross wall centerlines and gross room rectangles; opening deductions are not implied. Drywall uses entered height/sides/deductions. The basic stud formula excludes corners, openings and intersections. Prices are **Illustrative Demo Pricing — Not a Live Supplier Quote**.

## Stack and storage

React 19, TypeScript, Vite, Tailwind CSS, Lucide icons; Python 3.11+, FastAPI, Pydantic, SQLite, PyMuPDF, Pillow, OpenAI Python SDK and openpyxl. PyMuPDF page rendering is used instead of a second PDF.js renderer, keeping the image and normalized overlays on one consistent coordinate system.

`backend/data` is the default persistent local store (`TIGER_DATA_DIR` can override it). Generated uploads use random names inside their project directories. CORS/mutation origins are restricted to local application ports. Servers bind only to loopback. This is a trusted local prototype without multi-user authentication.

## Validation

```powershell
cd backend
.venv/Scripts/python -m pytest -q
cd ../frontend
pnpm typecheck
pnpm build
pnpm test:e2e
```

The browser suite expects the backend on 8000 and frontend on 5173, uses installed Chrome, creates its own test projects and resets example changes. Run on development/demo data. To run only startup checks: `start.bat -CheckOnly -NoBrowser`. An opt-in live AI check is `backend/.venv/Scripts/python scripts/live_ai_smoke.py`; it sends only the generated synthetic sample page and stores results in ignored `test-results`.

AI uses the existing OpenAI Python SDK pointed exclusively at `https://llm.rcd.clemson.edu/v1`, model `qwen3.8-27b-fp8`, and `RCD_LLM_API_KEY` in `backend/.env`. No public OpenAI or alternate-provider fallback exists. Campus network or Clemson VPN access is required. See the [Clemson Local Model API documentation](https://docs.rcd.clemson.edu/llm/usage/api/).

See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for verified results and current limitations. Regenerate the sample PDF and fixture with `backend/.venv/Scripts/python scripts/generate_example.py` (this explicitly resets the example project).

## Showcase preparation

The [public Product Showcase Website](https://tshurtz-ops.github.io/takeoff-estimation-model/) and its [source](showcase/index.html), [live demo guide](LIVE_DEMO_GUIDE.md), [recording script](PRODUCT_DEMO_SCRIPT.md), [test results](FINAL_TEST_RESULTS.md), and [rubric checklist](FINAL_SHOWCASE_CHECKLIST.md) are included. Watch the [final demonstration on YouTube](https://www.youtube.com/watch?v=sAJUUowTfFw). The supplied product report describes feedback from five prototype participants; original test data and the timing of individual changes were not provided.

The optional `backend/.venv/Scripts/python scripts/showcase_live_check.py` runs a real upload-to-export test using the synthetic plan and temporary local storage. It requires Clemson network or VPN access and a configured key. The saved `sample_data/expected_results/live-ai-result-2026-11-30.json` is a previously generated response, not a live result or verified estimate.

## Midterm improvements

The supplied product report describes participant feedback and requests for manual scale control and clearer review. The application now includes calibration and review controls. A dated midterm baseline was not supplied, so the timing and extent of improvements cannot be independently verified.

## Automatic unit costs

AI-identified materials receive preliminary, editable reference prices after analysis. Check the pricing status and rate basis, resolve items marked Pricing Required, and verify supplier quotations before bidding. See [Clemson material cost references](PRICING.md).

The fictional Willow Creek drawing used in the recording script is included in the submission package. The answer key is separate from the upload.

## Drawing-based quantity calculations

Analyze a sheet to read openings, finishes and structural materials in three Clemson requests. Related sheet text from the same PDF supplies schedule context. Open a finding to inspect its room, evidence, formula and measured inputs. Edit one key=value per line. Lengths default to feet except stud spacing, which requires an explicit unit such as 16 in. Waste applies to the net quantity before material pricing. Unsupported specifications and incomplete measurements need review. Open the room and consolidated breakdown in Takeoff or Estimate. Excel includes both breakdowns and editable line cost and summary formulas.

Model coverage varies. Check openings by tag, compare room areas with the plan, and check wall runs and opening deductions before approving the estimate. Consolidation uses matching material labels and units. Different model labels may require manual reconciliation.

[GitHub repository](https://github.com/tshurtz-ops/takeoff-estimation-model)
