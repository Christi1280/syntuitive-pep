# Syntech Academy design system

Use the light theme. One idea runs through the product: preparing for PEP is a climb, taken one step at a time. Each audience meets it differently.

- **Public, the foot of the mountain.** Families see the whole path and choose a first step. Generous space, large type, full-width bands.
- **Students, the climb.** Sky headers, paper and card stacks, stones that mark real progress. Encouraging, plain language and one obvious next action.
- **Teachers and administrators, the register.** Ruled rows and tables, few surfaces, work that needs a decision first.

Keep the identity constant and change density, layout and language to suit the job. Do not give every page the same layout.

## Identity and tokens

- Use **Syntech Academy**, “Learn. Interact. Excel.” and “Powered by Syntuitive” as in [base.html](app/templates/base.html). Keep the assets in `app/static/images/branding/`. Use `syntech-logo-light.png` on light headers and the student rail, `syntech-logo-horizontal.png` in the dark footer and staff rail and `syntech-icon.png` for the favicon.
- Use local Plus Jakarta Sans (400–800). Use the 35–80px display scale for the homepage, library heads, error pages and the headline of a signed-in home page or result. Other workspace titles are about 26–36px, section headings 20–24px, record names 16–18px and body text 15–16px. Keep captions around 13–14px and nothing below 12px except initials and small answer marks. Large headings use tight tracking with slightly open word spacing. Let long resource names wrap. Keep reading text at 1.55–1.6 line height.
- [Base styles](app/static/css/styles.css) own the color and spacing variables. Use white for the canvas, cool gray `#F6F7FB` for quiet areas and `#E1E4EF` for dividers. Use `#181934` for ink, `#51566D` for supporting text and `#6634D9` for the primary action or selection.
- Color has a job. Sky `#ECE7FF` opens a page. Violet is mathematics and numeracy. Mint is language arts and literacy. Gold is the game, needs practice, or a decision waiting for staff. Pair every status color with words. In lists, actions that remove or disable stay gray until hover or focus, and their confirmation names the person or resource. In charts, violet `#6634D9` is practice tests and green `#12876F` is flashcards. Amber bars always carry a visible label.
- Use the 8, 12, 16, 24 and 32px spacing steps. Bring labels close to their values and allow 24–48px between distinct tasks. Use rounded surfaces for things someone picks up, highlighted work, forms and dialogs. Use hairlines for repeated records.
- Avoid all-caps eyebrows, arrows added to button text, middle-dot lists, decorative gradients and cards inside cards. Use American English in the interface and marketing copy: “practice” is both the verb and the noun, with “practicing” and “practiced”. Questions, flashcards and topic names keep the Jamaican curriculum’s spelling, such as metre, colour and organise, as [AGENTS.md](AGENTS.md) explains. Write section headings in sentence case and keep capitals for page and product names.

## Shared objects

| Object | Means | Where |
| --- | --- | --- |
| Mountain scene | The path and someone's place on it | [scene.html](app/templates/scene.html): homepage, account pages, student home |
| Folded sheet | A Practice Test | [task.html](app/templates/task.html), libraries, test cover, question paper |
| Card stack | A Flashcard Set | [task.html](app/templates/task.html), libraries, study |
| Stones | Position in a test or set | Student home, question selector, study track |
| Ten-frame | A score out of 100, one counter for every ten | Student home, results, My Progress |
| Gold attention block | Something waits for a decision | Classroom join requests, school and platform approvals |
| Ruled totals line | Counts that describe a page | Staff overviews and progress |

Each object keeps its meaning. Do not use them as decoration. Start with [shared components](app/templates/components.html), [symbols](app/templates/symbols.html) and [staff controls](app/templates/faculty_tools.html).

## Styles and where they load

| File | Owns |
| --- | --- |
| [styles.css](app/static/css/styles.css) | Tokens, type, buttons, fields, public header and footer, shared objects |
| [public.css](app/static/css/public.css) | Homepage, account pages, public libraries, error pages |
| [assessment.css](app/static/css/assessment.css) | Test cover, active test, question content |
| [results.css](app/static/css/results.css) | Results and answer review |
| [flashcards.css](app/static/css/flashcards.css) | Flashcard study |
| [workspace.css](app/static/css/workspace.css) | Signed-in shell, shared controls, student pages, charts, game page |
| [faculty.css](app/static/css/faculty.css) | Teacher, school and platform pages, scoped to `.faculty` |
| [dashboard.css](app/static/css/dashboard.css) | Rail, dock and both home pages. Loads last |

Public content uses a 72rem inner width inside full-width bands. The workspace uses a 232px rail, light for students and dark for staff, with a separate account menu. At 960px and below, main pages for students and teachers use a bottom dock with four destinations and Menu. Administrators use the drawer.

## Patterns by surface

