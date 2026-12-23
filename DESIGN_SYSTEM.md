# Syntech Academy design system

Use the existing light theme. The public site invites families to explore, the student workspace supports focused practice, and the teacher workspace prioritizes repeated tasks and readable records. Keep the identity consistent while adapting density and language to the audience.

## Identity and tokens

- Use **Syntech Academy**, “Learn. Interact. Excel.” and “Powered by Syntuitive” as in [base.html](app/templates/base.html). Keep the assets in `app/static/images/branding/`. Use `syntech-logo-light.png` on the light header and rail, `syntech-logo-horizontal.png` in the dark footer and `syntech-icon.png` for the favicon.
- Use local Plus Jakarta Sans (400–800). On wide screens, use the 35–66px display scale only for the homepage. Workspace titles are about 26px, section headings 20px, record names 16–18px and body text 15–16px. Keep captions around 13–14px. Let long resource names wrap. Use 1.2–1.35 heading line height and 1.55–1.6 for reading.
- [Base styles](app/static/css/styles.css) own the colour and spacing variables. Use white for the canvas, cool grey `#F6F7FB` for quiet areas and `#E1E4EF` for dividers. Use `#181934` for ink, `#51566D` for supporting text and `#6634D9` for the primary action or selection. Pair success, warning and error colours with words. Keep mint and gold for illustrations, subjects and feedback.
- Use the 8, 12, 16, 24 and 32px spacing steps. Bring labels close to their values and allow 24–48px between distinct tasks. Use aligned rows and hairlines for repeated records. Reserve rounded surfaces for independent interactions, highlighted work, forms and dialogs.
- Public content uses a 72rem inner width inside full-width sections. The shared [workspace](app/static/css/workspace.css) uses a 232px rail with grouped destinations and a separate account menu. [Teacher styles](app/static/css/faculty.css) use the shared palette and adapt density for authoring and management.

## Choose the existing pattern

Start with [shared components](app/templates/components.html), [symbols](app/templates/symbols.html) and [teacher controls](app/templates/faculty_tools.html). Base styles load before page styles. Signed-in portal, assessment and practice pages add workspace styles. Only teacher portal routes add faculty styles. Scope teacher changes to `.teacher-shell` or `.faculty` to avoid leaking into student practice.

- **Public** — introduce PEP through the illustrated landscape, then offer a direct grade and subject choice, a sample flashcard and the game. Keep filters close to library results. The sample uses native disclosure and saves no progress.
- **Students** — show the most recent study activity first, a second resume option and access to other work. Follow with teacher resources. Keep new activities and statistics alongside on desktop. Use grade-first libraries and focused questions or cards. Keep My Progress and History distinct. My Classrooms lives in the account menu. Use encouraging, age-appropriate text.
- **Teachers** — lead with marking and requests, then recent classes and resources. Use a secondary activity timeline. Give first-time teachers a clear creation path. Put the searchable roster before charts with links to jump to trends. Keep Classrooms, Student Progress and Marking easy to reach. Use compact filterable rows and bounded creation and sharing dialogs. Preserve classroom tabs and visible publication state.
- **Administration** — link to sections from the rail. Keep staff, student and school records visible. Open creation and profile forms on demand. Separate operational checks from account actions.
- **Authoring and review** — use question navigation for a Practice Test and editable front/back pairs for a Flashcard Set. Put the prompt before response settings. Collapse saved draft metadata on phones and reopen it on validation errors. Match resource nouns across headings, previews and sharing. Keep the prompt, response and scoring guidance together during marking.

## Responsive and accessible checks

Check both sides of affected breakpoints. Public navigation collapses at 62rem. At 960px and below check the workspace drawer, stacked record labels and question selector. At 690px and below inspect paired fields, chart ticks, tabs and reachable actions. Preserve the skip link, keyboard operation, visible focus, current-page indicators, dialog focus return and reduced motion.

Use realistic names, counts and empty states. Inspect the complete page with populated and empty states in an isolated browser run. Treat older captures as historical. Check keyboard navigation, visible focus, disclosure controls, sticky actions and the order of work on phones.
