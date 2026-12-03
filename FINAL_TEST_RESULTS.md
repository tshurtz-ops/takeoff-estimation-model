# Final test results
Run November 30, 2026 in the existing working environment.

- Backend pytest: PASS, 30 tests; one Starlette/httpx deprecation warning. Includes PDF validation, geometry, calculations, export and mocked AI errors.
- Frontend pnpm typecheck: PASS.
- Frontend pnpm build: PASS.
- Live AI greeting: PASS after connecting to Clemson VPN on November 30. The model returned a confirmation. The first successful response could not print in the Windows console due to its encoding; a UTF-8 retry passed, and the test script now configures UTF-8 output.
- Live AI analysis of the synthetic drawing: PASS on November 30; 27 schema-validated candidates. The saved response is `sample_data/expected_results/live-ai-result-2026-11-30.json`. No production records modified.
- Isolated application integration: PASS on November 30 using `scripts/showcase_live_check.py`: synthetic PDF upload, real AI analysis (22 candidates in this separate run), all candidates Needs Review, unit-price edit, and current Excel export reopened and checked. Temporary storage was used. Candidate counts varied between runs.
- GitHub: no remote configured; gh auth status reports not signed in. No public URL verified.
- Browser: application dashboard and example workspace opened on November 30; drawing, example records and review controls were visible. Full current browser workflow, accessibility, responsive layout, video playback, clean install and final ZIP launch remain untested in this review. Invalid upload coverage is included in the backend suite. IMPLEMENTATION_STATUS.md contains dated earlier browser results, not current passes.
- Aggregate count comparison: the sample fixture has six interior doors plus one exterior entry and six windows. The live response contained seven door candidates and six window candidates. This limited comparison does not verify individual candidate locations, completeness, other quantities or accuracy on other plans. AI warnings identified approximate geometry and possible missed or double-counted openings.

## Verification on December 1, 2026
- Fresh clone: Windows launcher installed dependencies and completed its frontend production build. Backend tests: 30 passed (with deprecation/cache warnings).
- Live isolated application API check: synthetic PDF upload, real Clemson AI analysis (38 candidates), all candidates marked Needs Review, price edit, and Excel export reopened and checked. Candidate counts vary; this does not establish takeoff accuracy.
- Showcase screenshots were captured from the running application using the prevalidated synthetic example. GitHub Pages activation requires repository administrator access; video, team information, and a dated midterm comparison remain outstanding.

## Automated material quantities
Live Clemson analysis and PDF evidence extraction on the Willow Creek drawing produced 4 doors, 5 windows, 288 SF of carpet, 144 SF of porcelain tile, 432 SF of luxury vinyl, 954 SF net drywall and 48 nominal studs in one verified run. The integration check changed a room to 120 SF, applied 10% waste at $4/SF, verified the $528 line cost after saving, and exported the workbook. Other runs had less complete coverage. Check each run against the answer key. The residential example also returned an incomplete provider response during testing.

The Chrome rehearsal project returned gross drywall of 1,080 SF. Entering the three 3 × 7 ft door openings (63 SF per face) gave 954 SF net and $429.30 in the saved estimate. Chrome opened the carpet calculation and exported the six-sheet workbook. Fifty backend tests and three browser regression tests passed.
