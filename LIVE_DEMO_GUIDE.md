# Live final showcase guide
## Before class
Connect to Clemson campus network or VPN and verify RCD model access. The November 30 live smoke test passed over VPN; rerun `backend/.venv/Scripts/python scripts/live_ai_smoke.py` before presenting. Restart the backend after changing its key or network connection. Run `start.bat`, open http://localhost:5173, and check the example and export. Keep the launcher open. Have `sample_data/drawings/residential-example.pdf` ready.

## 2–3 minute workflow
- Explain that counting, measuring and organizing drawings takes time and needs review.
- Create a project, upload the sample and select a page. Run Analyze with AI after confirming access; show the actual result and its Needs Review status.
- Show calibrated manual measurement and an edit to quantity or price. Open Estimate and export Excel.
- Explain that AI suggestions need human verification, physical quantities require measured scale, and prices are illustrative.
- The product report says five prototype participants requested manual scale control, easier unit switching, a flagged-items queue and saved prices, and reported omissions on dense plans. Show the current manual calibration, unit choices and Needs Review filter. The report does not establish when each feature was added, so do not claim a verified midterm-to-final chronology.

## Backup
If AI fails, say so. Open Explore Example Takeoff and explain that its 23 records are prevalidated synthetic example data, not a live AI result. Select interior doors to show linked locations, edit a quantity, and export. This demonstrates review but does not prove live AI connectivity.

The file `sample_data/expected_results/live-ai-result-2026-11-30.json` is a saved, previously generated AI response for the synthetic example. It is a backup, not a live request or a verified estimate. Candidate locations and quantities require review.
