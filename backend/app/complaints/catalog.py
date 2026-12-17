"""Complaint navigator: a small rules engine, no AI involved.

Each category asks a few multiple-choice questions and a function turns the answers into a recommended
forum, a checklist of evidence, ordered steps and a flag for when a lawyer is genuinely needed.
Procedures change; every result carries a note to confirm with the office before filing.
"""
from dataclasses import dataclass, field
from typing import Callable

Q = lambda id, label, *opts: {"id": id, "label": label, "options": [{"value": v, "label": l} for v, l in opts]}
YN = lambda id, label: Q(id, label, ("yes", "Yes"), ("no", "No"))


@dataclass
class Category:
    key: str
    label: str
    summary: str
    questions: list[dict]
    route: Callable[[dict], dict]


def step(title, detail):
    return {"title": title, "detail": detail, "done": False}


ESTIMATES = {
    "police": {"timeline": "An FIR is normally registered the same day. Investigation and trial can take months to years.", "cost": "Registering an FIR is free. Lawyer fees apply only if you hire one."},
    "cyber": {"timeline": "A complaint is usually verified within days to weeks; investigation can take months.", "cost": "Filing with the FIA is free."},
    "consumer": {"timeline": "A consumer court case commonly takes a few months, longer if contested.", "cost": "Court fees are small. A lawyer is optional in many provinces."},
    "workplace": {"timeline": "Labour Department conciliation takes weeks; a Labour Court case can take many months.", "cost": "Filing fees are low; a lawyer is optional but helpful."},
    "tenancy": {"timeline": "Rent Controller cases often take several months.", "cost": "Court fee plus lawyer fees if you hire one."},
    "family": {"timeline": "Family Courts must try to decide quickly, but contested cases often take many months.", "cost": "Modest court fee; lawyer fees vary widely."},
    "government": {"timeline": "Ombudsman and complaint offices usually reply within weeks to a few months.", "cost": "Free: no court fee and no lawyer needed."},
    "property": {"timeline": "Property suits are slow and can take years.", "cost": "Court fee is based on the value of the property, plus lawyer fees."},
}


def result(forum, designation, how, law, time_limit=None, alternates=(), lawyer=(), evidence=(), steps=(), subject="", relief=""):
    return {
        "forum": forum, "designation": designation, "how": how, "law": list(law), "time_limit": time_limit,
        "alternates": list(alternates), "needs_lawyer": bool(lawyer), "lawyer_reasons": list(lawyer),
        "evidence": list(evidence), "steps": list(steps), "subject": subject, "relief": relief,
        "estimate": None,
        "caveat": "Offices and procedures change. Confirm the current process with the office before you file.",
    }


# ------------------------------------------------------------------ rules
def r_police(a):
    serious = a["severity"] == "serious"
    refused = a["fir_status"] == "refused"
    lawyer = []
    if serious:
        lawyer.append("Serious offences carry heavy penalties and bail questions. A lawyer should be involved from the start.")
    if a["fir_status"] == "accused":
        lawyer.append("You are the one being accused. Speak to a lawyer before you give any statement.")
    if a["fir_status"] == "accused":
        return result("Your lawyer, then the court", "-", "Do not sign anything you have not read. Ask for the FIR copy.", ["Section 497 CrPC (bail)", "Section 498 CrPC (pre-arrest bail)"],
                      lawyer=lawyer, evidence=["Copy of the FIR", "Any summons or notice", "Proof of where you were (messages, receipts, CCTV)"],
                      steps=[step("Get the FIR copy", "You are entitled to a copy of the FIR."), step("See a lawyer today", "Bail applications are time-sensitive."), step("Keep your own record", "Write down dates, people and what was said.")],
                      subject="Application for bail", relief="Consider my application for bail and grant relief as the law permits.")
    steps = [step("Go to the police station with jurisdiction", "That is the station covering the place where it happened. Take your CNIC."),
             step("Give your complaint in writing", "Ask for it to be registered as an FIR if a cognizable offence is disclosed (section 154 CrPC). Keep a stamped copy of your application."),
             step("Get a free copy of the FIR", "Once registered you are entitled to a copy. Note the FIR number.")]
    if refused:
        steps += [step("Escalate to the SP or DPO", "Send your application to the Superintendent of Police or District Police Officer with proof you tried the station first."),
                  step("Apply to the Justice of the Peace", "If the police still refuse, an application under section 22-A / 22-B CrPC to the Sessions Judge can direct them to register the FIR. A lawyer drafts this best.")]
        lawyer.append("If the police refuse to register your complaint the next step is a court application, which a lawyer should file.")
    return result("Police station (FIR)", "The Station House Officer", "In person at the police station where the incident happened. In an emergency call 15.",
                  ["Section 154 CrPC (FIR)", "Section 22-A and 22-B CrPC (if police refuse)"], "Report as soon as you can. Delay must be explained.",
                  alternates=["Superintendent of Police / District Police Officer if the station delays", "Your province's police complaint line or Citizen Portal"],
                  lawyer=lawyer, evidence=["CNIC copy", "Names and addresses of those involved", "Date, time and place", "Witness names", "Medical report if injured", "Photos, messages, receipts or CCTV"],
                  steps=steps, subject="Application for registration of FIR", relief="Register an FIR against the persons named above and investigate the matter under the law.")


