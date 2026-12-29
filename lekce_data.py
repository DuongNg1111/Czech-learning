import random
import re

LEKCE_META = [
    {
        "id": 1,
        "title": "Lekce 1 · Ahoj! & Seznamte se",
        "grammar": "Greetings, být (jsem/jsi/je), nationalities, numbers 0–10",
    },
    {
        "id": 2,
        "title": "Lekce 2 · Kde je...? & Rod podstatných jmen",
        "grammar": "Gender (ten/ta/to), Pluralia tantum, classroom & city objects",
    },
    {
        "id": 3,
        "title": "Lekce 3 · V restauraci & Jídlo a pití",
        "grammar": "Ordering food/drinks, accusative (4th case) basic, prices",
    },
    {
        "id": 4,
        "title": "Lekce 4 · Moje rodina",
        "grammar": "Family members, possessive pronouns (můj/moje/má), adjectives",
    },
    {
        "id": 5,
        "title": "Lekce 5 · Každý den & Čas",
        "grammar": "Daily routine verbs, telling time, days of the week",
    },
]

# (cs, en, gender: m/f/n/pl/None, example_cs)
LEKCE_VOCAB = {
    1: [
        ("ahoj", "hello / hi (informal)", None, "Ahoj, jak se máš?"),
        ("dobrý den", "good day / hello (formal)", None, "Dobrý den, pane doktore."),
        ("na shledanou", "goodbye (formal)", None, "Na shledanou zítra!"),
        ("prosím", "please / here you go", None, "Prosím, kávu."),
        ("děkuji", "thank you", None, "Děkuji mockrát."),
        ("ano", "yes", None, "Ano, jsem student."),
        ("ne", "no", None, "Ne, nejsem Čech."),
        ("jsem", "I am", None, "Jsem z Vietnamu."),
        ("jsi", "you are (informal)", None, "Jsi z Prahy?"),
        ("je", "he/she/it is", None, "To je Petr."),
        ("student", "male student", "m", "Petr je student."),
        ("studentka", "female student", "f", "Anna je studentka."),
        ("učitel", "male teacher", "m", "To je pan učitel."),
        ("učitelka", "female teacher", "f", "Paní učitelka je tady."),
        ("česky", "Czech (language adverb)", None, "Mluvím trochu česky."),
        ("Vietnam", "Vietnam", "m", "Bydlím ve Vietnamu."),
        ("Česká republika", "Czech Republic", "f", "To je Česká republika."),
        ("jak se jmenujete", "what is your name (formal)", None, "Jak se jmenujete?"),
    ],
    2: [
        # Masculine (ÚJOP + exceptions)
        ("student", "male student", "m", "Ten student je z Brna."),
        ("kamarád", "male friend", "m", "Petr je můj kamarád."),
        ("kluk", "boy", "m", "Ten kluk čte."),
        ("muž", "man", "m", "Ten muž pracuje."),
        ("učitel", "male teacher", "m", "Náš učitel je milý."),
        ("dům", "house", "m", "Ten dům je velký."),
        ("slovník", "dictionary", "m", "Máš český slovník?"),
        ("obraz", "painting / picture", "m", "Na stěně je obraz."),
        ("sešit", "notebook", "m", "Otevři sešit."),
        ("stůl", "table", "m", "Kniha je na stole."),
        ("pokoj", "room", "m", "Můj pokoj je malý."),
        ("kabát", "coat", "m", "To je teplý kabát."),
        ("policista", "policeman (exception -a)", "m", "Ten policista pomáhá."),
        ("předseda", "chairman (exception -a)", "m", "Pan předseda mluví."),
        # Feminine (ÚJOP + exceptions)
        ("studentka", "female student", "f", "Ta studentka mluví česky."),
        ("kamarádka", "female friend", "f", "To je moje kamarádka."),
        ("holka", "girl", "f", "Ta holka je v Praze."),
        ("žena", "woman", "f", "Ta žena pracuje v bance."),
        ("učitelka", "female teacher", "f", "Ta učitelka učí česky."),
        ("škola", "school", "f", "Jdu do školy."),
        ("pošta", "post office", "f", "Pošta je blízko."),
        ("lampa", "lamp", "f", "Ta lampa je nová."),
        ("kniha", "book", "f", "Čtu dobrou knihu."),
        ("učebnice", "textbook", "f", "Máme novou učebnici."),
        ("židle", "chair", "f", "To je pohodlná židle."),
        ("televize", "TV / television", "f", "Ta televize je velká."),
        ("postel", "bed (consonant ending)", "f", "Ta postel je měkká."),
        ("skříň", "wardrobe (consonant ending)", "f", "Kabát je ve skříni."),
        ("kancelář", "office (consonant ending)", "f", "Kancelář je v patře."),
        ("kolej", "dormitory (consonant ending)", "f", "Bydlím na koleji."),
        # Neuter (ÚJOP)
        ("město", "city / town", "n", "Praha je krásné město."),
        ("okno", "window", "n", "To okno je otevřené."),
        ("rádio", "radio", "n", "To rádio hraje."),
        ("auto", "car", "n", "Máme nové auto."),
        ("kolo", "bicycle", "n", "To kolo je rychlé."),
        ("pero", "pen", "n", "To pero píše dobře."),
        ("náměstí", "square", "n", "Sejdeme se na náměstí."),
        ("nádraží", "train station", "n", "Nádraží je vlevo."),
        ("slunce", "sun", "n", "Svítí slunce."),
        ("moře", "sea", "n", "Jedeme k moři."),
        ("vejce", "egg", "n", "To vejce je čerstvé."),
        ("kuře", "chicken meat", "n", "K obědu je kuře."),
        # Pluralia tantum (ÚJOP)
        ("boty", "shoes", "pl", "Mám nové boty."),
        ("šaty", "dress", "pl", "To jsou hezké šaty."),
        ("kalhoty", "trousers / pants", "pl", "Kupuji černé kalhoty."),
        ("ponožky", "socks", "pl", "Kde mám ponožky?"),
        ("džíny", "jeans", "pl", "Nosím modré džíny."),
        ("tepláky", "sweatpants", "pl", "Doma nosím tepláky."),
        ("plavky", "swimwear", "pl", "Máš plavky?"),
        ("šortky", "shorts", "pl", "V létě nosím šortky."),
        ("prázdniny", "summer holidays", "pl", "Těším se na prázdniny."),
        ("rukavice", "gloves", "pl", "V zimě nosím rukavice."),
        ("brýle", "glasses", "pl", "Kde mám brýle?"),
        ("dveře", "door", "pl", "Zavři dveře."),
        ("lyže", "skis", "pl", "Jedeme na hory s lyžemi."),
        ("Vánoce", "Christmas", "pl", "Na Vánoce jsme doma."),
        ("Velikonoce", "Easter", "pl", "Slavíme Velikonoce."),
    ],
    3: [
        ("káva", "coffee", "f", "Dám si jednu kávu."),
        ("čaj", "tea", "m", "Prosím jeden čaj."),
        ("voda", "water", "f", "Chci neperlivou vodu."),
        ("pivo", "beer", "n", "Jedno pivo, prosím."),
        ("polévka", "soup", "f", "Denní polévka je výborná."),
        ("chléb", "bread", "m", "Kupuji čerstvý chléb."),
        ("sýr", "cheese", "m", "Dám si chléb a sýr."),
        ("jídlo", "food / meal", "n", "To jídlo je dobré."),
        ("restaurace", "restaurant", "f", "Jsme v restauraci."),
        ("kavárna", "café", "f", "Čekám v kavárně."),
        ("účet", "bill / check", "m", "Prosím, účet."),
        ("kolik to stojí", "how much does it cost", None, "Kolik to stojí?"),
        ("dám si", "I will have", None, "Dám si kávu a vodu."),
        ("zaplatím kartou", "I will pay by card", None, "Zaplatím kartou."),
    ],
    4: [
        ("rodina", "family", "f", "Moje rodina je velká."),
        ("matka", "mother", "f", "To je moje matka."),
        ("otec", "father", "m", "Můj otec pracuje."),
        ("bratr", "brother", "m", "Mám jednoho bratra."),
        ("sestra", "sister", "f", "Moje sestra studuje."),
        ("dědeček", "grandfather", "m", "Dědeček bydlí v Brně."),
        ("babička", "grandmother", "f", "Babička vaří skvěle."),
        ("manžel", "husband", "m", "To je její manžel."),
        ("manželka", "wife", "f", "Jeho manželka je lékařka."),
        ("dítě", "child", "n", "To dítě si hraje."),
        ("můj", "my (masculine)", None, "To je můj bratr."),
        ("moje", "my (feminine/neuter)", None, "To je moje sestra."),
        ("velký", "big", None, "Máme velký dům."),
        ("malý", "small", None, "Můj pokoj je malý."),
    ],
    5: [
        ("ráno", "in the morning", None, "Ráno piju kávu."),
        ("odpoledne", "in the afternoon", None, "Odpoledne pracuji."),
        ("večer", "in the evening", None, "Večer čtu knihu."),
        ("pondělí", "Monday", "n", "V pondělí mám školu."),
        ("úterý", "Tuesday", "n", "V úterý jdu do práce."),
        ("středa", "Wednesday", "f", "Ve středu sportuji."),
        ("čtvrtek", "Thursday", "m", "Ve čtvrtek máme test."),
        ("pátek", "Friday", "m", "V pátek odpočívám."),
        ("sobota", "Saturday", "f", "V sobotu jedu na výlet."),
        ("neděle", "Sunday", "f", "V neděli vařím oběd."),
        ("vstávat", "to wake up / get up", None, "Vstávám v sedm hodin."),
        ("pracovat", "to work", None, "Pracuji v kanceláři."),
        ("studovat", "to study", None, "Studuji češtinu."),
        ("jít spát", "to go to sleep", None, "Chodím spát v jedenáct."),
    ],
}

