"""
Advanced Spam Detection GUI
Modern Tkinter interface with dark mode, history panel,
confidence meters, scam analysis, and explainability.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue
import time
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# ── Colour palettes ────────────────────────────────────────────────────────────
DARK = {
    "bg":          "#0f1117",
    "surface":     "#1a1d27",
    "surface2":    "#252836",
    "accent":      "#6c63ff",
    "accent2":     "#ff6584",
    "success":     "#2ecc71",
    "danger":      "#e74c3c",
    "warning":     "#f39c12",
    "text":        "#e2e8f0",
    "text_muted":  "#718096",
    "border":      "#2d3748",
    "card":        "#1e2130",
}
LIGHT = {
    "bg":          "#f0f4f8",
    "surface":     "#ffffff",
    "surface2":    "#e8ecf0",
    "accent":      "#5048e5",
    "accent2":     "#d63384",
    "success":     "#27ae60",
    "danger":      "#c0392b",
    "warning":     "#e67e22",
    "text":        "#1a202c",
    "text_muted":  "#718096",
    "border":      "#cbd5e0",
    "card":        "#ffffff",
}


class AnimatedButton(tk.Canvas):
    """Pill-shaped canvas button with hover animation."""

    def __init__(self, parent, text, command, palette, width=160, height=44,
                 color_key="accent", **kwargs):
        super().__init__(parent, width=width, height=height,
                         highlightthickness=0, **kwargs)
        self.command  = command
        self.palette  = palette
        self.color_key = color_key
        self._text    = text
        self._hovered = False
        self._draw()
        self.bind("<Enter>",        self._on_enter)
        self.bind("<Leave>",        self._on_leave)
        self.bind("<ButtonPress-1>",  self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _draw(self, pressed=False):
        self.delete("all")
        P = self.palette
        c  = P[self.color_key]
        w, h = int(self["width"]), int(self["height"])
        r = h // 2
        alpha = 0.85 if pressed else (1.0 if self._hovered else 0.9)
        self.create_oval(0, 0, h, h, fill=c, outline="")
        self.create_oval(w-h, 0, w, h, fill=c, outline="")
        self.create_rectangle(r, 0, w-r, h, fill=c, outline="")
        self.create_text(w//2, h//2, text=self._text,
                         font=("Segoe UI", 11, "bold"),
                         fill=P["text"] if self.color_key != "accent" else "#ffffff")

    def _on_enter(self, _):
        self._hovered = True;  self._draw()
        self.configure(cursor="hand2")

    def _on_leave(self, _):
        self._hovered = False; self._draw()

    def _on_press(self, _):
        self._draw(pressed=True)

    def _on_release(self, _):
        self._draw()
        if self.command:
            self.command()

    def recolor(self, palette):
        self.palette = palette
        self._draw()


class ConfidenceBar(tk.Canvas):
    """Animated horizontal confidence bar."""

    def __init__(self, parent, palette, **kwargs):
        super().__init__(parent, height=20, highlightthickness=0, **kwargs)
        self.palette  = palette
        self._spam_pct = 0
        self._ham_pct  = 0
        self.bind("<Configure>", lambda _: self._draw())

    def set_values(self, spam_pct, ham_pct):
        self._spam_pct = spam_pct
        self._ham_pct  = ham_pct
        self._animate(0)

    def _animate(self, step):
        if step > 30:
            return
        self._draw(progress=step / 30)
        self.after(16, lambda: self._animate(step + 1))

    def _draw(self, progress=1.0):
        self.delete("all")
        P  = self.palette
        w  = self.winfo_width() or 400
        h  = 20
        r  = h // 2
        # background track
        self.create_oval(0, 0, h, h, fill=P["border"], outline="")
        self.create_oval(w-h, 0, w, h, fill=P["border"], outline="")
        self.create_rectangle(r, 0, w-r, h, fill=P["border"], outline="")
        # spam portion
        spam_w = int(w * (self._spam_pct / 100) * progress)
        if spam_w > 0:
            spam_w = max(spam_w, h)
            sr = min(r, spam_w // 2)
            self.create_oval(0, 0, h, h, fill=P["danger"], outline="")
            self.create_oval(spam_w-h, 0, spam_w, h, fill=P["danger"], outline="")
            self.create_rectangle(sr, 0, spam_w-sr, h, fill=P["danger"], outline="")

    def recolor(self, palette):
        self.palette = palette
        self._draw()


class SpamDetectorGUI:

    def __init__(self, root: tk.Tk, model_mgr, db_save, db_history, db_stats, db_export):
        self.root        = root
        self.model_mgr   = model_mgr
        self.db_save     = db_save
        self.db_history  = db_history
        self.db_stats    = db_stats
        self.db_export   = db_export

        self.dark_mode   = True
        self.P           = DARK.copy()
        self._q          = queue.Queue()
        self._history    = []       # in-memory mirror

        self._setup_window()
        self._build_ui()
        self._poll_queue()

    # ── Window ─────────────────────────────────────────────────────────────────
    def _setup_window(self):
        self.root.title("SpamShield AI — Advanced Spam Detection")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.P["bg"])
        try:
            self.root.state("zoomed")
        except Exception:
            pass

    # ── Master layout ──────────────────────────────────────────────────────────
    def _build_ui(self):
        P = self.P
        root = self.root

        # ---- sidebar -------------------------------------------------------
        self.sidebar = tk.Frame(root, bg=P["surface"], width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self._build_sidebar()

        # ---- main area -----------------------------------------------------
        self.main_frame = tk.Frame(root, bg=P["bg"])
        self.main_frame.pack(side="left", fill="both", expand=True)

        # notebook (tabs)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.TNotebook",
                         background=P["bg"], borderwidth=0)
        style.configure("Custom.TNotebook.Tab",
                         background=P["surface2"], foreground=P["text_muted"],
                         padding=(20, 10), font=("Segoe UI", 10))
        style.map("Custom.TNotebook.Tab",
                  background=[("selected", P["accent"])],
                  foreground=[("selected", "#ffffff")])

        self.nb = ttk.Notebook(self.main_frame, style="Custom.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_detect_tab()
        self._build_history_tab()
        self._build_analytics_tab()
        self._build_metrics_tab()

    # ── Sidebar ────────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        P = self.P
        sb = self.sidebar

        # Logo / title
        tk.Frame(sb, bg=P["accent"], height=4).pack(fill="x")
        logo_frame = tk.Frame(sb, bg=P["surface"], pady=20)
        logo_frame.pack(fill="x")
        tk.Label(logo_frame, text="🛡️", font=("Segoe UI", 32),
                 bg=P["surface"], fg=P["accent"]).pack()
        tk.Label(logo_frame, text="SpamShield AI",
                 font=("Segoe UI", 13, "bold"),
                 bg=P["surface"], fg=P["text"]).pack()
        tk.Label(logo_frame, text="Advanced Detection System",
                 font=("Segoe UI", 8),
                 bg=P["surface"], fg=P["text_muted"]).pack()

        tk.Frame(sb, bg=P["border"], height=1).pack(fill="x", padx=20, pady=10)

        # Status indicator
        self.status_frame = tk.Frame(sb, bg=P["surface"], padx=15, pady=8)
        self.status_frame.pack(fill="x")
        tk.Label(self.status_frame, text="MODEL STATUS",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["surface"], fg=P["text_muted"]).pack(anchor="w")
        self.status_dot = tk.Label(self.status_frame, text="● Loading…",
                                   font=("Segoe UI", 10),
                                   bg=P["surface"], fg=P["warning"])
        self.status_dot.pack(anchor="w")
        self.model_label = tk.Label(self.status_frame, text="",
                                    font=("Segoe UI", 8),
                                    bg=P["surface"], fg=P["text_muted"],
                                    wraplength=180, justify="left")
        self.model_label.pack(anchor="w")

        tk.Frame(sb, bg=P["border"], height=1).pack(fill="x", padx=20, pady=10)

        # Dark mode toggle
        self.dm_btn = tk.Button(sb, text="☀  Light Mode",
                                font=("Segoe UI", 10),
                                bg=P["surface2"], fg=P["text"],
                                relief="flat", cursor="hand2",
                                command=self._toggle_dark_mode,
                                activebackground=P["accent"],
                                activeforeground="#fff",
                                padx=10, pady=6)
        self.dm_btn.pack(fill="x", padx=15, pady=4)

        # Export button
        tk.Button(sb, text="📥  Export CSV",
                  font=("Segoe UI", 10),
                  bg=P["surface2"], fg=P["text"],
                  relief="flat", cursor="hand2",
                  command=self._export_csv,
                  activebackground=P["success"],
                  activeforeground="#fff",
                  padx=10, pady=6).pack(fill="x", padx=15, pady=4)

        # Stats summary at bottom
        self.sidebar_stats = tk.Frame(sb, bg=P["surface"])
        self.sidebar_stats.pack(side="bottom", fill="x", padx=15, pady=15)

    # ── Detect tab ─────────────────────────────────────────────────────────────
    def _build_detect_tab(self):
        P  = self.P
        tab = tk.Frame(self.nb, bg=P["bg"])
        self.nb.add(tab, text="  🔍 Detect  ")

        # Header
        hdr = tk.Frame(tab, bg=P["bg"])
        hdr.pack(fill="x", padx=20, pady=(15, 5))
        tk.Label(hdr, text="Analyze a Message",
                 font=("Segoe UI", 18, "bold"),
                 bg=P["bg"], fg=P["text"]).pack(side="left")

        # Input card
        card = tk.Frame(tab, bg=P["card"],
                        highlightbackground=P["border"],
                        highlightthickness=1, bd=0)
        card.pack(fill="x", padx=20, pady=5)

        tk.Label(card, text="Enter your message below:",
                 font=("Segoe UI", 10),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15, pady=8).pack(anchor="w")

        self.input_text = tk.Text(card, font=("Segoe UI", 12),
                                  bg=P["surface2"], fg=P["text"],
                                  insertbackground=P["text"],
                                  relief="flat", height=6,
                                  padx=10, pady=10,
                                  highlightthickness=0)
        self.input_text.pack(fill="x", padx=15, pady=(0, 10))
        self.input_text.insert("1.0", "Paste or type a message here…")
        self.input_text.bind("<FocusIn>",  self._clear_placeholder)
        self.input_text.bind("<FocusOut>", self._restore_placeholder)

        # Buttons row
        btn_row = tk.Frame(card, bg=P["card"])
        btn_row.pack(fill="x", padx=15, pady=(0, 15))

        self.submit_btn = AnimatedButton(btn_row, "🔍  Analyze",
                                         self._analyze, P, width=140)
        self.submit_btn.pack(side="left", padx=(0, 10))
        self.submit_btn.configure(bg=P["card"])

        AnimatedButton(btn_row, "🗑  Clear",
                       self._clear_input, P, width=110,
                       color_key="surface2").pack(side="left")
        AnimatedButton(btn_row, "📁  Batch File",
                       self._batch_file, P, width=130,
                       color_key="surface2").pack(side="left", padx=10)

        # Loading bar
        self.loading_var  = tk.DoubleVar()
        self.loading_bar  = ttk.Progressbar(tab, variable=self.loading_var,
                                             maximum=100, mode="indeterminate")
        # Result area (hidden until analysis)
        self.result_frame = tk.Frame(tab, bg=P["bg"])
        self.result_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self._build_result_area()

    def _build_result_area(self):
        P  = self.P
        rf = self.result_frame

        # Left: verdict + confidence
        left = tk.Frame(rf, bg=P["card"],
                        highlightbackground=P["border"],
                        highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(left, text="VERDICT",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15, pady=12).pack(anchor="w")
        self.verdict_lbl = tk.Label(left, text="—",
                                    font=("Segoe UI", 28, "bold"),
                                    bg=P["card"], fg=P["text_muted"])
        self.verdict_lbl.pack(padx=15)

        tk.Label(left, text="CONFIDENCE",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15).pack(anchor="w", pady=(8, 2))
        self.conf_bar = ConfidenceBar(left, P, bg=P["card"])
        self.conf_bar.pack(fill="x", padx=15, pady=(0, 4))

        conf_nums = tk.Frame(left, bg=P["card"])
        conf_nums.pack(fill="x", padx=15, pady=(0, 10))
        self.spam_conf_lbl = tk.Label(conf_nums, text="Spam: —",
                                      font=("Segoe UI", 10, "bold"),
                                      bg=P["card"], fg=P["danger"])
        self.spam_conf_lbl.pack(side="left")
        self.ham_conf_lbl  = tk.Label(conf_nums, text="Ham: —",
                                      font=("Segoe UI", 10, "bold"),
                                      bg=P["card"], fg=P["success"])
        self.ham_conf_lbl.pack(side="right")

        # Right: scam + keywords
        right = tk.Frame(rf, bg=P["card"],
                         highlightbackground=P["border"],
                         highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)

        tk.Label(right, text="RISK SCORE",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15, pady=12).pack(anchor="w")
        self.risk_lbl = tk.Label(right, text="—",
                                 font=("Segoe UI", 26, "bold"),
                                 bg=P["card"], fg=P["text_muted"])
        self.risk_lbl.pack(padx=15)

        tk.Label(right, text="SUSPICIOUS SIGNALS",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15).pack(anchor="w", pady=(8, 2))
        self.signals_lbl = tk.Label(right, text="None detected",
                                    font=("Segoe UI", 10),
                                    bg=P["card"], fg=P["text_muted"],
                                    wraplength=300, justify="left",
                                    padx=15)
        self.signals_lbl.pack(anchor="w")

        tk.Label(right, text="KEY WORDS",
                 font=("Segoe UI", 8, "bold"),
                 bg=P["card"], fg=P["text_muted"],
                 padx=15, pady=8).pack(anchor="w")
        self.keywords_lbl = tk.Label(right, text="—",
                                     font=("Segoe UI", 10),
                                     bg=P["card"], fg=P["text"],
                                     wraplength=300, justify="left",
                                     padx=15, pady=6)
        self.keywords_lbl.pack(anchor="w")

    # ── History tab ────────────────────────────────────────────────────────────
    def _build_history_tab(self):
        P   = self.P
        tab = tk.Frame(self.nb, bg=P["bg"])
        self.nb.add(tab, text="  📋 History  ")

        # Search bar
        search_row = tk.Frame(tab, bg=P["bg"])
        search_row.pack(fill="x", padx=20, pady=12)
        tk.Label(search_row, text="Search:",
                 font=("Segoe UI", 10),
                 bg=P["bg"], fg=P["text"]).pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_history())
        tk.Entry(search_row, textvariable=self.search_var,
                 font=("Segoe UI", 11),
                 bg=P["surface2"], fg=P["text"],
                 insertbackground=P["text"],
                 relief="flat", width=40).pack(side="left")

        # Treeview
        cols = ("id", "timestamp", "prediction", "spam_conf", "risk_score", "message")
        style = ttk.Style()
        style.configure("History.Treeview",
                        background=P["surface"],
                        foreground=P["text"],
                        fieldbackground=P["surface"],
                        rowheight=28,
                        font=("Segoe UI", 10))
        style.configure("History.Treeview.Heading",
                        background=P["surface2"],
                        foreground=P["text"],
                        font=("Segoe UI", 10, "bold"))
        style.map("History.Treeview",
                  background=[("selected", P["accent"])],
                  foreground=[("selected", "#fff")])

        frame = tk.Frame(tab, bg=P["bg"])
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.tree = ttk.Treeview(frame, columns=cols, show="headings",
                                  style="History.Treeview", height=20)
        heads = {"id": ("ID", 40), "timestamp": ("Time", 140),
                 "prediction": ("Result", 70), "spam_conf": ("Spam %", 70),
                 "risk_score": ("Risk", 60), "message": ("Message", 400)}
        for col, (head, width) in heads.items():
            self.tree.heading(col, text=head)
            self.tree.column(col, width=width, anchor="center" if col != "message" else "w")

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    # ── Analytics tab ──────────────────────────────────────────────────────────
    def _build_analytics_tab(self):
        P   = self.P
        tab = tk.Frame(self.nb, bg=P["bg"])
        self.nb.add(tab, text="  📊 Analytics  ")

        tk.Label(tab, text="Analytics Dashboard",
                 font=("Segoe UI", 18, "bold"),
                 bg=P["bg"], fg=P["text"]).pack(anchor="w", padx=20, pady=15)

        # Summary cards row
        cards_row = tk.Frame(tab, bg=P["bg"])
        cards_row.pack(fill="x", padx=20, pady=(0, 15))
        self.stat_cards = {}
        for key, label, color in [
            ("total",    "Total Analyzed", "accent"),
            ("spam",     "Spam Detected",  "danger"),
            ("ham",      "Safe Messages",  "success"),
            ("spam_pct", "Spam Rate",      "warning"),
        ]:
            card = tk.Frame(cards_row, bg=P["card"],
                            highlightbackground=P["border"],
                            highlightthickness=1, padx=20, pady=15)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=label.upper(),
                     font=("Segoe UI", 8, "bold"),
                     bg=P["card"], fg=P["text_muted"]).pack()
            val_lbl = tk.Label(card, text="0",
                               font=("Segoe UI", 22, "bold"),
                               bg=P["card"], fg=P[color])
            val_lbl.pack()
            self.stat_cards[key] = val_lbl

        # Chart area (canvas bar chart)
        tk.Label(tab, text="Daily Activity (Last 7 Days)",
                 font=("Segoe UI", 12, "bold"),
                 bg=P["bg"], fg=P["text"]).pack(anchor="w", padx=20)
        self.chart_canvas = tk.Canvas(tab, bg=P["card"], height=180,
                                      highlightthickness=0)
        self.chart_canvas.pack(fill="x", padx=20, pady=10)
        self.chart_canvas.bind("<Configure>", lambda _: self._draw_chart())

        tk.Button(tab, text="🔄 Refresh",
                  font=("Segoe UI", 10),
                  bg=P["accent"], fg="#fff",
                  relief="flat", cursor="hand2",
                  command=self._refresh_analytics,
                  padx=12, pady=6).pack(anchor="w", padx=20)

    # ── Metrics tab ────────────────────────────────────────────────────────────
    def _build_metrics_tab(self):
        P   = self.P
        tab = tk.Frame(self.nb, bg=P["bg"])
        self.nb.add(tab, text="  🏆 Models  ")

        tk.Label(tab, text="Model Performance Comparison",
                 font=("Segoe UI", 18, "bold"),
                 bg=P["bg"], fg=P["text"]).pack(anchor="w", padx=20, pady=15)

        self.metrics_frame = tk.Frame(tab, bg=P["bg"])
        self.metrics_frame.pack(fill="both", expand=True, padx=20)

        self.metrics_placeholder = tk.Label(
            self.metrics_frame,
            text="⏳  Training in progress…\nMetrics will appear here once training completes.",
            font=("Segoe UI", 13),
            bg=P["bg"], fg=P["text_muted"])
        self.metrics_placeholder.pack(expand=True)

    # ── Logic helpers ──────────────────────────────────────────────────────────
    def _clear_placeholder(self, _):
        if self.input_text.get("1.0", "end-1c") == "Paste or type a message here…":
            self.input_text.delete("1.0", tk.END)
            self.input_text.configure(fg=self.P["text"])

    def _restore_placeholder(self, _):
        if not self.input_text.get("1.0", "end-1c").strip():
            self.input_text.insert("1.0", "Paste or type a message here…")
            self.input_text.configure(fg=self.P["text_muted"])

    def _clear_input(self):
        self.input_text.delete("1.0", tk.END)
        self.input_text.configure(fg=self.P["text"])

    def _analyze(self):
        msg = self.input_text.get("1.0", "end-1c").strip()
        if not msg or msg == "Paste or type a message here…":
            messagebox.showwarning("Input Needed", "Please enter a message to analyze.")
            return

        self.loading_bar.pack(fill="x", padx=20, pady=2)
        self.loading_bar.start(10)
        self.submit_btn.configure(state="disabled") if hasattr(self.submit_btn, "configure") else None

        def worker():
            try:
                result = self.model_mgr.predict(msg)
                self.db_save(
                    message    = msg,
                    clean_text = result["clean_text"],
                    prediction = result["label"],
                    spam_conf  = result["spam_conf"],
                    ham_conf   = result["ham_conf"],
                    risk_score = result["scam"]["risk_score"],
                    model_used = result["model_used"],
                )
                self._q.put(("result", result, msg))
            except Exception as e:
                self._q.put(("error", str(e), None))

        threading.Thread(target=worker, daemon=True).start()

    def _show_result(self, result, msg):
        P = self.P
        label    = result["label"]
        spam_c   = result["spam_conf"]
        ham_c    = result["ham_conf"]
        risk     = result["scam"]["risk_score"]
        scam     = result["scam"]
        kws      = result["top_words"]

        # Verdict
        if label == "spam":
            self.verdict_lbl.configure(text="🚨 SPAM", fg=P["danger"])
        else:
            self.verdict_lbl.configure(text="✅ SAFE", fg=P["success"])

        # Confidence
        self.conf_bar.set_values(spam_c, ham_c)
        self.spam_conf_lbl.configure(text=f"Spam: {spam_c}%")
        self.ham_conf_lbl.configure( text=f"Ham:  {ham_c}%")

        # Risk score colour
        risk_color = P["success"] if risk < 30 else P["warning"] if risk < 60 else P["danger"]
        self.risk_lbl.configure(text=f"{risk}/100", fg=risk_color)

        # Signals
        signals = []
        if scam["urls"]      > 0: signals.append(f"🔗 {scam['urls']} URL(s)")
        if scam["short_urls"]> 0: signals.append(f"⚡ {scam['short_urls']} short link(s)")
        if scam["phones"]    > 0: signals.append(f"📞 {scam['phones']} phone(s)")
        if scam["emails"]    > 0: signals.append(f"✉ {scam['emails']} email(s)")
        for ph in scam["found_phrases"][:3]:
            signals.append(f"⚠ \"{ph}\"")
        self.signals_lbl.configure(
            text="\n".join(signals) if signals else "None detected",
            fg=P["danger"] if signals else P["text_muted"]
        )

        # Keywords
        kw_text = "  ".join(w["word"] for w in kws[:8]) if kws else "—"
        self.keywords_lbl.configure(text=kw_text)

        # Add to history list & refresh
        self._history.insert(0, {
            "id": "—", "timestamp": datetime.now().strftime("%H:%M:%S"),
            "prediction": label, "spam_conf": spam_c,
            "risk_score": risk, "message": msg[:80],
        })
        self._refresh_history()

    def _poll_queue(self):
        try:
            while True:
                item = self._q.get_nowait()
                if item[0] == "result":
                    self.loading_bar.stop()
                    self.loading_bar.pack_forget()
                    self._show_result(item[1], item[2])
                elif item[0] == "error":
                    self.loading_bar.stop()
                    self.loading_bar.pack_forget()
                    messagebox.showerror("Error", item[1])
                elif item[0] == "trained":
                    self._on_training_complete(item[1])
                elif item[0] == "status":
                    self.status_dot.configure(text=item[1], fg=item[2])
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _refresh_history(self):
        search = self.search_var.get().strip() or None
        rows   = self.db_history(limit=200, search=search)
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            tag = "spam" if r["prediction"] == "spam" else "ham"
            self.tree.insert("", tk.END, values=(
                r["id"], r["timestamp"], r["prediction"].upper(),
                f"{r['spam_conf']}%", r["risk_score"],
                r["message"][:80]
            ), tags=(tag,))
        self.tree.tag_configure("spam", foreground=self.P["danger"])
        self.tree.tag_configure("ham",  foreground=self.P["success"])

    def _refresh_analytics(self):
        stats = self.db_stats()
        self.stat_cards["total"].configure(text=str(stats["total"]))
        self.stat_cards["spam"].configure( text=str(stats["spam"]))
        self.stat_cards["ham"].configure(  text=str(stats["ham"]))
        self.stat_cards["spam_pct"].configure(text=f"{stats['spam_pct']}%")
        self._chart_data = stats.get("daily", [])
        self._draw_chart()

    def _draw_chart(self):
        data = getattr(self, "_chart_data", [])
        if not data:
            return
        P   = self.P
        c   = self.chart_canvas
        c.delete("all")
        w   = c.winfo_width() or 600
        h   = 160
        pad = 40
        n   = len(data)
        if n == 0:
            return
        max_val = max((d["spam"] + d["ham"]) for d in data) or 1
        bar_w   = (w - pad * 2) / n * 0.6
        gap     = (w - pad * 2) / n

        for i, d in enumerate(data):
            x      = pad + i * gap + gap * 0.2
            total  = d["spam"] + d["ham"]
            ham_h  = int((d["ham"]  / max_val) * (h - 20))
            spam_h = int((d["spam"] / max_val) * (h - 20))
            # ham bar
            if ham_h > 0:
                c.create_rectangle(x, h - ham_h, x + bar_w, h,
                                   fill=P["success"], outline="")
            # spam stacked
            if spam_h > 0:
                c.create_rectangle(x, h - ham_h - spam_h,
                                   x + bar_w, h - ham_h,
                                   fill=P["danger"], outline="")
            # date label
            c.create_text(x + bar_w / 2, h + 12,
                          text=d["date"][5:], font=("Segoe UI", 7),
                          fill=P["text_muted"])

    def _on_training_complete(self, metrics):
        P = self.P
        self.status_dot.configure(text=f"● Ready — {self.model_mgr.best_model_name}",
                                  fg=P["success"])
        self.model_label.configure(
            text=f"Best F1: {metrics.get(self.model_mgr.best_model_name, {}).get('f1', '—')}%"
        )
        # Populate metrics tab
        for w in self.metrics_frame.winfo_children():
            w.destroy()

        cols = ("Model", "Accuracy", "Precision", "Recall", "F1-Score")
        style = ttk.Style()
        style.configure("Metrics.Treeview",
                        background=P["surface"],
                        foreground=P["text"],
                        fieldbackground=P["surface"],
                        rowheight=32,
                        font=("Segoe UI", 11))
        style.configure("Metrics.Treeview.Heading",
                        background=P["surface2"],
                        foreground=P["text"],
                        font=("Segoe UI", 11, "bold"))

        tv = ttk.Treeview(self.metrics_frame, columns=cols,
                          show="headings", style="Metrics.Treeview", height=5)
        for col in cols:
            tv.heading(col, text=col)
            tv.column(col,  width=160, anchor="center")
        for name, m in metrics.items():
            mark = " ⭐" if name == self.model_mgr.best_model_name else ""
            tv.insert("", tk.END, values=(
                name + mark,
                f"{m['accuracy']}%",
                f"{m['precision']}%",
                f"{m['recall']}%",
                f"{m['f1']}%",
            ))
        tv.pack(fill="both", expand=True)
        self._refresh_analytics()

    def set_status(self, text, color_key="text"):
        self._q.put(("status", text, self.P.get(color_key, self.P["text"])))

    def notify_trained(self, metrics):
        self._q.put(("trained", metrics))

    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="spam_history.csv",
        )
        if path:
            result = self.db_export(path)
            if result:
                messagebox.showinfo("Exported", f"Saved to:\n{path}")

    def _batch_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("CSV", "*.csv"), ("All", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = [l.strip() for l in f if l.strip()]
            if not lines:
                messagebox.showwarning("Empty", "No messages found in file.")
                return
            results = []
            for line in lines[:500]:  # cap at 500
                r = self.model_mgr.predict(line)
                results.append(f"[{r['label'].upper()}  {r['spam_conf']}%] {line[:80]}")
            out = "\n".join(results)
            win = tk.Toplevel(self.root)
            win.title("Batch Results")
            win.geometry("700x500")
            win.configure(bg=self.P["bg"])
            ta = tk.Text(win, font=("Consolas", 10),
                         bg=self.P["surface"], fg=self.P["text"],
                         padx=10, pady=10)
            ta.insert("1.0", out)
            ta.configure(state="disabled")
            ta.pack(fill="both", expand=True, padx=10, pady=10)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ── Dark mode ──────────────────────────────────────────────────────────────
    def _toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        self.P = DARK.copy() if self.dark_mode else LIGHT.copy()
        self.dm_btn.configure(text="☀  Light Mode" if self.dark_mode else "🌙  Dark Mode")
        # Full rebuild is simplest for theme change
        for w in self.root.winfo_children():
            w.destroy()
        self._setup_window()
        self._build_ui()
        # Restore data
        self._refresh_history()
        self._refresh_analytics()