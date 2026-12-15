"""Original Grade 4 Literacy and Grade 6 Language Arts sources and items."""
from .content import passage, table
from .multiple_choice import multiple_choice_paper

SIGN = passage("A sign for the court", (
    "On Monday, Jada saw that the school’s new netball court had no sign to tell visitors where to wait. She and Leon painted an arrow on a piece of board. Their first arrow pointed towards a locked gate. Instead of painting over it at once, Jada asked the caretaker to walk the route with them.",
    "He showed them a path beside the canteen that stayed open after school. They turned the board around and painted a new arrow. On Friday, visiting pupils found the waiting area without asking for directions. Leon said the walk had saved them from making the same mistake twice.",
))
NOTICE = passage("Class book swap", (
    "Our class book swap is on Friday at 12 noon in the library. Bring one book that is in good condition. Place it on the return table when you arrive. Mrs Blake will give you a blue ticket. Use that ticket to choose one book to take home.",
    "If you do not have a book to bring, tell Mrs Blake by Thursday. The library has a few spare books so that everyone can join. Please do not write your name inside a book you plan to swap.",
))
BOTTLE = passage("A bottle for the birds", (
    "Rico noticed that the birdbath near his home was empty by midday. He put a clean bottle of water beside a small bowl under the mango tree. Each afternoon, he poured fresh water into the bowl and rinsed it. On a rainy day, the bowl filled on its own, but Rico still washed it before leaving it out again.",
    "After a week he saw two bananaquits drinking from the bowl. He sat quietly on the step so they would stay. When his sister asked what he was watching, he pointed instead of calling out.",
))
LITERACY = multiple_choice_paper(
    "pep-2027-grade-4-literacy", "Grade 4 Literacy Practice", 4, "literacy", 45, "Multiple Choice",
    (
        ("Reading a story", SIGN, """
What problem did Jada notice first?|Visitors had no sign showing where to wait.|The netball court was locked.|The paint had dried in its tin.|The canteen path was closed.|The opening sentence says the court had no waiting-area sign.
Why did Jada ask the caretaker to walk with them?|To check which route visitors could use.|To ask where to buy paint.|To learn how to lock the gate.|To invite him to play netball.|The first arrow pointed to a locked gate. Walking the route helped them find an open path.
Which event happened last?|Visiting pupils found the waiting area.|The children painted their first arrow.|Jada noticed there was no sign.|The caretaker showed them a path.|The visitors found the area on Friday, after the sign was corrected.
What does “route” mean in the story?|A way to get somewhere.|A tool for painting.|A gate with a heavy lock.|A place to buy food.|Walking the route means following the way visitors should go.
What did the children change after the walk?|The direction the sign pointed.|The school’s visiting hours.|The position of the court.|The name of the canteen.|They turned the board around and painted a new arrow for the open path.
What is a lesson of the story?|Check a plan before you put it into use.|The first idea always works best.|Visitors should bring their own signs.|It is best to avoid asking for help.|Checking the route showed the children how to correct their plan.
        """),
        ("Reading a notice", NOTICE, """
When does the swap begin?|Friday at noon|Thursday at noon|Friday after school|Thursday morning|The first sentence gives Friday at 12 noon.
What should you do just after arriving with a book?|Put the book on the return table.|Choose a book straight away.|Write your name in the book.|Ask for a spare book.|The notice first tells pupils to place their book on the return table.
What does the blue ticket let a pupil do?|Choose one book to take home.|Enter the library after closing.|Take as many books as they like.|Borrow a pen to write their name.|The notice explains that the ticket is used to choose one book.
Why does the library keep spare books?|So pupils without books can still join.|So everyone can take two books.|So Mrs Blake need not hand out tickets.|So pupils can return damaged books.|The notice directly connects the spares with giving everyone a chance to join.
What is the main purpose of this notice?|To tell pupils how to take part in the swap.|To recommend a favourite book.|To describe the history of the library.|To teach how to repair a damaged book.|The notice gives the time, place and instructions for joining.
A pupil has no book to bring. By when should they tell Mrs Blake?|Thursday|Monday|Friday at noon|Saturday|The notice says to tell her by Thursday.
        """),
        ("Finding details and making inferences", BOTTLE, """
Why did Rico put out a bowl?|The birdbath was empty by midday.|The birds could not see the tree.|His sister needed a bottle.|There was too much rain.|Rico first noticed that the usual birdbath ran out of water.
What did Rico do even on a rainy day?|He washed the bowl.|He carried the mango tree indoors.|He filled the bowl from the bottle.|He counted the birds at noon.|Although rain filled the bowl, the passage says he still washed it.
What does “rinsed” mean here?|Washed with water.|Filled with seeds.|Covered with a cloth.|Carried away.|He used water to clean the bowl.
Why did Rico point instead of calling out?|He wanted to avoid frightening the birds.|He could not see the birds.|He was telling his sister to fetch a bottle.|He had forgotten the birds’ names.|Rico kept quiet so the birds would stay.
What happened after a week?|Rico saw two birds drinking.|The mango tree lost its leaves.|His sister washed the bowl.|Rico moved the bowl inside.|The second paragraph begins with this observation.
Which word best describes Rico?|Considerate|Careless|Impatient|Forgetful|His regular cleaning and quiet watching show care for the birds.
        """),
        ("Language and punctuation", None, """
Choose the sentence with correct capital letters.|Tari lives in Jamaica.|tari lives in Jamaica.|Tari lives in jamaica.|Tari Lives in jamaica.|The first word and the proper names Tari and Jamaica need capitals.
Which punctuation should end “Where is my ruler”?|Question mark|Full stop|Comma|Apostrophe|The sentence asks a question.
Choose the correct plural of “child”.|children|childs|childes|childrens|Children is the irregular plural of child.
Complete the sentence: Yesterday, Ana ___ to the market.|went|goes|go|going|Yesterday signals the past tense, so use went.
Complete the sentence: The books ___ on the shelf.|are|is|was|be|The plural subject books agrees with are.
Which word means nearly the same as “glad”?|happy|angry|tired|quiet|Glad and happy both describe feeling pleased.
Which word means the opposite of “empty”?|full|small|clean|open|Full means containing as much as it can hold.
Which sentence uses a comma correctly?|I packed a pen, a book and a ruler.|I packed, a pen a book and a ruler.|I, packed a pen a book and a ruler.|I packed a pen a book, and a, ruler.|The comma separates the first and second items in the list without splitting a phrase.
Which word is spelled correctly?|because|becaus|beacuse|becose|Because is spelled b-e-c-a-u-s-e.
Which group of words is a complete sentence?|The dog slept in the shade.|Under the shady tree.|A dog with a brown collar.|When the bell rang.|It has a subject and a complete action and can stand on its own.
Which word tells how Lorna walked in “Lorna walked slowly”?|slowly|Lorna|walked|the|Slowly describes how she walked.
Which joining word shows a reason in “I wore boots ___ the path was muddy”?|because|or|but|and|Because introduces the reason the speaker wore boots.
        """),
    ), seed=420,
)

