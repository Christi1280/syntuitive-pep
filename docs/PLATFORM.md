# Syntech Academy platform guide

[Student dashboard changes, verification and screenshots](STUDENT_REFINEMENTS.md) · 17 December 2026

See [public site and teacher review](TEACHER_REVIEW.md), [verification and implementation report](VERIFICATION.md), [technical and security audit](TECHNICAL_SECURITY_AUDIT.md), [deployment guide](DEPLOYMENT.md), [screenshots](platform/refined/) and [resumption log](../IMPLEMENTATION_PROGRESS.md).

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

The local fictional login reference is in `instance/DEV_ACCOUNTS.md`. Keep it private and update it if demo credentials change. Routine startup requires no seed command. After pulling a version with a new file in `migrations/versions`, stop the server, back up the database and run `flask --app dev db upgrade` once. The site cannot run against an older revision. Version `4c1d7a90e2b6` adds tables and columns and removes no row.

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

After the check succeeds and reports 4c1d7a90e2b6, run the following in the same window.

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
| platform | Approve or suspend schools, appoint staff, manage accounts, handle privacy requests and withdraw or restore resources |

Development verification and recovery links are written to instance/mail.local. Treat this file as private and never deploy it. Tests use a transient outbox. For a separate real administrator, target the intended database and use the CLI with a controlled email address. Both password prompts are hidden.

~~~powershell
& $python -m flask --app dev portal provision academyadmin admin@example.org
~~~

## Architecture and data model

Flask's application factory registers the public, practice, assessment and portal blueprints. Flask-Login loads an enabled verified account from the signed session and an unexpired server ticket. Flask-WTF checks portal forms and JSON requests. Existing practice and assessment endpoints keep their session token checks. SQLAlchemy manages request-scoped transactions. Alembic revision beb2ec387363 creates 19 tables and 4c1d7a90e2b6 adds four: mail, privacy_request, erasure and heartbeat. Timestamps use UTC Unix seconds.

| Tables | Relationships and purpose |
|---|---|
| account, consent, ticket, throttle | A unique username, one role and optional grade, school manager and contact address. Consent belongs to an account. Each consent keeps the version of the wording shown, how it was given, who gave it, its review and any withdrawal. `account.hold` pauses an account until its agreement is settled. Ticket digests identify single-use private links or revocable sessions, and `seen` records the last activity in a session. Throttles count requests per hashed endpoint, IP or username and ten-minute window |
| mail, privacy_request | Mail that is waiting or finished, without the private link. Privacy requests with their checks and outcome |
| erasure, heartbeat | Coded entries for erased accounts, and the last maintenance run |
| school, membership, room, enrollment | Unique school and staff pair, `school.suspended`, one owner per room, optional school and unique join code. Each student and room pair has one enrolment state |
| definition, edition, withdrawal | Mutable private draft or catalog identity, immutable content snapshots keyed by digest and a separate public availability override |
| assignment | Existing link table reused for a classroom and a fixed edition. The schedule, recipient, deck and attempt columns come from an earlier version and are inactive for new links. They stay because older rows still hold values |
| sitting, response, mark | A sitting has exactly one student or hashed guest owner, an edition and optional assignment. Question responses include revisions and flags. The sitting stores the deadline, position, submission summary and automatic marking rows. A single marking record separates draft and released feedback |
| study, rating | Deck version, order, index, latest update and completion for each round. One self-rating per card per round. Independent and classroom rounds remain separate |
| event, audit | An audit trail of administrative and marking actions, without marks. `event` belongs to a removed feature. Nothing reads or writes it now, and erasing an account clears its rows |

Foreign keys refuse to delete a record that others still depend on. Erasing an account removes the dependent rows in order, in one transaction. Indexed ownership and date columns support dashboard queries. JSON holds authored structures, snapshots, answers and derived summaries. Original platform materials stay in their existing files. Publishing uses a PostgreSQL transaction lock per slug. A published version is reused only for identical content. A change creates a new digest. Original topic metadata, scoring settings and the automatic marks for new submissions survive edits. Older records lacking automatic rows use their existing edition and the current engine. Retain engine compatibility and version any referenced art before replacing files.

## Access matrix

| Actor | Allowed | Excluded |
|---|---|---|
| Guest | Published practice, own session attempts for 24 hours, tab-local cards and game | Accounts, classes, teacher tools and other sessions |
| Student | Own dashboard, history, analytics, ratings, active classrooms and shared resources. May leave a classroom | Class rosters, other students, staff tools and unpublished drafts |
| Teacher | Own definitions, rooms and classroom submissions. School rooms require active staff membership | Independent study, unrelated classes and other teachers' drafts |
| School administrator | Own organization, staff approvals, class archive, statistics for five or more students, creating, recovering and releasing managed students | Other schools, individual work, learning indicators, marking, deleting accounts and finding out whether a username exists |
| Platform administrator | Account status, privacy requests, guardian reviews, email delivery, school approval and suspension, controlled staff appointments and revocation, catalog status, operations and audit summaries without marks | Generic database editing, teacher marking, learning indicators and answer review. An export after a verified request does contain the person's own answers |

