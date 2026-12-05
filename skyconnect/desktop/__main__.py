"""Run the SkyConnect operations desktop client with Tkinter."""

import tkinter as tk
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
from tkinter import ttk
from typing import Callable
from uuid import uuid4
from zoneinfo import ZoneInfo

from skyconnect.config import Settings
from skyconnect.desktop.analytics import AnalyticsWindow
from skyconnect.desktop.api import ApiError, OperationsApi
from skyconnect.desktop.crew import CrewWindow
from skyconnect.desktop.model import summary, visible_flights
from skyconnect.desktop.notifications import NotificationWindow

NAVY = "#102944"
LIGHT = "#f3f6f9"
MIAMI = ZoneInfo("America/New_York")
COLUMNS = {
    "flight_number": "Flight",
    "origin_code": "Origin",
    "destination_code": "Destination",
    "scheduled_departure_utc": "Scheduled departure",
    "estimated_departure_utc": "Estimated departure",
    "gate": "Gate",
    "status": "Status",
    "confirmed_at_utc": "Last confirmed update",
}


def display_time(value: str | None) -> str:
    if not value:
        return "—"
    return datetime.fromisoformat(value).astimezone(MIAMI).strftime("%b %d %H:%M:%S %Z")


class OperationsWindow:
    def __init__(self, root: tk.Tk, api: OperationsApi, refresh_seconds: int = 5):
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
        self.retrieval = tk.StringVar(root)
        self.pending = False
        self.notification_window = None
        self.analytics_window = None
        self.signed_in = False
        self.refresh_ms = refresh_seconds * 1000

        root.title("SkyConnect | Miami Operations")
        root.geometry("1150x610")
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
        ttk.Label(wrapper, text="Gate changes are outside this workspace.").pack(anchor="w")
        root.after(self.refresh_ms, self.poll)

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
        self.edit_button = ttk.Button(controls, text="Update selected flight", command=self.edit)
        self.edit_button.pack(side="left", padx=6)
        self.crew_window = None
        self.crew_button = ttk.Button(controls, text="Crew scheduling", command=self.open_crew)
        self.crew_button.pack(side="left", padx=6)
        self.notification_button = ttk.Button(controls, text="Notifications", command=self.open_notifications)
        self.notification_button.pack(side="left")
        self.analytics_button = ttk.Button(controls, text="Analytics", command=self.open_analytics)
        self.analytics_button.pack(side="left", padx=6)
        self.logout_button = ttk.Button(controls, text="Sign out", command=self.logout)
        self.logout_button.pack(side="right")
        ttk.Label(self.board, textvariable=self.totals).pack(anchor="w", pady=(0, 8))
        ttk.Label(self.board, textvariable=self.retrieval).pack(anchor="w", pady=(0, 8))
        table = ttk.Frame(self.board)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=tuple(COLUMNS), show="headings", style="Board.Treeview", selectmode="browse")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        for column, title in COLUMNS.items():
            self.tree.heading(column, text=title, command=lambda key=column: self.sort(key))
            self.tree.column(column, width=165 if column.endswith("_utc") else 81)
        for variable in (self.query, self.status):
            variable.trace_add("write", lambda *_: self.render())

    def submit(self, operation: Callable, on_success: Callable, on_error: Callable | None = None) -> None:
        if self.pending:
            return
        self.pending = True
        for button in (self.sign_in, self.refresh_button, self.logout_button, self.edit_button,
                       self.crew_button, self.notification_button, self.analytics_button):
            button.state(["disabled"])
        self.message.set("Contacting SkyConnect…")
        future = self.executor.submit(operation)
        self.root.after(40, self.finish, future, on_success, on_error)

    def finish(self, future: Future, on_success: Callable, on_error: Callable | None) -> None:
        if not future.done():
            self.root.after(40, self.finish, future, on_success, on_error)
            return
        self.pending = False
        for button in (self.sign_in, self.refresh_button, self.logout_button, self.edit_button,
                       self.crew_button, self.notification_button, self.analytics_button):
            button.state(["!disabled"])
        try:
            result = future.result()
        except ApiError as error:
            if error.status in (401, 403):
                self.show_login()
            suffix = " Showing last retrieved flights." if self.flights else ""
            self.message.set(f"{error}{suffix}")
            if on_error:
                on_error(error)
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
        self.signed_in = True
        self.login_frame.pack_forget()
        self.board.pack(fill="both", expand=True, before=self.message_label)
        self.refresh()

    def refresh(self) -> None:
        self.submit(self.api.flights, self.update_flights)

    def poll(self) -> None:
        if self.signed_in and self.root.grab_current() is None:
            self.refresh()
        self.root.after(self.refresh_ms, self.poll)

    def update_flights(self, flights: list[dict]) -> None:
        self.flights = flights
        self.render()
        self.retrieval.set("Last retrieved " + display_time(datetime.now(MIAMI).isoformat()))
        self.message.set("Flight board refreshed.")

    def sort(self, key: str) -> None:
        self.descending = not self.descending if self.sort_key == key else False
        self.sort_key = key
        self.render()

    def render(self) -> None:
        flights = visible_flights(self.flights, self.query.get(), self.status.get(), self.sort_key, self.descending)
        self.totals.set(summary(flights, len(self.flights)))
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for row in flights:
            self.tree.insert("", "end", iid=row["id"], values=(
                row["flight_number"], row["origin_code"], row["destination_code"],
                display_time(row["scheduled_departure_utc"]), display_time(row["estimated_departure_utc"]),
                row["gate"] or "—", row["status"], display_time(row["confirmed_at_utc"]),
            ))
        if selected and self.tree.exists(selected[0]):
            self.tree.selection_set(selected[0])

    def edit(self) -> None:
        selected = self.tree.selection()
        if not selected:
            self.message.set("Select a flight to update.")
            return
        flight = next(row for row in self.flights if row["id"] == selected[0])
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Update {flight['flight_number']}")
        dialog.transient(self.root)
        dialog.grab_set()
        form = ttk.Frame(dialog, padding=18)
        form.pack(fill="both", expand=True)
        ttk.Label(form, text=f"Confirmed status: {flight['status']} · version {flight['version']}").pack(anchor="w")
        status = tk.StringVar(dialog, flight["status"])
        ttk.Combobox(form, state="readonly", textvariable=status,
                     values=("scheduled", "delayed", "cancelled", "departed", "arrived")).pack(fill="x", pady=6)
        ttk.Label(form, text="Delayed departure (ISO 8601 with offset, e.g. 2026-12-10T15:30:00Z)").pack(anchor="w")
        estimate = ttk.Entry(form)
        estimate.insert(0, flight["estimated_departure_utc"] or "")
        estimate.pack(fill="x", pady=6)
        ttk.Label(form, text="Reason for update").pack(anchor="w")
        reason = ttk.Entry(form)
        reason.pack(fill="x", pady=6)
        feedback = tk.StringVar(dialog)
        ttk.Label(form, textvariable=feedback, wraplength=430).pack(anchor="w")
        last_fields = None
        request_id = None

        def save() -> None:
            nonlocal last_fields, request_id
            fields = (status.get(), estimate.get().strip() if status.get() == "delayed" else "", reason.get().strip())
            if fields != last_fields:
                request_id, last_fields = str(uuid4()), fields
            command = {
                "request_id": request_id, "expected_version": flight["version"],
                "status": fields[0], "estimated_departure_utc": fields[1] or None, "reason": fields[2],
            }
            if not fields[2] or (fields[0] == "delayed" and not fields[1]):
                feedback.set("Enter a reason and, for a delay, a departure estimate.")
                return
            submit_button.state(["disabled"])
            feedback.set("Waiting for server confirmation…")
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)

            def failed(error: ApiError) -> None:
                feedback.set(f"{error} No change is confirmed in this window.")
                submit_button.state(["!disabled"])
                dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

            def confirmed(result: dict) -> None:
                dialog.destroy()
                confirmed_state = result["flight"]
                notice = f"{flight['flight_number']} update confirmed (version {confirmed_state['version']})."
                if not result["duplicate"]:
                    flight.update(confirmed_state)
                    self.render()

                def refreshed(rows: list[dict]) -> None:
                    self.update_flights(rows)
                    self.message.set(notice)

                self.submit(
                    self.api.flights, refreshed,
                    lambda error: self.message.set(f"{notice} Board refresh failed. {error}"),
                )

            self.submit(lambda: self.api.update_flight(flight["id"], command), confirmed, failed)

        submit_button = ttk.Button(form, text="Submit update", command=save)
        submit_button.pack(anchor="e", pady=(6, 0))

    def logout(self) -> None:
        self.show_login()
        self.submit(self.api.logout, lambda _: self.message.set("Signed out."),
                    lambda _: self.message.set("Signed out locally. Server sign-out could not be confirmed."))

    def open_crew(self) -> None:
        if self.crew_window is None:
            self.crew_window = CrewWindow(self)
        else:
            self.crew_window.window.lift()

    def open_notifications(self) -> None:
        if self.notification_window is None:
            self.notification_window = NotificationWindow(self, display_time)
        else:
            self.notification_window.window.lift()

    def open_analytics(self) -> None:
        if self.analytics_window is None:
            self.analytics_window = AnalyticsWindow(self, display_time)
        else:
            self.analytics_window.window.lift()

    def show_login(self) -> None:
        if self.crew_window is not None:
            self.crew_window.close()
        if self.analytics_window is not None:
            self.analytics_window.close()
        if self.notification_window is not None:
            self.notification_window.close()
        self.signed_in = False
        self.flights = []
        self.retrieval.set("")
        self.render()
        self.board.pack_forget()
        self.login_frame.pack(fill="x", before=self.message_label)

    def close(self) -> None:
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    settings = Settings.from_environment()
    OperationsWindow(root, OperationsApi(settings.private_api_url), settings.refresh_seconds)
    root.mainloop()


if __name__ == "__main__":
    main()
