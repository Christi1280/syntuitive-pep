# Syntech Academy teacher portal QA

## Design and scope

The overview puts marking and enrollment requests first. Classrooms separate the roster, shared tests, flashcards and progress. Libraries show status, dates when recorded, and direct editing and sharing actions. The share dialog identifies current and older versions. Changing classrooms clears dependent filter selections. Marking keeps the prompt, response and scoring guidance together and separates saving, finalizing and releasing.

The design uses the existing brand, server-rendered templates, shared macros and teacher-scoped CSS. The builders share validation and saving. Tests have a question navigator and flashcards have paired front and back fields. Design references included [Google Forms](https://support.google.com/docs/answer/2839737?hl=en) for question editing, [Quizlet](https://help.quizlet.com/hc/en-us/articles/360029780752-Creating-flashcard-sets) for paired entry, [Linear](https://linear.app/docs/filters) for filtering and [Canvas SpeedGrader](https://community.instructure.com/en/en/kb/articles/662775-what-is-speedgrader) for reviewing work.

The live title suggestion and server heading helper both assumed a practice test when a topic was missing. Both now distinguish resource types, as does the display fallback for decks. Changing the grade or subject updates the suggested prefix while keeping the custom topic. Existing saved titles were left intact. No database migration was needed. Legacy drafts without edit timestamps show a recorded share date when available.

## Chrome captures

The populated pages used synthetic school data. The table links to viewport captures. Additional workflow screenshots can include the full page.

For a six-screen desktop review, run `python -m tests.check_teacher_browser` using the isolated browser environment in [Verification](VERIFICATION.md). This refreshes the viewport captures and copies Overview, Classrooms, both builders, Student Progress and Manual Marking into `docs/platform/portal-qa/review/`. Run `python -m tests.check_platform_browser` to refresh the teacher workflow captures. Both scripts overwrite stable filenames. The local review copies and alternate workflow captures are ignored by Git.

| Page | Desktop 1440 | Mobile 390 | Empty desktop / mobile |
| --- | --- | --- | --- |
| Overview | [Desktop](platform/portal-qa/Desktop/volume-overview-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-overview-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-overview.png) / [Mobile](platform/portal-qa/Empty%20States/empty-overview-390.png) |
| Classrooms | [Desktop](platform/portal-qa/Desktop/volume-directory-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-directory-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-directory.png) / [Mobile](platform/portal-qa/Empty%20States/empty-directory-390.png) |
| Practice tests | [Desktop](platform/portal-qa/Desktop/volume-tests-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-tests-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-tests.png) / [Mobile](platform/portal-qa/Empty%20States/empty-tests-390.png) |
| Flashcards | [Desktop](platform/portal-qa/Desktop/volume-sets-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-sets-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-sets.png) / [Mobile](platform/portal-qa/Empty%20States/empty-sets-390.png) |
| Student progress | [Desktop](platform/portal-qa/Desktop/volume-progress-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-progress-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-progress.png) / [Mobile](platform/portal-qa/Empty%20States/empty-progress-390.png) |
| Marking queue | [Desktop](platform/portal-qa/Desktop/volume-queue-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-queue-390.png) | [Desktop](platform/portal-qa/Empty%20States/empty-queue.png) / [Mobile](platform/portal-qa/Empty%20States/empty-queue-390.png) |
| Test builder with 30 questions | [Desktop](platform/portal-qa/Desktop/volume-test_editor-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-test_editor-390.png) | — |
| Flashcard builder with 24 cards | [Desktop](platform/portal-qa/Desktop/volume-set_editor-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-set_editor-390.png) | — |
| Manual marking | [Desktop](platform/portal-qa/Desktop/volume-grading-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-grading-390.png) | — |
| Roster and invitations | [Desktop](platform/portal-qa/Desktop/volume-students-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-students-390.png) | — |
| Classroom tests | [Desktop](platform/portal-qa/Desktop/volume-papers-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-papers-390.png) | — |
| Classroom flashcards | [Desktop](platform/portal-qa/Desktop/volume-cards-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-cards-390.png) | — |
| Classroom analytics | [Desktop](platform/portal-qa/Desktop/volume-classroom-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-classroom-390.png) | — |
| Individual progress | [Desktop](platform/portal-qa/Desktop/volume-individual-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-individual-390.png) | — |
| Profile | [Desktop](platform/portal-qa/Desktop/volume-profile-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-profile-390.png) | — |
| Security | [Desktop](platform/portal-qa/Desktop/volume-security-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-security-390.png) | — |
| Account | [Desktop](platform/portal-qa/Desktop/volume-account-1440.png) | [Mobile](platform/portal-qa/Mobile/volume-account-390.png) | — |

Additional captures include [classroom creation](platform/portal-qa/Desktop/create-class.png), [sharing](platform/portal-qa/Desktop/publication.png), [test preview](platform/portal-qa/Desktop/preview.png), [card preview](platform/portal-qa/Desktop/card-preview.png), [tablet test builder](platform/portal-qa/Tablet/volume-test_editor-768.png), [tablet marking](platform/portal-qa/Tablet/volume-grading-768.png), [tablet learner progress](platform/portal-qa/Tablet/volume-individual-768.png).

## Verification

- The main unittest suite passed 73 tests. A separate PostgreSQL run passed all 26 platform tests after migrations in an isolated database. The runs overlap.
- The teacher Chrome script checked 17 populated pages at 1920, 1440, 1280, 1024, 768, 390 and 320 pixels. No document overflow or JavaScript errors were reported. Six empty pages were captured at 1440 and 390. The script also checks analytics filters, keyboard navigation, duplicate and remove, card reordering, saved counts and preserving edits during a failed request.
- The platform browser workflow covers classroom creation and enrollment, previews, sharing, marking, release and visibility of feedback to the student. Server tests cover authorization and publication versions.
- Visual review prompted removal of repeated library totals, a smaller empty enrollment message and clearer first-use actions. Browser emulation does not establish physical device or screen reader compatibility. The fixtures test layout and interaction, not production load.

## Files in this pass

- Python under `app/platform/` — `activity.py`, `builder.py`, `dashboards.py`, `titles.py`
- Templates under `app/templates/` — `base.html`, `portal.html`, `teacher.html`, `faculty_tools.html`, `library.html`, `builder.html`, `classroom.html`, `performance.html`, `mark.html`, `submissions.html`
- Assets — `app/static/css/faculty.css`, `app/static/js/faculty.js`, `app/static/js/builder.js`
- Tests — `tests/test_platform.py`, `tests/check_teacher_browser.py`, `tests/check_platform_browser.py`
- Evidence — `docs/TEACHER_PORTAL_QA.md` and [screenshots](platform/portal-qa/)
