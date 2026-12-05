"""Operations crew scheduling workspace using the existing background HTTP runner."""

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, simpledialog, ttk
from uuid import uuid4


@dataclass
class ReassignmentDraft:
    flight_id: str
    flight_number: str
    slot_id: str
    crew_id: str
    reason: str
    revision: int
    previous_crew_id: str | None
    proposed_name: str
    attempted: dict | None = None

    def command(self, revision):
        if self.attempted is None:
            self.attempted = {
                "request_id": str(uuid4()), "expected_revision": revision,
                "slot_id": self.slot_id, "crew_id": self.crew_id, "reason": self.reason,
            }
        return self.attempted


class CrewWindow:
    def __init__(self, owner):
        self.owner = owner
        self.window = tk.Toplevel(owner.root)
        self.window.title("SkyConnect | Miami Crew Scheduling")
        self.window.geometry("1050x670")
        self.window.minsize(850, 580)
        self.window.transient(owner.root)
        self.window.grab_set()
        self.board = None
        self.retry = None
        self.draft = None
        self.stale = False
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.draft_status = tk.StringVar(self.window)
        self.feedback = tk.StringVar(self.window, "Select a Miami flight.")
        self.staffing = tk.StringVar(self.window)
        self.proposed_duty = tk.StringVar(self.window)
        self.revised_review = tk.StringVar(self.window)
        self.flights = {f"{row['flight_number']} · {row['status']}": row["id"] for row in owner.flights}
        wrapper = ttk.Frame(self.window, padding=16)
        wrapper.pack(fill="both", expand=True)
        tk.Label(wrapper, text="SkyConnect  |  Miami crew scheduling", bg="#102944", fg="white",
                 anchor="w", padx=12, pady=8).pack(fill="x")
        controls = ttk.Frame(wrapper)
        controls.pack(fill="x", pady=8)
        self.flight = ttk.Combobox(controls, values=tuple(self.flights), state="readonly", width=25)
        self.flight.pack(side="left")
        self.flight.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        ttk.Button(controls, text="Refresh", command=self.refresh).pack(side="left", padx=6)
        ttk.Button(controls, text="Auto schedule", command=self.auto).pack(side="left")
        ttk.Label(wrapper, textvariable=self.draft_status, wraplength=820).pack(anchor="w")
        ttk.Label(wrapper, textvariable=self.staffing).pack(anchor="w")
        ttk.Label(wrapper, textvariable=self.proposed_duty).pack(anchor="w")
        ttk.Label(wrapper, textvariable=self.revised_review, foreground="#8b3712",
                  wraplength=780, justify="left").pack(anchor="w")
        ttk.Label(wrapper, textvariable=self.feedback, wraplength=820).pack(anchor="w", pady=(0, 6))
        self.slots = self.table(wrapper, ("Slot", "Qualification", "Confirmed crew", "Confirmed duty (UTC)", "Warnings"), 4)
        for column, width in zip(self.slots["columns"], (115, 105, 155, 165, 230), strict=True):
            self.slots.column(column, width=width)
        self.slots.bind("<<TreeviewSelect>>", lambda _event: self.show_candidates())
        tabs = ttk.Notebook(wrapper)
        tabs.pack(fill="both", expand=True, pady=(8, 0))
        candidates = ttk.Frame(tabs, padding=6)
        issues = ttk.Frame(tabs, padding=6)
        tabs.add(candidates, text="Eligibility and availability")
        tabs.add(issues, text="Scheduling issues")
        ttk.Button(candidates, text="Assign selected candidate", command=self.assign).pack(anchor="w")
        ttk.Button(candidates, text="Save offline draft", command=self.save_draft).pack(anchor="w")
        ttk.Button(candidates, text="Review and submit draft", command=self.submit_draft).pack(anchor="w")
        ttk.Button(candidates, text="Discard draft", command=self.discard_draft).pack(anchor="w")
        self.candidates = self.table(candidates, ("Candidate", "Eligibility", "Prior duty hours"), 5)
        self.candidates.bind("<<TreeviewSelect>>", lambda _event: self.show_candidate_detail())
        self.detail = tk.StringVar(self.window)
        ttk.Label(candidates, textvariable=self.detail, wraplength=800, justify="left").pack(anchor="w")
        issue_controls = ttk.Frame(issues)
        issue_controls.pack(fill="x")
        for state in ("acknowledged", "resolved"):
            ttk.Button(issue_controls, text="Acknowledge" if state == "acknowledged" else "Resolve",
                       command=lambda target=state: self.review(target)).pack(side="left", padx=(0, 6))
        self.issues = self.table(issues, ("State", "Slot", "Issue", "Review note"), 6)
        self.issues.column("Issue", width=570)
        self.issues.column("Slot", width=170)
        self.issues.column("State", width=120)
        if self.flights:
            self.flight.current(0)
            self.refresh()

    def close(self):
        self.draft = None
        self.update_draft_status()
        self.board = None
        self.retry = None
        self.owner.crew_window = None
        self.window.destroy()

    @staticmethod
    def table(parent, columns, height):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
        vertical = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=table.xview)
        table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        table.pack(fill="both", expand=True)
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=185)
        return table

    def run(self, path, body=None, message="Crew board refreshed.", *, draft_submission=False):
        if self.owner.pending:
            self.feedback.set("A request is already in progress.")
            return
        self.flight.configure(state="disabled")
        self.feedback.set("Waiting for server confirmation…" if body else "Retrieving crew board…")
        url = f"/api/v1/ops/flights/{self.flights[self.flight.get()]}/crew{path}"

        def succeeded(payload):
            if self.owner.crew_window is not self:
                return
            self.flight.configure(state="readonly")
            if draft_submission:
                self.discard_draft()
            if body and payload["duplicate"]:
                self.run("", message="Request already recorded. Latest crew board retrieved.")
                return
            self.stale = False
            self.render(payload["board"] if body else payload)
            self.feedback.set(message)

        def failed(error):
            if self.owner.crew_window is not self:
                return
            self.flight.configure(state="readonly")
            if draft_submission and error.status is not None and error.status < 500:
                self.draft.attempted = None
            self.stale = True
            self.update_draft_status()
            self.feedback.set(f"{error} Last retrieved staffing is stale. Refresh before submitting a draft.")

        self.owner.submit(lambda: self.owner.api.request(
            url, method="POST" if body else "GET", payload=body,
        ), succeeded, failed)

    def refresh(self):
        if self.flight.get() not in self.flights or self.owner.pending:
            return
        if self.draft and self.flights[self.flight.get()] != self.draft.flight_id:
            self.flight.current(list(self.flights.values()).index(self.draft.flight_id))
            self.feedback.set("Review or discard the draft before changing flights.")
            return
        if self.board and self.board["flight_id"] != self.flights[self.flight.get()]:
            self.board = None
            self.staffing.set("")
            self.proposed_duty.set("")
            self.revised_review.set("")
            for table in (self.slots, self.candidates, self.issues):
                table.delete(*table.get_children())
            self.detail.set("")
        self.run("")

    def render(self, board):
        self.board = board
        self.staffing.set(f"{board['flight_number']} · {board['staffing']} · {board['filled']}/{len(board['slots'])} slots"
                          + ("" if board["eligible"] else " · Flight is closed to scheduling"))
        self.proposed_duty.set(f"Proposed duty (UTC): {' to '.join(board['duty'])}")
        review = {}
        for slot in board["slots"]:
            for reason in slot["revised_conflicts"]:
                review.setdefault(reason, []).append(slot["display_name"])
        self.revised_review.set(
            "Review required for proposed duty: " + " ".join(
                f"{', '.join(names)}: {reason}" for reason, names in review.items()
            ) if review else ""
        )
        self.slots.delete(*self.slots.get_children())
        self.issues.delete(*self.issues.get_children())
        for slot in board["slots"]:
            label = f"{slot['crew_role'].replace('_', ' ')} {slot['slot_number']}"
            duty = (" to ".join(value[5:16].replace("T", " ") for value in
                                (slot["starts_at_utc"], slot["ends_at_utc"]))
                    if slot["assignment_id"] else "—")
            warnings = [("Confirmed and proposed: " if reason in slot["revised_conflicts"] else
                         "Confirmed: ") + reason for reason in slot["warnings"]]
            if slot["revised_conflicts"]:
                warnings.insert(0, "Proposed duty: review required.")
            self.slots.insert("", "end", iid=slot["id"], values=(
                label, slot["qualification_code"], slot["display_name"] or "Unfilled", duty, " ".join(warnings),
            ))
        for issue in board["issues"]:
            self.issues.insert("", "end", iid=issue["id"], values=(
                issue["state"], issue["slot_id"], issue["detail"], issue["review_note"] or "",
            ))
        self.show_candidates()
        self.update_draft_status()

    def selected_slot(self):
        selected = self.slots.selection()
        if selected and self.board:
            return next((slot for slot in self.board["slots"] if slot["id"] == selected[0]), None)
        return None

    def show_candidates(self):
        self.candidates.delete(*self.candidates.get_children())
        self.detail.set("Select a slot, then a candidate for reasons and availability.")
        slot = self.selected_slot()
        if slot:
            for candidate in slot["candidates"]:
                self.candidates.insert("", "end", iid=candidate["id"], values=(
                    candidate["display_name"], "Eligible" if candidate["eligible"] else "Rejected",
                    f"{candidate['workload_seconds'] / 3600:.2f}",
                ))

    def show_candidate_detail(self):
        slot, selected = self.selected_slot(), self.candidates.selection()
        if slot and selected:
            candidate = next(item for item in slot["candidates"] if item["id"] == selected[0])
            windows = "; ".join(f"{row['starts_at_utc']} to {row['ends_at_utc']}" for row in candidate["availability"])
            reasons = " ".join(candidate["reasons"]) or "Eligible under the prototype policies."
            self.detail.set(f"{candidate['id']} · {reasons}\nAvailability (UTC): {windows or 'none recorded'}")

    def mutate(self, path, fields, message):
        if not self.board or self.owner.pending:
            self.feedback.set("Retrieve a crew board first and wait for outstanding requests.")
            return
        key = (self.board["flight_id"], self.board["revision"], path, fields)
        if self.retry is None or self.retry[0] != key:
            self.retry = (key, str(uuid4()))
        self.run(path, {"request_id": self.retry[1], "expected_revision": self.board["revision"], **fields}, message)

    def auto(self):
        self.mutate("/schedule", {}, "Scheduling run confirmed. Review staffing and unresolved issues.")

    def assign(self):
        slot, candidate = self.selected_slot(), self.candidates.selection()
        if not slot or not candidate:
            self.feedback.set("Select a slot and a candidate.")
            return
        reason = simpledialog.askstring("Confirm assignment", "Reason for assignment or reassignment:", parent=self.window)
        if reason and reason.strip():
            self.mutate("/assignments", {"slot_id": slot["id"], "crew_id": candidate[0],
                                         "reason": reason.strip()}, "Assignment confirmed.")

    def save_draft(self):
        if self.owner.pending or not self.stale or not self.board:
            self.feedback.set("To save a draft, use a previously loaded board after a failed refresh.")
            return
        if self.draft:
            self.feedback.set("Review or discard the existing draft first.")
            return
        slot, selected = self.selected_slot(), self.candidates.selection()
        if not slot or not selected:
            self.feedback.set("Select a slot and a proposed crew member.")
            return
        candidate = next(item for item in slot["candidates"] if item["id"] == selected[0])
        reason = simpledialog.askstring("Offline draft", "Reason for reassignment:", parent=self.window)
        if reason and reason.strip():
            self.draft = ReassignmentDraft(
                self.board["flight_id"], self.board["flight_number"], slot["id"], candidate["id"],
                reason.strip(), self.board["revision"], slot["crew_id"], candidate["display_name"],
            )
            self.update_draft_status()

    def update_draft_status(self):
        draft = self.draft
        if draft is None:
            self.draft_status.set("")
            return
        slot = self.draft_slot()
        current = (slot["display_name"] or "Unfilled") if slot else "Slot unavailable"
        label = "Stale cached" if self.stale else "Current"
        self.draft_status.set(
            f"Unsubmitted draft | {draft.flight_number} | slot {draft.slot_id} | base revision {draft.revision}\n"
            f"{label} assignment: {current}. Proposed: {draft.proposed_name}. Reason: {draft.reason}"
        )

    def draft_slot(self):
        if not self.draft or not self.board or self.board["flight_id"] != self.draft.flight_id:
            return None
        return next((slot for slot in self.board["slots"] if slot["id"] == self.draft.slot_id), None)

    def discard_draft(self):
        if not self.owner.pending:
            self.draft = None
            self.update_draft_status()

    def submit_draft(self):
        draft, slot = self.draft, self.draft_slot()
        if self.owner.pending or not draft:
            return
        if self.stale or not slot:
            self.feedback.set("Refresh the draft flight and review the current assignment before submitting.")
            return
        revision = self.board["revision"]
        changed = revision != draft.revision or slot["crew_id"] != draft.previous_crew_id
        detail = (
            f"Current assignment: {slot['display_name'] or 'Unfilled'} at revision {revision}.\n"
            f"Proposed: {draft.proposed_name}. Reason: {draft.reason}.\n"
        )
        if draft.attempted:
            detail += "The earlier result is unknown. Retry the original request unchanged?"
        elif changed:
            detail += f"The board changed since revision {draft.revision}. Reconcile and submit against revision {revision}?"
        else:
            detail += "Submit this reassignment for server validation?"
        if messagebox.askyesno("Review crew reassignment", detail, parent=self.window):
            self.run("/assignments", draft.command(revision), "Draft assignment confirmed.", draft_submission=True)

    def review(self, state):
        selected = self.issues.selection()
        if not selected:
            self.feedback.set("Select a scheduling issue.")
            return
        reason = simpledialog.askstring("Review issue", "Review note:", parent=self.window)
        if reason and reason.strip():
            self.mutate("/issues/review", {"issue_id": selected[0], "state": state, "reason": reason.strip()},
                        f"Issue {state}.")
