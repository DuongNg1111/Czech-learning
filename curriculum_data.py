import random
import re

EXERCISE_KINDS = [
    ("listen_choice", "Listen & Choose"),
    ("fill_blank", "Fill in the Blank"),
    ("translate_cs_en", "Translate CS -> EN"),
    ("match_pair", "Word Matching"),
    ("dialogue_fill", "Dialogue Completion"),
    ("listen_tf", "Passage True / False"),
    ("translate_en_cs", "Translate EN -> CS"),
]

CS_WORD_CHARS = r"0-9A-Za-zÁČĎÉĚÍŇÓŘŠŤÚŮÝŽáčďéěíňóřšťúůýž_-"
YN = ["ANO", "NE"]

STARTER_WORDS = {
    "ahoj", "dobrý den", "na shledanou", "prosím", "děkuji", "ano", "ne",
    "jsem", "jsi", "je", "to je", "kdo", "co", "kde", "student", "studentka",
    "učitel", "učitelka", "čech", "češka", "vietnamec", "vietnamka",
    "káva", "čaj", "voda", "chléb", "metro", "vlak", "dům", "byt",
}

READING_PASSAGES = [
    {
        "id": "rd_easy_1",
        "level": "easy",
        "title": "At the Café · Short Note",
        "passage": "Ahoj, jsem v kavárně v centru. Dám si kávu a vodu. Přijď v pět.",
        "questions": [
            {"qid": "r1_1", "type": "mcq", "prompt": "Where is the writer?", "options": ["In a café", "On the metro", "At home"], "answer": "In a café", "explanation": "The note says: jsem v kavárně."},
            {"qid": "r1_2", "type": "yn", "prompt": "They only want tea.", "options": ["ANO", "NE"], "answer": "NE", "explanation": "They order coffee and water (kávu a vodu)."},
            {"qid": "r1_3", "type": "fill", "prompt": "Complete: Přijď v _____.", "options": ["pět", "devět", "pondělí"], "answer": "pět", "explanation": "The note says: Přijď v pět."},
        ],
    },
    {
        "id": "rd_med_1",
        "level": "medium",
        "title": "Timetable · Metro & Tram",
        "passage": "Lekce češtiny začíná v devět hodin. Výtah je mimo provoz, použijte schody. Jízdenka na 90 minut stojí 40 Kč.",
        "questions": [
            {"qid": "r2_1", "type": "yn", "prompt": "The elevator works today.", "options": ["ANO", "NE"], "answer": "NE", "explanation": "Výtah je mimo provoz (out of order)."},
            {"qid": "r2_2", "type": "mcq", "prompt": "How much is the 90-minute ticket?", "options": ["40 Kč", "55 Kč", "90 Kč"], "answer": "40 Kč", "explanation": "The text states 40 Kč."},
            {"qid": "r2_3", "type": "fill", "prompt": "Complete: Lekce začíná v _____ hodin.", "options": ["devět", "osm", "deset"], "answer": "devět", "explanation": "It starts at nine (devět)."},
        ],
    },
    {
        "id": "rd_adv_1",
        "level": "advanced",
        "title": "Notice · Building & Doctor",
        "passage": "Ve středu od 8 do 12 hodin nepoteče teplá voda. Kontrola u lékaře byla přesunuta z pondělí na čtvrtek v devět hodin.",
        "questions": [
            {"qid": "r3_1", "type": "yn", "prompt": "Cold water will be off all day Wednesday.", "options": ["ANO", "NE"], "answer": "NE", "explanation": "Only hot water (teplá voda) is affected from 8 to 12."},
            {"qid": "r3_2", "type": "mcq", "prompt": "When is the rescheduled check-up?", "options": ["Thursday at 9:00", "Monday at 9:00", "Wednesday at 12:00"], "answer": "Thursday at 9:00", "explanation": "Moved to čtvrtek v devět hodin."},
            {"qid": "r3_3", "type": "fill", "prompt": "Complete: Z pondělí na _____.", "options": ["čtvrtek", "pátek", "sobota"], "answer": "čtvrtek", "explanation": "The new day is čtvrtek."},
        ],
    },
]

