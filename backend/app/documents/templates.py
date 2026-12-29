"""Legal document templates.

Each template declares its form fields (used for the wizard and for server-side validation) and a
render function that returns a list of blocks. Blocks are format-neutral so the same document can be
shown on screen, exported to PDF and exported to Word.

Block types:  title | heading | para | clause (numbered) | party (label + lines) | signatures
The wording follows common Pakistani drafting practice and is a starting point, not legal advice.
"""
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Callable

CNIC = r"^\d{5}-\d{7}-\d$"
PHONE = r"^(\+92|0)3\d{9}$"
CNIC_MSG = "Use the format 12345-1234567-1."
PHONE_MSG = "Use the format 03XXXXXXXXX."


@dataclass
class Field:
    name: str
    label: str
    type: str = "text"  # text | textarea | cnic | phone | date | number | select
    required: bool = True
    hint: str | None = None
    options: list[str] | None = None
    max_length: int = 300
    default: str | None = None


@dataclass
class Template:
    kind: str
    title: str
    description: str
    fields: list[Field]
    render: Callable[[dict], list[dict]]
    sections: list[tuple[str, list[str]]] = field(default_factory=list)  # wizard steps: (title, field names)


# ----------------------------------------------------------------------------- validation
def validate(template: Template, data: dict) -> tuple[dict, dict]:
    """Return (clean_data, errors). Unknown keys are dropped; every field is checked by type."""
    clean: dict = {}
    errors: dict = {}
    for f in template.fields:
        raw = data.get(f.name)
        value = "" if raw is None else str(raw).strip()
        if not value:
            if f.required:
                errors[f.name] = f"{f.label} is required."
            clean[f.name] = ""
            continue
        limit = 4000 if f.type == "textarea" else f.max_length
        if len(value) > limit:
            errors[f.name] = f"{f.label} must be at most {limit} characters."
            continue
        if f.type == "cnic" and not re.match(CNIC, value):
            errors[f.name] = CNIC_MSG
        elif f.type == "phone" and not re.match(PHONE, value):
            errors[f.name] = PHONE_MSG
        elif f.type == "date":
            try:
                date.fromisoformat(value)
            except ValueError:
                errors[f.name] = "Enter a valid date."
        elif f.type == "number":
            if not re.match(r"^\d{1,12}(\.\d{1,2})?$", value):
                errors[f.name] = "Enter a number without commas or symbols."
        elif f.type == "select" and f.options and value not in f.options:
            errors[f.name] = f"Choose one of: {', '.join(f.options)}."
        clean[f.name] = value
    return clean, errors


def fmt_date(iso: str) -> str:
    try:
        d = date.fromisoformat(iso)
        return f"{d.day} {d.strftime('%B %Y')}"
    except ValueError:
        return iso


def rs(amount: str) -> str:
    try:
        n = float(amount)
        return f"Rs. {n:,.0f}" if n == int(n) else f"Rs. {n:,.2f}"
    except ValueError:
        return f"Rs. {amount}"


def _extra(data: dict, key: str = "extra_clauses") -> list[str]:
    return [line.strip() for line in (data.get(key) or "").split("\n") if line.strip()]


def _sign(*parties: tuple[str, str]) -> dict:
    return {"type": "signatures", "parties": [{"label": label, "name": name} for label, name in parties]}


