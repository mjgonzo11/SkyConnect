"""Run the SkyConnect operations desktop client with Tkinter."""

import tkinter as tk
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
from tkinter import ttk
from typing import Callable
from zoneinfo import ZoneInfo

from skyconnect.config import Settings
from skyconnect.desktop.api import ApiError, OperationsApi
from skyconnect.desktop.model import summary, visible_flights

NAVY = "#102944"
LIGHT = "#f3f6f9"
MIAMI = ZoneInfo("America/New_York")
COLUMNS = {
    "flight_number": "Flight",
    "origin_code": "Origin",
    "destination_code": "Destination",
    "scheduled_departure_utc": "Scheduled departure",
    "gate": "Gate",
    "status": "Status",
}


class OperationsWindow:
    def __init__(self, root: tk.Tk, api: OperationsApi):
        self.root = root
        self.api = api
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.flights: list[dict] = []
        self.sort_key = "scheduled_departure_utc"
        self.descending = False
        self.query = tk.StringVar(root)
        self.status = tk.StringVar(root, "All statuses")
        self.message = tk.StringVar(root, "Sign in to load Miami flights.")
        self.totals = tk.StringVar(root)

        root.title("SkyConnect | Miami Operations")
        root.geometry("940x610")
        root.minsize(730, 475)
        root.configure(background=LIGHT)
        root.protocol("WM_DELETE_WINDOW", self.close)
        ttk.Style(root).configure("Board.Treeview", rowheight=28)
        banner = tk.Label(root, text="SkyConnect   |   Miami International · MIA",
                          background=NAVY, foreground="white", anchor="w", padx=22,
                          pady=16, font=("Segoe UI", 15, "bold"))
        banner.pack(fill="x")
        wrapper = ttk.Frame(root, padding=22)
        wrapper.pack(fill="both", expand=True)
        ttk.Label(wrapper, text="Operations flight board", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(wrapper, text="Fictional Miami hub data · Times shown in Miami local time").pack(anchor="w", pady=(3, 15))
        self.create_login(wrapper)
        self.create_board(wrapper)
        self.message_label = ttk.Label(wrapper, textvariable=self.message, wraplength=670)
        self.message_label.pack(anchor="w", pady=8)
        ttk.Label(wrapper, text="Flight edits, manual overrides and offline drafts are planned.").pack(anchor="w")

    def create_login(self, wrapper: ttk.Frame) -> None:
        self.login_frame = ttk.Frame(wrapper)
        self.login_frame.pack(fill="x")
        ttk.Label(self.login_frame, text="Username").grid(row=0, column=0, sticky="w")
        self.username = ttk.Entry(self.login_frame, width=26)
        self.username.grid(row=1, column=0, padx=(0, 14))
        ttk.Label(self.login_frame, text="Password").grid(row=0, column=1, sticky="w")
        self.password = ttk.Entry(self.login_frame, width=26, show="*")
        self.password.grid(row=1, column=1, padx=(0, 14))
        self.sign_in = ttk.Button(self.login_frame, text="Sign in", command=self.login)
        self.sign_in.grid(row=1, column=2)
        self.password.bind("<Return>", lambda _event: self.sign_in.invoke())
        self.username.focus_set()

    def create_board(self, wrapper: ttk.Frame) -> None:
        self.board = ttk.Frame(wrapper)
        controls = ttk.Frame(self.board)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Label(controls, text="Search").pack(side="left")
        ttk.Entry(controls, textvariable=self.query, width=20).pack(side="left", padx=(6, 12))
        ttk.Label(controls, text="Status").pack(side="left")
        ttk.Combobox(
            controls, textvariable=self.status, state="readonly", width=14,
            values=("All statuses", "scheduled", "delayed", "cancelled", "departed", "arrived"),
        ).pack(side="left", padx=(6, 12))
        self.refresh_button = ttk.Button(controls, text="Refresh", command=self.refresh)
        self.refresh_button.pack(side="left")
        self.logout_button = ttk.Button(controls, text="Sign out", command=self.logout)
        self.logout_button.pack(side="right")
        ttk.Label(self.board, textvariable=self.totals).pack(anchor="w", pady=(0, 8))
        table = ttk.Frame(self.board)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=tuple(COLUMNS), show="headings", style="Board.Treeview")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        for column, title in COLUMNS.items():
            self.tree.heading(column, text=title, command=lambda key=column: self.sort(key))
            self.tree.column(column, width=175 if column == "scheduled_departure_utc" else 88)
        for variable in (self.query, self.status):
            variable.trace_add("write", lambda *_: self.render())

    def submit(self, operation: Callable, on_success: Callable) -> None:
        for button in (self.sign_in, self.refresh_button, self.logout_button):
            button.state(["disabled"])
        self.message.set("Contacting SkyConnect…")
        future = self.executor.submit(operation)
        self.root.after(40, self.finish, future, on_success)

    def finish(self, future: Future, on_success: Callable) -> None:
        if not future.done():
            self.root.after(40, self.finish, future, on_success)
            return
        for button in (self.sign_in, self.refresh_button, self.logout_button):
            button.state(["!disabled"])
        try:
            result = future.result()
        except ApiError as error:
            if error.status in (401, 403):
                self.show_login()
            suffix = " Showing last retrieved flights." if self.flights else ""
            self.message.set(f"{error}{suffix}")
        else:
            on_success(result)

    def login(self) -> None:
        username, password = self.username.get(), self.password.get()
        self.password.delete(0, tk.END)
        if not username or not password:
            self.message.set("Enter your username and password.")
            return
        self.submit(lambda: self.api.login(username, password), self.show_board)

    def show_board(self, _result: None) -> None:
        self.login_frame.pack_forget()
        self.board.pack(fill="both", expand=True, before=self.message_label)
        self.refresh()

    def refresh(self) -> None:
        self.submit(self.api.flights, self.update_flights)

    def update_flights(self, flights: list[dict]) -> None:
        self.flights = flights
        self.render()
        self.message.set("Flight board refreshed.")

    def sort(self, key: str) -> None:
        self.descending = not self.descending if self.sort_key == key else False
        self.sort_key = key
        self.render()

    def render(self) -> None:
        flights = visible_flights(self.flights, self.query.get(), self.status.get(), self.sort_key, self.descending)
        self.totals.set(summary(flights, len(self.flights)))
        self.tree.delete(*self.tree.get_children())
        for row in flights:
            departure = datetime.fromisoformat(row["scheduled_departure_utc"]).astimezone(MIAMI)
            self.tree.insert("", "end", values=(
                row["flight_number"], row["origin_code"], row["destination_code"],
                departure.strftime("%b %d %H:%M %Z"), row["gate"] or "—", row["status"],
            ))

    def logout(self) -> None:
        self.show_login()
        self.submit(self.api.logout, lambda _: self.message.set("Signed out."))

    def show_login(self) -> None:
        self.flights = []
        self.render()
        self.board.pack_forget()
        self.login_frame.pack(fill="x", before=self.message_label)

    def close(self) -> None:
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    OperationsWindow(root, OperationsApi(Settings.from_environment().private_api_url))
    root.mainloop()


if __name__ == "__main__":
    main()
