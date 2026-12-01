# Tiger Construction — Classroom Demonstration

## Before presenting

Run `start.bat`, verify the app at http://localhost:5173, and close unrelated browser tabs. Open Settings and reset the example if earlier edits should be cleared. Make sure Excel is available if you want to open the downloaded workbook. The presentation is complete without a live API request.

## 3–5 minute script

### 0:00 — The problem

“A construction material takeoff starts with a drawing. An estimator must inspect it, count components, measure lengths and areas, then organize those quantities into a priced list. Repeating those steps takes time, and it is easy to miss a component or lose the connection between a number and its source.”

### 0:30 — The solution

Show the dashboard.

“Tiger Construction brings the drawing, takeoff and estimate into one reviewable workflow. AI can suggest recognizable elements. Calibrated measurement tools provide transparent quantities. The estimator stays in control of verification and pricing.”

Click **Explore Example Takeoff**.

“This is a synthetic residential example with three bedrooms and two bathrooms. These are prevalidated demo records generated from the same geometry as this PDF. They were not produced by a live AI request. This entire example works offline.”

### 1:00 — Trace the quantities

Point to the sheet thumbnail, overlay legend and calibrated scale indicator.

“The colors identify categories. Blue marks walls, green marks doors, cyan marks windows and purple marks room areas. Coordinates remain attached to the PDF as I zoom and pan.”

Use Zoom In, then Fit to Screen. Select **Interior doors · 6 locations** in the takeoff panel.

“Selecting this row highlights its six source locations. Clicking a drawing highlight selects its corresponding record and opens the same details. This lets someone inspect exactly where a quantity came from.”

Click an exterior wall highlight, then reselect the interior door record. Show its source and review status.

### 1:50 — Edit and price

Open **Takeoff table**. Find **Interior doors · 6 locations**. Change its quantity from **6 to 7**, then press Enter or click outside the cell. Change unit price from **185 to 200**.

“If I review a drawing and find another door, I can correct the quantity immediately. Quantity times adjusted waste times unit price gives the line cost. These prices are illustrative demo pricing, not a live supplier quote.”

Open **Estimate**. Show the material subtotal, category breakdown, contingency and grand total.

“The totals update from the saved records. This is a material estimate; labor, equipment, overhead and permits are excluded.”

### 2:40 — Human review

Open **Takeoff**, filter status to **Needs Review**, select a window or drywall record.

“Flags make uncertainty visible. Drywall depends on a source wall and visible height, finished-side and opening-deduction assumptions. A basic stud estimate is also explicitly limited. AI candidates always need review; model confidence is a heuristic.”

Change the selected record to **Approved**. Clear filters if needed.

### 3:20 — Export

Click **Export Excel**. Open the downloaded workbook if available.

“The export contains the current edited values, a project summary, the material takeoff, outstanding review flags and calculation assumptions. The seven-door correction is preserved. The estimate can move into an existing estimating workflow.”

### Optional — Live upload and analysis

Only do this after separately confirming a valid API key and reliable connection. A 401 means the configured credential must be replaced; do not depend on it during the presentation.

Create a new project, upload `sample_data/drawings/residential-example.pdf`, then select **Analyze with AI**.

“This is a real Clemson-hosted Qwen vision request for this selected page. Candidate findings arrive as validated structured data. AI does not invent scale or physical dimensions. Calibrated manual traces are used for physical measurements, and every candidate still needs a person to verify it.”

If the API fails: “The drawing is preserved. We can use the manual tools and continue the review.” Return to the example.

### Closing

“Tiger Construction makes the initial takeoff faster to organize and easier to inspect: visible sources, human verification, editable quantities and an exportable estimate. Future expansion could cover more drawing types and richer assemblies, while keeping review and measurement traceability central.”

## Backup demonstration — under two minutes

1. Open **Explore Example Takeoff**. “These are 23 deterministic demo records linked to a synthetic residential drawing.”
2. Select the interior door record; show its markers. Click a wall highlight to demonstrate the reverse selection.
3. Reselect the interior doors, change **Detail quantity** from **6 to 7**, blur the field, then show the updated material subtotal.
4. Point to a **Needs Review** record. “Flags identify assumptions and uncertainty; the estimator approves the result.”
5. Click **Export Excel**. “Current quantities and prices export with review flags and assumptions.”
6. Close: “A connected workflow from drawing to reviewed material estimate, fully demonstrable offline.”
