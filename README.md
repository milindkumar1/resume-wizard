# Resume Wizard

A resume tailoring tool that uses information retrieval to find experience relevant to a job description. Built for CS 410 at UIUC by Milind Kumar.

[Presentation](https://docs.google.com/presentation/d/1Gfdy9vzvZH3JmP02NqWdd1VK2YwMMjMXN5dAnHYxhuE/edit)

## Getting started

Requires Python 3.11 or newer.

```bash
git clone https://github.com/milindkumar1/resume-wizard.git
cd resume-wizard
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m uvicorn webapp:app
```

On Windows, activate with `.venv\Scripts\activate`.

Open [localhost:8000](http://127.0.0.1:8000). Import a LaTeX resume using the common `\\resumeItem{...}` convention, or edit the sample JSON. Find Summer 2027 internships from [Simplify](https://github.com/SimplifyJobs/Summer2027-Internships), filter by degree or keyword, and load the employer description when supported (Greenhouse and Lever). For other employers, paste the description manually.

Select a retrieval method to rank bullets, inspect matching terms, and reorder the resume without inventing experience. Export LaTeX or JSON. Listing scores reflect title-term overlap, not eligibility or hiring probability; confirm graduation requirements and availability on the employer site.

### PDF export

For a trusted local resume template, run the Docker version with an isolated filesystem and resource limits:

```bash
docker build -t resume-wizard .
docker run --rm --read-only --tmpfs /tmp:rw,size=128m --memory=1g --cpus=2 --pids-limit=128 -p 127.0.0.1:8000:8000 resume-wizard
```

This enables PDF compilation without shell escape. Use only trusted, self-contained LaTeX templates; do not expose the compiler as a public service. Unsupported packages or external assets may require compiling the downloaded LaTeX separately.

## Retrieval methods

- **TF-IDF:** cosine similarity between weighted term vectors.
- **BM25:** term-frequency saturation and document-length normalization.
- **LSA:** similarity in a reduced-dimensional TF-IDF space.
- **Rank fusion:** combines lexical and latent semantic rankings.

All four work locally. Optional MiniLM retrieval requires `requirements-semantic.txt` and a model download. Resume Wizard reorders existing bullets within their sections rather than generating new experience.

## Evaluation

I compared the methods using a sample resume with 12 bullets and five synthetic job descriptions, then repeated the experiment with paraphrased descriptions. Relevant bullets were labeled manually.

| Method | Original recall@5 | Paraphrased recall@5 |
| --- | ---: | ---: |
| Original order | 53.3% | 53.3% |
| TF-IDF | 100% | 63.3% |
| BM25 | 100% | 63.3% |
| Lexical fusion | 100% | 63.3% |
| LSA | 95% | 66.7% |
| Offline hybrid | 95% | 66.7% |

Lexical methods performed best when terms overlapped. LSA recovered slightly more relevant bullets on paraphrased postings. The small synthetic dataset limits how broadly these results apply.

[Full results](results/evaluation.csv) · [Paraphrased results](results/paraphrased.csv)

### Real postings

A small exploratory evaluation uses paraphrased requirements from three employer postings (Smartsheet, Forward Networks, iCapital), with source URLs and single-reviewer binary relevance labels in [data/real_jobs.json](data/real_jobs.json). The same sample resume and metrics are used; these are not independently annotated full descriptions or hiring outcomes.

| Method | Real-job precision@5 | Recall@5 | nDCG@5 |
| --- | ---: | ---: | ---: |
| Original order | 80.0% | 75.4% | 0.885 |
| TF-IDF / BM25 / lexical fusion | 60.0% | 52.4% | 0.558 |
| LSA | 60.0% | 51.6% | 0.586 |
| Offline hybrid | 60.0% | 51.6% | 0.554 |

The original order outperformed the retrieval methods on this small real-job sample. The sample resume is engineering-first and the test set is narrow; stronger relevance judgments and more varied resumes are needed before generalizing.

## Testing

```bash
python -m pytest -q
python evaluate.py
python evaluate.py --jobs data/paraphrased_jobs.json --output results/paraphrased.csv
python evaluate.py --jobs data/real_jobs.json --output results/real_jobs.csv
```

The tests cover retrieval, ranking, resume export, input validation and preservation of original bullets. The optional pretrained MiniLM model is not included in the reported evaluation.
