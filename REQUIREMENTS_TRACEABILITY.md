# Requirements traceability

Reconciled 2026-12-03. Phase 1 implements the data and health foundation only. None of the three workflows is implemented or verified end to end. Coverage labels describe the earlier AI proposal. The owner requires demonstrations of all three workflows. Simulations and proposed diagram-branch deferrals remain visible and require review before a scope reduction.

| Core requirement | Phase 1 implementation | Phase 1 verification boundary |
| --- | --- | --- |
| SC-126913 | Flight instances, statuses, times, version and Miami fixture flights | Status constraint, repeatable seed and rollback. Flight updates, feeds and alerts are pending. |
| SC-145542 | Crew members, qualifications, availability, duty blocks, flight slots and assignments | Active-slot uniqueness and seeded relationships. Scheduling and rest evaluation are pending. |
| SC-145753 | Airport, gate and flight-to-gate data | Gate reference, uniqueness and active assignment constraints. Gate views and legacy seats/connections are pending. |

Independent student verification on 2026-12-03 confirmed the seeded operational relationships, successful integrity checks, no foreign-key violations, and a passing 10-test foundation suite. The health responses establish service availability. Flight updates and alerts, crew scheduling automation, and gate-agent workflows still await implementation and end-to-end verification. See [testing evidence](TESTING_LOG.md).

| ID | Phase 2 partial implementation | Deferred work |
| --- | --- | --- |
| SC-126913 | Passenger and operations retrieve stored Miami flight status and published gate fields. | Flight status commands, source synchronization, live refresh, alerts and delivery handling. |
| SC-145542 | Crew retrieve their own seeded assignments. The API verifies the crew role and uses the authenticated identity to scope rows. | Current availability workflow, automated assignment, rest evaluation, review and scheduling issues. |
| SC-145753 | Gate agents retrieve stored Miami flight and gate details through the private API with role checks. | Legacy seat and connection data, gate operations and fulfillment workflows. |

Phase 2 independent student verification (P2-STUDENT-VERIFY-001) confirmed the SC-126913 stored-flight views and passenger outage messaging, the SC-145542 scoped SC245 duty view, and the SC-145753 read-only gate board. It also confirmed direct API role enforcement and desktop in-memory retention during an outage. These are partial results and the three end-to-end workflows remain incomplete. Public gate display verifies the seeded assignment view, while gate-change propagation (SC-126371), legacy airline APIs (SC-161845) and historical export (SC-145932) remain future work. See [testing evidence](TESTING_LOG.md).

P3-STUDENT-VERIFY-001 independently verified authorized desktop and simulated feed updates for SC-126913, confirmed state/audit/outbox consistency and restart persistence, replay and stale protection, and the updated status across all four role-appropriate workspaces. The student observed Passenger polling and exercised client outage recovery. The rollback evidence comes from the student-run automated test and scoped source review. SC-126913 remains **partial** because event distribution, retries and passenger alerts are pending in Phase 6. Scheduling automation, gate workflows and gate-change propagation remain pending. See [verification evidence](TESTING_LOG.md).

P4-STUDENT-VERIFY-001 independently verified the SC-145542 prototype for Assignment 2 §§2.2.1–2.2.3. The student verified full and partial automatic staffing, rejection explanations, manual reassignment and assignment history, personal availability and concern reporting, issue acknowledgement and resolution, and visible fictional rest warnings associated with durable issues and pending events. Coverage remains **partial** because asynchronous notifications, separate interactive crew/dispatch confirmation and broader integration remain pending. SC-145221 has independently verified immediate prototype warning coverage. SC-161256 remains simulated under fictional classroom rules. See [verification evidence](TESTING_LOG.md).

P5-STUDENT-VERIFY-001 independently verified and accepted the read-only SC-145753 prototype for Assignment 2 §§3.2.1–3.2.3. The student verified Operations visibility, Seat Availability, and Connecting Flights, including a live flight delay reflected in the itinerary, role scoping, and legacy outage recovery. Overall stakeholder coverage remains partial. Rebooking, ticketing, payments, inventory writes, and production airline integration remain outside the implemented scope. See [student verification](TESTING_LOG.md).

P6-STUDENT-VERIFY-001 independently verified the local asynchronous notices for SC-126913 and SC-145542, including all four interfaces, event-time crew routing, dispatcher outage and recovery, and persistent Crew read state. Student-run automated tests additionally covered retry and replay, notification ownership, and same-role read-state isolation. Historical flight events without a crew snapshot omit private Crew delivery. SC-126688 and SC-145221 have verified in-app prototype coverage. SC-145753 retains its accepted read-only Gate scope. Production delivery, security and deployment and historical analytics remain outside verified scope. See [student verification](TESTING_LOG.md).

