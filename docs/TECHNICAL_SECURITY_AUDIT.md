# Technical and security audit

> **Two parts.** The [remediation of 26 December 2026](#remediation-26-december-2026) at the end gives the current state of every finding. Everything before it is the original audit of 25 December, kept as it was written, so its statuses and counts are historical.

25 December 2026. Branch `claude-test` at `b6c6258`, plus the uncommitted corrections described here. `main` held the same files when the audit began.

## Executive summary

**The application code is technically ready for a small, supervised private beta. It is not ready for public launch.**

No critical defect was found. Four high-severity defects were confirmed, and all four are corrected:

1. One unusual character in a student's answer could permanently break the teacher's dashboard, marking and class analytics.
2. The documented production command made every visitor share one login limit, so a few wrong passwords could lock everyone out.
3. An answer typed without a pause was not saved, and was lost if the timer ran out.
4. Pressing Enter in an answer box moved the student back to the previous question.

Permission checks held up. A probe of 4,026 requests across ten roles found no route by which one person could read or change another's private work. A review of accounts, classrooms, marking and administration found narrower gaps, which are also corrected.

What stands between the project and launch is mostly outside the code: hosting, email delivery, backups, monitoring, and decisions about children's data. **The privacy decisions apply to the beta too if real children take part.**

| Severity | Corrected | Unresolved |
| --- | --- | --- |
| Critical | 0 | 0 |
| High | 4 | 1 (children's data lifecycle) |
| Medium | 11 | 5 |
| Low | 11 | 9 |

Status words used below:

- **Verified and corrected**: reproduced, fixed and tested.
- **Verified, unresolved**: confirmed, but the fix needs a decision or a larger change.
- **Not verified**: outside what could be checked here.
- **Depends on production or external review**: cannot be settled in this repository.

## Scope and method

The audit covered accounts, permissions, tests, flashcards, teacher and administrator functions, the database, web security, children's privacy, the frontend, PEP Space Race, production configuration, code quality and the test suite.

- Manual code review, with three independent review passes on permissions, the frontend and the test suite. Their findings were rechecked before any change.
- Every database check used in-memory SQLite or a disposable PostgreSQL 17.12 server on this computer, with invented accounts. The working database `academy_demo` was not read, changed or tested.
- Checks included hostile requests, simultaneous requests, a large generated dataset, a two-process Waitress rehearsal, migrations, a backup and restore, dependency and static scans, and real Chrome.
- Severity reflects the likely effect on students, teachers and their data, and how easily it happens.

Nothing was committed, deployed or purchased. Educational content, scoring values, branding and the Unity export are unchanged.

## High-severity findings

### H1. One character could disable a teacher's pages

**Verified and corrected.** [scoring.py](../app/assessment/scoring.py), [builder.py](../app/platform/builder.py)

- **Evidence:** PostgreSQL stores a NUL character or half of an emoji pair in a JSON column but cannot query it. After one student submitted such an answer, the teacher's dashboard, marking, analytics and classroom performance, and the student's own home and progress pages, returned error 500 on every visit.
- **Impact:** any enrolled student could cause it with one request. No data was exposed, but recovery needed a manual database edit.
- **Correction:** those characters are removed from answers before storage. The resource builder refuses them with a clear message.
- **Existing data:** the fix does not repair rows saved earlier. See [Check existing data](#check-existing-data).

### H2. Every visitor shared one rate limit behind the proxy

**Verified and corrected in the documentation. Depends on production** for the proxy itself. [PLATFORM.md](PLATFORM.md)

- **Evidence:** with the documented Waitress command, 20 different client addresses were counted as one. The first 15 attempts on a username got the normal reply and the next 5 were refused. With the corrected options all 20 were treated separately.
- **Impact:** a few mistyped passwords, or one hostile visitor, could stop logins across the site.
- **Correction:** the command now trusts the forwarded address from the local proxy only and discards other proxy headers. The proxy must set `X-Forwarded-For`.

### H3. Continuous typing was not saved

**Verified and corrected.** [assessment.js](../app/static/js/assessment.js)

- **Evidence:** autosave waited for a pause in typing, so a student who kept typing had nothing saved. At time-up, that text was lost.
- **Correction:** answers now save at least every two seconds while typing, again in the last three seconds, and when a lost connection returns.

### H4. Enter moved to the previous question

**Verified and corrected.** [assessment.js](../app/static/js/assessment.js)

- **Evidence:** Enter in a one-line answer pressed the form's first button, which is Previous.
- **Correction:** Enter no longer leaves the question.

### H5. No complete way to erase, export or retain children's data

**Verified, unresolved.** Needs a policy decision and legal advice.

- There is no tool to export or erase a child's record, and no retention period.
- Unconfirmed registrations are kept indefinitely. A mistyped guardian email cannot be corrected.
- Consent is recorded, but not the wording shown, the address used or any withdrawal. A child could enter their own email address as the guardian's.
- There is no privacy notice or privacy contact on the site.

**Recommendation:** agree a retention schedule, then add an administrator export and erase process, deletion of unconfirmed registrations after about seven days, versioned consent wording, and withdrawal. Until then, handle requests by a written manual procedure.

## Medium-severity findings

### Verified and corrected

| # | Finding and impact | Correction | Component |
| --- | --- | --- | --- |
| M1 | A disabled teacher's classrooms stayed open, and students could still join | They close until the account is enabled again | [rooms.py](../app/platform/rooms.py), [dashboards.py](../app/platform/dashboards.py) |
| M2 | Account recovery took 469 ms for a real username and 17 ms for an unknown one, and failed only for real ones when email was down. This revealed who has an account, and a slow mail server could tie up the site | Mail is sent in the background after the link is saved | [auth.py](../app/platform/auth.py) |
| M3 | Starting the same work twice at once, after an overdue attempt, made duplicate attempts in 3 of 12 trials and sometimes an error | One attempt every time: 0 of 12 | [rooms.py](../app/platform/rooms.py), [storage.py](../app/platform/storage.py) |
| M4 | Saving an answer waited on unrelated edits to the classroom or resource (1.52 s in the test) | Only the needed row is locked (0.03 s) | [rooms.py](../app/platform/rooms.py), [learning.py](../app/platform/learning.py) |
| M5 | No Content Security Policy or HTTPS-only instruction, so nothing limited an injected script | Both added. Inline scripts moved to files. The game has its own narrower exception | [core.py](../app/platform/core.py), [wsgi.py](../wsgi.py) |
| M6 | Keyboard users could not leave the game | Tab now leaves the player | [game.js](../app/static/js/game.js) |
| M7 | After a session ended, tests and the builder showed a general save error | The message says the person is logged out or the test is closed, and to copy new text | [assessment.js](../app/static/js/assessment.js), [workspace.js](../app/static/js/workspace.js) |
| M8 | One failed flashcard save stopped all later saves | Ratings are kept and retried while the page is open | [flashcards.js](../app/static/js/flashcards.js) |
| M9 | Double-clicking a form could repeat the action or show an error for work that had succeeded | A repeated submit is ignored for 10 seconds | [workspace.js](../app/static/js/workspace.js) |
| M10 | Unreadable text in a number box was reported as saved | It now says “Enter a valid number” | [assessment.js](../app/static/js/assessment.js) |
| M11 | On a slow connection the game page stopped checking and told people to reload, restarting a 25 MB download | It says the game is still loading and keeps checking | [game.js](../app/static/js/game.js) |

### Verified, unresolved

| # | Finding | Recommendation |
| --- | --- | --- |
| M12 | Resharing or unsharing a resource closes attempts in progress. This is the documented rule, but teachers get no warning | Show how many students are working before confirming |
| M13 | Results for a withdrawn public paper are hidden, although the administrator page says past work stays in history | Decide which is intended, then align the page or the behavior |
| M14 | School analytics have no minimum group size, so a very small group can reveal one child's results | Hide figures below an agreed number, such as five |
| M15 | A platform administrator cannot suspend a whole school, and a student cannot leave a class | Add both before wider use. Until then, disable accounts individually and ask teachers to remove students |
| M16 | School and platform lists of classrooms, students and schools are not split into pages | Add paging as numbers grow. Speed was acceptable at the volume tested |

## Low-severity findings

### Verified and corrected

| # | Finding | Correction |
| --- | --- | --- |
| L1 | After a school used Reset access, the old password still worked | The old password stops at once |
| L2 | Guesses against one username from many addresses had no overall limit | 100 per username in 10 minutes, alongside the existing 15 per address |
| L3 | A whole school on one address could reach the login limit | Raised from 150 to 600 per address. Username limits still stop guessing |
| L4 | Very large IDs and NUL characters in searches caused error 500 and filled the audit list | They return “not found” |
| L5 | Platform administrators could read marks, including unreleased ones, in the audit list | They see that marking happened, without the marks |
| L6 | A reset link worked again after an account was disabled and re-enabled | Disabling cancels all links |
| L7 | An accepted answer written with a final full stop could never be matched | Both sides are compared in the same way. No answer key changed |
| L8 | Guests could create unlimited attempts | 300 per address in 10 minutes |
| L9 | Production faults gave a bare page and logs that could not be traced | The styled error page is shown. Logs give the exception type and code location, without values |
| L10 | The results page overflowed by 34 px on a 390 px phone, and Enter in the builder opened Preview | Both fixed |
| L11 | Unused in-memory attempt storage, and a boundary test that passed for the wrong reason | Storage removed, test corrected |

### Verified, unresolved

| # | Finding |
| --- | --- |
| L12 | The per-address username limit of 15 lets one child on a school network block a classmate's login for up to 10 minutes |
| L13 | A second reset link does not cancel the first. Both expire |
| L14 | School administrators can learn whether a username exists, and its role, through invitations and account setup |
| L15 | Marks remain in the stored audit text, though administrators no longer see them. Activity rows in `event` are written but never shown |
| L16 | A flashcard round can be finished without rating any card |
| L17 | If the reply to the first save of a new draft is lost, saving again can create a second draft |
| L18 | If the connection is down when the timer ends, Chrome's own error page appears. Answers already saved are safe |
| L19 | Sessions end after 12 hours but have no shorter idle limit, which matters on shared computers |
| L20 | Mail waiting to be sent is lost if the server restarts, a trade-off of the M2 correction. The person must request another link |

## Informational

- Answers typed with a curly apostrophe do not match a straight one. This is a scoring rule, so it was left for an educational decision.
- Unused files remain: `assign.html`, `legacy_practice.html`, `notifications.html`, `practice.js` and some old assignment columns. They are harmless.
- Static files have no version in their address, there is no automated build check, and some pages skip a heading level.

**Changes that belong in Unity.** Set `WebGLInput.captureAllKeyboardInput = false`, and replace the browser alert in the exported page with a readable message. The website works around the first.

## What held up

- **Permissions:** changed IDs, roles and ownership fields were rejected or ignored for guests, students, teachers, school staff and platform administrators. Access ended promptly after removal or revocation.
- **Performance indicators:** absent from all 26 student, school and platform pages checked. Only the classroom's own teacher sees them.
- **Answers and marks:** correct answers are absent from active tests. Unreleased marks and feedback stay hidden from students.
- **Web security:** every form has CSRF protection, redirects stay on the site, templates escape user text, and sessions can be revoked.
- **Secrets and dependencies:** no secrets were found in tracked files or git history. `pip-audit` found no known vulnerabilities, and Bandit found nothing at medium severity or above. No dependency was changed.

## Database and performance

Migration to the current revision, the comparison with the models, and downgrade all passed on PostgreSQL. No migration was added.

| Check | Result |
| --- | --- |
| Test volume | 96,007 attempts, 384,012 answers, 12,611 accounts, 803 classrooms (187 MB) |
| Page time at that volume | 21–131 ms, with 9–32 queries per page. No query count grew with the number of rows |
| 30 students starting at once | 30 attempts, no errors, slowest 1.84 s |
| Autosave | About 25 ms, or roughly 40 a second per server process |
| Backup and restore | 18.6 s with matching row and constraint counts |
| Two server processes | Shared sessions correctly and recovered after every database connection was cut |

These figures come from one development computer. They show that the design is sound, not how a production host will perform.

### Check existing data

Before launch, run this read-only query on any PostgreSQL database used before the H1 correction. It should return no rows. It took about 50 seconds at the test volume. Take a backup before repairing any row it finds.

```sql
WITH stored(source, id, body) AS (
  SELECT 'response', id, values_map::text FROM response
  UNION ALL SELECT 'definition', id, draft::text FROM definition
  UNION ALL SELECT 'edition', id, snapshot::text FROM edition
  UNION ALL SELECT 'sitting', id, result::text FROM sitting
  UNION ALL SELECT 'mark', id, concat(draft, released) FROM mark
)
SELECT source, id FROM stored
WHERE body ~ '\\u0000|\\ud[89ab]..(?!\\ud[c-f])|(?<!\\ud[89ab]..)\\ud[c-f]';
```

## Tests

### Review of the existing suite

No assertion had been weakened to hide a failure. Earlier removals matched product changes. Two useful checks were lost along the way: reviewing a past attempt against its original edition, which is covered again, and the flashcard completion rule (L16).

The suite had important gaps. Of 63 deliberate faults introduced one at a time, 33 went unnoticed, including removing the ownership check on student and guest attempts.

### Tests added

- [test_access.py](../tests/test_access.py), 21 tests: attempt ownership, expiry, stale forms, historical editions, classroom and school boundaries, marking and release, sessions and administrator limits.
- [test_security.py](../tests/test_security.py), 16 tests: H1, M1–M3, M5, L1–L9, simultaneous submissions and the production configuration.
- [check_reliability_browser.py](../tests/check_reliability_browser.py), six browser checks: typing, connection loss, flashcards, repeated clicks, phone layout and the game.
- [isolated.py](../tests/isolated.py) gives each test its own data.

Run against the original code, 14 of the security tests failed and one stopped with an error, as intended. The new tests also caught all 35 deliberate faults used to check them.

### Final results

| Run | Result |
| --- | --- |
| Original suite before changes | 83 tests, passed (the optional Chrome test was skipped) |
| Full suite after changes, SQLite | 120 tests, passed. The Chrome test and three PostgreSQL-only tests were skipped here and passed in the runs below |
| PostgreSQL | Platform 35, access 21, security 16: all passed |
| Chrome | Embedded browser test and all six browser modules passed: platform, teacher, results, flashcards, game and reliability |

Browser modules ran in a separate copy, so the tracked screenshots are unchanged. M4 was measured directly and has no timing test in the suite.

## Before the private beta

1. Serve the site over HTTPS through a proxy that sets the real client address and passes the permitted host name. Use the Waitress command in [PLATFORM.md](PLATFORM.md).
2. Send real confirmation and reset emails, and check delivery and spam handling.
3. Schedule `portal maintenance` every few minutes. It closes overdue attempts and clears old guest work.
4. Schedule backups and restore one on the production host.
5. Watch `/health` and the logs from outside the server, and name who responds.
6. If real children take part, get advice first on consent, the privacy notice and retention, and have a manual process for access and deletion requests.
7. Keep to a few known schools or families. Tell teachers not to reshare or unshare a resource while students are working (M12).

## Before public launch

1. Resolve H5 and complete the legal review below.
2. Decide M12 to M14, and add school suspension (M15).
3. Use a restricted database account for the site and a separate one for migrations. Keep secrets in the host's secret store.
4. Test load on the production host, including compressed delivery of static files and the game with the same security headers.
5. Commission an independent penetration test of the deployed site.
6. Run the test suite automatically on every change.

**Legal review.** Passing these technical checks does not establish legal compliance. A qualified professional should review Jamaica's Data Protection Act, any registration or reporting duty, guardian verification, school agreements, retention and the privacy notice.

## Can wait until after launch

Paging long lists (M16), the remaining low-severity items, versioned static files, removal of unused files, heading levels, the apostrophe rule and the Unity changes.

## Not verified

- The production host, proxy, certificate, DNS, firewall, email provider, monitoring and backups. None exists in this repository.
- Contents of the working database `academy_demo`.
- Safari, Firefox, physical phones and tablets, and full use with a screen reader. Browser checks used desktop Chrome with phone-sized windows.
- A complete race in PEP Space Race. Loading, keyboard exit, fullscreen and the fallback were checked, but not game mechanics or questions.
- The accuracy of educational content and answer keys beyond automated consistency checks.

## Overall assessment

**Private beta: technically ready, once the seven steps above are complete.** The code protects each person's work, keeps answers reliably, handled realistic volumes in testing, and has regression tests around its most important boundaries.

**Public launch: not ready.** The children's data process, legal review, production infrastructure and an independent test of the deployed site must be completed first.

---

# Remediation, 26 December 2026

Same branch, uncommitted. This part records what was done about the findings the audit left open, and what is still open. Nothing was committed, deployed, purchased or connected to an outside service. The Unity project and its export are unchanged.

## Current position

**The code is ready for a small, supervised beta once a host exists and the privacy decisions are made. It is not ready for public launch.**

All 14 medium and low findings that were left open have been resolved. H5 is only partly resolved, because its remaining part is a legal and policy decision that code cannot make.

| Severity | Resolved | Partly resolved | Open |
| --- | --- | --- | --- |
| High | 4 | 1 (H5: needs legal approval) | 0 |
| Medium | 16 | 0 | 0 |
| Low | 20 | 0 | 0 |

## What changed for each finding

### H5. Children's data. Partly resolved

**Built and tested:** a Privacy and data section for platform administrators, covering requests, guardian agreements and retention. It handles access, export, correction, withdrawal and deletion. How each one works, what it leaves out and its limits are in the [platform guide](PLATFORM.md#privacy-requests-and-consent). There are still four account types and no parent account.

- **Identity:** nothing is shown, sent, changed or deleted until an administrator has recorded how the person was checked and entered their own password. Opening an email link is never treated as proof of guardianship.
- **Export:** a zip made in memory, downloaded once or sent as a single-use link. No copy is kept.
- **Deletion:** removes the account and everything that points at it in one transaction, ends sessions and old links, and clears names from the audit trail. A coded list kept outside the database erases the account again if a backup is restored.
- **Consent:** versioned wording, time, method, guardian and review. Withdrawal pauses the account at once, and a paused account opens only after a new agreement and a review. A wrong guardian address can be corrected without leaving old links alive.
- **Retention:** configurable periods applied by the existing maintenance command, including unconfirmed registrations after seven days.
- **Notice:** public, versioned and marked as a draft. No contact is invented.

**Still open, and a launch blocker:** legal review of the notice, consent wording, lawful basis, retention periods, guardian verification and school authority, plus a real privacy contact. A child can still enter their own address as a guardian's, and only a person can catch that.

### Medium

| # | Status | What was done |
| --- | --- | --- |
| M12 | Resolved | Sharing, resharing, unsharing, removing a student and archiving first say how many students and pieces of unfinished work are affected. Cancel changes nothing. If more students start before the teacher confirms, the page asks again. Completed work is never closed |
| M13 | Resolved | A withdrawn official paper cannot be started or resumed. Submitted attempts, marks and solutions stay open to whoever could see them. The administrator text now says so |
| M14 | Resolved | School figures need five different students. Smaller groups are explained instead of shown, and a second group is hidden when one could be found by subtraction. Figures change once a day. No student indicator reaches schools, administrators or students |
| M15 | Resolved | Platform administrators can suspend and reactivate a school. Students can leave a classroom and keep their finished work |
| M16 | Resolved | Schools, accounts, classrooms, students, staff, audit entries, mail and privacy requests are split into pages on the server, keeping search, filters and order |

### Low

| # | Status | What was done |
| --- | --- | --- |
| L12 | Resolved, with a limit | A browser that has logged in before has its own allowance, so classmates cannot block it. Limits per browser, network, username and network-wide guessing remain. On a new browser, a deliberate flood can still delay a login by up to 10 minutes |
| L13 | Resolved | A new reset link replaces earlier ones, and using one logs the account out everywhere |
| L14 | Resolved | Invitations get the same reply for any valid username, and stay by name until the person accepts. New student usernames always get four digits, so creating one tests nothing |
| L15 | Resolved in code | New entries hold no marks. `portal scrub` counts old ones and removes them only with `--apply`. The working database had none. Nothing writes or reads `event` now. Its rows were left alone |
| L16 | Resolved | A round finishes only when each of its cards is rated, and it cannot be made smaller to get there. The server decides. Earlier finished rounds stay finished |
| L17 | Resolved | The first save carries a key, so repeating it finds the same draft |
| L18 | Resolved | If time runs out while offline, the page stays, says what is known, reconnects by itself and then opens the results |
| L19 | Resolved | Sessions end after 30 minutes without activity, configurable, with a warning first. Background checks do not count as activity. The 12-hour limit and test deadlines are unchanged |
| L20 | Resolved | Mail waits in PostgreSQL, survives a restart and is retried until its link expires. No private link is stored. Real delivery is untested, because no provider is connected |

### Informational

| Item | Status |
| --- | --- |
| Curly and straight apostrophes | Resolved. They match when a typed answer is compared. No answer key or question changed |
| Unused files | Resolved. `assign.html`, `legacy_practice.html`, `notifications.html` and `practice.js` were confirmed unused and removed |
| Old assignment columns and `event` | Kept. Three rows in the working database still hold an old due date, so a removal needs its own decision |
| Static file versions | Resolved. Each address carries a fingerprint. The game is left out |
| Automated checks | Resolved in the repository. The workflow has not run on GitHub yet, because nothing was pushed. It was rehearsed locally in a clean copy |
| Heading levels | Resolved on the 57 pages and states checked |
| Unity changes | Open. See below |

## Problems found and fixed along the way

- After an official paper was withdrawn, pictures in old attempts failed with error 500.
- The first version of the consent work had real gaps, found by independent review before anything was released. A withdrawal could leave a waiting agreement alive on a paused account. The same address could reopen an account an administrator had declined. A guardian's address could be changed without an identity check. All three have regression tests.
- Exports first included classroom names and comments that could name a teacher or classmate. Names are now removed.
- A focused round of a few cards could count as finishing the whole set.

### Independent review

Separate reviews covered permissions and concurrency, privacy, and then the finished diff. The last one found no high or medium issue. It confirmed three low ones, which are fixed and tested: a school's percentage moved as soon as one student's marks were released, exports missed very short and lowercase names, and a deleted student's name could stay in comments to classmates. A design reviewer looked at the new screens twice. The second visit found nothing major.

## Database

- **Read-only check of `academy_demo`:** the query above was run in a read-only transaction. It returned **0 damaged rows**, and no audit entry held marks. Nothing was changed by the check. The database was then at revision `beb2ec387363`.
- **Migration `4c1d7a90e2b6`** adds `mail`, `privacy_request`, `erasure` and `heartbeat`, and columns for consent details, account pauses, session activity, school suspension and first-save keys. It fills in how each earlier consent was given and the username on open invitations. It removes no row. The current code needs it. **It was applied to `academy_demo` on 26 December 2026**, after a backup was restored elsewhere and matched. Every row in the original 20 tables was unchanged afterwards. Any other database needs its own backup and `flask --app dev db upgrade`.

## Verification

| Check | Result |
| --- | --- |
| Test suite, SQLite | 204 tests, none failing. 9 were skipped: 8 need PostgreSQL and 1 needs Chrome |
| Test suite, PostgreSQL 17 | 204 tests, none failing. Only the Chrome test was skipped |
| Chrome test and browser modules | Passed: embedded test, platform, teacher, results, flashcards, game, and all 11 reliability checks |
| Migrations | Up from old data, down, up again, and no difference from the models |
| Layout sweep | 57 pages and states at 1366, 768 and 390 px: no sideways overflow, skipped headings, unnamed controls or script errors |
| Dependencies and code | `pip-audit` found nothing known. Bandit found nothing at medium severity or above |
| Restricted database accounts | The site ran, and could not create, drop or truncate a table |
| Backup and deletion | An erased account came back with a restore and was erased again from the list |

New test files are [test_privacy.py](../tests/test_privacy.py), [test_operations.py](../tests/test_operations.py) and [check_migrations.py](../tests/check_migrations.py), and [check_reliability_browser.py](../tests/check_reliability_browser.py) gained five checks. Everything used invented accounts in SQLite or on a disposable PostgreSQL server. Earlier tests changed only where a rule did: confirming before unfinished work closes, guardian details on an agreement, digits after school usernames, a rating for every flashcard, and open results after a paper is withdrawn. One test was removed with the unused script it read.

**Limits that remain by design**

- Name removal works on names. Nicknames, descriptions, and names a teacher typed inside tests, flashcards or classroom names can remain.
- School figures change once a day. Comparing days in a small school could still hint at a result.
- Removing a teacher from a school closes their classrooms at once, without the warning about unfinished work.
- An account erased within minutes before a disk loss may be missing from the erasure list.

## Unity tasks still open

1. Set `WebGLInput.captureAllKeyboardInput = false`.
2. Replace the exported browser alert with a readable error.
3. Play a complete race, including the door questions and the finish.

## Launch blockers

1. Legal approval of the privacy notice, consent, retention and guardian verification, and a real privacy contact.
2. A production host with HTTPS, restricted database accounts, monitoring and a tested schedule. See the [deployment guide](DEPLOYMENT.md).
3. A connected and tested email provider. Without it, nobody can confirm an account or reset a password.
4. Encrypted backups that expire, the erasure list on another disk, and a restore rehearsed on that host.
5. An independent penetration test of the deployed site, before a public launch.

## Not verified

- Anything on a production host: proxy, certificate, real mail, monitoring, backups or load.
- The workflow on GitHub's own runners.
- Safari and Firefox. Their engines are not installed here, so nothing about them was even simulated.
- Physical phones, tablets and screen readers. Phone checks used desktop Chrome at phone widths.
- A complete game race.

Passing these checks does not establish legal compliance or complete security.
