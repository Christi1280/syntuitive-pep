# Syntuitive PEP platform project audit

Repository snapshot `84b4e8b` · 10 December 2026. This review covers tracked application code, content, tests, the bundled Unity web export, and deployment documentation. Evidence includes source inspection, Flask test-client responses, asset sizes, and the existing test suite. Statuses describe the current checkout. The separately developed Unity project and its reported six question banks and 540 questions are project-owner context. Their contents and gameplay were outside direct verification.

## 1. Project overview

Syntuitive PEP is an early anonymous learning MVP for Jamaican primary and preparatory school students. It serves a branded homepage, remembers a grade selection, filters activity pages by subject, delivers one substantial Grade 6 Mathematics practice task and three sample flashcards, and embeds a Unity game export. Parents, teachers, school staff and platform operators are future audiences without dedicated workflows.

`run.py:3–10` starts the local Flask development server on loopback, with an explicit debug flag and reloader disabled. `app/__init__.py:9–44` exposes the factory for local development, testing, or future WSGI hosting. The application is Python and Flask with server-rendered Jinja, HTML, custom CSS and vanilla JavaScript. `requirements.txt:1–7` pins Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, MarkupSafe 3.0.4, itsdangerous 2.2.0, Click 8.5.0 and Blinker 1.9.0. The existing virtual environment has matching versions and Python 3.14.6. The README specifies Python 3.10+. Frontend integrations are Google Fonts and the bundled Unity loader/runtime. C# gameplay source is maintained separately per the brief. Git provides version control. No database, frontend package manager, external application API, analytics SDK or configured production host was found.

## 2. Meaningful directory tree

```text
.
├── .gitignore
├── README.md
├── requirements.txt
├── run.py
├── app/
│   ├── __init__.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── activities.py
│   │   ├── curriculum.py
│   │   └── assessments/
│   │       ├── __init__.py
│   │       └── g6_math_2025.py
│   ├── models/__init__.py
│   ├── resources/G6 Math.pdf
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── practice.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── practice.html
│   │   ├── flashcards.html
│   │   └── game.html
│   └── static/
│       ├── css/styles.css
│       ├── js/{practice.js,flashcards.js}
│       ├── images/
│       │   ├── .gitkeep
│       │   └── assessment/{baker-town-map,bus-seating,car-seating,trips-per-day}.png
│       └── games/pep-space-race/
│           ├── index.html
│           ├── Build/ (loader JS and three Brotli payloads)
│           └── TemplateData/ (stylesheet, icons, logos and progress art)
└── tests/
    ├── __init__.py
    ├── test_routes.py
    ├── test_browser.py
    └── browser_interactions.html
```

Root files cover onboarding, runtime pins, development launch and ignore rules. Package initializers establish namespaces, with the application and assessment initializers also supplying the factory and registry. `routes/main.py` handles home and grade writes. `routes/practice.py` handles all three activities, including the game shell. Templates and shared CSS are active, and each study script is loaded only on populated views. `data/` is the active Python content layer. `models/__init__.py:1` is a persistence placeholder. The PDF is a 16-page image-only reference under `resources`, outside the public static tree. The tests include a fixture available only on a temporary test server.

The original fractions sample is retained in the assessment initializer but unregistered. The images directory now has tracked content, making its `.gitkeep` redundant. Unity TemplateData contains light progress/logo variants and profiler graphics without references in the player HTML or its CSS. Confirm any generated runtime references before removing export files. No duplicate top-level application or template set was found. The main structural issues are a one-assessment registry, shared selector markup copied between activities, and a game wrapper grouped with study routes.

## 3. Application architecture

```mermaid
flowchart LR
    Browser -->|HTTP navigation and grade form| Flask
    Browser <-->|Signed grade and CSRF cookie| Flask
    Flask --> Blueprints[Main and practice blueprints]
    Blueprints --> Content[Python curriculum, decks and assessment registry]
    Blueprints --> Jinja[Shared layout and page templates]
    Jinja -->|HTML and embedded data| Browser
    Flask --> Static[Flask static endpoint]
    Static --> Browser
    Browser -->|Same-origin iframe| Unity[Unity loader and WebGL runtime]
    Browser -->|CSS import| Fonts[Google Fonts]
```

`create_app(test_config=None, *, local=False)` initializes Flask, reads `FLASK_SECRET_KEY`, sets cookie policy, applies optional test overrides, and registers two blueprints without URL prefixes. Local mode can generate a process-specific key. Nonlocal mode requires a key. A request hook normalizes invalid grade cookies. A template context processor supplies the current grade, supported grades and CSRF token. Flask's standard Jinja and static folders supply presentation and assets. Session state consists of the grade preference and form token. Flask signs the client-side cookie, whose contents are readable by the client.

The blueprints read imported Python dictionaries and pass them directly to Jinja. Page scripts attach DOM handlers after load and read embedded attributes. No fetch, asynchronous data API, score submission endpoint, queue or server-side session store exists. The game iframe fetches its own files through Flask's static route. Flask defaults provide error pages, with an explicit grade-token error message and deliberately rendered empty activity states. There are no custom error templates or structured telemetry.

Presentation, route logic and content are already distinct enough for incremental growth. Once published content needs versioning or teacher editing, direct imports and a large embedded DOM would complicate independent release and query workflows. The grade hook touches sessions on static requests as well, which was reflected in `Vary: Cookie` on the measured game assets.

## 4. Routes and pages

The Flask URL map contains six rules. All are anonymous. Flask adds HEAD to GET and automatic OPTIONS to these rules.

