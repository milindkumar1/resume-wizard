# Resume Wizard

Resume Wizard tailors a resume to a job description by ranking and reordering existing bullets, without rewriting or inventing experience.

CS 410 · University of Illinois Urbana-Champaign · Milind Kumar

[Presentation (PDF)](presentation.pdf) · [Google Slides](https://docs.google.com/presentation/d/1Gfdy9vzvZH3JmP02NqWdd1VK2YwMMjMXN5dAnHYxhuE/edit)

## Getting started

Requires Python 3.11+.

```bash
git clone https://github.com/milindkumar1/resume-wizard.git
cd resume-wizard
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m uvicorn webapp:app
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

Open [localhost:8000](http://localhost:8000).

1. Load the sample resume or import a LaTeX resume using `\resumeItem{...}`.
2. Paste a job description or browse Summer 2027 internships from [Simplify](https://github.com/SimplifyJobs/Summer2027-Internships).
3. Select a ranking method, review the results, and export the tailored resume as LaTeX or JSON.

Job descriptions can be imported from supported Greenhouse and Lever postings. Check employer requirements separately.

## Approach

Each resume bullet is a document; the job description is the query. The app compares TF-IDF, BM25, latent semantic analysis (LSA), and reciprocal-rank fusion. Optional MiniLM embeddings are supported through `requirements-semantic.txt`.

## Results

Recall@5 measures the fraction of manually labeled relevant bullets retrieved in the top five.

| Method | Sample jobs | Paraphrased | Real jobs |
| --- | ---: | ---: | ---: |
| Original order | 53.3% | 53.3% | **75.4%** |
| TF-IDF / BM25 / lexical fusion | **100%** | 63.3% | 52.4% |
| LSA / offline hybrid | 95% | **66.7%** | 51.6% |

Keyword ranking performed well on controlled queries, but the original resume order performed best on real job requirements. The evaluation uses one resume, five sample jobs and their paraphrases, three employer-derived queries, and one reviewer.

[Controlled results](results/evaluation.csv) · [Real-job inputs](data/real_jobs.json)

## Additional options

Run tests and reproduce the evaluation:

```bash
python -m pytest -q
python evaluate.py
```

<details>
<summary>Enable PDF export with Docker</summary>

```bash
docker build -t resume-wizard .
docker run --rm --read-only --tmpfs /tmp:rw,size=128m \
  --memory=1g --cpus=2 --pids-limit=128 \
  -p 127.0.0.1:8000:8000 resume-wizard
```

Use trusted local LaTeX templates only.

</details>
