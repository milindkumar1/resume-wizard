# Resume Wizard

CS 410 | Milind Kumar | Resume Tailoring Using Information Retrieval and Semantic Matching

Rank resume bullets against a job description, inspect the five best matches, and generate a LaTeX resume that moves stronger matches up within each section. Original text is preserved; no experience is generated or rewritten.

## Run

Python 3.11 is recommended.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest
python -m pytest -q
python tailor.py data/resume.json data/backend.txt --method bm25 --requirement PostgreSQL --requirement 'concurrent programming'
python evaluate.py
```

Output is `output/resume.tex`. Compile using `pdflatex -output-directory=output output/resume.tex` if TeX is installed. Input JSON uses a name and a sections object mapping section titles to arrays of bullet strings; the job is plain text. See data/resume.json. Use fictional or anonymized data in shared repositories.

Methods: tfidf, bm25, lexical (reciprocal rank fusion of both), semantic, and hybrid (fusion including semantic). For the last two, install requirements-semantic.txt; first invocation downloads sentence-transformers/all-MiniLM-L6-v2. Run `python evaluate.py --semantic` to include these methods.

## Evaluation

Five synthetic job descriptions, twelve fictional resume bullets, and constructed binary relevance judgments. Metrics compare global retrieval rankings, not the final section-constrained layout.

| Method | P@5 | R@5 | nDCG@5 |
|---|---:|---:|---:|
| Original | .360 | .533 | .477 |
| TF-IDF | .560 | .950 | .960 |
| BM25 | .560 | .950 | .961 |
| Lexical fusion | .560 | .950 | .960 |

BM25 retrieved the API/PostgreSQL bullet for the backend posting but missed the container deployment bullet (index 2). The worker pipeline ranked below a mentoring bullet because the posting says concurrent programming rather than workers and queues. For the frontend posting BM25 placed all three labeled relevant bullets first.

The semantic encoder interface is tested using deterministic vectors, but pretrained model inference was not run in the offline build environment. No semantic performance is claimed. The relevance labels and documents were constructed together, so results may overestimate real-world performance. Exact-term coverage is a diagnostic, not proof of qualifications; requirements are supplied using --requirement. No automatic rewriting or arbitrary LaTeX import is implemented. Global top-five scores need not match the first five bullets in the generated document.

See results/evaluation.csv for per-job scores and presentation.md for the presentation outline. Seven tests passed locally and the generated sample compiled to a one-page PDF. The test environment used NumPy 2.3.5 and scikit-learn 1.8.0; the pinned installation was not independently tested.