WRITING_SETS = [
    {
        "id": "wr_set_1",
        "level": "easy",
        "cefr": "A1",
        "title": "Set 1 · Introductions & Být (6 sentences)",
        "mode_label": "Rewrite & Translate (EN → CS)",
        "description": "Write each Czech sentence using the prompt or rewrite the subject.",
        "tasks": [
            {"no": 1, "type": "translate", "prompt": "I am a student from Vietnam.", "hint": "jsem / student(ka)", "answer": "Jsem student z Vietnamu.", "audio_url": None},
            {"no": 2, "type": "rewrite", "prompt": "Change to negative: Jsem v Praze.", "hint": "nejsem", "answer": "Nejsem v Praze.", "audio_url": None},
            {"no": 3, "type": "translate", "prompt": "What is your name? (formal)", "hint": "jmenovat se", "answer": "Jak se jmenujete?", "audio_url": None},
            {"no": 4, "type": "rewrite", "prompt": "Change to informal 'ty': Jak se jmenujete?", "hint": "jmenuješ", "answer": "Jak se jmenuješ?", "audio_url": None},
            {"no": 5, "type": "translate", "prompt": "Nice to meet you.", "hint": "těší mě", "answer": "Těší mě.", "audio_url": None},
            {"no": 6, "type": "translate", "prompt": "Where do you live?", "hint": "bydlet", "answer": "Kde bydlíš?", "audio_url": None},
        ],
    },
    {
        "id": "wr_set_2",
        "level": "easy",
        "cefr": "A1",
        "title": "Set 2 · Café & Ordering (5 sentences)",
        "mode_label": "Sentence Building (EN → CS)",
        "description": "Order drinks and ask prices naturally in Czech.",
        "tasks": [
            {"no": 1, "type": "translate", "prompt": "Good day, I will have one coffee.", "hint": "dám si", "answer": "Dobrý den, dám si jednu kávu.", "audio_url": None},
            {"no": 2, "type": "translate", "prompt": "How much does the tea cost?", "hint": "kolik stojí", "answer": "Kolik stojí čaj?", "audio_url": None},
            {"no": 3, "type": "rewrite", "prompt": "Add 'prosím' and ask for water: vodu.", "hint": "prosím", "answer": "Prosím vodu.", "audio_url": None},
            {"no": 4, "type": "translate", "prompt": "With lemon or without?", "hint": "nebo", "answer": "S citronem nebo bez?", "audio_url": None},
            {"no": 5, "type": "translate", "prompt": "I would like to pay by card.", "hint": "kartou", "answer": "Zaplatím kartou.", "audio_url": None},
        ],
    },
    {
        "id": "wr_set_3",
        "level": "medium",
        "cefr": "A1–A2",
        "title": "Set 3 · Accusative 4th Case Rewrite (6 sentences)",
        "mode_label": "Grammar Rewrite",
        "description": "Rewrite each sentence so the object uses the correct Czech accusative form.",
        "tasks": [
            {"no": 1, "type": "rewrite", "prompt": "Mám (nový byt) -> Mám ___.", "hint": "masculine inanimate", "answer": "Mám nový byt.", "audio_url": None},
            {"no": 2, "type": "rewrite", "prompt": "Piju (černá káva) -> Piju ___.", "hint": "-a -> -u", "answer": "Piju černou kávu.", "audio_url": None},
            {"no": 3, "type": "rewrite", "prompt": "Čtu (zajímavá kniha) -> Čtu ___.", "hint": "-a -> -u", "answer": "Čtu zajímavou knihu.", "audio_url": None},
            {"no": 4, "type": "rewrite", "prompt": "Vidím (ten muž) -> Vidím ___.", "hint": "masculine animate", "answer": "Vidím toho muže.", "audio_url": None},
            {"no": 5, "type": "rewrite", "prompt": "Potřebuji (jízdenka) -> Potřebuji ___.", "hint": "ticket", "answer": "Potřebuji jízdenku.", "audio_url": None},
            {"no": 6, "type": "rewrite", "prompt": "Máme (malé dítě) -> Máme ___.", "hint": "neuter", "answer": "Máme malé dítě.", "audio_url": None},
        ],
    },
    {
        "id": "wr_set_4",
        "level": "medium",
        "cefr": "A2",
        "title": "Set 4 · Past Tense & Time Shifts (6 sentences)",
        "mode_label": "Tense Rewrite",
        "description": "Shift the sentences into the past tense (minulý čas).",
        "tasks": [
            {"no": 1, "type": "rewrite", "prompt": "Dnes pracuji doma. (včera, male)", "hint": "pracoval", "answer": "Včera jsem pracoval doma.", "audio_url": None},
            {"no": 2, "type": "rewrite", "prompt": "Jdu na metro. (ráno, female)", "hint": "šla", "answer": "Ráno jsem šla na metro.", "audio_url": None},
            {"no": 3, "type": "rewrite", "prompt": "Máme schůzku. (minulý týden)", "hint": "měli", "answer": "Minulý týden jsme měli schůzku.", "audio_url": None},
            {"no": 4, "type": "rewrite", "prompt": "Kupuji chléb. (včera)", "hint": "koupil", "answer": "Včera jsem koupil chléb.", "audio_url": None},
            {"no": 5, "type": "rewrite", "prompt": "Učím se česky. (večer)", "hint": "učil / učila", "answer": "Večer jsem se učil česky.", "audio_url": None},
            {"no": 6, "type": "rewrite", "prompt": "Vlak má zpoždění. (včera)", "hint": "měl", "answer": "Včera měl vlak zpoždění.", "audio_url": None},
        ],
    },
    {
        "id": "wr_set_5",
        "level": "advanced",
        "cefr": "A2",
        "title": "Set 5 · Dictation Pack (6 audio sentences)",
        "mode_label": "Listen & Rewrite",
        "description": "Listen to each Czech audio clip and write the exact sentence.",
        "tasks": [],
    },
    {
        "id": "wr_set_6",
        "level": "advanced",
        "cefr": "A2",
        "title": "Set 6 · Polite Requests & Messages (5 sentences)",
        "mode_label": "Paraphrase / Formal CS",
        "description": "Rewrite everyday notes into clear, natural Czech messages.",
        "tasks": [
            {"no": 1, "type": "translate", "prompt": "I will be 15 minutes late.", "hint": "zpoždění", "answer": "Budu mít patnáct minut zpoždění.", "audio_url": None},
            {"no": 2, "type": "translate", "prompt": "Can we move the meeting to Thursday?", "hint": "přesunout", "answer": "Můžeme přesunout schůzku na čtvrtek?", "audio_url": None},
            {"no": 3, "type": "translate", "prompt": "I am sick today and staying home.", "hint": "nemocný / doma", "answer": "Dnes jsem nemocný a zůstávám doma.", "audio_url": None},
            {"no": 4, "type": "translate", "prompt": "Please send me the address.", "hint": "poslat / adresa", "answer": "Prosím, pošlete mi adresu.", "audio_url": None},
            {"no": 5, "type": "translate", "prompt": "Thank you for your help, see you tomorrow.", "hint": "děkuji / zítra", "answer": "Děkuji za pomoc, uvidíme se zítra.", "audio_url": None},
        ],
    },
]


