"""Rule-based "what usually happens next" for a case.

Deliberately generic: it describes the usual stages of Pakistani court procedure for each type of case and
points to the stage the case record suggests. It never predicts an outcome and always says to confirm with
the case's advocate. When an AI provider is enabled it can personalise this; this baseline always works.
"""

STAGES = {
    "criminal": [
        ("FIR and investigation", "The police register the FIR and investigate. Bail can be sought during this stage."),
        ("Challan and cognizance", "The police submit the challan (report) and the court takes cognizance of the case."),
        ("Charge", "The court frames the charge and asks the accused to plead."),
        ("Prosecution evidence", "Prosecution witnesses give evidence and are cross-examined."),
        ("Statement of the accused", "The accused is questioned on the evidence against them (section 342 of the CrPC)."),
        ("Defence evidence and arguments", "The defence may lead evidence. Both sides then argue."),
        ("Judgment", "The court announces its verdict. Appeal lies to the higher court."),
    ],
    "civil": [
        ("Plaint and summons", "The plaint is filed and the defendant is summoned."),
        ("Written statement", "The defendant files a written statement answering the claim."),
        ("Issues", "The court frames the issues it must decide."),
        ("Evidence", "Both sides produce witnesses and documents."),
        ("Final arguments", "Lawyers argue on the evidence and the law."),
        ("Judgment and decree", "The court decides and issues a decree. Appeal or execution follows."),
    ],
    "family": [
        ("Filing and notice", "The petition is filed and notice goes to the other party."),
        ("Written reply", "The respondent replies in writing."),
        ("Reconciliation", "The Family Court must try to reconcile the parties before proceeding."),
        ("Pre-trial and issues", "The court frames the issues and may fix interim maintenance."),
        ("Evidence", "Both sides lead evidence."),
        ("Judgment", "The court decides. Appeal lies to the District Judge or High Court depending on the matter."),
    ],
    "property": [
        ("Plaint and summons", "The suit is filed and the defendants are summoned."),
        ("Interim orders", "The court may decide applications for stay or status quo."),
        ("Written statement and issues", "Defence is filed and the issues are framed."),
        ("Evidence and revenue record", "Parties lead evidence; revenue records are usually central."),
        ("Arguments and judgment", "The court hears arguments and decides."),
    ],
    "labour": [
        ("Grievance notice", "A written grievance is given to the employer, usually within a legal time limit."),
        ("Filing before the Labour Court", "If unresolved, the case goes to the Labour Court or NIRC."),
        ("Evidence", "Both sides present evidence on the dispute."),
        ("Award or judgment", "The court issues its decision."),
    ],
    "other": [
        ("Filing", "The case is filed and the other side is notified."),
        ("Reply and issues", "The other side responds and the court identifies what it must decide."),
        ("Evidence", "Both sides produce witnesses and documents."),
        ("Arguments", "Lawyers argue on the evidence and law."),
        ("Decision", "The court gives its judgment."),
    ],
}

STATUS_NOTE = {
    "stayed": "This case is stayed. Nothing moves until the stay is vacated or the higher court decides.",
    "decided": "A decision has been made. Check the time limit for appeal or review with your advocate straight away.",
    "closed": "This case is closed.",
}


def guide(case_type: str, status: str, hearing_count: int, last_outcome: str | None) -> dict:
    stages = STAGES.get(case_type, STAGES["other"])
    # Estimate a position from how many hearings have taken place: a rough pointer, not a prediction.
    idx = min(hearing_count // 2, len(stages) - 1) if status == "open" else (len(stages) - 1 if status in ("decided", "closed") else None)
    return {
        "stages": [{"title": t, "detail": d} for t, d in stages],
        "likely_stage": idx,
        "note": STATUS_NOTE.get(status),
        "last_outcome": last_outcome,
        "caveat": "This is the usual path for this kind of case, not a prediction. Your advocate can tell you where your case really stands.",
    }
