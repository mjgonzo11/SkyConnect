"""Operations notification window using the desktop's background HTTP runner."""

import tkinter as tk
from tkinter import ttk


class NotificationWindow:
    def __init__(self, owner, display_time):
        self.owner = owner
        self.format_time = display_time
        self.window = tk.Toplevel(owner.root)
        self.window.title("SkyConnect | Operations notifications")
        self.window.geometry("790x500")
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.records = {}
        self.last = None
        self.timer = None
        self.feedback = tk.StringVar(self.window)
        self.detail = tk.StringVar(self.window)
        wrapper = ttk.Frame(self.window, padding=16)
        wrapper.pack(fill="both", expand=True)
        ttk.Label(wrapper, text="Operations notifications", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        buttons = ttk.Frame(wrapper)
        buttons.pack(fill="x", pady=8)
        ttk.Button(buttons, text="Refresh", command=self.refresh).pack(side="left")
        ttk.Button(buttons, text="Mark as read", command=self.mark).pack(side="left", padx=6)
        ttk.Label(wrapper, textvariable=self.feedback, wraplength=730).pack(anchor="w", pady=(0, 8))
        frame = ttk.Frame(wrapper)
        frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(frame, columns=("Unread", "Flight", "Notification", "Event time"),
                                  show="headings", selectmode="browse")
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        for column, width in (("Unread", 65), ("Flight", 65), ("Notification", 300), ("Event time", 160)):
            self.table.heading(column, text=column)
            self.table.column(column, width=width)
        self.table.bind("<<TreeviewSelect>>", self.select)
        ttk.Label(wrapper, textvariable=self.detail, wraplength=730).pack(anchor="w", pady=(8, 0))
        self.poll()

    def select(self, _event=None):
        selected = self.table.selection()
        self.detail.set(self.records[selected[0]]["message"] if selected else "")

    def render(self, payload):
        if not self.window.winfo_exists():
            return
        selected = self.table.selection()
        self.records = {str(row["id"]): row for row in payload["notifications"]}
        self.table.delete(*self.table.get_children())
        for key, row in self.records.items():
            self.table.insert("", "end", iid=key, values=(
                "" if row["read"] else "Unread", row["flight_number"], row["title"],
                self.format_time(row["occurred_at_utc"]),
            ))
        if selected and selected[0] in self.records:
            self.table.selection_set(selected[0])
        self.select()
        self.last = self.format_time(payload["retrieved_at_utc"])
        unread = sum(not row["read"] for row in self.records.values())
        self.feedback.set(f"{unread} unread in latest {len(self.records)} · Last retrieved {self.last}")

    def failed(self, error):
        if self.window.winfo_exists():
            self.feedback.set(f"{error}" + (f" Showing notifications retrieved {self.last}." if self.last else ""))

    def refresh(self, mark_id=None):
        def get():
            if mark_id is not None:
                self.owner.api.request(f"/api/v1/ops/notifications/{mark_id}/read", method="POST")
            return self.owner.api.request("/api/v1/ops/notifications")

        if not self.owner.pending:
            self.owner.submit(get, self.render, self.failed)

    def mark(self):
        selected = self.table.selection()
        if selected:
            self.refresh(int(selected[0]))
        else:
            self.feedback.set("Select a notification to mark as read.")

    def poll(self):
        if self.owner.root.grab_current() is None:
            self.refresh()
        self.timer = self.window.after(self.owner.refresh_ms, self.poll)

    def close(self):
        if self.timer is not None:
            self.window.after_cancel(self.timer)
        self.owner.notification_window = None
        self.window.destroy()
