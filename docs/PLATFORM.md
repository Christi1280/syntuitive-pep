# Syntech Academy platform guide

[Student dashboard changes, verification and screenshots](STUDENT_REFINEMENTS.md) · 17 December 2026

See [public site and teacher review](TEACHER_REVIEW.md), [verification and implementation report](VERIFICATION.md), [screenshots](platform/refined/) and [resumption log](../IMPLEMENTATION_PROGRESS.md).

## Existing local installation

From the repository root in PowerShell, run

~~~powershell
.\.venv\Scripts\python.exe run.py
~~~

Confirm the terminal shows `PostgreSQL / academy_demo` and open [Syntech Academy](http://127.0.0.1:5000/login). Stop an old server with Ctrl+C before restarting. For another port, append `--port 5002`.

Both `run.py` and `flask --app dev` read the Git-ignored `instance/development.toml` (Python 3.11+). On a new checkout with the existing database, create this file once using UTF-8 and the following content.

~~~toml
DATABASE_URL = "postgresql+psycopg://academy@localhost:5432/academy_demo"
~~~

PostgreSQL uses the local password file described below. A shell `DATABASE_URL` takes precedence, even if empty. To clear an old override in PowerShell, run `Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue`. Missing settings or connection failures stop startup. Neither entry point creates a SQLite database. Isolated tests and production do not read the local file.

The local fictional login reference is in `instance/DEV_ACCOUNTS.md`. Keep it private and update it if demo credentials change. Routine startup requires no migration or seed command.

## New database setup on Windows

Run in PowerShell from the repository root. Tested with Python 3.14, PostgreSQL 17 and desktop Chrome. Install PostgreSQL with its command-line tools on PATH. Use an existing local development role with database creation privileges or have a database administrator create the role and database. The example assumes the local administrator is postgres. The password prompt for academy is interactive. Keep local credentials in the PostgreSQL password file outside the repository, or supply a URL-encoded password via your secret store.

~~~powershell
py -3.14 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m pip install playwright==1.66.0
createuser -h localhost -U postgres --login --pwprompt academy
createdb -h localhost -U postgres -O academy academy_demo
$env:APP_ENV = "development"
$env:FLASK_SECRET_KEY = (& $python -c "import secrets; print(secrets.token_urlsafe(48))")
$env:PUBLIC_URL = "http://127.0.0.1:5000"
# Create instance/development.toml as shown above before continuing.
& $python -m flask --app dev db upgrade
& $python -m flask --app dev db current
$env:ALLOW_DEMO = "1"
& $python -m flask --app dev portal seed-demo --fictional
$env:ALLOW_DEMO = "0"
& $python run.py
~~~

For password file authentication on Windows use %APPDATA%\postgresql\pgpass.conf with an entry matching localhost, port 5432, the database and role. Supply the same signing key on every restart to preserve browser sessions. The application reads process environment variables. Copying .env.example alone does not configure it.

### Optional sample data for older demo installations

Skip this section for the dashboard refinement. This procedure is only for adding sample publications to an older fictional cohort.

Use the same Windows account, virtual environment and PostgreSQL connection as before. The commands assume PostgreSQL is running and the existing DATABASE_URL and FLASK_SECRET_KEY are available in this shell. If either check reports a missing value, load the existing values from your private configuration before continuing. For password-file authentication only, an example is set "DATABASE_URL=postgresql+psycopg://academy@localhost:5432/academy_demo". Use your actual local role and port. Do not put secrets in a tracked file.

~~~bat
cd /d D:\GitHub\syntuitive-pep
set "APP_ENV=development"
set "PUBLIC_URL=http://127.0.0.1:5000"
set "ALLOW_DEMO=0"
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -c "import os,sys; from sqlalchemy.engine import make_url; u=make_url(os.environ['DATABASE_URL']); sys.exit(0 if u.host in ('localhost','127.0.0.1') and u.database=='academy_demo' and os.environ.get('FLASK_SECRET_KEY') else 'Check local database and signing key')" && .venv\Scripts\python.exe -m flask --app dev db upgrade && .venv\Scripts\python.exe -m flask --app dev db current
~~~

After the check succeeds and reports beb2ec387363, run the following in the same window.

~~~bat
set "ALLOW_DEMO=1"
.venv\Scripts\python.exe -m flask --app dev portal seed-demo --fictional --refresh
set "ALLOW_DEMO=0"
.venv\Scripts\python.exe run.py
~~~

The optional refresh checks for the original fictional Taylor and River identities, Blue Bay Grade 5 classroom and active enrolment. It adds private sample definitions, publications, completed rounds and marked and pending attempts in a transaction. A second run finds the mvp-area-v1 marker and adds nothing. A missing or ambiguous fixture fails without replacing accounts. Existing passwords, drafts, attempts and old schedules are untouched. Use the original demo credentials. The fresh seed command above is only for an empty database.

### Review accounts

The fictional seed requires a fresh development database, both environment flags and the explicit CLI switch. PostgreSQL must be local with a database name ending in _demo. One random password is displayed once for this fictional cohort. Never reuse it elsewhere. Visit [local login](http://127.0.0.1:5000/login). Use separate browser profiles for simultaneous reviews.

| Login | Review path |
|---|---|
| river | Grade 5. Review Area results, a Language Arts draft and cards |
| kai4 | Grade 4 at Blue Bay Primary |
| skye, robin | Grade 6 at Fern Hill Prep |
| independent | Independent Grade 4. Request enrolment with a class code |
| taylor | Blue Bay teacher. Open the Grade 5 class, mark a submission or edit Area or Measuring Area |
| ellis | Fern Hill teacher. Check access to the Grade 6 class |
| coach | Independent teacher. Create a class, or accept an invitation |
| principal, director | Administrators of Blue Bay and Fern Hill respectively |
| platform | Approve schools, appoint staff, manage accounts and withdraw or restore resources |

Development verification and recovery links are written to instance/mail.local. Treat this file as private and never deploy it. Tests use a transient outbox. For a separate real administrator, target the intended database and use the CLI with a controlled email address. Both password prompts are hidden.

~~~powershell
& $python -m flask --app dev portal provision academyadmin admin@example.org
~~~

## Architecture and data model

Flask's application factory registers the public, practice, assessment and portal blueprints. Flask-Login loads an enabled verified account from the signed session and an unexpired server ticket. Flask-WTF checks portal forms and JSON requests. Existing practice and assessment endpoints keep their session token checks. SQLAlchemy manages request-scoped transactions. Alembic revision beb2ec387363 initializes 19 tables. Timestamps use UTC Unix seconds.

| Tables | Relationships and purpose |
|---|---|
| account, consent, ticket, throttle | A unique username, one role and optional grade, school manager and contact address. Consent belongs to an account. Ticket digests identify single-use confirmation and recovery links or revocable sessions. Throttles count requests per hashed endpoint, IP and ten-minute window |
| school, membership, room, enrollment | Unique school and staff pair, one owner per room, optional school and unique join code. Each student and room pair has one enrolment state |
| definition, edition, withdrawal | Mutable private draft or catalog identity, immutable content snapshots keyed by digest and a separate public availability override |
| assignment | Existing link table reused for a classroom and a fixed edition. Legacy schedule, recipient, deck and attempt fields are inactive for new links |
| sitting, response, mark | A sitting has exactly one student or hashed guest owner, an edition and optional assignment. Question responses include revisions and flags. The sitting stores the deadline, position, submission summary and automatic marking rows. A single marking record separates draft and released feedback |
| study, rating | Deck version, order, index, latest update and completion for each round. One self-rating per card per round. Independent and classroom rounds remain separate |
| event, audit | Account activity and read state for notices, plus an administrative and marking audit trail |

Foreign keys restrict deletion. Indexed ownership and date columns support dashboard queries. JSON holds authored structures, snapshots, answers and derived summaries. Original platform materials stay in their existing files. Publishing uses a PostgreSQL transaction lock per slug. A published version is reused only for identical content. A change creates a new digest. Original topic metadata, scoring settings and the automatic marks for new submissions survive edits. Older records lacking automatic rows use their existing edition and the current engine. Retain engine compatibility and version any referenced art before replacing files.

## Access matrix

| Actor | Allowed | Excluded |
|---|---|---|
| Guest | Published practice, own session attempts for 24 hours, tab-local cards and game | Accounts, classes, teacher tools and other sessions |
| Student | Own dashboard, history, analytics, ratings, active classrooms and shared resources | Class rosters, other students, staff tools and unpublished drafts |
| Teacher | Own definitions, rooms and classroom submissions. School rooms require active staff membership | Independent study, unrelated classes and other teachers' drafts |
| School administrator | Own organization, staff approvals, class archive, aggregate performance and managed student recovery | Other schools, private individual work and marking |
| Platform administrator | Account status, school approvals, controlled staff appointments and revocation, catalog status, operations and audit summaries | Generic database editing, teacher marking and student answer review |

New independent students register with a guardian contact, nickname and grade. Guardian confirmation records consent. Schools can attest documented authority and generate a private one-use setup link. Verify the recipient before handing it over. Teacher signup never grants school access. Invitations require teacher acceptance followed by administrator approval. A code creates a request. The teacher must approve it. Revocation of staff access closes school-room access. Previously submitted classroom records remain available to the authorized owner for marking. Students retain their own completed results when enrolment ends. Withdrawn public papers are blocked while withdrawn. Never share real child data in screenshots.

## Dashboard workflows

The avatar opens the account menu. Use Tab or the arrow keys to move through options and Escape to close it. Home keeps the account signed in. Log Out uses the existing CSRF-protected POST. My Classrooms is in the student account menu. Teachers have Classrooms in their sidebar.

Students can search tests and sets by title. Changing the grade limits subjects to the correct pair. Reset restores the account grade. Library selections persist per account and library in the current browser tab. Practice status uses the latest submission and shows a previous final score separately if marking is pending. An active attempt takes priority. The Game link and Play Now open the same embedded Unity player. Touch-only and incompatible devices receive desktop guidance before the player loads.

History has separate test and flashcard tabs. Filter by title, date range, source, subject and status or change sort order. Dates use the submission time or the start time of an unfinished test, and the last recorded update for a study round. Flashcard rows identify their recorded version. Retired versions keep historical ratings and have no study action. Study links open the current workspace for that version.

Teachers can search by title, grade, subject and publication state. The latest draft and its live classroom edition can differ. Publishing replaces the selected distribution. Saving a draft alone keeps any existing publication live. Last updated uses server time stored in draft JSON on future saves. Older drafts with no timestamp show an unavailable date. Editing metadata does not change historical snapshots. In a builder use Jump to for navigation. Unsaved edits trigger a browser warning on exit. Marking defaults to pending responses and filters by classroom, assessment, student and status. Save Draft, Finalize Marks and Release Results remain separate operations.

Student Progress shows a learning indicator for each student and subject. It averages the latest eligible attempt at each classroom test in the chosen subject and period: 80% and above is Performing well, 60% to below 80% is Making progress and below 60% is Needs support. Fewer than three different tests is Insufficient data. An attempt is eligible once it is submitted, or its time runs out, with at least one question answered and all marks released. Editions of one `Definition` are versions of the same test. A duplicated test has its own `Definition` and counts separately. Earlier attempts stay in Results and still count in the average final score at the top of the page. The level follows the average as displayed, to one decimal. These are internal indicators, not official PEP classifications, and only the classroom's own teacher sees them. The thresholds are in `LEVELS` and `TESTS_NEEDED` in `app/platform/activity.py`.

Student Progress filters classroom activity by room, subject and time. Select a student in an individual classroom for their breakdown. Only the owner's authorized classroom records are used. The queue and tables show up to 20 attempts per page. Recent class flashcard activity shows the latest 20 matching study rounds.

## Learning and marking

The signed-in workspace uses /dashboard with view parameters. Students browse grade-first libraries, resume a saved paper, use the shared card player, or open the existing WebGL game from Game. The guest site remains available through Home. Focused assessment, answer review and study screens retain their dedicated layouts. My Classrooms accepts a code and lists approved rooms and publications. History filters source, status and subject and displays 20 records per page. Dates display in the browser time zone with a Jamaica time fallback. Date filters use Jamaica time (UTC−5). Classroom answer review requires released marks, including on direct links. Settings separates profile edits from password changes. A profile edit preserves sessions. Password changes and deactivation revoke tickets. School-managed grades are locked. Students need guardian or school assistance through a platform administrator for deactivation.

Teachers create classrooms and approve requests. Select Create Practice Test or Create Flashcard Set. Choose a grade and subject, enter a topic or descriptive title and add items. Preview validates and saves a draft. Use radio buttons for one correct choice, checkboxes for several, true or false for Boolean questions, and vertical bars for alternative responses. Tests use an optional timer by default, so they are untimed unless the student turns it on before starting. A teacher can choose Always timed or Always untimed instead. Written items need an example response and one rubric line per mark. Use verified curriculum tags where available. Cards need a topic, title and distinct complete front/back pairs. Move items up or down, add, remove or duplicate. Select every intended classroom of the same grade and publish. Saving edits alone keeps the last published edition live.

### Publication and historical access

No new schema revision is needed. Definition stores private drafts and Edition stores immutable snapshots. The resource field in the snapshot identifies tests or cards. A published Assignment row links the edition to one room and provides the existing foreign key for sittings and study rounds. Only typed editions owned by the room owner qualify. Legacy assignment routes and query parameters are closed. The old inbox, scheduling, recipient targeting, attempt caps and late policies are deferred. No assignment data cleanup is necessary.

Unchanged links survive republication. Changing content or removing a room retires old links. Archiving hides a definition. Access checks require current enrolment, a live room and active school membership for the teacher where applicable. Retired classroom drafts cannot be resumed. Historical submissions keep their original answers, edition and marks. Completed results remain in student history and classroom reviews. Teacher access excludes independent attempts. Display titles for older papers derive from grade and subject without changing the digest. Card IDs hash both sides and the version hashes the ordered deck and metadata. Any set edit that changes the version starts fresh progress. Earlier ratings remain stored.

Classrooms show student attempts, study rounds, pending work and recent curriculum evidence. Select a student for their breakdown. Open a submitted practice test to save marks, finalize and release. Corrections need a new finalization and release. Students see the last released feedback until then. Started tests autosave revisions, flags and position. Save and Exit waits for acknowledgement. The newest active tab controls edits. A student may opt into a timer when the teacher leaves timing optional. Assessment time limits remain server-enforced.

### Metrics

Completed tests count submitted sittings, including those awaiting marks. Average final score is the unweighted mean of all non-null submitted percentages, including repeat attempts. The overview says No graded tests yet when no final scores exist. Subject performance uses the selected grade. Accuracy divides earned points by attempted marked points over the latest 100 submissions. Pending and skipped responses do not reduce accuracy. Fewer than five attempts at the response level or pending marks indicate limited evidence. Activity shows either four or twelve seven-day periods ending today in Jamaica. All time groups the full history into at most twelve equal intervals of whole weeks. Each label marks the start of an interval. Focus or hover over a group for exact counts. The axis starts at zero and uses whole numbers with a minimum upper bound of four. The bars count completed tests and finished study rounds separately. Each rated card counts once per round. Set progress uses the latest rating per card in that version and classroom. The summary card counts historical reviews. The current flashcard breakdown counts the latest rating once per available deck, version and card across rounds and classrooms. Set-level bars keep classroom progress separate. Self-ratings and finished rounds measure activity only. No game scores are collected.

## Production operations

Use [the example environment](../.env.example) as a variable inventory. Set APP_ENV to production and ALLOW_DEMO to 0. Supply a random stable FLASK_SECRET_KEY of at least 32 characters, a postgresql+psycopg DATABASE_URL with verified transport, an HTTPS PUBLIC_URL origin, SMTP_HOST, SMTP_USER, SMTP_PASSWORD and MAIL_FROM. SMTP_PORT defaults to 465 with implicit TLS. ASSESSMENT_PUBLICATION_LIMIT defaults to one per grade and subject. Use separate production databases and signing keys. Keep secrets out of command history. Deploy behind a TLS proxy that preserves the permitted Host, strips untrusted forwarding headers, and redacts confirmation and attempt URLs from access logs. Bind Waitress only to the trusted local proxy.

~~~powershell
& $python -m flask --app wsgi db upgrade
& $python -m flask --app wsgi portal provision academyadmin admin@example.org
& $python -m waitress --listen=127.0.0.1:8080 --url-scheme=https wsgi:app
~~~

Run migrations once before starting workers. Provision only on first setup. Use a restricted runtime database role and a separate migration role where available. Configure the proxy to pass the real client address only from a trusted peer to avoid shared rate limits. GET /health checks the account table. WSGI emits structured status, endpoint and duration logs. Monitor external logs for outages. Keep debug disabled. Test SMTP delivery, spam handling and provider failures before onboarding users.

Schedule the following command every few minutes with one scheduler. It finalizes overdue signed-in work, removes up to 1,000 old guest attempts per invocation and clears expired tickets and rate counters. Normal access also enforces deadlines. Account deactivation ends access and preserves learning records.

~~~powershell
& $python -m flask --app wsgi portal maintenance
~~~

Use encrypted backups with access logging and a retention schedule. Example for a preconfigured PostgreSQL client service called academy_backup and a separate empty restore target on a recovery host. Never restore over a live database.

~~~powershell
pg_dump --dbname="service=academy_backup" --format=custom --file=academy-backup.dump
pg_restore --list academy-backup.dump
createdb -h localhost -U postgres -O academy academy_restore_check
pg_restore -h localhost -U academy --exit-on-error --no-owner --dbname=academy_restore_check academy-backup.dump
~~~

Rehearse restore in isolation with outbound mail disabled. Verify Alembic revision, counts, representative reviews, school isolation and health before any cutover. Rotate keys and invalidate tickets after a compromise. Agree recovery targets and backup expiry with operators.

## Privacy and Unity

Review [Jamaica OIC data protection standards](https://www.oic.gov.jm/page/data-protection-standards) with qualified local counsel. Resolve lawful processing grounds, age and guardian verification, school authority, notices, registration obligations, retention and deletion of records and backups, subject access requests, international transfers, incident response and vendor agreements. The implemented acknowledgements do not establish compliance.

PEP Space Race retains its exported player and fullscreen handling. There is no reliable authenticated completion callback in the wrapper. A future Unity build can post a versioned message containing event type, build ID, one-time server-issued launch ID and event ID to its parent. The parent must check origin, iframe source, schema and a short expiry. A CSRF-protected endpoint must bind the launch to the current student and deduplicate events. Treat browser signals as unverified activity. Require server-verifiable outcomes before awarding any academic credit. No such endpoint or inferred score is active today.
