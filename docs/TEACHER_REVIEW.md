# Public website and teacher review · 21 December 2026

## Existing Windows installation

Run from PowerShell. The local PostgreSQL password file already matches localhost. Preserve your usual signing key in the shell to keep sessions across restarts.

~~~powershell
Set-Location D:\GitHub\syntuitive-pep
$env:APP_ENV = 'development'
$env:DATABASE_URL = 'postgresql+psycopg://academy@localhost:5432/academy_demo'
.\.venv\Scripts\python.exe run.py
~~~

Open [the homepage](http://127.0.0.1:5000/) or [log in](http://127.0.0.1:5000/login). Without DATABASE_URL the local launcher defaults to a separate SQLite file.

I changed only the 11 verified, enabled fictional identities matching the seeded usernames, roles and exact example.invalid addresses. The one-time operation checked the development configuration, database name, role and loopback server address. It used Werkzeug hashes, advanced session epochs and invalidated outstanding tickets. All 11 authenticated through the login route and reached the appropriate dashboard. Credentials are in the private handoff. No reset command or shared password was added to the application. Keep this database local.

## Implementation and screenshots

| Area | What to review |
| --- | --- |
| [Homepage](platform/teacher-review/homepage.png) | Original hero, aligned grades and activities, consistent tool icons and an actual [single-player capture](../app/static/images/home/space-race.png) from the existing Unity build. |
| [Public game](platform/teacher-review/public-game.png) | Native fullscreen, compact instructions below the frame, WebGL checks and frame cleanup shared with signed-in play. |
| [Practice](platform/teacher-review/public-practice.png) and [flashcards](platform/teacher-review/public-cards.png) | Title and topic discovery, grade and subject controls and an explanation of guest progress. Only the public catalogue is queried. |
| [Overview](platform/teacher-review/teacher.png) | Teacher greeting, distinct enrolments, active classes, all created resources including archived items, pending submissions, requests, updated drafts and recent classroom activity. |
| [Classrooms](platform/teacher-review/teacher-rooms.png) and [details](platform/teacher-review/teacher-class.png) | Existing code management, approval, removal and archive actions. New tabs for [tests](platform/teacher-review/shared-tests.png), [sets](platform/teacher-review/shared-sets.png) and progress. Sharing the latest draft here replaces only this room’s copy. |
| [Practice library](platform/teacher-review/teacher-tests.png) and [builder](platform/teacher-review/options.png) | New answer controls, question duplication, total marks, timing policies enforced on the server and [interactive preview](platform/teacher-review/preview.png) using the student question panel. |
| [Set library](platform/teacher-review/teacher-sets.png) and [builder](platform/teacher-review/card-builder.png) | Topic and description, duplication, reordering and [preview](platform/teacher-review/card-preview.png) using the study player. |
| [Student Progress](platform/teacher-review/performance.png) and [individual progress](platform/teacher-review/class-analytics.png) | Searchable roster per class, submitted attempts, average final scores, completed study rounds, last activity, shared resource completion, subject and topic evidence. |
| [Marking queue](platform/teacher-review/queue.png) and [submission](platform/teacher-review/marking.png) | Classroom, subject, date, assessment, learner and workflow filters. Reused rubrics, draft, finalization and release checks. |
| [Settings](platform/teacher-review/teacher-settings.png) | Existing shared profile, password and account controls. Membership approvals remain separate. |
| Mobile | [Home](platform/teacher-review/mobile-home.png), [overview](platform/teacher-review/mobile-teacher.png), [class](platform/teacher-review/mobile-class.png), [builder](platform/teacher-review/mobile-builder.png) and [queue](platform/teacher-review/mobile-queue.png). |

## Data and limits

No migration, dependencies, curriculum changes or Unity rebuild. Reused classroom ownership, active school membership checks, CSRF, assessment scoring, versioned editions, classroom links, history and ratings. The builder publishes to the full checked list. Use a classroom tab for a single-room change. Retiring a link closes unfinished attempts on it. Completed history stays available. New set versions start fresh progress and keep earlier study records.

Draft saving is explicit and requires valid items. Preview saves the draft without producing a student attempt. Earlier drafts without timestamps display an unavailable date. Teacher subject evidence uses up to 100 submissions. Activity tables show 20 attempts per page and the latest 20 study rounds. Mobile checks use browser emulation.

## Files touched in this pass

- app/platform/ — activity.py, builder.py, dashboards.py, rooms.py
- app/static/css/ — styles.css, practice-library.css, workspace.css
- app/static/js/ — builder.js, game.js, portal.js, workspace.js, new papers.js and preview.js
- app/static/images/home/space-race.png
- app/templates/ — builder.html, classroom.html, components.html, flashcards.html, game.html, index.html, library.html, performance.html, practice.html, preview.html, sidebar.html, study.html, submissions.html, teacher.html
- tests/ — test_platform.py, check_flashcards_browser.py and check_platform_browser.py
- docs/ — PLATFORM.md, TEACHER_REVIEW.md and [review screenshots](platform/teacher-review/)

## Verification

- Chrome authenticated and logged out all 11 local accounts against PostgreSQL. The five students and three teachers reached /dashboard, the two school administrators reached /school and the platform administrator reached /admin.
- The 71-test discovery suite passed. All 24 platform tests also passed separately against an isolated PostgreSQL 17 database upgraded to beb2ec387363.
- In a separate temporary database, a teacher created a room, approved a join request and authored a mixed test. The student submitted it. The teacher saved, finalized and released the written mark. The student received feedback, then studied and rated a newly authored set. [Individual progress](platform/teacher-review/verified-progress.png) showed the final score and rated card.
- Chrome checked horizontal fit at 1920, 1440, 1024, 768, 390 and 320 CSS pixels, followed the public footer links and verified equal desktop grade widths. Both game pages entered and exited Unity fullscreen and disposed of the frame after navigation. Audio was not independently measured.
- Guest flashcard and results browser suites passed. The flashcard test now waits for the study card and font before counting network requests during interaction. The public and authenticated walkthrough generated 55 screenshots with fictional data.
