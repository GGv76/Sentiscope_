"""
sentiment.py
Uses VADER (Valence Aware Dictionary and sEntiment Reasoner)
from the nltk library to classify each review as
positive / negative / neutral and produce dashboard stats.
"""

from collections import Counter
import re

# ── VADER setup ──────────────────────────────────────────────────────────────
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    analyzer = SentimentIntensityAnalyzer()
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False
    print("[!] vaderSentiment not installed. Run: pip install vaderSentiment")


def _vader_classify(text):
    """Return (label, compound_score) using VADER."""
    if not VADER_AVAILABLE:
        # Simple fallback based on keywords
        pos_words = {"great","good","excellent","love","amazing","best","perfect","fantastic","happy","satisfied"}
        neg_words = {"bad","terrible","worst","awful","disappointed","broken","waste","poor","horrible","useless"}
        words = set(text.lower().split())
        pos = len(words & pos_words)
        neg = len(words & neg_words)
        if pos > neg:
            return "positive", 0.5
        elif neg > pos:
            return "negative", -0.5
        return "neutral", 0.0

    scores = analyzer.polarity_scores(text)
    compound = scores["compound"]

    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"

    return label, round(compound, 4)


def _extract_keywords(text, top_n=3):
    """Extract top N meaningful keywords from text."""
    STOPWORDS = {
        "the","a","an","is","it","in","on","of","and","to","was","for",
        "with","this","that","i","my","me","we","are","be","its","at",
        "but","not","very","so","just","had","have","has","they","their",
        "them","as","from","by","or","do","did","been","more","no","he",
        "she","our","you","get","got","would","could","should","all",
        "some","one","were","am","which","who","what","when","how","than",
        "too","also","if","then","there","these","those","product","item"
    }
    words = re.findall(r"[a-z]{4,}", text.lower())
    filtered = [w for w in words if w not in STOPWORDS]
    freq = Counter(filtered)
    return [w for w, _ in freq.most_common(top_n)]


# ── Public API ───────────────────────────────────────────────────────────────

def analyze_sentiment(reviews):
    """
    Takes a list of raw review dicts and adds:
      - sentiment: "positive" | "negative" | "neutral"
      - score: VADER compound score (-1 to 1)
      - keywords: top 3 keywords
    Returns the enriched list.
    """
    enriched = []
    for r in reviews:
        text = r.get("text", "")
        label, score = _vader_classify(text)
        keywords = _extract_keywords(text)
        enriched.append({
            **r,
            "sentiment": label,
            "score":     score,
            "keywords":  keywords
        })
    return enriched


def get_summary_stats(reviews):
    """
    Returns dashboard stats from an analyzed review list:
      - counts by sentiment
      - average rating
      - average VADER score
      - monthly trend data
      - word frequency
    """
    total    = len(reviews)
    positive = sum(1 for r in reviews if r["sentiment"] == "positive")
    negative = sum(1 for r in reviews if r["sentiment"] == "negative")
    neutral  = total - positive - negative

    avg_rating = round(
        sum(r.get("rating", 3) for r in reviews) / total, 1
    ) if total else 0

    avg_score = round(
        sum(r.get("score", 0) for r in reviews) / total, 3
    ) if total else 0

    # ── Monthly trend ────────────────────────────────────────────────────────
    monthly = {}
    for r in reviews:
        month = r.get("date", "")[:7]  # "YYYY-MM"
        if not month:
            continue
        if month not in monthly:
            monthly[month] = {"month": month, "positive": 0, "negative": 0, "neutral": 0, "total": 0}
        monthly[month][r["sentiment"]] += 1
        monthly[month]["total"] += 1

    trend = sorted(monthly.values(), key=lambda x: x["month"])
    # Format month as "Mon YYYY"
    import calendar
    for entry in trend:
        y, m = entry["month"].split("-")
        entry["month"] = f"{calendar.month_abbr[int(m)]} {y}"

    # ── Word frequency ───────────────────────────────────────────────────────
    STOPWORDS = {
        "the","a","an","is","it","in","on","of","and","to","was","for",
        "with","this","that","i","my","me","we","are","be","its","at",
        "but","not","very","so","just","had","have","has","they","their",
        "them","as","from","by","or","do","did","been","more","no","he",
        "she","our","you","get","got","would","could","should","all",
        "some","one","were","am","product","item","amazon","flipkart"
    }
    all_words = []
    for r in reviews:
        words = re.findall(r"[a-z]{4,}", r.get("text", "").lower())
        all_words.extend([w for w in words if w not in STOPWORDS])

    word_freq = [
        {"word": w, "count": c}
        for w, c in Counter(all_words).most_common(15)
    ]

    # ── Platform split ───────────────────────────────────────────────────────
    platforms = Counter(r.get("platform", "Unknown") for r in reviews)

    return {
        "total":      total,
        "positive":   positive,
        "negative":   negative,
        "neutral":    neutral,
        "avg_rating": avg_rating,
        "avg_score":  avg_score,
        "trend":      trend,
        "word_freq":  word_freq,
        "platforms":  dict(platforms)
    }
