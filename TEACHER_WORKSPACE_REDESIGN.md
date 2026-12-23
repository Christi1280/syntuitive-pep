# Teacher workspace · 22 December 2026

Clean starting tree. Reviewed previous teacher report, models, controllers, scoring, templates and browser coverage. Baseline passed 71 tests in 31 seconds on isolated SQLite.

- [x] Overview · priority work and recent activity
- [x] Classrooms · active and archived filters
- [x] Tests · sharing state, totals and actions
- [x] Flashcards · sharing state and topic
- [x] Progress · filters, evidence and roster
- [x] Marking · status and queue
- [x] Test builder · selected question
- [x] Card builder · selected card
- [x] Grading · manual responses and score summary
- [x] Classroom · students, sharing and progress
- [x] Student · profile and grouped history
- [x] Settings · sections and ownership safeguard

Risks found include unguarded teacher deactivation, automatic items in manual marking, hidden older versions, and classroom filters resetting on navigation. Keep immutable editions, explicit save and release and existing role checks. Verification is recorded below.

First implementation complete. Teacher-only CSS, directory filters, editor selection, manual score summary and local tab navigation share existing components. Deactivation is blocked for active rooms or any unreleased pending scores, including archived rooms. Classroom analytics now load on the Progress tab. Validating integration and responsive behavior.

## Integration log

- Initial teacher backend checks passed 25 tests. Chrome covered the new mixed submission from creation through teacher feedback and card study, including join code rotation and removing the test member.
- An early browser run caught a form named action shadowing the submission URL. Fixed the fetch target. Rechecked the complete flow after preserving relative marking links.
- Inspected the 17 desktop views and representative small layouts in a browser gallery. The inherited student card direction stretched directory entries. Scoped the row direction, actions and more menu to faculty. A volume run covered a 33-person class, 97 pending submissions, a 60-question draft and a 100-card set. It checked keyboard selection, unsaved exit and simulated network failure.
- Final runs completed after extending failure handling to previews, showing archived classroom marking, adding progressive roster display and extending the browser checks.

## Review guide

The primary workspace uses the existing signed-in shell, icons, controls and typography. Teacher-only rules in faculty.css and faculty.js handle compact rows, split views, section navigation, keyboard focus and score feedback. The shared editor submission code retains input on failed saves. No new frontend framework, schema, dependency, account transfer or scheduled assignment behavior was introduced.

| Area | Implemented behavior and screenshot |
| --- | --- |
| [Overview](docs/platform/workspace/teacher.png) | Join requests, pending responses, unique students, recently active classrooms and direct actions. [Empty account](docs/platform/workspace/empty-teacher.png). |
| [Classroom directory](docs/platform/workspace/teacher-rooms.png) | Search by class or school, filter grade and active or archived status, create an independent or school classroom. Archived rooms have no management actions. |
| [Practice tests](docs/platform/workspace/teacher-tests.png) | Compact rows show total marks, timing, draft state, classrooms, dates and contextual actions. |
| [Flashcards](docs/platform/workspace/teacher-sets.png) | Topic, card count, sharing status and classroom versions. Draft comparisons reuse the publication digest without writing a new edition. |
| [Student Progress](docs/platform/workspace/performance.png) | Searchable roster, subject and time filters, final score averages, submission totals, rounds and expandable evidence. |
| [Marking](docs/platform/workspace/queue.png) | Pending work by default, separate draft, ready and released filters. Authorized archived rooms stay in the marking selector so previous submissions remain reachable. |
| [Test builder](docs/platform/workspace/builder.png) | Separate settings, item navigator, selected question, answer controls, grading hints, explicit save, preview and sharing. [Choice example](docs/platform/workspace/options.png). |
| [Card builder](docs/platform/workspace/card-builder.png) | Selected front and back editor, navigator, duplication, reorder and preview in the study player. |
| [Manual marking](docs/platform/workspace/volume-grading-1440.png) | Manual components only. Automatic points appear in the score summary. A separate review shows all items. Provisional percentages use only points already scored. Drafts, finalization and release remain distinct. |
| [Classroom](docs/platform/workspace/teacher-class.png) | Compact code controls, approval and removal. [Tests](docs/platform/workspace/shared-tests.png) and [sets](docs/platform/workspace/shared-sets.png) show completion counts for the shared version and flag changed drafts. [Progress](docs/platform/workspace/class-progress.png) loads on demand. |
| [Student profile](docs/platform/workspace/class-analytics.png) | Classroom identity, last activity, pending links, activity and accuracy side by side, tabbed tests, self-ratings and shared completion. |
| [Profile](docs/platform/workspace/teacher-settings.png) | Current school affiliations, [security](docs/platform/workspace/security.png) and [account](docs/platform/workspace/account.png). Account closure requires the current password and explicit confirmation. |