P7-IMPLEMENT-001 implements the local SC-145932 prototype with independent historical export, ten descriptive event measures, Operations dashboard and privacy-filtered CSV. SC-126913, SC-145542 and SC-145221 are represented by committed flight, crew and fictional warning facts. Earlier workflow coverage and SC-145753 remain unchanged. Historical and reporting scope is still partial. Analytics for gate utilization, baggage, fuel, actual on-time performance and regulatory compliance remain unsupported. P7-STUDENT-VERIFY-001 records independent technical verification. The student verified the original documentation commit. The correction was recorded in cc0c678 after the original verification commit f3d0bb9. P8-IMPLEMENT-001 later confirmed verification and synchronization.

## Assignment 2 requirements

The titled sections and normative requirement sentences below use the original wording. The workflow column records details from the use-case and sequence diagrams. Assignment 2 does not specify numeric latency, a crew-rule formula or a formal acceptance-test checklist. Proposed tests derive from the documented flows.

| ID and original title | Original requirement description | Planned coverage | Diagram details and verification |
| --- | --- | --- | --- |
| SC-126913 · Real-Time Flight Status Update | The system shall provide real-time flight status updates. | **Partial**, Phases 3 and 6. Committed changes appear through polling and durable in-app notices. External feed remains simulated and production real-time delivery is outside verified scope. | §§1.1–1.2.3. See Phase 3 and Phase 6 evidence in the testing log. |
| SC-145542 · Manage Crew Scheduling | The system shall automate crew scheduling and provide current schedule and crew availability. | **Partial**, Phases 4 and 6. Assignment, availability, issue review and fictional rest warnings now include role-appropriate in-app notices. Separate interactive crew/dispatch confirmation remains pending. | §§2.1–2.2.3. See Phase 4 and Phase 6 evidence in the testing log. |
| SC-145753 · Gate Agent Management System | The system shall allow Gate agent visibility to operations. | **Partial**, Phase 5. Three read-only views are implemented and independently verified. Seat-upgrade writes, upgrade pools, vouchers and disruption offers remain deferred. | §§3.1–3.2.3. P5-STUDENT-VERIFY-001 covers operational visibility, available and sold-out inventory, itinerary assessment, role scoping and dependency failure. |

## Assignment 3 crosswalk

The three shared IDs above map to AD-01/03 for flight and crew and AD-01/04 for gate management per Assignment 3 §9. Assignment 3 summarizes gate management primarily as visibility. Assignment 2's diagrams include additional fulfillment actions, recorded above. The remaining IDs come from Assignment 3 §9 or §8. They are supplemental references, with no definition inferred for decision-log-only IDs.

| ID | Assignment 3 source summary | Proposed coverage and phase | Planned verification |
| --- | --- | --- | --- |
| SC-126913 | Real-time flight status update | Partial. Phases 3 and 6 independently verified within prototype scope. | See Assignment 2 row and testing log |
| SC-145542 | Automated crew scheduling | Partial. Phases 4 and 6 independently verified within prototype scope. | See Assignment 2 row and testing log |
| SC-145753 | Gate agent access to operations | Partial, Phase 5 read-only prototype | See Assignment 2 row |
| SC-126881 | Passenger rebooking | Deferred. Reservation API owns writes | Competing requests for one seat, timeout and idempotent retry if approved |
| SC-145221 | Crew-rest violation alerts | Fictional immediate warnings in Phase 4 and role-scoped in-app notices in Phase 6 | Student verified rest detection and crew event routing in the local demonstration |
| SC-161256 | FAA crew-rest compliance | Simulated in P3 with fictional rules. Regulatory implementation and verification deferred | Test simulated rest thresholds and record limitations |
| SC-126688 | Passenger delay notifications | Public in-app flight notices implemented in Phase 6 | Student verified public edge, outage recovery and no duplicate notification groups |
| SC-126371 | Passenger gate assignment visibility | Partial. Seeded gate visibility verified. Dynamic gate reassignment remains deferred. | Student verified displayed Miami gate assignments. |
| SC-161845 | Integration with legacy systems | Phase 5 independently running simulated reservations, itinerary and seat inventory HTTP service | Verified simulated reservation and inventory calls. Ticketing, aircraft messaging and maintenance remain future work. |
| SC-145454 | Offline and limited network operations | Fully planned for the documented limited P5 workflow | Disconnect, show stale data, reconnect and review a draft |
| SC-145112 | System failover procedures | Simulated in P5 with local recovery. Infrastructure failover deferred | Restore a backup and validate state, including pending deliveries |
| SC-133255 | Geographically redundant infrastructure | Deferred, AD-02 | Recover using separate-site infrastructure when available |
| SC-145547 | Manual override capability | Fully planned for P3–P5 authorized prototype edits and audit | Validate role, reason, versions and before/after audit trail |
| SC-133937 | Passenger data privacy | Partial in P1–P4 through data minimization and scope. Privacy preferences deferred | Deny cross-record access and verify public fields. Verify preferences if approved |
| SC-133114 | Payment data security | Deferred, AD-04/06. Fictional demo excludes payment data | Verify exclusion locally. Test protected payment interface if implemented |
| SC-145932 | Operational analytics dashboards | Partial in Phase 7. Nightly/manual export and Operations reporting for ten immutable Miami event metrics. Gate utilization, turnaround, baggage performance, fuel consumption and ground productivity remain outside verified coverage. | Independently verified migration, aggregate values, freshness, dashboard, CSV, authorization and local outage recovery under P7-STUDENT-VERIFY-001. Phase 7 verification and synchronization were later confirmed in P8-IMPLEMENT-001. |
| SC-161289 | Future system expansion | Partial in P1/P4 through airport-aware structures and replaceable adapters. Scale validation deferred | Validate airport scope and contract substitution |
| SC-145476 | Referenced by AD-05 | Assignment 1 supplies original wording. See Phase 8 reconciliation below | See Phase 8 coverage and evidence |
| SC-133254 | Referenced by AD-06 | Assignment 1 supplies original wording. See Phase 8 reconciliation below | See Phase 8 coverage and evidence |
| SC-133555 | Referenced by AD-06 | Assignment 1 supplies original wording. See Phase 8 reconciliation below | See Phase 8 coverage and evidence |

