# SentiScope – Product Sentiment Analyzer & Review Dashboard

## Project Stack (matches SRS exactly)
| Layer      | Technology                        |
|------------|-----------------------------------|
| Frontend   | HTML + CSS + JavaScript + Chart.js|
| Backend    | Python Flask + Flask-CORS         |
| Scraper    | Selenium + BeautifulSoup4         |
| Sentiment  | VADER (vaderSentiment)            |
| Database   | SQLite (built-in, no setup)       |

---

## Folder Structure
```
sentiscope/
├── backend/
│   ├── app.py          ← Flask API (main entry point)
│   ├── scraper.py      ← Selenium scraper (Amazon + Flipkart)
│   ├── sentiment.py    ← VADER sentiment engine
│   ├── database.py     ← SQLite DB (auto-created on first run)
│   └── requirements.txt
└── frontend/
    ├── index.html      ← Dashboard UI
    ├── style.css       ← Styling
    └── app.js          ← JS logic + Chart.js charts
```

---

## Setup & Run (Step by Step)

### Step 1 – Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2 – Install ChromeDriver
Selenium needs ChromeDriver matching your Chrome version.
```bash
pip install webdriver-manager
```
The scraper uses `webdriver-manager` automatically — no manual download needed.

> **Note:** If scraping is blocked by Amazon/Flipkart (CAPTCHA),
> the app falls back to realistic mock data automatically.
> This is normal and your dashboard will still work.

### Step 3 – Run the Flask backend
```bash
cd backend
python app.py
```
You should see:
```
[DB] Initialized at .../sentiscope.db
 * Running on http://127.0.0.1:5000
```

### Step 4 – Open the frontend
Simply open `frontend/index.html` in your browser.
(No build step needed — it's plain HTML/JS.)

Or use VS Code Live Server for a better experience.

---

## API Endpoints

| Method | Endpoint                  | Description                        |
|--------|---------------------------|------------------------------------|
| POST   | `/api/search`             | Scrape + analyze a product         |
| GET    | `/api/history/<product>`  | Get stored results for a product   |
| GET    | `/api/products`           | List all previously searched items |
| GET    | `/api/health`             | Check if backend is running        |

### Example POST body:
```json
{ "product": "Samsung Galaxy S25" }
```

### Example response:
```json
{
  "product": "Samsung Galaxy S25",
  "reviews": [ { "author": "...", "text": "...", "sentiment": "positive", "score": 0.72 } ],
  "stats": {
    "total": 20, "positive": 12, "negative": 5, "neutral": 3,
    "avg_rating": 4.1, "avg_score": 0.34,
    "trend": [...], "word_freq": [...], "platforms": {...}
  }
}
```

---

## Features Implemented

- ✅ Dynamic Review Scraping (Selenium + BS4 – Amazon & Flipkart)
- ✅ Sentiment Classification (VADER – positive/negative/neutral + score)
- ✅ Interactive Dashboard (Chart.js – pie, bar, line, horizontal bar charts)
- ✅ Keyword Extraction + Word Cloud
- ✅ Review Cards with filters (All / Positive / Negative / Neutral)
- ✅ Sentiment Trend Over Time (line chart)
- ✅ Database Storage (SQLite – auto-persists every search)
- ✅ Recent Searches (loads from DB on startup)
- ✅ REST API Backend (Flask + CORS)
- ✅ Fallback mock data (when scraping is blocked)

---

## Deployment (Optional)

| Service   | What to deploy         |
|-----------|------------------------|
| Render    | Flask backend (`app.py`) |
| Netlify   | `frontend/` folder     |
| MongoDB   | Swap SQLite → pymongo  |

For Render deployment, add a `Procfile`:
```
web: python backend/app.py
```
And set environment variable `PORT=10000`.

---

## Troubleshooting

**"Could not connect to backend"**
→ Make sure `python app.py` is running in the `backend/` folder.

**"No reviews found"**
→ Amazon/Flipkart blocked scraping. The app uses mock data as fallback — this is expected.

**Chrome/ChromeDriver error**
→ Make sure Google Chrome is installed. webdriver-manager handles the rest.

**CORS error in browser**
→ Flask-CORS is already configured. Make sure you're opening `index.html` directly (not via `file://` with strict CORS). Use VS Code Live Server.