RADIO = passage("The sound behind the story", (
    "When Keisha’s group was asked to make a radio story, they wrote a scene about a busy market. At rehearsal, their voices were clear, but the recording felt empty. They could not take a recorder to the market that week. Mr Rowe suggested finding ordinary things that could make similar sounds.",
    "Keisha shook beans in a tin to imitate coins being counted. Omar rubbed two sheets of paper together for the sound of a bag being opened. Both sounds worked, but the beans drowned out the first line of speech. Omar moved the tin farther from the microphone, then paused the shaking whenever someone spoke.",
    "On the day their class listened, two pupils disagreed about which sound belonged to the bag. Keisha wrote down the comments instead of defending the recording. She wanted to test a softer sound next time. The group had learned that making a sound was only the first step; deciding when listeners should hear it mattered just as much.",
))
RAIN = passage("Keeping a fair rainfall record", (
    "A class in Portland made a rain gauge from a straight-sided container. Their teacher gave them a ruler and a notebook. They marked the ruler in millimetres so that the marks could be read from the side. The pupils placed their gauge on level ground away from the school roof and from trees.",
    "Every morning at the same time, a pair of pupils recorded the height of the water, then emptied the container. On Wednesday, rainwater splashed from the roof into a second container that had been left beside a wall. Its much higher reading showed why a roof could make a gauge unreliable.",
    "After four weeks the class compared its records. Some pupils wanted to say that Friday was always the wettest day. The teacher asked them to use more careful language. Their records showed what happened during the weeks they measured, and could not prove what would happen on every Friday.",
))
MESSAGE = passage("Two announcements for the same event", (
    "Draft announcement: The exhibition is happening soon. Please arrive early with what you need. We will meet in the usual room.",
    "Revised announcement: The heritage exhibition opens in the school hall at 10 a.m. this Thursday. Pupil presenters should arrive at 9:30 a.m. with their display labels. Visitors may enter from 10 a.m. Please use the gate beside the library; the main gate is being repaired.",
    "The student council first sent the draft to two pupils who had not helped organise the exhibition. One thought “early” applied to visitors; the other did not know which room the council used. The feedback helped the council decide what to add. It kept the revised notice short, but made room for the information each group needed.",
))
SHUTTLE = table("Heritage trail shuttle stops", ("Stop", "Morning", "Afternoon", "Notice"),
                (("Library", "9:10 a.m.", "1:10 p.m.", "Collect trail leaflet"),
                 ("Museum", "9:25 a.m.", "1:25 p.m.", "Entry by group"),
                 ("Craft yard", "9:45 a.m.", "1:45 p.m.", "Workshop begins five minutes later"),
                 ("Town square", "10:05 a.m.", "2:05 p.m.", "Last stop")))
