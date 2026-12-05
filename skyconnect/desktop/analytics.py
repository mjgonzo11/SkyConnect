"""Miami historical dashboard using the existing authenticated Operations API."""

import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import filedialog, ttk
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from skyconnect.reporting.metrics import METRICS, daily_csv

LABELS = {
    "flight_status_updates": "Flight status updates",
    "delay_events": "Delay events",
    "distinct_delayed_flights": "Distinct delayed flights",
    "cancellation_events": "Cancellation events",
    "crew_assignment_creations": "Crew assignments created",
    "crew_reassignments": "Crew reassignments",
    "staffing_shortage_events": "Staffing shortage events",
    "crew_rest_warnings": "Crew rest warnings",
    "crew_concerns_reported": "Crew concerns reported",
    "scheduling_issues_resolved": "Scheduling issues resolved",
}
CHART_METRICS = ("delay_events", "cancellation_events", "staffing_shortage_events", "crew_rest_warnings")


class AnalyticsWindow:
    def __init__(self, owner, display_time):
        self.owner = owner
        self.display_time = display_time
        self.window = tk.Toplevel(owner.root)
        self.window.title("SkyConnect | Miami historical analytics")
        self.window.geometry("1000x650")
        self.window.minsize(750, 550)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.snapshot = None
        self.feedback = tk.StringVar(self.window)
        self.freshness = tk.StringVar(self.window, "Choose an inclusive date range.")
        today = datetime.now(ZoneInfo("America/New_York")).date()
        self.start = tk.StringVar(self.window, (today - timedelta(days=6)).isoformat())
        self.end = tk.StringVar(self.window, today.isoformat())
        base = ttk.Frame(self.window, padding=16)
        base.pack(fill="both", expand=True)
        ttk.Label(base, text="Historical analytics · Miami (MIA)", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(base, text="Reporting dates follow event occurrence in Miami time.").pack(anchor="w")
        controls = ttk.Frame(base)
        controls.pack(fill="x", pady=8)
        for label, value in (("Start (YYYY-MM-DD)", self.start), ("End", self.end)):
            ttk.Label(controls, text=label).pack(side="left", padx=(0, 4))
            ttk.Entry(controls, textvariable=value, width=13).pack(side="left", padx=(0, 10))
        ttk.Button(controls, text="Refresh report", command=self.refresh).pack(side="left")
        ttk.Button(controls, text="Save displayed CSV", command=self.save).pack(side="left", padx=6)
        ttk.Label(base, textvariable=self.freshness, wraplength=710, justify="left").pack(anchor="w", pady=(0, 4))
        ttk.Label(base, textvariable=self.feedback, wraplength=710, justify="left").pack(anchor="w", pady=(0, 5))
        cards = ttk.Frame(base)
        cards.pack(fill="x")
        self.cards = {}
        for index, name in enumerate(METRICS):
            value = tk.StringVar(self.window, "—")
            self.cards[name] = value
            label = ttk.Label(cards, textvariable=value, wraplength=140, justify="left", padding=(3, 4))
            label.grid(row=index // 5, column=index % 5, sticky="nw")
            cards.columnconfigure(index % 5, weight=1)
        chart = ttk.LabelFrame(base, text="Selected event totals", padding=6)
        chart.pack(fill="x", pady=8)
        self.bars = {}
        for index, name in enumerate(CHART_METRICS):
            ttk.Label(chart, text=LABELS[name]).grid(row=index, column=0, sticky="w", padx=(0, 8))
            bar = ttk.Progressbar(chart, mode="determinate")
            bar.grid(row=index, column=1, sticky="ew")
            self.bars[name] = bar
        chart.columnconfigure(1, weight=1)
        grid = ttk.Frame(base)
        grid.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(grid, columns=("event_local_date", *METRICS), show="headings", height=6)
        vertical = ttk.Scrollbar(grid, command=self.tree.yview)
        horizontal = ttk.Scrollbar(grid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)
        for column in ("event_local_date", *METRICS):
            self.tree.heading(column, text=LABELS.get(column, "Miami event date"))
            self.tree.column(column, width=165, minwidth=130)
        self.refresh()

    def refresh(self):
        if self.owner.pending:
            self.feedback.set("Another request is in progress. Try Refresh report again.")
            return
        self.feedback.set("Retrieving historical report…")
        query = urlencode({"start": self.start.get().strip(), "end": self.end.get().strip()})
        self.owner.submit(
            lambda: self.owner.api.request(f"/api/v1/ops/reports/daily?{query}"), self.render, self.failed,
        )

    def render(self, payload):
        if not self.window.winfo_exists():
            return
        self.snapshot = payload
        status = payload["status"]
        current = status["source_coverage"]
        last_success = self.display_time(status["last_success_at_utc"]) if status["ever_exported"] else "Never exported"
        latest = status["latest_run"]["status"] if status["latest_run"] else "none"
        awaiting = [current[field] if current[field] is not None else "unknown"
                    for field in ("awaiting_export", "awaiting_publication")]
        self.freshness.set(
            f"Last successful export: {last_success} · Watermark {status['watermark']} · Latest run: {latest}\n"
            f"Historical events: {status['historical_events']} · Rejected: {status['rejected_events']} · "
            f"Awaiting export: {awaiting[0]} · Awaiting publication: {awaiting[1]}"
        )
        self.feedback.set(f"Displayed range: {payload['start']} to {payload['end']}")
        maximum = max(1, *(payload["metrics"][name] for name in CHART_METRICS))
        for name, value in payload["metrics"].items():
            self.cards[name].set(f"{value}  {LABELS[name]}")
            if name in self.bars:
                self.bars[name].configure(maximum=maximum, value=value)
        self.tree.delete(*self.tree.get_children())
        for row in payload["days"]:
            self.tree.insert("", "end", values=(row["event_local_date"], *(row[name] for name in METRICS)))

    def failed(self, error):
        if self.window.winfo_exists():
            suffix = ""
            if self.snapshot:
                suffix = f" Showing the last retrieved range {self.snapshot['start']} to {self.snapshot['end']}."
            self.feedback.set(f"{error}{suffix}")

    def save(self):
        snapshot = self.snapshot
        if not snapshot or (self.start.get().strip(), self.end.get().strip()) != (
            snapshot["start"], snapshot["end"],
        ):
            self.feedback.set("Refresh this date range before saving a CSV.")
            return
        name = f"mia-{snapshot['start']}-{snapshot['end']}.csv"
        destination = filedialog.asksaveasfilename(
            parent=self.window, initialdir=Path.home(), initialfile=name,
            defaultextension=".csv", filetypes=[("CSV report", "*.csv")],
        )
        if not destination:
            return
        try:
            Path(destination).write_text(daily_csv(snapshot["days"]), encoding="utf-8-sig", newline="")
        except OSError:
            self.feedback.set("Could not save the CSV. Choose a writable destination.")
        else:
            self.feedback.set("Saved the displayed Miami report.")

    def close(self):
        self.owner.analytics_window = None
        self.window.destroy()
