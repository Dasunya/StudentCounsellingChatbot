# Student Counselling Chatbot

A local Streamlit prototype using Ollama, Chroma, and an RDFLib ontology.
Use fictional questions. The app is educational and cannot provide clinical care.

## Run

Open the project in VS Code. Make sure Ollama is running and the
qwen2.5:3b and nomic-embed-text models are available. In the project terminal:

    .\.venv\Scripts\python.exe -m streamlit run app.py

## Update documents

Add a PDF to knowledge_base and register its title, scope and official URL
in sources.json. Then run:

    .\.venv\Scripts\python.exe ingest.py
    .\.venv\Scripts\python.exe build_index.py

The index builder upserts new chunks. Older chunks remain if documents change.
Review the reported older-chunk count before relying on an updated index.

## How it works

A fixed safety response handles detected crisis phrases. Other questions may
trigger clarification or retrieve passages from Chroma. The ontology links
concerns to resources and support services and adds search hints. Ollama receives
the retrieved passages and is asked to cite them. The interface shows sources
and the ontology toggle permits comparison. Answers may still be incomplete or
incorrect. Review source passages and referrals before relying on them.

The KDU handbook covers Social Sciences. Other universities' documents provide
general guidance. Service links are suggestions and should be checked against
official KDU information. Crisis detection is a limited phrase-based prototype.


## Ontology evidence

Turn on **Show technical details (for demo)** in the sidebar. This shows the
**Enable ontology** switch, the matched concern, similarity scores and the
'How the ontology was used' panel. Select 'Compare retrieval with ontology off'
to retrieve both modes for the same question. This compares retrieved passages,
not answer quality.

Diagrams: [classes](docs/ontology_classes.png),
[recommendations and referrals](docs/ontology_links.png),
[hasConcern links](docs/ontology_hasConcern.png).

## Safety and privacy

Detected crisis phrases bypass the language model. The reply lists the contacts
linked to ImmediateRisk by requiresReferral in ontology.ttl: 1333, 1926 and
1990. Check these numbers regularly. Chat messages are held in the browser
session and the models run locally. Do not enter real counselling records.

The KDU student facilities page describes counselling and notes that services
vary by campus. The Social Sciences handbook describes its own mentoring and
appointment arrangements. Check current local details before referring students.



### Follow-ups and retrieval explanations

Mira links short, typed follow-ups such as "Tell me more" to the last answered
question in the current session. New questions remain independent. Safety
disclosures are handled first. This uses a limited set of phrases.

For homesickness questions, retrieval favours passages with practical
adjustment actions and can retain two distinct chunks from the same PDF page.
The response uses general guidance from the available documents. Other
universities' services are excluded from the selected advice.

The ontology lookup traverses RDFS subclasses to find concerns. It prefers
explicit `recommendsResource` links and can use inverse `hasConcern` links
to guidance documents when no explicit recommendation exists. The ontology
panel shows class paths and the selected relationships. Technical details show
each passage's cosine similarity and weighted ranking components. Ranking scores are heuristic and are not probabilities.

## Fresh Windows setup

The working environment used Python 3.14.2, Ollama, qwen2.5:3b and
nomic-embed-text. Install Python and Ollama first. From the project folder:

    py -3.14 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    ollama pull qwen2.5:3b
    ollama pull nomic-embed-text

Start Ollama if it is not already running. Place authorised PDFs in
knowledge_base and confirm their entries in sources.json. Build the index:

    .\.venv\Scripts\python.exe ingest.py
    .\.venv\Scripts\python.exe build_index.py

Then launch the interface:

    .\.venv\Scripts\python.exe -m streamlit run app.py

The app uses local Ollama at http://localhost:11434. The browser opens the
local Streamlit address shown in the terminal. Rebuilding after edits can
leave older chunks in the existing index, as noted above.

## Evaluation

Run the offline regression tests with

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

For a live multi-turn evaluation with Ollama and the index running, use

    .\.venv\Scripts\python.exe .\evaluate_advanced.py

This writes a new `evaluation/advanced-<timestamp>/` folder with per-turn
results and a summary. Source Precision@4 uses broad document labels and
counts missing slots as non-relevant. Citation-number validity checks the
reference range only. Inspect passages and answers manually for faithfulness.
The scripted scenarios use fictional questions and do not establish clinical
safety.

With Ollama running and the index built:

    .\.venv\Scripts\python.exe evaluate.py

For a focused rerun, use e.g.:

    .\.venv\Scripts\python.exe evaluate.py --cases 1,3,6,14

Each run writes a new folder under evaluation. Review results against the
actual source passages. Use fictional questions only.

## Knowledge base

10 registered PDFs. Titles and official links are in sources.json. The PDFs,
chunks and index are not included in this repository. Download each PDF from
its link, save it in knowledge_base under the file name used in sources.json,
then run ingest.py and build_index.py. The KDU handbook covers Social Sciences
only. Other universities' documents give general guidance.

## Acknowledgements

Built with Streamlit, Ollama, qwen2.5:3b, nomic-embed-text, Chroma and RDFLib.
Source documents belong to their publishers. Generative AI tools were used to
help debug and revise the code.