# ----------------------------------------------------------------------------- templates
def render_rent(d: dict) -> list[dict]:
    blocks = [
        {"type": "title", "text": "RENT AGREEMENT"},
        {"type": "para", "text": f"This Rent Agreement is made at {d['city']} on {fmt_date(d['start_date'])} between:"},
        {"type": "party", "label": "LANDLORD", "lines": [f"{d['landlord_name']}, holder of CNIC No. {d['landlord_cnic']}", f"resident of {d['landlord_address']}", '(hereinafter called the "Landlord")']},
        {"type": "para", "text": "AND"},
        {"type": "party", "label": "TENANT", "lines": [f"{d['tenant_name']}, holder of CNIC No. {d['tenant_cnic']}", f"resident of {d['tenant_address']}", '(hereinafter called the "Tenant")']},
        {"type": "para", "text": f"WHEREAS the Landlord is the lawful owner of the property situated at {d['property_address']} (the \"Premises\") and has agreed to let the Premises to the Tenant for {d['purpose'].lower()} use on the following terms and conditions:"},
        {"type": "heading", "text": "TERMS AND CONDITIONS"},
    ]
    clauses = [
        f"The tenancy shall be for a period of {d['duration_months']} months commencing on {fmt_date(d['start_date'])}.",
        f"The Tenant shall pay monthly rent of {rs(d['monthly_rent'])} to the Landlord on or before the {d['rent_due_day']} day of each month.",
        f"The Tenant has paid {rs(d['security_deposit'])} to the Landlord as a refundable security deposit, which shall be returned at the end of the tenancy after deducting any amount due for unpaid rent, utility dues or damage beyond fair wear and tear.",
    ]
    if d.get("rent_increase_percent"):
        clauses.append(f"The rent shall increase by {d['rent_increase_percent']}% after every twelve months of the tenancy.")
    clauses += [
        f"The Premises shall be used only for {d['purpose'].lower()} purposes and the Tenant shall not sub-let or part with possession of the Premises without the written consent of the Landlord.",
        "The Tenant shall pay all utility charges (electricity, gas, water and telephone) consumed during the tenancy.",
        "The Tenant shall keep the Premises in good condition and shall not make structural changes without the written consent of the Landlord. Major repairs of the structure remain the responsibility of the Landlord.",
        f"Either party may terminate this Agreement by giving {d['notice_days']} days' written notice to the other party. The Tenant shall hand over vacant possession of the Premises on termination or expiry.",
        "If the Tenant fails to pay rent for two consecutive months, the Landlord may terminate the tenancy and seek recovery of possession in accordance with law.",
        "Any dispute arising from this Agreement shall be resolved in accordance with the laws of Pakistan before the competent court at " + d["city"] + ".",
    ]
    clauses += _extra(d)
    blocks += [{"type": "clause", "text": c} for c in clauses]
    blocks.append({"type": "para", "text": "IN WITNESS WHEREOF the parties have signed this Agreement on the date written above in the presence of the following witnesses."})
    blocks.append(_sign(("Landlord", d["landlord_name"]), ("Tenant", d["tenant_name"]), ("Witness 1", ""), ("Witness 2", "")))
    return blocks


def render_affidavit(d: dict) -> list[dict]:
    return [
        {"type": "title", "text": "AFFIDAVIT"},
        {"type": "para", "text": f"I, {d['deponent_name']}, {d['relation']} {d['father_name']}, holder of CNIC No. {d['cnic']}, resident of {d['address']}, do hereby solemnly affirm and declare on oath as under:"},
        {"type": "clause", "text": f"That I am a citizen of Pakistan and competent to swear this Affidavit."},
        *[{"type": "clause", "text": line} for line in [l.strip() for l in d["statement"].split("\n") if l.strip()]],
        {"type": "clause", "text": f"That this Affidavit is sworn for the purpose of {d['purpose']}."},
        {"type": "para", "text": "DEPONENT"},
        {"type": "heading", "text": "VERIFICATION"},
        {"type": "para", "text": f"Verified on oath at {d['city']} on {fmt_date(d['date'])} that the contents of this Affidavit are true and correct to the best of my knowledge and belief and nothing has been concealed therefrom."},
        _sign(("Deponent", d["deponent_name"])),
    ]


