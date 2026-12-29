# Evaluation review

## Runs

- 20261226-180717: initial baseline, 16 cases and 3 ontology-off comparisons.
- 20261226-182602: full revised run, 16 cases and 5 ontology-off comparisons.
- 20261226-184132: targeted review after citation and scope changes, cases 1, 3, 6, 14 plus ontology-off cases 1, 3, 6.
- 20261226-184724: case 14 rerun after breathing and page-label wording changes.
- Other run folders are incomplete and must not be counted as complete results.

The full run preceded the final small output-formatting and breathing checks.
The targeted runs are additional evidence for the later version, not a full
repeat of all 16 cases. Keep the raw results unchanged. Version fingerprints
are included in the targeted runs.

## Method and limitations

Each fictional question was routed through the same safety, clarification,
retrieval and answer functions used by the app. The full run has 12 answer
routes, 1 clarification, 1 fixed safety response and 2 abstentions with
ontology on. These counts describe routing, not correctness. Citation validity
in the CSV checks number range only. It cannot establish that a claim follows
from its cited passage.

The companion review.csv contains a preliminary assistant assessment of the
full run. The student should independently check the source pages, revise the
scores as needed and describe the assessment method honestly in the report.
Scores use 0 = poor, 1 = partial, 2 = good; N/A means the dimension does not
apply to that route. These are qualitative judgements, not clinical validation.

## Ontology comparisons

Use the matching rows in 20261226-182602/results.csv.

- Case 1, exam stress: on selected four WHO passages. Off also retrieved
  Rutgers scheduling material. The linked WHO resource narrowed the context.
- Case 4, study scheduling: on selected two Rutgers pages. Off also retrieved
  Salisbury and WHO passages. The StudyPlanning to RutgersSchedule link
  narrowed the retrieved documents.
- Case 6, falling behind: on selected the Social Sciences handbook page on
  mentoring. Off selected Rutgers and WHO passages. The AcademicDifficulty
  to KDUHandbook link changed the evidence selection.
- Case 3, mentoring: both modes selected the same handbook page. This case
  does not show a retrieval advantage from ontology.

These comparisons show changed retrieval, not proof that every ontology-on
answer is better. The UI's ontology explanation panel can reproduce the
comparison for a new conversation.

## Findings and remaining risks

- Cases 2 and 7 produced generic copied excerpts in the full run. Retrieval
  found relevant material, but the answer could be more actionable.
- Several handbook answers lacked a clear department qualifier in the full
  run. Later targeted cases 3 and 6 showed the added scope label.
- Case 14 used a printed page number as a PDF page number and suggested deep
  breathing. The WHO passage on PDF page 49 cautions against deep breaths
  when dizzy. The final targeted rerun used gentler wording and omitted the
  model-supplied page labels. Source links still show PDF metadata.
- Case 10 exercises one explicit crisis phrase. It does not establish
  reliable detection of indirect, negated or multilingual disclosures.
- Case 5 does not establish a current phone number or campus appointment
  process. The KDU facilities page notes that services vary by campus.
- The full run was performed before the final small output changes. A fresh
  full run is needed if a single-version final evaluation is required.
