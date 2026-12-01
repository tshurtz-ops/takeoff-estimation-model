# Live final showcase guide
## Before class
Connect to Clemson campus network or VPN and verify RCD model access. The latest live smoke test returned HTTP 403; resolve this and rerun `backend/.venv/Scripts/python scripts/live_ai_smoke.py`. Run `start.bat`, open http://localhost:5173, and check the example and export. Keep the launcher open. Have `sample_data/drawings/residential-example.pdf` ready.

## 2–3 minute workflow
- Explain that counting, measuring and organizing drawings takes time and needs review.
- Create a project, upload the sample and select a page. Run Analyze with AI after confirming access; show the actual result and its Needs Review status.
- Show calibrated manual measurement and an edit to quantity or price. Open Estimate and export Excel.
- Explain that AI suggestions need human verification, physical quantities require measured scale, and prices are illustrative.
- Describe only improvements supported by a dated midterm baseline.

## Backup
If AI fails, say so. Open Explore Example Takeoff and explain that its 23 records are prevalidated synthetic example data, not a live AI result. Select interior doors to show linked locations, edit a quantity, and export. This demonstrates review but does not prove live AI connectivity.
