"""Educational content for the Know Your Rights hub.

Written in plain language and kept deliberately general: rules differ by province and change over time, so
every guide points to the statute sections it is based on. Section references are resolved against the law
library at read time ("CrPC 154" becomes a link if that section has been ingested).
"""

TOPICS = {
    "arrest": "Police and arrest",
    "tenancy": "Renting a home",
    "consumer": "Buying and consumer rights",
    "work": "Work and wages",
    "women": "Women and family",
    "cyber": "Online safety",
    "citizen": "Your constitutional rights",
}

GUIDES = [
    {
        "slug": "if-police-stop-or-arrest-you", "language": "en", "topic": "arrest", "title": "If the police stop or arrest you",
        "summary": "What the police can and cannot do, what you are entitled to, and what to do in the first 24 hours.",
        "body": [
            {"heading": "You must be told why", "text": "If you are arrested you have the right to be told the grounds of your arrest as soon as possible. Ask politely and remember the answer.", "section_refs": ["Constitution 10"]},
            {"heading": "You can speak to a lawyer", "text": "The Constitution gives every arrested person the right to consult a lawyer of their choice and to be defended by them. Say clearly that you want to speak to your lawyer before answering questions about the accusation.", "section_refs": ["Constitution 10"]},
            {"heading": "Within 24 hours you go before a magistrate", "text": "Nobody can be kept in custody for more than 24 hours (not counting the journey to court) unless a magistrate allows it. Ask your family to note the time you were taken.", "section_refs": ["Constitution 10", "CrPC 61"]},
            {"heading": "No torture, no forced confession", "text": "Your dignity is protected, and no one may use torture to obtain evidence. Tell the magistrate if you were mistreated and ask for a medical examination.", "section_refs": ["Constitution 14"]},
            {"heading": "Bail", "text": "For many offences the court can release you on bail while the case continues. If you fear arrest on a false complaint, a lawyer can apply for bail before arrest.", "section_refs": ["CrPC 497", "CrPC 498"]},
            {"heading": "Reporting a crime", "text": "The police must register an FIR when a complaint discloses a serious (cognizable) offence. Ask for a copy. If they refuse, see the 'Where to complain' guide for the next steps.", "section_refs": ["CrPC 154"]},
        ],
    },
    {
        "slug": "renting-a-home", "language": "en", "topic": "tenancy", "title": "Renting a home: tenant and landlord basics",
        "summary": "Put it in writing, keep proof of payments, and know that a landlord cannot simply throw you out.",
        "body": [
            {"heading": "Write the agreement down", "text": "A written agreement stating rent, deposit, duration and who pays utilities prevents most disputes. You can prepare one in the Documents section.", "section_refs": []},
            {"heading": "Always get a receipt", "text": "Pay by bank transfer or take a signed receipt for every rent payment and for the deposit.", "section_refs": []},
            {"heading": "Eviction needs a legal process", "text": "In most provinces a landlord must apply to the Rent Controller to evict a tenant. Locking you out, cutting utilities or removing belongings is not a lawful way to end a tenancy.", "section_refs": []},
            {"heading": "Raising the rent", "text": "Rent increases are limited by provincial law and by what your agreement says. A sudden large demand is worth checking with a lawyer before you pay.", "section_refs": []},
            {"heading": "Getting your deposit back", "text": "Photograph the home when you move in and out. Ask for the deposit in writing; if it is refused, send a legal notice and, if needed, apply to the Rent Controller or civil court.", "section_refs": []},
        ],
    },
    {
        "slug": "consumer-rights", "language": "en", "topic": "consumer", "title": "Your rights as a buyer",
        "summary": "Defective goods, false claims and refusals to refund: what the consumer protection laws give you.",
        "body": [
            {"heading": "What you can expect", "text": "Goods and services should be safe, match their description and work as promised. Sellers cannot hide defects or make false claims about a product.", "section_refs": []},
            {"heading": "Keep the proof", "text": "Keep the receipt, warranty card, packaging, photos and any messages. They are the main evidence in a complaint.", "section_refs": []},
            {"heading": "Complain in writing first", "text": "Write to the seller describing the defect and what you want: repair, replacement or refund. Give a reasonable deadline (seven to fifteen days is common).", "section_refs": []},
            {"heading": "Then go to the Consumer Court", "text": "Each province has consumer courts where you can file a simple complaint with low fees and without necessarily hiring a lawyer. Check the time limit for your province.", "section_refs": []},
        ],
    },
    {
        "slug": "your-rights-at-work", "language": "en", "topic": "work", "title": "Your rights at work",
        "summary": "Being paid on time, being treated with respect and what to do if you are dismissed.",
        "body": [
            {"heading": "Get your appointment letter", "text": "A written appointment letter showing your salary, role and terms is your most important document at work.", "section_refs": []},
            {"heading": "Wages must be paid on time", "text": "Wages must be paid within the time the law sets, without unlawful deductions. If they are withheld, you can apply to the authority under the Payment of Wages Act.", "section_refs": []},
            {"heading": "Harassment is prohibited", "text": "Every organisation must have a code of conduct and an inquiry committee for harassment complaints. If it is not resolved, a complaint can go to the Ombudsperson, within the time limit.", "section_refs": []},
            {"heading": "If you are dismissed", "text": "Do not sign a resignation under pressure. Ask for the reason in writing and send a grievance notice within the time limit that applies to you.", "section_refs": []},
        ],
    },
    {
        "slug": "women-and-family-law", "language": "en", "topic": "women", "title": "Women and family law: the basics",
        "summary": "Registration of marriage, maintenance, inheritance and where to go for help.",
        "body": [
            {"heading": "Register your marriage", "text": "A Nikah must be registered with the Union Council or the relevant registrar, and your Nikah Nama is the key document in any later dispute. Read every column before you sign.", "section_refs": []},
            {"heading": "Marriage age", "text": "Child marriage is restricted by law. The minimum age differs by province and has been raised in some places, so check the current law for where you live.", "section_refs": []},
            {"heading": "Maintenance", "text": "A husband is responsible for maintaining his wife and children, and the Family Court can order maintenance.", "section_refs": []},
            {"heading": "Inheritance", "text": "Daughters, wives and mothers have fixed shares in inheritance under Islamic law and cannot lawfully be excluded. Some provinces have special procedures to protect women's property rights.", "section_refs": []},
            {"heading": "Where to get help", "text": "A Family Court lawyer, a legal aid centre or a women's helpline can advise you. Keep copies of your Nikah Nama, CNICs and any messages related to the dispute.", "section_refs": []},
        ],
    },
    {
        "slug": "online-safety", "language": "en", "topic": "cyber", "title": "Online harassment and fraud",
        "summary": "How to protect evidence and where to report cyber crime.",
        "body": [
            {"heading": "Do not delete anything", "text": "Screenshots with the account name, link and date are the strongest evidence. Save messages and email headers before blocking.", "section_refs": []},
            {"heading": "Do not pay blackmailers", "text": "Paying rarely ends the demands. Stop replying, preserve evidence and report it.", "section_refs": []},
            {"heading": "Report it", "text": "The FIA Cyber Crime Wing handles offences under the Prevention of Electronic Crimes Act 2016. You can file online or call its helpline, 1991. If money was lost, also call your bank immediately.", "section_refs": []},
        ],
    },
    {
        "slug": "your-constitutional-rights", "language": "en", "topic": "citizen", "title": "Your fundamental rights",
        "summary": "A short tour of the rights the Constitution guarantees every citizen.",
        "body": [
            {"heading": "Dignity and equality", "text": "The dignity of a person is inviolable, and all citizens are equal before law and entitled to equal protection of law. There can be no discrimination on the basis of sex alone.", "section_refs": ["Constitution 14", "Constitution 25"]},
            {"heading": "Fair trial", "text": "For the determination of your civil rights and obligations, or any criminal charge, you are entitled to a fair trial and due process.", "section_refs": ["Constitution 10-A"]},
            {"heading": "Education", "text": "The State must provide free and compulsory education to children from five to sixteen years.", "section_refs": ["Constitution 25-A"]},
            {"heading": "Information", "text": "Every citizen has the right to access information in all matters of public importance, subject to regulation and reasonable restrictions imposed by law.", "section_refs": ["Constitution 19-A"]},
        ],
    },
    {
        "slug": "if-police-stop-or-arrest-you", "language": "ur", "topic": "arrest", "title": "اگر پولیس آپ کو روکے یا گرفتار کرے",
        "summary": "پولیس کیا کر سکتی ہے اور کیا نہیں، آپ کے حقوق کیا ہیں اور پہلے 24 گھنٹوں میں کیا کرنا چاہیے۔",
        "body": [
            {"heading": "آپ کو وجہ بتانا لازم ہے", "text": "گرفتاری کی صورت میں آپ کو جلد از جلد گرفتاری کی وجوہات بتائی جانی چاہئیں۔ نرمی سے پوچھیں اور جواب یاد رکھیں۔", "section_refs": ["Constitution 10"]},
            {"heading": "آپ وکیل سے بات کر سکتے ہیں", "text": "آئین ہر گرفتار شخص کو اپنی پسند کے وکیل سے مشورہ کرنے اور دفاع کروانے کا حق دیتا ہے۔ الزام کے بارے میں سوالات کا جواب دینے سے پہلے وکیل سے بات کرنے کا مطالبہ کریں۔", "section_refs": ["Constitution 10"]},
            {"heading": "24 گھنٹوں میں مجسٹریٹ کے سامنے پیشی", "text": "مجسٹریٹ کی اجازت کے بغیر کسی کو (سفر کا وقت نکال کر) 24 گھنٹوں سے زیادہ حراست میں نہیں رکھا جا سکتا۔ گھر والوں سے کہیں کہ گرفتاری کا وقت نوٹ کر لیں۔", "section_refs": ["Constitution 10", "CrPC 61"]},
            {"heading": "تشدد اور جبری اعتراف ممنوع", "text": "آپ کی عزتِ نفس محفوظ ہے اور شہادت حاصل کرنے کے لیے تشدد جائز نہیں۔ بدسلوکی ہو تو مجسٹریٹ کو بتائیں اور طبی معائنے کا مطالبہ کریں۔", "section_refs": ["Constitution 14"]},
            {"heading": "ضمانت", "text": "بہت سے جرائم میں مقدمے کے دوران عدالت ضمانت پر رہا کر سکتی ہے۔ جھوٹی شکایت پر گرفتاری کا خدشہ ہو تو وکیل گرفتاری سے پہلے ضمانت کی درخواست دے سکتا ہے۔", "section_refs": ["CrPC 497", "CrPC 498"]},
        ],
    },
    {
        "slug": "renting-a-home", "language": "ur", "topic": "tenancy", "title": "کرائے کا مکان: کرایہ دار اور مالک مکان کے لیے بنیادی باتیں",
        "summary": "معاہدہ لکھ کر کریں، ادائیگی کا ثبوت رکھیں، اور یاد رکھیں کہ مالک مکان آپ کو یوں ہی نہیں نکال سکتا۔",
        "body": [
            {"heading": "معاہدہ تحریری ہونا چاہیے", "text": "کرایہ، ایڈوانس، مدت اور بلوں کی ذمہ داری لکھی ہوئی ہو تو زیادہ تر تنازعات پیدا ہی نہیں ہوتے۔ آپ دستاویزات کے سیکشن میں معاہدہ بنا سکتے ہیں۔", "section_refs": []},
            {"heading": "ہر ادائیگی کی رسید لیں", "text": "کرایہ اور ایڈوانس بینک ٹرانسفر سے دیں یا دستخط شدہ رسید لیں۔", "section_refs": []},
            {"heading": "بے دخلی کا قانونی طریقہ ہے", "text": "زیادہ تر صوبوں میں مالک مکان کو بے دخلی کے لیے رینٹ کنٹرولر سے رجوع کرنا پڑتا ہے۔ تالا لگانا، بجلی پانی بند کرنا یا سامان نکال دینا قانونی طریقہ نہیں۔", "section_refs": []},
        ],
    },
    {
        "slug": "women-and-family-law", "language": "ur", "topic": "women", "title": "خواتین اور عائلی قانون: بنیادی باتیں",
        "summary": "نکاح کا اندراج، نان نفقہ، وراثت اور مدد کہاں سے ملے۔",
        "body": [
            {"heading": "نکاح رجسٹر کروائیں", "text": "نکاح کا اندراج یونین کونسل یا متعلقہ رجسٹرار کے پاس ہونا چاہیے۔ نکاح نامہ کسی بھی تنازعے میں سب سے اہم دستاویز ہے، دستخط سے پہلے ہر خانہ پڑھیں۔", "section_refs": []},
            {"heading": "نان نفقہ", "text": "شوہر پر بیوی بچوں کا خرچ لازم ہے اور فیملی کورٹ نان نفقے کا حکم دے سکتی ہے۔", "section_refs": []},
            {"heading": "وراثت", "text": "اسلامی قانون کے تحت بیٹیوں، بیویوں اور ماؤں کے مقررہ حصے ہیں اور انہیں جائز طور پر محروم نہیں کیا جا سکتا۔", "section_refs": []},
        ],
    },
]

