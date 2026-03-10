"""
JJP Pinball Stats Dashboard
A Flask web dashboard for displaying Jersey Jack Pinball machine statistics.
Harry Potter themed because, well, it IS a Harry Potter pinball machine.
"""

import os
import glob
from flask import Flask, render_template, jsonify, request
from parser import parse_stats_file, get_game_summary

app = Flask(__name__)

DATA_DIR = os.environ.get("JJP_DATA_DIR", os.path.join(os.path.dirname(__file__), "sample_data"))


def find_stats_files():
    """Find all JJP stats text files in the data directory."""
    patterns = [
        os.path.join(DATA_DIR, "*.txt"),
        os.path.join(DATA_DIR, "**", "*.txt"),
    ]
    files = []
    for pattern in patterns:
        for f in glob.glob(pattern, recursive=True):
            if os.path.basename(f).startswith(("HarryPotter", "GnR", "Elton", "Willy", "Toy")):
                files.append(f)
    return sorted(files, key=os.path.getmtime, reverse=True)


def get_latest_stats():
    """Load the most recent stats file."""
    files = find_stats_files()
    if not files:
        return None, None
    latest = files[0]
    return parse_stats_file(latest), latest


@app.route("/")
def index():
    stats, filepath = get_latest_stats()
    if not stats:
        return render_template("index.html", stats=None)

    summary = get_game_summary(stats)
    return render_template(
        "index.html",
        stats=stats,
        summary=summary,
        filepath=os.path.basename(filepath) if filepath else None,
        files=find_stats_files(),
    )


@app.route("/api/scores")
def api_scores():
    stats, filepath = get_latest_stats()
    if not stats:
        return jsonify({"error": "No stats files found"}), 404

    return jsonify({
        "machine": {
            "game": stats.machine.game,
            "model": stats.machine.model,
            "serial": stats.machine.dongle_id,
            "build": stats.machine.build,
            "report_date": stats.machine.report_date,
        },
        "high_scores": [
            {"rank": hs.rank, "name": hs.name, "score": hs.score}
            for hs in stats.high_scores
        ],
        "feature_champs": [
            {"feature": fc.feature, "name": fc.name, "score": fc.score}
            for fc in stats.feature_champs
        ],
        "game_summary": get_game_summary(stats),
    })


@app.route("/api/full")
def api_full():
    stats, _ = get_latest_stats()
    if not stats:
        return jsonify({"error": "No stats files found"}), 404

    from parser import to_json
    import json
    return app.response_class(
        response=to_json(stats),
        mimetype="application/json",
    )


if __name__ == "__main__":
    print(f"📁 Looking for stats files in: {DATA_DIR}")
    print(f"   Found {len(find_stats_files())} file(s)")
    print()
    print("⚡ Starting JJP Pinball Dashboard...")
    print("   Open http://localhost:5000 in your browser")
    print()
    app.run(debug=True, host="0.0.0.0", port=5000)
