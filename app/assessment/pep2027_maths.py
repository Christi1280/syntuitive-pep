"""Original Numeracy and Mathematics CBT practice."""
from .content import table
from .multiple_choice import multiple_choice_paper

BOOKS = table("Books borrowed during one week", ("Day", "Books"),
              (("Monday", 12), ("Tuesday", 18), ("Wednesday", 15), ("Thursday", 9), ("Friday", 21)))
NUMERACY = multiple_choice_paper(
    "pep-2027-grade-4-numeracy", "Grade 4 Numeracy Practice", 4, "numeracy", 45, "Multiple Choice",
    (
        ("Number and operations", None, """
What is the value of 7 in 4,726?|700|7|70|7,000|The 7 is in the hundreds place.
Which number is three thousand and eighty-six?|3,086|3,806|3,860|3,068|Use 3 thousands, 0 hundreds, 8 tens and 6 ones.
Which is greatest?|5,402|5,240|5,024|4,952|Among the numbers with 5 thousands, 5,402 has the most hundreds.
Round 647 to the nearest hundred.|600|650|640|700|647 is below the halfway point of 650.
A class collects 246 bottles on Monday and 178 on Tuesday. How many in all?|424|414|324|68|246 + 178 = 424.
A shop had 503 bags. It sold 167. How many remain?|336|346|436|670|503 minus 167 is 336.
There are 8 cartons holding 24 eggs each. How many eggs are there?|192|182|162|212|8 times 20 plus 8 times 4 is 192.
Seventy-two pencils are shared equally among six groups. How many per group?|12|8|11|14|6 times 12 equals 72.
How many full bags of 5 can be made from 43 limes?|8|7|9|10|Eight bags use 40 limes, leaving three.
Which number makes 9 × __ = 63 true?|7|6|8|9|Divide 63 by 9 to get 7.
        """),
        ("Fractions and measurement", None, """
Eight equal pieces of fruit are on a tray. Three pieces are eaten. What fraction is eaten?|3/8|5/8|3/5|8/3|The numerator is the three pieces eaten and the denominator is all eight pieces.
Which fraction is equivalent to one half?|2/4|1/4|2/3|3/4|Two of four equal parts make one half.
What is one quarter of 20?|5|4|10|16|A quarter means dividing into four equal groups.
Which is the same as 0.6?|6/10|6/100|1/6|3/10|The digit 6 is in the tenths place.
A length is 2 m 35 cm. How many centimetres is that?|235|205|350|2,035|Two metres is 200 centimetres, plus another 35.
Which unit is most suitable for the mass of a school bag?|kilograms|millilitres|centimetres|minutes|Kilograms measure mass; the other units measure capacity, length and time.
Which container holds more?|1 litre|750 millilitres|500 millilitres|900 millilitres|One litre is 1,000 millilitres, more than the other amounts.
A bus leaves at 8:25 a.m. and arrives at 9:05 a.m. How long is the trip?|40 minutes|30 minutes|45 minutes|80 minutes|There are 35 minutes to nine o’clock and another five minutes.
Andre pays J$500 for items costing J$185 and J$120. What change should he get?|J$195|J$205|J$305|J$315|The items cost J$305. Subtract that amount from J$500.
A rectangular mat is 7 m long and 4 m wide. What is its perimeter?|22 m|11 m|28 m|18 m|Add the four sides: 7 + 4 + 7 + 4 = 22.
        """),
        ("Shapes and reasoning", None, """
Which solid has six square faces?|cube|triangular prism|cone|cylinder|All six faces of a cube are squares.
What type of angle is at the corner of a square?|right|acute|obtuse|straight|The corner measures 90 degrees, which is a right angle.
How many lines of symmetry does a rectangle that is not a square have?|2|1|3|4|It has a horizontal and vertical line of symmetry; the diagonals do not work.
Which shape has exactly three sides?|triangle|rectangle|pentagon|hexagon|A triangle is a polygon with three sides.
What comes next in 14, 19, 24, 29, …?|34|32|33|35|Each term increases by five.
        """),
        ("Read a table", BOOKS, """
On which day were the fewest books borrowed?|Thursday|Monday|Wednesday|Friday|Thursday’s nine books is the smallest count.
How many more books were borrowed on Friday than on Monday?|9|12|21|33|Subtract Monday’s 12 from Friday’s 21.
How many books were borrowed on Tuesday and Wednesday together?|33|27|30|36|Add Tuesday’s 18 and Wednesday’s 15.
Which two days together had the same count as Friday?|Monday and Thursday|Monday and Wednesday|Tuesday and Thursday|Wednesday and Thursday|12 plus 9 equals Friday’s 21.
How many days had at least 15 books borrowed?|3|2|4|5|Tuesday, Wednesday and Friday qualify. Exactly 15 also counts.
        """),
    ), seed=410,
)

SEEDS = table("Trays planted at a school nursery", ("Crop", "Monday", "Tuesday"),
              (("Pak choi", 18, 24), ("Lettuce", 27, 15), ("Tomato", 12, 21), ("Sweet pepper", 9, 18)))