| URL | Methods | Handler and source | Template or response | Parameters | Purpose and status |
| --- | --- | --- | --- | --- | --- |
| `/` | GET, HEAD, OPTIONS | `index`, `app/routes/main.py:10–16` | `index.html` | None | Homepage implemented and HTTP-tested |
| `/grade` | POST, OPTIONS | `set_grade`, `app/routes/main.py:19–47` | Redirect or 400 | Form `grade`, `grade_csrf_token`; optional `return_to` | Validated preference write and local redirect, HTTP-tested |
| `/flashcards` | GET, HEAD, OPTIONS | `flashcards`, `app/routes/practice.py:16–29` | `flashcards.html` | Optional `subject`, session grade | Filtering and sample decks, partial coverage |
| `/practice` | GET, HEAD, OPTIONS | `practice`, `app/routes/practice.py:32–44` | `practice.html` | Optional `subject`, session grade | One registered assessment, partial coverage |
| `/game` | GET, HEAD, OPTIONS | `game`, `app/routes/practice.py:47–49` | `game.html` | None | Implemented iframe shell, gameplay unverified |
| `/static/<path:filename>` | GET, HEAD, OPTIONS | Flask `static` endpoint from `app/__init__.py:10` | Static file or 404 | Required asset path | CSS, scripts, diagrams and Unity export, HTTP-tested |

The brand and header link to the four pages. Home adds two hero links and all three activity cards. The iframe document is public at `/static/games/pep-space-race/index.html` independently of the shell, with entry through the embed. Assessment diagrams link to their original PNG in a new tab. `base.html` is an inherited layout with no dedicated route. No unused page template or broken local link was found in the tested pages. `tests/test_routes.py:315–325` explicitly checks former pages return 404. Navigation gaps include no study library, content availability previews, or dedicated route for a particular assessment. Switching to an unpopulated subject renders an empty state. Without JavaScript, the auto-submitting selectors have no visible submit action.

## 5. Homepage and design

`app/templates/base.html:9–38` defines the persistent brand, four-link nav, grade selector and short footer. `index.html:3–36` uses a rounded blue-gradient hero with PEP-focused copy and two CTAs, followed by three linked activity cards. Grade is selected in the header. Subject selection sits inside Practice Tests and Flashcards, and the home layout has no subject picker. The star brand mark and emoji supply iconography. The home page relies on CSS rather than illustrations. The footer identifies the activities as samples.

`app/static/css/styles.css:1–76` supplies DM Sans body text and Outfit headings with fallbacks, a pale background, navy text, blue actions, white surfaces, muted labels, rounded cards, shadows and generous hero spacing. Main content caps at 1080px and uses fluid heading, margin and padding rules. Activity cards change from three columns to two at 820px and one at 540px. The header wraps with a horizontally scrollable nav. Shared controls and page panels are visually consistent in source. The Unity player has its own generated visual layer.

The three clear activity choices suit independent student use. The header grade control is easy to overlook relative to the hero, and unsupported activity combinations can disappoint after a click. Parent and teacher evaluation would benefit from visible grade/topic coverage and provenance. Administrators and commercial buyers currently lack school onboarding, privacy, accessibility and support entry points. No screenshots are included. Local browser verification and its limits are recorded in §20.

## 6. Frontend architecture

All four application views extend `base.html` through content and scripts blocks. Shared styles cover buttons, nav, study panels and empty states. `flashcards.html:6–13` and `practice.html:6–13` duplicate subject form structure with page-specific IDs and actions. Both reuse a similar empty-state structure. Component extraction can follow addition of a third consumer or richer content availability metadata. Branding, instructions and activity text are hardcoded in templates. The grade and subject selects use inline `onchange`; no authored inline CSS appears in the Flask templates. The export includes inline initialization and DOM style assignments.

`flashcards.js:1–39` uses index and flip state. `practice.js:1–140` uses an index, submission flag and DOM selection classes. Both attach click handlers and update DOM text using `textContent`. No frontend store, framework, client router, bundler, storage API or server mutation call exists. Styles are globally loaded, including game and assessment rules on pages without those components. The two `.test-question h3` rules overlap and later rules refine size and line height. `.test-actions[hidden]` and `.question-controls[hidden]` appear redundant with the universal hidden style and current behavior. No orphaned first-party script was identified.

Jinja and vanilla JavaScript are suitable for incremental extension. Keep the shared shell, move form handlers into shared script where useful, and separate assessment state/rendering before adding timed attempts, richer question types or large banks. A richer competition interface can be evaluated on its own requirements.

## 7. Grades and subjects

| Grade | Website subjects | Default subject for study routes | Space Race mapping from brief |
| --- | --- | --- | --- |
| 4 | Literacy, Numeracy | Literacy | Both names match |
| 5 | Language Arts, Mathematics | Mathematics | Both names match |
| 6 | Language Arts, Mathematics, Science, Social Studies, Ability Test | Mathematics | First two match; retain the additional website subjects |

`curriculum.py:6,28–87` defines default Grade 6, supported grades from dictionary keys and subject lookup by exact slug. `_selected_subject` in `routes/practice.py:10–13` prefers a valid query slug, then Mathematics, then the first subject. Invalid or absent subject values silently fall back. Subject selection is URL-level and is lost on primary nav links that omit it. A grade POST preserves the current allowed page and query string, so a previously selected subject carries over only when supported. Grade persists across pages in the signed cookie. Missing or invalid POST grade input returns 400. Invalid stored grades normalize to Grade 6. The game route has no website-to-game grade or subject handoff.

