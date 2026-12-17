import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from fetch import count_registered_trials, fetch_trials

# Active statuses, best stage first.
STAGES = {
    "NOT_YET_RECRUITING": 1,
    "RECRUITING": 2,
    "ENROLLING_BY_INVITATION": 2,
    "ACTIVE_NOT_RECRUITING": 3,
}
OUTDATED = 4  # says "not started", but its main data date has already passed
NOT_ACTIVE = 9

# Phrases sponsors use when a trial stopped because too few patients joined.
LOW_ENROLMENT = re.compile(
    r"(lack of|slow|low|poor|insufficient|difficulty (in|to)) (patient )?(enrol|recruit)"
    r"|enrol+ment futility|no patients recruited",
    re.IGNORECASE,
)


def group_by_sponsor(studies):
    """Return {sponsor name: {"class": ..., "trials": [...]}}."""
    sponsors = {}
    for study in studies:
        protocol = study["protocolSection"]
        lead = protocol["sponsorCollaboratorsModule"]["leadSponsor"]
        status = protocol["statusModule"]
        main_data = status.get("primaryCompletionDateStruct", {})
        trial = {
            "nct_id": protocol["identificationModule"]["nctId"],
            "status": status["overallStatus"],
            "main_data_date": main_data.get("date"),
            "main_data_type": main_data.get("type"),
            "why_stopped": status.get("whyStopped", ""),
            "patients": protocol.get("designModule", {}).get("enrollmentInfo", {}).get("count"),
        }
        sponsor = sponsors.setdefault(lead["name"], {"class": lead.get("class"), "trials": []})
        sponsor["trials"].append(trial)
    return sponsors


def add_registered_counts(sponsors):
    """Add each sponsor's total number of registered trials, five requests at a time."""
    with ThreadPoolExecutor(max_workers=5) as pool:
        counts = pool.map(count_registered_trials, sponsors)
        for sponsor, count in zip(sponsors.values(), counts):
            sponsor["registered"] = count


def months_away(day):
    """Months from now until a date like 2027-10 or 2027-10-15. Negative if passed."""
    today = date.today()
    year, month = int(day[:4]), int(day[5:7])
    return (year - today.year) * 12 + (month - today.month)


# --- The rules. Each returns a number, and a lower number ranks higher. ---

def type_group(sponsor):
    """Companies before hospitals, universities and individuals."""
    return 1 if sponsor["class"] == "INDUSTRY" else 2


def size_group(sponsor):
    """Fewer registered trials suggests less experience, so more need for help."""
    if sponsor["registered"] <= 20:
        return 1
    if sponsor["registered"] <= 50:
        return 2
    return 3


def stage_group(trial):
    """Earlier stages leave more room to change the methods."""
    day = trial["main_data_date"]
    if trial["status"] == "NOT_YET_RECRUITING" and day and months_away(day) < 0:
        return OUTDATED
    return STAGES.get(trial["status"], NOT_ACTIVE)


def main_data_group(trial):
    """Main data due soon, or just collected, suggests a next trial is being planned."""
    if trial["status"] not in STAGES or not trial["main_data_date"]:
        return 3
    months = months_away(trial["main_data_date"])
    if trial["main_data_type"] == "ACTUAL":
        return 1 if months >= -12 else 3
    if months < 0:
        return 3  # an old estimate that was never updated
    if months <= 12:
        return 1
    return 2 if months <= 24 else 3


def patients_group(trial):
    """Smaller trials first."""
    if trial["status"] not in STAGES or trial["patients"] is None:
        return 5
    for group, limit in enumerate([50, 150, 500], start=1):
        if trial["patients"] <= limit:
            return group
    return 4


def low_enrolment_group(sponsor):
    """Companies whose trial stopped for low enrolment. Recent stops first."""
    if sponsor["class"] != "INDUSTRY":
        return 4
    groups = [4]
    for trial in sponsor["trials"]:
        if LOW_ENROLMENT.search(trial["why_stopped"]) and trial["main_data_date"]:
            years = -months_away(trial["main_data_date"]) / 12
            groups.append(1 if years <= 5 else 2 if years <= 10 else 3)
    return min(groups)


def active_count(sponsor):
    return sum(trial["status"] in STAGES for trial in sponsor["trials"])


# --- The ranking. ---

def trial_key(trial):
    return (stage_group(trial), main_data_group(trial), patients_group(trial))


def best_trial(sponsor):
    return min(sponsor["trials"], key=trial_key)


def sponsor_key(sponsor):
    """The rules in order of importance. A later rule only breaks ties."""
    return (
        active_count(sponsor) == 0,  # False sorts first, so active sponsors lead
        type_group(sponsor),
        size_group(sponsor),
        trial_key(best_trial(sponsor)),
        low_enrolment_group(sponsor),
        -active_count(sponsor),
    )


def rank_sponsors(sponsors):
    """Return (name, sponsor) pairs, best first. Full ties are in A-Z order."""
    return sorted(sponsors.items(), key=lambda item: (sponsor_key(item[1]), item[0]))


# --- The reason shown next to each sponsor. ---

STATUS_TEXT = {
    "NOT_YET_RECRUITING": "Not started yet",
    "RECRUITING": "Recruiting now",
    "ENROLLING_BY_INVITATION": "Recruiting by invitation",
    "ACTIVE_NOT_RECRUITING": "Finished recruiting, still running",
}


def main_data_text(trial):
    day = trial["main_data_date"]
    if not day:
        return "no main data date"
    if trial["main_data_type"] == "ACTUAL":
        return f"main data collected {day[:7]}"
    if months_away(day) < 0:
        return f"main data was expected {day[:7]}, record looks outdated"
    return f"main data expected {day[:7]}"


def reason(sponsor):
    """Explain a sponsor's place using the same facts the rules use."""
    kind = "Company" if sponsor["class"] == "INDUSTRY" else "Not a company"
    parts = [f"{kind} with {sponsor['registered']} registered trial(s)"]
    active = active_count(sponsor)
    if active:
        trial = best_trial(sponsor)
        parts.append(
            f"{STATUS_TEXT[trial['status']]}: {trial['patients']} patients, "
            f"{main_data_text(trial)} ({trial['nct_id']})"
        )
        if active > 1:
            parts.append(f"{active} active trials here")
    else:
        parts.append("No active trial here")
    if low_enrolment_group(sponsor) < 4:
        parts.append("Had a trial stopped for low enrolment")
    return ". ".join(parts) + "."


if __name__ == "__main__":
    sponsors = group_by_sponsor(fetch_trials("ulcerative colitis", "PHASE2"))
    add_registered_counts(sponsors)
    for position, (name, sponsor) in enumerate(rank_sponsors(sponsors), start=1):
        print(f"{position}. {name}")
        print(f"   {reason(sponsor)}")