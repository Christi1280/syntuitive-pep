# Assessment review

Private development document with answer keys. Keep outside public templates, asset directories and deployment bundles. These original practice materials have no official approval.

## Educational review and publication

Run `python run.py` and open `http://127.0.0.1:5000/practice`. All six papers are published in the development application. This makes them available for review and does not constitute educational approval.

1. Complete each paper with the timer enabled and disabled. Record independent calculations and source checks, then complete its checklist.
2. Confirm the operative 2027 blueprint, especially question counts, test duration and curriculum coverage. Update the provisional configuration once these are verified.
3. Record your name and approval date after completing the educational review. Future papers can be kept private by setting their status to `draft` in `app/assessment/catalog.py`. Published papers use the normal library and the default limit is one per grade and subject.

Reference PDFs were found under `tests/reference_papers/` in this workspace. Both that directory and the requested root location are Git-ignored. Files were inspected privately and are not served. Suggested rubrics are authored by Syntech Academy.

For follow-through rules below, `+`, `-`, `*` and `/` denote arithmetic. `gap(a,b)` returns the positive shortfall `max(0, a - b)`. `round(value, step)` rounds half up to a multiple of the step. `ceil` rounds up and `floor-div` divides and rounds down. A matching carried-forward result receives the field marks once. Written fields remain pending manual review.

## PEP 2027 alignment

### Evidence and limits