Adding grades and subjects primarily means updating `CURRICULUM`, adding deck or assessment entries, and extending test expectations. Every supported grade needs at least one subject under the current fallback. Confirm official taxonomy, stable identifiers and aliases before shared reporting or Unity mapping.

## 8. Practice assessment

One published-in-app activity is registered under `(6, "mathematics")`, with ID `g6-mathematics-2025`. Its 24 scored items comprise 21 multiple-choice and three true/false questions. The unregistered `grade-6-mathematics-sample` has one fractions item, `sample-1`. `g6_math_2025.py:3–421` defines four parts, question IDs such as `p1-q1a` and `p4-q6b`, part labels, types, option values and text, correct values, explanations and optional image paths and alt text. The template uses the same generic option buttons for both types. IDs are unique within the active assessment per tests. The current registry allows one entry per grade/subject combination.

```mermaid
flowchart LR
    Select[Grade and subject] --> Lookup[Flask looks up one assessment]
    Lookup --> Render[Jinja renders questions, options, explanations and key]
    Render --> Attempt[Browser selects answers and navigates]
    Attempt --> Score[Browser compares selected values to answer key]
    Score --> Review[Inline score, per-question feedback and retake]
    Review -->|Try Again| Attempt
```

`routes/practice.py:32–44` selects the item set. `practice.html:20–76` renders a progress counter, numbered jumps, Previous/Next, lazy diagrams, selections and feedback containers. There is no separate assessment selection or results route. `practice.js:19–76` stores one selection per question in DOM state and marks answered numbers. Submit requires all items. `practice.js:78–112` awards one point per exact option match, marks correct and wrong answers, locks choices, and reveals the score and explanations in place. `practice.js:115–135` clears selections, marks and feedback and returns to question one. No timer, shuffle, partial credit, attempt resume, Flask submission or historical score exists. The key and explanations are sent before submission. The displayed score is user-controlled browser state and unsuitable as trusted school evidence.

With additional data and routing, the option renderer can serve multiple tests and topic practice. A proper catalog needs stable assessment IDs and versioning. Timed and teacher-assigned work needs persisted attempt identity and server deadlines, assignment authorization and submission rules. Historical reports require versioned item-level results. Short response, multi-select, and written performance tasks need explicit renderers and grading policies. Currently a malformed key can break feedback because `correctOption` is assumed to exist.

The March 2025 task title and diagrams, the 16-page scanned PDF, the transformation into objective items and `README.md:114–122` are evidence of exam-derived prototype content. A question-by-question provenance and permissions comparison remains open. The answer key is calculated locally by the project and described as unofficial. Track source, rights and replacement policy for each question and image before distribution. Review Unity Asset Store redistribution terms separately. No legal determination was made.

## 9. Flashcards

Grade 6 has three one-card decks. All other supported grade/subject combinations show empty states. `activities.py:3–24` maps integer grade to subject slug to ordered dictionaries with `question` and `answer`. To add a current-format deck, populate the matching curriculum grade and subject key with that list. `flashcards.html:14–44` provides a button face, progress counter, Previous/Next and hidden card data. `flashcards.js:14–37` flips the face, updates `aria-pressed`, wraps in order with modulo indexing and resets to the question on navigation. Both navigation buttons remain active on a one-card deck. Deck completion, shuffle, difficult-card tracking and revision history are absent. Progress means current position only. The card scales down to a 225px minimum height at 540px and uses fluid text sizing.

Topic decks require deck and card IDs, taxonomy and a deck picker. Difficult-card marking, personalized revision, spaced repetition, teacher assignment and history require authenticated per-card events or review state and a stable content version. The current renderer and labeled controls can be reused for those flows.

## 10. Educational content inventory

| Grade | Subject | Topic / resource | Content and count | Source | Availability |
| --- | --- | --- | --- | --- | --- |
| 4 | Literacy; Numeracy | No topic entries | 0 website study items each | `curriculum.py:29–34` | Selectable; both activities empty |
| 5 | Language Arts; Mathematics | No topic entries | 0 website study items each | `curriculum.py:36–41` | Selectable; both activities empty |
| 6 | Mathematics | Baker Town, route and map interpretation | 7 assessment items | `g6_math_2025.py:23–132` | Rendered |
| 6 | Mathematics | Number of Trips, chart interpretation, seating/capacity | 11 assessment items | `g6_math_2025.py:134–317` | Rendered |
| 6 | Mathematics | Amount of Money to Be Made, distance, fares, rounding and earnings | 5 assessment items | `g6_math_2025.py:319–404` | Rendered |
| 6 | Mathematics | Evidence-based Recommendation | 1 assessment item | `g6_math_2025.py:406–420` | Rendered |
| 6 | Mathematics | Fractions | 1 numerator flashcard and 1 fractions sample question | `activities.py:5–10`, `assessments/__init__.py:7–36` | Card rendered; question unregistered |
| 6 | Science | Matter and Energy, evaporation | 1 flashcard | `activities.py:11–16` | Rendered; practice empty |
| 6 | Language Arts | Vocabulary, synonyms | 1 flashcard | `activities.py:17–22` | Rendered; practice empty |
| 6 | Social Studies | Jamaican Heritage, Geography, Citizenship, Communities | 0 items | `curriculum.py:58–61` | Selectable; empty |
| 6 | Ability Test | Verbal Reasoning, Number Patterns, Logical Thinking, Problem Solving | 0 items | `curriculum.py:62–65` | Selectable; empty |
| 6 | Mathematics | Map, trips graph, bus seating, car seating | 4 distinct PNGs | `app/static/images/assessment/` | Rendered and linked |
| 6 | Mathematics | Source/reference paper | 1 scanned PDF, 16 pages | `app/resources/G6 Math.pdf` | Not routed |
| 4–6 | Game subjects | Separately authored banks | 6 banks / 540 items reported in brief | Bundled binary export; no standalone JSON bank in the checkout | Counts and exact deployed questions unverified |