def r_cyber(a):
    lawyer = []
    if a["kind"] == "money":
        lawyer.append("Money lost online should be reported to your bank immediately as well; a lawyer helps if you want to recover it.")
    return result("FIA Cyber Crime Wing (NR3C)", "The Deputy Director, FIA Cyber Crime Circle", "Online complaint on the FIA Cyber Crime Wing portal, by helpline 1991, or at your nearest FIA Cyber Crime Circle.",
                  ["Prevention of Electronic Crimes Act 2016 (PECA)"], "Report quickly: platforms delete data and accounts disappear.",
                  alternates=["Police station, if the matter is also an ordinary crime such as threats", "The platform's own report tool, alongside the FIA complaint", "Your bank's fraud helpline, for money lost"],
                  lawyer=lawyer,
                  evidence=["Screenshots showing the account name, URL and date", "Messages, emails or call logs", "Transaction ID, bank statement or receipt (if money was lost)", "Your CNIC copy", "Phone number, email or profile link of the person"],
                  steps=[step("Preserve the evidence", "Take screenshots including the profile link and date. Do not delete the chat. Do not confront the person."),
                         step("Report to the platform or your bank", "Block and report the account. If money moved, call your bank's helpline at once."),
                         step("File with the FIA Cyber Crime Wing", "Use the online portal or helpline 1991, or visit the nearest Cyber Crime Circle with printed evidence."),
                         step("Follow the inquiry number", "You will be given a complaint number. The FIA may call you to verify and record a statement.")],
                  subject="Complaint under the Prevention of Electronic Crimes Act 2016", relief="Inquire into the matter, trace the persons responsible and take action under the Prevention of Electronic Crimes Act 2016.")


def r_consumer(a):
    lawyer = []
    if a["amount"] == "high":
        lawyer.append("Larger claims are worth having a lawyer draft, because the court can award damages and the other side will usually have one.")
    steps = [step("Send a written complaint to the seller", "Describe the problem and what you want (repair, replacement or refund). Keep proof it was received."),
             step("Give them a fair deadline", "Seven to fifteen days is common. Keep all replies."),
             step("File with the Consumer Court", "If they refuse or ignore you, file a written complaint with the Consumer Court of your district. Court fees are low and you can appear yourself in many provinces.")]
    if a["sector"] == "bank":
        return r_bank(a)
    return result("District Consumer Court", "The Presiding Officer, Consumer Court", "File a written complaint at the Consumer Court of the district where you bought the product or where the seller works.",
                  ["Punjab Consumer Protection Act 2005 (Punjab)", "Islamabad Consumer Protection Act 1995 (ICT)", "Sindh, KP and Balochistan have their own consumer protection laws"],
                  "File within the period set by your province's law, usually 30 days after the cause of the complaint is first raised with the seller. Check urgently.",
                  alternates=["Provincial Consumer Protection Council, which can mediate", "The company's customer care and head office, in writing"], lawyer=lawyer,
                  evidence=["Receipt or invoice", "Warranty card", "Photos or video of the defect", "Messages or emails with the seller", "Your written complaint and proof of delivery"], steps=steps,
                  subject="Consumer complaint for defective product or service", relief="Direct the seller to repair, replace or refund, and compensate me for the loss caused.")


