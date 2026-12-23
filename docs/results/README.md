# Assessment results implementation report

The [source register and field-by-field review](../../CURRICULUM_MAPPING.md) identifies the Ministry documents, source locations, missing frameworks and alignment issues. The 2027 specifications remain provisional. No changes were made to questions, keys, durations, publication or scoring rules.

|Paper|Questions|Scored fields|Curriculum-backed|Pending classification|
|---|---:|---:|---:|---:|
|Grade 4 Literacy|30|30|28|2|
|Grade 4 Numeracy|30|30|21|9|
|Books Without the Wait|7|8|8|0|
|Reading Garden Station|12|29|16|13|
|Grade 6 Language Arts|60|60|45|15|
|Grade 6 Mathematics|60|60|52|8|
|Total|199|217|170|47|

## Reading the results

The compact overview retains public navigation and footer. It separates awarded marks over total, attempted and marked accuracy, and response completion. The regression fixture gives 11/60 (18.3%), 11/15 (73.3%) and 15/60 (25%). Grade 5 shows the automatic component against its own maximum, pending written marks, blank written opportunities and total marks. Written work receives no automatic grade. Partial and follow-through credit use the server marker.

The grade, subject, strand, topic and objective crosswalk is independent of annual coverage. Only primary, supported mappings count in topic summaries. Unclassified marks remain in the total. Fewer than three scored attempts triggers a local limited-evidence reminder. This is an interface convention with no proficiency implications.

The navigator counts original questions. A multipart question with pending writing appears under Awaiting review. Its individually marked fields retain their statuses. Strand summaries and topic rows count each original question once per group if any associated field was attempted. Accuracy uses the sum of earned marks divided by attempted, scored marks. Pending work remains separate. Green starts at 75% and amber at 50%. These are display choices only. The review page preloads read-only panels and unique references after submission. Local filtering intersects result and topic, retains original labels and preserves shared passage scroll. The retained papers have a submitted table and reference graphs. No retained paper has editable bar inputs, so a future graph-entry paper would need a dedicated submitted graph view.

Both pages require a published paper, owning session and submitted server attempt. Responses are snapshots, privately rendered with no-store caching. Draft, CSRF, publication and expiry protections are unchanged. Retake returns to timer selection for a new guest attempt. No persistent history or authentication was added.

## Verification

All 43 unittest checks passed with PEP_TEST_BROWSER set to Chrome. The separate Playwright check ran all six papers in Chrome at 1920, 1440, 1024, 768, 390 and 320 CSS pixels. It checked responsive document width, read-only controls, local question changes, combined filters, empty results and written work. Screenshots below use temporary test attempts. Browser coverage is limited to Chromium. Startup with the virtual environment Python and run.py returned HTTP 200. Playwright is a verification-only dependency.

## UI refinements

The active sidebar keeps its heading, legend and submission control in view. Only the grid shrinks and scrolls. Chrome checks covered open navigators at 1024×768, 1280×720, 1366×768, 1440×768 and 1920×1080. Review uses result buttons and a grouped topic selector. History records the selected question and filters. No changes to curriculum data, marking or publication.

Chrome 159 at 1440×768, using python -m tests.measure_review with Playwright and an already loaded Grade 6 Language Arts review. Each condition alternated Next and Previous 40 times after four warmups. Timings are medians in milliseconds. The animation frame callback measures scheduling, without confirming physical display time. Initial page loading is excluded.

|Simulated latency|Layout before|Layout after|Next frame before|Next frame after|
|---|---:|---:|---:|---:|
|0 ms|2.7|1.3|6.9|6.9|
|300 ms|2.3|1.3|6.8|6.9|

No network requests occurred during either navigation run. The new code switches just the old and new panels. Frame timing stayed effectively unchanged.

Modified app/assessment/results.py, app/templates/assessment_results.html, app/templates/assessment_review.html, app/static/css/assessment-workspace.css, app/static/css/results.css, app/static/js/review.js, tests/test_results.py, tests/check_results_browser.py, this report and its original screenshots. Added tests/measure_review.py and screenshots for the [active assessment](active.png), [filtered review](filtered.png), [mobile results](results-mobile.png) and review at [320](review-320.png), [768](review-768.png), [1024](review-1024.png) and [1920](review-1920.png) pixels.

## Original implementation file inventory

Added app/data/nsc.py, app/assessment/results.py, app/templates/assessment_review.html, app/static/js/review.js, app/static/css/results.css, tests/test_results.py, tests/check_results_browser.py, CURRICULUM_MAPPING.md, this report and the five PNGs below. Updated .gitignore, app/routes/assessment.py, app/templates/assessment_results.html, tests/browser_interactions.html, tests/test_assessments.py, tests/test_expansion.py and tests/test_pep2027.py. No project files deleted. Private downloads, working text extracts and test logs are ignored under tests/reference_curriculum.

![Overview](overview.png)

![Expanded strand](topics.png)

![Reading review](review.png)

![Performance Task](task.png)

![Mobile review](mobile.png)