GLOSSARY = [
    ("FIR", "ایف آئی آر", "First Information Report. The police record of a complaint about a serious (cognizable) offence, which starts the criminal investigation.", "CrPC 154"),
    ("Bail", "ضمانت", "Temporary release of an accused person from custody while the case continues, usually on a promise (surety) to attend court.", "CrPC 497"),
    ("Pre-arrest bail", "قبل از گرفتاری ضمانت", "Protection from arrest granted by the court before the police arrest you, usually when you fear a false case.", "CrPC 498"),
    ("Cognizable offence", "قابلِ دست اندازیِ پولیس جرم", "A serious offence where the police can register an FIR and arrest without a warrant.", None),
    ("Non-bailable offence", "ناقابلِ ضمانت جرم", "An offence where bail is not a matter of right and the court decides whether to grant it.", "CrPC 497"),
    ("Magistrate", "مجسٹریٹ", "A judicial officer who handles the early stages of criminal cases, including remand and bail.", None),
    ("Remand", "ریمانڈ", "Court permission for the police to keep an arrested person in custody for a limited time for investigation.", None),
    ("Challan", "چالان", "The police report submitted to the court at the end of an investigation, listing the evidence and the accused.", None),
    ("Plaint", "دعویٰ", "The written statement a person files in a civil court to start a lawsuit.", None),
    ("Plaintiff", "مدعی", "The person who files a civil suit.", None),
    ("Defendant", "مدعا علیہ", "The person against whom a civil suit is filed.", None),
    ("Decree", "ڈگری", "The formal order of a civil court that decides the rights of the parties in a suit.", None),
    ("Injunction", "حکمِ امتناعی", "A court order that stops a person from doing something, or orders them to do it.", None),
    ("Stay order", "حکمِ التواء", "An order that temporarily stops a proceeding or an action until the court decides further.", None),
    ("Adjournment", "التواء", "Postponement of a hearing to a later date.", None),
    ("Affidavit", "حلف نامہ", "A written statement of facts sworn before an oath commissioner or notary, which can be used as evidence.", None),
    ("Power of attorney", "مختار نامہ", "A document that lets another person act on your behalf in specified matters.", None),
    ("Writ petition", "رٹ پٹیشن", "A petition to a High Court (Article 199) asking it to order a public authority to follow the law.", "Constitution 199"),
    ("Appeal", "اپیل", "A request to a higher court to review and change the decision of a lower court.", None),
    ("Limitation", "میعادِ سماعت", "The time limit within which a case or appeal must be filed. After it ends, the claim can be dismissed.", None),
    ("Summons", "سمن", "A court notice ordering a person to appear on a stated date.", None),
    ("Warrant", "وارنٹ", "A court order authorising the police to arrest a person or search a place.", None),
    ("Mohtasib", "محتسب", "An ombudsman: an independent office that investigates complaints of maladministration by government bodies.", None),
    ("Nikah Nama", "نکاح نامہ", "The marriage contract that records the terms of the marriage, including dower (haq mehr).", None),
    ("Khula", "خلع", "Dissolution of marriage at the wife's request through the Family Court.", None),
    ("Haq mehr", "حق مہر", "The dower the husband owes the wife under the marriage contract.", None),
    ("Mutation", "انتقالِ اراضی", "The revenue record entry that records a change in ownership of land.", None),
    ("Fard", "فرد", "A certified extract from the land revenue record showing the owner and details of a property.", None),
    ("Legal notice", "قانونی نوٹس", "A formal written warning sent, often through a lawyer, before filing a case.", None),
]

