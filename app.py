from flask import Flask, jsonify, request
from flask_cors import CORS
from scraper import scrape_reviews, AMAZON_MAX_REVIEWS, FLIPKART_MAX_REVIEWS
from sentiment import analyze_sentiment, get_summary_stats
from database import init_db, save_reviews, get_reviews, get_all_products

app = Flask(__name__)
CORS(app)

init_db()

# ── Routes ──────────────────────────────────────────────────────────────────

@app.route("/api/search", methods=["POST"])
def search():
    """Scrape reviews, run sentiment, save to DB, return results."""
    data = request.get_json()
    product = data.get("product", "").strip()
    # Frontend can pass amazon_count / flipkart_count; defaults to config values
    amazon_count   = int(data.get("amazon_count",   AMAZON_MAX_REVIEWS))
    flipkart_count = int(data.get("flipkart_count", FLIPKART_MAX_REVIEWS))

    # Cap at 100 each for safety
    amazon_count   = min(amazon_count,   100)
    flipkart_count = min(flipkart_count, 100)

    if not product:
        return jsonify({"error": "Product name is required"}), 400

    try:
        print(f"[*] Scraping up to {amazon_count + flipkart_count} reviews for: {product}")
        all_reviews = scrape_reviews(product,
                                     amazon_count=amazon_count,
                                     flipkart_count=flipkart_count)

        if not all_reviews:
            return jsonify({"error": "No reviews found. Try a different product name."}), 404

        # Run VADER sentiment on each review
        analyzed = analyze_sentiment(all_reviews)

        # Persist to DB
        save_reviews(product, analyzed)

        stats = get_summary_stats(analyzed)
        return jsonify({
            "product": product,
            "reviews": analyzed,
            "stats":   stats
        })

    except Exception as e:
        print(f"[!] Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/history/<product>", methods=["GET"])
def history(product):
    """Return stored reviews for a product from the DB."""
    reviews = get_reviews(product)
    if not reviews:
        return jsonify({"error": "No history found for this product"}), 404
    stats = get_summary_stats(reviews)
    return jsonify({"product": product, "reviews": reviews, "stats": stats})


@app.route("/api/products", methods=["GET"])
def products():
    """Return list of all previously searched products."""
    return jsonify({"products": get_all_products()})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "SentiScope API is running"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