LANGUAGE = multiple_choice_paper(
    "pep-2027-grade-6-language-arts", "Grade 6 Language Arts CBT Practice", 6, "language-arts", 110, "Curriculum-Based Test",
    (
        ("Narrative reading", RADIO, """
What problem did the group identify during rehearsal?|The recording lacked the sounds of a busy market.|Their voices could not be understood.|No one had written a script.|The recorder would not turn on.|The voices were clear, but the setting felt empty without background sound.
Why did the group use everyday objects?|They could not record at the market that week.|They wanted listeners to identify each object.|Their teacher asked for a silent recording.|The market did not have any customers.|The group needed a substitute for the sounds it could not record on location.
Which object made the sound of counting coins?|A tin with beans.|Two sheets of paper.|The microphone.|A bag of coins.|Keisha shook beans in a tin to make a sound similar to coins.
What does “drowned out” mean as used here?|Made the speech difficult to hear.|Damaged the recording with water.|Copied the words of the speaker.|Made the words easier to understand.|The loud background sound covered the first spoken line.
How did Omar solve the problem with the tin?|He moved it away and stopped shaking it during speech.|He shook it harder when people spoke.|He replaced the speech with a loud sound.|He moved it closer and took out some paper.|The second paragraph describes both changes.
What did Keisha do when listeners disagreed?|She recorded their comments for a later test.|She insisted on keeping the sound.|She asked them not to listen again.|She immediately replaced the paper with beans.|She wrote down the feedback and planned to try a softer sound.
What can be inferred about Keisha?|She is willing to improve her work.|She avoids learning from other pupils.|She dislikes using imaginary settings.|She wants to do all the work alone.|Taking notes and planning another test show openness to improvement.
Which statement best expresses the main idea?|Sounds must be chosen and timed to support a story.|A market story should always be recorded outdoors.|A good story depends on having the most sounds.|Visitors are better listeners than classmates.|The group learns to place and balance sound effects so they help rather than obscure the story.
Which event happened directly before the group made the everyday sound effects?|Mr Rowe suggested using ordinary objects.|The class listened to the finished story.|Two pupils disagreed about a bag sound.|Keisha wrote down comments.|The suggestion is at the end of paragraph one, before the experiments in paragraph two.
Which title best fits the passage?|Making a Market Come Alive on Radio|A Guide to Shopping at the Market|Recording a Live Netball Match|How to Grow Beans for Sale|The story centres on using sound to create a believable market setting on radio.
        """),
        ("Informational reading", RAIN, """
Why did pupils place the gauge away from the roof?|Water dripping from the roof could change the reading.|The roof would make rain fall more slowly.|The gauge needed direct sunlight for its marks.|The pupils wanted to measure only wind.|Roof runoff could enter the gauge in addition to rain falling directly into it.
Which action kept one morning’s rain from being counted again the next day?|Emptying the container after measuring.|Writing the height in a notebook.|Using a straight-sided container.|Placing the gauge on level ground.|Emptying it resets the starting water level.
Which measurement did the pupils record?|Height of water in millimetres.|Width of the container in metres.|Length of each shower in minutes.|Mass of the rain in grams.|The ruler and notes track the height of water.
Why does the author mention the second container?|To give an example of how placement can affect results.|To show that larger containers cannot measure rain.|To tell which weekday is normally wettest.|To explain how to build a roof.|The second container received extra splashes, demonstrating the effect of location.
Which claim is supported by the records described?|The records apply to the four weeks measured.|Friday is always the wettest day.|Portland gets more rain than every other parish.|Rain falls at the same hour every day.|The passage explicitly limits conclusions to the recorded weeks.
What does “unreliable” mean in the passage?|Likely to give an untrustworthy measurement.|Too hard to lift after rain.|Impossible to mark with a ruler.|Able to record water very quickly.|An unreliable gauge produces a reading that does not accurately represent direct rainfall.
Which word best describes the teacher’s advice?|Cautious|Careless|Unrelated|Playful|The teacher warns the class against drawing a wider conclusion than the evidence allows.
Which claim is best supported by Wednesday’s observation?|Water from the roof can make a gauge beside it read high.|Straight-sided gauges always show the same amount.|Rain should be measured only once a month.|A gauge beside a roof measures less than all other gauges.|The extra splashing explains the unusually high reading beside the roof.
How is the passage mainly organised?|Method, observation, then interpretation.|A list of tools with no explanation.|Reasons ranked from most to least important.|Two opposing opinions without a conclusion.|The paragraphs describe the setup, a recorded observation and what conclusions are justified.
What is the main purpose of the passage?|To explain how careful measuring supports a fair record.|To persuade schools to stop recording rain.|To announce the weather for next Friday.|To describe why people enjoy rainy days.|The passage uses the class project to explain consistent methods and sound interpretation.
        """),
        ("Comparing and interpreting notices", MESSAGE, """
Which detail was added for visitors in the revised announcement?|They may enter from 10 a.m.|They should bring a display label.|They should arrive at 9:30 a.m.|They should meet in the usual room.|The draft lacks a visitor entry time; the revision gives 10 a.m.
Who should arrive at 9:30 a.m.?|Pupil presenters|All visitors|Gate repair workers|Pupils who tested the draft|Only pupil presenters are told to arrive at that time.
What weakness does “the usual room” show?|It assumes readers already know the place.|It provides too many room numbers.|It tells visitors where to find the hall.|It gives directions that are too detailed.|One reader did not know where the council normally met.
Why was the gate beside the library named?|The main gate was under repair.|The exhibition was in the library.|Visitors needed to return books first.|The main gate was used only by presenters.|The revised announcement explains why a different gate should be used.
How did the council decide what was missing?|It asked two pupils unfamiliar with the plans to read the draft.|It copied an older notice word for word.|It added every detail about preparing the displays.|It asked only the people who planned the event.|Testing with readers outside the group revealed missing information.
Which word could replace “revised” here?|Updated|Hidden|Spoken|Delayed|The revision changed the original notice to make it clearer.
What was the problem with the word “early”?|It did not specify a group or clock time.|It made the notice too long.|It told readers the correct entry time.|It referred only to repair workers.|A reader thought it meant visitors, while the intended early time was for presenters.
Which line would be clearest on a sign aimed only at visitors?|Visitors: enter the school hall from 10 a.m.|Presenters: bring your labels by 9:30 a.m.|Everyone: arrive early in the usual room.|Gate repairs: please bring display labels.|The first line gives the correct time, location and audience.
Which detail stayed the same in both announcements?|An exhibition would take place.|Visitors would enter from 10 a.m.|The event would be held in the hall.|The gate beside the library would be used.|Both announcements refer to an exhibition; the specific details appear only in the revision.
Which general writing principle does the revision demonstrate?|Include the information readers need to act.|Longer notices are always better.|Only familiar readers should be consulted.|Stating a time is less useful than saying “early”.|The revised notice stays short while providing directions, times and intended audiences.
        """),
        ("Reading a timetable and its notes", SHUTTLE, """
Where can a passenger collect a trail leaflet?|Library|Museum|Craft yard|Town square|The Library row says to collect the trail leaflet.
When does the morning workshop begin?|9:50 a.m.|9:45 a.m.|9:40 a.m.|10:05 a.m.|The shuttle reaches the craft yard at 9:45 a.m.; add five minutes.
Which statement is true about museum entry?|Passengers enter by group.|It is the last shuttle stop.|It opens five minutes after each shuttle.|Passengers collect leaflets there.|The Museum row gives the note “Entry by group”.
What is the latest listed shuttle arrival?|2:05 p.m.|1:45 p.m.|10:05 a.m.|1:25 p.m.|The afternoon shuttle reaches the last stop, Town square, at 2:05 p.m.
What information would a visitor need from another source?|The workshop fee.|The last stop.|The afternoon museum time.|Where to collect a leaflet.|The table says nothing about the cost.
        """),
        ("Grammar, vocabulary and writing choices", None, """
Choose the sentence with correct subject–verb agreement.|The bag of rulers is beside the door.|The bag of rulers are beside the door.|The bag of rulers were beside the door.|The bag of rulers have been beside the door.|The head of the subject is the singular noun bag.
Complete the sentence: Neither of the two labels ___ easy to read.|was|were|are|have been|In this formal sentence, neither of the two takes a singular verb.
Choose the correct word: The guide spoke to Maya and ___.|me|I|my|myself|After the preposition to, use the object pronoun me.
Choose the correct relative pronoun: The pupils ___ painted the sign signed their names.|who|whose|whom|where|Who is the subject of painted and refers to people.
Choose the sentence in the passive voice.|The window was repaired by the caretaker.|The caretaker repaired the window.|The caretaker was repairing the window.|The caretaker will repair the window.|The subject window receives the action in the passive sentence.
Which option contains a complete complex sentence?|Although it was late, the club finished its work.|Although it was late and quite dark.|The club finishing its work quietly.|The club finished its work and went home.|The dependent clause beginning with although is joined to an independent clause.
Which conjunction best shows contrast: “The path was steep, ___ we reached the top”?|but|because|so|if|But contrasts the difficulty with the successful result.
Choose the sentence that keeps the tense consistent.|Mina opened the box and counted the beads.|Mina opens the box and counted the beads.|Mina opened the box and counts the beads.|Mina opening the box and counted the beads.|Opened and counted are both past-tense verbs.
Which sentence uses the comparative form correctly?|This route is shorter than the road through town.|This route is more shorter than the road through town.|This route is shortest than the road through town.|This route is short than the road through town.|Shorter is the comparative form used with than.
Which sentence shows that the notebooks belong to several pupils?|The pupils’ notebooks were on a shelf.|The pupil’s notebooks were on a shelf.|The pupils notebooks were on a shelf.|The pupils’s notebooks were on a shelf.|For a regular plural ending in s, put the possessive apostrophe after the s.
Which sentence correctly punctuates direct speech?|“Put the tray here,” said Alia.|“Put the tray here” said Alia.|“Put the tray here”, said Alia.|Put the tray here,” said Alia.|Use paired quotation marks and place the comma inside before the reporting clause.
Which sentence uses a colon correctly to introduce a list?|Bring these items: a bowl, a spoon and a cloth.|Bring: these items a bowl, a spoon and a cloth.|Bring these: items a bowl, a spoon and a cloth.|Bring these items a bowl: a spoon and a cloth.|The colon follows a complete clause and introduces the list.
Which revision removes the unclear use of “she” in “Lina called Ava when she arrived”, if Lina arrived?|When Lina arrived, she called Ava.|When Ava arrived, Lina called her.|Lina called Ava after Ava arrived.|When she arrived, Ava called Lina.|Naming Lina in the arrival clause makes the intended meaning clear.
Which word has a prefix meaning “again”?|rewrite|preview|unfair|misread|The prefix re- means again.
What does the suffix “-less” mean in “careless”?|without|full of|before|able to|Careless means without enough care.
Which sentence uses “their” correctly?|The singers brought their music.|Their going to sing at noon.|The coach put the bags their.|Their is a book on the table.|Their shows possession of the music.
Which word completes “The sea was ___ before the first wave broke”?|calm|calmly|calmness|calmingly|Calm is the adjective describing the state of the sea.
What is the best meaning of “reserved” in “Cleo reserved a seat before the show”?|Booked it for later use.|Painted it a brighter colour.|Moved it out of the building.|Repaired it before sitting down.|Reserving a seat keeps it available for a particular person.
Which word is spelled correctly in Standard Jamaican English?|necessary|neccessary|necesary|neccasary|Necessary has one c and two s letters.
Which sentence is most suitable for a formal request to the principal?|May our class use the hall on Thursday?|Give us the hall Thursday, okay?|We want the hall, so let us have it.|You need to let us in on Thursday.|The polite question is clear and appropriate for the audience.
Which statement is an opinion?|The blue display is the most attractive.|The display is two metres wide.|The hall opens at ten.|The group prepared three posters.|Most attractive is a personal judgement rather than a checkable fact.
Which is the best topic sentence for a paragraph about reducing plastic waste at school?|Our school can reduce plastic waste in several ways.|One pupil carries a blue water bottle.|The school has three blocks.|Some bottles come with orange lids.|The first sentence gives a clear controlling idea for the whole paragraph.
Which linking phrase signals a result?|As a result|For example|In contrast|Meanwhile|As a result introduces a consequence.
Which revision avoids repeating the same idea in “We returned back to the hall”?|We returned to the hall.|We returned back again to the hall.|We returned back to the hall again.|We went and returned back to the hall.|Returned already means went back, so back is unnecessary.
Which word makes “The pupils ___ their reports every Friday” describe a usual action?|submit|submitted|will submit|were submitting|The present simple expresses a regular habit.
        """),
    ), seed=620,
)
