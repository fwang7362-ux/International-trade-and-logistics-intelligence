# 🌐 Global Trade Intelligence Dashboard

A Streamlit app that uses Claude AI + live web search to fetch and display the latest international trade and logistics news across all transport modes.

## Features

- 🔍 **Live web search** — fetches real news every time you click Refresh
- 🗂️ **Category filters** — Tariffs, Conflict, Ocean Freight, Air Freight, Road & Rail, and more
- 📍 **Region search** — filter by country or region
- 💡 **Exporter action steps** — McKinsey-grade strategic advice per news item
- ⬇️ **Download digest** — generates a shareable HTML report

---

## Deploy to Streamlit Cloud (Free — 5 minutes)

### Step 1 — Upload to GitHub
1. Create a new GitHub repository (public or private)
2. Upload all three files:
   - `app.py`
   - `requirements.txt`
   - `.streamlit/config.toml`

### Step 2 — Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
2. Click **"New app"**
3. Select your repository and set **Main file path** to `app.py`
4. Click **"Advanced settings"**
5. Under **Secrets**, paste:
   ```toml
   ANTHROPIC_API_KEY = "your-anthropic-api-key-here"
   ```
6. Click **Deploy**

Your app will be live at a URL like:
```
https://your-app-name.streamlit.app
```

Share this link with anyone — they can open it, click **↻ Fetch latest news**, and get today's intelligence in ~30 seconds.

---

## Get Your Anthropic API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Sign in (you can use your university email)
3. Go to **API Keys** → **Create Key**
4. Copy the key and paste it into your Streamlit Cloud secrets

**Cost:** Each news refresh uses approximately 3,000–5,000 tokens (~$0.01–0.02 per refresh at Claude Sonnet rates).

---

## Run Locally (Optional)

```bash
# Install dependencies
pip install -r requirements.txt

# Add your API key
mkdir -p .streamlit
echo 'ANTHROPIC_API_KEY = "your-key-here"' > .streamlit/secrets.toml

# Run the app
streamlit run app.py
```

---

## File Structure

```
trade-dashboard/
├── app.py                    ← Main Streamlit app
├── requirements.txt          ← Python dependencies
├── README.md                 ← This file
└── .streamlit/
    └── config.toml           ← Theme settings
```

---

*Built for Cal Poly Pomona — College of Business Administration*
*International Exporting and Trade · IBM4161*