def r_bank(a):
    return result("Banking Mohtasib Pakistan", "The Banking Mohtasib", "Written complaint to the Banking Mohtasib, after the bank has had a chance to resolve it.",
                  ["Banking Companies Ordinance 1962 (Banking Mohtasib)"], "Usually you must first complain to the bank and wait for its reply (about 45 days) before the Mohtasib takes it up.",
                  alternates=["State Bank of Pakistan consumer complaint portal"], evidence=["Account number and statement", "Your written complaint to the bank and its reply", "Transaction receipts or ATM slips"],
                  steps=[step("Complain to the bank in writing", "Use its complaint desk or email and keep the reference number."), step("Wait for the reply", "Banks must answer within a set time."), step("Take it to the Banking Mohtasib", "Attach the bank's reply or proof it did not reply.")],
                  subject="Complaint against a bank", relief="Direct the bank to resolve my complaint and refund any amount wrongly charged.")


def r_workplace(a):
    kind = a["kind"]
    if kind == "harassment":
        return result("Inquiry Committee, then the Ombudsperson", "The Provincial or Federal Ombudsperson for Protection against Harassment", "Complain in writing to your employer's Inquiry Committee. If there is none or you are unsatisfied, apply to the Ombudsperson within 30 days.",
                      ["Protection against Harassment of Women at the Workplace Act 2010"], "Ombudsperson complaints should be made within 30 days of the incident or of the committee's decision.",
                      lawyer=["Harassment cases are sensitive. Consider a lawyer or a women's legal aid organisation."],
                      evidence=["Written account with dates", "Messages, emails or recordings", "Witness names", "Your employment letter"],
                      steps=[step("Write down what happened", "Dates, places, words used, who saw it."), step("Complain to the Inquiry Committee", "Every organisation must have one."), step("Escalate to the Ombudsperson", "If there is no committee or its decision is unfair, apply within 30 days.")],
                      subject="Complaint of harassment at the workplace", relief="Inquire into my complaint and take action against the person responsible under the Act.")
    lawyer = ["A lawyer is advisable for wrongful termination because strict time limits apply."] if kind == "terminated" else []
    return result("Labour Department / Labour Court", "The Labour Officer", "Written complaint to the district Labour Department. For unpaid wages, apply to the Authority under the Payment of Wages Act. For termination, a grievance notice then the Labour Court or NIRC.",
                  ["Payment of Wages Act 1936", "Provincial Industrial Relations Acts and Standing Orders"], "Grievance notice for termination: usually within 90 days of the termination. Wage claims: usually within 12 months.",
                  alternates=["Employees' Old-Age Benefits Institution for unpaid pension or EOBI dues", "Federal or provincial Mohtasib for public-sector employers"], lawyer=lawyer,
                  evidence=["Appointment letter or contract", "Salary slips or bank statements", "Attendance records", "Messages with the employer", "Termination letter, if any"],
                  steps=[step("Write to your employer", "State what is owed or what was wrong, and set a deadline."), step("Send a grievance notice if dismissed", "Do this within the time limit even while you talk to the employer."), step("Approach the Labour Department", "Take copies of your documents. They may call both sides to settle it.")],
                  subject="Complaint regarding unpaid wages or wrongful termination", relief="Direct my employer to pay the amounts due to me and act according to the labour laws.")


def r_tenancy(a):
    who = a["role"]
    return result("Rent Controller", "The Rent Controller", "Application to the Rent Controller of the area where the property is located.",
                  ["Provincial Rented Premises Ordinances (for example the Punjab Rented Premises Act 2009)"], "Act soon. Eviction and arrears claims have limitation periods.",
                  alternates=["Civil Court, for a deposit claim or where no rent law applies"], lawyer=["Eviction and arrears cases are formal proceedings. A lawyer is advisable."] if a["issue"] == "eviction" else [],
                  evidence=["Written tenancy agreement", "Rent receipts or bank transfers", "Notices exchanged", "Photos of the property's condition", "Utility bills"],
                  steps=[step("Check your agreement", "Note the rent, notice period and deposit terms."), step("Send a written notice", "A legal notice by registered post is strong proof."), step("Apply to the Rent Controller", "Attach the agreement and proof of payments.")],
                  subject="Application regarding rented premises", relief=("Order the tenant to vacate and pay arrears of rent." if who == "landlord" else "Order the landlord to return my security deposit and stop unlawful interference with the premises."))


