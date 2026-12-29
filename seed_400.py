import argparse
import asyncio
import hashlib
import os
from pathlib import Path

import edge_tts
import psycopg
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")

AUDIO_DIR = BASE_DIR / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Format: (word_cs, level, pos, gender, meaning_en, example_cs, example_en)
CURRICULUM_TOPICS = [
    ("Pronouns & Grammar", [
        ("já", "A1", "pron", None, "I", "Já jsem student.", "I am a student."),
        ("ty", "A1", "pron", None, "you (informal)", "Kde bydlíš ty?", "Where do you live?"),
        ("on", "A1", "pron", None, "he", "On pracuje v Praze.", "He works in Prague."),
        ("ona", "A1", "pron", None, "she", "Ona mluví česky.", "She speaks Czech."),
        ("to", "A1", "pron", None, "it / that", "To je dobré.", "That is good."),
        ("my", "A1", "pron", None, "we", "My jdeme domů.", "We are going home."),
        ("vy", "A1", "pron", None, "you (formal/plural)", "Jak se máte vy?", "How are you?"),
        ("oni", "A1", "pron", None, "they", "Oni jsou v práci.", "They are at work."),
        ("můj", "A1", "pron", None, "my / mine", "To je můj bratr.", "That is my brother."),
        ("tvoje", "A1", "pron", None, "your (informal)", "Je to tvoje kniha?", "Is that your book?"),
        ("náš", "A1", "pron", None, "our / ours", "Náš byt je malý.", "Our apartment is small."),
        ("váš", "A1", "pron", None, "your (formal/plural)", "Jaké je vaše jméno?", "What is your name?"),
        ("jeho", "A1", "pron", None, "his", "To je jeho auto.", "That is his car."),
        ("její", "A1", "pron", None, "her / hers", "Její sestra je lékařka.", "Her sister is a doctor."),
        ("jejich", "A1", "pron", None, "their / theirs", "To je jejich dům.", "That is their house."),
        ("tento", "A2", "pron", None, "this", "Tento týden mám čas.", "This week I have time."),
        ("všechno", "A1", "pron", None, "everything / all", "Všechno je v pořádku.", "Everything is fine."),
        ("každý", "A1", "pron", None, "each / every", "Každý den čtu.", "Every day I read."),
        ("jiný", "A2", "adj", None, "other / different", "Mám jiný nápad.", "I have another idea."),
        ("stejný", "A2", "adj", None, "same", "Máme stejný cíl.", "We have the same goal."),
        ("něco", "A1", "pron", None, "something", "Chceš něco k pití?", "Do you want something to drink?"),
        ("nic", "A1", "pron", None, "nothing", "Nic nevím.", "I know nothing."),
        ("někdo", "A2", "pron", None, "someone", "Někdo volá.", "Someone is calling."),
        ("žádný", "A2", "pron", None, "no / none", "Nemám žádný problém.", "I have no problem."),
        ("a", "A1", "conj", None, "and", "Káva a čaj.", "Coffee and tea."),
        ("ale", "A1", "conj", None, "but", "Chci, ale nemůžu.", "I want to, but I cannot."),
        ("nebo", "A1", "conj", None, "or", "Čaj nebo káva?", "Tea or coffee?"),
        ("protože", "A1", "conj", None, "because", "Jdu domů, protože prší.", "I am going home because it is raining."),
        ("když", "A2", "conj", None, "when / if", "Zavolej, když přijdeš.", "Call when you arrive."),
        ("že", "A2", "conj", None, "that", "Myslím, že máš pravdu.", "I think that you are right."),
        ("co", "A1", "pron", None, "what", "Co děláš?", "What are you doing?"),
        ("kdo", "A1", "pron", None, "who", "Kdo je to?", "Who is that?"),
        ("kde", "A1", "adv", None, "where", "Kde je nádraží?", "Where is the station?"),
        ("proč", "A1", "adv", None, "why", "Proč čekáš?", "Why are you waiting?"),
        ("jak", "A1", "adv", None, "how", "Jak se máš?", "How are you?"),
    ]),
    ("Greetings & Politeness", [
        ("dobrý den", "A1", "phrase", None, "hello (formal)", "Dobrý den, jak se máte?", "Hello, how are you?"),
        ("ahoj", "A1", "phrase", None, "hi / bye (informal)", "Ahoj, ráda tě vidím.", "Hi, nice to see you."),
        ("na shledanou", "A1", "phrase", None, "goodbye (formal)", "Děkuji a na shledanou.", "Thank you and goodbye."),
        ("dobré ráno", "A1", "phrase", None, "good morning", "Dobré ráno všem.", "Good morning everyone."),
        ("dobrý večer", "A1", "phrase", None, "good evening", "Dobrý večer, vítejte.", "Good evening, welcome."),
        ("dobrou noc", "A1", "phrase", None, "good night", "Dobrou noc, hezké sny.", "Good night, sweet dreams."),
        ("prosím", "A1", "particle", None, "please / you're welcome", "Jednu vodu, prosím.", "One water, please."),
        ("děkuji", "A1", "verb", None, "thank you", "Děkuji za pomoc.", "Thank you for the help."),
        ("promiňte", "A1", "verb", None, "excuse me / sorry", "Promiňte, můžu se zeptat?", "Excuse me, may I ask?"),
        ("ano", "A1", "particle", None, "yes", "Ano, rozumím.", "Yes, I understand."),
        ("ne", "A1", "particle", None, "no", "Ne, děkuji.", "No, thank you."),
        ("není zač", "A2", "phrase", None, "no problem / don't mention it", "Není zač, rád pomůžu.", "No problem, happy to help."),
        ("těší mě", "A2", "phrase", None, "nice to meet you", "Jsem Jan, těší mě.", "I am Jan, nice to meet you."),
        ("samozřejmě", "A2", "adv", None, "of course", "Samozřejmě, hned to bude.", "Of course, coming right up."),
        ("možná", "A1", "adv", None, "maybe / perhaps", "Možná přijdu zítra.", "Maybe I will come tomorrow."),
        ("určitě", "A2", "adv", None, "certainly / definitely", "To je určitě dobrý nápad.", "That is definitely a good idea."),
        ("omlouvám se", "A2", "phrase", None, "I apologize", "Omlouvám se za zpoždění.", "I apologize for the delay."),
        ("v pořádku", "A1", "phrase", None, "all right / okay", "Všechno je v pořádku.", "Everything is okay."),
        ("dobře", "A1", "adv", None, "well / okay", "Mám se dobře.", "I am doing well."),
        ("tak určitě", "A2", "phrase", None, "sure / definitely", "Tak určitě, souhlasím.", "Sure, I agree."),
    ]),
    ("Numbers", [
        ("nula", "A1", "num", None, "zero", "Je nula stupňů.", "It is zero degrees."),
        ("jeden", "A1", "num", None, "one", "Mám jeden dotaz.", "I have one question."),
        ("dva", "A1", "num", None, "two", "Dva lístky, prosím.", "Two tickets, please."),
        ("tři", "A1", "num", None, "three", "Tři dny v Brně.", "Three days in Brno."),
        ("čtyři", "A1", "num", None, "four", "Čtyři židle u stolu.", "Four chairs at the table."),
        ("pět", "A1", "num", None, "five", "Za pět minut.", "In five minutes."),
        ("šest", "A1", "num", None, "six", "Vstávám v šest.", "I get up at six."),
        ("sedm", "A1", "num", None, "seven", "Sedm dní v týdnu.", "Seven days in a week."),
        ("osm", "A1", "num", None, "eight", "Začínáme v osm.", "We start at eight."),
        ("devět", "A1", "num", None, "nine", "Obchod otevírá v devět.", "The shop opens at nine."),
        ("deset", "A1", "num", None, "ten", "Deset korun.", "Ten crowns."),
        ("jedenáct", "A1", "num", None, "eleven", "Vlak jede v jedenáct.", "The train leaves at eleven."),
        ("dvanáct", "A1", "num", None, "twelve", "Je dvanáct hodin.", "It is twelve o'clock."),
        ("třináct", "A1", "num", None, "thirteen", "Třináct studentů.", "Thirteen students."),
        ("čtrnáct", "A1", "num", None, "fourteen", "Za čtrnáct dní.", "In two weeks."),
        ("patnáct", "A1", "num", None, "fifteen", "Patnáct minut pauza.", "Fifteen-minute break."),
        ("šestnáct", "A1", "num", None, "sixteen", "Je jí šestnáct let.", "She is sixteen years old."),
        ("sedmnáct", "A1", "num", None, "seventeen", "Autobus číslo sedmnáct.", "Bus number seventeen."),
        ("osmnáct", "A1", "num", None, "eighteen", "Osmnáct hodin.", "Eighteen hours."),
        ("devatenáct", "A1", "num", None, "nineteen", "Devatenáct korun.", "Nineteen crowns."),
        ("dvacet", "A1", "num", None, "twenty", "Dvacet minut chůze.", "Twenty minutes on foot."),
        ("třicet", "A1", "num", None, "thirty", "Třicet minut.", "Thirty minutes."),
        ("padesát", "A2", "num", None, "fifty", "Padesát korun.", "Fifty crowns."),
        ("sto", "A2", "num", None, "hundred", "Sto procent.", "One hundred percent."),
        ("tisíc", "A2", "num", None, "thousand", "Tisíc korun.", "One thousand crowns."),
        ("milion", "A2", "num", None, "million", "Praha má přes milion obyvatel.", "Prague has over a million residents."),
        ("první", "A1", "adj", None, "first", "První lekce.", "First lesson."),
        ("druhý", "A1", "adj", None, "second", "Druhé patro.", "Second floor."),
        ("třetí", "A1", "adj", None, "third", "Třetí dveře vlevo.", "Third door on the left."),
        ("poslední", "A1", "adj", None, "last", "Poslední autobus.", "Last bus."),
    ]),
    ("Time & Days", [
        ("čas", "A1", "noun", "ten", "time", "Nemám teď čas.", "I have no time now."),
        ("hodina", "A1", "noun", "ta", "hour / o'clock", "Za hodinu přijdu.", "I will come in an hour."),
        ("minuta", "A1", "noun", "ta", "minute", "Počkejte minutu.", "Wait a minute."),
        ("den", "A1", "noun", "ten", "day", "Dnes je hezký den.", "Today is a nice day."),
        ("týden", "A1", "noun", "ten", "week", "Příští týden jedu pryč.", "Next week I am leaving."),
        ("měsíc", "A1", "noun", "ten", "month", "Každý měsíc platím nájem.", "I pay rent every month."),
        ("rok", "A1", "noun", "ten", "year", "Příští rok bude lépe.", "Next year will be better."),
        ("ráno", "A1", "noun", "to", "morning", "Ráno piju čaj.", "In the morning I drink tea."),
        ("dopoledne", "A2", "adv", None, "late morning", "Dopoledne mám lekci.", "I have a lesson in the morning."),
        ("odpoledne", "A1", "adv", None, "afternoon", "Odpoledne jsem doma.", "I am at home in the afternoon."),
        ("večer", "A1", "adv", None, "evening", "Večer jdu do kina.", "In the evening I go to the cinema."),
        ("noc", "A1", "noun", "ta", "night", "Dobrou noc.", "Good night."),
        ("dnes", "A1", "adv", None, "today", "Dnes prší.", "Today it is raining."),
        ("zítra", "A1", "adv", None, "tomorrow", "Uvidíme se zítra.", "See you tomorrow."),
        ("včera", "A1", "adv", None, "yesterday", "Včera jsem byl v kině.", "Yesterday I was at the cinema."),
        ("teď", "A1", "adv", None, "now", "Musím teď jít.", "I have to go now."),
        ("brzy", "A1", "adv", None, "soon / early", "Přijdu brzy.", "I will come soon."),
        ("pozdě", "A1", "adv", None, "late", "Je už pozdě.", "It is already late."),
        ("později", "A2", "adv", None, "later", "Zavolám ti později.", "I will call you later."),
        ("vždy", "A1", "adv", None, "always", "Vždy chodím včas.", "I always arrive on time."),
        ("často", "A1", "adv", None, "often", "Často vařím doma.", "I often cook at home."),
        ("někdy", "A1", "adv", None, "sometimes", "Někdy jedu vlakem.", "Sometimes I go by train."),
        ("zřídka", "A2", "adv", None, "rarely", "Zřídka piju kávu.", "I rarely drink coffee."),
        ("nikdy", "A1", "adv", None, "never", "Nikdy nelžu.", "I never lie."),
        ("obvykle", "A2", "adv", None, "usually", "Obvykle vstávám v sedm.", "I usually wake up at seven."),
        ("pondělí", "A1", "noun", "to", "Monday", "V pondělí pracuji.", "On Monday I work."),
        ("úterý", "A1", "noun", "to", "Tuesday", "V úterý mám kurz.", "On Tuesday I have a course."),
        ("středa", "A1", "noun", "ta", "Wednesday", "Ve středu jdu plavat.", "On Wednesday I go swimming."),
        ("čtvrtek", "A1", "noun", "ten", "Thursday", "Ve čtvrtek máme poradu.", "On Thursday we have a meeting."),
        ("pátek", "A1", "noun", "ten", "Friday", "V pátek jedu domů.", "On Friday I go home."),
        ("sobota", "A1", "noun", "ta", "Saturday", "V sobotu uklízím.", "On Saturday I clean."),
        ("neděle", "A1", "noun", "ta", "Sunday", "V neděli odpočívám.", "On Sunday I rest."),
        ("víkend", "A1", "noun", "ten", "weekend", "Hezký víkend!", "Have a nice weekend!"),
        ("jaro", "A2", "noun", "to", "spring", "Na jaře všechno kvete.", "In spring everything blooms."),
        ("léto", "A2", "noun", "to", "summer", "V létě je teplo.", "In summer it is warm."),
        ("podzim", "A2", "noun", "ten", "autumn", "Na podzim padá listí.", "In autumn leaves fall."),
        ("zima", "A2", "noun", "ta", "winter", "V zimě sněží.", "In winter it snows."),
    ]),
    ("People & Family", [
        ("rodina", "A1", "noun", "ta", "family", "Moje rodina je velká.", "My family is big."),
        ("rodič", "A1", "noun", "ten", "parent", "Rodiče bydlí v Brně.", "My parents live in Brno."),
        ("matka", "A1", "noun", "ta", "mother", "Moje matka je učitelka.", "My mother is a teacher."),
        ("otec", "A1", "noun", "ten", "father", "Můj otec pracuje v bance.", "My father works in a bank."),
        ("bratr", "A1", "noun", "ten", "brother", "Mám jednoho bratra.", "I have one brother."),
        ("sestra", "A1", "noun", "ta", "sister", "Moje sestra studuje.", "My sister studies."),
        ("dcera", "A1", "noun", "ta", "daughter", "Jejich dcera má pět let.", "Their daughter is five years old."),
        ("syn", "A1", "noun", "ten", "son", "Náš syn hraje fotbal.", "Our son plays football."),
        ("manžel", "A2", "noun", "ten", "husband", "Její manžel je doma.", "Her husband is at home."),
        ("manželka", "A2", "noun", "ta", "wife", "Moje manželka mluví česky.", "My wife speaks Czech."),
        ("strýc", "A2", "noun", "ten", "uncle", "Strýc přijede v neděli.", "Uncle arrives on Sunday."),
        ("dítě", "A1", "noun", "to", "child", "Dítě spí.", "The child is sleeping."),
        ("děti", "A1", "noun", "ony", "children", "Děti jsou ve škole.", "The children are at school."),
        ("muž", "A1", "noun", "ten", "man", "Ten muž čeká venku.", "That man is waiting outside."),
        ("žena", "A1", "noun", "ta", "woman", "Ta žena je z Prahy.", "That woman is from Prague."),
        ("chlapec", "A1", "noun", "ten", "boy", "Chlapec čte knihu.", "The boy is reading a book."),
        ("dívka", "A1", "noun", "ta", "girl", "Dívka zpívá píseň.", "The girl is singing a song."),
        ("člověk", "A1", "noun", "ten", "person", "Je to milý člověk.", "They are a nice person."),
        ("lidé", "A1", "noun", "oni", "people", "Na ulici je hodně lidí.", "There are many people on the street."),
        ("přítel", "A1", "noun", "ten", "friend", "To je můj dobrý přítel.", "That is my good friend."),
        ("přátelé", "A2", "noun", "oni", "friends", "Jdu ven s přáteli.", "I am going out with friends."),
        ("učitel", "A1", "noun", "ten", "teacher", "Učitel mluví jasně.", "The teacher speaks clearly."),
        ("doktor", "A1", "noun", "ten", "doctor", "Musím jít k doktorovi.", "I need to go to the doctor."),
        ("dáma", "A2", "noun", "ta", "lady", "Dáma sedí v parku.", "A lady is sitting in the park."),
        ("kolega", "A2", "noun", "ten", "colleague", "Kolega mi pomohl.", "My colleague helped me."),
        ("jméno", "A1", "noun", "to", "name", "Moje jméno je Anna.", "My name is Anna."),
        ("věk", "A2", "noun", "ten", "age", "Věk není důležitý.", "Age is not important."),
    ]),
    ("Food & Drink", [
        ("jídlo", "A1", "noun", "to", "food / meal", "To jídlo je výborné.", "This food is delicious."),
        ("snídaně", "A1", "noun", "ta", "breakfast", "Snídaně je v osm.", "Breakfast is at eight."),
        ("oběd", "A1", "noun", "ten", "lunch", "Mám oběd ve dvanáct.", "I have lunch at twelve."),
        ("večeře", "A1", "noun", "ta", "dinner", "Večeře bude za chvíli.", "Dinner will be ready soon."),
        ("voda", "A1", "noun", "ta", "water", "Prosím sklenici vody.", "A glass of water, please."),
        ("káva", "A1", "noun", "ta", "coffee", "Dám si kávu s mlékem.", "I will have coffee with milk."),
        ("čaj", "A1", "noun", "ten", "tea", "Horký čaj s citronem.", "Hot tea with lemon."),
        ("mléko", "A1", "noun", "to", "milk", "Potřebuji koupit mléko.", "I need to buy milk."),
        ("džus", "A1", "noun", "ten", "juice", "Pomerančový džus.", "Orange juice."),
        ("pivo", "A1", "noun", "to", "beer", "Jedno pivo, prosím.", "One beer, please."),
        ("chléb", "A1", "noun", "ten", "bread", "Čerstvý chléb.", "Fresh bread."),
        ("máslo", "A1", "noun", "to", "butter", "Chléb s máslem.", "Bread with butter."),
        ("sýr", "A1", "noun", "ten", "cheese", "Mám rád sýr.", "I like cheese."),
        ("vejce", "A1", "noun", "to", "egg", "Dvě vejce na snídani.", "Two eggs for breakfast."),
        ("polévka", "A1", "noun", "ta", "soup", "Teplá polévka.", "Warm soup."),
        ("maso", "A1", "noun", "to", "meat", "Jím maso jen občas.", "I only eat meat occasionally."),
        ("hovězí", "A2", "noun", "to", "beef", "Hovězí guláš.", "Beef goulash."),
        ("vepřové", "A2", "noun", "to", "pork", "Vepřové maso.", "Pork meat."),
        ("kuře", "A1", "noun", "to", "chicken", "Pečené kuře.", "Roast chicken."),
        ("ryba", "A1", "noun", "ta", "fish", "Grilovaná ryba.", "Grilled fish."),
        ("rýže", "A1", "noun", "ta", "rice", "Kuře s rýží.", "Chicken with rice."),
        ("těstoviny", "A2", "noun", "ony", "pasta", "Vařím těstoviny.", "I am cooking pasta."),
        ("salát", "A1", "noun", "ten", "salad", "Zeleninový salát.", "Vegetable salad."),
        ("zelenina", "A1", "noun", "ta", "vegetables", "Čerstvá zelenina.", "Fresh vegetables."),
        ("brambor", "A2", "noun", "ten", "potato", "Vařené brambory.", "Boiled potatoes."),
        ("rajče", "A2", "noun", "to", "tomato", "Červené rajče.", "Red tomato."),
        ("cibule", "A2", "noun", "ta", "onion", "Polévka bez cibule.", "Soup without onion."),
        ("ovoce", "A1", "noun", "to", "fruit", "Jím ovoce každý den.", "I eat fruit every day."),
        ("jablko", "A1", "noun", "to", "apple", "Sladké jablko.", "Sweet apple."),
        ("banán", "A1", "noun", "ten", "banana", "Jeden banán.", "One banana."),
        ("citron", "A1", "noun", "ten", "lemon", "Čaj s citronem.", "Tea with lemon."),
        ("dort", "A1", "noun", "ten", "cake", "Čokoládový dort.", "Chocolate cake."),
        ("cukr", "A1", "noun", "ten", "sugar", "Bez cukru, prosím.", "Without sugar, please."),
        ("sůl", "A1", "noun", "ta", "salt", "Trochu soli.", "A little salt."),
        ("pepř", "A2", "noun", "ten", "pepper", "Sůl a pepř.", "Salt and pepper."),
        ("chuť", "A2", "noun", "ta", "taste", "Dobrou chuť!", "Enjoy your meal!"),
    ]),
    ("Home & Objects", [
        ("dům", "A1", "noun", "ten", "house", "Velký bílý dům.", "A big white house."),
        ("byt", "A1", "noun", "ten", "apartment / flat", "Bydlím v bytě.", "I live in an apartment."),
        ("domov", "A2", "noun", "ten", "home", "Domov je místo, kde je rodina.", "Home is where family is."),
        ("pokoj", "A1", "noun", "ten", "room", "Můj pokoj je světlý.", "My room is bright."),
        ("kuchyně", "A1", "noun", "ta", "kitchen", "Vaříme v kuchyni.", "We cook in the kitchen."),
        ("koupelna", "A1", "noun", "ta", "bathroom", "Koupelna je čistá.", "The bathroom is clean."),
        ("ložnice", "A1", "noun", "ta", "bedroom", "Ložnice je tichá.", "The bedroom is quiet."),
        ("obývací pokoj", "A2", "noun", "ten", "living room", "Televize je v obývacím pokoji.", "The TV is in the living room."),
        ("dveře", "A1", "noun", "ony", "door", "Zavři prosím dveře.", "Please close the door."),
        ("okno", "A1", "noun", "to", "window", "Otevři okno.", "Open the window."),
        ("stěna", "A2", "noun", "ta", "wall", "Obraz visí na stěně.", "A picture hangs on the wall."),
        ("podlaha", "A2", "noun", "ta", "floor", "Dřevěná podlaha.", "Wooden floor."),
        ("postel", "A1", "noun", "ta", "bed", "Pohodlná postel.", "Comfortable bed."),
        ("stůl", "A1", "noun", "ten", "table", "Kniha je na stole.", "The book is on the table."),
        ("židle", "A1", "noun", "ta", "chair", "Sedni si na židli.", "Sit on the chair."),
        ("klíč", "A1", "noun", "ten", "key", "Kde mám klíče?", "Where are my keys?"),
        ("zahrada", "A1", "noun", "ta", "garden", "Sedíme na zahradě.", "We are sitting in the garden."),
        ("krabice", "A2", "noun", "ta", "box", "Malá krabice.", "A small box."),
        ("sklenka", "A2", "noun", "ta", "glass", "Sklenka vody.", "A glass of water."),
        ("kniha", "A1", "noun", "ta", "book", "Čtu dobrou knihu.", "I am reading a good book."),
        ("papír", "A1", "noun", "ten", "paper", "Dej mi list papíru.", "Give me a sheet of paper."),
        ("pero", "A1", "noun", "to", "pen", "Potřebuji pero.", "I need a pen."),
        ("dopis", "A2", "noun", "ten", "letter", "Napsal jsem dopis.", "I wrote a letter."),
        ("obrázek", "A1", "noun", "ten", "picture", "Hezký obrázek.", "A nice picture."),
        ("hodinky", "A2", "noun", "ony", "watch", "Nové hodinky.", "A new watch."),
        ("rádio", "A2", "noun", "to", "radio", "Poslouchám rádio.", "I listen to the radio."),
        ("kolo", "A1", "noun", "to", "bicycle / wheel", "Jezdím na kole.", "I ride a bicycle."),
        ("světlo", "A2", "noun", "to", "light", "Zhasni světlo.", "Turn off the light."),
        ("taška", "A1", "noun", "ta", "bag", "Těžká taška.", "A heavy bag."),
        ("seznam", "A2", "noun", "ten", "list", "Nákupní seznam.", "Shopping list."),
    ]),
    ("City, Travel & Directions", [
        ("město", "A1", "noun", "to", "city / town", "Praha je velké město.", "Prague is a big city."),
        ("vesnice", "A2", "noun", "ta", "village", "Malá vesnice u lesa.", "A small village near the forest."),
        ("ulice", "A1", "noun", "ta", "street", "Bydlím v této ulici.", "I live on this street."),
        ("náměstí", "A2", "noun", "to", "square", "Sejdeme se na náměstí.", "We will meet at the square."),
        ("silnice", "A2", "noun", "ta", "road", "Rovná silnice.", "A straight road."),
        ("budova", "A2", "noun", "ta", "building", "Stará budova.", "An old building."),
        ("centrum", "A1", "noun", "to", "center", "Jedu do centra.", "I am going to the center."),
        ("místo", "A1", "noun", "to", "place", "To je klidné místo.", "That is a quiet place."),
        ("cesta", "A1", "noun", "ta", "way / road / journey", "Šťastnou cestu!", "Have a safe trip!"),
        ("výlet", "A1", "noun", "ten", "trip / excursion", "Jedeme na výlet.", "We are going on a trip."),
        ("auto", "A1", "noun", "to", "car", "Mám nové auto.", "I have a new car."),
        ("vlak", "A1", "noun", "ten", "train", "Vlak jede v deset.", "The train leaves at ten."),
        ("loď", "A2", "noun", "ta", "ship / boat", "Plujeme lodí.", "We sail by boat."),
        ("letadlo", "A2", "noun", "to", "airplane", "Letadlo přistává.", "The plane is landing."),
        ("směr", "A2", "noun", "ten", "direction", "Jaký směr?", "Which direction?"),
        ("vlevo", "A1", "adv", None, "left", "Zahněte vlevo.", "Turn left."),
        ("vpravo", "A1", "adv", None, "right", "Banka je vpravo.", "The bank is on the right."),
        ("rovně", "A1", "adv", None, "straight", "Jděte pořád rovně.", "Go straight ahead."),
        ("blízko", "A1", "adv", None, "near / close", "Je to blízko.", "It is close."),
        ("daleko", "A1", "adv", None, "far", "Není to daleko.", "It is not far."),
        ("sever", "A2", "noun", "ten", "north", "Na severu země.", "In the north of the country."),
        ("jih", "A2", "noun", "ten", "south", "Na jihu je tepleji.", "It is warmer in the south."),
        ("východ", "A2", "noun", "ten", "east", "Slunce vychází na východě.", "The sun rises in the east."),
        ("západ", "A2", "noun", "ten", "west", "Západní Čechy.", "West Bohemia."),
        ("země", "A1", "noun", "ta", "country / land", "Krásná země.", "A beautiful country."),
        ("ostrov", "A2", "noun", "ten", "island", "Dovolená na ostrově.", "Holiday on an island."),
        ("most", "A2", "noun", "ten", "bridge", "Karlův most.", "Charles Bridge."),
        ("kostel", "A2", "noun", "ten", "church", "Starý kostel.", "An old church."),
        ("hotel", "A1", "noun", "ten", "hotel", "Hotel je v centru.", "The hotel is in the center."),
        ("park", "A1", "noun", "ten", "park", "Procházka v parku.", "A walk in the park."),
    ]),
    ("Shopping, Clothes & Money", [
        ("obchod", "A1", "noun", "ten", "shop / store", "Obchod je otevřený.", "The shop is open."),
        ("peníze", "A1", "noun", "ony", "money", "Nemám dost peněz.", "I do not have enough money."),
        ("cena", "A1", "noun", "ta", "price", "Nízká cena.", "Low price."),
        ("dolar", "A2", "noun", "ten", "dollar", "Jeden dolar.", "One dollar."),
        ("koruna", "A1", "noun", "ta", "Czech crown", "Padesát korun.", "Fifty crowns."),
        ("účet", "A2", "noun", "ten", "bill / account", "Prosím účet.", "The bill, please."),
        ("koupit", "A1", "verb", None, "to buy", "Chci koupit chléb.", "I want to buy bread."),
        ("prodat", "A2", "verb", None, "to sell", "Prodávám staré auto.", "I am selling an old car."),
        ("platit", "A1", "verb", None, "to pay", "Platím kartou.", "I pay by card."),
        ("dát", "A1", "verb", None, "to give", "Dej mi ruku.", "Give me your hand."),
        ("vzít", "A1", "verb", None, "to take", "Vezmu si to.", "I will take it."),
        ("oblečení", "A1", "noun", "to", "clothes", "Zimní oblečení.", "Winter clothes."),
        ("oblek", "A2", "noun", "ten", "suit", "Černý oblek.", "Black suit."),
        ("košile", "A2", "noun", "ta", "shirt", "Bílá košile.", "White shirt."),
        ("sukně", "A2", "noun", "ta", "skirt", "Modrá sukně.", "Blue skirt."),
        ("kalhoty", "A2", "noun", "ony", "pants / trousers", "Nové kalhoty.", "New pants."),
        ("šaty", "A2", "noun", "ony", "dress", "Červené šaty.", "Red dress."),
        ("kabát", "A2", "noun", "ten", "coat", "Teplý kabát.", "Warm coat."),
        ("čepice", "A2", "noun", "ta", "hat / cap", "Zimní čepice.", "Winter hat."),
        ("boty", "A1", "noun", "ony", "shoes", "Pohodlné boty.", "Comfortable shoes."),
        ("velikost", "A2", "noun", "ta", "size", "Jaká velikost?", "What size?"),
        ("prsten", "A2", "noun", "ten", "ring", "Zlatý prsten.", "Gold ring."),
        ("zlato", "A2", "noun", "to", "gold", "Čisté zlato.", "Pure gold."),
        ("dárek", "A2", "noun", "ten", "gift / present", "Dárek k narozeninám.", "Birthday gift."),
        ("volný", "A2", "adj", None, "free / available", "Je to místo volné?", "Is this seat free?"),
    ]),
    ("Body, Health & Nature", [
        ("tělo", "A1", "noun", "to", "body", "Zdravé tělo.", "A healthy body."),
        ("hlava", "A1", "noun", "ta", "head", "Bolí mě hlava.", "I have a headache."),
        ("oko", "A1", "noun", "to", "eye", "Modré oči.", "Blue eyes."),
        ("ucho", "A2", "noun", "to", "ear", "Bolí mě ucho.", "My ear hurts."),
        ("nos", "A1", "noun", "ten", "nose", "Studený nos.", "Cold nose."),
        ("pusa", "A1", "noun", "ta", "mouth", "Otevři pusu.", "Open your mouth."),
        ("tvář", "A2", "noun", "ta", "face", "Usměvavá tvář.", "A smiling face."),
        ("ruka", "A1", "noun", "ta", "hand / arm", "Umyj si ruce.", "Wash your hands."),
        ("noha", "A1", "noun", "ta", "leg / foot", "Bolí mě noha.", "My leg hurts."),
        ("prst", "A2", "noun", "ten", "finger", "Deset prstů.", "Ten fingers."),
        ("rameno", "A2", "noun", "to", "shoulder", "Pravé rameno.", "Right shoulder."),
        ("srdce", "A2", "noun", "to", "heart", "Silné srdce.", "Strong heart."),
        ("krev", "A2", "noun", "ta", "blood", "Odběr krve.", "Blood test."),
        ("vlasy", "A1", "noun", "ony", "hair", "Dlouhé vlasy.", "Long hair."),
        ("kůže", "A2", "noun", "ta", "skin", "Citlivá kůže.", "Sensitive skin."),
        ("zdraví", "A2", "noun", "to", "health", "Na zdraví!", "Cheers / to health!"),
        ("slunce", "A1", "noun", "to", "sun", "Svítí slunce.", "The sun is shining."),
        ("měsíc na obloze", "A2", "noun", "ten", "moon", "Dnes svítí měsíc.", "The moon shines tonight."),
        ("hvězda", "A2", "noun", "ta", "star", "Jasná hvězda.", "A bright star."),
        ("nebe", "A1", "noun", "to", "sky", "Modré nebe.", "Blue sky."),
        ("mrak", "A2", "noun", "ten", "cloud", "Bílé mraky.", "White clouds."),
        ("déšť", "A1", "noun", "ten", "rain", "Silný déšť.", "Heavy rain."),
        ("sníh", "A1", "noun", "ten", "snow", "Padá sníh.", "Snow is falling."),
        ("počasí", "A1", "noun", "to", "weather", "Hezké počasí.", "Nice weather."),
        ("strom", "A1", "noun", "ten", "tree", "Vysoký strom.", "A tall tree."),
        ("květina", "A2", "noun", "ta", "flower", "Čerstvá květina.", "A fresh flower."),
        ("tráva", "A2", "noun", "ta", "grass", "Zelená tráva.", "Green grass."),
        ("les", "A1", "noun", "ten", "forest", "Jdeme do lesa.", "We are going to the forest."),
        ("hora", "A1", "noun", "ta", "mountain", "Vysoká hora.", "A high mountain."),
        ("řeka", "A1", "noun", "ta", "river", "Řeka Vltava.", "The Vltava River."),
        ("jezero", "A2", "noun", "to", "lake", "Čisté jezero.", "A clean lake."),
        ("moře", "A1", "noun", "to", "sea", "Jedu k moři.", "I am going to the sea."),
        ("zvíře", "A1", "noun", "to", "animal", "Divoké zvíře.", "A wild animal."),
        ("pes", "A1", "noun", "ten", "dog", "Mám psa.", "I have a dog."),
        ("kočka", "A1", "noun", "ta", "cat", "Malá kočka.", "A small cat."),
        ("kůň", "A2", "noun", "ten", "horse", "Bílý kůň.", "A white horse."),
        ("pták", "A2", "noun", "ten", "bird", "Pták zpívá.", "The bird is singing."),
        ("medvěd", "A2", "noun", "ten", "bear", "Hnědý medvěd.", "A brown bear."),
        ("kráva", "A2", "noun", "ta", "cow", "Kráva na louce.", "A cow in the meadow."),
    ]),
    ("Core Verbs", [
        ("být", "A1", "verb", None, "to be", "Chci být doma.", "I want to be at home."),
        ("mít", "A1", "verb", None, "to have", "Mám čas.", "I have time."),
        ("dělat", "A1", "verb", None, "to do / make", "Co děláš?", "What are you doing?"),
        ("jít", "A1", "verb", None, "to go (on foot)", "Jdu do školy.", "I am going to school."),
        ("přijít", "A1", "verb", None, "to come / arrive", "Přijdu v pět.", "I will come at five."),
        ("odejít", "A2", "verb", None, "to leave", "Musím odejít.", "I have to leave."),
        ("vidět", "A1", "verb", None, "to see", "Vidím tě.", "I see you."),
        ("slyšet", "A1", "verb", None, "to hear", "Slyšíš mě?", "Do you hear me?"),
        ("mluvit", "A1", "verb", None, "to speak / talk", "Mluvím česky.", "I speak Czech."),
        ("říci", "A1", "verb", None, "to say / tell", "Co jsi řekl?", "What did you say?"),
        ("číst", "A1", "verb", None, "to read", "Rád čtu.", "I like to read."),
        ("psát", "A1", "verb", None, "to write", "Píšu e-mail.", "I am writing an email."),
        ("rozumět", "A1", "verb", None, "to understand", "Rozumím dobře.", "I understand well."),
        ("vědět", "A1", "verb", None, "to know (fact)", "Nevím to.", "I do not know that."),
        ("myslet", "A1", "verb", None, "to think", "Myslím na tebe.", "I am thinking of you."),
        ("chtít", "A1", "verb", None, "to want", "Chci kávu.", "I want coffee."),
        ("moct", "A1", "verb", None, "can / to be able to", "Můžu pomoct?", "Can I help?"),
        ("muset", "A1", "verb", None, "must / to have to", "Musím pracovat.", "I have to work."),
        ("jíst", "A1", "verb", None, "to eat", "Jíme spolu.", "We eat together."),
        ("pít", "A1", "verb", None, "to drink", "Piju vodu.", "I drink water."),
        ("spát", "A1", "verb", None, "to sleep", "Dobře spím.", "I sleep well."),
        ("žít", "A1", "verb", None, "to live", "Žiju v Česku.", "I live in Czechia."),
        ("pracovat", "A1", "verb", None, "to work", "Pracuji v kanceláři.", "I work in an office."),
        ("učit se", "A1", "verb", None, "to learn / study", "Učím se česky.", "I am learning Czech."),
        ("začít", "A1", "verb", None, "to start / begin", "Začneme teď.", "We will start now."),
        ("zastavit", "A2", "verb", None, "to stop", "Autobus zastavil.", "The bus stopped."),
        ("otevřít", "A1", "verb", None, "to open", "Otevři dveře.", "Open the door."),
        ("zavřít", "A1", "verb", None, "to close", "Zavři okno.", "Close the window."),
        ("čekat", "A1", "verb", None, "to wait", "Čekám venku.", "I am waiting outside."),
        ("pomoci", "A1", "verb", None, "to help", "Můžete mi pomoci?", "Can you help me?"),
        ("najít", "A1", "verb", None, "to find", "Nemůžu to najít.", "I cannot find it."),
        ("hrát", "A1", "verb", None, "to play", "Hrajeme hru.", "We are playing a game."),
        ("sedět", "A1", "verb", None, "to sit", "Sedím tady.", "I am sitting here."),
        ("stát", "A2", "verb", None, "to stand / cost", "Kolik to stojí?", "How much does it cost?"),
        ("běhat", "A2", "verb", None, "to run", "Ráno běhám.", "I run in the morning."),
        ("plavat", "A2", "verb", None, "to swim", "Umím plavat.", "I can swim."),
        ("létat", "A2", "verb", None, "to fly", "Ptáci létají.", "Birds fly."),
        ("milovat", "A1", "verb", None, "to love", "Miluji hudbu.", "I love music."),
        ("cítit", "A2", "verb", None, "to feel", "Cítím se dobře.", "I feel good."),
        ("pamatovat si", "A2", "verb", None, "to remember", "Pamatuju si to.", "I remember that."),
        ("věřit", "A2", "verb", None, "to believe", "Věřím ti.", "I believe you."),
        ("vrátit se", "A2", "verb", None, "to return", "Brzy se vrátím.", "I will return soon."),
        ("zůstat", "A2", "verb", None, "to stay", "Zůstanu doma.", "I will stay home."),
        ("umýt", "A2", "verb", None, "to wash", "Umyj stůl.", "Wash the table."),
        ("vařit", "A1", "verb", None, "to cook", "Rád vařím.", "I like cooking."),
        ("péct", "A2", "verb", None, "to bake", "Peču dort.", "I am baking a cake."),
        ("ukázat", "A2", "verb", None, "to show", "Ukaž mi cestu.", "Show me the way."),
        ("vysvětlit", "A2", "verb", None, "to explain", "Můžete to vysvětlit?", "Can you explain it?"),
        ("setkat se", "A2", "verb", None, "to meet", "Setkáme se v šest.", "We will meet at six."),
        ("navštívit", "A2", "verb", None, "to visit", "Navštívím babičku.", "I will visit grandma."),
    ]),
    ("Adjectives, Colors & Basics", [
        ("dobrý", "A1", "adj", None, "good", "Dobrý nápad.", "Good idea."),
        ("špatný", "A1", "adj", None, "bad", "Špatné počasí.", "Bad weather."),
        ("velký", "A1", "adj", None, "big / large", "Velký dům.", "A big house."),
        ("malý", "A1", "adj", None, "small", "Malý pes.", "A small dog."),
        ("nový", "A1", "adj", None, "new", "Nová kniha.", "A new book."),
        ("starý", "A1", "adj", None, "old", "Staré město.", "Old town."),
        ("mladý", "A1", "adj", None, "young", "Mladý muž.", "A young man."),
        ("hezký", "A1", "adj", None, "nice / pretty", "Hezký den.", "A nice day."),
        ("krásný", "A1", "adj", None, "beautiful", "Krásný výhled.", "A beautiful view."),
        ("ošklivý", "A2", "adj", None, "ugly", "Ošklivé počasí.", "Ugly weather."),
        ("dlouhý", "A1", "adj", None, "long", "Dlouhá cesta.", "A long way."),
        ("krátký", "A1", "adj", None, "short", "Krátká zpráva.", "A short message."),
        ("vysoký", "A1", "adj", None, "high / tall", "Vysoký strom.", "A tall tree."),
        ("nízký", "A2", "adj", None, "low", "Nízká cena.", "A low price."),
        ("široký", "A2", "adj", None, "wide", "Široká ulice.", "A wide street."),
        ("tenký", "A2", "adj", None, "thin", "Tenký papír.", "Thin paper."),
        ("tlustý", "A2", "adj", None, "thick / fat", "Tlustá kniha.", "A thick book."),
        ("těžký", "A1", "adj", None, "heavy / difficult", "Těžký úkol.", "A difficult task."),
        ("snadný", "A1", "adj", None, "easy", "Snadný test.", "An easy test."),
        ("rychlý", "A1", "adj", None, "fast / quick", "Rychlý vlak.", "A fast train."),
        ("silný", "A2", "adj", None, "strong", "Silný čaj.", "Strong tea."),
        ("plný", "A1", "adj", None, "full", "Plná sklenice.", "A full glass."),
        ("čistý", "A1", "adj", None, "clean", "Čistý pokoj.", "A clean room."),
        ("tichý", "A2", "adj", None, "quiet", "Tichá ulice.", "A quiet street."),
        ("horký", "A1", "adj", None, "hot", "Horká káva.", "Hot coffee."),
        ("teplý", "A1", "adj", None, "warm", "Teplý čaj.", "Warm tea."),
        ("chladný", "A1", "adj", None, "cool / cold", "Chladný den.", "A cool day."),
        ("hladový", "A1", "adj", None, "hungry", "Jsem hladový.", "I am hungry."),
        ("žíznivý", "A1", "adj", None, "thirsty", "Jsem žíznivý.", "I am thirsty."),
        ("šťastný", "A1", "adj", None, "happy", "Jsem šťastný.", "I am happy."),
        ("smutný", "A1", "adj", None, "sad", "Smutný film.", "A sad movie."),
        ("důležitý", "A2", "adj", None, "important", "Důležitá informace.", "Important information."),
        ("zajímavý", "A2", "adj", None, "interesting", "Zajímavý článek.", "An interesting article."),
        ("nudný", "A2", "adj", None, "boring", "Nudný film.", "A boring movie."),
        ("bezpečný", "A2", "adj", None, "safe", "Bezpečné místo.", "A safe place."),
        ("nebezpečný", "A2", "adj", None, "dangerous", "Nebezpečná cesta.", "A dangerous road."),
        ("bílý", "A1", "adj", None, "white", "Bílé tričko.", "A white T-shirt."),
        ("černý", "A1", "adj", None, "black", "Černá káva.", "Black coffee."),
        ("červený", "A1", "adj", None, "red", "Červené jablko.", "A red apple."),
        ("modrý", "A1", "adj", None, "blue", "Modrá obloha.", "Blue sky."),
        ("zelený", "A1", "adj", None, "green", "Zelený čaj.", "Green tea."),
        ("žlutý", "A1", "adj", None, "yellow", "Žlutý banán.", "A yellow banana."),
        ("hnědý", "A1", "adj", None, "brown", "Hnědý stůl.", "A brown table."),
        ("šedý", "A2", "adj", None, "gray", "Šedý kabát.", "A gray coat."),
        ("růžový", "A2", "adj", None, "pink", "Růžová květina.", "A pink flower."),
        ("oranžový", "A2", "adj", None, "orange", "Oranžový džus.", "Orange juice."),
    ]),
]


