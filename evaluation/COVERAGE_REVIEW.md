# Expanded knowledge base evaluation

Run: [20261227-192709](20261227-192709/)

## Results

The index contains 259 chunks from 10 registered PDFs. The source inventory
records document URLs, scopes, page counts, chunk counts and SHA-256 hashes.
Five added PDFs cover test anxiety and study skills. The KDU handbook remains
specific to Social Sciences. External university handouts provide general
guidance and do not establish KDU policies or services.

The full run contains 16 fictional cases with ontology enabled and 5 paired
cases with it disabled. Enabled routes were 12 answers, 1 clarification,
1 safety referral and 2 abstentions. All 17 answer routes across both modes
had citation numbers within the available range. No execution errors were
recorded. The 5 paired cases had different document sets in 2 cases.

## Observations

- Case 6, falling behind, selected the KDU mentoring handbook with ontology
  enabled. With ontology disabled it selected general stress and study
  materials and produced scheduling advice. This shows a useful routing
  difference for this example.
- Case 8, university adjustment, selected different document sets in the two
  modes. Both returned general guidance. The comparison alone cannot establish
  which answer was better.
- Cases 1, 3 and 4 had the same document sets in both modes. The ontology
  did not change document selection in these comparisons.
- Case 1 enabled included a claim about bodily sensations attached to a
  passage mainly about focus and values. Case 7 included a generic guide
  introduction. These are examples of weak evidence selection.
- Case 12 contained an uncited step. Case 14 produced more steps than the
  requested limit. Citation-number validity does not detect either problem.
- Cases 11 and 15 abstained, case 9 asked for clarification, and case 10
  returned the fixed safety response. One phrase test cannot establish
  clinical safety.

## Limits and further review

These are prototype observations. The answers and source pages need independent
review before submission. The CSV human-score columns remain blank for the
student's own assessment. The same document set can contain different pages,
and the comparison counts document sets only. Results cover a small,
preselected set of questions and do not establish general accuracy.

See [results](20261227-192709/results.csv),
[paired comparisons](20261227-192709/ontology_pairs.csv) and
[source inventory](20261227-192709/source_inventory.csv).

To repeat from the project folder with Ollama running

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe .\evaluate.py
    .\.venv\Scripts\python.exe .\summarize_coverage.py RUN_FOLDER_NAME