GENDER_LABEL = {
    "m": "Ten (masculine)",
    "f": "Ta (feminine)",
    "n": "To (neuter)",
    "pl": "Ty / Pluralia tantum",
}

REWRITE_BANK = {
    1: [
        ("Change to negative: Jsem student.", "nejsem", "Nejsem student."),
        ("Translate EN → CS: Hello, my name is Petr.", "jmenuji se", "Ahoj, jmenuji se Petr."),
        ("Change to formal 'vy': Jak se jmenuješ?", "jmenujete", "Jak se jmenujete?"),
        ("Translate EN → CS: Thank you very much.", "děkuji", "Děkuji mockrát."),
        ("Translate EN → CS: I am from Vietnam.", "z Vietnamu", "Jsem z Vietnamu."),
        ("Translate EN → CS: Good day, please.", "dobrý den", "Dobrý den, prosím."),
    ],
    2: [
        ("Add the right demonstrative (ten/ta/to): ___ student", "masculine", "Ten student"),
        ("Add the right demonstrative (ten/ta/to): ___ kniha", "feminine", "Ta kniha"),
        ("Add the right demonstrative (ten/ta/to): ___ okno", "neuter", "To okno"),
        ("Add the right demonstrative (ten/ta/to): ___ město", "neuter", "To město"),
        ("Add the right demonstrative (ten/ta/to): ___ škola", "feminine", "Ta škola"),
        ("Translate EN → CS: I have new shoes.", "plural", "Mám nové boty."),
    ],
    3: [
        ("Translate EN → CS: I will have one coffee.", "dám si", "Dám si jednu kávu."),
        ("Translate EN → CS: How much does it cost?", "kolik", "Kolik to stojí?"),
        ("Translate EN → CS: The bill, please.", "účet", "Prosím, účet."),
        ("Translate EN → CS: I will pay by card.", "kartou", "Zaplatím kartou."),
        ("Rewrite with 'vodu': Chci (voda).", "4th case", "Chci vodu."),
        ("Translate EN → CS: One tea, please.", "čaj", "Jeden čaj, prosím."),
    ],
    4: [
        ("Fill můj/moje: ___ bratr studuje.", "masculine", "Můj bratr studuje."),
        ("Fill můj/moje: ___ sestra je v Praze.", "feminine", "Moje sestra je v Praze."),
        ("Translate EN → CS: My family is big.", "rodina", "Moje rodina je velká."),
        ("Translate EN → CS: I have one brother.", "bratra", "Mám jednoho bratra."),
        ("Change to negative: Mám sestru.", "nemám", "Nemám sestru."),
        ("Translate EN → CS: That is my father.", "otec", "To je můj otec."),
    ],
    5: [
        ("Translate EN → CS: I wake up at seven o'clock.", "vstávám", "Vstávám v sedm hodin."),
        ("Translate EN → CS: In the morning I drink coffee.", "ráno", "Ráno piju kávu."),
        ("Translate EN → CS: In the evening I read a book.", "večer", "Večer čtu knihu."),
        ("Translate EN → CS: On Monday I have school.", "pondělí", "V pondělí mám školu."),
        ("Change to negative: Pracuji v sobotu.", "nepracuji", "Nepracuji v sobotu."),
        ("Translate EN → CS: I study Czech.", "češtinu", "Studuji češtinu."),
    ],
}

