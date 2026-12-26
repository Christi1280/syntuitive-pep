# Syntech Academy

[Student dashboard changes, verification and screenshots](docs/STUDENT_REFINEMENTS.md) · 17 December 2026

Syntech Academy is an educational web application I am developing to help Jamaican primary school students prepare for their Primary Exit Profile (PEP) examinations.

The idea behind this project is to make studying more interactive and engaging through practice questions, flashcards, worked explanations, and educational games.

The project is currently in active development.

## Focused MVP

Students use Practice Tests, Flashcards and PEP Space Race. Sign in at /login to resume learning, explore classroom resources, review history and track progress. Teachers can save and preview private tests or flashcards, publish directly to their own classrooms and review classroom activity. Assignment scheduling, deadlines, attempt limits and the notification inbox are deferred. Existing records remain in place.

With [local PostgreSQL configured](docs/PLATFORM.md#existing-local-installation), run `.\.venv\Scripts\python.exe run.py` in the repository root and open [the local sign-in page](http://127.0.0.1:5000/login). This dashboard update needs no migration, package installation or demo refresh. [Current screenshots](docs/platform/refined/) show the student and teacher workspaces.

The top-right account menu contains Home, Settings and Log Out. Students also find My Classroom there. The sidebar opens the learning libraries, Game, My Progress and History. Teachers use Classrooms, Student Performance and Manual Marking for authorized classroom activity. See the [dashboard guide](docs/PLATFORM.md#dashboard-workflows) for filters and metric definitions.

## Accounts and classroom tools

See the [platform guide](docs/PLATFORM.md) for PostgreSQL, migrations, local demo logins and role boundaries. The [verification report](docs/VERIFICATION.md) includes results, screenshots and release limitations. [Implementation progress](IMPLEMENTATION_PROGRESS.md) records the current checkpoint. Use `dev.py` for the Flask CLI and `wsgi.py` for production configuration.

## Features

- **Grade selection:** Students can select Grade 4, 5, or 6 and browse subjects for their grade.
- **Flashcards** — 36 topic sets across Grades 4–6 with 360 recall cards, self-ratings and focused practice rounds.
- **Practice assessments:** Interactive questions with scoring, answer explanations, and the option to retake assessments.
- **Game-based learning:** An integrated Unity WebGL game called PEP Space Race, designed to combine learning with gameplay.
- **Session management:** The website remembers the student's selected grade as they navigate between pages.

## Studying with flashcards

Open `/flashcards`, choose a grade, filter by subject or search set titles. Grade 4 uses Literacy and Numeracy. Grades 5 and 6 use Language Arts and Mathematics. Select Study Flashcards to open a single set. Tap the card or press Space to flip it. Left and Right move through the set. Rating an answer advances automatically. Skipped cards remain unrated. After finishing, start again or practice only the cards marked Needs Practice.

Flask builds the catalog from `app/data/cards/*.json` through `app/data/activities.py` and the shared NSC topics. The browser receives only the selected set’s study text. Vanilla JavaScript keeps the current round, order and ratings in tab-scoped session storage, keyed by set and checked against a content hash. Restart clears that set’s round. This applies to guests. Student accounts save rounds and self-ratings in the database. See [content and editorial instructions](FLASHCARD_CONTENT.md) and [screenshots](docs/flashcards/).

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web application framework |
| Jinja | HTML templating |
| HTML & CSS | Website structure and styling |
| JavaScript | Interactive controls, draft saves, graph previews and the exam countdown |
| Unity & C# | Educational game development |
| WebGL | Running the Unity game in the browser |
| Git & GitHub | Version control |

## How It Works

The website uses Flask to manage routes, load educational content, render pages and score assessments. JavaScript supports flashcard flips, assessment draft saves, tally and graph previews, and the exam countdown.

The project is organized into separate modules for routes, educational content, templates, and static files. This makes it easier to maintain the application and add new features as the platform grows.

The application also includes CSRF protection, signed session cookies, environment-based configuration, and automated tests.

## Practice assessment engine

The practice library at `/practice` filters by the grade stored in the session and subject. All six papers are published in the development application and are accessible after running `python run.py`. Publication grants access for review and does not represent educational approval.

| Practice paper | Grade and subject | Format | Items | Minutes |
|---|---|---|---:|---:|
| Grade 4 Literacy Practice | Grade 4 Literacy | Multiple Choice | 30 | 45 |
| Grade 4 Numeracy Practice | Grade 4 Numeracy | Multiple Choice | 30 | 45 |
| Books Without the Wait | Grade 5 Language Arts | Performance Task | 7 | 90 |
| Reading Garden Station | Grade 5 Mathematics | Performance Task | 12 | 90 |
| Grade 6 Language Arts CBT Practice | Grade 6 Language Arts | Curriculum-Based Test | 60 | 110 |
| Grade 6 Mathematics CBT Practice | Grade 6 Mathematics | Curriculum-Based Test | 60 | 110 |

The exact official 2027 question counts, durations and curriculum boundaries have yet to be verified. The four multiple-choice papers use provisional counts and durations. The Grade 5 timing comes from its reference booklets. Ability Test remains an active Grade 6 subject with an empty state.

The private [assessment review guide](ASSESSMENT_REVIEW.md) contains answer keys, rubrics and educational review checklists. Keep future unreleased papers in `draft` status in `app/assessment/catalog.py`. The app protects draft overview, artwork, start, attempt and result routes. The default publication limit remains one paper per grade and subject, controlled by `ASSESSMENT_PUBLICATION_LIMIT`.

### Author a paper

1. Use `app/assessment/content.py` to define the paper, sections, questions and fields. Follow the examples in `app/assessment/language_papers.py` and `app/assessment/maths_papers.py`. Supply the curriculum grade and subject slug, a stable paper ID, instructions, scenario, topics and duration.
2. Give each question a stable ID within its paper and each response field a stable ID within its question. Attempts store field responses under `question-id.field-id`. Keep those IDs stable when editing display wording. Create a new paper revision if a future persistent store needs to reproduce historical marks.
3. Choose a response type. The engine supports single choice, true/false, multiple selection, numbers, short text, blanks, written responses, tally and bar heights. Select a layout for multiple fields, editable tables, checkbox and true/false tables, graph construction, net labels or diagram slots. Add question-specific or shared passages, tables, bar and pie charts, or SVGs with alternative text. Put assessment illustrations in `app/assessment/art/`.
4. Supply a worked solution, expected field values and marks. Add aliases for equivalent short answers, an optional hint, references to earlier questions and any follow-through expression. Each written field provides a model response and a per-mark rubric.
5. Register the paper in `PAPERS` and assign it a status in `PUBLICATION` in `app/assessment/catalog.py`. Test every control, independent calculation, authored mark, alternative solution and dependency before publication.

### Marking and attempts

`app/assessment/scoring.py` normalizes submitted fields and marks them on the server. It compares expected values, checks selected sets and registered mathematical constraints, and evaluates a small allowlist of arithmetic operations against earlier responses. Field-level marks allow partial credit. Follow-through marks recognize correct later methods applied to a student’s earlier values, subject to the authored rules. Written work with a response is shown as pending review, with no automatic mark. Results list unanswered written work separately.

`app/routes/assessment.py` handles paper overviews, CSRF-protected starts, navigation, draft saves, submission and results. Practice tests start untimed. Students can turn on the timer before they start, and a teacher can make a test always timed or always untimed. Every setting withhold hints, solutions, and scoring rules until submission. Timed attempts keep their original server deadline across refreshes, and the server rejects late response changes. With JavaScript enabled, the browser also submits when the countdown ends. Untimed attempts have no assessment deadline. Guest responses require the original session. Students can return through their dashboard. Classroom submissions are available to the authorized classroom teacher.

The attempt page preloads Jinja-rendered question controls and one copy of each reference. Moving between questions uses those controls in the existing page. The browser batches changed answers and flags in the background, and the server rejects stale revisions and writes from older pages of the same attempt. Finish Test and Save and Exit wait for acknowledged drafts. Refresh restores the question position in that browser history entry and reloads responses from the server. Changes still waiting for confirmation can be lost if the page closes or reloads.

`app/platform/storage.py` persists attempts, versioned papers, flags and responses. Guests can resume for 24 hours with the same session. Student history survives restarts with a persistent database. Run the maintenance CLI regularly.

## Branding

The approved light-background logo, dark-footer logo and site icon are served from `app/static/images/branding/`.
Theme tokens live in `app/static/css/styles.css`. Plus Jakarta Sans is served locally with its SIL Open Font License in `app/static/fonts/`.

The homepage shows two real PEP Space Race frames from `app/static/images/home/`: `space-race-door.webp` and `space-race-question.webp`. After changing the game, recapture them and update their dimensions and alternative text in `app/templates/index.html`. The game page uses `space-race.png`.

## PEP Space Race

PEP Space Race is an educational game developed separately in Unity and integrated into the website using WebGL.

The concept is simple: players must answer PEP-style questions correctly to unlock doors and progress through a level. The goal is to reach the finish line before their opponent.

The game is still in development, with plans to introduce more questions, additional levels, and online multiplayer functionality.

## Running the Project Locally

Python 3.10 or newer is required.

Clone the repository:

```bash
git clone https://github.com/Christi1280/syntuitive-pep.git
cd syntuitive-pep
```

Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Follow the [one-time database setup](docs/PLATFORM.md#existing-local-installation), then start the application from the repository root.

```powershell
.\.venv\Scripts\python.exe run.py
```

Open the following address in your browser:

http://127.0.0.1:5000/

For production, configure every required variable in `.env.example` through the process environment and follow the [deployment guide](docs/PLATFORM.md).

## Testing

The project includes automated tests covering:

- Grade and subject selection
- Assessment questions and answers
- Security and form validation
- Static file delivery
- Unity WebGL integration

Set `PEP_TEST_BROWSER` to a Chromium executable to include browser checks for flashcards and the assessment flow. Server tests cover deadlines, marking, answer-key protection and attempt ownership.

To run the tests:

```bash
python -m unittest discover -s tests
```

## Future Development

There are several features I plan to introduce as the project develops:

- More learning content across Grades 4, 5, and 6
- Original practice papers for more grades and subjects
- Additional educational games
- Online multiplayer
- Improved mobile support and accessibility

## Educational Content and Third-Party Assets

The assessment library serves only approved original practice papers in public mode. The older development adaptation remains separate from the catalog.

PEP Space Race also uses third-party assets obtained from the Unity Asset Store. All third-party materials remain subject to their respective copyrights and license terms. Redistribution permissions have not yet been fully verified.

This is an independent project and is not officially affiliated with or endorsed by any examination authority.

## Author

**Christian Williams**

Software Developer | Georgia State University Graduate

Developed under **SYNTUITIVE**.

- [GitHub](https://github.com/Christi1280)
- [LinkedIn](https://www.linkedin.com/in/christianwilliams1280/)
