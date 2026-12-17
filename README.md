# Sponsor ranking

Ranks the sponsors of Phase 2 ulcerative colitis trials on ClinicalTrials.gov by how
likely they are to need help with trial design, with a short reason for each.

## Run it

Needs Python 3.9 or later and nothing else. It takes about 25 seconds.

```
python3 rank.py
```

Example:

```
8. Palisade Bio
   Company with 5 registered trial(s). Recruiting now: 204 patients, main data expected 2027-10 (NCT07845487).
```

## How the ranking works

The rules are compared in order, like a medal table. A later rule only matters when
all the earlier ones are equal.

| Order | Rule | Ranks higher | Why |
|---|---|---|---|
| 1 | Active trial | Sponsors with a trial running or about to start | They have work to help with now |
| 2 | Type | Companies | The list is for finding customers |
| 3 | Registered trials, any disease | Up to 20, then 21 to 50, then more | Fewer trials suggests less experience |
| 4 | Stage | Not started, then recruiting, then finished recruiting | The methods get harder to change over time |
| 5 | Main data date | Due within a year, or collected in the last year | The next trial may be being planned |
| 6 | Patients | Smaller trials | Early-stage teams with limited money often run smaller trials |
| 7 | Stopped for low enrolment | Companies this happened to, recent first | Better planning might have helped |
| 8 | Active trials | More of them | More chances to help |

Rules 4 to 6 use the sponsor's best trial. If sponsors are equal on every rule, they
are listed A to Z.

I used an order instead of points because every point value would need its own
justification.

## Limits

- The registry does not show company size. The number of registered trials is only a
  rough clue, and subsidiaries are counted separately from their parent company.
- It does not say whether a sponsor has its own statisticians, or whether a drug worked.
- The label `OTHER` covers hospitals, universities, individuals and some companies.
- A registered trial usually already has a design, so some sponsors may be past the
  point where design help is useful.
- Low enrolment is found by searching the sponsor's own explanation for key phrases,
  so unusual wording can be missed.
- The cut-offs, such as 20 and 50 trials, are my judgement. They are easy to change in
  `rank.py`.

## Use of AI

I worked through the ranking with Claude. It asked me to compare pairs of sponsors,
criticised my answers and suggested options. I decided the order of the rules. Some
choices and reasons were its recommendations that I accepted, such as putting
companies first and the groups for main data dates and patients.

Claude also wrote most of the code and drafted this README. I ran each step, compared
the output and committed as I went.
