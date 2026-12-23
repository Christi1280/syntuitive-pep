"""Local NSC crosswalk. Source locators use PDF pages or DOCX paragraph numbers."""
from dataclasses import dataclass

SUBJECTS = {"literacy": "language-arts", "numeracy": "mathematics",
            "language-arts": "language-arts", "mathematics": "mathematics",
            "ability-test": "reasoning"}
STRANDS = dict(n="Number", m="Measurement", g="Geometry", a="Algebra",
               s="Statistics and Probability", l="Listening and Speaking",
               f="Fluency and Recognition", r="Reading for Meaning and Enjoyment",
               i="Reading for Information", h="Language Structure", w="Communication")
VERSION = "nsc-core-2020-analysis-2021"


@dataclass(frozen=True)
class Coverage:
    year: int
    grade: int
    subject: str
    objectives: tuple | None = None
    terms: tuple | None = None
    units: tuple | None = None
    exclusions: tuple | None = None
    source: str | None = None
    verified: bool = False


COVERAGE = {(2027, grade, subject): Coverage(2027, grade, subject)
            for grade, subjects in [(4, ("literacy", "numeracy")),
                                    (5, ("language-arts", "mathematics")),
                                    (6, ("language-arts", "mathematics", "ability-test"))]
            for subject in subjects}

# Grade, strand, local skill, source (A = analysis, C = core), term/unit or unknown,
# display label and objective paraphrase. A dash marks a candidate only.
SKILLS = """
4 n place A17 11 Place value|Read whole numbers and identify digit values
4 n whole C239 11 Whole number calculations|Compute with whole numbers in everyday situations
4 n multiply A17 21 Multiplication|Multiply by a one or two digit number
4 n divide A17 31 Division|Divide with or without a remainder
4 n fractions C244 11 Fractions|Apply fraction ideas and recognise equivalents
4 n rounding - -- Rounding
4 n compare - -- Comparing numbers
4 n decimal - -- Decimal equivalents
4 m time C251 -- Elapsed time|Find the time between events
4 m mass A17 12 Mass|Estimate mass in grams or kilograms
4 m capacity A18 -- Capacity|Convert litres and millilitres
4 m length - -- Length conversion
4 m perimeter A18 22 Perimeter|Compute polygon perimeters
4 g solid A19 32 Solid shapes|Identify cube and cuboid properties
4 g angles A18 13 Angles|Recognise right angles
4 g symmetry A18 23 Symmetry|Find lines of symmetry
4 g polygons A18 23 Polygons|Identify triangles and quadrilaterals
4 a patterns A19 24 Number patterns|Predict a numerical pattern
4 s table - -- Reading tables
4 s graphs A19 25 Graphs|Interpret graphical displays
4 r details A37 22 Finding details|Relate text questions to answers
4 r cause A37 22 Cause and effect|Explain cause and effect in texts
4 r infer A37 11 Making inferences|Use text clues to infer meaning
4 r context A37 21 Words in context|Clarify meaning through context
4 r purpose A37 31 Author’s purpose|Recognise why a text was written
4 h punctuation A37 11 Capitals and punctuation|Apply capitalisation and punctuation
4 h plural - -- Irregular plurals
4 h tense A38 22 Verb tenses|Use past and present tenses
4 h agreement C25 -- Subject and verb|Apply subject and verb agreement
4 f related C42 -- Synonyms and antonyms|Explore similar and opposite meanings
4 f spelling C17 -- Spelling|Apply common spelling rules
4 h sentences - -- Complete sentences
4 h adverbs A38 12 Adverbs|Recognise adverbs of manner
4 h links C20 -- Joining words|Use conjunctions in sentences
5 i data A46 -- Charts and tables|Extract information from visual sources
5 f context A42 22 Words in context|Interpret word meanings using surrounding clues
5 g angles A25 13 Angles and lines|Identify angles and line relationships and measure angles
5 m time A23 12 Time intervals|Calculate elapsed time and perform operations on time units
5 r details A43 22 Finding evidence|Use literal and implied information from texts
5 r infer A42 -- Making inferences|Draw conclusions from text ideas
5 r organisation A43 31 Text structure|Compare text organisation
5 w essay A44 11 Expository writing|Compose explanatory pieces
5 s graph A28 15 Reading graphs|Interpret bar graph data
5 n problems A23 31 Number problems|Solve word problems with one or two basic operations
5 m area A25 -- Area|Calculate rectangular area
5 m constraints - -- Comparing measurements
5 s constraints - -- Checking conditions
5 n budget - -- Budget planning
6 n place C8262 -- Place value|Represent numbers in expanded form
6 n decimalplace - -- Decimal place value
6 n decimals C8985 -- Comparing decimals|Order decimal fractions
6 n rounding C7895 -- Rounding|Approximate to the nearest thousand
6 n powers A30 11 Powers|Interpret exponential notation
6 n operations A30 21 Whole number calculations|Compute using the four basic operations
6 n decimalops A30 21 Decimal calculations|Compute with decimals
6 n sets A30 11 Sets|Identify members of finite sets
6 n factors C8891-8976 -- Factors and multiples|Distinguish factors and multiples
6 n prime C8891-8976 -- Prime numbers|Distinguish prime and composite numbers
6 n fractions A30 21 Fraction calculations|Calculate using common fractions
6 n compare C8985 -- Comparing fractions|Compare fractions in different forms
6 n convert - -- Fraction and decimal equivalents
6 n percent A30 21 Percentages|Convert and calculate percentages
6 n ratio A30 21 Ratios|Use equivalent ratios in problems
6 m scale A31 12 Scale drawings|Relate scale lengths to real distances
6 m perimeter A31 12 Perimeter|Find missing sides from perimeter
6 m area A31 22 Area|Calculate rectangular and combined areas
6 m volume A31 22 Volume|Use the rectangular prism volume formula
6 m surface C9535 -- Surface area|Calculate surface area of solids
6 m length - -- Length conversion
6 m units - -- Time conversion
6 m clock A31 12 Time|Solve problems using 24-hour time
6 g plane - -- Plane shapes
6 g solids A32 13 Solid shapes|Classify solids by faces and edges
6 g turn - -- Rotation
6 s trends A33 14 Comparing data|Identify trends in data
6 s stem A33 14 Stem and leaf plots|Understand stem and leaf representation
6 s tally - -- Frequency totals
6 n estimate C7895 -- Estimation|Approximate numerical results
6 i scan A54 12 Finding details|Scan for specific information
6 r infer A50 31 Making inferences|Deduce implied information using evidence
6 r main A50 12 Main ideas|Identify important points
6 r attitude A50 21 Feelings and attitudes|Interpret attitudes in prose
6 r fact A50 22 Facts and opinions|Distinguish facts from opinions
6 r structure - -- Text organisation
6 r purpose - -- Author’s purpose
6 f context A49 12 Words in context|Determine meaning from context
6 h agreement A51 11 Subject and verb|Apply subject and verb agreement
6 h relative A51 11 Relative pronouns|Apply relative pronoun rules
6 h pronoun - -- Pronoun choice
6 h voice - -- Passive voice
6 h clauses A51 11 Clauses|Combine main and subordinate clauses
6 h links A51 12 Connecting ideas|Show relationships with connectives
6 h tense A52 31 Verb tenses|Use consistent verb tenses
6 h adjective - -- Comparisons
6 h possessive - -- Possessives
6 h punctuation C463 -- Punctuation|Use speech marks and colons
6 f affixes A49 11 Prefixes and suffixes|Change word meanings using affixes
6 f spelling A49 21 Spelling|Apply spelling techniques
6 w audience - -- Writing for readers
6 w paragraph A53 -- Paragraphs|Organise paragraphs around a topic sentence
6 w revision - -- Editing for clarity
"""