Additional explicit prototype requirements from the current prompt include thin and thick clients, simulated hybrid cloud, event bus, monitoring, authentication, RBAC, audit, OLTP and historical storage. See AD-01 through AD-06 and phases 1–5 for the coverage proposal. No unofficial SC IDs have been assigned to these requirements.


## Phase 8 source reconciliation and local coverage

Assignment 1 pp. 13–16 provides the original requirement descriptions below (PDF line breaks normalized). Assignment 2 contains the three operational workflows. Assignment 3 maps the recovery and security decisions and describes their verification. The applicable TSA baseline and a measurable threshold for exceeding it remain unspecified.

| ID | Assignment 1 original requirement | Phase 8 implementation and verification boundary |
| --- | --- | --- |
| SC-145454 | Offline/degraded network operation for regional routes | Partial. Session-scoped draft and explicit refresh/review. Cold-start offline and broad regional synchronization remain outside the verified scope. |
| SC-145112 | The system shall have failover procedures. | Partial. Disposable three-store restore drill and documented manual continuity. Full dispatch availability through a network or infrastructure outage remains a deployment limitation. |
| SC-145547 | Manual override capability | Partial. Online authorized edits and audited submission of reviewed offline crew intent. No authoritative writes during disconnect. |
| SC-145476 | The system shall ensure operations can continue when automated functions become unavailable | Partial. Existing manual operations and documented paper fallback with reviewed reconciliation. |
| SC-133937 | Compliance of GDPR for our transatlantic routes CCPA for California passengers | Partial privacy controls. Sign-out containment, no-store and existing data minimization. The original acceptance criterion specifies granular control over use for personalization and rebooking automation. Preference management remains deferred. |
| SC-133114 | The system shall meet PCI DSS standards for payment data | Not satisfied and deferred. No payment processing or compliance verification. |
| SC-133254 | Cybersecurity posture must exceed TSA baseline requirements. | Deployment limitation. Local safeguards and diagnostic evidence only. Applicable baseline and deployment evidence remain required. |
| SC-133555 | The system shall undergo quarterly security audits following deployment. | Deployment limitation. Proposed Security ownership and cadence. Quarterly audits have not occurred. |
| SC-133255 | Geographically redundant server infrastructure | Deployment limitation. Isolated local restore only. |
| SC-161447 | 24/7 technical support during the implementation period | Deployment limitation. Proposed rollout support ownership only. |

See TESTING_LOG.md for Codex execution and the independent student verification status. Phase 8 does not change the approved functional scope of the three primary workflows.


### Phase 8 independent evidence

P8-STUDENT-VERIFY-001 independently verified the approved local P8-D1 through P8-D4 scope. SC-145454 and SC-145547 remain partial. Live evidence covers stale reads, draft discard and session invalidation without an offline write. Student-run automation covers preserved-session reconciliation, version conflict and idempotent audited submission. SC-145112 and SC-145476 remain partial. Student-run fixture recovery and live workflow smoke tests passed, and the paper fallback awaits rehearsal. SC-133937 remains partial with verified local sign-out and HTTP controls and deferred privacy preferences. SC-133114 remains deferred and unsatisfied. SC-133254, SC-133555, SC-133255 and SC-161447 remain deployment limitations. See TESTING_LOG.md for the evidence and ARCHITECTURE_DECISIONS.md for all student observations. Nine of ten checkpoints were complete at the time of that record. P9-ASSESSMENT-001 subsequently confirmed independent verification and synchronization at 432f59b.