LISTENING_BANK = {
    1: [
        {
            "id": 1,
            "title": "Listening 1 · Seznamte se",
            "sentences": [
                {"cs": "Dobrý den. Jmenuji se Anna.", "en": "Good day. My name is Anna."},
                {"cs": "Jsem studentka z Vietnamu.", "en": "I am a female student from Vietnam."},
                {"cs": "Ahoj, jak se jmenuješ?", "en": "Hi, what is your name?"},
                {"cs": "Jsem Petr, těší mě.", "en": "I am Petr, nice to meet you."},
            ],
            "questions": [
                {"qid": "l1_p1_q1", "prompt": "Where is Anna from?", "options": ["Vietnam", "Czech Republic", "Slovakia", "Poland"], "answer": "Vietnam", "explanation": "Anna says: Jsem studentka z Vietnamu."},
                {"qid": "l1_p1_q2", "prompt": "What is the man's name?", "options": ["Petr", "Pavel", "Jan", "Tomáš"], "answer": "Petr", "explanation": "He says: Jsem Petr."},
                {"qid": "l1_p1_q3", "prompt": "Which greeting is informal?", "options": ["Ahoj", "Dobrý den", "Na shledanou", "Prosím"], "answer": "Ahoj", "explanation": "Ahoj is informal hi/hello."},
                {"qid": "l1_p1_q4", "prompt": "What does 'těší mě' mean?", "options": ["Nice to meet you", "See you tomorrow", "No problem", "Excuse me"], "answer": "Nice to meet you", "explanation": "Těší mě = pleased to meet you."},
                {"qid": "l1_p1_q5", "prompt": "What is Anna's role?", "options": ["Female student", "Teacher", "Doctor", "Waitress"], "answer": "Female student", "explanation": "Studentka = female student."},
            ],
        },
        {
            "id": 2,
            "title": "Listening 2 · Odkud jste?",
            "sentences": [
                {"cs": "Dobrý den, odkud jste?", "en": "Good day, where are you from?"},
                {"cs": "Jsem z Prahy, ale teď bydlím v Brně.", "en": "I am from Prague, but now I live in Brno."},
                {"cs": "Mluvíte česky?", "en": "Do you speak Czech?"},
                {"cs": "Ano, mluvím trochu česky.", "en": "Yes, I speak a little Czech."},
            ],
            "questions": [
                {"qid": "l1_p2_q1", "prompt": "Where is the speaker originally from?", "options": ["Prague", "Brno", "Ostrava", "Plzeň"], "answer": "Prague", "explanation": "Jsem z Prahy."},
                {"qid": "l1_p2_q2", "prompt": "Where does the speaker live now?", "options": ["Brno", "Prague", "Vienna", "Hanoi"], "answer": "Brno", "explanation": "Teď bydlím v Brně."},
                {"qid": "l1_p2_q3", "prompt": "How well does the speaker speak Czech?", "options": ["A little", "Fluently", "Not at all", "Native level"], "answer": "A little", "explanation": "Mluvím trochu česky."},
                {"qid": "l1_p2_q4", "prompt": "What does 'odkud jste' ask?", "options": ["Where are you from", "How old are you", "What is your job", "What time is it"], "answer": "Where are you from", "explanation": "Odkud = from where."},
                {"qid": "l1_p2_q5", "prompt": "What does 'teď' mean?", "options": ["Now", "Yesterday", "Always", "Never"], "answer": "Now", "explanation": "Teď = now."},
            ],
        },
        {
            "id": 3,
            "title": "Listening 3 · Ve třídě",
            "sentences": [
                {"cs": "To je pan učitel Novák.", "en": "This is Mr. Novák, the teacher."},
                {"cs": "On učí česky.", "en": "He teaches Czech."},
                {"cs": "Tady je studentka Marie.", "en": "Here is the student Marie."},
                {"cs": "Ano, děkuji, prosím.", "en": "Yes, thank you, please."},
            ],
            "questions": [
                {"qid": "l1_p3_q1", "prompt": "Who is Mr. Novák?", "options": ["Teacher", "Student", "Driver", "Cook"], "answer": "Teacher", "explanation": "Pan učitel Novák."},
                {"qid": "l1_p3_q2", "prompt": "What does he teach?", "options": ["Czech", "English", "Math", "History"], "answer": "Czech", "explanation": "On učí česky."},
                {"qid": "l1_p3_q3", "prompt": "Who is Marie?", "options": ["A student", "A receptionist", "A guide", "A baker"], "answer": "A student", "explanation": "Studentka Marie."},
                {"qid": "l1_p3_q4", "prompt": "What does 'děkuji' mean?", "options": ["Thank you", "Sorry", "Hello", "Goodbye"], "answer": "Thank you", "explanation": "Děkuji = thank you."},
                {"qid": "l1_p3_q5", "prompt": "What does 'tady' mean?", "options": ["Here", "There", "Outside", "Home"], "answer": "Here", "explanation": "Tady = here."},
            ],
        },
        {
            "id": 4,
            "title": "Listening 4 · Ano nebo ne?",
            "sentences": [
                {"cs": "Jsi Čech?", "en": "Are you Czech?"},
                {"cs": "Ne, nejsem Čech, jsem Vietnamec.", "en": "No, I am not Czech, I am Vietnamese."},
                {"cs": "A ty jsi student?", "en": "And are you a student?"},
                {"cs": "Ano, jsem student.", "en": "Yes, I am a student."},
            ],
            "questions": [
                {"qid": "l1_p4_q1", "prompt": "Is the first speaker Czech?", "options": ["No", "Yes", "Not mentioned", "Maybe"], "answer": "No", "explanation": "Ne, nejsem Čech."},
                {"qid": "l1_p4_q2", "prompt": "What is the negative of 'jsem'?", "options": ["nejsem", "nejsi", "není", "nejsme"], "answer": "nejsem", "explanation": "Já jsem → já nejsem."},
                {"qid": "l1_p4_q3", "prompt": "Is the second speaker a student?", "options": ["Yes", "No", "A teacher", "Retired"], "answer": "Yes", "explanation": "Ano, jsem student."},
                {"qid": "l1_p4_q4", "prompt": "Which pronoun is informal 'you'?", "options": ["ty", "vy", "oni", "my"], "answer": "ty", "explanation": "Jsi / ty is informal."},
                {"qid": "l1_p4_q5", "prompt": "What does 'ne' mean?", "options": ["No", "Yes", "Please", "Thanks"], "answer": "No", "explanation": "Ne = no."},
            ],
        },
        {
            "id": 5,
            "title": "Listening 5 · Na shledanou",
            "sentences": [
                {"cs": "Dobrý den, jak se máte?", "en": "Good day, how are you?"},
                {"cs": "Děkuji, dobře.", "en": "Thank you, well."},
                {"cs": "Na shledanou zítra!", "en": "Goodbye until tomorrow!"},
                {"cs": "Ahoj, měj se hezky!", "en": "Bye, take care!"},
            ],
            "questions": [
                {"qid": "l1_p5_q1", "prompt": "How is the person doing?", "options": ["Well", "Sick", "Tired", "Angry"], "answer": "Well", "explanation": "Děkuji, dobře."},
                {"qid": "l1_p5_q2", "prompt": "When will they meet again?", "options": ["Tomorrow", "Next year", "Tonight", "Never"], "answer": "Tomorrow", "explanation": "Zítra = tomorrow."},
                {"qid": "l1_p5_q3", "prompt": "Which phrase is formal goodbye?", "options": ["Na shledanou", "Ahoj", "Čau", "Prosím"], "answer": "Na shledanou", "explanation": "Na shledanou is standard/formal goodbye."},
                {"qid": "l1_p5_q4", "prompt": "'Jak se máte?' is used for:", "options": ["Formal / plural you", "Only children", "Objects", "Places"], "answer": "Formal / plural you", "explanation": "Máte matches vy."},
                {"qid": "l1_p5_q5", "prompt": "What does 'hezky' roughly convey here?", "options": ["Nicely / well", "Quickly", "Loudly", "Late"], "answer": "Nicely / well", "explanation": "Měj se hezky = take care."},
            ],
        },
    ],
    2: [
        {
            "id": i,
            "title": f"Listening 2.{i} · Rod podstatných jmen",
            "sentences": [
                {"cs": "Na stole je slovník a sešit.", "en": "On the table is a dictionary and a notebook."},
                {"cs": "Vedle okna stojí lampa a židle.", "en": "Next to the window stands a lamp and a chair."},
                {"cs": "Kde mám brýle a boty?", "en": "Where do I have my glasses and shoes?"},
                {"cs": "To je hezké město.", "en": "That is a nice city."},
            ],
            "questions": [
                {"qid": f"l2_p{i}_q1", "prompt": "What is on the table?", "options": ["slovník a sešit", "boty a kalhoty", "auto a kolo", "káva a čaj"], "answer": "slovník a sešit", "explanation": "Na stole je slovník a sešit."},
                {"qid": f"l2_p{i}_q2", "prompt": "Which pair is pluralia tantum?", "options": ["brýle a boty", "okno a stůl", "kniha a lampa", "dům a pokoj"], "answer": "brýle a boty", "explanation": "Brýle and boty are plural."},
                {"qid": f"l2_p{i}_q3", "prompt": "What is next to the window?", "options": ["lampa a židle", "obraz a televize", "postel a skříň", "nádraží"], "answer": "lampa a židle", "explanation": "Vedle okna stojí lampa a židle."},
                {"qid": f"l2_p{i}_q4", "prompt": "Gender of 'město'?", "options": ["To (neuter)", "Ten (masculine)", "Ta (feminine)", "Pluralia tantum"], "answer": "To (neuter)", "explanation": "Město is neuter."},
                {"qid": f"l2_p{i}_q5", "prompt": "Gender of 'lampa'?", "options": ["Ta (feminine)", "Ten (masculine)", "To (neuter)", "Pluralia tantum"], "answer": "Ta (feminine)", "explanation": "Lampa is feminine."},
            ],
        }
        for i in range(1, 6)
    ],
    3: [
        {
            "id": i,
            "title": f"Listening 3.{i} · V restauraci",
            "sentences": [
                {"cs": "Dobrý den, dám si jednu kávu.", "en": "Good day, I will have one coffee."},
                {"cs": "Prosím ještě vodu a polévku.", "en": "Please also water and soup."},
                {"cs": "Kolik to stojí?", "en": "How much does it cost?"},
                {"cs": "Zaplatím kartou, děkuji.", "en": "I will pay by card, thank you."},
            ],
            "questions": [
                {"qid": f"l3_p{i}_q1", "prompt": "What drink does the guest order first?", "options": ["káva", "pivo", "čaj", "džus"], "answer": "káva", "explanation": "Dám si jednu kávu."},
                {"qid": f"l3_p{i}_q2", "prompt": "What else is requested?", "options": ["vodu a polévku", "chléb a sýr", "zmrzlinu", "víno"], "answer": "vodu a polévku", "explanation": "Ještě vodu a polévku."},
                {"qid": f"l3_p{i}_q3", "prompt": "How will the guest pay?", "options": ["By card", "By check", "In gold", "Tomorrow"], "answer": "By card", "explanation": "Zaplatím kartou."},
                {"qid": f"l3_p{i}_q4", "prompt": "'Kolik to stojí?' means:", "options": ["How much does it cost?", "Where is the exit?", "Are you open?", "What is your name?"], "answer": "How much does it cost?", "explanation": "Stát = to cost."},
                {"qid": f"l3_p{i}_q5", "prompt": "Case of 'jednu kávu'?", "options": ["Accusative (4th)", "Nominative (1st)", "Locative (6th)", "Instrumental (7th)"], "answer": "Accusative (4th)", "explanation": "Direct object after dám si."},
            ],
        }
        for i in range(1, 6)
    ],
    4: [
        {
            "id": i,
            "title": f"Listening 4.{i} · Moje rodina",
            "sentences": [
                {"cs": "Moje rodina je velká.", "en": "My family is big."},
                {"cs": "Můj otec pracuje a matka vaří.", "en": "My father works and mother cooks."},
                {"cs": "Mám jednoho bratra a sestru.", "en": "I have one brother and a sister."},
                {"cs": "Babička bydlí v Praze.", "en": "Grandmother lives in Prague."},
            ],
            "questions": [
                {"qid": f"l4_p{i}_q1", "prompt": "How is the family described?", "options": ["Big", "Small", "Far away", "Quiet"], "answer": "Big", "explanation": "Moje rodina je velká."},
                {"qid": f"l4_p{i}_q2", "prompt": "What does the mother do?", "options": ["Cooks", "Drives", "Teaches", "Sleeps"], "answer": "Cooks", "explanation": "Matka vaří."},
                {"qid": f"l4_p{i}_q3", "prompt": "Where does grandmother live?", "options": ["Prague", "Brno", "Olomouc", "Liberec"], "answer": "Prague", "explanation": "Babička bydlí v Praze."},
                {"qid": f"l4_p{i}_q4", "prompt": "Possessive for masculine 'otec'?", "options": ["můj", "moje", "mojí", "naše"], "answer": "můj", "explanation": "Můj otec."},
                {"qid": f"l4_p{i}_q5", "prompt": "Possessive for feminine 'rodina'?", "options": ["moje", "můj", "svůj", "jejich"], "answer": "moje", "explanation": "Moje rodina."},
            ],
        }
        for i in range(1, 6)
    ],
    5: [
        {
            "id": i,
            "title": f"Listening 5.{i} · Každý den",
            "sentences": [
                {"cs": "Ráno vstávám v sedm hodin.", "en": "In the morning I wake up at seven."},
                {"cs": "Odpoledne studuji a pracuji.", "en": "In the afternoon I study and work."},
                {"cs": "Večer čtu knihu.", "en": "In the evening I read a book."},
                {"cs": "V sobotu nepracuji.", "en": "On Saturday I do not work."},
            ],
            "questions": [
                {"qid": f"l5_p{i}_q1", "prompt": "What time does the speaker wake up?", "options": ["7:00", "6:00", "8:00", "9:00"], "answer": "7:00", "explanation": "V sedm hodin."},
                {"qid": f"l5_p{i}_q2", "prompt": "What happens in the evening?", "options": ["Reading a book", "Cooking lunch", "Going to school", "Shopping"], "answer": "Reading a book", "explanation": "Večer čtu knihu."},
                {"qid": f"l5_p{i}_q3", "prompt": "What does the speaker do on Saturday?", "options": ["Does not work", "Has a test", "Travels abroad", "Cleans"], "answer": "Does not work", "explanation": "V sobotu nepracuji."},
                {"qid": f"l5_p{i}_q4", "prompt": "'Odpoledne' means:", "options": ["Afternoon", "Morning", "Midnight", "Dawn"], "answer": "Afternoon", "explanation": "Odpoledne = afternoon."},
                {"qid": f"l5_p{i}_q5", "prompt": "Negative of 'pracuji'?", "options": ["nepracuji", "nejsem", "nečtu", "nevstávám"], "answer": "nepracuji", "explanation": "Prefix ne-."},
            ],
        }
        for i in range(1, 6)
    ],
}