def render_notice(d: dict) -> list[dict]:
    blocks = [
        {"type": "title", "text": "LEGAL NOTICE"},
        {"type": "para", "text": f"Date: {fmt_date(d['date'])}"},
        {"type": "para", "text": "To,"},
        {"type": "para", "text": f"{d['recipient_name']}\n{d['recipient_address']}"},
        {"type": "para", "text": f"Subject: {d['subject']}"},
        {"type": "para", "text": f"Under instructions from and on behalf of my client, {d['sender_name']} (CNIC No. {d['sender_cnic']}), resident of {d['sender_address']}, I serve you with the following legal notice:"},
        {"type": "clause", "text": "That the facts giving rise to this notice are as follows:"},
    ]
    for line in [l.strip() for l in d["facts"].split("\n") if l.strip()]:
        blocks.append({"type": "para", "text": line})
    blocks += [
        {"type": "clause", "text": f"That my client therefore calls upon you to: {d['demand']}"},
        {"type": "clause", "text": f"That you are required to comply with the above demand within {d['deadline_days']} days of receipt of this notice, failing which my client shall be constrained to initiate appropriate civil and/or criminal proceedings against you before the competent court at your risk as to cost and consequences."},
        {"type": "para", "text": "This notice is without prejudice to any other right or remedy available to my client under the law."},
        _sign(("Through", d.get("advocate_name") or "Advocate for the sender")),
    ]
    return blocks


def render_poa(d: dict) -> list[dict]:
    blocks = [
        {"type": "title", "text": "SPECIAL POWER OF ATTORNEY"},
        {"type": "para", "text": f"KNOW ALL MEN BY THESE PRESENTS that I, {d['principal_name']}, holder of CNIC No. {d['principal_cnic']}, resident of {d['principal_address']} (the \"Principal\"), do hereby appoint {d['attorney_name']}, holder of CNIC No. {d['attorney_cnic']}, resident of {d['attorney_address']} (the \"Attorney\"), as my true and lawful attorney to act in my name and on my behalf in respect of {d['subject']}, and for that purpose to do the following acts:"},
    ]
    blocks += [{"type": "clause", "text": line} for line in [l.strip() for l in d["powers"].split("\n") if l.strip()]]
    blocks += [
        {"type": "clause", "text": "To sign, execute, present and verify all applications, documents and papers necessary for the above purpose, and to appear before any office, authority or court for the same."},
        {"type": "clause", "text": "To do all other lawful acts that are necessary or incidental to the powers above."},
    ]
    if d.get("valid_until"):
        blocks.append({"type": "clause", "text": f"This Power of Attorney remains valid until {fmt_date(d['valid_until'])}, unless revoked earlier by me in writing."})
    else:
        blocks.append({"type": "clause", "text": "This Power of Attorney remains valid until revoked by me in writing."})
    blocks += [
        {"type": "para", "text": "I hereby agree to ratify and confirm all lawful acts done by my Attorney under this Power of Attorney as if they were done by me personally."},
        {"type": "para", "text": f"Executed at {d['city']} on {fmt_date(d['date'])}."},
        _sign(("Principal", d["principal_name"]), ("Attorney (accepting)", d["attorney_name"]), ("Witness 1", ""), ("Witness 2", "")),
    ]
    return blocks


def render_employment(d: dict) -> list[dict]:
    clauses = [
        f"Your designation will be {d['designation']} in the {d['department']} department.",
        f"Your monthly gross salary will be {rs(d['salary'])}, payable by the last working day of each month and subject to deduction of tax as required by law.",
        f"You will be on probation for {d['probation_months']} months. Your employment may be confirmed in writing after satisfactory completion of probation.",
        f"Your working hours will be {d['working_hours']}.",
        f"After confirmation, either party may end this employment by giving {d['notice_period_days']} days' written notice or salary in lieu of notice.",
        "You will keep all confidential information of the company secret during and after your employment.",
        "Your leave and other benefits will be as per the company policy and applicable labour laws.",
    ]
    clauses += _extra(d)
    return [
        {"type": "para", "text": d["company_name"]},
        {"type": "para", "text": d["company_address"]},
        {"type": "title", "text": "LETTER OF EMPLOYMENT"},
        {"type": "para", "text": f"Date: {fmt_date(d['date'])}"},
        {"type": "para", "text": f"Dear {d['employee_name']} (CNIC No. {d['employee_cnic']}),"},
        {"type": "para", "text": f"We are pleased to offer you employment with {d['company_name']} on the following terms, with effect from {fmt_date(d['start_date'])}."},
        *[{"type": "clause", "text": c} for c in clauses],
        {"type": "para", "text": "Please sign and return the duplicate copy of this letter as your acceptance of these terms."},
        _sign(("For the company", f"{d['signatory_name']}, {d['signatory_title']}"), ("Accepted by employee", d["employee_name"])),
    ]