New independent students register with a guardian contact, nickname and grade. Guardian confirmation records consent. Schools can attest documented authority and generate a private one-use setup link. Verify the recipient before handing it over. Teacher signup never grants school access. Invitations require teacher acceptance followed by administrator approval. A code creates a request. The teacher must approve it. Revocation of staff access closes school-room access. Disabling a teacher's account closes all of their classrooms to students until it is enabled again. A school's Reset access stops the old password at once. Previously submitted classroom records remain available to the authorized owner for marking. Students retain their own completed results when enrolment ends. A student who leaves a classroom keeps finished work in History, and the teacher keeps the work already submitted. A withdrawn official paper cannot be started. Attempts already submitted, their marks and solutions stay open to the people who could see them before. Never share real child data in screenshots.

## Dashboard workflows

The avatar opens the account menu. Use Tab or the arrow keys to move through options and Escape to close it. Home keeps the account signed in. Log Out uses the existing CSRF-protected POST. My Classrooms is in the student account menu. Teachers have Classrooms in their sidebar.

Students can search tests and sets by title. Changing the grade limits subjects to the correct pair. Reset restores the account grade. Library selections persist per account and library in the current browser tab. Practice status uses the latest submission and shows a previous final score separately if marking is pending. An active attempt takes priority. The Game link and Play Now open the same embedded Unity player. Touch-only and incompatible devices receive desktop guidance before the player loads.

History has separate test and flashcard tabs. Filter by title, date range, source, subject and status or change sort order. Dates use the submission time or the start time of an unfinished test, and the last recorded update for a study round. Flashcard rows identify their recorded version. Retired versions keep historical ratings and have no study action. Study links open the current workspace for that version.

Sharing, resharing or unsharing a resource closes unfinished work on the links it replaces. If anyone would be affected, the page first says how many students and tests or rounds, and changes nothing until the teacher confirms. If the number has grown by then, it asks again. Completed work is never touched.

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

### Flashcard rounds

A round can be finished only when every card in it has a rating. The server checks this, and a round keeps its cards and its type from start to finish. A focused round needs only its own cards. Rounds finished before this rule stay finished.

### School statistics

School administrators see totals only when at least five different students are in them. Smaller groups are replaced by an explanation. When only one group in a set is too small, a second is hidden as well, so it cannot be worked out by subtraction. Figures use up to 500 recent classroom tests. They are worked out at the first visit of the day and stay the same until the next, so they do not move when one student submits or one mark is released. Someone who compares them day after day in a small school could still infer a little, so treat them as internal. Teachers keep full access to their own students. The minimum is `AGGREGATE_MINIMUM` in [policies.py](../app/platform/policies.py).

### Suspending a school

A platform administrator can suspend a school and reactivate it. While it is suspended, its administrators see an explanation, and its classrooms close to teachers and students. Students can still log in, practice on their own and see finished work. Nothing is deleted, and reactivating restores the same access.

## Login and sessions

- Logins end after 30 minutes without activity (`SESSION_IDLE_MINUTES`) and always after 12 hours. A warning appears first, with a button to stay. Autosaving while someone types counts as activity. Background checks do not.
- When a session ends, text on the page stays there to copy. Saved answers are safe, and a test's own deadline keeps running.
- Limits on wrong passwords, per 10 minutes: 10 for one browser and username, 60 for one network and username, 100 for one username everywhere and 400 wrong passwords from one network. A browser that has logged in to the account before has its own allowance of 15 that nobody else can use up. So a classmate's mistakes do not block a student on their usual browser. On a new browser, a deliberate flood can still delay a student by up to 10 minutes.
- A new reset link replaces earlier ones. Using it logs the account out everywhere. Replies are the same whether or not a username exists.
- Schools cannot test for usernames. An invitation gets the same reply for any valid name, and new student usernames always end in four random digits.

## Privacy requests and consent

Everything here describes how the site works. It is not legal advice, and the wording and periods are drafts.

**Receiving a request.** Families use the form on the public privacy page or contact the platform administrator, who records it under **Privacy and data**. Either way the request opens a case. The form sends a link to the contact address on record. It never says whether an account exists.

**Checking who is asking.** Opening an email link shows control of the address, not guardianship. Before anything is shown, sent, changed or deleted, an administrator records how the person was checked and confirms that they may act for the account. Only the method is stored. Each sensitive step then asks for the administrator's own password.

