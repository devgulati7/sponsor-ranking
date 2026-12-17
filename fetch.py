import json
import urllib.parse
import urllib.request

API_URL = "https://clinicaltrials.gov/api/v2/studies"
# Only the fields the ranking rules use. Add new ones here.
FIELDS = ",".join([
    "NCTId",
    "LeadSponsorName",
    "LeadSponsorClass",
    "OverallStatus",
    "EnrollmentCount",
    "PrimaryCompletionDate",
    "PrimaryCompletionDateType",
    "WhyStopped",
])


def fetch_trials(condition, phase):
    """Return every trial matching the condition and phase."""
    params = {
        "query.cond": condition,
        "filter.advanced": f"AREA[Phase]{phase}",
        "pageSize": 100,
        "fields": FIELDS,
    }
    trials = []
    while True:
        url = API_URL + "?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)
        trials.extend(data.get("studies", []))
        token = data.get("nextPageToken")
        if not token:
            return trials
        params["pageToken"] = token


def count_registered_trials(sponsor_name):
    """Return how many trials this sponsor leads, for any disease."""
    params = {
        "filter.advanced": f'AREA[LeadSponsorName]"{sponsor_name}"',
        "countTotal": "true",
        "pageSize": 1,
        "fields": "NCTId",
    }
    url = API_URL + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)["totalCount"]


if __name__ == "__main__":
    trials = fetch_trials("ulcerative colitis", "PHASE2")
    print(f"Fetched {len(trials)} trials")
    print(json.dumps(trials[0], indent=2))