def render_noc(d: dict) -> list[dict]:
    return [
        {"type": "title", "text": "NO OBJECTION CERTIFICATE"},
        {"type": "para", "text": f"Date: {fmt_date(d['date'])}"},
        {"type": "para", "text": "TO WHOM IT MAY CONCERN"},
        {"type": "para", "text": f"I, {d['issuer_name']}, holder of CNIC No. {d['issuer_cnic']}, {d['issuer_capacity']}, hereby state that I have no objection to {d['recipient_name']} (CNIC No. {d['recipient_cnic']}), my {d['relationship']}, {d['purpose']}."},
        {"type": "para", "text": (f"This certificate is valid until {fmt_date(d['valid_until'])}." if d.get("valid_until") else "This certificate is issued on the request of the above-named person for the stated purpose only.")},
        {"type": "para", "text": "I shall have no claim or objection in this regard in future."},
        _sign(("Issued by", d["issuer_name"])),
    ]


def render_application(d: dict) -> list[dict]:
    blocks = [
        {"type": "para", "text": f"Date: {fmt_date(d['date'])}"},
        {"type": "para", "text": "To,"},
        {"type": "para", "text": f"{d['authority_designation']}\n{d['authority_name']}"},
        {"type": "para", "text": f"Subject: {d['subject']}"},
        {"type": "para", "text": "Respected Sir/Madam,"},
        {"type": "para", "text": f"I, {d['applicant_name']}, holder of CNIC No. {d['cnic']}, resident of {d['address']}, respectfully submit as follows:"},
    ]
    blocks += [{"type": "clause", "text": line} for line in [l.strip() for l in d["facts"].split("\n") if l.strip()]]
    blocks.append({"type": "para", "text": f"I therefore request that you may kindly: {d['relief']}"})
    if d.get("enclosures"):
        blocks.append({"type": "para", "text": f"Enclosures: {d['enclosures']}"})
    blocks.append({"type": "para", "text": f"Yours faithfully,\n{d['applicant_name']}\nContact: {d['phone']}"})
    return blocks


F = Field
TEMPLATES: dict[str, Template] = {}


def _reg(t: Template) -> None:
    TEMPLATES[t.kind] = t


