"""Original literacy and language-arts papers using shared sources."""
from .content import field, paper, pie, question, section, table, written


def composition(key, label, model, rubric):
    return field(key, label, "written", model, marks=len(rubric), rubric=rubric, rows=10)


READ_INSTRUCTIONS = (
    "Read all sources before answering. Keep them open while you work if helpful.",
    "Where a question asks for evidence, use the named source and explain the detail in your own words.",
    "Complete the writing task in paragraphs and leave time to check your work.",
)


def short(key, label, *answers):
    return field(key, label, "short", answers)


def choice(key, label, answer, *options):
    return field(key, label, "choice", answer, choices=tuple(zip("abcd", options)))


def evidence(key, label, model, criterion):
    return written(key, label, model, (criterion,))


LIBRARY_CHART = pie("Source 1 · Reasons pupils found it hard to borrow books last month",
                    (("Long checkout queue", 42), ("Chosen book already borrowed", 28), ("Hard to find the right shelf", 18), ("Forgot library card", 12)))
LIBRARY_TABLE = table("Source 2 · Ideas to make school borrowing easier", ("Classroom", "Library", "At home"), (
    ("Put returned books in a labelled returns tray.", "Put returned books in a labelled returns tray.", "Keep the library card in the school bag."),
    ("Ask pupils to bring their reading choices to the library.", "Mark shelf sections with topic signs.", "Talk about the kinds of books the pupil would like."),
    ("Set a weekly time for the class to sort books for return.", "Open a second checkout desk at busy times.", "Read together and check the return date."),
    ("Remind pupils about borrowing day.", "Offer a waiting list for popular books.", "Write the return day on the family calendar."),
))
BORROWING = paper(
    "books-without-the-wait", 1, "Books Without the Wait",
    "Your school wants more pupils to borrow books. The librarian has shared a survey chart and a table of ideas. Use both sources to recommend changes.",
    ("Reading a pie chart", "Comparing information", "Inference", "Explanatory essay"),
    (
        section("Read and respond", "Write short answers for Questions 1–3 and 6. Choose one answer for Questions 4 and 5.",
                question("rank", "1", "Which difficulty had the second lowest share in Source 1?",
                         [short("problem", "Difficulty", "hard to find the right shelf", "finding the right shelf", "difficulty finding the right shelf", "not finding the right shelf", "hard to find the shelf", "could not find the right shelf")],
                         "The lowest share is forgotten cards at 12%. Difficulty finding the right shelf is next at 18%."),
                question("shared", "2", "What one action does Source 2 recommend in both the classroom and the library?",
                         [evidence("action", "Shared action", "Put returned books into a labelled returns tray.", "State that returned books go into a labelled returns tray in both places.")],
                         "The same idea appears in the first row of the Classroom and Library columns."),
                question("source", "3", "Which source shows that people at home can help improve borrowing?",
                         [short("source", "Source", "source 2", "2", "two", "source two", "the table", "source 2 table", "the ideas table")],
                         "The At home column of Source 2 lists actions families can take."),
                question("inference", "4", "Which conclusion is best supported by Source 2?",
                         [choice("answer", "Conclusion", "c", "Only pupils can improve borrowing.", "A waiting list makes shelf signs unnecessary.",
                                 "Families and school staff can help with different parts of borrowing.", "Keeping a card in a school bag shortens the checkout queue.")],
                         "The table lists distinct ideas for school and home. It does not establish a causal link between keeping a card and shortening queues."),
                question("organisation", "5", "How do both sources organise the information so readers can compare it?",
                         [choice("answer", "Organisation", "b", "They arrange events in time order.", "They group information into labelled categories.",
                                 "They list steps that must be followed in order.", "They tell a story with a beginning and an ending.")],
                         "The chart groups survey reasons; the table groups ideas by place. Both use labelled categories."),
                question("evidence", "6", "The library should make checking out books faster. Give one detail from each source to support this recommendation.",
                         [evidence("survey", "Source 1 evidence", "The long checkout queue was the most reported difficulty, at 42%.", "Identify the long queue as the largest survey concern or accurately give its share."),
                          evidence("table", "Source 2 evidence", "A second checkout desk at busy times could serve more pupils at once.", "Use the second checkout desk idea as relevant evidence.")],
                         "The survey identifies the queue as the largest difficulty; the table offers an action that directly addresses it.")),
        section("Write an essay", "Write for your head teacher and explain how each suggestion would help.",
                question("essay", "7", "Write an essay explaining three different ways the school could make it easier to borrow books. Give evidence from at least one source in your own words. Include an introduction and a conclusion.",
                         [composition("essay", "Your essay",
                                  "The school can help more pupils borrow books by making it easier to find, choose and check out a book.\n\nFirst, the library could open another checkout desk when the queue is longest. The survey shows that queues were the most common difficulty. Two desks could serve more pupils during the same break.\n\nSecond, topic signs could help pupils find a shelf without asking for directions. Third, a waiting list would let pupils request a popular book that has already been borrowed.\n\nThese changes would tackle different problems, so pupils could spend more of their library time reading.",
                                  ("Introduce the borrowing problem.", "Explain how a first distinct action helps.",
                                   "Explain how a second distinct action helps.", "Explain how a third distinct action helps.",
                                   "Use and paraphrase a correctly attributed source detail.", "Conclude by drawing the ideas together.",
                                   "Organise in paragraphs.", "Use generally correct spelling, punctuation and grammar."))],
                         "Accept any three distinct, practical school actions with an explanation, accurate source evidence and an organised essay.")),
    ), grade=5, subject="language-arts", minutes=90, instructions=READ_INSTRUCTIONS,
    references=(LIBRARY_CHART, LIBRARY_TABLE),
)
