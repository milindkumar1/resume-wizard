# Resume Wizard

**Final Presentation:** [PDF](presentation.pdf) | [Google Slides](https://docs.google.com/presentation/d/1Gfdy9vzvZH3JmP02NqWdd1VK2YwMMjMXN5dAnHYxhuE/edit)

Resume Wizard ranks existing resume bullets against a job description using information retrieval. It reorders relevant experience without rewriting or inventing any bullets.

**CS 410 · University of Illinois Urbana-Champaign · Milind Kumar**

[Final presentation](https://docs.google.com/presentation/d/1Gfdy9vzvZH3JmP02NqWdd1VK2YwMMjMXN5dAnHYxhuE/edit)

## Try it

Requires Python 3.11+.

```bash
git clone https://github.com/milindkumar1/resume-wizard.git
cd resume-wizard
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m uvicorn webapp:app
```

Open **http://localhost:8000**. You can start with the sample resume or import a LaTeX resume that uses `\resumeItem{...}`. Choose a job description, select a ranking method, inspect the results, and download the reordered resume as LaTeX or JSON.

The internship search tab also pulls Summer 2027 listings from [Simplify](https://github.com/SimplifyJobs/Summer2027-Internships). When available, Resume Wizard loads the full job description from Greenhouse or Lever. Otherwise, paste the posting yourself. Search relevance does not establish eligibility; check the employer's requirements before applying.

**PDF export:** Run the app in its local Docker container to enable LaTeX-to-PDF compilation:

```bash
docker build -t resume-wizard .
docker run --rm --read-only --tmpfs /tmp:rw,size=128m --memory=1g --cpus=2 --pids-limit=128 -p 127.0.0.1:8000:8000 resume-wizard
```

Use trusted local LaTeX templates only.

## How it works

Each resume bullet is treated as a document and a job description as the query. TF-IDF, BM25, and latent semantic analysis (LSA) rank the bullets; reciprocal-rank fusion combines rankings. Optional MiniLM embeddings are available through `requirements-semantic.txt`. The output changes bullet order within resume sections, not their wording.

## Evaluation

Recall@5 measures how many manually labeled relevant bullets appear in the top five. The controlled dataset uses 12 bullets and five synthetic jobs, plus five paraphrased versions.

| Method | Original jobs | Paraphrased jobs |
| --- | ---: | ---: |
| Original order | 53.3% | 53.3% |
| TF-IDF / BM25 / lexical fusion | **100%** | 63.3% |
| LSA / offline hybrid | 95% | **66.7%** |

On a separate exploratory set of three employer-derived queries (Smartsheet, Forward Networks, and iCapital), the original order performed better: **75.4% Recall@5**, versus **52.4%** for TF-IDF, BM25, and lexical fusion. The small dataset uses one resume and one reviewer, so it is not evidence of better hiring outcomes. See [real-job inputs](data/real_jobs.json) and [controlled results](results/evaluation.csv).

## Tests

```bash
python -m pytest -q
python evaluate.py
```

The tests cover ranking, input validation, and preservation of resume content.