MATHS = multiple_choice_paper(
    "pep-2027-grade-6-mathematics", "Grade 6 Mathematics CBT Practice", 6, "mathematics", 110, "Curriculum-Based Test",
    (
        ("Number sense and operations", None, """
Which is the expanded form of 506,093?|500,000 + 6,000 + 90 + 3|500,000 + 60,000 + 90 + 3|500,000 + 600 + 90 + 3|500,000 + 6,000 + 900 + 3|There are 5 hundred-thousands, 6 thousands, 9 tens and 3 ones.
What is the value of 8 in 37.085?|0.08|0.8|0.008|8|The 8 is two places to the right of the decimal point.
Which decimal is smallest?|0.407|0.47|0.74|0.704|Write all to three places. Of 0.407, 0.470, 0.740 and 0.704, 0.407 is least.
Round 28,649 to the nearest thousand.|29,000|28,000|28,600|30,000|The hundreds digit is 6, so round the thousands up.
What is 4³?|64|12|16|81|The exponent directs you to multiply 4 by itself three times.
What is 5 + 3 × 4?|17|32|20|27|Multiply first: 3 × 4 = 12, then add 5.
Find the sum of 18.65 and 4.8.|23.45|19.13|22.45|26.65|Align decimal points: 18.65 + 4.80 = 23.45.
Subtract 7.68 from 20.|12.32|13.68|12.42|27.68|20.00 minus 7.68 gives 12.32.
There are 36 trays with 28 rolls each. How many rolls?|1,008|928|1,080|1,088|36 × (30 − 2) = 1,080 − 72 = 1,008.
A total of 2,436 seedlings is divided equally among 12 schools. How many per school?|203|23|202|213|12 × 200 = 2,400 and the remaining 36 makes another three per school.
A set contains the odd numbers greater than 10 and less than 18. Which list represents it?|11, 13, 15, 17|10, 12, 14, 16|11, 13, 15|11, 13, 15, 17, 19|11, 13, 15 and 17 meet both limits and are all odd.
Which number is a multiple of both 6 and 8?|48|18|32|42|48 equals 6 × 8 and also 8 × 6.
What is the greatest common factor of 18 and 30?|6|3|9|12|The shared factors are 1, 2, 3 and 6, with 6 the greatest.
Which is a prime number?|29|21|27|33|29 is divisible only by 1 and 29. The others are multiples of 3.
A box has 96 markers. You use 23 and give away 18. How many remain?|55|51|59|73|Subtract both amounts: 96 − 23 − 18 = 55.
        """),
        ("Fractions, ratio and percentage", None, """
What is 2/3 + 1/4?|11/12|3/7|3/12|5/6|Use twelfths: 8/12 + 3/12 = 11/12.
What is 7/8 − 1/4?|5/8|6/4|6/8|3/8|One quarter is two eighths, leaving five eighths.
Which fraction is greater than 3/5?|2/3|1/2|5/9|4/7|2/3 = 10/15, greater than 3/5 = 9/15. The other options are less than 3/5.
What is 3/4 of 36?|27|9|12|30|One quarter of 36 is 9, and three quarters is 27.
What is 2/5 × 3/4 in simplest form?|3/10|5/9|6/9|2/10|Multiply to get 6/20, then divide the numerator and denominator by two.
How many half-litre bottles can be filled from 3 litres?|6|1½|3|12|Each litre fills two bottles, so three litres fills six.
Which decimal is equal to 3/8?|0.375|0.38|0.625|0.35|Dividing 3 by 8 gives 0.375.
Write 35% as a fraction in simplest form.|7/20|35/10|3/5|7/10|35% is 35/100. Divide both parts by 5.
Find 15% of J$800.|J$120|J$80|J$105|J$680|10% is J$80 and 5% is J$40. Together they make J$120.
A J$1,200 item is reduced by 25%. What is the sale price?|J$900|J$300|J$975|J$1,500|A quarter of J$1,200 is J$300. Subtract it from the original price.
The ratio of red to blue counters is 2:3. There are 25 counters. How many are blue?|15|10|12|20|There are five equal parts of five counters. Blue takes three parts.
Simplify the ratio 18:24.|3:4|2:3|4:3|9:6|Divide both terms by their common factor of six.
A recipe uses 3 cups of flour for 12 buns. How many cups for 20 buns at the same rate?|5|4|6|8|It uses one cup per four buns. Twenty buns need five cups.
Zara read 0.45 of a book. What percentage remains?|55%|45%|0.55%|65%|0.45 is 45%. Subtract 45% from 100%.
Two thirds of a class of 30 handed in work. How many did not?|10|15|20|28|Two thirds is 20 pupils, so ten did not hand it in.
        """),
        ("Measurement and geometry", None, """
On a scale drawing, 1 cm represents 4 m. What real length does 6.5 cm represent?|26 m|16.5 m|24 m|260 m|Multiply 6.5 by the 4 metres represented by each centimetre.
A 24 m wall is drawn using 1 cm for every 3 m. How long is the drawing?|8 cm|7 cm|21 cm|72 cm|Divide the real length by 3 to find the length in centimetres.
A rectangle has perimeter 34 m and length 11 m. What is its width?|6 m|12 m|17 m|23 m|Half the perimeter is 17 m. Removing the length leaves 6 m.
A plot is 12 m long and 8 m wide. What is its area?|96 m²|40 m²|20 m²|80 m²|Multiply the two perpendicular dimensions, 12 and 8.
A 3 m by 2 m corner is removed from a 10 m by 7 m mat. What area remains?|64 m²|66 m²|58 m²|76 m²|The original area is 70 m². Remove 6 m².
Find the volume of a box measuring 8 cm by 5 cm by 3 cm.|120 cm³|40 cm³|79 cm³|128 cm³|Multiply length, width and height: 8 × 5 × 3.
A cuboid has volume 144 cm³ and a base area of 24 cm². Find its height.|6 cm|8 cm|12 cm|120 cm|Volume divided by base area equals height. 144 ÷ 24 = 6.
How much material covers all six faces of a cube with a 4 cm edge?|96 cm²|64 cm²|24 cm²|80 cm²|Each square face covers 16 cm². Multiply by six.
Convert 3.75 metres to centimetres.|375 cm|37.5 cm|3,750 cm|307.5 cm|Multiply metres by 100.
A coach trip takes 2 hours and 35 minutes. How many minutes is that?|155|135|235|150|Two hours is 120 minutes, plus 35.
Training begins at 14:45 and lasts 85 minutes. When does it end?|16:10|15:30|15:55|16:30|Adding 75 minutes reaches 16:00. Add ten more.
Which quadrilateral always has four equal sides and four right angles?|square|rectangle|rhombus|trapezium|Only the square has both properties as part of its definition.
Which solid has two triangular faces and three rectangular faces?|triangular prism|square pyramid|cuboid|tetrahedron|A triangular prism has two triangular ends joined by three rectangles.
How many edges does a cube have?|12|6|8|16|There are four edges on top, four below and four joining them.
A rectangle measuring 9 cm by 4 cm is turned a quarter turn. What happens to its area?|It stays 36 cm².|It becomes 13 cm².|It becomes 26 cm².|It doubles to 72 cm².|A turn changes orientation without changing side lengths.
        """),
        ("Data and applied numeracy", SEEDS, """
What was the total for pak choi across both days?|42|36|39|45|Add the two pak choi entries, 18 and 24.
Which crop or crops had the biggest increase from Monday to Tuesday?|Tomato and sweet pepper tied|Pak choi only|Sweet pepper only|Tomato only|Tomato and sweet pepper each rose by 9 trays; pak choi rose by 6 and lettuce fell.
How many trays were planted on Tuesday?|78|66|72|81|24 + 15 + 21 + 18 = 78.
Which two crops had equal two-day totals?|Pak choi and lettuce|Pak choi and tomato|Tomato and sweet pepper|Lettuce and sweet pepper|Pak choi totals 42 and lettuce also totals 42. Tomato totals 33 and sweet pepper 27.
What fraction of Monday’s total was sweet pepper?|3/22|3/26|1/6|3/11|Monday’s total was 66, so 9/66 simplifies to 3/22.
        """),
        ("Representing and using data", None, """
A stem-and-leaf display uses 4 : 7 to mean 47. What does 5 : 2 mean?|52|25|7|502|The stem gives the tens digit and the leaf the ones digit.
A stem-and-leaf display has the row 3 : 1 1 5 9. How many observations are in the thirties?|4|3|1|11|Each leaf is an observation, including repeated leaves.
Ten pupils travel by bus, six walk and four come by car. What share walk?|3/10|2/5|3/7|1/6|There are 20 pupils. The walking share is 6/20 = 3/10.
A tally record reads 6, 13 and 11 for three choices. What total should a correct frequency table have?|30|24|19|31|A frequency table totals all the category counts. 6 + 13 + 11 = 30.
A shelf has 12 books. Five are adventure stories. How many more adventure books must be added so that exactly half the books are adventure stories?|2|1|3|5|Adding two makes seven adventure books out of fourteen.
One minibus seats 14 people. What is the least number needed for 61 people?|5|4|6|7|Four buses seat 56 and leave five people; five buses are enough.
A water tank contains 60 L. It loses 12.5 L and then gains 8.75 L. How much does it contain?|56.25 L|55.25 L|47.5 L|63.75 L|60 − 12.5 = 47.5, then 47.5 + 8.75 = 56.25.
Two ribbons measure 1.8 m and 95 cm. What is their combined length in centimetres?|275 cm|113 cm|185 cm|2,750 cm|Convert 1.8 m to 180 cm before adding 95 cm.
A shop buys 4 packs of 12 pens. It sells 75% of the pens. How many remain?|12|36|16|24|There are 48 pens. The 25% that remains is one quarter of 48.
Which is the best estimate of 29.8 × 4.9?|150|100|200|250|Round 29.8 to 30 and 4.9 to 5, then multiply to estimate 150.
        """),
    ), seed=610,
)
