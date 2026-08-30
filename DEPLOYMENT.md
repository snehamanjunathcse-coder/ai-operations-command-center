# Deploy for ₹0 — GitHub + Streamlit Community Cloud

## Part A — Put the project on GitHub
1. Create a new **public** GitHub repository named `ai-operations-command-center`.
2. Upload the contents of this project folder (not the outer ZIP itself).
3. Confirm `app.py` and `requirements.txt` are visible at the repository root.
4. Do **not** upload `.env` or any API key.

## Part B — Deploy on Streamlit Community Cloud
1. Sign in to Streamlit Community Cloud with GitHub.
2. Choose **Create app**.
3. Select the `ai-operations-command-center` repository.
4. Set the entrypoint to `app.py`.
5. Deploy.

The application works immediately in **Demo AI Mode**, so an API key is not required for the first deployment.

## Part C — Add Gemini later (optional, free-tier compatible)
Create a Gemini Developer API key in Google AI Studio.

In Streamlit app settings → Secrets, add:

```toml
GEMINI_API_KEY = "your-key-here"
GEMINI_MODEL = "gemini-2.5-flash-lite"
```

Reboot the app if required. The sidebar should change from **Demo AI Mode** to **Gemini API**.

## Final portfolio checklist
- Public GitHub repository
- Live `streamlit.app` URL
- README visible on GitHub
- 90-second demo recorded
- Resume bullets updated from `RESUME_BULLETS.md`
- GitHub + Live Demo links added to resume / LinkedIn Featured section