- The November 4, 2026 reporting on the Ministry announcement gives Grade 4 Literacy and Numeracy on June 2, Grade 5 Mathematics and Language Arts Performance Tasks on June 16, and Grade 6 Mathematics CBT (with Numeracy), Language Arts CBT (with Literacy) and Ability Test on April 21-22, 2027. The announcement as reported retains the adjusted components. [Jamaica Gleaner](https://web5.jamaica-gleaner.com/article/news/20261104/moe-continues-adjusted-pep-exams-2027-due-ongoing-melissa-recovery)
- The Government's 2026 summary documents the historical multiple-choice structure of 30 per Grade 4 test, 60 per Grade 6 CBT and 40 for Grade 6 Ability, plus scenario-based Grade 5 Performance Tasks. These were 2026 figures. [Jamaica Information Service](https://jis.gov.jm/information/get-the-facts/changes-to-the-primary-exit-profile/) [Ministry Priority Bulletin 04/2026](https://pep.moey.gov.jm/wp-content/uploads/2026/01/PRIORITY-BULLETIN-04-2026-UPDATES-TO-ADMINSTRATION-OF-NATIONAL-EXAMINATIONS-FOR-2025-2026-2.pdf)
- Curriculum checks used the Ministry's [Grade 4 NSC](https://pep.moey.gov.jm/wp-content/uploads/2018/09/NSC-Grade-4-Combined-FINAL.pdf), [Grade 5 NSC](https://moey.gov.jm/wp-content/uploads/2020/08/Grade-5-Exploratory-Core.pdf), [Grade 6 NSC](https://pep.moey.gov.jm/wp-content/uploads/2022/07/NSC-GRADE-SIX-FINAL-Jan-08-2020.pdf) and [Mathematics scope and sequence](https://pep.moey.gov.jm/wp-content/uploads/2024/08/Multigrade-Manual-Sept2020-3.pdf#page=162). Historical [Mathematics CBT samples](https://moey.gov.jm/wp-content/uploads/2018/08/Mathematics-CBT-Practice-Items-June-25-2018.pdf) and [Language Arts CBT samples](https://moey.gov.jm/wp-content/uploads/2018/08/Language-Arts-CBT-Practice-Items-June-25-2018.pdf) informed response formats.
- Bulletin 149/2026 and a definitive 2027 test blueprint were unavailable for confirmation. Exact item counts, duration, strand weights, literacy and numeracy allocations, calculator rules, and the reported Term 1 plus Term 2 Units 1-2 boundary remain unverified. A [Ministry Grade 4 registration card](https://pepregistration.moey.gov.jm/Home/RegistrationCard/4) still uses an older label. Use the reported 2027 format for these review drafts and obtain the operative bulletin before approval.
- The six private PDFs are under `tests/reference_papers/`. Grade 4 June 2025 `literacy2025.pdf` and `math2025.pdf` are Performance Tasks useful for expected reading and numerical demand. Grade 5 June 2026 `language2026.pdf` and `math2026.pdf` are directly relevant Performance Task references. Grade 6 March 2025 `language2025.pdf` and `math2025.pdf` are Performance Tasks with useful skill contexts and a different response format. No copies are served.
- The [2018 Ministry Ability samples](https://moey.gov.jm/wp-content/uploads/2018/08/Ability-Test-Practice-Items-June-23-2018.pdf) are historical. There is no private Ability reference or verified 2027 blueprint. Obtain current sample items, verbal and quantitative reasoning distribution, duration, instructions and scoring approach before authoring a full paper.

### Grade 5 review


**Books Without the Wait.** The two sources, six short or selected questions and evidence-based essay match the June 2026 booklet's format and demand. The survey percentages total 100. The 18% ranking and Source 2's overlapping labelled-returns-tray action are supported by the data. The essay rubrics assess three distinct actions, their impact, source use and composition. Existing mark total is 15 (4 automatic and 11 manual). The 90-minute value follows the reference booklet. Compare acceptable paraphrases during a personal timed attempt. Its source comparison and explanatory writing are compatible with Grade 5 NSC skills; the exact 2027 boundary and weighting remain unverified.

**Reading Garden Station.** Four sections preserve the June 2026 reference's data-to-decision progression. Verified the count of 78, the inclusive 24-person threshold, 30 square metres of coverage, 10 packs, both supplier totals, and the budget reduction from J$34,800 to J$33,950. Confirm the learner can follow the three constraints and the whole-pack promotion in a personal timed attempt. Existing marks total 32 (22 automatic and 10 manual); follow-through credits a correctly carried calculation and written working remains manual. Data interpretation, measurement and applied number work fit Grade 5 NSC skill families. Confirm the exact assessment scope for area and pricing against Bulletin 149/2026. The 90-minute setting follows the reference booklet.

Both Grade 5 papers retain their Performance Task format. Their questions and rubrics were preserved. Their educational approval remains pending.

### Complete assessment inventory

| Grade | Subject | Paper | Format | Items or subquestions | Minutes | Status |
|---|---|---|---|---:|---:|---|

| 4 | Literacy | Grade 4 Literacy Practice | Multiple Choice | 30 | 45 (provisional) | Published for development review |
| 4 | Numeracy | Grade 4 Numeracy Practice | Multiple Choice | 30 | 45 (provisional) | Published for development review |
| 5 | Language Arts | Books Without the Wait | Performance Task | 7 | 90 | Published for development review |
| 5 | Mathematics | Reading Garden Station | Performance Task | 12 | 90 | Published for development review |
| 6 | Language Arts | Grade 6 Language Arts CBT Practice | Curriculum-Based Test | 60 | 110 (provisional) | Published for development review |
| 6 | Mathematics | Grade 6 Mathematics CBT Practice | Curriculum-Based Test | 60 | 110 (provisional) | Published for development review |

## Books Without the Wait

- Assessment ID — `books-without-the-wait`
- Grade and subject — Grade 5 Language Arts
- Reference examination — June 2026 PEP Grade 5 Language Arts Performance Task. Private file: `grade_5/language2026.pdf`. A chart and a table feed six short or selected responses and an essay.
- Type and duration — Performance Task, 90 minutes
- Structure — 2 sections and 7 question screens (questions and subquestions)
- Marks — 15 total, 4 automatic and 11 manual
- Topics and skills — Reading a pie chart, Comparing information, Inference, Explanatory essay
- Formats — short text, single choice, written working or extended response, shared sources
- Publication status — Published for development review
- Known limitations — The survey is fictional. Accept other relevant evidence-based actions in the essay. Check reasonable hand-marked paraphrases against the chart and table.
- Reviewer and approval date — ____________________

### Review checklist

- [ ] All source material, questions and required response formats verified
- [ ] Answers, alternatives, calculations and rubrics independently verified
- [ ] Both timer settings completed with navigation, draft saves, progress and results checked
- [ ] Keyboard and mobile controls checked
- [ ] Approved for publication by reviewer

### Question-by-question key

#### 1 — `rank` (1 mark)

The lowest share is forgotten cards at 12%. Difficulty finding the right shelf is next at 18%.

- **Difficulty** (`rank.problem`, 1 mark) — hard to find the right shelf, finding the right shelf, difficulty finding the right shelf, not finding the right shelf, hard to find the shelf, could not find the right shelf
  - Listed variants are accepted ignoring case, extra whitespace and a final full stop. Review other equivalent formulations manually during paper review.

#### 2 — `shared` (1 mark)

The same idea appears in the first row of the Classroom and Library columns.

- **Shared action** (`shared.action`, 1 mark) — Put returned books into a labelled returns tray.
  - State that returned books go into a labelled returns tray in both places. (1 mark)

#### 3 — `source` (1 mark)

The At home column of Source 2 lists actions families can take.

- **Source** (`source.source`, 1 mark) — source 2, 2, two, source two, the table, source 2 table, the ideas table
  - Listed variants are accepted ignoring case, extra whitespace and a final full stop. Review other equivalent formulations manually during paper review.

#### 4 — `inference` (1 mark)

The table lists distinct ideas for school and home. It does not establish a causal link between keeping a card and shortening queues.

- **Conclusion** (`inference.answer`, 1 mark) — Families and school staff can help with different parts of borrowing.
  - Award the field marks for the stated answer.

#### 5 — `organisation` (1 mark)

The chart groups survey reasons; the table groups ideas by place. Both use labelled categories.

- **Organisation** (`organisation.answer`, 1 mark) — They group information into labelled categories.
  - Award the field marks for the stated answer.

#### 6 — `evidence` (2 marks)

The survey identifies the queue as the largest difficulty; the table offers an action that directly addresses it.

- **Source 1 evidence** (`evidence.survey`, 1 mark) — The long checkout queue was the most reported difficulty, at 42%.
  - Identify the long queue as the largest survey concern or accurately give its share. (1 mark)
- **Source 2 evidence** (`evidence.table`, 1 mark) — A second checkout desk at busy times could serve more pupils at once.
  - Use the second checkout desk idea as relevant evidence. (1 mark)

#### 7 — `essay` (8 marks)

Accept any three distinct, practical school actions with an explanation, accurate source evidence and an organised essay.

- **Your essay** (`essay.essay`, 8 marks) — The school can help more pupils borrow books by making it easier to find, choose and check out a book.  First, the library could open another checkout desk when the queue is longest. The survey shows that queues were the most common difficulty. Two desks could serve more pupils during the same break.  Second, topic signs could help pupils find a shelf without asking for directions. Third, a waiting list would let pupils request a popular book that has already been borrowed.  These changes would tackle different problems, so pupils could spend more of their library time reading.
  - Introduce the borrowing problem. (1 mark)
  - Explain how a first distinct action helps. (1 mark)
  - Explain how a second distinct action helps. (1 mark)
  - Explain how a third distinct action helps. (1 mark)
  - Use and paraphrase a correctly attributed source detail. (1 mark)
  - Conclude by drawing the ideas together. (1 mark)
  - Organise in paragraphs. (1 mark)
  - Use generally correct spelling, punctuation and grammar. (1 mark)

## Reading Garden Station

- Assessment ID — `reading-garden-station`
- Grade and subject — Grade 5 Mathematics
- Reference examination — June 2026 PEP Grade 5 Mathematics Performance Task. Private file: `grade_5/math2026.pdf`. Four parts progress from graph readings to constraints, supplier pricing and budget reasoning.
- Type and duration — Performance Task, 90 minutes
- Structure — 4 sections and 12 question screens (questions and subquestions)
- Marks — 32 total, 22 automatic and 10 manual
- Topics and skills — Bar graphs, Comparing constraints, Area and coverage, Discounts and budgets
- Formats — editable table, numerical response, short text, single choice, written working or extended response, yes/no or true/false, shared sources
- Publication status — Published for development review
- Known limitations — The graph measures observations per location, not distinct visitors. Supplier bundles assume whole packs; signs and shelving are fixed and the basket quantity has a minimum.
- Reviewer and approval date — ____________________

### Review checklist

- [ ] All source material, questions and required response formats verified
- [ ] Answers, alternatives, calculations and rubrics independently verified
- [ ] Both timer settings completed with navigation, draft saves, progress and results checked
- [ ] Keyboard and mobile controls checked
- [ ] Approved for publication by reviewer

### Question-by-question key

#### 1A — `counts` (2 marks)

Read the tops of the two bars against the scale: Almond 24 and Cedar 18.

- **Almond count** (`counts.almond`, 1 mark) — 24
  - Award the field marks for the stated answer.
- **Cedar count** (`counts.cedar`, 1 mark) — 18
  - Award the field marks for the stated answer.

#### 1B — `total` (2 marks)

Sum all three recorded counts. These are observations at stations, not a count of distinct visitors.

- **Total people counted** (`total.people`, 1 mark) — 78
  - Also accept a valid follow-through calculation `+(counts.almond (at least 0), 36, counts.cedar (at least 0))`.
- **Show your working** (`total.working`, 1 mark) — Add the readings: 24 + 36 + 18 = 78 people counted.
  - Show the correct method for the requested calculations, with relevant quantities and units. (1 mark)

#### 1C — `highest` (1 mark)

Bamboo has the tallest bar at 36 people.

- **Station** (`highest.station`, 1 mark) — Bamboo
  - Award the field marks for the stated answer.

#### 2A — `criteria` (9 marks)

Almond meets all three limits. Bamboo fails only the count limit (36 > 24). Cedar fails distance and time (27 > 20 and 24 > 18).

- **Almond: distance** (`criteria.almond-distance`, 1 mark) — Yes
  - Award the field marks for the stated answer.
- **Almond: time** (`criteria.almond-time`, 1 mark) — Yes
  - Award the field marks for the stated answer.
- **Almond: count** (`criteria.almond-count`, 1 mark) — Yes
  - Award the field marks for the stated answer.
- **Bamboo: distance** (`criteria.bamboo-distance`, 1 mark) — Yes
  - Award the field marks for the stated answer.
- **Bamboo: time** (`criteria.bamboo-time`, 1 mark) — Yes
  - Award the field marks for the stated answer.
- **Bamboo: count** (`criteria.bamboo-count`, 1 mark) — No
  - Award the field marks for the stated answer.
- **Cedar: distance** (`criteria.cedar-distance`, 1 mark) — No
  - Award the field marks for the stated answer.
- **Cedar: time** (`criteria.cedar-time`, 1 mark) — No
  - Award the field marks for the stated answer.
- **Cedar: count** (`criteria.cedar-count`, 1 mark) — Yes
  - Award the field marks for the stated answer.

#### 2B — `site` (1 mark)

Almond meets the limits with 18 m, 16 seconds and exactly 24 people counted.

- **Best station** (`site.station`, 1 mark) — Almond
  - Award the field marks for the stated answer.

#### 2C — `reason` (2 marks)

Almond’s three values are at or below their respective upper limits.

- **Your reason** (`reason.reason`, 2 marks) — Almond is 18 m away and takes 16 seconds to reach, which are within 20 m and 18 seconds. Exactly 24 people passed it, so it meets the count limit too.
  - Compare the station’s distance and time accurately with both limits. (1 mark)
  - Compare its count accurately with the limit, including the allowed equality. (1 mark)

#### 3A — `area` (2 marks)

Area of a rectangle equals length multiplied by width.

- **Area of one panel (m²)** (`area.area`, 1 mark) — 6
  - Award the field marks for the stated answer.
- **Show your working** (`area.working`, 1 mark) — Multiply 3 m by 2 m to get 6 m².
  - Show the correct method for the requested calculations, with relevant quantities and units. (1 mark)

#### 3B — `packs` (2 marks)

Find the total area, divide by what a pack covers and round up if the calculation leaves a fraction.

- **Whole packs needed** (`packs.packs`, 1 mark) — 10
  - Also accept a valid follow-through calculation `ceil(/(*(5, area.area (at least 1)), 3))`.
- **Show your working** (`packs.working`, 1 mark) — Five panels need 5 × 6 = 30 m². Each pack covers 3 m², so 30 ÷ 3 = 10 packs.
  - Show the correct method for the requested calculations, with relevant quantities and units. (1 mark)

#### 4A — `harbour` (2 marks)

For every five packs received, four are paid for. For ten packs, pay for eight.

- **Harbour Supply cost (J$)** (`harbour.cost`, 1 mark) — 14400
  - Also accept a valid follow-through calculation `*(1800, -(packs.packs (at least 1), floor-div(packs.packs (at least 1), 5)))`.
- **Show your working** (`harbour.working`, 1 mark) — Two groups of five packs include two free packs. Pay for 10 − 2 = 8 packs. 8 × J$1,800 = J$14,400.
  - Show the correct method for the requested calculations, with relevant quantities and units. (1 mark)

#### 4B — `cedar` (2 marks)

Subtract the discount from the unit price before multiplying by ten.

- **Cedar Store cost (J$)** (`cedar.cost`, 1 mark) — 15000
  - Also accept a valid follow-through calculation `*(1500, packs.packs (at least 1))`.
- **Show your working** (`cedar.working`, 1 mark) — The discount reduces each pack to J$1,500. 10 × J$1,500 = J$15,000.
  - Show the correct method for the requested calculations, with relevant quantities and units. (1 mark)

#### 4C — `cheaper` (2 marks)

Harbour Supply costs J$14,400, which is J$600 less than Cedar Store’s J$15,000.

- **Cheaper supplier** (`cheaper.supplier`, 1 mark) — harbour supply, harbour, harbour supply shop
  - Listed variants are accepted ignoring case, extra whitespace and a final full stop. Review other equivalent formulations manually during paper review.
- **Cost difference (J$)** (`cheaper.difference`, 1 mark) — 600
  - Also accept a valid follow-through calculation `abs(-(cedar.cost (at least 1), harbour.cost (at least 1)))`.

#### 5 — `budget` (5 marks)

Other costs total J$20,400. Add J$14,400 to get J$34,800. Removing one basket saves J$850; the revised total is J$33,950.

- **Original total (J$)** (`budget.total`, 1 mark) — 34800
  - Also accept a valid follow-through calculation `+(20400, min(harbour.cost (at least 1), cedar.cost (at least 1)))`.
- **Amount over budget (J$)** (`budget.over`, 1 mark) — 800
  - Also accept a valid follow-through calculation `gap(budget.total (at least 1), 34000)`.
- **Your revised plan** (`budget.plan`, 3 marks) — Buy three baskets instead of four and keep both signs and shelving units. That saves J$850, giving a revised total of J$33,950, which is J$50 under budget. Three baskets is the required minimum.
  - Identify the permitted reduction of one basket and retain minimum quantities. (1 mark)
  - Show revised expenditure with a valid subtraction. (1 mark)
  - Compare the revised total with the J$34,000 budget. (1 mark)

## Grade 4 Literacy Practice

- ID: `pep-2027-grade-4-literacy`
- Format: Multiple Choice with four options and one automatically marked answer per item
- Settings: 30 items, 30 automatic marks, no manual marks, 45 minutes. Count and timing are provisional.
- Curriculum sampling: Reading a story, Reading a notice, Finding details and making inferences, Language and punctuation.
- Status: Published for development review.

### Personal review checklist

- [ ] Verify the operative bulletin and compare this provisional curriculum sample with its blueprint.
- [ ] Check every prompt, worked answer and timed section.
- [ ] Complete the paper with the timer enabled and disabled and compare the results with the key.
- [ ] Approve publication and record your name and date.

### Key and worked explanations

- **1 (`q01`)**: A. Visitors had no sign showing where to wait. (1 mark). The opening sentence says the court had no waiting-area sign.

- **2 (`q02`)**: B. To check which route visitors could use. (1 mark). The first arrow pointed to a locked gate. Walking the route helped them find an open path.

- **3 (`q03`)**: D. Visiting pupils found the waiting area. (1 mark). The visitors found the area on Friday, after the sign was corrected.

- **4 (`q04`)**: B. A way to get somewhere. (1 mark). Walking the route means following the way visitors should go.

- **5 (`q05`)**: B. The direction the sign pointed. (1 mark). They turned the board around and painted a new arrow for the open path.

- **6 (`q06`)**: C. Check a plan before you put it into use. (1 mark). Checking the route showed the children how to correct their plan.

- **7 (`q07`)**: C. Friday at noon (1 mark). The first sentence gives Friday at 12 noon.

- **8 (`q08`)**: A. Put the book on the return table. (1 mark). The notice first tells pupils to place their book on the return table.

- **9 (`q09`)**: C. Choose one book to take home. (1 mark). The notice explains that the ticket is used to choose one book.

- **10 (`q10`)**: B. So pupils without books can still join. (1 mark). The notice directly connects the spares with giving everyone a chance to join.

- **11 (`q11`)**: D. To tell pupils how to take part in the swap. (1 mark). The notice gives the time, place and instructions for joining.

- **12 (`q12`)**: C. Thursday (1 mark). The notice says to tell her by Thursday.

- **13 (`q13`)**: B. The birdbath was empty by midday. (1 mark). Rico first noticed that the usual birdbath ran out of water.

- **14 (`q14`)**: C. He washed the bowl. (1 mark). Although rain filled the bowl, the passage says he still washed it.

- **15 (`q15`)**: A. Washed with water. (1 mark). He used water to clean the bowl.

- **16 (`q16`)**: D. He wanted to avoid frightening the birds. (1 mark). Rico kept quiet so the birds would stay.

- **17 (`q17`)**: D. Rico saw two birds drinking. (1 mark). The second paragraph begins with this observation.

- **18 (`q18`)**: C. Considerate (1 mark). His regular cleaning and quiet watching show care for the birds.

- **19 (`q19`)**: A. Tari lives in Jamaica. (1 mark). The first word and the proper names Tari and Jamaica need capitals.

- **20 (`q20`)**: B. Question mark (1 mark). The sentence asks a question.

- **21 (`q21`)**: D. children (1 mark). Children is the irregular plural of child.

- **22 (`q22`)**: C. went (1 mark). Yesterday signals the past tense, so use went.

- **23 (`q23`)**: A. are (1 mark). The plural subject books agrees with are.

- **24 (`q24`)**: D. happy (1 mark). Glad and happy both describe feeling pleased.

- **25 (`q25`)**: A. full (1 mark). Full means containing as much as it can hold.

- **26 (`q26`)**: A. I packed a pen, a book and a ruler. (1 mark). The comma separates the first and second items in the list without splitting a phrase.

- **27 (`q27`)**: D. because (1 mark). Because is spelled b-e-c-a-u-s-e.

- **28 (`q28`)**: B. The dog slept in the shade. (1 mark). It has a subject and a complete action and can stand on its own.

- **29 (`q29`)**: B. slowly (1 mark). Slowly describes how she walked.

- **30 (`q30`)**: A. because (1 mark). Because introduces the reason the speaker wore boots.

## Grade 4 Numeracy Practice

- ID: `pep-2027-grade-4-numeracy`
- Format: Multiple Choice with four options and one automatically marked answer per item
- Settings: 30 items, 30 automatic marks, no manual marks, 45 minutes. Count and timing are provisional.
- Curriculum sampling: Number and operations, Fractions and measurement, Shapes and reasoning, Read a table.
- Status: Published for development review.

### Personal review checklist

- [ ] Verify the operative bulletin and compare this provisional curriculum sample with its blueprint.
- [ ] Check every prompt, worked answer and timed section.
- [ ] Complete the paper with the timer enabled and disabled and compare the results with the key.
- [ ] Approve publication and record your name and date.

### Key and worked explanations

- **1 (`q01`)**: C. 700 (1 mark). The 7 is in the hundreds place.

- **2 (`q02`)**: A. 3,086 (1 mark). Use 3 thousands, 0 hundreds, 8 tens and 6 ones.

- **3 (`q03`)**: B. 5,402 (1 mark). Among the numbers with 5 thousands, 5,402 has the most hundreds.

- **4 (`q04`)**: D. 600 (1 mark). 647 is below the halfway point of 650.

- **5 (`q05`)**: A. 424 (1 mark). 246 + 178 = 424.

- **6 (`q06`)**: A. 336 (1 mark). 503 minus 167 is 336.

- **7 (`q07`)**: B. 192 (1 mark). 8 times 20 plus 8 times 4 is 192.

- **8 (`q08`)**: D. 12 (1 mark). 6 times 12 equals 72.

- **9 (`q09`)**: B. 8 (1 mark). Eight bags use 40 limes, leaving three.

- **10 (`q10`)**: D. 7 (1 mark). Divide 63 by 9 to get 7.

- **11 (`q11`)**: A. 3/8 (1 mark). The numerator is the three pieces eaten and the denominator is all eight pieces.

- **12 (`q12`)**: C. 2/4 (1 mark). Two of four equal parts make one half.

- **13 (`q13`)**: D. 5 (1 mark). A quarter means dividing into four equal groups.

- **14 (`q14`)**: A. 6/10 (1 mark). The digit 6 is in the tenths place.

- **15 (`q15`)**: C. 235 (1 mark). Two metres is 200 centimetres, plus another 35.

- **16 (`q16`)**: D. kilograms (1 mark). Kilograms measure mass; the other units measure capacity, length and time.

- **17 (`q17`)**: B. 1 litre (1 mark). One litre is 1,000 millilitres, more than the other amounts.

- **18 (`q18`)**: B. 40 minutes (1 mark). There are 35 minutes to nine o’clock and another five minutes.

- **19 (`q19`)**: D. J$195 (1 mark). The items cost J$305. Subtract that amount from J$500.

- **20 (`q20`)**: C. 22 m (1 mark). Add the four sides: 7 + 4 + 7 + 4 = 22.

- **21 (`q21`)**: C. cube (1 mark). All six faces of a cube are squares.

- **22 (`q22`)**: B. right (1 mark). The corner measures 90 degrees, which is a right angle.

- **23 (`q23`)**: D. 2 (1 mark). It has a horizontal and vertical line of symmetry; the diagonals do not work.

- **24 (`q24`)**: C. triangle (1 mark). A triangle is a polygon with three sides.

- **25 (`q25`)**: C. 34 (1 mark). Each term increases by five.

- **26 (`q26`)**: A. Thursday (1 mark). Thursday’s nine books is the smallest count.

- **27 (`q27`)**: A. 9 (1 mark). Subtract Monday’s 12 from Friday’s 21.

- **28 (`q28`)**: B. 33 (1 mark). Add Tuesday’s 18 and Wednesday’s 15.

- **29 (`q29`)**: B. Monday and Thursday (1 mark). 12 plus 9 equals Friday’s 21.

- **30 (`q30`)**: A. 3 (1 mark). Tuesday, Wednesday and Friday qualify. Exactly 15 also counts.

## Grade 6 Language Arts CBT Practice

- ID: `pep-2027-grade-6-language-arts`
- Format: Curriculum-Based Test with four options and one automatically marked answer per item
- Settings: 60 items, 60 automatic marks, no manual marks, 110 minutes. Count and timing are provisional.
- Curriculum sampling: Narrative reading, Informational reading, Comparing and interpreting notices, Reading a timetable and its notes, Grammar, vocabulary and writing choices.
- Status: Published for development review.

### Personal review checklist

- [ ] Verify the operative bulletin and compare this provisional curriculum sample with its blueprint.
- [ ] Check every prompt, worked answer and timed section.
- [ ] Complete the paper with the timer enabled and disabled and compare the results with the key.
- [ ] Approve publication and record your name and date.

### Key and worked explanations

- **1 (`q01`)**: C. The recording lacked the sounds of a busy market. (1 mark). The voices were clear, but the setting felt empty without background sound.

- **2 (`q02`)**: C. They could not record at the market that week. (1 mark). The group needed a substitute for the sounds it could not record on location.

- **3 (`q03`)**: A. A tin with beans. (1 mark). Keisha shook beans in a tin to make a sound similar to coins.

- **4 (`q04`)**: C. Made the speech difficult to hear. (1 mark). The loud background sound covered the first spoken line.

- **5 (`q05`)**: B. He moved it away and stopped shaking it during speech. (1 mark). The second paragraph describes both changes.

- **6 (`q06`)**: B. She recorded their comments for a later test. (1 mark). She wrote down the feedback and planned to try a softer sound.

- **7 (`q07`)**: A. She is willing to improve her work. (1 mark). Taking notes and planning another test show openness to improvement.

- **8 (`q08`)**: B. Sounds must be chosen and timed to support a story. (1 mark). The group learns to place and balance sound effects so they help rather than obscure the story.

- **9 (`q09`)**: D. Mr Rowe suggested using ordinary objects. (1 mark). The suggestion is at the end of paragraph one, before the experiments in paragraph two.

- **10 (`q10`)**: D. Making a Market Come Alive on Radio (1 mark). The story centres on using sound to create a believable market setting on radio.

- **11 (`q11`)**: D. Water dripping from the roof could change the reading. (1 mark). Roof runoff could enter the gauge in addition to rain falling directly into it.

- **12 (`q12`)**: B. Emptying the container after measuring. (1 mark). Emptying it resets the starting water level.

- **13 (`q13`)**: B. Height of water in millimetres. (1 mark). The ruler and notes track the height of water.

- **14 (`q14`)**: A. To give an example of how placement can affect results. (1 mark). The second container received extra splashes, demonstrating the effect of location.

- **15 (`q15`)**: A. The records apply to the four weeks measured. (1 mark). The passage explicitly limits conclusions to the recorded weeks.

- **16 (`q16`)**: A. Likely to give an untrustworthy measurement. (1 mark). An unreliable gauge produces a reading that does not accurately represent direct rainfall.

- **17 (`q17`)**: D. Cautious (1 mark). The teacher warns the class against drawing a wider conclusion than the evidence allows.

- **18 (`q18`)**: D. Water from the roof can make a gauge beside it read high. (1 mark). The extra splashing explains the unusually high reading beside the roof.

- **19 (`q19`)**: B. Method, observation, then interpretation. (1 mark). The paragraphs describe the setup, a recorded observation and what conclusions are justified.

- **20 (`q20`)**: A. To explain how careful measuring supports a fair record. (1 mark). The passage uses the class project to explain consistent methods and sound interpretation.

- **21 (`q21`)**: D. They may enter from 10 a.m. (1 mark). The draft lacks a visitor entry time; the revision gives 10 a.m.

- **22 (`q22`)**: D. Pupil presenters (1 mark). Only pupil presenters are told to arrive at that time.

- **23 (`q23`)**: C. It assumes readers already know the place. (1 mark). One reader did not know where the council normally met.

- **24 (`q24`)**: D. The main gate was under repair. (1 mark). The revised announcement explains why a different gate should be used.

- **25 (`q25`)**: D. It asked two pupils unfamiliar with the plans to read the draft. (1 mark). Testing with readers outside the group revealed missing information.

- **26 (`q26`)**: B. Updated (1 mark). The revision changed the original notice to make it clearer.

- **27 (`q27`)**: C. It did not specify a group or clock time. (1 mark). A reader thought it meant visitors, while the intended early time was for presenters.

- **28 (`q28`)**: A. Visitors: enter the school hall from 10 a.m. (1 mark). The first line gives the correct time, location and audience.

- **29 (`q29`)**: A. An exhibition would take place. (1 mark). Both announcements refer to an exhibition; the specific details appear only in the revision.

- **30 (`q30`)**: A. Include the information readers need to act. (1 mark). The revised notice stays short while providing directions, times and intended audiences.

- **31 (`q31`)**: C. Library (1 mark). The Library row says to collect the trail leaflet.

- **32 (`q32`)**: B. 9:50 a.m. (1 mark). The shuttle reaches the craft yard at 9:45 a.m.; add five minutes.

- **33 (`q33`)**: C. Passengers enter by group. (1 mark). The Museum row gives the note “Entry by group”.

- **34 (`q34`)**: B. 2:05 p.m. (1 mark). The afternoon shuttle reaches the last stop, Town square, at 2:05 p.m.

- **35 (`q35`)**: B. The workshop fee. (1 mark). The table says nothing about the cost.

- **36 (`q36`)**: B. The bag of rulers is beside the door. (1 mark). The head of the subject is the singular noun bag.

- **37 (`q37`)**: D. was (1 mark). In this formal sentence, neither of the two takes a singular verb.

- **38 (`q38`)**: B. me (1 mark). After the preposition to, use the object pronoun me.

- **39 (`q39`)**: C. who (1 mark). Who is the subject of painted and refers to people.

- **40 (`q40`)**: A. The window was repaired by the caretaker. (1 mark). The subject window receives the action in the passive sentence.

- **41 (`q41`)**: A. Although it was late, the club finished its work. (1 mark). The dependent clause beginning with although is joined to an independent clause.

- **42 (`q42`)**: D. but (1 mark). But contrasts the difficulty with the successful result.

- **43 (`q43`)**: C. Mina opened the box and counted the beads. (1 mark). Opened and counted are both past-tense verbs.

- **44 (`q44`)**: D. This route is shorter than the road through town. (1 mark). Shorter is the comparative form used with than.

- **45 (`q45`)**: B. The pupils’ notebooks were on a shelf. (1 mark). For a regular plural ending in s, put the possessive apostrophe after the s.

- **46 (`q46`)**: D. “Put the tray here,” said Alia. (1 mark). Use paired quotation marks and place the comma inside before the reporting clause.

- **47 (`q47`)**: C. Bring these items: a bowl, a spoon and a cloth. (1 mark). The colon follows a complete clause and introduces the list.

- **48 (`q48`)**: A. When Lina arrived, she called Ava. (1 mark). Naming Lina in the arrival clause makes the intended meaning clear.

- **49 (`q49`)**: A. rewrite (1 mark). The prefix re- means again.

- **50 (`q50`)**: C. without (1 mark). Careless means without enough care.

- **51 (`q51`)**: A. The singers brought their music. (1 mark). Their shows possession of the music.

- **52 (`q52`)**: B. calm (1 mark). Calm is the adjective describing the state of the sea.

- **53 (`q53`)**: D. Booked it for later use. (1 mark). Reserving a seat keeps it available for a particular person.

- **54 (`q54`)**: C. necessary (1 mark). Necessary has one c and two s letters.

- **55 (`q55`)**: B. May our class use the hall on Thursday? (1 mark). The polite question is clear and appropriate for the audience.

- **56 (`q56`)**: C. The blue display is the most attractive. (1 mark). Most attractive is a personal judgement rather than a checkable fact.

- **57 (`q57`)**: C. Our school can reduce plastic waste in several ways. (1 mark). The first sentence gives a clear controlling idea for the whole paragraph.

- **58 (`q58`)**: A. As a result (1 mark). As a result introduces a consequence.

- **59 (`q59`)**: D. We returned to the hall. (1 mark). Returned already means went back, so back is unnecessary.

- **60 (`q60`)**: C. submit (1 mark). The present simple expresses a regular habit.

## Grade 6 Mathematics CBT Practice

- ID: `pep-2027-grade-6-mathematics`
- Format: Curriculum-Based Test with four options and one automatically marked answer per item
- Settings: 60 items, 60 automatic marks, no manual marks, 110 minutes. Count and timing are provisional.
- Curriculum sampling: Number sense and operations, Fractions, ratio and percentage, Measurement and geometry, Data and applied numeracy, Representing and using data.
- Status: Published for development review.

### Personal review checklist

- [ ] Verify the operative bulletin and compare this provisional curriculum sample with its blueprint.
- [ ] Check every prompt, worked answer and timed section.
- [ ] Complete the paper with the timer enabled and disabled and compare the results with the key.
- [ ] Approve publication and record your name and date.

### Key and worked explanations

- **1 (`q01`)**: C. 500,000 + 6,000 + 90 + 3 (1 mark). There are 5 hundred-thousands, 6 thousands, 9 tens and 3 ones.

- **2 (`q02`)**: D. 0.08 (1 mark). The 8 is two places to the right of the decimal point.

- **3 (`q03`)**: A. 0.407 (1 mark). Write all to three places. Of 0.407, 0.470, 0.740 and 0.704, 0.407 is least.

- **4 (`q04`)**: D. 29,000 (1 mark). The hundreds digit is 6, so round the thousands up.

- **5 (`q05`)**: C. 64 (1 mark). The exponent directs you to multiply 4 by itself three times.

- **6 (`q06`)**: D. 17 (1 mark). Multiply first: 3 × 4 = 12, then add 5.

- **7 (`q07`)**: B. 23.45 (1 mark). Align decimal points: 18.65 + 4.80 = 23.45.

- **8 (`q08`)**: B. 12.32 (1 mark). 20.00 minus 7.68 gives 12.32.

- **9 (`q09`)**: C. 1,008 (1 mark). 36 × (30 − 2) = 1,080 − 72 = 1,008.

- **10 (`q10`)**: A. 203 (1 mark). 12 × 200 = 2,400 and the remaining 36 makes another three per school.

- **11 (`q11`)**: C. 11, 13, 15, 17 (1 mark). 11, 13, 15 and 17 meet both limits and are all odd.

- **12 (`q12`)**: C. 48 (1 mark). 48 equals 6 × 8 and also 8 × 6.

- **13 (`q13`)**: A. 6 (1 mark). The shared factors are 1, 2, 3 and 6, with 6 the greatest.

- **14 (`q14`)**: B. 29 (1 mark). 29 is divisible only by 1 and 29. The others are multiples of 3.

- **15 (`q15`)**: B. 55 (1 mark). Subtract both amounts: 96 − 23 − 18 = 55.

- **16 (`q16`)**: A. 11/12 (1 mark). Use twelfths: 8/12 + 3/12 = 11/12.

- **17 (`q17`)**: D. 5/8 (1 mark). One quarter is two eighths, leaving five eighths.

- **18 (`q18`)**: C. 2/3 (1 mark). 2/3 = 10/15, greater than 3/5 = 9/15. The other options are less than 3/5.

- **19 (`q19`)**: C. 27 (1 mark). One quarter of 36 is 9, and three quarters is 27.

- **20 (`q20`)**: D. 3/10 (1 mark). Multiply to get 6/20, then divide the numerator and denominator by two.

- **21 (`q21`)**: D. 6 (1 mark). Each litre fills two bottles, so three litres fills six.

- **22 (`q22`)**: C. 0.375 (1 mark). Dividing 3 by 8 gives 0.375.

- **23 (`q23`)**: B. 7/20 (1 mark). 35% is 35/100. Divide both parts by 5.

- **24 (`q24`)**: A. J$120 (1 mark). 10% is J$80 and 5% is J$40. Together they make J$120.

- **25 (`q25`)**: D. J$900 (1 mark). A quarter of J$1,200 is J$300. Subtract it from the original price.

- **26 (`q26`)**: B. 15 (1 mark). There are five equal parts of five counters. Blue takes three parts.

- **27 (`q27`)**: C. 3:4 (1 mark). Divide both terms by their common factor of six.

- **28 (`q28`)**: C. 5 (1 mark). It uses one cup per four buns. Twenty buns need five cups.

- **29 (`q29`)**: A. 55% (1 mark). 0.45 is 45%. Subtract 45% from 100%.

- **30 (`q30`)**: B. 10 (1 mark). Two thirds is 20 pupils, so ten did not hand it in.

- **31 (`q31`)**: A. 26 m (1 mark). Multiply 6.5 by the 4 metres represented by each centimetre.

- **32 (`q32`)**: D. 8 cm (1 mark). Divide the real length by 3 to find the length in centimetres.

- **33 (`q33`)**: B. 6 m (1 mark). Half the perimeter is 17 m. Removing the length leaves 6 m.

- **34 (`q34`)**: B. 96 m² (1 mark). Multiply the two perpendicular dimensions, 12 and 8.

- **35 (`q35`)**: C. 64 m² (1 mark). The original area is 70 m². Remove 6 m².

- **36 (`q36`)**: D. 120 cm³ (1 mark). Multiply length, width and height: 8 × 5 × 3.

- **37 (`q37`)**: B. 6 cm (1 mark). Volume divided by base area equals height. 144 ÷ 24 = 6.

- **38 (`q38`)**: B. 96 cm² (1 mark). Each square face covers 16 cm². Multiply by six.

- **39 (`q39`)**: C. 375 cm (1 mark). Multiply metres by 100.

- **40 (`q40`)**: B. 155 (1 mark). Two hours is 120 minutes, plus 35.

- **41 (`q41`)**: A. 16:10 (1 mark). Adding 75 minutes reaches 16:00. Add ten more.

- **42 (`q42`)**: A. square (1 mark). Only the square has both properties as part of its definition.

- **43 (`q43`)**: A. triangular prism (1 mark). A triangular prism has two triangular ends joined by three rectangles.

- **44 (`q44`)**: B. 12 (1 mark). There are four edges on top, four below and four joining them.

- **45 (`q45`)**: A. It stays 36 cm². (1 mark). A turn changes orientation without changing side lengths.

- **46 (`q46`)**: B. 42 (1 mark). Add the two pak choi entries, 18 and 24.

- **47 (`q47`)**: C. Tomato and sweet pepper tied (1 mark). Tomato and sweet pepper each rose by 9 trays; pak choi rose by 6 and lettuce fell.

- **48 (`q48`)**: A. 78 (1 mark). 24 + 15 + 21 + 18 = 78.

- **49 (`q49`)**: B. Pak choi and lettuce (1 mark). Pak choi totals 42 and lettuce also totals 42. Tomato totals 33 and sweet pepper 27.

- **50 (`q50`)**: D. 3/22 (1 mark). Monday’s total was 66, so 9/66 simplifies to 3/22.

- **51 (`q51`)**: D. 52 (1 mark). The stem gives the tens digit and the leaf the ones digit.

- **52 (`q52`)**: D. 4 (1 mark). Each leaf is an observation, including repeated leaves.

- **53 (`q53`)**: D. 3/10 (1 mark). There are 20 pupils. The walking share is 6/20 = 3/10.

- **54 (`q54`)**: A. 30 (1 mark). A frequency table totals all the category counts. 6 + 13 + 11 = 30.

- **55 (`q55`)**: A. 2 (1 mark). Adding two makes seven adventure books out of fourteen.

- **56 (`q56`)**: D. 5 (1 mark). Four buses seat 56 and leave five people; five buses are enough.

- **57 (`q57`)**: C. 56.25 L (1 mark). 60 − 12.5 = 47.5, then 47.5 + 8.75 = 56.25.

- **58 (`q58`)**: D. 275 cm (1 mark). Convert 1.8 m to 180 cm before adding 95 cm.

- **59 (`q59`)**: C. 12 (1 mark). There are 48 pens. The 25% that remains is one quarter of 48.

- **60 (`q60`)**: A. 150 (1 mark). Round 29.8 to 30 and 4.9 to 5, then multiply to estimate 150.
