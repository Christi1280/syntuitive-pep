# Syntech Academy implementation progress

[Student dashboard changes, verification and screenshots](docs/STUDENT_REFINEMENTS.md) · 17 December 2026

## 2026-12-16 dashboard refinement

Current checkpoint. The shared account dropdown, student libraries, direct game player, history tabs, classroom membership views, settings and visual progress dashboard are implemented. Teacher pages cover classroom management, private resource libraries, authoring, publication, classroom-only performance and manual marking. The new query helpers live in app/platform/activity.py. Shared templates and workspace CSS and JavaScript use the existing stack. No schema changes, Unity asset edits, credential updates or public deployment.

Baseline discovery ran 65 tests including one optional skip. Final discovery passed 68 tests with Chrome. The isolated PostgreSQL 17 run passed 21 platform tests. A 320-pixel label overflow in the 12-week chart was corrected. The final authenticated browser run passed all six widths and generated [42 captures](docs/platform/refined/). See the [current verification report](docs/VERIFICATION.md) and [local launch instructions](docs/PLATFORM.md#existing-local-installation).

## 2026-12-16 MVP refinement

The three learning tools, classroom publication, shared card builder and study player, role navigation, history, settings and progress views are implemented. Legacy assignment routes and inbox are closed. Existing schema and snapshots remain intact. See [current setup and demo refresh](docs/PLATFORM.md), [verification](docs/VERIFICATION.md) and [screenshots](docs/platform/mvp/). The earlier checkpoint below records the previous scope only.

## 2026-12-15 checkpoint

Resumed on website-redesign at 3ad4f5d. Git status and diff were clean. The previous work was already in HEAD. The original checklist in docs/PLATFORM.md was out of date.

### Implemented and exercised

- Flask, SQLAlchemy, Flask-Migrate and PostgreSQL revision beb2ec387363. SQLite for local development and isolated unit tests.
- Account verification, guardian consent, school-managed recovery, role and object checks, sessions, CSRF and throttling.
- Database-backed assessment attempts, immutable editions, server deadlines, draft revisions, history, curriculum insights and self-rated flashcard rounds.
- School staff invitations, student enrolment, classrooms, scheduled assignments, private builder and manual marking with audited releases.
- Role dashboards, notices, administration, development fixtures, production entry point and 19 screenshots in docs/platform.

### Verification so far

47 baseline tests passed. After the implementation, 57 tests passed in 50.301 seconds with headless Chrome. Python emitted SQLite connection cleanup warnings. All 10 platform tests also passed on fresh PostgreSQL 17 in 13.213 seconds including simultaneous assignment starts and a new app instance. Fixed post-login direct resume and separated independent and assigned study in the test query. Dev seed, maintenance, trusted host rejection and health check passed. Browser checks covered six widths from 320 to 1920.

### Intermediate checklist

Resumption update. Both standalone Chrome suites passed on the existing materials. Saved automatic marking rows, debounced cross-device position, all-round card totals, weekly activity, teacher support cues, pending marking pagination and staff revocation are implemented. The HTTPS referrer check now receives the origin without a private token path. The expanded 13-test PostgreSQL run passed. The preliminary load fixture added 360 attempts across 30 learners. Repeat after final changes.

- [x] Audit analytics, persistence and security boundaries. Exercise separate browser suites and verify final changes.
- [x] Complete role matrix, setup, deployment, retention and backup notes, game integration contract, test report and inventory.
- [x] Check the local database service. The isolated PostgreSQL cluster in instance/cluster on port 55872 was stopped after testing. No databases were dropped.

### Security and verification update

- Added revocable server-side session tickets. Replayed cookies after logout and attempts to use session tokens for recovery are rejected.
- A shared-IP test exposed a classroom login problem. Auth limits now apply both per username and per network address, with atomic database counters. The subsequent 62-test suite passed. The PostgreSQL-only ordering error in classroom aggregate counts was also fixed.
- Chrome exercised student submission, teacher finalization, withheld feedback and release in two independent contexts. The Unity initialization and width check passed. Setup, deployment, role matrix and privacy notes are in docs/PLATFORM.md.
- Added managed account recovery, assignment windows, invalid scores and correction coverage.

### Final local checkpoint

All 63 discovered tests passed with Chrome enabled. All 16 platform tests also passed against fresh PostgreSQL. The dedicated Chrome suites for assessments, cards, classroom workflows and Unity startup passed. Local WSGI checks passed with admin provisioning, secure cookies, HTTPS login, seed rejection, health and trusted hosts. The 19 screenshots are in docs/platform. See [verification](docs/VERIFICATION.md) for timings, exact test commands, inventory and workflow coverage. See [operations](docs/PLATFORM.md) for architecture and account setup.

### Remaining tasks before a real launch

- Configure and verify external SMTP, TLS, trusted proxy forwarding, monitoring, backups and restore drills. The local embedded binaries do not include pg_dump or pg_restore.
- Review guardian and school authority, data access, deletion, retention and incident procedures with qualified local advisors. Complete manual accessibility, physical device, other browser, production load and gameplay checks.
- If needed, define policies for optional co-teachers and guest transfer before extending the current single-owner, private-guest model. The exported Unity build has no trusted completion event.

### Decisions and external dependencies

Independent work stays private. A classroom owner sees assigned submissions. School administrators receive aggregate analytics. Public content and Unity build remain intact. Use dev for local mail, wsgi for HTTPS and SMTP. No public deployment. Real mail, live infrastructure, child privacy policy review and a verified Unity event interface are outside local verification.
