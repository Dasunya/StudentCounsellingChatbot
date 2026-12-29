# Advanced feature evaluation

The run in [advanced-20261227-182740](advanced-20261227-182740/) contains
11 turns across fictional scenarios. All 11 matched the expected routing
category, including one permitted follow-up limit. Six turns used an answer
route and all six had citation numbers within the available source range.
There were no recorded execution errors.

Mean source Precision@4 was 0.643. The calculation uses broad document
labels and counts missing result slots as non-relevant. It measures source
selection, and cannot verify whether a passage supports an individual claim.
Read the answers and passages before reporting factual accuracy.

The mentoring follow-up reached a limit because the available handbook
passages did not provide further detail. The exam-stress follow-up supplied
a grounding example supported by a retrieved passage. The adjustment
response used general guidance. The handbook applies to Social Sciences,
so its mentoring statements should not be generalized to every department.

The 12 automated regression tests passed. The live interface was also checked
for ontology trace, retrieval scores and a linked follow-up. These checks
do not establish clinical safety or performance on unseen questions.
Earlier runs in REVIEW.md describe earlier versions and should be labeled
as such.

To reproduce the tests and a fresh live run from the project folder:

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe .\evaluate_advanced.py

Ollama and the existing Chroma index are required for the live run.