### Phase 9 revised duty correction

SC-145542 remains partial. SC-145221 retains fictional local warning coverage. P9-CORRECTION-001 extends the read projections with proposed-duty eligibility conflicts. Confirmed intervals, staffing counts, issue lifecycle, and the existing revisioned assignment path are preserved. Codex tests use disposable fixtures. P9-STUDENT-VERIFY-001 independently accepted P9-OBS-002. Live evidence covers the three Operations warnings, preserved assignment rows, read-only refresh, clearance, and Rowan's negative privacy case. Positive affected-Crew display remains automated evidence. Regulatory compliance remains outside verified scope.


### Phase 9 Gate and legacy independent evidence

P9-STUDENT-VERIFY-002 accepted checkpoint 6 within the approved local scope. SC-145753 remains partial overall, with verified read-only flight, gate, staffing, inventory and connection visibility. SC-161845 remains partial, with isolated simulated legacy reads and verified outage/recovery. SC-126913 gained live evidence of the revised estimate in the Gate board and itinerary while retaining partial stakeholder coverage. P9-OBS-007 documents insufficient information when applicable delayed arrival is unavailable. Real airline integration, write workflows and regulatory guarantees remain outside the accepted scope.


## Phase 9 consolidated verification and final prototype coverage

The original Assignment 2 requirement statements and Assignment 3 crosswalk above retain their provenance. Assignment 1, pp. 10–12, also specifies passenger-directed flight updates, current crew availability, Gate operational visibility, prospective rest alerts and dashboards for management and Operations. The final handout permits a selected working subset. The prototype coverage below does not change stakeholder scope.

| Requirement | Final prototype coverage and evidence |
| --- | --- |
| SC-126913 | Partial. P3/P6/P9 independently verified committed flight updates, role-appropriate polling and local in-app notices, dispatcher catch-up and export. One local Passenger update met the six-second classroom criterion. Dynamic gate mutation, production timing and live external data are outside verified scope. |
| SC-145542 | Partial. P4/P6/P9 verified automatic staffing, observed/rest policies using fictional rules, manual reassignment, scoped Crew data and revised-duty review/clearance. P9-CORRECTION-001 preserves confirmed duty and adds read-time review. Positive affected-Crew revised display remains automated evidence. Separate interactive crew/dispatch confirmation remains outside verified coverage. |
| SC-145753 | Partial. Checkpoint 6 verified the read-only flight/gate/staffing, simulated inventory and itinerary paths and legacy recovery. Upgrades, vouchers, booking mutation and other fulfillment remain deferred. |
| SC-145932 | Partial. P7 and P9 verified ten descriptive Miami daily metrics, dashboard, CSV, watermark and no duplicate source sequences. Gate utilization, turnaround, baggage, fuel, productivity and other unsupported analytics remain outside coverage. |
| SC-145221 | Verified fictional local alert behavior, with partial stakeholder coverage. P4/P6 verified existing rest detection and notice delivery. P9 verified revised-duty review alongside confirmed policy warnings. Revised warnings are dynamically calculated, with no additional event or persistent issue. Real aviation compliance remains unverified. |
| SC-126688, SC-126371, SC-161845 | Local Passenger in-app delay notices verified. Seeded gate visibility is partial and dynamic reassignment is deferred. Read-only legacy API exchange is independently verified against fictional reservation/inventory data. Production booking, ticketing, aircraft messaging and maintenance integrations remain deferred. |
| SC-145454, SC-145112, SC-145547, SC-145476, SC-133937 | Partial. Degraded reads, volatile draft/review, authorized override, local recovery and privacy controls have prototype evidence. Durable offline operation, full dispatch continuity and passenger data-use preferences remain outside verified coverage. |
| SC-126881, SC-133114 | Deferred or unsupported. Passenger rebooking and payment handling are absent. PCI DSS compliance is unverified. |
| SC-161256, SC-161289, SC-133254, SC-133555, SC-133255, SC-161447 | Conceptual or deployment-level. Fictional rule and local security evidence support the prototype. Regulatory compliance, production scale, quarterly audits, geographic failover and staffed rollout support remain unverified. |

Phase 7 closure: student verification was recorded in `f3d0bb9` and corrected in `cc0c678`. P8-IMPLEMENT-001 confirmed Phase 7 verification and synchronization. P9-ASSESSMENT-001 records the Phase 8 synchronization at `432f59b`. Historical entries are retained below their original evidence boundaries. P9-CLOSURE-001 records student approval of the reconciliation and coverage classifications. Checkpoint 10 remains pending student verification of the local commit and GitHub synchronization.
