from concurrent.futures import ThreadPoolExecutor

from fetch import count_registered_trials, fetch_trials

ACTIVE = {
    "NOT_YET_RECRUITING",
    "RECRUITING",
    "ENROLLING_BY_INVITATION",
    "ACTIVE_NOT_RECRUITING",
}


def group_by_sponsor(studies):
    """Return {sponsor name: {"class": ..., "trials": [...]}}."""
    sponsors = {}
    for study in studies:
        protocol = study["protocolSection"]
        lead = protocol["sponsorCollaboratorsModule"]["leadSponsor"]
        status = protocol["statusModule"]
        trial = {
            "nct_id": protocol["identificationModule"]["nctId"],
            "status": status["overallStatus"],
            "results_date": status.get("primaryCompletionDateStruct", {}).get("date"),
            "why_stopped": status.get("whyStopped", ""),
            "patients": protocol.get("designModule", {}).get("enrollmentInfo", {}).get("count"),
        }
        sponsor = sponsors.setdefault(lead["name"], {"class": lead.get("class"), "trials": []})
        sponsor["trials"].append(trial)
    return sponsors


def is_active(sponsor):
    """True if the sponsor has at least one trial not started, recruiting or running."""
    return any(trial["status"] in ACTIVE for trial in sponsor["trials"])


def add_registered_counts(sponsors):
    """Add each sponsor's total number of registered trials, five requests at a time."""
    with ThreadPoolExecutor(max_workers=5) as pool:
        counts = pool.map(count_registered_trials, sponsors)
        for sponsor, count in zip(sponsors.values(), counts):
            sponsor["registered"] = count


def size_group(registered):
    """1 = up to 20 registered trials, 2 = 21 to 50, 3 = above 50."""
    if registered <= 20:
        return 1
    if registered <= 50:
        return 2
    return 3


if __name__ == "__main__":
    sponsors = group_by_sponsor(fetch_trials("ulcerative colitis", "PHASE2"))
    add_registered_counts(sponsors)
    for name in ["Palisade Bio", "Abivax S.A.", "Pfizer"]:
        registered = sponsors[name]["registered"]
        print(name, registered, "-> group", size_group(registered))