- **Homepage** — the landscape with Get Started for Free first and Explore Resources second, then an example result, a flashcard to turn, the game and account creation above the illustrated footer. One white ground runs from the mountain to the closing hills, so color belongs to the objects: a violet sheet, a mint card stack and a dark game stage. The objects alternate sides, and the paper plane’s dashed flight joins them on screens wider than 46rem. Motion comes from [home.js](app/static/js/home.js): things arrive once, and after the opening few seconds the scene moves only when the reader scrolls or points. Everything reads without JavaScript and stays still under reduced motion. Headings name the feature in plain words. Say that no payment is required to start, and never that the platform will always be free. Grades and teacher sign-up are in the footer. Label invented figures as examples. The sample card saves no progress.
- **Account pages** — a form beside the scene. On narrow screens the form comes first and the scene closes the page. Ask who the account is for first. Keep typed values after an error, never passwords.
- **Libraries** — choose a grade, then a subject. Under a subject heading, cards leave the subject out. Students see sheets and stacks with progress and one action. Teachers see rows with sharing state, a Share action and a menu.
- **Tests** — one cover sheet states length, time and rules, with the timer and Start Test along its foot. Tests are untimed unless the student turns the timer on or the teacher requires it, so give lengths as “about 25 minutes” and keep “time limit” for compulsory timers. Show time taken only for timed tests. Count questions everywhere, and mention answer boxes only where marks are counted per box. The active test shows one question on paper beside the question selector and nothing that distracts. Its header keeps the same height whatever the save message says. Results open on an encouraging, truthful headline, then name one topic to look at next. Keep unreleased marks and feedback out of sight and say what is still waiting.
- **Flashcards** — one card, then Got It or Needs Practice. Stones show each rating, and a round ends only when every card has one. Describe these as the student's own ratings, never as scores.
- **Student home** — opens on the trail for the most recent activity, up to 12 stones, with the plane at the student's place. Other work, My Progress, teacher resources and new activities follow.
- **My Progress and History** — keep them distinct. Progress explains strengths by subject, says why the average and the accuracy can differ, and offers a test where a subject has no answers. History lists each attempt with its status and one action.
- **Game** — one dark room from the header to the footer. The 8:5 player takes about three quarters of the width, or less where a short window would push the game out of view. The title and fullscreen button share a bar above it. The description and three controls sit below. The in-game How to Play menu covers the rest. [game.js](app/static/js/game.js) restyles the Unity toolbar when the page loads, so the export stays untouched. Describe the race without saying who the opponent is, and leave multiplayer out until it exists. Phones and touch devices get an explanation instead.
- **Teacher home** — the headline states today's work. Marking and join requests come first, then the class register, latest work and recent resources. First-time teachers get three setup steps.
- **Classrooms and progress** — join requests come before the roster. Progress shows one view at a time under the totals: Students, Trends, Results, Flashcards and, in a classroom, Shared Resources. Students open with the lowest average first, and those without a marked test come last. Each student has a learning indicator in words (Performing well, Making progress, Needs support or Insufficient data), any subject that needs support is named under it, and the basis stays one tap away. The indicator needs three different tests and uses the latest marked attempt at each. Indicators are for the classroom’s own teacher. Never show them to students, families or administrators. Keep the join code and settings in the page head.
- **Marking** — keep the prompt, response and guidance together, with quick mark buttons and a count of what is left. An impossible mark says what is allowed beside the field. Saving, finalizing and releasing stay separate actions.
- **Builders** — an outline beside the item being edited, with the add button always in view. Narrow screens use one menu instead of the outline. Mark incomplete items in words. Sharing happens in a dialog that lists eligible classrooms and says which already have it.
- **School and platform administration** — one section at a time through `?view=`, linked from the rail. The overview holds totals, decisions and recent events. Search and filters stay in the address so an action returns to the same place. Open creation forms on demand. Privacy requests read in the order facts, warning, then action, and each sensitive action asks for the administrator’s password beside its button. School statistics that cover fewer than five students are explained, never shown.
- **Long titles** — in lists, lead with the topic and put the grade and subject underneath (`ui.paper`). Use the full title only where it stands alone.
- **Dates and scores** — day, short month, year (24 Dec 2026). Percentages use the `percent` filter, so whole numbers have no decimal.
- **Empty states and errors** — say what will appear and offer the action that starts it. Separate “nothing yet” from “no matches”. Error pages explain the next step in plain words and keep the correct status code.

## Responsive and accessible checks

Check both sides of affected breakpoints. Public navigation collapses at 62rem. At 960px and below check the dock, drawer, stacked record labels and question selector. At 690px and below, three or more filters fold behind one button that says how many are on. Also inspect paired fields, chart labels, tabs and reachable actions there. Preserve the skip link, keyboard operation, visible focus, current-page indicators, dialog focus return and reduced motion.

Use realistic names, counts and empty states in an isolated browser run. Look at the complete page populated and empty. Treat older captures as historical.
