# Curriculum mapping and evidence

## Source register

Checked 15 December 2026. The [NSC index](https://moey.gov.jm/curriculum/) and [Grades 4–6 catalogue](https://moey.gov.jm/curriculum-grades/primary-level/grade-4-6/) are Ministry web directories. Downloads are private under tests/reference_curriculum, organised by upload year and grade. C references the applicable Exploratory Core guide. A references the essential objectives analysis. PDF numbers count the cover as page 1. Grade 6 references count all w:p elements from 1 in word/document.xml, including empty and table paragraphs.

|Document and issuer|Edition or date|Scope and relevant locations|Verification|
|---|---|---|---|
|[Grade 4 Exploratory Core](https://moey.gov.jm/wp-content/uploads/2020/08/NSC-Grade-4-Exploratory-Core-Jan-2020.pdf), Ministry of Education, Youth and Information|Jan 2020 file|General Language Arts pp. 16–42 and Mathematics pp. 237–289|Downloaded and inspected|
|[Grade 5 Exploratory Core](https://moey.gov.jm/wp-content/uploads/2020/08/Grade-5-Exploratory-Core.pdf), same Ministry|2018|General Language Arts pp. 25–49 and Mathematics pp. 131–184|Downloaded and inspected|
|[Grade 6 Teachers’ Guide](https://moey.gov.jm/wp-content/uploads/2020/08/NSC-GRADE-SIX-WORD-FINAL.docx), same Ministry|2018|General Language Arts paragraphs 269–463 and Mathematics 7793–9609|Downloaded and inspected as DOCX|
|[Curriculum Analysis, Essential Objectives and Content Focus](https://educate.gov.jm/wp-content/uploads/2021/10/2nd-Edition_-Curriculum-Analysis-Essential-Objectives-Grades-4-6-_-Sept-2021.pdf), same Ministry|Second edition, Sept 2021|General Mathematics 4/5/6 pp. 17–19, 20–28, 29–33 and Language Arts pp. 34–39, 40–46, 47–55|Downloaded and inspected|
|[Bulletin 04/2026](https://pep.moey.gov.jm/wp-content/uploads/2026/01/PRIORITY-BULLETIN-04-2026-UPDATES-TO-ADMINSTRATION-OF-NATIONAL-EXAMINATIONS-FOR-2025-2026-2.pdf), Ministry of Education, Skills, Youth and Information|2025–26 academic year|National examinations, pp. 1–6|Downloaded, historical only|
|[Changes to the Primary Exit Profile](https://jis.gov.jm/information/get-the-facts/changes-to-the-primary-exit-profile/), JIS|14 May 2026|PEP components including Ability, HTML|Direct HTML checked after reader error|
|[Post-Cabinet briefing](https://opm.gov.jm/post-cabinet-press-briefing-report-wednesday-january-14-2026/), Office of the Prime Minister|14 Jan 2026|Examination adjustments, HTML|Historical context|
|[Adjusted PEP exams](https://jamaica-gleaner.com/article/news/20261104/moe-continues-adjusted-pep-exams-2027-due-ongoing-melissa-recovery), Jamaica Gleaner|4 Nov 2026|Grade 6 adjustments, HTML|Secondary reporting only|

## Scope and review protocol

No verified copy of Bulletin 149/2026, official 2027 blueprint, revised 2026/27 objectives or coverage list was located. Searches did not establish current official Grade 4 Literacy or Numeracy frameworks, Grade 5 Performance Task frameworks, Grade 6 CBT frameworks or detailed Ability specifications. The 2026 component changes and reporting of their continuation cannot establish individual objectives. All 2027 coverage entries remain unverified. Unknown terms, units and exclusions are null. Preserve provisional specifications. Ability has a separate reasoning subject awaiting a framework.

The crosswalk in app/data/nsc.py uses stable paper, question and field IDs. Grade 4 Literacy draws from Language Arts and Numeracy from Mathematics. The local skill labels and objective IDs are editorial. Source-backed means the indicated skill was matched to curriculum evidence, without Ministry endorsement. A match may use a review skill or benchmark. In particular, check Grade 6 decimal and fraction work at C8985 and rounding at C7895 for prerequisite versus focal status. Grade 4 C18 uses a different comprehension heading from A37. The latter supplies the common strand name. Grade 4 rounding needs confirmation even though Grade 5 A23 includes rounding. Do not equate Grade 4 tables with the graph objective on A19. Grade 5 station constraints and budget planning require a teacher to resolve cross-strand reasoning.

Each field contributes once to a primary topic or the unclassified balance. Supporting tags carry no marks. Written rubrics remain whole where the marker awards no independent component scores. For example the essay is primarily explanatory writing with evidence as a supporting skill. Have a teacher check the prompt and answer against each cited objective, verify cognitive demand and term, resolve pending candidates, then separately check annual specifications before enabling coverage. The catalogue below is selective. Absent strands and topics refer to this crosswalk only.

## Strand key

Mathematics uses n Number, m Measurement, g Geometry, a Algebra and s Statistics and Probability. Language Arts uses l Listening and Speaking, f Fluency and Recognition, r Reading for Meaning and Enjoyment, i Reading for Information, h Language Structure and w Communication.

## Local objectives

|Topic ID|Display label|Objective ID and paraphrase|Source|Term / unit|
|---|---|---|---|---|
|4.n.place|Place value|4.n.place.1 Read whole numbers and identify digit values|A17|1 / 1|
|4.n.whole|Whole number calculations|4.n.whole.1 Compute with whole numbers in everyday situations|C239|1 / 1|
|4.n.multiply|Multiplication|4.n.multiply.1 Multiply by a one or two digit number|A17|2 / 1|
|4.n.divide|Division|4.n.divide.1 Divide with or without a remainder|A17|3 / 1|
|4.n.fractions|Fractions|4.n.fractions.1 Apply fraction ideas and recognise equivalents|C244|1 / 1|
|4.n.rounding|Rounding|Pending|-|- / -|
|4.n.compare|Comparing numbers|Pending|-|- / -|
|4.n.decimal|Decimal equivalents|Pending|-|- / -|
|4.m.time|Elapsed time|4.m.time.1 Find the time between events|C251|- / -|
|4.m.mass|Mass|4.m.mass.1 Estimate mass in grams or kilograms|A17|1 / 2|
|4.m.capacity|Capacity|4.m.capacity.1 Convert litres and millilitres|A18|- / -|
|4.m.length|Length conversion|Pending|-|- / -|
|4.m.perimeter|Perimeter|4.m.perimeter.1 Compute polygon perimeters|A18|2 / 2|
|4.g.solid|Solid shapes|4.g.solid.1 Identify cube and cuboid properties|A19|3 / 2|
|4.g.angles|Angles|4.g.angles.1 Recognise right angles|A18|1 / 3|
|4.g.symmetry|Symmetry|4.g.symmetry.1 Find lines of symmetry|A18|2 / 3|
|4.g.polygons|Polygons|4.g.polygons.1 Identify triangles and quadrilaterals|A18|2 / 3|
|4.a.patterns|Number patterns|4.a.patterns.1 Predict a numerical pattern|A19|2 / 4|
|4.s.table|Reading tables|Pending|-|- / -|
|4.s.graphs|Graphs|4.s.graphs.1 Interpret graphical displays|A19|2 / 5|
|4.r.details|Finding details|4.r.details.1 Relate text questions to answers|A37|2 / 2|
|4.r.cause|Cause and effect|4.r.cause.1 Explain cause and effect in texts|A37|2 / 2|
|4.r.infer|Making inferences|4.r.infer.1 Use text clues to infer meaning|A37|1 / 1|
|4.r.context|Words in context|4.r.context.1 Clarify meaning through context|A37|2 / 1|
|4.r.purpose|Author’s purpose|4.r.purpose.1 Recognise why a text was written|A37|3 / 1|
|4.h.punctuation|Capitals and punctuation|4.h.punctuation.1 Apply capitalisation and punctuation|A37|1 / 1|
|4.h.plural|Irregular plurals|Pending|-|- / -|
|4.h.tense|Verb tenses|4.h.tense.1 Use past and present tenses|A38|2 / 2|
|4.h.agreement|Subject and verb|4.h.agreement.1 Apply subject and verb agreement|C25|- / -|
|4.f.related|Synonyms and antonyms|4.f.related.1 Explore similar and opposite meanings|C42|- / -|
|4.f.spelling|Spelling|4.f.spelling.1 Apply common spelling rules|C17|- / -|
|4.h.sentences|Complete sentences|Pending|-|- / -|
|4.h.adverbs|Adverbs|4.h.adverbs.1 Recognise adverbs of manner|A38|1 / 2|
|4.h.links|Joining words|4.h.links.1 Use conjunctions in sentences|C20|- / -|
|5.i.data|Charts and tables|5.i.data.1 Extract information from visual sources|A46|- / -|
|5.r.details|Finding evidence|5.r.details.1 Use literal and implied information from texts|A43|2 / 2|
|5.r.infer|Making inferences|5.r.infer.1 Draw conclusions from text ideas|A42|- / -|
|5.r.organisation|Text structure|5.r.organisation.1 Compare text organisation|A43|3 / 1|
|5.w.essay|Expository writing|5.w.essay.1 Compose explanatory pieces|A44|1 / 1|
|5.s.graph|Reading graphs|5.s.graph.1 Interpret bar graph data|A28|1 / 5|
|5.n.problems|Number problems|5.n.problems.1 Solve word problems with one or two basic operations|A23|3 / 1|
|5.m.area|Area|5.m.area.1 Calculate rectangular area|A25|- / -|
|5.m.constraints|Comparing measurements|Pending|-|- / -|
|5.s.constraints|Checking conditions|Pending|-|- / -|
|5.n.budget|Budget planning|Pending|-|- / -|
|6.n.place|Place value|6.n.place.1 Represent numbers in expanded form|C8262|- / -|
|6.n.decimalplace|Decimal place value|Pending|-|- / -|
|6.n.decimals|Comparing decimals|6.n.decimals.1 Order decimal fractions|C8985|- / -|
|6.n.rounding|Rounding|6.n.rounding.1 Approximate to the nearest thousand|C7895|- / -|
|6.n.powers|Powers|6.n.powers.1 Interpret exponential notation|A30|1 / 1|
|6.n.operations|Whole number calculations|6.n.operations.1 Compute using the four basic operations|A30|2 / 1|
|6.n.decimalops|Decimal calculations|6.n.decimalops.1 Compute with decimals|A30|2 / 1|
|6.n.sets|Sets|6.n.sets.1 Identify members of finite sets|A30|1 / 1|
|6.n.factors|Factors and multiples|6.n.factors.1 Distinguish factors and multiples|C8891-8976|- / -|
|6.n.prime|Prime numbers|6.n.prime.1 Distinguish prime and composite numbers|C8891-8976|- / -|
|6.n.fractions|Fraction calculations|6.n.fractions.1 Calculate using common fractions|A30|2 / 1|
|6.n.compare|Comparing fractions|6.n.compare.1 Compare fractions in different forms|C8985|- / -|
|6.n.convert|Fraction and decimal equivalents|Pending|-|- / -|
|6.n.percent|Percentages|6.n.percent.1 Convert and calculate percentages|A30|2 / 1|
|6.n.ratio|Ratios|6.n.ratio.1 Use equivalent ratios in problems|A30|2 / 1|
|6.m.scale|Scale drawings|6.m.scale.1 Relate scale lengths to real distances|A31|1 / 2|
|6.m.perimeter|Perimeter|6.m.perimeter.1 Find missing sides from perimeter|A31|1 / 2|
|6.m.area|Area|6.m.area.1 Calculate rectangular and combined areas|A31|2 / 2|
|6.m.volume|Volume|6.m.volume.1 Use the rectangular prism volume formula|A31|2 / 2|
|6.m.surface|Surface area|6.m.surface.1 Calculate surface area of solids|C9535|- / -|
|6.m.length|Length conversion|Pending|-|- / -|
|6.m.units|Time conversion|Pending|-|- / -|
|6.m.clock|Time|6.m.clock.1 Solve problems using 24-hour time|A31|1 / 2|
|6.g.plane|Plane shapes|Pending|-|- / -|
|6.g.solids|Solid shapes|6.g.solids.1 Classify solids by faces and edges|A32|1 / 3|
|6.g.turn|Rotation|Pending|-|- / -|
|6.s.trends|Comparing data|6.s.trends.1 Identify trends in data|A33|1 / 4|
|6.s.stem|Stem and leaf plots|6.s.stem.1 Understand stem and leaf representation|A33|1 / 4|
|6.s.tally|Frequency totals|Pending|-|- / -|
|6.n.estimate|Estimation|6.n.estimate.1 Approximate numerical results|C7895|- / -|
|6.i.scan|Finding details|6.i.scan.1 Scan for specific information|A54|1 / 2|
|6.r.infer|Making inferences|6.r.infer.1 Deduce implied information using evidence|A50|3 / 1|
|6.r.main|Main ideas|6.r.main.1 Identify important points|A50|1 / 2|
|6.r.attitude|Feelings and attitudes|6.r.attitude.1 Interpret attitudes in prose|A50|2 / 1|
|6.r.fact|Facts and opinions|6.r.fact.1 Distinguish facts from opinions|A50|2 / 2|
|6.r.structure|Text organisation|Pending|-|- / -|
|6.r.purpose|Author’s purpose|Pending|-|- / -|
|6.f.context|Words in context|6.f.context.1 Determine meaning from context|A49|1 / 2|
|6.h.agreement|Subject and verb|6.h.agreement.1 Apply subject and verb agreement|A51|1 / 1|
|6.h.relative|Relative pronouns|6.h.relative.1 Apply relative pronoun rules|A51|1 / 1|
|6.h.pronoun|Pronoun choice|Pending|-|- / -|
|6.h.voice|Passive voice|Pending|-|- / -|
|6.h.clauses|Clauses|6.h.clauses.1 Combine main and subordinate clauses|A51|1 / 1|
|6.h.links|Connecting ideas|6.h.links.1 Show relationships with connectives|A51|1 / 2|
|6.h.tense|Verb tenses|6.h.tense.1 Use consistent verb tenses|A52|3 / 1|
|6.h.adjective|Comparisons|Pending|-|- / -|
|6.h.possessive|Possessives|Pending|-|- / -|
|6.h.punctuation|Punctuation|6.h.punctuation.1 Use speech marks and colons|C463|- / -|
|6.f.affixes|Prefixes and suffixes|6.f.affixes.1 Change word meanings using affixes|A49|1 / 1|
|6.f.spelling|Spelling|6.f.spelling.1 Apply spelling techniques|A49|2 / 1|
|6.w.audience|Writing for readers|Pending|-|- / -|
|6.w.paragraph|Paragraphs|6.w.paragraph.1 Organise paragraphs around a topic sentence|A53|- / -|
|6.w.revision|Editing for clarity|Pending|-|- / -|

## Books Without the Wait

Supported topics include 5.i.data, 5.r.details, 5.r.infer, 5.r.organisation, 5.w.essay.

Absent supported topics - none. Absent or unconfirmed strands - Listening and Speaking, Fluency and Recognition, Language Structure.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1 rank.problem|1|Which difficulty had the second lowest share in Source 1? Difficulty|5.i.data|A46||
|2 shared.action|1|What one action does Source 2 recommend in both the classroom and the library? Shared action|5.i.data|A46||
|3 source.source|1|Which source shows that people at home can help improve borrowing? Source|5.i.data|A46||
|4 inference.answer|1|Which conclusion is best supported by Source 2? Conclusion|5.r.infer|A42||
|5 organisation.answer|1|How do both sources organise the information so readers can compare it? Organisation|5.r.organisation|A43||
|6 evidence.survey|1|The library should make checking out books faster. Give one detail from each source to support this recommendation. Source 1 evidence|5.r.details|A43||
|6 evidence.table|1|The library should make checking out books faster. Give one detail from each source to support this recommendation. Source 2 evidence|5.r.details|A43||
|7 essay.essay|8|Write an essay explaining three different ways the school could make it easier to borrow books. Give evidence from at least one source in your own words. Include an introduction and a conclusion. Your essay|5.w.essay|A44|5.r.details|

## Reading Garden Station

Supported topics include 5.m.area, 5.n.problems, 5.s.graph.

Absent supported topics - none. Absent or unconfirmed strands - Geometry, Algebra.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1A counts.almond|1|Complete the table using the bar graph. Almond count|5.s.graph|A28||
|1A counts.cedar|1|Complete the table using the bar graph. Cedar count|5.s.graph|A28||
|1B total.people|1|Find the total count recorded across the three stations. Show your working. Total people counted|5.n.problems|A23||
|1B total.working|1|Find the total count recorded across the three stations. Show your working. Show your working|5.n.problems|A23||
|1C highest.station|1|Where did volunteers record the highest count? Station|5.s.graph|A28||
|2A criteria.almond-distance|1|For each cell, select Yes if the station meets the condition or No if it does not. Almond: distance|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.almond-time|1|For each cell, select Yes if the station meets the condition or No if it does not. Almond: time|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.almond-count|1|For each cell, select Yes if the station meets the condition or No if it does not. Almond: count|5.s.constraints|No confirmed grade-specific objective for Checking conditions||
|2A criteria.bamboo-distance|1|For each cell, select Yes if the station meets the condition or No if it does not. Bamboo: distance|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.bamboo-time|1|For each cell, select Yes if the station meets the condition or No if it does not. Bamboo: time|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.bamboo-count|1|For each cell, select Yes if the station meets the condition or No if it does not. Bamboo: count|5.s.constraints|No confirmed grade-specific objective for Checking conditions||
|2A criteria.cedar-distance|1|For each cell, select Yes if the station meets the condition or No if it does not. Cedar: distance|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.cedar-time|1|For each cell, select Yes if the station meets the condition or No if it does not. Cedar: time|5.m.constraints|No confirmed grade-specific objective for Comparing measurements||
|2A criteria.cedar-count|1|For each cell, select Yes if the station meets the condition or No if it does not. Cedar: count|5.s.constraints|No confirmed grade-specific objective for Checking conditions||
|2B site.station|1|Choose the one station that meets all three conditions. Best station|5.s.constraints|No confirmed grade-specific objective for Checking conditions||
|2C reason.reason|2|Explain why your chosen station meets all three conditions. Your reason|5.s.constraints|No confirmed grade-specific objective for Checking conditions||
|3A area.area|1|Find the area of one panel. Show your working. Area of one panel (m²)|5.m.area|A25||
|3A area.working|1|Find the area of one panel. Show your working. Show your working|5.m.area|A25||
|3B packs.packs|1|Find how many packs will cover all five panels. Show your working. Whole packs needed|5.m.area|A25|5.n.problems|
|3B packs.working|1|Find how many packs will cover all five panels. Show your working. Show your working|5.m.area|A25||
|4A harbour.cost|1|Calculate what Harbour Supply would charge for all the packs you need. Show your working. Harbour Supply cost (J$)|5.n.problems|A23||
|4A harbour.working|1|Calculate what Harbour Supply would charge for all the packs you need. Show your working. Show your working|5.n.problems|A23||
|4B cedar.cost|1|Calculate what Cedar Store would charge for all the packs you need. Show your working. Cedar Store cost (J$)|5.n.problems|A23||
|4B cedar.working|1|Calculate what Cedar Store would charge for all the packs you need. Show your working. Show your working|5.n.problems|A23||
|4C cheaper.supplier|1|Name the cheaper supplier and give the cost difference. Cheaper supplier|5.n.problems|A23||
|4C cheaper.difference|1|Name the cheaper supplier and give the cost difference. Cost difference (J$)|5.n.problems|A23||
|5 budget.total|1|Calculate the original total and how far it is over budget. Reduce one quantity and explain how the revised plan meets the budget and the minimum quantities. Original total (J$)|5.n.budget|No confirmed grade-specific objective for Budget planning||
|5 budget.over|1|Calculate the original total and how far it is over budget. Reduce one quantity and explain how the revised plan meets the budget and the minimum quantities. Amount over budget (J$)|5.n.problems|A23||
|5 budget.plan|3|Calculate the original total and how far it is over budget. Reduce one quantity and explain how the revised plan meets the budget and the minimum quantities. Your revised plan|5.n.budget|No confirmed grade-specific objective for Budget planning||

## Grade 4 Literacy Practice

Supported topics include 4.f.related, 4.f.spelling, 4.h.adverbs, 4.h.agreement, 4.h.links, 4.h.punctuation, 4.h.tense, 4.r.cause, 4.r.context, 4.r.details, 4.r.infer, 4.r.purpose.

Absent supported topics - none. Absent or unconfirmed strands - Listening and Speaking, Reading for Information, Communication.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1 q01.answer|1|What problem did Jada notice first? Choose one answer|4.r.details|A37||
|2 q02.answer|1|Why did Jada ask the caretaker to walk with them? Choose one answer|4.r.cause|A37||
|3 q03.answer|1|Which event happened last? Choose one answer|4.r.details|A37||
|4 q04.answer|1|What does “route” mean in the story? Choose one answer|4.r.context|A37||
|5 q05.answer|1|What did the children change after the walk? Choose one answer|4.r.details|A37||
|6 q06.answer|1|What is a lesson of the story? Choose one answer|4.r.infer|A37||
|7 q07.answer|1|When does the swap begin? Choose one answer|4.r.details|A37||
|8 q08.answer|1|What should you do just after arriving with a book? Choose one answer|4.r.details|A37||
|9 q09.answer|1|What does the blue ticket let a pupil do? Choose one answer|4.r.details|A37||
|10 q10.answer|1|Why does the library keep spare books? Choose one answer|4.r.cause|A37||
|11 q11.answer|1|What is the main purpose of this notice? Choose one answer|4.r.purpose|A37||
|12 q12.answer|1|A pupil has no book to bring. By when should they tell Mrs Blake? Choose one answer|4.r.details|A37||
|13 q13.answer|1|Why did Rico put out a bowl? Choose one answer|4.r.cause|A37||
|14 q14.answer|1|What did Rico do even on a rainy day? Choose one answer|4.r.details|A37||
|15 q15.answer|1|What does “rinsed” mean here? Choose one answer|4.r.context|A37||
|16 q16.answer|1|Why did Rico point instead of calling out? Choose one answer|4.r.infer|A37||
|17 q17.answer|1|What happened after a week? Choose one answer|4.r.details|A37||
|18 q18.answer|1|Which word best describes Rico? Choose one answer|4.r.infer|A37||
|19 q19.answer|1|Choose the sentence with correct capital letters. Choose one answer|4.h.punctuation|A37||
|20 q20.answer|1|Which punctuation should end “Where is my ruler”? Choose one answer|4.h.punctuation|A37||
|21 q21.answer|1|Choose the correct plural of “child”. Choose one answer|4.h.plural|No confirmed grade-specific objective for Irregular plurals||
|22 q22.answer|1|Complete the sentence: Yesterday, Ana ___ to the market. Choose one answer|4.h.tense|A38||
|23 q23.answer|1|Complete the sentence: The books ___ on the shelf. Choose one answer|4.h.agreement|C25||
|24 q24.answer|1|Which word means nearly the same as “glad”? Choose one answer|4.f.related|C42||
|25 q25.answer|1|Which word means the opposite of “empty”? Choose one answer|4.f.related|C42||
|26 q26.answer|1|Which sentence uses a comma correctly? Choose one answer|4.h.punctuation|A37||
|27 q27.answer|1|Which word is spelled correctly? Choose one answer|4.f.spelling|C17||
|28 q28.answer|1|Which group of words is a complete sentence? Choose one answer|4.h.sentences|No confirmed grade-specific objective for Complete sentences||
|29 q29.answer|1|Which word tells how Lorna walked in “Lorna walked slowly”? Choose one answer|4.h.adverbs|A38||
|30 q30.answer|1|Which joining word shows a reason in “I wore boots ___ the path was muddy”? Choose one answer|4.h.links|C20||

## Grade 4 Numeracy Practice

Supported topics include 4.a.patterns, 4.g.angles, 4.g.polygons, 4.g.solid, 4.g.symmetry, 4.m.capacity, 4.m.mass, 4.m.perimeter, 4.m.time, 4.n.divide, 4.n.fractions, 4.n.multiply, 4.n.place, 4.n.whole.

Absent supported topics - 4.s.graphs. Absent or unconfirmed strands - Statistics and Probability.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1 q01.answer|1|What is the value of 7 in 4,726? Choose one answer|4.n.place|A17||
|2 q02.answer|1|Which number is three thousand and eighty-six? Choose one answer|4.n.place|A17||
|3 q03.answer|1|Which is greatest? Choose one answer|4.n.compare|No confirmed grade-specific objective for Comparing numbers||
|4 q04.answer|1|Round 647 to the nearest hundred. Choose one answer|4.n.rounding|No confirmed grade-specific objective for Rounding||
|5 q05.answer|1|A class collects 246 bottles on Monday and 178 on Tuesday. How many in all? Choose one answer|4.n.whole|C239||
|6 q06.answer|1|A shop had 503 bags. It sold 167. How many remain? Choose one answer|4.n.whole|C239||
|7 q07.answer|1|There are 8 cartons holding 24 eggs each. How many eggs are there? Choose one answer|4.n.multiply|A17||
|8 q08.answer|1|Seventy-two pencils are shared equally among six groups. How many per group? Choose one answer|4.n.divide|A17||
|9 q09.answer|1|How many full bags of 5 can be made from 43 limes? Choose one answer|4.n.divide|A17||
|10 q10.answer|1|Which number makes 9 × __ = 63 true? Choose one answer|4.n.multiply|A17||
|11 q11.answer|1|Eight equal pieces of fruit are on a tray. Three pieces are eaten. What fraction is eaten? Choose one answer|4.n.fractions|C244||
|12 q12.answer|1|Which fraction is equivalent to one half? Choose one answer|4.n.fractions|C244||
|13 q13.answer|1|What is one quarter of 20? Choose one answer|4.n.fractions|C244||
|14 q14.answer|1|Which is the same as 0.6? Choose one answer|4.n.decimal|No confirmed grade-specific objective for Decimal equivalents||
|15 q15.answer|1|A length is 2 m 35 cm. How many centimetres is that? Choose one answer|4.m.length|No confirmed grade-specific objective for Length conversion||
|16 q16.answer|1|Which unit is most suitable for the mass of a school bag? Choose one answer|4.m.mass|A17||
|17 q17.answer|1|Which container holds more? Choose one answer|4.m.capacity|A18||
|18 q18.answer|1|A bus leaves at 8:25 a.m. and arrives at 9:05 a.m. How long is the trip? Choose one answer|4.m.time|C251||
|19 q19.answer|1|Andre pays J$500 for items costing J$185 and J$120. What change should he get? Choose one answer|4.n.whole|C239||
|20 q20.answer|1|A rectangular mat is 7 m long and 4 m wide. What is its perimeter? Choose one answer|4.m.perimeter|A18||
|21 q21.answer|1|Which solid has six square faces? Choose one answer|4.g.solid|A19||
|22 q22.answer|1|What type of angle is at the corner of a square? Choose one answer|4.g.angles|A18||
|23 q23.answer|1|How many lines of symmetry does a rectangle that is not a square have? Choose one answer|4.g.symmetry|A18||
|24 q24.answer|1|Which shape has exactly three sides? Choose one answer|4.g.polygons|A18||
|25 q25.answer|1|What comes next in 14, 19, 24, 29, …? Choose one answer|4.a.patterns|A19||
|26 q26.answer|1|On which day were the fewest books borrowed? Choose one answer|4.s.table|No confirmed grade-specific objective for Reading tables||
|27 q27.answer|1|How many more books were borrowed on Friday than on Monday? Choose one answer|4.s.table|No confirmed grade-specific objective for Reading tables||
|28 q28.answer|1|How many books were borrowed on Tuesday and Wednesday together? Choose one answer|4.s.table|No confirmed grade-specific objective for Reading tables||
|29 q29.answer|1|Which two days together had the same count as Friday? Choose one answer|4.s.table|No confirmed grade-specific objective for Reading tables||
|30 q30.answer|1|How many days had at least 15 books borrowed? Choose one answer|4.s.table|No confirmed grade-specific objective for Reading tables||

## Grade 6 Mathematics CBT Practice

Supported topics include 6.g.solids, 6.m.area, 6.m.clock, 6.m.perimeter, 6.m.scale, 6.m.surface, 6.m.volume, 6.n.compare, 6.n.decimalops, 6.n.decimals, 6.n.estimate, 6.n.factors, 6.n.fractions, 6.n.operations, 6.n.percent, 6.n.place, 6.n.powers, 6.n.prime, 6.n.ratio, 6.n.rounding, 6.n.sets, 6.s.stem, 6.s.trends.

Absent supported topics - none. Absent or unconfirmed strands - Algebra.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1 q01.answer|1|Which is the expanded form of 506,093? Choose one answer|6.n.place|C8262||
|2 q02.answer|1|What is the value of 8 in 37.085? Choose one answer|6.n.decimalplace|No confirmed grade-specific objective for Decimal place value||
|3 q03.answer|1|Which decimal is smallest? Choose one answer|6.n.decimals|C8985||
|4 q04.answer|1|Round 28,649 to the nearest thousand. Choose one answer|6.n.rounding|C7895||
|5 q05.answer|1|What is 4³? Choose one answer|6.n.powers|A30||
|6 q06.answer|1|What is 5 + 3 × 4? Choose one answer|6.n.operations|A30||
|7 q07.answer|1|Find the sum of 18.65 and 4.8. Choose one answer|6.n.decimalops|A30||
|8 q08.answer|1|Subtract 7.68 from 20. Choose one answer|6.n.decimalops|A30||
|9 q09.answer|1|There are 36 trays with 28 rolls each. How many rolls? Choose one answer|6.n.operations|A30||
|10 q10.answer|1|A total of 2,436 seedlings is divided equally among 12 schools. How many per school? Choose one answer|6.n.operations|A30||
|11 q11.answer|1|A set contains the odd numbers greater than 10 and less than 18. Which list represents it? Choose one answer|6.n.sets|A30||
|12 q12.answer|1|Which number is a multiple of both 6 and 8? Choose one answer|6.n.factors|C8891-8976||
|13 q13.answer|1|What is the greatest common factor of 18 and 30? Choose one answer|6.n.factors|C8891-8976||
|14 q14.answer|1|Which is a prime number? Choose one answer|6.n.prime|C8891-8976||
|15 q15.answer|1|A box has 96 markers. You use 23 and give away 18. How many remain? Choose one answer|6.n.operations|A30||
|16 q16.answer|1|What is 2/3 + 1/4? Choose one answer|6.n.fractions|A30||
|17 q17.answer|1|What is 7/8 − 1/4? Choose one answer|6.n.fractions|A30||
|18 q18.answer|1|Which fraction is greater than 3/5? Choose one answer|6.n.compare|C8985||
|19 q19.answer|1|What is 3/4 of 36? Choose one answer|6.n.fractions|A30||
|20 q20.answer|1|What is 2/5 × 3/4 in simplest form? Choose one answer|6.n.fractions|A30||
|21 q21.answer|1|How many half-litre bottles can be filled from 3 litres? Choose one answer|6.n.fractions|A30||
|22 q22.answer|1|Which decimal is equal to 3/8? Choose one answer|6.n.convert|No confirmed grade-specific objective for Fraction and decimal equivalents||
|23 q23.answer|1|Write 35% as a fraction in simplest form. Choose one answer|6.n.percent|A30||
|24 q24.answer|1|Find 15% of J$800. Choose one answer|6.n.percent|A30||
|25 q25.answer|1|A J$1,200 item is reduced by 25%. What is the sale price? Choose one answer|6.n.percent|A30||
|26 q26.answer|1|The ratio of red to blue counters is 2:3. There are 25 counters. How many are blue? Choose one answer|6.n.ratio|A30||
|27 q27.answer|1|Simplify the ratio 18:24. Choose one answer|6.n.ratio|A30||
|28 q28.answer|1|A recipe uses 3 cups of flour for 12 buns. How many cups for 20 buns at the same rate? Choose one answer|6.n.ratio|A30||
|29 q29.answer|1|Zara read 0.45 of a book. What percentage remains? Choose one answer|6.n.percent|A30||
|30 q30.answer|1|Two thirds of a class of 30 handed in work. How many did not? Choose one answer|6.n.fractions|A30||
|31 q31.answer|1|On a scale drawing, 1 cm represents 4 m. What real length does 6.5 cm represent? Choose one answer|6.m.scale|A31||
|32 q32.answer|1|A 24 m wall is drawn using 1 cm for every 3 m. How long is the drawing? Choose one answer|6.m.scale|A31||
|33 q33.answer|1|A rectangle has perimeter 34 m and length 11 m. What is its width? Choose one answer|6.m.perimeter|A31||
|34 q34.answer|1|A plot is 12 m long and 8 m wide. What is its area? Choose one answer|6.m.area|A31||
|35 q35.answer|1|A 3 m by 2 m corner is removed from a 10 m by 7 m mat. What area remains? Choose one answer|6.m.area|A31||
|36 q36.answer|1|Find the volume of a box measuring 8 cm by 5 cm by 3 cm. Choose one answer|6.m.volume|A31||
|37 q37.answer|1|A cuboid has volume 144 cm³ and a base area of 24 cm². Find its height. Choose one answer|6.m.volume|A31||
|38 q38.answer|1|How much material covers all six faces of a cube with a 4 cm edge? Choose one answer|6.m.surface|C9535||
|39 q39.answer|1|Convert 3.75 metres to centimetres. Choose one answer|6.m.length|No confirmed grade-specific objective for Length conversion||
|40 q40.answer|1|A coach trip takes 2 hours and 35 minutes. How many minutes is that? Choose one answer|6.m.units|No confirmed grade-specific objective for Time conversion||
|41 q41.answer|1|Training begins at 14:45 and lasts 85 minutes. When does it end? Choose one answer|6.m.clock|A31||
|42 q42.answer|1|Which quadrilateral always has four equal sides and four right angles? Choose one answer|6.g.plane|No confirmed grade-specific objective for Plane shapes||
|43 q43.answer|1|Which solid has two triangular faces and three rectangular faces? Choose one answer|6.g.solids|A32||
|44 q44.answer|1|How many edges does a cube have? Choose one answer|6.g.solids|A32||
|45 q45.answer|1|A rectangle measuring 9 cm by 4 cm is turned a quarter turn. What happens to its area? Choose one answer|6.g.turn|No confirmed grade-specific objective for Rotation||
|46 q46.answer|1|What was the total for pak choi across both days? Choose one answer|6.n.operations|A30||
|47 q47.answer|1|Which crop or crops had the biggest increase from Monday to Tuesday? Choose one answer|6.s.trends|A33||
|48 q48.answer|1|How many trays were planted on Tuesday? Choose one answer|6.n.operations|A30||
|49 q49.answer|1|Which two crops had equal two-day totals? Choose one answer|6.n.operations|A30||
|50 q50.answer|1|What fraction of Monday’s total was sweet pepper? Choose one answer|6.n.fractions|A30||
|51 q51.answer|1|A stem-and-leaf display uses 4 : 7 to mean 47. What does 5 : 2 mean? Choose one answer|6.s.stem|A33||
|52 q52.answer|1|A stem-and-leaf display has the row 3 : 1 1 5 9. How many observations are in the thirties? Choose one answer|6.s.stem|A33||
|53 q53.answer|1|Ten pupils travel by bus, six walk and four come by car. What share walk? Choose one answer|6.n.fractions|A30||
|54 q54.answer|1|A tally record reads 6, 13 and 11 for three choices. What total should a correct frequency table have? Choose one answer|6.s.tally|No confirmed grade-specific objective for Frequency totals||
|55 q55.answer|1|A shelf has 12 books. Five are adventure stories. How many more adventure books must be added so that exactly half the books are adventure stories? Choose one answer|6.n.fractions|A30||
|56 q56.answer|1|One minibus seats 14 people. What is the least number needed for 61 people? Choose one answer|6.n.operations|A30||
|57 q57.answer|1|A water tank contains 60 L. It loses 12.5 L and then gains 8.75 L. How much does it contain? Choose one answer|6.n.decimalops|A30||
|58 q58.answer|1|Two ribbons measure 1.8 m and 95 cm. What is their combined length in centimetres? Choose one answer|6.m.length|No confirmed grade-specific objective for Length conversion||
|59 q59.answer|1|A shop buys 4 packs of 12 pens. It sells 75% of the pens. How many remain? Choose one answer|6.n.percent|A30|6.n.operations|
|60 q60.answer|1|Which is the best estimate of 29.8 × 4.9? Choose one answer|6.n.estimate|C7895||

## Grade 6 Language Arts CBT Practice

Supported topics include 6.f.affixes, 6.f.context, 6.f.spelling, 6.h.agreement, 6.h.clauses, 6.h.links, 6.h.punctuation, 6.h.relative, 6.h.tense, 6.i.scan, 6.r.attitude, 6.r.fact, 6.r.infer, 6.r.main, 6.w.paragraph.

Absent supported topics - none. Absent or unconfirmed strands - Listening and Speaking.

|Question and field|Marks|Prompt and field label|Primary or candidate|Source or pending reason|Secondary|
|---|---|---|---|---|---|
|1 q01.answer|1|What problem did the group identify during rehearsal? Choose one answer|6.i.scan|A54||
|2 q02.answer|1|Why did the group use everyday objects? Choose one answer|6.r.infer|A50||
|3 q03.answer|1|Which object made the sound of counting coins? Choose one answer|6.i.scan|A54||
|4 q04.answer|1|What does “drowned out” mean as used here? Choose one answer|6.f.context|A49||
|5 q05.answer|1|How did Omar solve the problem with the tin? Choose one answer|6.i.scan|A54||
|6 q06.answer|1|What did Keisha do when listeners disagreed? Choose one answer|6.i.scan|A54||
|7 q07.answer|1|What can be inferred about Keisha? Choose one answer|6.r.infer|A50||
|8 q08.answer|1|Which statement best expresses the main idea? Choose one answer|6.r.main|A50||
|9 q09.answer|1|Which event happened directly before the group made the everyday sound effects? Choose one answer|6.i.scan|A54||
|10 q10.answer|1|Which title best fits the passage? Choose one answer|6.r.main|A50||
|11 q11.answer|1|Why did pupils place the gauge away from the roof? Choose one answer|6.r.infer|A50||
|12 q12.answer|1|Which action kept one morning’s rain from being counted again the next day? Choose one answer|6.r.infer|A50||
|13 q13.answer|1|Which measurement did the pupils record? Choose one answer|6.i.scan|A54||
|14 q14.answer|1|Why does the author mention the second container? Choose one answer|6.r.infer|A50||
|15 q15.answer|1|Which claim is supported by the records described? Choose one answer|6.r.infer|A50||
|16 q16.answer|1|What does “unreliable” mean in the passage? Choose one answer|6.f.context|A49||
|17 q17.answer|1|Which word best describes the teacher’s advice? Choose one answer|6.r.attitude|A50||
|18 q18.answer|1|Which claim is best supported by Wednesday’s observation? Choose one answer|6.r.infer|A50||
|19 q19.answer|1|How is the passage mainly organised? Choose one answer|6.r.structure|No confirmed grade-specific objective for Text organisation||
|20 q20.answer|1|What is the main purpose of the passage? Choose one answer|6.r.purpose|No confirmed grade-specific objective for Author’s purpose||
|21 q21.answer|1|Which detail was added for visitors in the revised announcement? Choose one answer|6.i.scan|A54||
|22 q22.answer|1|Who should arrive at 9:30 a.m.? Choose one answer|6.i.scan|A54||
|23 q23.answer|1|What weakness does “the usual room” show? Choose one answer|6.w.revision|No confirmed grade-specific objective for Editing for clarity||
|24 q24.answer|1|Why was the gate beside the library named? Choose one answer|6.r.infer|A50||
|25 q25.answer|1|How did the council decide what was missing? Choose one answer|6.i.scan|A54||
|26 q26.answer|1|Which word could replace “revised” here? Choose one answer|6.f.context|A49||
|27 q27.answer|1|What was the problem with the word “early”? Choose one answer|6.w.revision|No confirmed grade-specific objective for Editing for clarity||
|28 q28.answer|1|Which line would be clearest on a sign aimed only at visitors? Choose one answer|6.w.audience|No confirmed grade-specific objective for Writing for readers||
|29 q29.answer|1|Which detail stayed the same in both announcements? Choose one answer|6.i.scan|A54||
|30 q30.answer|1|Which general writing principle does the revision demonstrate? Choose one answer|6.w.audience|No confirmed grade-specific objective for Writing for readers||
|31 q31.answer|1|Where can a passenger collect a trail leaflet? Choose one answer|6.i.scan|A54||
|32 q32.answer|1|When does the morning workshop begin? Choose one answer|6.i.scan|A54||
|33 q33.answer|1|Which statement is true about museum entry? Choose one answer|6.i.scan|A54||
|34 q34.answer|1|What is the latest listed shuttle arrival? Choose one answer|6.i.scan|A54||
|35 q35.answer|1|What information would a visitor need from another source? Choose one answer|6.r.infer|A50||
|36 q36.answer|1|Choose the sentence with correct subject–verb agreement. Choose one answer|6.h.agreement|A51||
|37 q37.answer|1|Complete the sentence: Neither of the two labels ___ easy to read. Choose one answer|6.h.agreement|A51||
|38 q38.answer|1|Choose the correct word: The guide spoke to Maya and ___. Choose one answer|6.h.pronoun|No confirmed grade-specific objective for Pronoun choice||
|39 q39.answer|1|Choose the correct relative pronoun: The pupils ___ painted the sign signed their names. Choose one answer|6.h.relative|A51||
|40 q40.answer|1|Choose the sentence in the passive voice. Choose one answer|6.h.voice|No confirmed grade-specific objective for Passive voice||
|41 q41.answer|1|Which option contains a complete complex sentence? Choose one answer|6.h.clauses|A51||
|42 q42.answer|1|Which conjunction best shows contrast: “The path was steep, ___ we reached the top”? Choose one answer|6.h.links|A51||
|43 q43.answer|1|Choose the sentence that keeps the tense consistent. Choose one answer|6.h.tense|A52||
|44 q44.answer|1|Which sentence uses the comparative form correctly? Choose one answer|6.h.adjective|No confirmed grade-specific objective for Comparisons||
|45 q45.answer|1|Which sentence shows that the notebooks belong to several pupils? Choose one answer|6.h.possessive|No confirmed grade-specific objective for Possessives||
|46 q46.answer|1|Which sentence correctly punctuates direct speech? Choose one answer|6.h.punctuation|C463||
|47 q47.answer|1|Which sentence uses a colon correctly to introduce a list? Choose one answer|6.h.punctuation|C463||
|48 q48.answer|1|Which revision removes the unclear use of “she” in “Lina called Ava when she arrived”, if Lina arrived? Choose one answer|6.h.pronoun|No confirmed grade-specific objective for Pronoun choice||
|49 q49.answer|1|Which word has a prefix meaning “again”? Choose one answer|6.f.affixes|A49||
|50 q50.answer|1|What does the suffix “-less” mean in “careless”? Choose one answer|6.f.affixes|A49||
|51 q51.answer|1|Which sentence uses “their” correctly? Choose one answer|6.h.possessive|No confirmed grade-specific objective for Possessives||
|52 q52.answer|1|Which word completes “The sea was ___ before the first wave broke”? Choose one answer|6.h.adjective|No confirmed grade-specific objective for Comparisons||
|53 q53.answer|1|What is the best meaning of “reserved” in “Cleo reserved a seat before the show”? Choose one answer|6.f.context|A49||
|54 q54.answer|1|Which word is spelled correctly in Standard Jamaican English? Choose one answer|6.f.spelling|A49||
|55 q55.answer|1|Which sentence is most suitable for a formal request to the principal? Choose one answer|6.w.audience|No confirmed grade-specific objective for Writing for readers||
|56 q56.answer|1|Which statement is an opinion? Choose one answer|6.r.fact|A50||
|57 q57.answer|1|Which is the best topic sentence for a paragraph about reducing plastic waste at school? Choose one answer|6.w.paragraph|A53||
|58 q58.answer|1|Which linking phrase signals a result? Choose one answer|6.h.links|A51||
|59 q59.answer|1|Which revision avoids repeating the same idea in “We returned back to the hall”? Choose one answer|6.w.revision|No confirmed grade-specific objective for Editing for clarity||
|60 q60.answer|1|Which word makes “The pupils ___ their reports every Friday” describe a usual action? Choose one answer|6.h.tense|A52||
