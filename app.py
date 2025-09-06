from flask import Flask, render_template, jsonify, request
import requests
import logging

app = Flask(__name__)

# Setup logging
logging.basicConfig(level=logging.DEBUG)

# 🔑 API Keys
TMDB_API_KEY = "037356f80be7b9599e173b8f99ebd86e"
OMDB_API_KEY = "5fdb9cf1"

# Base URLs
TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMG = "https://image.tmdb.org/t/p/w500"

# Optional headers to avoid blocks
HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/search")
def search_movie():
    """Search movie by query string"""
    query = request.args.get("query")
    if not query:
        return jsonify([])

    url = f"{TMDB_BASE}/search/movie"
    params = {"api_key": TMDB_API_KEY, "query": query}

    try:
        res = requests.get(url, params=params, headers=HEADERS, timeout=5)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        logging.error(f"TMDB search failed: {e}")
        return jsonify([])

    results = res.json().get("results", [])
    formatted = [
        {
            "id": r["id"],
            "title": r.get("title") or r.get("name"),
            "release_date": r.get("release_date"),
            "poster": TMDB_IMG + r["poster_path"] if r.get("poster_path") else None,
        }
        for r in results
    ]
    return jsonify(formatted)


@app.route("/api/details/<int:movie_id>")
def movie_details(movie_id):
    """Get movie details + director info from TMDb & OMDb"""
    url = f"{TMDB_BASE}/movie/{movie_id}"
    params = {"api_key": TMDB_API_KEY, "append_to_response": "credits"}

    try:
        res = requests.get(url, params=params, headers=HEADERS, timeout=5)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        logging.error(f"TMDB details request failed: {e}")
        return jsonify({"error": "Failed to fetch details from TMDB"}), 500

    data = res.json()

    # Get director name
    director = "Unknown"
    if "credits" in data:
        for crew in data["credits"]["crew"]:
            if crew["job"] == "Director":
                director = crew["name"]
                break

    # Poster fix
    data["poster"] = (
        TMDB_IMG + data["poster_path"] if data.get("poster_path") else None
    )

    # Try fetching extra details from OMDb
    imdb_id = data.get("imdb_id")
    omdb_data = {}

    if imdb_id:
        try:
            omdb_res = requests.get(
                "https://www.omdbapi.com/",
                params={"i": imdb_id, "apikey": OMDB_API_KEY},
                headers=HEADERS,
                timeout=5,
            )
            omdb_res.raise_for_status()
            omdb_data = omdb_res.json()
        except requests.exceptions.RequestException as e:
            logging.warning(f"OMDB request failed: {e}")

    return jsonify(
        {
            "details": data,
            "director": director,
            "omdb": omdb_data,
            "imdb_id": imdb_id,
        }
    )


@app.route("/api/recommendations/<int:movie_id>")
def movie_recommendations(movie_id):
    """Get recommended movies"""
    url = f"{TMDB_BASE}/movie/{movie_id}/recommendations"
    params = {"api_key": TMDB_API_KEY}

    try:
        res = requests.get(url, params=params, headers=HEADERS, timeout=5)
        res.raise_for_status()
    except requests.exceptions.RequestException as e:
        logging.error(f"TMDB recommendations request failed: {e}")
        return jsonify([])

    results = res.json().get("results", [])
    formatted = [
        {
            "id": r["id"],
            "title": r.get("title") or r.get("name"),
            "release_date": r.get("release_date"),
            "poster": TMDB_IMG + r["poster_path"] if r.get("poster_path") else None,
        }
        for r in results
    ]
    return jsonify(formatted)


# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)