TOPICS = {}
for line in SKILLS.strip().splitlines():
    grade, strand, slug, source, period, description = line.split(" ", 5)
    label, _, objective = description.partition("|")
    subject = "mathematics" if strand in "nmgas" else "language-arts"
    key = f"{grade}.{strand}.{slug}"
    if key in TOPICS or bool(objective) != (source != "-"):
        raise ValueError(line)
    TOPICS[key] = dict(id=key, grade=int(grade), subject=subject, strand_id=strand,
                       strand=STRANDS[strand], name=label, objective=objective,
                       objectives=(key + ".1",) if objective else (), version=VERSION,
                       source=source, term=period[0] if period != "--" else None,
                       unit=period[1] if period != "--" else None, verified=bool(objective))


def choices(grade, codes, count):
    """Expand fixed paper IDs, independent of question order and section titles."""
    values = codes.split()
    if len(values) != count:
        raise ValueError(values)
    return {f"q{i:02}.answer": f"{grade}.{code}" for i, code in enumerate(values, 1)}


MAPPINGS = {
    "pep-2027-grade-4-literacy": choices(4, """
        r.details r.cause r.details r.context r.details r.infer r.details r.details r.details r.cause
        r.purpose r.details r.cause r.details r.context r.infer r.details r.infer h.punctuation h.punctuation
        h.plural h.tense h.agreement f.related f.related h.punctuation f.spelling h.sentences h.adverbs h.links
    """, 30),
    "pep-2027-grade-4-numeracy": choices(4, """
        n.place n.place n.compare n.rounding n.whole n.whole n.multiply n.divide n.divide n.multiply
        n.fractions n.fractions n.fractions n.decimal m.length m.mass m.capacity m.time n.whole m.perimeter
        g.solid g.angles g.symmetry g.polygons a.patterns s.table s.table s.table s.table s.table
    """, 30),
    "pep-2027-grade-6-mathematics": choices(6, """
        n.place n.decimalplace n.decimals n.rounding n.powers n.operations n.decimalops n.decimalops n.operations n.operations
        n.sets n.factors n.factors n.prime n.operations n.fractions n.fractions n.compare n.fractions n.fractions
        n.fractions n.convert n.percent n.percent n.percent n.ratio n.ratio n.ratio n.percent n.fractions
        m.scale m.scale m.perimeter m.area m.area m.volume m.volume m.surface m.length m.units
        m.clock g.plane g.solids g.solids g.turn n.operations s.trends n.operations n.operations n.fractions
        s.stem s.stem n.fractions s.tally n.fractions n.operations n.decimalops m.length n.percent n.estimate
    """, 60),
    "pep-2027-grade-6-language-arts": choices(6, """
        i.scan r.infer i.scan f.context i.scan i.scan r.infer r.main i.scan r.main
        r.infer r.infer i.scan r.infer r.infer f.context r.attitude r.infer r.structure r.purpose
        i.scan i.scan w.revision r.infer i.scan f.context w.revision w.audience i.scan w.audience
        i.scan i.scan i.scan i.scan r.infer h.agreement h.agreement h.pronoun h.relative h.voice
        h.clauses h.links h.tense h.adjective h.possessive h.punctuation h.punctuation h.pronoun f.affixes f.affixes
        h.possessive h.adjective f.context f.spelling w.audience r.fact w.paragraph h.links w.revision h.tense
    """, 60),
    "books-without-the-wait": {
        "rank.problem": "5.i.data", "shared.action": "5.i.data", "source.source": "5.i.data",
        "inference.answer": "5.r.infer", "organisation.answer": "5.r.organisation",
        "evidence.survey": "5.r.details", "evidence.table": "5.r.details", "essay.essay": "5.w.essay",
    },
    "reading-garden-station": {
        "counts.almond": "5.s.graph", "counts.cedar": "5.s.graph", "highest.station": "5.s.graph",
        "total.people": "5.n.problems", "total.working": "5.n.problems",
        **{f"criteria.{station}-{measure}": "5.s.constraints" if measure == "count" else "5.m.constraints"
           for station in ("almond", "bamboo", "cedar") for measure in ("distance", "time", "count")},
        "site.station": "5.s.constraints", "reason.reason": "5.s.constraints",
        "area.area": "5.m.area", "area.working": "5.m.area",
        "packs.packs": "5.m.area", "packs.working": "5.m.area",
        "harbour.cost": "5.n.problems", "harbour.working": "5.n.problems",
        "cedar.cost": "5.n.problems", "cedar.working": "5.n.problems",
        "cheaper.supplier": "5.n.problems", "cheaper.difference": "5.n.problems",
        "budget.total": "5.n.budget", "budget.over": "5.n.problems", "budget.plan": "5.n.budget",
    },
}
SECONDARY = {
    ("reading-garden-station", "packs.packs"): ("5.n.problems",),
    ("pep-2027-grade-6-mathematics", "q59.answer"): ("6.n.operations",),
    ("books-without-the-wait", "essay.essay"): ("5.r.details",),
}


def classification(paper, question, field):
    item = f'{question["id"]}.{field["id"]}'
    topic = MAPPINGS.get(paper["id"], {}).get(item)
    secondary = SECONDARY.get((paper["id"], item), ())
    for key in ((topic,) if topic else ()) + secondary:
        entry = TOPICS.get(key)
        if not entry or entry["grade"] != paper["grade"] or entry["subject"] != SUBJECTS[paper["subject"]]:
            raise ValueError(f"Incompatible curriculum ID {key} for {item}")
    entry = TOPICS.get(topic, {})
    verified = entry.get("verified", False)
    return dict(topic=topic, strand=entry.get("strand_id"), verified=verified,
                objectives=entry.get("objectives", ()), secondary=secondary, source=entry.get("source"),
                reason="" if verified else "No confirmed grade-specific objective for " + entry.get("name", item))