def r_family(a):
    return result("Family Court", "The Judge, Family Court", "File a plaint or petition at the Family Court of the district where the wife lives or where the matter arose.",
                  ["West Pakistan Family Courts Act 1964", "Muslim Family Laws Ordinance 1961", "Guardians and Wards Act 1890 (custody)"],
                  "Maintenance can be claimed from when it is withheld; other claims have their own limits.",
                  alternates=["Union Council, for notices under the Muslim Family Laws Ordinance", "Women's helpline or legal aid centre for support"], lawyer=["Family matters affect custody and property. A lawyer is strongly recommended."],
                  evidence=["Nikah Nama", "CNICs of both parties and children's B-forms", "Proof of expenses for maintenance", "Messages or reports relating to the dispute"],
                  steps=[step("Collect your documents", "Nikah Nama, CNICs, B-forms."), step("Speak to a lawyer", "They will decide the right petition (maintenance, khula, custody)."), step("File at the Family Court", "The court will first try reconciliation.")],
                  subject="Petition before the Family Court", relief="Decide my claim in accordance with the law.")


def r_government(a):
    if a["issue"] == "nadra":
        return result("NADRA", "The Director, NADRA Regional Office", "Visit the NADRA regional office or file a complaint through its official helpline and website.", ["NADRA Ordinance 2000"],
                      alternates=["Federal Ombudsman (Wafaqi Mohtasib), if NADRA does not respond"], evidence=["CNIC or token number", "Application or receipt", "Supporting documents"],
                      steps=[step("Ask for your token or tracking ID", "Keep the receipt."), step("Complain to the regional office", "Ask for a written reply."), step("Escalate to the Federal Ombudsman", "If delay or refusal continues.")],
                      subject="Complaint regarding NADRA service", relief="Process my application and resolve the matter without further delay.")
    if a["issue"] == "tax":
        return result("Federal Tax Ombudsman", "The Federal Tax Ombudsman", "Written complaint (no court fee) after you have raised it with the FBR office.", ["Federal Tax Ombudsman Ordinance 2000"], "Within 3 months of the act complained of.",
                      evidence=["Notice or order from FBR", "Your tax filings", "Correspondence with FBR"], steps=[step("Write to the FBR office first", "Keep a receipt."), step("File with the Tax Ombudsman", "Within the time limit.")],
                      subject="Complaint of maladministration against the tax authorities", relief="Direct the authority to correct the maladministration and grant me relief.")
    return result("Federal or Provincial Ombudsman (Mohtasib)", "The Wafaqi Mohtasib (Federal Ombudsman)", "Written complaint to the Wafaqi Mohtasib for federal bodies, or your provincial Mohtasib for provincial departments. No court fee and no lawyer needed.",
                  ["Establishment of the Office of Wafaqi Mohtasib (Ombudsman) Order 1983"], "Generally within 3 months of the matter or of the department's final reply.",
                  alternates=["Pakistan Citizen Portal", "The head of the department, in writing"], evidence=["Your application and its receipt", "Replies from the department", "Names and dates"],
                  steps=[step("Complain to the department first", "Write to its head and keep a receipt."), step("File with the Mohtasib", "Use the online form or a plain letter."), step("Attend the inquiry", "They may call the department for its explanation.")],
                  subject="Complaint of maladministration", relief="Inquire into the delay or refusal and direct the department to act according to law.")


