# Syntech Academy flashcard content

## Inventory

360 cards published in 36 sets. Each set has ten cards. Totals count each card once by its primary educational source. Every row represents one grade and subject in app/data/cards. LIT means Literacy, NUM Numeracy, LA Language Arts and MATH Mathematics.

|File|Space Race|Practice concept|Direct NSC example|Total|Set titles|
|---|---:|---:|---:|---:|---|
|g4_num.json|34|26|0|60|Place value and number names · Adding, subtracting and money · Multiplying and sharing · Equal parts and fractions · Capacity, mass and time · Shapes and boundaries|
|g4_lit.json|28|32|0|60|Finding details and sequence · Clues, causes and inferences · Words in context · Synonyms and opposites · Capital letters and punctuation · Verbs and joining words|
|g5_math.json|43|8|9|60|Groups, totals and remainders · Saving and spending · Bar graphs and pictographs · Angles and lines · Area and covering surfaces · Time and timetables|
|g5_la.json|33|24|3|60|Details and evidence · Reading between the lines · Using two sources · How texts are organised · Context and word meanings · Writing an explanation|
|g6_math.json|36|24|0|60|Number properties and operations · Computing with fractions · Ordering and calculating decimals · Percentages and discounts · Ratio, rate and scale · Area, volume and surface area|
|g6_la.json|27|33|0|60|Scanning and finding information · Inferences and attitudes · Main ideas, facts and opinions · Vocabulary and word parts · Agreement, clauses and tenses · Linking and punctuating ideas|
|Total|201|147|12|360|36 sets|

## Provenance and evidence

- Six JSON banks embedded in `app/static/games/pep-space-race/Build/Build2.data.br` contained 90 records each, 540 in all. The Brotli and UnityFS data were inspected read-only in memory. Card source codes beginning with G identify the original bank and question. Suitable standalone prompts were retained or adapted, alternatives removed and the indexed answer checked. Ambiguous or option-dependent items were rewritten or omitted. Explanations were written for recall. The app needs no Unity parser.
- Paper slug and question ID separated by a slash identify a concept from the six existing assessments. These cards teach the skill with definitions and new examples. No assessment response data, rubrics or answer keys are loaded by the study page. No unchanged sample deck is included. The old synonym concept is covered in Grade 4. Out-of-scope Science is excluded.
- A plus a page number refers to the September 2021 Ministry analysis. The 12 direct examples draw on pages 23, 25 and 42. All sets also use the [curriculum evidence register](CURRICULUM_MAPPING.md). New Grade 5 topics in the existing taxonomy cover elapsed time (A23), angles and lines (A25) and contextual vocabulary (A42). Assessment mappings remain unchanged.
- Topic IDs resolve through app/data/nsc.py. The card inherits grade and subject from its file, its set ID from the parent set, and its strand and curriculum reference from the topic. Sets can bring together complementary skills. The game bank or paper identifies the teaching idea. Curriculum references support the skill, not a claim that the Ministry supplied a particular example.

## Quality checks and gaps

The collection uses the local checked status for editorially reviewed examples with supported topics. No professional teacher sign-off or Ministry endorsement is claimed. These are study materials, not an official examination blueprint. All 47 pending assessment classifications remain outside the verified crosswalk. Listening and speaking, extended writing feedback and the full range of reasoning and data-handling skills are not covered. No Ability Test content is included.

Initial selection excluded repeated game vocabulary and questions that required distractors. Normalised prompt comparison ignores case, spacing and common punctuation while preserving decimal points. Similarity screening during selection identified repeated calculations. For example, the Grade 6 fraction card now asks for the original whole and the area card asks about a change in width. Different numbers may be intentional when they illustrate a rule such as rounding at a midpoint or identifying angle categories. Automated checks cannot establish educational quality or detect every semantic duplicate.

## Educational review queue

No authored cards currently flagged. The 360 published cards remain available for professional classroom review. Add pending IDs and reasons here when a source, wording or solution is uncertain. Mark those records pending and draft in the content file. The application omits them even for direct set URLs. Unselected game questions are not draft cards.

## Editing and publishing

1. Edit the UTF-8 grade and subject file in app/data/cards. Use an immutable unique ID for a set and each card. Keep IDs stable when reordering. Set records require id, title, status and a nonempty cards list.
2. Provide id, question, answer, topic, source, review and status. Explanation and example are optional. Use a short plain-text prompt that can be answered without choices. Avoid assessment wording and identifying details. Use a new ID for a distinct card.
3. Start with review set to pending and status set to draft. Resolve the topic against the correct underlying grade and subject. Check the primary source, read the answer without the prompt writer's assumptions, solve the example independently and compare with existing cards and papers. Have a teacher assess uncertain wording and grade fit. Record any new curriculum evidence before expanding the taxonomy.
4. After review set review to checked, set card and set status to published and remove the resolved queue entry. Only supported records pass the release filter. The version hash automatically invalidates stale sessions when released content changes. Restart Flask after editing.
5. Run `python -m unittest discover` and `python -m tests.check_flashcards_browser` with Chrome and Playwright available for the browser check. Set PEP_TEST_BROWSER to Chrome for the existing integration suite. Adjust snapshot counts when adding sets and cards. Verify topic search, direct links, responses, hints, mobile fit and review rounds.

## Interaction checks

[Library](docs/flashcards/library-1440.png) · [Grade and subject filter](docs/flashcards/filtered.png) · [Front](docs/flashcards/study-1366.png) · [Back](docs/flashcards/answer.png) · [Progress](docs/flashcards/progress.png) · [Completion](docs/flashcards/complete.png) · [Practice round](docs/flashcards/practice.png) · [Mobile library](docs/flashcards/library-390.png) · [Mobile study](docs/flashcards/study-390.png)

Chrome 159, 1366 × 768, local Grade 4 fractions set. Median synthetic click through synchronous layout over 40 samples per action after four warmups was 0.60 ms for reveal, 1.25 ms for Next and 1.80 ms for rating and advancing. The measurements exclude initial loading, paint and transition time. No requests occurred in the measured loop. The browser check also traverses all cards at 320 px and checks that flipping preserves height.