def _pick_options(rng, pool, answer, k=4):
    others = [x for x in dict.fromkeys(pool) if x.lower() != answer.lower()]
    opts = rng.sample(others, min(k - 1, len(others))) + [answer]
    rng.shuffle(opts)
    return opts


def build_lekce_sets(lekce_id: int) -> list[dict]:
    """Return 8 distinct exercise sets for a given Lekce (1-5)."""
    vocab = LEKCE_VOCAB.get(lekce_id, LEKCE_VOCAB[1])
    rng = random.Random(5000 + lekce_id * 100)
    cs_all = [w[0] for w in vocab]
    en_all = [w[1] for w in vocab]

    gendered = [w for w in vocab if w[2] in ("m", "f", "n", "pl")]
    if len(gendered) < 4:
        gendered = [w for w in LEKCE_VOCAB[2] if w[2] in ("m", "f", "n", "pl")]

    deck = rng.sample(vocab, len(vocab))
    size = -(-len(deck) // 3)
    part1, part2, part3 = deck[:size], deck[size:2 * size], deck[2 * size:]

    sets = []

    # 1. Translate EN -> CS
    s1_q = []
    for i, w in enumerate(part1, start=1):
        s1_q.append({
            "qid": f"l{lekce_id}_s1_q{i}",
            "prompt": f"Translate EN → CS: {w[1]}",
            "options": _pick_options(rng, cs_all, w[0]),
            "answer": w[0],
            "explanation": f"{w[0]} = {w[1]} ({w[3]})",
        })
    sets.append({"id": 1, "kind": "mcq", "title": "01 · Translate EN → CS", "desc": "Choose the right Czech word.", "questions": s1_q})

    # 2. Translate CS -> EN
    s2_q = []
    for i, w in enumerate(part2, start=1):
        s2_q.append({
            "qid": f"l{lekce_id}_s2_q{i}",
            "prompt": f"Translate CS → EN: {w[0]}",
            "options": _pick_options(rng, en_all, w[1]),
            "answer": w[1],
            "explanation": f"{w[0]} means '{w[1]}'.",
        })
    sets.append({"id": 2, "kind": "mcq", "title": "02 · Translate CS → EN", "desc": "Choose the English meaning.", "questions": s2_q})

    # 3. Gender drill
    s3_q = []
    for i, w in enumerate(rng.sample(gendered, min(10, len(gendered))), start=1):
        ans = GENDER_LABEL[w[2]]
        s3_q.append({
            "qid": f"l{lekce_id}_s3_q{i}",
            "prompt": f"What gender is '{w[0]}'?",
            "options": list(GENDER_LABEL.values()),
            "answer": ans,
            "explanation": f"'{w[0]}' ({w[1]}) is {ans}.",
        })
    sets.append({"id": 3, "kind": "mcq", "title": "03 · Gender Drill (ten/ta/to/pl)", "desc": "Practice masculine, feminine, neuter & plural.", "questions": s3_q})

    # 4. Gender Reverse
    s4_q = []
    for i, target in enumerate(rng.sample(gendered, min(8, len(gendered))), start=1):
        g_key = target[2]
        wrong_pool = [w[0] for w in gendered if w[2] != g_key]
        opts = rng.sample(wrong_pool, min(3, len(wrong_pool))) + [target[0]]
        rng.shuffle(opts)
        s4_q.append({
            "qid": f"l{lekce_id}_s4_q{i}",
            "prompt": f"Which word is {GENDER_LABEL[g_key]}?",
            "options": opts,
            "answer": target[0],
            "explanation": f"{target[0]} ({target[1]}) is {GENDER_LABEL[g_key]}.",
        })
    sets.append({"id": 4, "kind": "mcq", "title": "04 · Pick the Right Gender", "desc": "Spot the noun that matches the gender.", "questions": s4_q})

    # 5. Fill in the blank
    # Only use words that really appear inside a longer example sentence
    fill = []
    for w in vocab:
        m = re.search(rf"(?<!\w){re.escape(w[0])}(?!\w)", w[3], re.IGNORECASE)
        if m and any(c.isalpha() for c in w[3][:m.start()] + w[3][m.end():]):
            fill.append((w, m))

    s5_q = []
    for i, (w, m) in enumerate(rng.sample(fill, min(8, len(fill))), start=1):
        # Wrong choices are the same kind of word (noun with noun, phrase with phrase)
        similar = [
            x[0] for x in vocab
            if x[0] != w[0] and bool(x[2]) == bool(w[2]) and (" " in x[0]) == (" " in w[0])
        ]
        if len(similar) < 3:
            similar = [x for x in cs_all if x != w[0]]
        options = _pick_options(rng, similar + [w[0]], w[0])
        answer = w[0]
        if m.start() == 0:
            options = [o[:1].upper() + o[1:] for o in options]
            answer = answer[:1].upper() + answer[1:]
        s5_q.append({
            "qid": f"l{lekce_id}_s5_q{i}",
            "prompt": f"{w[3][:m.start()]}_____{w[3][m.end():]} ({w[1]})",
            "options": options,
            "answer": answer,
            "explanation": f"Full sentence: {w[3]}",
        })
    sets.append({"id": 5, "kind": "mcq", "title": "05 · Fill in the Blank", "desc": "Complete the Czech sentence in context.", "questions": s5_q})

    # 6. Listen & Choose
    s6_q = []
    for i, w in enumerate(rng.sample(vocab, min(8, len(vocab))), start=1):
        s6_q.append({
            "qid": f"l{lekce_id}_s6_q{i}",
            "prompt": "Listen to the Czech word and choose its English meaning.",
            "speak_text": w[0],
            "options": _pick_options(rng, en_all, w[1]),
            "answer": w[1],
            "explanation": f"You heard '{w[0]}' = {w[1]}.",
        })
    sets.append({"id": 6, "kind": "listen", "title": "06 · Listen & Choose", "desc": "Hear Czech pronunciation and pick the meaning.", "questions": s6_q})

    # 7. Sentence Rewrite & Translate
    s7_tasks = [
        {"no": i, "prompt": p, "hint": h, "answer": a}
        for i, (p, h, a) in enumerate(REWRITE_BANK.get(lekce_id, REWRITE_BANK[1]), start=1)
    ]
    sets.append({"id": 7, "kind": "write", "title": "07 · Rewrite & Translate (Type)", "desc": "Type the Czech sentence (checks accents).", "tasks": s7_tasks})

    # 8. Vocab Quick Recall
    s8_q = []
    for i, w in enumerate(part3, start=1):
        if i % 2 == 1:
            s8_q.append({
                "qid": f"l{lekce_id}_s8_q{i}",
                "prompt": f"EN → CS: {w[1]}",
                "options": _pick_options(rng, cs_all, w[0]),
                "answer": w[0],
                "explanation": f"{w[0]} ({GENDER_LABEL[w[2]] if w[2] in GENDER_LABEL else 'phrase'})",
            })
        else:
            s8_q.append({
                "qid": f"l{lekce_id}_s8_q{i}",
                "prompt": f"CS → EN: {w[0]}",
                "options": _pick_options(rng, en_all, w[1]),
                "answer": w[1],
                "explanation": f"{w[0]} = {w[1]}",
            })
    sets.append({"id": 8, "kind": "mcq", "title": "08 · Mixed Recall Review", "desc": "Fast EN ↔ CS review for this Lekce.", "questions": s8_q})

    return sets


import lekce_book

lekce_book.apply(LEKCE_META, LEKCE_VOCAB, LISTENING_BANK, REWRITE_BANK)