Grade 6 taxonomy also lists Reading Comprehension, Grammar and Writing Skills for Language Arts; Number Operations, Fractions, Decimals, Measurement, Geometry and Data Handling for Mathematics; and Living Things, Matter & Energy, Earth & Space and Forces & Motion for Science. Every topic's `lessons` list is empty (`curriculum.py:9–15,43–65`). No website lessons, study notes or complete subject-wide coverage were found. Part labels identify contexts and the topical descriptions above are audit groupings. There are no item-to-topic IDs. The same diagrams are intentionally reused across items. Assessment rows, deck rows and curriculum topic labels use different Python shapes. The website has no JSON content source. For a central bank, reuse assessment identifiers and option data, add publication/version/provenance and normalize topic links. Convert the unversioned flashcard rows and any authorized Unity banks through explicit imports.

## 11. Unity WebGL and Space Race

`/game` renders `game.html:12–25`, embedding the public static player with fullscreen permission. The iframe starts immediately and is 750px high, falling to 500px at 768px (`styles.css:168–200`). The export's `index.html:29–145` creates a loader script and calls `createUnityInstance(canvas, config, progressCallback)`. The config sets `DefaultCompany`, `PEP_SpaceRace`, version `0.1.0`, and `StreamingAssets`, a directory absent in the export. Progress drives a logo/bar overlay. Error handling uses Unity banners and a rejected-promise alert. The loader tag has no explicit load-failure handler. The desktop branch uses a fixed 960×600 inner container. A mobile user-agent check switches to full-frame CSS and disables zoom. It does not provide touch controls. The outer instructions specify WASD, mouse and E. Fullscreen calls `SetFullscreen(1)` from a pointer-oriented footer div hidden by the mobile stylesheet. The loader includes WebGL 2 capability checks and browser/cache handling. Keyboard capture, pointer-lock acquisition/release, fullscreen and gameplay require interactive validation.

| Build file | Bytes | Observed successful local Flask response type | Encoding |
| --- | ---: | --- | --- |
| `Builds.loader.js` | 27,914 | JavaScript | Uncompressed file |
| `Builds.framework.js.br` | 65,798 | `text/javascript; charset=utf-8` | br |
| `Builds.wasm.br` | 6,376,647 | `application/wasm` | br |
| `Builds.data.br` | 5,470,195 | `application/octet-stream` | br |

The four Build files total 11,940,554 bytes (11.39 MiB) before player art, HTML and headers. The measured compressed responses had ETags, `Cache-Control: no-cache` and `Vary: Cookie`. Framework/static MIME inference is involved in the working Windows response. The repository has no explicit Unity header middleware or proxy rules, so deployed behavior must be verified, including correct encoding, WASM MIME and no double compression. The loader has IndexedDB code and cache policy references. Effective persisted caching and warm-load performance were not measured.

For a replacement import, update `app/static/games/pep-space-race/Build/` with a coherent set of loader, framework, WASM and data files. Update that directory's `index.html` URLs/config and replace matching `TemplateData/`; include exported `StreamingAssets/` if required. Preserve the iframe target or update `app/templates/game.html:17` and matching tests. Version filenames or the directory so mixed-release caches cannot combine binaries. Validate response headers, startup and play on the target host.

The wrapper only embeds Unity. The player only keeps its instance in the initialization callback for fullscreen. There is no first-party bridge, Flask gameplay endpoint, identity handoff, event collection, multiplayer service or school leaderboard. A future bridge can exchange a short-lived scoped game-session identifier with Unity after server authorization, and pass grade/subject IDs separately. Record server-associated race IDs, versioned question IDs, first-answer sequence/results and completion timestamps with idempotent writes. A browser-reported completion time can be used for informal revision, while ranked play needs an authoritative server protocol and integrity rules. Room codes should resolve to authorized room membership with expiry. Use server-managed start times, presence/reconnect handling and realtime progress/leaderboard updates before considering full multiplayer simulation. Avoid exposing authenticated cookie contents or unnecessary student data to the game. Validate iframe and device policy for fullscreen, pointer lock and WebGL, and any cross-origin isolation requirements of the chosen export.

## 12. Database and data persistence

No database engine, ORM, migrations, connection management, tables, columns, relationships, constraints or indexes exist. There is no current entity relationship diagram. The models package is a placeholder. Educational dictionaries and binary/static resources persist in Git. Grade and CSRF state persist for the browser session under the shared key. Practice and flashcard state last for the page. No Flask-side learning event persistence exists.

Conceptually, a school owns classrooms and membership grants; classrooms enroll students and receive assignments. Parents need verified links to particular students. A shared catalog holds published grade/subject/topic content and immutable assessment/question versions. Assignment and attempt lifecycles reference versions. Per-question responses and flashcard reviews feed reporting. Game sessions and race results carry authenticated attempt or room identity. Subscriptions and seat policies belong to the relevant person or school account. PostgreSQL adoption can build on the factory and stable published IDs, with migrations, transactional writes and tenant scoping introduced together. Decide deletion/retention semantics and school export needs before storing records. No schema changes were made.

