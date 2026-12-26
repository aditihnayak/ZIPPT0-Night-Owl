# Deploying ZIPPT0 Dashboard on Streamlit Community Cloud (Public, No Login)

This wrapper embeds `dashboard/index.html` verbatim using `dashboard/streamlit_app.py` without changing any calculations, design, tabs, filters, charts, simulator, or Ask-the-Data behavior.

## Deployment Files Added

- `dashboard/streamlit_app.py` — Minimal Streamlit wrapper (`st.components.v1.html`).
- `dashboard/requirements.txt` — Installs only `streamlit>=1.32,<2.0` (leaves the root pipeline `requirements.txt` untouched).
- `.streamlit/config.toml` — Root Streamlit config matching the dark Midnight Navy Zippto theme.

## Step-by-Step Deployment (Public, No-Login URL)

1. **Commit and push these deployment files** to `https://github.com/aditihnayak/ZIPPT0-Night-Owl` (branch `main`). *(Do NOT push `WALKTHROUGH_NOTES.md` or `EVALUATOR_WALKTHROUGH.md`.)*
2. Go to **https://share.streamlit.io/** and sign in with your GitHub account (`aditihnayak`).
3. Click **Create app** → **Deploy a public app from GitHub** (or **Yup, I have an app**).
4. Enter these exact settings:
   - **Repository:** `aditihnayak/ZIPPT0-Night-Owl`
   - **Branch:** `main`
   - **Main file path:** `dashboard/streamlit_app.py`
   - **App URL (optional custom subdomain):** e.g., `zippto-night-owl`
5. Click **Advanced settings** (recommended):
   - **Python version:** `3.12` (most reliable wheel compatibility on Streamlit Cloud).
6. Click **Deploy!**
   - Wait ~1–2 minutes for installation and startup.
7. **Verify no-login public access:**
   - Because `aditihnayak/ZIPPT0-Night-Owl` is a **public** GitHub repo, Streamlit Community Cloud deploys the app publicly by default — anyone with the `https://<your-app>.streamlit.app` URL can view it **without signing in**.
   - Confirm by opening the deployed URL in an **Incognito / Private browser window** and checking all 5 tabs, charts, filters, simulator, and Ask-the-Data helper.
   - *(Tip: In App Settings → Sharing, confirm it is set to **"This app is public and searchable"** or **"Anyone with the link can view"**.)*

## Local Smoke Test Command

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/streamlit_app.py
```

*(Keep `streamlit` out of the project `.venv` if you want `.venv` to stay strictly minimal for the data pipeline.)*