def make_blank_prompt(word_cs: str, example_cs: str | None) -> tuple[str, str]:
    """Return (masked_example, answer_form) with a visible _____ blank."""
    word = (word_cs or "").strip()
    example = (example_cs or "").strip()
    if example and word:
        stem = word[:-1] if len(word) > 3 else word
        pattern = rf"(?<!\w){re.escape(stem)}[{CS_WORD_CHARS}]*"
        try:
            match = re.search(pattern, example, re.IGNORECASE)
        except re.error:
            match = None
        if match:
            answer = match.group(0)
            masked = example[: match.start()] + "_____" + example[match.end() :]
            return masked, answer
    return f"_____ ({word})", word


TEST_SPECS = [
    (
        "Café & Greetings",
        25,
        70,
        [
            ("Čtení", 1, "Where would you go? Choose the right place.", "A = kavárna, B = lékárna, C = pošta, D = nádraží", "", [
                ("You want to drink coffee and meet a friend.", ["A", "B", "C", "D"], "A"),
                ("You want to buy a train ticket.", ["A", "B", "C", "D"], "D"),
            ]),
            ("Čtení", 2, "Read the short note and answer.", "Ahoj Tomáši, jsem v kavárně v centru. Dám si kávu a vodu. Přijď v pět. Jana", "", [
                ("Where is Jana?", ["At home", "In a café", "At work"], "In a café"),
                ("When should Tomáš arrive?", ["At 4", "At 5", "At 6"], "At 5"),
            ]),
            ("Čtení", 3, "Read the notice. Is it true?", "Kavárna má dnes otevřeno od 8:00 do 18:00. Platba kartou je možná.", "", [
                ("You can pay by card.", YN, "ANO"),
                ("The café closes at 20:00.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the menu item and answer.", "Denní menu: polévka 45 Kč, káva 55 Kč. Celkem 100 Kč.", "", [
                ("How much is the coffee?", ["45 Kč", "55 Kč", "100 Kč"], "55 Kč"),
            ]),
            ("Čtení", 5, "Complete the sentence with the correct word.", "", "", [
                ("Dobrý _____, dám si jeden čaj.", ["den", "noc", "rok"], "den"),
            ]),
            ("Poslech", 1, "Listen to the café order.", "", "Dobrý den, dám si jednu kávu a vodu. Stojí to devadesát korun.", [
                ("How much does it cost?", ["19 Kč", "90 Kč", "49 Kč"], "90 Kč"),
            ]),
            ("Poslech", 2, "Listen to the short exchange.", "", "Dobrý den, prosím jeden čaj. S citronem nebo bez? S citronem, děkuji.", [
                ("Does the customer want lemon?", YN, "ANO"),
            ]),
        ],
        ["Write a short message to a friend to meet for coffee."],
        ["Greet the waiter and order a coffee and water."],
    ),
    (
        "City & Metro",
        25,
        70,
        [
            ("Čtení", 1, "Where would you go? Choose the right place.", "A = metro, B = banka, C = škola, D = nemocnice", "", [
                ("You want to take an underground train.", ["A", "B", "C", "D"], "A"),
                ("You need to visit a doctor.", ["A", "B", "C", "D"], "D"),
            ]),
            ("Čtení", 2, "Read the message and answer.", "Jedu na hlavní nádraží. Metro je vlevo za rohem. Zavolej, až budeš u pokladny.", "", [
                ("Which direction is the metro?", ["Left", "Right", "Straight"], "Left"),
            ]),
            ("Čtení", 3, "Read the sign. Is it true?", "Výtah je mimo provoz. Použijte schody.", "", [
                ("The elevator works today.", YN, "NE"),
                ("Passengers should use the stairs.", YN, "ANO"),
            ]),
            ("Čtení", 4, "Read the ticket info and answer.", "Základní jízdenka (90 min): 40 Kč. Platí pro metro, tramvaj i autobus.", "", [
                ("How long is the ticket valid?", ["30 min", "90 min", "24 hours"], "90 min"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Promiňte, kde je _____?", ["metro", "chléb", "sýr"], "metro"),
            ]),
            ("Poslech", 1, "Listen to the dialogue about transport.", "", "Jedeme tramvají nebo metrem? Metrem, je to rychlejší.", [
                ("Why do they choose the metro?", ["It is cheaper", "It is faster", "It is empty"], "It is faster"),
            ]),
            ("Poslech", 2, "Listen to the short direction.", "", "Jděte rovně a potom zahněte vpravo.", [
                ("Turn left at the end.", YN, "NE"),
            ]),
        ],
        ["Write 2 sentences explaining how to get from your home to the station."],
        ["Ask a stranger where the nearest tram stop is."],
    ),
    (
        "Time & Schedule",
        25,
        70,
        [
            ("Čtení", 1, "Choose the matching situation.", "A = pondělí, B = pátek, C = sobota, D = neděle", "", [
                ("First working day of the week.", ["A", "B", "C", "D"], "A"),
                ("Weekend day.", ["A", "B", "C", "D"], "C"),
            ]),
            ("Čtení", 2, "Read the note and answer.", "Lekce češtiny začíná v devět hodin. Prosím přijďte v osm padesát pět.", "", [
                ("When does the lesson start?", ["8:55", "9:00", "9:15"], "9:00"),
            ]),
            ("Čtení", 3, "Read the notice. Is it true?", "Učitel má dnes konzultace do oběda. Odpoledne je zavřeno.", "", [
                ("Office hours are in the afternoon.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the timetable and answer.", "Kurz: pondělí a středa, 18:00–19:30.", "", [
                ("How many days per week is the course?", ["1", "2", "3"], "2"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Uvidíme se _____.", ["zítra", "včera", "nikdy"], "zítra"),
            ]),
            ("Poslech", 1, "Listen and choose the time.", "", "Kolik je hodin? Je pět minut po osmé.", [
                ("What time is it?", ["8:05", "8:55", "7:55"], "8:05"),
            ]),
            ("Poslech", 2, "Listen to the announcement.", "", "Dnes máme volno, škola je zavřená.", [
                ("Classes are open today.", YN, "NE"),
            ]),
        ],
        ["Write your daily schedule for Monday morning."],
        ["Say what time you wake up and what day your Czech class is."],
    ),
    (
        "Family & Introductions",
        25,
        70,
        [
            ("Čtení", 1, "Match the person to the role.", "A = matka, B = otec, C = sestra, D = kamarádka", "", [
                ("Female friend.", ["A", "B", "C", "D"], "D"),
                ("Mother.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Read the introduction.", "Jmenuju se Petra a bydlím v Brně. Moje sestra studuje v Praze.", "", [
                ("Where does Petra live?", ["Prague", "Brno", "Ostrava"], "Brno"),
            ]),
            ("Čtení", 3, "Read the note. Is it true?", "Celá rodina se schází v neděli na oběd.", "", [
                ("The family meets on Sunday.", YN, "ANO"),
            ]),
            ("Čtení", 4, "Read the profile.", "Lukáš, 28 let, učitel, Plzeň.", "", [
                ("What is Lukáš's job?", ["Doctor", "Teacher", "Driver"], "Teacher"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Moje _____ je v Praze.", ["rodina", "jízdenka", "ulice"], "rodina"),
            ]),
            ("Poslech", 1, "Listen to the introduction.", "", "Dobrý den, jmenuji se Lukáš a jsem z Olomouce.", [
                ("Where is Lukáš from?", ["Olomouc", "Brno", "Plzeň"], "Olomouc"),
            ]),
            ("Poslech", 2, "Listen to the family note.", "", "Mám jednoho bratra a jednu sestru.", [
                ("He has two siblings.", YN, "ANO"),
            ]),
        ],
        ["Introduce yourself in 3 short Czech sentences."],
        ["Talk about your family members and where they live."],
    ),
    (
        "Shopping & Numbers",
        25,
        70,
        [
            ("Čtení", 1, "Choose the place.", "A = pekárna, B = lékárna, C = kino, D = hotel", "", [
                ("Buy fresh bread and rolls.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Read the receipt.", "Chléb 35 Kč, voda 15 Kč. Celkem 50 Kč. Platba kartou.", "", [
                ("How did the customer pay?", ["Cash", "By card", "In euros"], "By card"),
            ]),
            ("Čtení", 3, "Read the tag. Is it true?", "Sleva 20 % platí pouze dnes.", "", [
                ("The discount is valid tomorrow.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the price list.", "Jablko 10 Kč, banán 12 Kč.", "", [
                ("Which is cheaper?", ["Apple", "Banana", "Same price"], "Apple"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Kolik _____ ten chléb?", ["stojí", "bydlí", "spí"], "stojí"),
            ]),
            ("Poslech", 1, "Listen to the cashier.", "", "Celkem to bude sto dvacet korun. Platíte hotově nebo kartou?", [
                ("What is the total price?", ["102 Kč", "120 Kč", "200 Kč"], "120 Kč"),
            ]),
            ("Poslech", 2, "Listen to the buyer.", "", "Prosím dva rohlíky a jedno mléko.", [
                ("They asked for two rolls.", YN, "ANO"),
            ]),
        ],
        ["Write a short shopping list in Czech (3 items)."],
        ["Ask the price of bread and say you want to pay by card."],
    ),
    (
        "Trvalý pobyt A2 · Zkušební test",
        40,
        60,
        [
            ("Čtení", 1, "Kam půjdete? Vyberte správné místo.", "A = lékárna, B = pošta, C = knihovna, D = nádraží", "", [
                ("Chcete poslat balík.", ["A", "B", "C", "D"], "B"),
                ("Bolí vás hlava a chcete lék.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Přečtěte si e-mail a vyberte odpověď.", "Ahoj Lano, v sobotu slavím narozeniny. Sejdeme se v šest hodin u mě doma. Prosím, přines nějaké pití. Jídlo už mám. Petr", "", [
                ("Kdy je oslava?", ["v pátek", "v sobotu", "v neděli"], "v sobotu"),
                ("Co má Lana přinést?", ["jídlo", "dárek", "pití"], "pití"),
            ]),
            ("Čtení", 3, "Přečtěte si oznámení. Je to pravda?", "Vážení nájemníci, ve středu od 8 do 12 hodin nepoteče teplá voda. Studená voda poteče normálně. Správce domu", "", [
                ("Ve středu dopoledne nebude teplá voda.", YN, "ANO"),
                ("Nebude ani studená voda.", YN, "NE"),
            ]),
            ("Čtení", 4, "Přečtěte si inzerát a vyberte odpověď.", "Pronajmu byt 2+kk v Brně, 3. patro, bez výtahu. Nájem 15 000 Kč a poplatky 3 000 Kč měsíčně. Volný od 1. března.", "", [
                ("Kolik zaplatíte za měsíc celkem?", ["15 000 Kč", "18 000 Kč", "3 000 Kč"], "18 000 Kč"),
                ("Je v domě výtah?", ["ano", "ne"], "ne"),
            ]),
            ("Čtení", 5, "Doplňte správné slovo.", "", "", [
                ("Zítra musím jít _____ lékaři.", ["k", "do", "na"], "k"),
                ("Včera jsem _____ v práci do pěti.", ["byl", "budu", "jsem"], "byl"),
            ]),
            ("Poslech", 1, "Poslechněte si rozhovor v obchodě.", "", "Dobrý den, kolik stojí ten chléb? Čtyřicet dva korun. Dobře, vezmu si ho.", [
                ("Kolik stojí chléb?", ["24 Kč", "42 Kč", "52 Kč"], "42 Kč"),
            ]),
            ("Poslech", 2, "Poslechněte si hlášení na nádraží.", "", "Vlak do Ostravy přijede na třetí nástupiště. Má zpoždění patnáct minut.", [
                ("Na které nástupiště přijede vlak?", ["1", "3", "5"], "3"),
                ("Vlak jede včas.", YN, "NE"),
            ]),
            ("Poslech", 3, "Poslechněte si zprávu na telefonu.", "", "Dobrý den, tady ordinace doktora Nováka. Vaše kontrola nebude v pondělí, ale ve čtvrtek v devět hodin.", [
                ("Kdy bude kontrola?", ["v pondělí", "ve středu", "ve čtvrtek"], "ve čtvrtek"),
            ]),
            ("Poslech", 4, "Poslechněte si dva kolegy.", "", "Půjdeš dnes na oběd? Nemůžu, mám hodně práce. Koupím si jen kávu.", [
                ("Proč nepůjde na oběd?", ["Nemá peníze.", "Má hodně práce.", "Je nemocný."], "Má hodně práce."),
            ]),
            ("Poslech", 5, "Poslechněte si, co říká Eva.", "", "Jmenuji se Eva. Bydlím v Plzni a pracuji v hotelu. O víkendu ráda plavu.", [
                ("Eva pracuje ve škole.", YN, "NE"),
                ("Eva ráda plave.", YN, "ANO"),
            ]),
        ],
        [
            "Napište e-mail kamarádovi. Pozvěte ho na výlet: kam, kdy a co si má vzít.",
            "Napište zprávu šéfovi. Jste nemocný/á: co vám je a kdy přijdete do práce.",
        ],
        [
            "Představte se: odkud jste, kde bydlíte a co děláte.",
            "Popište, jak vypadá váš obvyklý den.",
            "Jste v lékárně. Řekněte, co vás bolí, a zeptejte se na cenu léku.",
        ],
    ),
    (
        "Housing & Routines",
        30,
        75,
        [
            ("Čtení", 1, "Choose the right apartment detail.", "A = balkon, B = sklep, C = garáž, D = recepce", "", [
                ("Outdoor space next to the living room.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Read the email and answer.", "Náš byt je malý, ale má balkon a je blízko zastávky tramvaje. Smlouva je na rok.", "", [
                ("What is near the apartment?", ["Tram stop", "Airport", "Forest"], "Tram stop"),
            ]),
            ("Čtení", 3, "Read the notice. Is it true?", "V pátek proběhne odečet vody mezi 14:00 a 16:00.", "", [
                ("Water meter reading is in the morning.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the ad.", "2+kk, 52 m², kauce 20 000 Kč, zvířata po domluvě.", "", [
                ("What is the deposit?", ["15 000 Kč", "20 000 Kč", "52 000 Kč"], "20 000 Kč"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Každý den _____ v sedm hodin.", ["vstávám", "spala", "půjdu"], "vstávám"),
            ]),
            ("Poslech", 1, "Listen to the neighbors.", "", "Bydlíš pořád v centru? Už ne, přestěhoval jsem se na Vinohrady.", [
                ("Where did the speaker move?", ["Vinohrady", "Smíchov", "Karlín"], "Vinohrady"),
            ]),
            ("Poslech", 2, "Listen to the routine note.", "", "Ráno piju kávu a pak jdu pěšky na metro.", [
                ("They go to the metro by car.", YN, "NE"),
            ]),
        ],
        ["Write a short paragraph describing your apartment and daily routine."],
        ["Describe your current flat and what you like or dislike about it."],
    ),
    (
        "Travel & Delays",
        30,
        75,
        [
            ("Čtení", 1, "Choose the travel term.", "A = nástupiště, B = pokladna, C = čekárna, D = příjezd", "", [
                ("Platform where the train arrives.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Read the message.", "Vlak měl dvacet minut zpoždění, takže jsme nestihli autobus. Nakonec jsme šli pěšky.", "", [
                ("How did they get there?", ["By taxi", "On foot", "By train"], "On foot"),
            ]),
            ("Čtení", 3, "Read the board. Is it true?", "Spoj je zrušen bez náhrady.", "", [
                ("A replacement service is provided.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the ticket note.", "Místenka není povinná, ale doporučujeme rezervaci.", "", [
                ("Is a seat reservation required?", ["Yes", "No", "Only on weekends"], "No"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Vlak měl dvacet minut _____.", ["zpoždění", "slevu", "pokoj"], "zpoždění"),
            ]),
            ("Poslech", 1, "Listen to the traveler.", "", "Stihli jsme ten spoj? Bohužel ne, ujel nám.", [
                ("Did they catch the connection?", YN, "NE"),
            ]),
            ("Poslech", 2, "Listen to the station info.", "", "Rychlík do Brna odjede z druhého nástupiště.", [
                ("Platform 2 is for Brno.", YN, "ANO"),
            ]),
        ],
        ["Write a short message explaining why you are late due to transport."],
        ["Ask at the information desk about a delayed train to Brno."],
    ),
    (
        "Health & Pharmacy",
        30,
        75,
        [
            ("Čtení", 1, "Choose the right place.", "A = lékárna, B = zubní ordinace, C = optika, D = bazén", "", [
                ("Pick up prescribed medicine.", ["A", "B", "C", "D"], "A"),
            ]),
            ("Čtení", 2, "Read the note.", "Bolí mě v krku a mám rýmu. Lékárník mi doporučil čaj a klid na lůžku.", "", [
                ("Who recommended tea?", ["Pharmacist", "Teacher", "Driver"], "Pharmacist"),
            ]),
            ("Čtení", 3, "Read the label. Is it true?", "Užívejte jednu tabletu po jídle.", "", [
                ("Take it before meals.", YN, "NE"),
            ]),
            ("Čtení", 4, "Read the clinic hours.", "Ordinace: Po–Čt 8:00–14:00, Pá pouze pro objednané.", "", [
                ("Can you walk in on Friday without an appointment?", ["Yes", "No", "Only in the evening"], "No"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Bolí mě _____ a jsem unavený.", ["hlava", "okno", "stůl"], "hlava"),
            ]),
            ("Poslech", 1, "Listen to the patient.", "", "Dobrý den, mám teplotu a bolí mě v krku. Potřebuji něco na kašel.", [
                ("What symptoms does the patient have?", ["Fever and sore throat", "Back pain", "Toothache"], "Fever and sore throat"),
            ]),
            ("Poslech", 2, "Listen to the doctor.", "", "Zůstaňte doma tři dny a hodně pijte.", [
                ("Stay home for three days.", YN, "ANO"),
            ]),
        ],
        ["Write a short note to your doctor asking to reschedule an appointment."],
        ["Explain your symptoms at the pharmacy and ask how to take the medicine."],
    ),
    (
        "Plans & Weekend",
        30,
        75,
        [
            ("Čtení", 1, "Choose the matching activity.", "A = galerie, B = výlet, C = dovolená, D = schůzka", "", [
                ("Short trip outside the city.", ["A", "B", "C", "D"], "B"),
            ]),
            ("Čtení", 2, "Read the plan.", "Kdyby nepršelo, jeli bychom na výlet do hor. Tak zůstaneme ve městě a zajdeme do galerie.", "", [
                ("What is the backup plan?", ["Stay in bed", "Visit a gallery", "Drive abroad"], "Visit a gallery"),
            ]),
            ("Čtení", 3, "Read the forecast. Is it true?", "O víkendu bude pršet, ale v pondělí bude slunečno.", "", [
                ("Monday should be sunny.", YN, "ANO"),
            ]),
            ("Čtení", 4, "Read the invitation.", "Výstava končí v neděli. Vstupné pro studenty je 120 Kč.", "", [
                ("When does the exhibition end?", ["Friday", "Saturday", "Sunday"], "Sunday"),
            ]),
            ("Čtení", 5, "Complete the sentence.", "", "", [
                ("Záleží na tom, kdy _____.", ["skončím", "pršelo", "spali"], "skončím"),
            ]),
            ("Poslech", 1, "Listen to the weekend plan.", "", "Půjdeš večer do kina? Záleží na tom, kdy skončím v práci.", [
                ("Is the answer certain?", YN, "NE"),
            ]),
            ("Poslech", 2, "Listen to the invitation.", "", "V sobotu jedeme na kole kolem řeky.", [
                ("They are going by bike on Saturday.", YN, "ANO"),
            ]),
        ],
        ["Write an email inviting a friend for a weekend trip."],
        ["Suggest two weekend plans and explain why one depends on the weather."],
    ),
]


def build_reading_exercises(level: str = "all") -> list[dict]:
    if level in ("easy", "medium", "advanced"):
        return [p for p in READING_PASSAGES if p["level"] == level]
    return list(READING_PASSAGES)


def build_writing_exercises(
    words: list[dict],
    dictation_items: list[dict],
    level: str = "all",
) -> list[dict]:
    sets: list[dict] = []
    dict_tasks = [
        {
            "no": idx,
            "type": "dictation",
            "prompt": f"Listen and type: {item.get('hint', 'Czech sentence')}",
            "hint": item.get("hint", ""),
            "answer": item["transcript"],
            "audio_url": item.get("audio_url"),
        }
        for idx, item in enumerate(dictation_items[:6], start=1)
    ]

    for s in WRITING_SETS:
        item = {**s, "tasks": list(s["tasks"])}
        if item["id"] == "wr_set_5":
            item["tasks"] = dict_tasks
        item["task_count"] = len(item["tasks"])
        sets.append(item)

    if level in ("easy", "medium", "advanced"):
        return [s for s in sets if s["level"] == level]
    return sets


def build_50_exercises(words: list[dict], familiar_ids: set | None = None) -> list[dict]:
    """Generate 50 exercises: 15 easy, 20 medium, 15 advanced; 8-10 questions each."""
    pool = words or [
        {"word_cs": w, "meaning_en": m, "example_cs": None, "audio_url": None}
        for w, m in [("ahoj", "hello"), ("káva", "coffee"), ("voda", "water"), ("čaj", "tea")]
    ]
    familiar_ids = familiar_ids or set()

    def is_familiar(w: dict) -> bool:
        wid = w.get("id")
        w_norm = (w.get("word_cs") or "").strip().lower()
        return (wid is not None and wid in familiar_ids) or (w_norm in STARTER_WORDS)

    familiar_pool = [w for w in pool if is_familiar(w)] or pool
    unseen_pool = [w for w in pool if not is_familiar(w)] or pool
    hard_pool = sorted(unseen_pool, key=lambda w: len((w.get("word_cs") or "")), reverse=True)

    # One shuffled deck: a word comes back only after every other word was used
    shuffler = random.Random(2026)
    seen_words: set[str] = set()
    deck: list[dict] = []
    for group in (
        [w for w in pool if is_familiar(w)],
        [w for w in pool if not is_familiar(w) and w.get("level") != "A2"],
        [w for w in pool if not is_familiar(w) and w.get("level") == "A2"],
    ):
        group = list(group)
        shuffler.shuffle(group)
        for w in group:
            key = w["word_cs"].strip().lower()
            if key not in seen_words:
                seen_words.add(key)
                deck.append(w)
    cursor = 0

    meanings = list(dict.fromkeys(w["meaning_en"] for w in pool))
    czech = list(dict.fromkeys(w["word_cs"] for w in pool))
    exercises = []
    specs = [("easy", 10)] * 15 + [("medium", 9)] * 20 + [("advanced", 8)] * 15

    def pick(rng, choices, answer):
        others = [c for c in choices if c.lower() != answer.lower()]
        opts = rng.sample(others, min(3, len(others))) + [answer]
        rng.shuffle(opts)
        return opts

    for idx, (level, q_count) in enumerate(specs, start=1):
        kind_key, kind_label = EXERCISE_KINDS[(idx - 1) % len(EXERCISE_KINDS)]
        rng = random.Random(202600 + idx)
        questions = []

        for q_i in range(1, q_count + 1):
            w = deck[cursor % len(deck)]
            cursor += 1
            word, meaning = w["word_cs"], w["meaning_en"]
            audio = None
            explanation = f"{word} means '{meaning}'."

            if kind_key == "listen_tf":
                wrong = [m for m in meanings if m != meaning] or ["other"]
                is_true = rng.random() < 0.5
                shown = meaning if is_true else rng.choice(wrong)
                prompt = f"True or False: '{word}' means '{shown}'."
                if w.get("example_cs"):
                    prompt = f"{w['example_cs']} — {prompt}"
                options, answer = ["True", "False"], "True" if is_true else "False"
                audio = w.get("audio_url")

            elif kind_key == "translate_en_cs":
                prompt = f"Translate to Czech: {meaning}"
                options, answer = pick(rng, czech, word), word

            elif kind_key == "fill_blank":
                masked, answer = make_blank_prompt(word, w.get("example_cs"))
                prompt = f"Fill in the blank: {masked} ({meaning})"
                options = pick(rng, czech, answer)
                if answer[:1].isupper():
                    options = [o[:1].upper() + o[1:] for o in options]

            else:
                prompt = {
                    "listen_choice": "Listen and choose the meaning.",
                    "translate_cs_en": f"Translate CS -> EN: {word}",
                    "match_pair": f"Match pair for '{word}'",
                    "dialogue_fill": f"A: {word}! — B means:",
                }[kind_key]
                if kind_key in ("listen_choice", "dialogue_fill"):
                    audio = w.get("audio_url")
                if kind_key == "listen_choice" and not audio:
                    prompt = f"Choose the meaning of '{word}'."
                options, answer = pick(rng, meanings, meaning), meaning

            questions.append({
                "qid": f"e{idx}_q{q_i}",
                "prompt": prompt,
                "audio_url": audio,
                "options": options,
                "answer": answer,
                "explanation": explanation,
            })

        exercises.append({
            "id": idx,
            "level": level,
            "kind": kind_key,
            "kind_label": kind_label,
            "title": f"Set {idx:02d} · {kind_label}",
            "questions": questions,
        })

    return exercises


def build_10_tests(words: list[dict]) -> list[dict]:
    """Generate 10 tests (5 A1, 5 A2), all in the Trvalý pobyt task-based MP3 format."""
    tests = []
    for t_idx, (topic_title, duration, pass_pct, raw_tasks, writing, speaking) in enumerate(TEST_SPECS, start=1):
        cefr = "A1" if t_idx <= 5 else "A2"
        tasks = []
        questions = []
        q_no = 0

        for section, no, intro, text, say, items in raw_tasks:
            key = f"t{t_idx}_{section.lower()}_{no}"
            t_qs = []
            for prompt, options, answer in items:
                q_no += 1
                qid = f"t{t_idx}_q{q_no}"
                opts = list(options)
                if opts != YN and opts != ["True", "False"]:
                    random.Random(t_idx * 1000 + q_no).shuffle(opts)
                q_obj = {
                    "qid": qid,
                    "section": section,
                    "task_key": key,
                    "task": f"{section} · Úloha {no}",
                    "prompt": prompt,
                    "options": opts,
                    "answer": answer,
                    "audio_url": None,
                    "explanation": say or text or f"Answer: {answer}",
                }
                t_qs.append(q_obj)
                questions.append(q_obj)

            tasks.append({
                "key": key,
                "section": section,
                "no": no,
                "intro": intro,
                "text": text,
                "say": say,
                "audio_url": f"/static/audio/t{t_idx}_poslech_{no}.mp3" if section == "Poslech" else None,
                "max_plays": 2 if section == "Poslech" else None,
                "questions": t_qs,
            })

        tests.append({
            "id": t_idx,
            "cefr": cefr,
            "title": topic_title if t_idx == 6 else f"{cefr} Test #{t_idx if t_idx <= 5 else t_idx - 5} · {topic_title}",
            "instructions": (
                "Complete Čtení (reading passages directly above each task) and Poslech "
                "(static MP3 audio, max 2 plays per task). Writing and speaking below are self-practice."
            ),
            "duration_minutes": duration,
            "pass_percent": pass_pct,
            "mode": "trvaly_pobyt",
            "note": f"{len(questions)} questions (Čtení + Poslech), {duration} min, pass {pass_pct}%.",
            "passage": "",
            "dialogue": "",
            "tasks": tasks,
            "questions": questions,
            "writing": writing,
            "speaking": speaking,
        })

    return tests