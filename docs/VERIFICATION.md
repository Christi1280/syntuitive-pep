# Syntech Academy dashboard verification

[Student dashboard changes, verification and screenshots](STUDENT_REFINEMENTS.md) · 17 December 2026

## 16 December 2026

The revised experience centres on Practice Tests, Flashcards and PEP Space Race. The [platform guide](PLATFORM.md) describes access, display titles, versioning, grade restrictions, metric definitions and exact Windows update commands. See the [implementation log](../IMPLEMENTATION_PROGRESS.md) for the earlier baseline.

| Check | Result |
|---|---|
| Baseline before refinement | 65 discovered in 13.795 seconds, 64 passed and one optional Chrome test skipped |
| Final discovery with desktop Chrome | 68 passed in 67.009 seconds |
| Isolated PostgreSQL 17 | 21 platform tests passed after Alembic upgrade to beb2ec387363. These overlap discovery |
| Public assessment browser suite | Passed on all six papers, including results and answer review |
| Public flashcard browser suite | Passed on 36 sets and 360 cards. |
| Unity | Loader completed, canvas visible and loading indicator dismissed. Container checked at six widths |

The PostgreSQL run created an isolated cluster on loopback with a fresh database named academy_test_mvp. The test server stopped after the run. No destructive database operations or refresh were run on academy_demo. The fixtures were tested with fresh seed data and the repeat-run marker. No public deployment was performed.

## Workflow coverage

- Student authentication, guardian confirmation, profile changes, managed recovery, session invalidation, throttling, CSRF and guest isolation.
- Library source and grade filtering controls, persistent history, active drafts, revision conflicts, timer expiry, pending marks, curriculum grouping and score averages. The server tests include a second app instance on PostgreSQL.
- Classroom requests, approval and removal, owner checks, manipulated identifiers, cross-school denial, publication to multiple rooms, blocked legacy routes, duplicate starts, drafts and archiving. Concurrent starts are exercised on PostgreSQL.
- Seven test question types, teacher card authoring and version changes, stale saves, private answer review, manual mark bounds, withheld drafts, release, corrections and historical scoring. Existing school and platform administration tests remain active.
- Chrome drives the six responsive sizes at 1920, 1440, 1024, 768, 390 and 320 CSS pixels, checking page overflow and uncaught errors. Mobile captures include 320, 375 and 390 pixels. The two-session workflow covers saved answers after reload, private marking, feedback release and card preview and publication.

The dashboard run checks outside clicks, Escape, arrow keys, Home and logout, library filtering and reset, live history search, 12-week activity and browser back-end persistence. It creates a classroom, requests and approves membership, edits and duplicates content, reorders questions, publishes cards, verifies withholding before release and checks administrator pages. It checks fragment targets, uncaught page errors and horizontal overflow. The authenticated Unity player initialized in Chrome with software WebGL. A separate touch emulation check verified that the iframe did not load on an unsupported mobile device.

## Captures

The current [42 screenshots](platform/refined/) use fictional records. Prior captures outside this directory document earlier layouts.

| Area | Screens |
|---|---|
| Student | [Overview](platform/refined/student.png), [Tests](platform/refined/tests.png), [Flashcards](platform/refined/sets.png), [Game](platform/refined/game.png), [Study](platform/refined/flashcards.png) |
| Personal | [History](platform/refined/history.png), [Progress](platform/refined/analytics.png), [Memberships](platform/refined/classrooms.png), [Classroom](platform/refined/student-class.png), [Settings](platform/refined/settings.png) |
| Teacher | [Overview](platform/refined/teacher.png), [Class management](platform/refined/teacher-class.png), [Performance](platform/refined/performance.png), [Student detail](platform/refined/class-analytics.png), [Marking](platform/refined/marking.png) |
| Builders | [Test](platform/refined/builder.png), [Preview](platform/refined/preview.png), [Cards](platform/refined/card-builder.png), [Card preview](platform/refined/card-preview.png), [Publication](platform/refined/publication.png) |
| Mobile | [Overview](platform/refined/mobile-student.png), [Progress](platform/refined/mobile-progress.png), [Class](platform/refined/mobile-class.png), [Builder](platform/refined/mobile-builder.png) |
| Access | [Registration](platform/refined/registration.png), [Login](platform/refined/login.png), [School](platform/refined/principal.png), [Platform](platform/refined/platform.png) |

| Additional views | Screens |
|---|---|
| Student | [Card history](platform/refined/card-history.png), [12 weeks](platform/refined/twelve-weeks.png) |
| Teacher | [Classrooms](platform/refined/teacher-rooms.png), [Tests](platform/refined/teacher-tests.png), [Sets](platform/refined/teacher-sets.png), [Queue](platform/refined/queue.png), [Settings](platform/refined/teacher-settings.png) |
| Mobile | [Account](platform/refined/mobile-account.png), [History](platform/refined/mobile-history.png), [Library](platform/refined/mobile-library.png), [Game notice](platform/refined/mobile-game.png), [12 weeks](platform/refined/mobile-twelve-weeks.png), [Teacher](platform/refined/mobile-teacher.png), [Queue](platform/refined/mobile-queue.png) |

## Reproduction

Run from the repository root in PowerShell with Playwright installed in the virtual environment. Use a separate test shell with in-memory SQLite. Screenshot tests write documentation images.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
$env:DATABASE_URL = "sqlite://"
$env:ACADEMY_TEST_URL = "sqlite://"
$env:PEP_TEST_BROWSER = "C:\Program Files\Google\Chrome\Application\chrome.exe"
& $python -m unittest discover
& $python -m tests.check_platform_browser
& $python -m tests.check_results_browser
& $python -m tests.check_flashcards_browser
& $python -m tests.check_game_browser
~~~

For PostgreSQL, create a fresh empty local test database using a role with creation rights and an existing private password file. Use a new name on each run.

~~~powershell
$name = "academy_test_" + [guid]::NewGuid().ToString("N")
createdb -h localhost -U postgres -O academy $name
$env:DATABASE_URL = "postgresql+psycopg://academy@localhost/$name"
$env:ACADEMY_TEST_URL = $env:DATABASE_URL
& $python -m flask --app dev db upgrade
& $python -m unittest tests.test_platform
$env:ACADEMY_TEST_URL = $null
$env:DATABASE_URL = $null
~~~

## Limitations

- Existing drafts have no reliable previous edit timestamp. The interface records new updates only. Active library filters are browser-tab preferences. Flashcard history preserves earlier ratings and opens available versions in the shared player.

- One owner per room. Retiring a publication closes unfinished classroom activity. Completed history stays readable. Submitting an edit to a card set creates a new version when content changes. Previous progress stays on its original version.
- Libraries are bounded at 500 shared resources and 200 rooms. Recent performance uses up to 100 attempts. No hosted capacity or production load conclusions follow from these checks.
- Desktop Chrome emulation does not establish physical device, screen reader or cross-browser support. No gameplay completion tracking, full game playthrough, content quality review, external mail, restore drill or production deployment was performed.
- The notification inbox, scheduling and assignment management are deferred. Students find new resources in classroom listings and released feedback in History. Old assignment data is retained internally.