## 13. Authentication and user management

Registration, login, logout, password hashing, reset, email verification, account profile management, authentication middleware, role enforcement and protected routes are absent. Session use is limited to grade selection and CSRF. Students need school-managed enrollment or a distinct individual flow. Teachers need scoped classroom membership grants. School administrators need school-limited staff and enrollment controls. Parents need school-authorized linkage, revocation and potentially multiple children. Platform administrators need tightly scoped support powers with audit trails. Keep tenant scope in record relationships and every authorization/query boundary, with tests for direct-ID access, shared staff, transfers, revoked access and exports. A single role string or a tenant selector in the UI would be insufficient.

## 14. Academic performance tracking

The practice view calculates correct and incorrect choices and a score in memory. Flashcards store current position and visible face. No web persistence exists for completion times, item events, subject performance, topic performance, history, card frequency, or game results. The brief reports local Unity race times, which imply no website tracking. Session cookies carry no scores. Current metadata supports grade/subject and task-part reporting in principle. Item-level topic analytics require explicit, reviewed topic tags and content versions.

Reuse stable option/question values in a common learning event model with learner, school/class context when relevant, content version, attempt, event time and outcome. Capture practice results server-side, record flashcard review actions with clear meaning, and define a versioned Space Race event contract. Aggregate by curriculum topic with explicit attempt and first-attempt definitions.

## 15. Teacher and school functionality

Teacher dashboards, classroom creation, enrollment, assignments, student/class reports, weakness identification, school analytics, downloadable reports, teacher-hosted games, session codes and live leaderboards are missing. Reusable pieces are the curriculum catalog, assessment and game UI shells, public navigation patterns and existing route test scaffolding. Start with one classroom, invited students, one assigned practice activity and a teacher report. School aggregates and exports depend on authorization, content mapping, sufficient coverage and accurate event ingestion. Competitions add room lifecycle, validated timing and synchronized traffic.

## 16. Commercial SaaS readiness

All current pages and game assets are public. Free/premium entitlements, account subscriptions, school licences, expiry, seat limits, payments, billing, invoices, trials, admin operations and support tooling are absent. Commercial multi-school operation requires tenant authorization, billing/entitlement separation, monitoring, backup and restore, support access policy and onboarding/offboarding. For a school pilot involving identifiable records, prioritize authorized content, explicit school scope, secure enrollment, accessible activities, basic teacher visibility and a data lifecycle agreement. An anonymous supervised pilot can first test content and devices with fewer data dependencies. Self-serve subscriptions, invoicing integrations, parent dashboards and online multiplayer can follow pilot feedback.

## 17. Security and privacy

The audit reviewed the current public MVP and observed the following priorities. No critical or high-severity runtime vulnerability was established through the performed review. High priorities below apply to intended use or distribution.

| Severity | Finding and impact | Evidence and recommendation |
| --- | --- | --- |
| High for graded or ranked use | Score and answer integrity are entirely client-side | `practice.html:42–46`, `practice.js:78–112`. Keep present scoring for informal practice and validate school/ranked attempts server-side before use |
| High for identifiable pilot use | Tenant authorization, access lifecycle and privacy operations are absent | Empty models package and public route inventory. Implement scoped membership and audit records before collecting school data |
| Medium | Production security headers and traffic protections are unconfigured | No application CSP, HSTS, frame policy, general rate limiting or deployment proxy config. Validate edge headers and game compatibility, and set limits appropriate to auth/game/report endpoints |
| Medium | Generated Unity player has an HTML insertion sink | `index.html:41–51` assigns banner message to `innerHTML`. A user-controlled source was not established. Review loader error-message provenance, use text for plain messages and verify the export under a tested CSP |
| Medium | Privacy dependencies and distribution provenance require review | CSS requests Google Fonts and the prototype serves exam-derived diagrams. Account for third-party requests in the pilot review and clear or replace content before redistribution |
| Low | Generic 400/404/500 pages and sparse operational visibility | `main.py:23–33`, factory registration. Add common error views and redacted production logging as workflows mature |

`app/__init__.py:11–21` uses environment-based key configuration and a random local fallback, with `SameSite=Lax`, a Secure cookie in nonlocal mode and Flask's default HttpOnly behavior. Debug is opt-in on the loopback launcher. No actual credentials are included here. `main.py:21–46` uses constant-time comparison on a per-session token, integer and supported-grade validation, and a local route allowlist for redirects. Unknown subject values resolve through the curriculum, with Jinja autoescaping and first-party DOM text updates. There is no SQL execution surface, configured CORS policy, current authenticated route, permission enforcement, or rate limiter. Future state-changing forms need consistent CSRF coverage. `.gitignore:1–9` excludes environments, local env files, caches and instance data. Production deployment should preserve secret handling and HTTPS. Dependency pin matching was verified locally; an advisory scan, repository history secret scan and deployment control review were outside this audit.

Before identifiable use, define minimum necessary school/student attributes, age-appropriate notices, verified guardian access and lawful processing grounds with counsel, including whether guardian consent applies. Agree controller/processor roles with schools, limit staff access, document retention and deletion including backups, provide data access/correction workflows, trace exports and privileged changes, and define breach response. Review registration and impact assessment obligations, third-party contracts, data location and cross-border transfers under Jamaica's Data Protection Act. [Office of the Information Commissioner data protection standards](https://www.oic.gov.jm/page/data-protection-standards) · [Controller obligations](https://www.oic.gov.jm/content/what-are-obligations-data-controllers).