QUIZ = [
    ("arrest", "How long can the police hold an arrested person before producing them before a magistrate?", ["Up to 7 days", "Not more than 24 hours, excluding travel time", "As long as the investigation needs", "Until the FIR is registered"], 1, "Article 10 of the Constitution and section 61 CrPC require production before a magistrate within 24 hours.", "Constitution 10"),
    ("arrest", "Which article gives an arrested person the right to consult a lawyer of their choice?", ["Article 4", "Article 10", "Article 19", "Article 25"], 1, "Article 10 lists the safeguards for arrested persons, including the right to a lawyer.", "Constitution 10"),
    ("arrest", "The police refuse to register your FIR for a serious crime. What is a lawful next step?", ["Give up", "Complain to the SP/DPO and, if needed, apply to the Justice of the Peace", "Pay the police", "Post about it online instead of reporting it"], 1, "Escalate in writing to senior police, and a court application under sections 22-A and 22-B CrPC can direct registration.", "CrPC 154"),
    ("arrest", "What is pre-arrest bail?", ["Bail granted after conviction", "Court protection from arrest before you are arrested", "A fine paid at the police station", "Release without any conditions"], 1, "It is granted by a court when you fear arrest on a false or malicious case.", "CrPC 498"),
    ("arrest", "A person is tortured in custody to confess. What does the Constitution say?", ["It is allowed in serious crimes", "It is allowed with a magistrate's permission", "The dignity of a person is inviolable and torture for evidence is forbidden", "Only the police may decide"], 2, "Article 14 protects dignity and prohibits torture for the purpose of extracting evidence.", "Constitution 14"),
    ("tenancy", "Can a landlord lawfully lock out a tenant without any court or Rent Controller order?", ["Yes, it's his property", "Yes, if rent is a day late", "No, eviction needs a legal process", "Yes, with two witnesses"], 2, "In most provinces eviction needs an order of the Rent Controller.", None),
    ("tenancy", "What is the best way to prove you paid rent?", ["Verbal promise", "Bank transfer or signed receipt", "Telling the neighbours", "Nothing is needed"], 1, "A written or bank record is clear evidence if there is a dispute.", None),
    ("tenancy", "How can you protect your security deposit when moving out?", ["Leave without notice", "Photograph the home and ask for the deposit in writing", "Stop paying the last month's rent", "Hand over the keys to a neighbour"], 1, "Photos and a written request give evidence of the condition and your demand.", None),
    ("consumer", "A product is defective and the seller refuses a refund. What should you do first?", ["Post a bad review only", "Send a written complaint with a deadline", "Throw the product away", "Wait a year"], 1, "A written complaint with proof of delivery is the base of any later consumer court case.", None),
    ("consumer", "Which of these is useful evidence in a consumer complaint?", ["Receipt and warranty card", "A rumour", "A guess about the price", "Nothing, the court decides without evidence"], 0, "Receipts, warranty cards, photos and messages prove what was bought and promised.", None),
    ("work", "Your employer has not paid your salary for two months. Which law deals with unpaid wages?", ["Payment of Wages Act, 1936", "Contract Act only", "Copyright law", "Customs Act"], 0, "The Payment of Wages Act lets an employee apply to the authority for wages that were withheld.", None),
    ("work", "You are told to sign a resignation or lose your job. What is wise?", ["Sign immediately", "Do not sign under pressure; ask for the reason in writing", "Delete your emails", "Stop going to work with no notice"], 1, "Signing may weaken a later wrongful-termination claim. Ask for written reasons and note the time limits.", None),
    ("work", "Where can a woman complain about workplace harassment if her employer's committee does not act?", ["The Ombudsperson", "The traffic police", "A bank", "The Election Commission"], 0, "The Protection against Harassment of Women at the Workplace Act 2010 provides for the Ombudsperson.", None),
    ("women", "Which document is most important in a marriage dispute?", ["Utility bill", "Nikah Nama", "Gym card", "Library card"], 1, "The Nikah Nama records the terms of the marriage, including mehr.", None),
    ("women", "Can daughters lawfully be excluded from inheritance?", ["Yes, if the brothers agree", "No, they have fixed shares under Islamic law", "Yes, by a verbal will", "Only if unmarried"], 1, "Female heirs have fixed shares that cannot lawfully be denied.", None),
    ("cyber", "Someone blackmails you with private photos. What should you NOT do?", ["Keep screenshots", "Report to the FIA Cyber Crime Wing", "Pay and keep paying", "Block after saving evidence"], 2, "Paying rarely ends the demands. Preserve evidence and report.", None),
    ("cyber", "Which agency handles offences under the Prevention of Electronic Crimes Act 2016?", ["FIA Cyber Crime Wing", "Pakistan Post", "Water and Power Authority", "Pakistan Railways"], 0, "The FIA's Cyber Crime Wing (NR3C) investigates PECA offences. The helpline is 1991.", None),
    ("citizen", "Which article guarantees equality before law?", ["Article 25", "Article 3", "Article 100", "Article 245"], 0, "Article 25 says all citizens are equal before law and entitled to equal protection of law.", "Constitution 25"),
    ("citizen", "Article 10-A of the Constitution guarantees:", ["Free electricity", "The right to a fair trial and due process", "A right to a government job", "Freedom from taxes"], 1, "Article 10-A guarantees a fair trial and due process.", "Constitution 10-A"),
    ("citizen", "Article 25-A requires the State to provide free and compulsory education to children aged:", ["3 to 8", "5 to 16", "10 to 20", "16 to 25"], 1, "Article 25-A covers children from five to sixteen years.", "Constitution 25-A"),
    ("citizen", "Which article gives citizens the right to information on matters of public importance?", ["Article 19-A", "Article 51", "Article 70", "Article 90"], 0, "Article 19-A, subject to reasonable restrictions imposed by law.", "Constitution 19-A"),
]