_reg(Template(
    "rent_agreement", "Rent agreement", "A residential or commercial tenancy between a landlord and a tenant.",
    [
        F("city", "City where it is signed"), F("start_date", "Tenancy starts on", "date"),
        F("landlord_name", "Landlord's full name"), F("landlord_cnic", "Landlord's CNIC", "cnic", hint="12345-1234567-1"), F("landlord_address", "Landlord's address", "textarea"),
        F("tenant_name", "Tenant's full name"), F("tenant_cnic", "Tenant's CNIC", "cnic", hint="12345-1234567-1"), F("tenant_address", "Tenant's current address", "textarea"),
        F("property_address", "Address of the rented property", "textarea"), F("purpose", "Use of property", "select", options=["Residential", "Commercial"], default="Residential"),
        F("monthly_rent", "Monthly rent (Rs.)", "number"), F("rent_due_day", "Rent is due by the … day of the month", "select", options=["5th", "7th", "10th", "15th"], default="10th"),
        F("security_deposit", "Security deposit (Rs.)", "number"), F("duration_months", "Duration in months", "number"),
        F("rent_increase_percent", "Yearly rent increase (%)", "number", required=False, hint="Leave empty for no increase"),
        F("notice_days", "Notice period to end the tenancy (days)", "number", default="30"),
        F("extra_clauses", "Extra conditions", "textarea", required=False, hint="One condition per line."),
    ],
    render_rent,
    [("Parties", ["city", "start_date", "landlord_name", "landlord_cnic", "landlord_address", "tenant_name", "tenant_cnic", "tenant_address"]),
     ("Property and money", ["property_address", "purpose", "monthly_rent", "rent_due_day", "security_deposit", "duration_months", "rent_increase_percent", "notice_days"]),
     ("Extra conditions", ["extra_clauses"])],
))
_reg(Template(
    "affidavit", "Affidavit", "A sworn statement of facts for an office, bank, court or institution.",
    [
        F("deponent_name", "Your full name"), F("relation", "Son / daughter / wife of", "select", options=["son of", "daughter of", "wife of"]),
        F("father_name", "Father's or husband's name"), F("cnic", "Your CNIC", "cnic"), F("address", "Your address", "textarea"),
        F("statement", "What you are declaring", "textarea", hint="One statement per line. Each line becomes a numbered paragraph."),
        F("purpose", "Purpose of the affidavit", hint="e.g. submission to the passport office"), F("city", "City"), F("date", "Date", "date"),
    ],
    render_affidavit,
    [("About you", ["deponent_name", "relation", "father_name", "cnic", "address"]), ("Your statement", ["statement", "purpose", "city", "date"])],
))
_reg(Template(
    "legal_notice", "Legal notice", "A formal demand before starting a court case, for example unpaid money or breach of contract.",
    [
        F("date", "Date of notice", "date"), F("sender_name", "Your full name"), F("sender_cnic", "Your CNIC", "cnic"), F("sender_address", "Your address", "textarea"),
        F("recipient_name", "Person or company receiving the notice"), F("recipient_address", "Their address", "textarea"),
        F("subject", "Subject of the notice"), F("facts", "What happened", "textarea", hint="One fact per line, in order, with dates and amounts."),
        F("demand", "What you want them to do", "textarea"), F("deadline_days", "Time to comply (days)", "number", default="15"),
        F("advocate_name", "Advocate sending the notice", required=False, hint="Optional. A notice from an advocate carries more weight."),
    ],
    render_notice,
    [("Parties", ["date", "sender_name", "sender_cnic", "sender_address", "recipient_name", "recipient_address"]), ("The dispute", ["subject", "facts", "demand", "deadline_days", "advocate_name"])],
))
_reg(Template(
    "power_of_attorney", "Power of attorney", "Authorises another person to act for you in a specific matter.",
    [
        F("city", "City where it is signed"), F("date", "Date", "date"),
        F("principal_name", "Your full name (the person giving power)"), F("principal_cnic", "Your CNIC", "cnic"), F("principal_address", "Your address", "textarea"),
        F("attorney_name", "Attorney's full name"), F("attorney_cnic", "Attorney's CNIC", "cnic"), F("attorney_address", "Attorney's address", "textarea"),
        F("subject", "What the power relates to", hint="e.g. my plot No. 12, Sector F-10, Islamabad"),
        F("powers", "Specific powers", "textarea", hint="One power per line, e.g. to sell, to sign the sale deed, to receive the price."),
        F("valid_until", "Valid until", "date", required=False, hint="Leave empty until revoked"),
    ],
    render_poa,
    [("People", ["city", "date", "principal_name", "principal_cnic", "principal_address", "attorney_name", "attorney_cnic", "attorney_address"]), ("Powers", ["subject", "powers", "valid_until"])],
))
_reg(Template(
    "employment_letter", "Employment letter", "An offer or appointment letter setting out salary, probation and notice.",
    [
        F("company_name", "Company name"), F("company_address", "Company address", "textarea"), F("date", "Date of letter", "date"),
        F("employee_name", "Employee's full name"), F("employee_cnic", "Employee's CNIC", "cnic"), F("designation", "Designation"), F("department", "Department"),
        F("start_date", "Joining date", "date"), F("salary", "Monthly gross salary (Rs.)", "number"), F("probation_months", "Probation (months)", "number", default="3"),
        F("working_hours", "Working hours", default="9:00 am to 5:00 pm, Monday to Friday"), F("notice_period_days", "Notice period (days)", "number", default="30"),
        F("signatory_name", "Signed by (name)"), F("signatory_title", "Signatory's title"), F("extra_clauses", "Extra terms", "textarea", required=False),
    ],
    render_employment,
    [("Company", ["company_name", "company_address", "date", "signatory_name", "signatory_title"]), ("Employee and terms", ["employee_name", "employee_cnic", "designation", "department", "start_date", "salary", "probation_months", "working_hours", "notice_period_days", "extra_clauses"])],
))
_reg(Template(
    "noc", "No objection certificate (NOC)", "Confirms you do not object to something another person wants to do.",
    [
        F("date", "Date", "date"), F("issuer_name", "Your full name"), F("issuer_cnic", "Your CNIC", "cnic"),
        F("issuer_capacity", "Who you are", hint="e.g. the owner of House No. 5, Street 3, Lahore"),
        F("recipient_name", "Person receiving the NOC"), F("recipient_cnic", "Their CNIC", "cnic"), F("relationship", "Their relationship to you", hint="e.g. tenant, son, employee"),
        F("purpose", "What you have no objection to", "textarea", hint="e.g. obtaining a gas connection at the above address"), F("valid_until", "Valid until", "date", required=False),
    ],
    render_noc,
    [("You", ["date", "issuer_name", "issuer_cnic", "issuer_capacity"]), ("The other person", ["recipient_name", "recipient_cnic", "relationship", "purpose", "valid_until"])],
))
_reg(Template(
    "application", "Application to an authority", "A formal application or complaint to an office such as a police station, a court or a department.",
    [
        F("date", "Date", "date"), F("applicant_name", "Your full name"), F("cnic", "Your CNIC", "cnic"), F("phone", "Your mobile number", "phone"), F("address", "Your address", "textarea"),
        F("authority_designation", "Office holder", hint="e.g. The Station House Officer"), F("authority_name", "Office or station", hint="e.g. Police Station Kohsar, Islamabad"),
        F("subject", "Subject"), F("facts", "What happened", "textarea", hint="One point per line, in order."), F("relief", "What you are asking for", "textarea"),
        F("enclosures", "Documents attached", required=False),
    ],
    render_application,
    [("About you", ["date", "applicant_name", "cnic", "phone", "address"]), ("Your application", ["authority_designation", "authority_name", "subject", "facts", "relief", "enclosures"])],
))


def template_spec(t: Template) -> dict:
    return {
        "kind": t.kind,
        "title": t.title,
        "description": t.description,
        "fields": [{k: v for k, v in f.__dict__.items() if v is not None} for f in t.fields],
        "steps": [{"title": title, "fields": names} for title, names in t.sections],
    }


def blocks_to_text(blocks: list[dict]) -> str:
    out, n = [], 0
    for b in blocks:
        t = b["type"]
        if t == "title":
            out.append(b["text"].upper())
            n = 0
        elif t == "heading":
            out.append(b["text"])
            n = 0
        elif t == "clause":
            n += 1
            out.append(f"{n}. {b['text']}")
        elif t == "party":
            out.append(f"{b['label']}: " + "; ".join(b["lines"]))
        elif t == "signatures":
            out.append("  |  ".join(f"{p['label']}: {p['name']}".strip() for p in b["parties"]))
        else:
            out.append(b["text"])
    return "\n\n".join(out)