## 18. Performance and scalability

The homepage HTTP body was approximately 3 KB in a local Flask test client. It loads shared CSS and remote fonts without a first-party script. The assessment embeds all question and answer metadata, with four unique diagram PNGs totaling 757,816 bytes, lazy loading and browser reuse of repeated images. Compress or resize diagrams while preserving legibility. The small imported dictionaries and lack of database work make base route cost comparatively simple. DOM work and response size grow with the number of items rendered. Server memory, page timings, browser frame rate and capacity were unmeasured. Unity dominates startup bytes, decompression and device CPU/GPU/memory. Start-on-demand, versioned CDN delivery, appropriate cache headers and representative low-spec device tests are the largest near-term levers.

| Simultaneous cold game loads | Approximate aggregate Build bytes only | Assessment |
| --- | ---: | --- |
| 30 students | 358 MB | Classroom Wi-Fi and school uplink can dominate; stagger or warm up under supervision |
| 100 users | 1.19 GB | Measure origin/edge behavior and burst latency |
| 500 users | 5.97 GB | Exercise cache efficiency and origin capacity independently |
| 1,000 users | 11.94 GB | Include distribution cost, concurrent cold starts and failure recovery |

These estimates multiply the checked-in bytes per cold client. They exclude retries, protocol overhead, image/font traffic, cache hits and multiplayer events. A 10 Mbps shared downstream would take about 4.8 minutes to transfer the first row at ideal throughput. Test ordinary navigation separately from synchronized game startup and future realtime traffic. Measure time-to-interactive, transfer bytes, cache hit ratio, failed starts, server latency and device stability before publishing a capacity claim.

## 19. Mobile responsiveness and accessibility

Source indicates flexible widths, tablet and phone breakpoints, native buttons and selects, labeled forms, named nav and iframe, visible focus on study controls, press states, live status regions and diagram alt text. Main action/answer controls have minimum heights of 44/48px. Question numbers are 34px and horizontally scrollable. Answered state is mainly class/color driven, while textual feedback provides results after submission. There is no skip link, navigation `aria-current`, or deliberate focus transfer when opening the next question, submitting or retrying. Dynamic flashcard face changes rely on button text and pressed state. Long map-dependent prompts need equivalent diagram descriptions and usable zoom. Mobile grade controls and small type warrant touch and contrast checks. Auto-submit on selector change is a context change for keyboard and assistive technology users. Contrast compliance and screen-reader behavior require measurement.

The web shell adapts on narrow screens. The desktop player uses a fixed inner width that can clip in a narrow desktop-UA iframe, and the mobile player hides fullscreen UI and disables zoom while publishing keyboard/mouse instructions. A responsive embed alone cannot provide touch gameplay. Verify width, tab order, zoom, orientation, target sizes, reduced motion and focus return on real equipment. The game is the largest risk on older phones and school computers.

## 20. Testing and quality assurance

`tests/test_routes.py` uses standard-library `unittest`, Flask's test client, and an HTML parser. Its 16 cases cover grade/session/config/CSRF and local redirects (42–115), homepage and subject routing (75–125), sample cards and practice data including key/diagram consistency and selected calculations (126–245), practice script presence and empty subjects (246–282), game embedding/static headers, deliberately absent routes and rendered local links (283 onward). The route suite combines integration checks and data assertions. Script-string checks alone do not exercise JavaScript. No coverage tooling or percentage is configured.

`tests/test_browser.py:15–46` starts a transient loopback Flask server and invokes optional Chromium using `PEP_TEST_BROWSER`. `browser_interactions.html:21–74` exercises science card flipping/wrapping and a 24-item practice attempt with one deliberate wrong answer, feedback and retake. Run the suite from the existing environment with `python -B -m unittest discover -s tests -v`. The initial run passed 16 and skipped the browser test because the browser variable was unset. With Chrome selected, the same 16 passed and the browser test failed at process startup with an unusable GPU process before its assertions. Edge failed at the same stage. A Chrome retry with in-process GPU handling timed out even on a blank page. Desktop and mobile screenshot attempts hit the initial Chrome startup failure. No screenshot or visual inspection is claimed. The rendered pages, WebGL gameplay, browser-specific state, keyboard and assistive technology flows, and deployed behavior remain unverified where the static and Flask checks cannot reach them.

Prioritize an operational browser runner, a multi-card fixture, malformed-content checks, no-JavaScript or explicit-submit behavior, focus and zoom checks on narrow devices, actual Unity startup and pointer/fullscreen testing, and release-host MIME/encoding and cache checks. Add tenant-isolation, exports and attempt concurrency tests as those endpoints are introduced.

## 21. Deployment and hosting

`requirements.txt` is the build dependency list. `README.md:48–82` documents virtual environment setup and `python run.py`. `run.py` is a loopback development launch, and `app:create_app()` is the exportable WSGI factory. No Dockerfile, Render blueprint, Procfile, reverse-proxy/static configuration, production WSGI server pin, CI workflow, database environment variables, migrations, backups or structured logging config were found. Nonlocal execution requires `FLASK_SECRET_KEY` and HTTPS for Secure cookies.