def r_property(a):
    return result("Civil Court (and the revenue office)", "The Civil Judge", "Suit filed before the Civil Court where the property lies, after checking the revenue record (fard / registry).", ["Specific Relief Act 1877", "Transfer of Property Act 1882", "Land Revenue Act 1967"],
                  "Limitation can be as short as 30 days for some remedies and up to 12 years for possession. Check at once.",
                  alternates=["Anti-encroachment or property-grabbing special courts where they exist in your province", "Police, if forgery or criminal trespass is involved"], lawyer=["Property suits are technical and high-value. A lawyer is strongly recommended."],
                  evidence=["Registered deed or sale agreement", "Fard, mutation or registry copy", "Utility bills", "Photographs of the property", "Witness names"],
                  steps=[step("Get certified copies of the property record", "From the revenue office or Sub-Registrar."), step("See a lawyer before sending notices", "They will pick the right suit and ask for a stay if needed."), step("File the suit", "Ask for an interim order if there is a risk of sale or loss of possession.")],
                  subject="Property dispute", relief="Protect my possession and ownership of the property.")


CATEGORIES = [
    Category("police", "Crime or police matter", "Theft, assault, threats, fraud or any crime where you need the police.",
             [Q("severity", "How serious is it?", ("minor", "Minor (theft, quarrel, threat)"), ("serious", "Serious (injury, death, kidnapping, rape, large-scale fraud)")),
              Q("fir_status", "Where are you with the police?", ("none", "I have not gone to the police yet"), ("refused", "The police refused or delayed registering my complaint"), ("accused", "I am being accused or called in by the police"))], r_police),
    Category("cyber", "Online harassment or fraud", "Blackmail, fake profiles, hacking, online scams, harassment or leaked images.",
             [Q("kind", "What happened?", ("harassment", "Harassment, threats or blackmail"), ("money", "I lost money to an online scam"), ("account", "Account hacked or fake profile"))], r_cyber),
    Category("consumer", "Defective product or service", "A product that failed, a service not delivered or a seller who will not refund.",
             [Q("sector", "Who is the complaint against?", ("shop", "Shop, brand or online seller"), ("bank", "A bank")), Q("amount", "Roughly how much is involved?", ("low", "Under Rs. 100,000"), ("high", "Rs. 100,000 or more"))], r_consumer),
    Category("workplace", "Job and workplace", "Unpaid wages, dismissal or harassment at work.",
             [Q("kind", "What is the problem?", ("wages", "Unpaid salary or dues"), ("terminated", "I was fired or forced to resign"), ("harassment", "Harassment at work"))], r_workplace),
    Category("tenancy", "Rent and tenancy", "Deposit not returned, eviction, unpaid rent or landlord interference.",
             [Q("role", "You are the…", ("tenant", "Tenant"), ("landlord", "Landlord")), Q("issue", "What is the issue?", ("deposit", "Deposit or repairs"), ("eviction", "Eviction or unpaid rent"))], r_tenancy),
    Category("family", "Family matter", "Maintenance, khula, divorce paperwork or child custody.",
             [Q("issue", "What do you need?", ("maintenance", "Maintenance"), ("dissolution", "Khula or divorce"), ("custody", "Child custody"))], r_family),
    Category("government", "Government office or service", "A department that is delaying, refusing or ignoring you.",
             [Q("issue", "Which office?", ("nadra", "NADRA (CNIC, B-form, family certificate)"), ("tax", "Tax authority (FBR)"), ("other", "Another government department"))], r_government),
    Category("property", "Property dispute", "Illegal possession, forged papers, disputed sale or inheritance of land.",
             [Q("issue", "What happened?", ("possession", "Someone occupied my property"), ("fraud", "Forgery or a fraudulent sale"), ("inheritance", "Inheritance dispute"))], r_property),
]
BY_KEY = {c.key: c for c in CATEGORIES}


def public_catalog() -> list[dict]:
    return [{"key": c.key, "label": c.label, "summary": c.summary, "questions": c.questions} for c in CATEGORIES]


def evaluate(key: str, answers: dict) -> dict:
    c = BY_KEY[key]
    clean = {}
    for q in c.questions:
        allowed = {o["value"] for o in q["options"]}
        v = answers.get(q["id"])
        if v not in allowed:
            raise ValueError(f"Please answer: {q['label']}")
        clean[q["id"]] = v
    out = c.route(clean)
    out["estimate"] = {**ESTIMATES.get(key, {}), "note": "Rough guides only. Real times and costs depend on the office, the city and the case."}
    return {"answers": clean, **out}