| Request | What happens |
|---|---|
| Copy of the data | Made in memory as a zip with a readable page and a JSON file. The administrator downloads it, or emails a single-use link that lasts 24 hours. No copy is kept |
| Correction | Changes the name, grade or a staff member's email. A guardian's address is changed on the agreement page, which pauses the account until the new guardian agrees and is reviewed |
| Withdraw agreement | Ends every agreement and unused link, logs the student out and pauses the account. Nothing is deleted |
| Deletion | Shows what will go, then needs the username typed. It cannot be undone |

**What an export leaves out.** Passwords, private links, other people's accounts, unreleased marks and learning indicators. Names of the teacher and classmates are removed from titles and comments. This works on names, so a nickname, or a comment that describes someone, remains. Read an export before sending it if that is likely.

**What deletion removes.** For a student: the account, answers, marks, ratings, agreements, memberships, messages and links. For a teacher: personal details, unused drafts, unreleased comments, and their name in titles, instructions and released comments. The tests that students already took stay without an author, because they belong to those students' records. Classrooms are archived under a neutral name. What remains is a request record without a name, audit entries that no longer point at the person, and a coded entry that stops a backup from bringing the account back. A student's name is also taken out of comments on classmates' work. It is not searched for in tests, flashcards or classroom names that a teacher wrote, so ask the teacher to check those. Nicknames and descriptions are not detected.

Teachers and school administrators can remove a student from a classroom or school. They cannot delete an account. The school's Remove releases the account and pauses it until a guardian agrees.

**Agreements.** Each record keeps the wording version, notice version, date, method, the guardian's name and relationship, and the address used. Never edit wording that people have agreed to: add a version in [policies.py](../app/platform/policies.py). A paused account opens again only after a new agreement and an administrator's review. For a school-managed student, the school renews the agreement and an administrator reviews it. `GUARDIAN_REVIEW_REQUIRED=1` adds the same review to every new account.

**Limits of the consent process.** A child can enter their own address as a guardian's. The site records what the person states and lets an administrator check it, but it cannot prove age, identity or guardianship on its own.

### Retention

| Kept | Provisional period | Setting |
|---|---|---|
| Accounts nobody confirmed, with no work and no usable link | 7 days | `REGISTRATION_DAYS` |
| Private links and ended sessions | Until they expire | |
| Emailed export link | 24 hours, one use | `EXPORT_HOURS` |
| Mail delivery records, without address or content | 30 days | `MAIL_RECORD_DAYS` |
| Privacy requests nobody confirmed | 30 days | `REQUEST_UNCONFIRMED_DAYS` |
| Minimal record of a closed request | 365 days | `REQUEST_RECORD_DAYS` |
| Login entries in the audit trail | 180 days | `SIGN_IN_DAYS` |
| Coded list of erased accounts | Backup period plus 7 days | `BACKUP_DAYS` |
| Guest attempts | 24 hours | |
| Accounts, learning records and other audit entries | Until deleted. No period is set | |

`portal maintenance` applies these. Cleanup by age is off in local development unless `RETENTION_CLEANUP=1`. The Retention tab shows what is due.

### Decisions that need approval

A qualified professional should review [Jamaica's data protection standards](https://www.oic.gov.jm/page/data-protection-standards) and settle these before children's real data is used:

1. The privacy notice, the consent wording and the lawful basis for each use
2. How guardianship must be verified, and whether every new account waits for a review
3. Each retention period, including one for inactive accounts and learning records
4. School agreements, and what counts as documented authority
5. The privacy contact, any registration duty, and the steps and deadlines for a data breach
6. Whether keeping released comments and an unnamed test after a teacher's deletion is acceptable
7. Vendor agreements and transfers outside Jamaica, once a host and an email provider are chosen

Passing the automated tests does not establish legal compliance.

## Production operations

See the [deployment guide](DEPLOYMENT.md).

## PEP Space Race

The exported player and its fullscreen handling are unchanged. Three tasks belong in the Unity project and are still open:

1. Set `WebGLInput.captureAllKeyboardInput = false`, so that the page can receive keys. [game.js](../app/static/js/game.js) works around this today.
2. Replace the browser alert in the exported page with a readable error message.
3. Play a complete race, including the door questions and the finish, and check that both work. Only loading, sizing, fullscreen and keyboard exit have been checked here.

After a new export, run `python -m tests.check_game_browser` and check the page's security policy, which allows only the exact script in the exported page.

There is no reliable authenticated completion callback in the wrapper. A future Unity build can post a versioned message containing event type, build ID, one-time server-issued launch ID and event ID to its parent. The parent must check origin, iframe source, schema and a short expiry. A CSRF-protected endpoint must bind the launch to the current student and deduplicate events. Treat browser signals as unverified activity. Require server-verifiable outcomes before awarding any academic credit. No such endpoint or inferred score is active today.