Render is feasible with a Python web service, a production WSGI dependency and a factory-based start command such as `gunicorn --bind 0.0.0.0:$PORT 'app:create_app()'`. A future build could install the pinned requirements plus the approved production server. Managed PostgreSQL can be added with a private connection where available, managed credentials, migrations and restore checks. Confirm regional and privacy requirements before selecting hosting. Add a health probe, structured logs, secrets configuration, HTTPS and security headers. Prefer routing versioned public Unity assets through static hosting/CDN that preserves Brotli metadata, WASM MIME, caching and any needed origin policy. Measure classroom burst bandwidth and independently verify fallback and rollback of game assets. Current production readiness is partial. [Render Flask deployment](https://render.com/docs/deploy-flask) · [Render deployment configuration](https://render.com/docs/deploys).

## 22. Code quality and technical debt

Retain the small factory, blueprints, shared template, activity empty states and coverage of grade inputs and static delivery. Names are mostly descriptive, and the client scripts are easy to trace from event to render. Improve repeated form markup, authoring metadata, no-JS submission, narrow-screen controls and browser verification incrementally. Refactor the one-test registry into an assessment catalog when adding the second published test, and give gameplay its own boundary when integrating identity and results. Split practice data validation, attempt state and rendering when moving to persisted scoring. Replace or clear exam-derived placeholders before commercial distribution. Remove the unregistered sample, image keep file and unused generated skin assets only after deciding their fixture/rebuild role.

Highest-impact debt is trustworthy assessment scoring for schools, missing ownership/authorization data, unmanaged content provenance, and unverified production game delivery. Medium impact includes grade fallback coupled to the first subject, page-wide DOM rendering and import-time content loading, browser QA gaps and styling drift as activity types grow. Lower impact includes redundant CSS rules and generated metadata (`DefaultCompany`). The PDF, scaffold models package and commented Unity tuning hooks should each be understood in their respective source/reference/generated roles. No broad rewrite is justified.

## 23. Feature readiness matrix

| Feature | Current status | Supporting files | Existing limitations | Required improvements | Priority |
| --- | --- | --- | --- | --- | --- |
| Homepage | Functional but needs improvement | `templates/index.html` | Generic activity promises across grades | Show available coverage and clarify pilot content | P1 |
| Navigation | Functional but needs improvement | `templates/base.html`, `routes/main.py` | JS-only selector submission; limited flows | Explicit submit/focus and meaningful links | P1 |
| Grade selection | Functional but needs improvement | `app/__init__.py`, `routes/main.py`, `curriculum.py` | Session scope only, no game handoff | Preserve intended context and verify interaction | P1 |
| Subject selection | Functional but needs improvement | `routes/practice.py`, activity templates | Fallback and many empty combinations | Expose content availability | P1 |
| Practice assessments | Partially implemented | `data/assessments/`, `practice.html`, `practice.js` | One test, browser-only score | Expand original content and add authoritative attempts for schools | P0 |
| Flashcards | Partially implemented | `activities.py`, `flashcards.html`, `flashcards.js` | Three one-card decks | Build useful decks and add reviewed metadata | P1 |
| Study resources | Placeholder | `curriculum.py`, `resources/` | Empty lesson lists, reference PDF not routed | Publish authorized topic materials | P2 |
| Space Race integration | Partially implemented | `game.html`, `static/games/pep-space-race/` | Served embed; gameplay, new build and device support unverified | Confirm release build, browser playback and target host | P0 |
| Student accounts | Not implemented | Factory, public routes, `models/__init__.py` | Anonymous visits | School enrollment, identity, session lifecycle | P0 for school records |
| Teacher accounts | Not implemented | Public routes, models placeholder | No classroom authorization | Teacher invitation and role grants | P0 for school records |
| School administration | Not implemented | Public routes, models placeholder | No school scope | School tenant and scoped administration | P0 for school records |
| Parent accounts | Not implemented | Public routes, models placeholder | No guardian linkage | Verified, revocable access | P2 |
| Academic tracking | Partially implemented | `practice.js`, `flashcards.js` | Ephemeral state and score | Persist authenticated, versioned events | P0 for school records |
| Classroom management | Not implemented | Public routes, models placeholder | No class or roster | Class, enrollment and assignments | P1 for school pilot |
| Classroom competitions | Not implemented | `game.html`, public routes | No host, room or ranking | Hosted room protocol and validated events | P2 |
| Online multiplayer | Not implemented | Unity web export and wrapper | No application realtime transport | Decide multiplayer scope after room-based pilot | P3 |
| Subscriptions | Not implemented | Public route inventory | No entitlement model | School licences and individual plans | P2 |
| Payment processing | Not implemented | `requirements.txt`, public route inventory | No provider integration | Checkout, signed webhooks and reconciliation | P2 |
| Security | Partially implemented | Factory, `routes/main.py`, `.gitignore` | CSRF and preference controls; missing school and deployment safeguards | Stage production controls and tenant tests | P0 |
| Accessibility | Partially implemented | Templates and `styles.css` | Input styling and live feedback; unverified navigation and game access | Audit interactions on target devices and assistive tech | P1 |
| Mobile responsiveness | Partially implemented | `styles.css`, Unity template CSS | CSS breakpoints; game controls and fit unverified | Validate phone/tablet layouts and device policy | P1 |
| Production deployment | Partially implemented | `run.py`, factory, `requirements.txt` | Local launch and factory; missing production stack | WSGI, HTTPS, monitoring and game asset host | P0 |

P0 is a release gate for the relevant pilot or school feature. P1 improves the early product, P2 follows initial scope or pilot data, and P3 is later exploration.

## 24. Recommended solo-developer roadmap

| Phase | Recommended order and existing reuse | Dependencies and risks | Complexity and completion criteria |
| --- | --- | --- | --- |
| 1. Website MVP | Define a pilot grade/subject slice; clear or replace content; make availability visible in the existing nav; extend the existing practice/cards; import and validate a release WebGL build; improve touch, keyboard, zoom and responsive layouts; deploy anonymously for usability testing | Content rights and review, access to Unity source/export, actual school devices, working browser QA. Main risks are thin content and unreliable cold game loads | Medium. A supervised group can finish each offered activity on supported devices, with browser tests passing and deployed Unity assets verified |
| 2. Accounts and academic tracking | Define identity and tenant conventions; add PostgreSQL/migrations and student enrollment/auth; persist server-scored assessment attempts; add flashcard activity and game event ingestion; build a student history/dashboard | Immutable content IDs and event contracts, retention decisions, production deployment. Main risks are untrusted client outcomes and mishandled identity | High. One learner can securely sign in, complete the activities and see accurate history with retries handled |
| 3. School-ready platform | Add teacher and school roles; create classroom/roster and authorized assignments; show reporting first for a single classroom; then add school administration, data access controls, retention and audit operations | Phase 2, partner school agreements and privacy review. Main risks are cross-school leaks, unverified guardianship, and account support burden | High. A school-managed pilot has verified isolation, reproducible reports, accessible core flows and tested deletion/export/support procedures |
| 4. Classroom competitions | Create teacher-hosted sessions and expiring codes; implement synchronized start and reconnect; validate answers, record live progress, produce leaderboard and post-session reports; evaluate concurrent racing scope after classroom testing | Game bridge, authorization, event authority and representative classroom load. Main risks are fairness, disconnections, clock skew and burst loading | High. An invited class can start, recover from interruption and receive consistent live and post-session results |
| 5. Commercial launch | Harden the pilot deployment with monitoring, support and restore drills; onboard pilot schools; define licence/seat entitlements; then add individual subscriptions, provider checkout, invoicing and reconciled billing as demand supports them | Verified licence/rights and privacy operations, service costs, support coverage and commercial terms. Main risks are billing drift and operational overload | High. Schools can onboard, renew and obtain support, records are recoverable, and payments/entitlements reconcile across retries |

Use Phase 1 to learn from a narrow supervised pilot. Phase 3 is the first appropriate milestone for a pilot that depends on identifiable school records and teacher reporting.

## 25. Final assessment

The repository is a useful foundation for a student-facing prototype and for incremental commercialization. Its strongest parts are the small app factory and two blueprints, central curriculum registry, consistent Jinja shell, substantial single-task practice flow, and meaningful Flask route/data coverage. Its biggest weaknesses are thin content, exam-derived materials awaiting rights review, absence of durable learning records and school authorization, and unverified Unity gameplay on target devices. A targeted refactor of the content catalog and attempt flow is justified as their responsibilities grow.

**Website MVP readiness is 5/10.** Four page shells, preference handling, one detailed task, sample cards and game HTTP delivery are evidenced. Thin Grade 4–5 coverage, sample decks, browser QA limitations and the game/device and rights gates prevent an unsupervised release rating.

**Commercial school deployment readiness is 2/10.** The reusable student experience and basic request safeguards earn foundational credit. School identity, tenant boundaries, trusted history, operations, deployment and rights/privacy work remain substantial.

| Rank | Technical issues | Product improvements |
| --- | --- | --- |
| 1 | Confirm release WebGL startup, response headers and classroom delivery | Choose a pilot grade/subject slice with teachers |
| 2 | Establish content provenance and stable item versions | Publish enough approved questions/cards for repeat use |
| 3 | Restore browser test coverage and verify target-device accessibility | Surface activity availability before navigation |
| 4 | Implement trusted attempts and game event ingestion when adding tracking | Make game input requirements and completion expectations clear |
| 5 | Introduce tenant-scoped identity, records and production operations | Provide one useful teacher classroom report before wider rollout |

The major architectural decisions are tenant and identity boundaries, school versus individual enrollment, the canonical versioned content and taxonomy model, which activity results require server authority, and whether Unity assets stay same-origin or use a separate static host. Choose the supported classroom device/input policy and the scope of game competition before committing to realtime architecture.

### Next ten development tasks

1. Confirm pilot grades, subjects, partner classrooms, devices and bandwidth.
2. Inventory permissions and provenance for every included exam-derived and third-party asset.
3. Add original or cleared assessments and meaningful flashcard decks for the pilot slice.
4. Add assessment identifiers and availability-aware grade/subject navigation.
5. Make the Chromium harness operational and verify keyboard, zoom, touch and screen-reader basics.
6. Import the intended Unity release as a coherent versioned export and verify startup, fullscreen and input on school devices.
7. Stage production WSGI and static asset hosting and measure classroom cold loads over HTTPS.
8. Run supervised anonymous classroom testing and fix observed blockers.
9. Design tenant-scoped accounts, migrations, privacy operations and server-validated attempt/event ingestion.
10. Deliver a single classroom enrollment, assignment and teacher report workflow with isolation and retention checks.

### Decisions for the project owner

- Which grade/subject slice, device types and schools define the pilot?
- Which exam and Unity assets have documented permissions, and who reviews original instructional material and calculated answers?
- Is the pilot anonymous, or does it require identifiable student accounts, enrollment and reports from the start?
- Who maintains the Unity source and publishes question-bank versions, and is Space Race expected to support phones or desktop-only classroom play?
- Which school and parent access rules, host region, retention terms, and commercial milestones should drive the first paid release?
