# Syntech Academy project guidance

Syntech Academy helps Jamaican primary students prepare for the Primary Exit Profile (PEP). Keep Grade 4 Literacy and Numeracy distinct from Grades 5–6 Language Arts and Mathematics. Check `SUBJECT_PAIRS` in `app/data/activities.py` and the assessment catalog before changing published coverage.

Use the global Syntuitive skills when available. Match `syntuitive-fullstack-development` to substantial implementation, `syntuitive-product-design` with `frontend-skill` to UX decisions and `syntuitive-visual-qa` to rendered checks. For interface changes read [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md). Preserve the Syntech Academy identity and “Powered by Syntuitive” attribution.

## Architecture and scope

- Start at `app.create_app`. Flask blueprints in `app/routes/` serve the public, practice and assessment flows. `app/assessment/` handles papers and scoring. `app/platform/` owns accounts, classrooms, persistence and dashboards. Reuse Jinja templates, CSS and plain JavaScript.
- Use the existing SQLAlchemy models, Flask-Migrate/Alembic revisions and PostgreSQL via psycopg. SQLite supports local development and isolated tests. Keep Waitress production configuration separate from local `run.py`.
- Spelling depends on what the text is for. Use American English for the website interface, marketing copy, messages and project docs: “practice” is both the verb and the noun, with “practicing” and “practiced”.
- Educational content follows Jamaican curriculum and examination standards instead. This covers questions, passages, options, accepted answers, solutions, marking guidance, flashcards and curriculum topic names in `app/assessment/` and `app/data/`, and the review documents that quote them. Keep spellings such as metre, litre, colour, centre, organise and recognise there, along with official examination names, quotations and source material. Never run a spelling pass over this content or rename stored IDs such as `5.r.organisation`. Any wording change needs a check against the curriculum, the answer key and the accepted answers.
- Limit changes to requested surfaces. Shared templates and scripts affect guests and multiple roles. Preserve educational content, scoring, historical records, branding, schema and Unity assets unless the task specifically calls for changing them.

## Preserve the learning and access model

- Keep guest attempts session-scoped. Students see their own work. Preserve test autosave, revisions, flags, deadlines and resume rules. Keep flashcard self-ratings and rounds separate from test scores. Distinguish personal practice from classroom work.
- A join code requests enrollment. Require teacher approval for access. Teachers manage their own resources and classroom submissions. School rooms require active staff membership. School administrators are scoped to their organization. Administrative roles do not confer private answer review or marking access.
- Retain guardian consent or authorized school onboarding, account verification, Flask-Login sessions with revocable tickets, throttling and Flask-WTF CSRF protection. Enforce permissions server-side for every target. Keep children's data, answers and unreleased feedback private.
- Preview and Save Draft keep a teacher's `Definition` private. Sharing links an immutable `Edition` to eligible same-grade classrooms via `Assignment`. Preserve unchanged links, retire superseded links and retain historical work. Never rewrite past attempts with current answers. Keep saving, finalizing and releasing marks separate. Corrections stay private until released again.
- `/game` hosts PEP Space Race via `game.html` and `app/static/js/game.js`. Preserve the 8:5 desktop player, keyboard fullscreen and unsupported-device fallback. Loading the iframe does not establish a score or completion. Leave the export in `app/static/games/pep-space-race/` intact.

## Verify safely

See [platform setup and access](docs/PLATFORM.md). For local development run `.\.venv\Scripts\python.exe run.py` against a known development database. Never point seed, refresh or test commands at a working user database.

For isolated checks use a fresh PowerShell session at the repository root.

```powershell
$python = '.\.venv\Scripts\python.exe'
$env:DATABASE_URL = 'sqlite://'
$env:ACADEMY_TEST_URL = 'sqlite://'
& $python -m unittest discover
```

Set `PEP_TEST_BROWSER` to an installed Chromium executable before discovery to include the optional browser test. Check migrations and concurrency on disposable PostgreSQL. For UI work run the relevant Python Playwright module with Chrome, e.g. `& $python -m tests.check_teacher_browser`. Other modules cover `check_platform_browser`, `check_results_browser`, `check_flashcards_browser` and `check_game_browser`. Some refresh tracked screenshots. Inspect the diff and preserve existing evidence. Follow the [teacher QA guide](docs/TEACHER_PORTAL_QA.md) for capture locations.
