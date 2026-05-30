"""
SpamShield AI — Main Entry Point
Bootstraps logging, DB, model, GUI, and optional API.
"""

import sys
import os
import logging
import threading
import argparse
from pathlib import Path

# ── Logging ────────────────────────────────────────────────────────────────────
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "spamshield.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def parse_args():
    p = argparse.ArgumentParser(description="SpamShield AI")
    p.add_argument("--api",    action="store_true", help="Also start REST API server")
    p.add_argument("--retrain", action="store_true", help="Force model retraining")
    p.add_argument("--port",   type=int, default=5000, help="API port (default 5000)")
    p.add_argument("--data",   default="data/spam.csv", help="Path to dataset CSV")
    p.add_argument("--no-gui", action="store_true", help="Run API-only (no GUI)")
    return p.parse_args()


def ensure_data(data_path: str):
    """Check dataset exists; guide user if not."""
    if not Path(data_path).exists():
        logger.error(
            f"\n{'='*60}\n"
            f"Dataset not found: {data_path}\n\n"
            "Please download the SMS Spam Collection dataset:\n"
            "  https://www.kaggle.com/datasets/uciml/sms-spam-collection-dataset\n"
            "and place spam.csv in the data/ folder.\n"
            f"{'='*60}"
        )
        sys.exit(1)


def start_api(port: int):
    """Run Flask API in a background thread."""
    from app.api.routes import run_api
    logger.info(f"Starting REST API on port {port} …")
    threading.Thread(
        target=run_api,
        kwargs={"port": port, "debug": False},
        daemon=True,
    ).start()


def main():
    args = parse_args()

    # ── Database ──────────────────────────────────────────────────────────────
    from app.database.db import (
        init_db, save_prediction,
        get_history, get_statistics, export_to_csv,
    )
    init_db()

    # ── Dataset ───────────────────────────────────────────────────────────────
    ensure_data(args.data)

    # ── Model ─────────────────────────────────────────────────────────────────
    from app.core.model_manager import model_manager

    model_loaded = False
    if not args.retrain:
        model_loaded = model_manager.load()

    # ── API (optional, runs before GUI so port is ready) ─────────────────────
    if args.api or args.no_gui:
        if not model_loaded:
            logger.info("Training model before starting API …")
            model_manager.train(args.data)
        start_api(args.port)

    if args.no_gui:
        logger.info("Running in API-only mode. Press Ctrl+C to stop.")
        try:
            threading.Event().wait()   # block forever
        except KeyboardInterrupt:
            logger.info("Shutting down.")
        return

    # ── GUI ───────────────────────────────────────────────────────────────────
    import tkinter as tk
    from app.gui.main_window import SpamDetectorGUI

    root = tk.Tk()

    gui = SpamDetectorGUI(
        root       = root,
        model_mgr  = model_manager,
        db_save    = save_prediction,
        db_history = get_history,
        db_stats   = get_statistics,
        db_export  = export_to_csv,
    )

    def train_bg():
        """Train (or load) model in background thread; notify GUI when done."""
        try:
            gui.set_status("● Training models…", "warning")
            if not model_loaded:
                metrics = model_manager.train(args.data)
            else:
                metrics = model_manager.all_metrics
                gui.set_status(f"● Ready — {model_manager.best_model_name}", "success")
            gui.notify_trained(metrics)
        except Exception as e:
            logger.exception("Training failed")
            gui.set_status(f"● Error: {e}", "danger")

    threading.Thread(target=train_bg, daemon=True).start()

    root.mainloop()


if __name__ == "__main__":
    main()
