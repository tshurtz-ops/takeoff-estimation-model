# Tiger Construction — Quick Start

## On this computer

Double-click **start.bat** in the project folder. Keep its terminal window open. Visit **http://localhost:5173**, then click **Explore Example Takeoff**. If localhost does not resolve, use **http://127.0.0.1:5173**.

Dependencies have been installed in `backend/.venv` and `frontend/node_modules`. The launcher checks them and builds the frontend when source files change. After initial setup, the example and manual tools need no internet connection. All fonts, scripts, icons and drawings are local.

The launcher starts hidden backend and frontend processes, reports startup errors, and writes logs to `logs`. Press Enter in the launcher to stop processes it started. Existing Tiger servers are reused. The frontend is on port **5173**; FastAPI is on **8000**.

## On another Windows computer

1. Install **Python 3.11+** from [python.org](https://www.python.org/downloads/windows/). Enable **Add Python to PATH**.
2. Install **Node.js 20.19+** from [nodejs.org](https://nodejs.org/). Use the LTS installer with npm included.
3. Copy this project, then double-click `start.bat`. First setup downloads Python and JavaScript packages and needs internet. pnpm is supported when installed; otherwise npm is used.
4. Open the app, verify the example, then test offline before the presentation.

If PowerShell blocks a direct `.ps1` invocation, use the provided batch launcher. It applies execution policy only to that launcher process.

## Configure real AI

The example never requires a key. For uploaded drawings:

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `RCD_LLM_API_KEY` to your Clemson RCD key. The endpoint is fixed to `https://llm.rcd.clemson.edu/v1` and the model is exclusively `qwen3.8-27b-fp8`. Connect to the Clemson campus network or Clemson VPN before analyzing drawings.
3. Stop and restart the backend. Values in `backend/.env` take precedence over process environment variables, so a new key entered there replaces an inherited stale credential.
4. Check **Settings**. “Configured” means a key is present; access and billing are checked when you run an analysis.

Never paste the key into the browser. The key stays on the backend. It is ignored by Git and is absent from exports. AI sends only the selected page image plus extracted text to Clemson RCD. Manual features remain usable if analysis fails.

## Upload, calibrate and measure

1. Choose **New Project**, enter a name, then **Upload PDF drawing**. PDF only, up to 30 MB and 100 pages. Encrypted PDFs are unsupported.
2. Select a page thumbnail. Its actual PDF content is rendered by PyMuPDF to a cached page preview; SVG annotations use the same page aspect ratio.
3. Choose **Calibrate scale** (toolbar icon), click two endpoints of a known dimension, enter its distance and feet/inches/meters, then save.
4. Choose **Measure length**, click two points, and save the material. For **Measure area**, click at least three corners and click **Finish**. Avoid repeating the first vertex.
5. Use **Place manual count** to add a located count, or **Add manual item** for a record without drawing geometry.
6. Select any record to edit quantity, unit price, waste, notes and review status. **Correct location** moves its candidate geometry without changing the geometry's shape.
7. Choose **Analyze with AI** for the selected uploaded page. Physical AI quantities remain zero until manually measured; all findings require review. Reanalysis appends candidates with a warning to prevent losing human edits.

## Manual development commands

```powershell
# Backend (from project root)
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.lock.txt
cd backend
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm dev
# Or npm install; npm run dev when pnpm is unavailable.
```

For a single-server offline fallback, build the frontend, restart FastAPI and open **http://127.0.0.1:8000**. FastAPI serves the built app and its APIs from the same origin.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Backend unavailable | Check `logs/backend.err.log`; verify port 8000 and run `start.bat` again. |
| Port already occupied | Stop the other app using that port or the old Tiger terminal. The launcher does not kill unrelated services. |
| AI 401/authentication failure | Replace the key in `backend/.env`, set `RCD_LLM_API_KEY`, verify the RCD allocation, then restart. |
| AI timeout/access/billing error | Use manual tools or the example. Check your RCD allocation, model access and campus/VPN connection; retry later. |
| Scale not calibrated | Click two known endpoints and enter a positive physical distance. |
| Measurements changed after recalibration | Expected: calibrated items and linked assemblies recalculate and return to Needs Review. Explicit quantity overrides are preserved. |
| PDF rejected | Use a readable, unencrypted PDF within the size/page limit. Export from the original drawing software if necessary. |
| Reset for another demo | **Settings → Reset Example Project** restores the 23 original rows and prices. Uploaded projects remain. |
| File install errors in OneDrive | Close processes holding the project files; pause syncing or copy the project to a local folder. |

Back up `backend/data` while the backend is closed. It contains SQLite, PDFs, previews and exported files. Project deletion removes records; original files are retained locally for recoverability.