def build_words() -> list[tuple[str, str, str, str, str | None, str, str, str]]:
    items: list[tuple[str, str, str, str, str | None, str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for topic, entries in CURRICULUM_TOPICS:
        for word_cs, level, pos, gender, meaning_en, ex_cs, ex_en in entries:
            word_norm = word_cs.strip().lower()
            key = (word_norm, level)
            if key in seen:
                continue
            seen.add(key)
            items.append((topic, level, word_cs, pos, gender, meaning_en, ex_cs, ex_en))
    return items


def audio_path_for(text: str) -> Path:
    digest = hashlib.md5(text.strip().lower().encode("utf-8")).hexdigest()[:12]
    return AUDIO_DIR / f"cs_{digest}.mp3"


async def ensure_audio(text: str, retries: int = 2, timeout_s: float = 12.0) -> str | None:
    filepath = audio_path_for(text)
    if filepath.exists() and filepath.stat().st_size > 0:
        return f"/static/audio/{filepath.name}"

    for attempt in range(1, retries + 1):
        try:
            communicate = edge_tts.Communicate(text, "cs-CZ-VlastaNeural")
            await asyncio.wait_for(communicate.save(str(filepath)), timeout=timeout_s)
            if filepath.exists() and filepath.stat().st_size > 0:
                return f"/static/audio/{filepath.name}"
        except Exception as exc:
            if filepath.exists():
                filepath.unlink(missing_ok=True)
            print(f"[audio warn] '{text}' attempt {attempt}/{retries}: {type(exc).__name__}")
            await asyncio.sleep(0.6 * attempt)
    return None


async def main(skip_audio: bool = False):
    if not DATABASE_URL:
        raise RuntimeError("Missing DATABASE_URL in .env")
    words = build_words()
    audio_ok = 0
    audio_fail = 0

    conn = psycopg.connect(DATABASE_URL, connect_timeout=10)
    try:
        conn.execute("ALTER TABLE global_words ADD COLUMN IF NOT EXISTS topic TEXT DEFAULT 'General';")

        # Clean up any legacy synthetic rows if present
        stale_ids = [
            r[0]
            for r in conn.execute(
                """
                SELECT id FROM global_words
                WHERE topic = 'Numbers & Time'
                   OR word_cs LIKE '%%(v kontextu)%%'
                   OR word_cs LIKE '%%#%%'
                """
            ).fetchall()
        ]
        if stale_ids:
            conn.execute("DELETE FROM user_words WHERE word_id = ANY(%s)", (stale_ids,))
            conn.execute("DELETE FROM global_words WHERE id = ANY(%s)", (stale_ids,))

        for topic, level, word_cs, pos, gender, meaning_en, ex_cs, ex_en in words:
            word_norm = word_cs.strip().lower()
            audio_url = None
            if not skip_audio:
                audio_url = await ensure_audio(word_cs)
                if audio_url:
                    audio_ok += 1
                else:
                    audio_fail += 1
                await asyncio.sleep(0.06)
            else:
                fp = audio_path_for(word_cs)
                if fp.exists() and fp.stat().st_size > 0:
                    audio_url = f"/static/audio/{fp.name}"

            conn.execute(
                """
                INSERT INTO global_words
                  (lekce, level, topic, word_cs, word_norm, part_of_speech, gender, meaning_en, example_cs, example_en, audio_url)
                VALUES
                  (1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (word_norm, level) DO UPDATE SET
                  topic = EXCLUDED.topic,
                  part_of_speech = EXCLUDED.part_of_speech,
                  gender = EXCLUDED.gender,
                  meaning_en = EXCLUDED.meaning_en,
                  example_cs = EXCLUDED.example_cs,
                  example_en = EXCLUDED.example_en,
                  audio_url = COALESCE(EXCLUDED.audio_url, global_words.audio_url);
                """,
                (level, topic, word_cs, word_norm, pos, gender, meaning_en, ex_cs, ex_en, audio_url),
            )
        conn.commit()
    finally:
        conn.close()

    print(
        f"Seeded {len(words)} clean Czech words across {len(CURRICULUM_TOPICS)} topics. "
        f"Audio ok={audio_ok}, failed={audio_fail}."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-audio", action="store_true", help="Seed DB without Edge TTS")
    args = parser.parse_args()
    asyncio.run(main(skip_audio=args.skip_audio))