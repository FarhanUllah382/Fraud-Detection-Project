"""
REST API — Flask
Endpoints: POST /predict  GET /history  GET /statistics  GET /export
"""

import logging
from flask import Flask, request, jsonify, send_file
from app.core.model_manager import model_manager
from app.database.db import save_prediction, get_history, get_statistics, export_to_csv

logger = logging.getLogger(__name__)

api = Flask(__name__)


@api.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model": model_manager.best_model_name})


@api.route("/predict", methods=["POST"])
def predict():
    """
    POST /predict
    Body: { "message": "..." }
    Returns full prediction with confidence + scam analysis.
    """
    try:
        data = request.get_json(force=True)
        message = (data or {}).get("message", "").strip()
        if not message:
            return jsonify({"error": "No message provided."}), 400

        result = model_manager.predict(message)

        # Persist
        save_prediction(
            message    = message,
            clean_text = result["clean_text"],
            prediction = result["label"],
            spam_conf  = result["spam_conf"],
            ham_conf   = result["ham_conf"],
            risk_score = result["scam"]["risk_score"],
            model_used = result["model_used"],
        )

        return jsonify({
            "message":    message,
            "prediction": result["label"],
            "confidence": {
                "spam": result["spam_conf"],
                "ham":  result["ham_conf"],
            },
            "scam_analysis": result["scam"],
            "top_words":  result["top_words"],
            "model_used": result["model_used"],
        })

    except Exception as e:
        logger.exception("Prediction error")
        return jsonify({"error": str(e)}), 500


@api.route("/history", methods=["GET"])
def history():
    """
    GET /history?limit=50&offset=0&search=win
    """
    try:
        limit  = min(int(request.args.get("limit",  50)), 500)
        offset = int(request.args.get("offset", 0))
        search = request.args.get("search", None)
        rows   = get_history(limit=limit, offset=offset, search=search)
        return jsonify({"count": len(rows), "results": rows})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api.route("/statistics", methods=["GET"])
def statistics():
    """GET /statistics — returns aggregate dashboard data."""
    try:
        return jsonify(get_statistics())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api.route("/export", methods=["GET"])
def export():
    """GET /export — download full history as CSV."""
    try:
        path = export_to_csv()
        if not path:
            return jsonify({"error": "No data to export."}), 404
        return send_file(path, as_attachment=True, download_name="spam_history.csv")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api.route("/metrics", methods=["GET"])
def metrics():
    """GET /metrics — model comparison table."""
    return jsonify({
        "best_model": model_manager.best_model_name,
        "metrics":    model_manager.all_metrics,
    })


def run_api(host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
    logger.info(f"Starting API on {host}:{port}")
    api.run(host=host, port=port, debug=debug)
