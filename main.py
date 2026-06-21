import os
import sys
import time
import threading
from datetime import datetime
import requests
import tkinter as tk
from tkinter import ttk

# ============================================================
#  ORIGINAL CONFIGURATION  (UNCHANGED)
# ============================================================
TODAY_DATE = datetime.now()
API_KEY = os.getenv("KEY")
URL = "https://www.alphavantage.co/query"

# Parameters for the stock price API call
stock_api_parameters = {
    "function": "GLOBAL_QUOTE",
    "symbol": "AAPL",
    "apikey": API_KEY,
}

# Parameters for the news API call
news_api_parameters = {
    "function": "NEWS_SENTIMENT",
    "tickers": "IBM",
    "apikey": API_KEY,
}


# ============================================================
#  ORIGINAL LOGIC — wrapped in a function so the GUI can call it
#  on a button click. The body below is EXACTLY the same logic
#  as your original script (only indentation changed to fit
#  inside the function). Nothing about the API calls, the
#  conditions, or the error handling has been altered.
# ============================================================
def run_original_logic():
    print("Fetching stock data...")
    # 2. Fetch Stock Data
    stock_response = requests.get(URL, params=stock_api_parameters)
    stock_data = stock_response.json()

    # 3. Process Stock Data with Error Handling
    try:
        previous_close_price = float(stock_data["Global Quote"]["08. previous close"])
        today_open_price = float(stock_data["Global Quote"]["02. open"])

        # If stock data was successful, check the price condition

        # PAUSE: Wait 15 seconds to avoid the Alpha Vantage free tier rate limit
        print("Waiting 15 seconds to respect API rate limits before fetching news...")
        time.sleep(15)

        print("Fetching news data...")
        # Fetch news data
        news_response = requests.get(URL, params=news_api_parameters)
        news_data = news_response.json()

        # 4. Process News with Error Handling
        try:
            # Create a list to collect today's news
            todays_articles = []
            for article in news_data["feed"]:
                time_pub = article["time_published"]
                date_check = time_pub.split("T")
                if date_check[0] == TODAY_DATE.strftime("%Y%m%d"):
                    todays_articles.append(article)

            # Check if we found any news for today
            if len(todays_articles) > 0:
                print("\n--- Printing Today's News ---")
                for article in todays_articles:
                    print(article["title"])
            else:
                # Fallback: No news today, so print the top 3 latest available articles
                print("\n--- No news today. Here is the latest available news: ---")
                for article in news_data["feed"][:3]:
                    print(f"[{article['time_published'][:8]}] {article['title']}")

        except KeyError:
            print("\n--- News API Limitation or Error Detected ---")
            print("Alpha Vantage returned this instead of the news feed:")
            print(news_data)

    except KeyError:
        print("\n--- Stock API Limitation or Error Detected ---")
        print("Alpha Vantage returned this instead of the stock data:")
        print(stock_data)


# ============================================================
#  GUI  (this is the only new part — Tkinter front-end)
# ============================================================
BG = "#0f1117"
CARD = "#171a23"
CARD_BORDER = "#242837"
TEXT_PRIMARY = "#e8eaf0"
TEXT_SECONDARY = "#9aa0ad"
ACCENT = "#5b8cff"
ACCENT_HOVER = "#7aa0ff"
SUCCESS = "#3ddc97"
ERROR = "#ff6b6b"
WARNING = "#ffb86b"
CONSOLE_BG = "#0b0d12"


class ConsoleRedirector:
    """Sends print() output from the worker thread into the GUI console,
    while still mirroring it to the real terminal."""

    def __init__(self, app):
        self.app = app

    def write(self, text):
        if not text:
            return
        try:
            sys.__stdout__.write(text)
        except Exception:
            pass
        self.app.safe_log(text)

    def flush(self):
        try:
            sys.__stdout__.flush()
        except Exception:
            pass