[Mobile overview](docs/platform/workspace/mobile-teacher.png) · [Mobile grading](docs/platform/workspace/volume-grading-390.png) · [Tablet editor](docs/platform/workspace/volume-test_editor-768.png) · [Tablet profile](docs/platform/workspace/volume-individual-768.png) · [All captures](docs/platform/workspace/)

## Final verification

| Check | Observed result |
| --- | --- |
| Python unittest discovery | 72 passed, 0 failed in 35.5 seconds |
| Isolated PostgreSQL 17 after applying the existing migration | 25 passed, 0 failed in 15.4 seconds. These repeat the platform subset |
| Platform Chrome walkthrough | Passed with fictional accounts. Created a room, rotated the code, approved enrolment, authored and previewed both resource types, shared, submitted, marked, released, studied, verified progress and removed the member. Also checked student, public, game and administrator paths. |
| Teacher volume and failure walkthrough | Passed including keyboard item selection, local filters, reordering, duplicate and removal, large saves, failed save retention and cancelling navigation |
| Guest flashcards and results browser scripts | Both passed with captures redirected to the ignored instance directory |
| Supplemental SQLite check | Saved one of two written marks, rejected incomplete finalization, released 4/5 including one automatic point, verified queue removal. An automatic-only submission stayed out of the queue and rejected a marking POST. |
| Authorization | Covered unrelated school, classroom, student and builder URLs, direct review URLs, unauthorized role, premature answer release, invalid password, session invalidation and deactivation with and without responsibilities. |
| Repository checks | Git whitespace check passed. Report links checked against local captures. |

The volume test used 24 active teacher classrooms, 33 enrolled students in one class, 32 tests, 31 sets, 102 submissions and 97 pending submissions. Chrome visited all 17 requested views at 1920, 1440, 1024, 768, 390 and 320 CSS pixels without document overflow. The 17 local navigation measurements ranged from 67 to 305 ms, median 112 ms. The 60-question editor loaded in 197 ms and the 100-card editor in 88 ms. These are single headless Chrome page loads on in-memory SQLite. Production latency and concurrency were not measured.

## Scope and remaining limits

- Deactivation is blocked while a teacher owns active rooms or has unreleased pending results, including archived rooms. Archive after releasing marks. If school access was revoked, an administrator must resolve it. Historical submissions remain stored.
- Explicit saves require valid items. There is no background autosave or multi-tab merge. Avoid editing a draft in two tabs. Existing drafts may lack update dates.
- Sharing a replacement keeps completed history and closes unfinished work on retired links under the existing rules. Teacher evidence uses the latest 100 submissions. Attempt tables paginate by 20. Flashcard activity shows the latest 20 rounds. Directory and roster controls progressively reveal rows already loaded in the browser.
- Current teacher-authored items support text, sections and rubrics. The redesign does not add a new media authoring format. Mobile checks used emulation. Keyboard checks and visual inspection do not constitute a formal accessibility audit.
- No unresolved test failures or migration steps. Existing demo records were not reset or reseeded.

## Files and startup

Changed app/platform/activity.py, auth.py, builder.py, core.py, dashboards.py, rooms.py and storage.py. Added app/static/css/faculty.css and app/static/js/faculty.js. Updated builder.js and workspace.js. Updated templates for the portal, sidebar, teacher dashboard, classroom, library, builders, performance, marking, submissions, rounds and settings. Updated tests/test_platform.py and tests/check_platform_browser.py and added tests/check_teacher_browser.py.

Run in PowerShell using the configured local PostgreSQL password file and normal signing key.

~~~powershell
Set-Location D:\GitHub\syntuitive-pep
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'postgresql+psycopg://academy@localhost:5432/academy_demo'
.\.venv\Scripts\python.exe run.py
~~~

Open [local login](http://127.0.0.1:5000/login). Use taylor for Blue Bay Primary, Grade 5 Learning club, River and Area. Use coach for an independent teacher and ellis for a separate school. Use river in another browser profile for student-side review. These accounts retain their existing local demo credentials.
