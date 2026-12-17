from fetch import fetch_trials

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


if __name__ == "__main__":
    sponsors = group_by_sponsor(fetch_trials("ulcerative colitis", "PHASE2"))
    active = [s for s in sponsors.values() if is_active(s)]
    companies = [s for s in active if s["class"] == "INDUSTRY"]
    print(f"Sponsors: {len(sponsors)}")
    print(f"Active: {len(active)}, of which companies: {len(companies)}")
    print("Palisade Bio:", sponsors["Palisade Bio"])