class StockNewsApp:
    def __init__(self, root):
        self.root = root
        self._running = False

        root.title("Stock & News Analyzer")
        root.geometry("760x620")
        root.minsize(640, 520)
        root.configure(bg=BG)

        self._build_style()
        self._build_header()
        self._build_info_card()
        self._build_controls()
        self._build_console()
        self._build_statusbar()

    # ---------------------------------------------------- styling
    def _build_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(
            "Accent.TButton",
            background=ACCENT,
            foreground="#0b0d12",
            font=("Segoe UI", 11, "bold"),
            padding=(18, 10),
            borderwidth=0,
        )
        style.map(
            "Accent.TButton",
            background=[("active", ACCENT_HOVER), ("disabled", "#3a3f52")],
            foreground=[("disabled", "#8a8fa3")],
        )

        style.configure(
            "Secondary.TButton",
            background=CARD,
            foreground=TEXT_PRIMARY,
            font=("Segoe UI", 10),
            padding=(14, 9),
            borderwidth=1,
            relief="flat",
        )
        style.map("Secondary.TButton", background=[("active", "#20242f")])

        style.configure(
            "Modern.Horizontal.TProgressbar",
            troughcolor=CARD,
            background=ACCENT,
            bordercolor=CARD,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=6,
        )

    # ---------------------------------------------------- header
    def _build_header(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 10))

        tk.Label(
            header,
            text="📊  Stock & News Analyzer",
            bg=BG,
            fg=TEXT_PRIMARY,
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Checks today's stock move, then pulls related news via Alpha Vantage",
            bg=BG,
            fg=TEXT_SECONDARY,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(2, 0))

    # ---------------------------------------------------- info card
    def _build_info_card(self):
        card = tk.Frame(self.root, bg=CARD, highlightbackground=CARD_BORDER, highlightthickness=1)
        card.pack(fill="x", padx=28, pady=(8, 4))

        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=18, pady=14)

        # --- Stock symbol: editable input, defaults to whatever is
        # currently set in stock_api_parameters["symbol"] ---
        box = tk.Frame(inner, bg=CARD)
        box.grid(row=0, column=0, sticky="w", padx=(0, 24))
        tk.Label(
            box, text="STOCK SYMBOL", bg=CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")
        self.symbol_var = tk.StringVar(value=stock_api_parameters["symbol"])
        symbol_entry = tk.Entry(
            box,
            textvariable=self.symbol_var,
            bg=CARD,
            fg=ACCENT,
            insertbackground=TEXT_PRIMARY,
            font=("Segoe UI", 13, "bold"),
            relief="flat",
            width=10,
            highlightthickness=1,
            highlightbackground=CARD_BORDER,
            highlightcolor=ACCENT,
        )
        symbol_entry.pack(anchor="w", ipady=3)
        symbol_entry.bind("<Return>", lambda e: self.start_analysis())

        self._info_item(inner, 1, "NEWS TICKER", news_api_parameters["tickers"])

        key_ok = bool(API_KEY)
        key_text = "✓ API key loaded" if key_ok else "⚠ 'KEY' environment variable not set"
        key_color = SUCCESS if key_ok else WARNING
        self._info_item(inner, 2, "API KEY", key_text, value_color=key_color)

        for i in range(3):
            inner.grid_columnconfigure(i, weight=1)

    def _info_item(self, parent, col, label, value, value_color=TEXT_PRIMARY):
        box = tk.Frame(parent, bg=CARD)
        box.grid(row=0, column=col, sticky="w", padx=(0, 24))
        tk.Label(box, text=label, bg=CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(box, text=value, bg=CARD, fg=value_color, font=("Segoe UI", 11, "bold")).pack(anchor="w")

    # ---------------------------------------------------- controls
    def _build_controls(self):
        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=28, pady=(16, 6))

        self.run_btn = ttk.Button(
            row, text="▶  Run Analysis", style="Accent.TButton", command=self.start_analysis
        )
        self.run_btn.pack(side="left")

        ttk.Button(
            row, text="Clear Output", style="Secondary.TButton", command=self._clear_console
        ).pack(side="left", padx=(10, 0))

        self.progress = ttk.Progressbar(
            row, mode="indeterminate", style="Modern.Horizontal.TProgressbar", length=180
        )
        self.progress.pack(side="right", anchor="e")

    # ---------------------------------------------------- console
    def _build_console(self):
        wrap = tk.Frame(self.root, bg=CARD, highlightbackground=CARD_BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=28, pady=(10, 8))

        bar = tk.Frame(wrap, bg=CARD)
        bar.pack(fill="x", padx=14, pady=(10, 0))
        tk.Label(bar, text="OUTPUT", bg=CARD, fg=TEXT_SECONDARY, font=("Segoe UI", 8, "bold")).pack(anchor="w")

        body = tk.Frame(wrap, bg=CARD)
        body.pack(fill="both", expand=True, padx=14, pady=(4, 14))

        scrollbar = tk.Scrollbar(body)
        scrollbar.pack(side="right", fill="y")

        self.console = tk.Text(
            body,
            bg=CONSOLE_BG,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            font=("Consolas", 10),
            wrap="word",
            relief="flat",
            padx=12,
            pady=10,
            state="disabled",
            yscrollcommand=scrollbar.set,
        )
        self.console.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.console.yview)

        self.console.tag_configure("normal", foreground=TEXT_PRIMARY)
        self.console.tag_configure("header", foreground=ACCENT, font=("Consolas", 10, "bold"))
        self.console.tag_configure("error", foreground=ERROR)
        self.console.tag_configure("warning", foreground=WARNING)
        self.console.tag_configure("info", foreground=SUCCESS)

        self._log_static("Ready. Click \"Run Analysis\" to start.\n", "normal")

    # ---------------------------------------------------- status bar
    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=28, pady=(0, 18))
        self.status_var = tk.StringVar(value="Idle")
        tk.Label(
            bar, textvariable=self.status_var, bg=BG, fg=TEXT_SECONDARY, font=("Segoe UI", 9)
        ).pack(anchor="w")

    # ---------------------------------------------------- logging helpers
    def _classify(self, text):
        if "Error" in text or "Limitation" in text:
            return "error"
        if text.strip().startswith("---"):
            return "header"
        if "Waiting" in text:
            return "warning"
        if "Fetching" in text:
            return "info"
        return "normal"

    def safe_log(self, text):
        tag = self._classify(text)
        self.root.after(0, self._log_static, text, tag)

    def _log_static(self, text, tag):
        self.console.configure(state="normal")
        self.console.insert("end", text, tag)
        self.console.see("end")
        self.console.configure(state="disabled")

    def _clear_console(self):
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

    # ---------------------------------------------------- run logic
    def start_analysis(self):
        if self._running:
            return

        symbol = self.symbol_var.get().strip().upper()
        if not symbol:
            self._log_static("⚠ Please enter a stock symbol (e.g. AAPL) first.\n", "warning")
            return
        self.symbol_var.set(symbol)

        # This is the only "input wiring" added: it updates the same
        # stock_api_parameters dict your original code already reads from.
        stock_api_parameters["symbol"] = symbol

        self._running = True
        self.run_btn.configure(state="disabled", text="Running...")
        self.progress.start(12)
        self.status_var.set(f"Running analysis for {symbol}...")
        self._clear_console()
        self._log_static(f"=== Starting analysis for {symbol} ===\n\n", "header")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        old_stdout = sys.stdout
        sys.stdout = ConsoleRedirector(self)
        try:
            run_original_logic()
        except Exception as e:
            self.safe_log(f"\nUnexpected error: {e}\n")
        finally:
            sys.stdout = old_stdout
            self.root.after(0, self._on_finish)

    def _on_finish(self):
        self._running = False
        self.run_btn.configure(state="normal", text="▶  Run Analysis")
        self.progress.stop()
        self.status_var.set("Done — ready for next run")


if __name__ == "__main__":
    root = tk.Tk()
    app = StockNewsApp(root)
    root.mainloop()