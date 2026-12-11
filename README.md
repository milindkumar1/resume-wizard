# Resume Wizard

CS 410 — Milind Kumar (milindk2)

A local resume tailoring tool that treats each resume bullet as a document and the job description as a query. It ranks experience, checks exact-term qualification evidence, and generates LaTeX without changing the original bullet wording or section membership.

## Try the project

Use Python 3.11–3.13 (verified locally on 3.13).

```bash
git clone https://github.com/milindkumar1/resume-wizard.git
cd resume-wizard
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m uvicorn webapp:app
```

Open http://127.0.0.1:8000. Windows: activate with `.venv\Scripts\activate`. Select a sample job or paste your own, edit the structured resume and qualification list, choose a method, and run retrieval. Inspect the top five matches and download the reordered resume as LaTeX or JSON. Inputs are not saved by the app. Run the server only locally if using private resumes.

### Command line

```bash
python tailor.py data/resume.json data/backend.txt --method bm25 --requirement PostgreSQL --requirement 'concurrent programming'
pdflatex -output-directory=output output/resume.tex
```

LaTeX compilation requires a separate TeX installation. Input format: JSON with a name and a sections object mapping section names to arrays of strings. See [sample resume](data/resume.json).

Methods: TF-IDF cosine similarity, BM25, lexical reciprocal rank fusion, LSA (TF-IDF plus truncated SVD), and offline hybrid fusion. MiniLM and its hybrid are optional: install requirements-semantic.txt and allow the model to download. MiniLM inference was not verified in the offline environment.

## Evaluation

```bash
python evaluate.py
python evaluate.py --jobs data/paraphrased_jobs.json --output results/paraphrased.csv
```

12 fictional bullets; five original and five paraphrased synthetic postings with author-created relevance judgments. The backend paraphrase omits the deployment requirement and has a correspondingly narrower relevance set. All metrics are macro-averaged across postings. Metrics measure the global ranking rather than the section-constrained final layout.

| Method | Original P@5 | Original R@5 | Original nDCG@5 | Paraphrased P@5 | Paraphrased R@5 | Paraphrased nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|
| Original order | .360 | .533 | .477 | .320 | .533 | .470 |
| TF-IDF | .600 | 1.000 | .991 | .360 | .633 | .627 |
| BM25 | .600 | 1.000 | .991 | .360 | .633 | .627 |
| Lexical fusion | .600 | 1.000 | .991 | .360 | .633 | .627 |
| LSA | .560 | .950 | .874 | .360 | .667 | .652 |
| Offline hybrid | .560 | .950 | .950 | .360 | .667 | .652 |

See [original results](results/evaluation.csv) and [paraphrased results](results/paraphrased.csv). Lexical methods perform best on direct wording. LSA improves mean recall on paraphrases modestly, but misses all labeled bullets for the paraphrased ML posting. Ranking methods cannot recover arbitrary synonyms from this small corpus. Also, a zero-score tie is resolved by original order; a top-five hit does not always mean there was positive matching evidence.

Manual review: the original backend posting retrieves the API/PostgreSQL bullet first; an unrelated mentoring bullet ranks above the worker pipeline because of shared wording. The UI flags concurrent programming for manual review rather than asserting the skill is absent.

## Verification and limitations

18 automated tests passed locally, covering ranking, offline embeddings, fusion, LaTeX escaping, factual preservation, API validation and qualification evidence. The sample compiled to a one-page PDF. Browser screenshots were captured using the real UI and FastAPI TestClient responses; network navigation was unavailable in the sandbox. Pinned package versions match the tested environment; a fresh network installation has not been verified. The semantic model interface is tested with deterministic vectors, not real pretrained inference.

The evidence check requires terms in one bullet; it is not a hiring or ATS score. Resume text is retained rather than rewritten. The data is synthetic and jointly constructed with the labels; results do not establish generalization to real job postings.

## Presentation

[Google Slides — Resume Wizard](https://docs.google.com/presentation/d/1Gfdy9vzvZH3JmP02NqWdd1VK2YwMMjMXN5dAnHYxhuE/edit)