SCENARIOS = [
    {
        "topic": "arrest", "title": "The knock at the door",
        "situation": "Two police officers come to your home late in the evening and ask you to come to the station 'for a few questions' about a neighbour's complaint. They have no warrant and do not say whether you are under arrest.",
        "choices": [
            {"text": "Ask whether you are under arrest and on what grounds, call a family member and a lawyer, and say you will cooperate with them present.", "correct": True, "outcome": "Good. You have the right to know the grounds of any arrest and to consult a lawyer. Asking calmly and noting the officers' names and the time protects you.", "section_ref": "Constitution 10"},
            {"text": "Go with them quietly and answer everything without a lawyer, to show you have nothing to hide.", "correct": False, "outcome": "Risky. What you say can be used later. Even innocent people should have a lawyer present before giving a statement.", "section_ref": "Constitution 10"},
            {"text": "Refuse to open the door and switch off your phone.", "correct": False, "outcome": "This can escalate matters. Stay calm, communicate through a lawyer or family member, and ask for the officers' identity and the reason.", "section_ref": None},
        ],
    },
    {
        "topic": "tenancy", "title": "The landlord who wants you out",
        "situation": "Your landlord says he wants the house for his son and tells you to leave by Friday. Your agreement runs for another eight months and you have paid rent on time.",
        "choices": [
            {"text": "Leave by Friday to avoid trouble.", "correct": False, "outcome": "You would lose rights you may have under the agreement and rent law. A landlord generally cannot end a tenancy this way.", "section_ref": None},
            {"text": "Politely ask for the demand in writing, keep paying rent with receipts, and take advice about the Rent Controller process.", "correct": True, "outcome": "Good. Eviction normally needs a Rent Controller order. Written proof and continued payment protect you.", "section_ref": None},
            {"text": "Stop paying rent until he backs down.", "correct": False, "outcome": "Non-payment gives him a lawful reason to seek your eviction. Keep paying and keep the proof.", "section_ref": None},
        ],
    },
    {
        "topic": "consumer", "title": "The phone that stopped working",
        "situation": "Two weeks after buying a phone it will not turn on. The shop says the warranty does not cover this and refuses to help.",
        "choices": [
            {"text": "Write a complaint to the shop and the brand's customer care with your receipt and photos, giving seven days to respond.", "correct": True, "outcome": "Good. A written complaint with a deadline is the foundation of a Consumer Court case if they still refuse.", "section_ref": None},
            {"text": "Throw the phone away and buy a new one.", "correct": False, "outcome": "You lose your evidence and your money. Keep the product and the receipt.", "section_ref": None},
            {"text": "Threaten the shopkeeper in person.", "correct": False, "outcome": "Threats can get you in trouble. Use a written complaint and the Consumer Court instead.", "section_ref": None},
        ],
    },
    {
        "topic": "cyber", "title": "The message from a stranger",
        "situation": "Someone you met online sends you a screenshot of your private photos and demands money or they will send them to your family.",
        "choices": [
            {"text": "Pay once to make it stop.", "correct": False, "outcome": "Payment rarely stops blackmail; demands usually grow. Do not pay.", "section_ref": None},
            {"text": "Save the screenshots and profile link, stop replying, block after saving evidence, and report to the FIA Cyber Crime Wing.", "correct": True, "outcome": "Good. Preserve evidence, cut contact and report. Tell someone you trust for support.", "section_ref": None},
            {"text": "Delete everything and say nothing.", "correct": False, "outcome": "Without evidence the person is harder to trace, and the threat usually continues. Save everything before blocking.", "section_ref": None},
        ],
    },
]
