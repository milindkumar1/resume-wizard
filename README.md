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

Open [localhost:8000](http://127.0.0.1:8000). Choose a sample job or enter your own job description, edit the resume, and select a retrieval method. The app displays ranked bullets, highlights matching terms, checks qualifications, and exports a tailored resume as LaTeX or JSON.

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

## Testing

```bash
python -m pytest -q
python evaluate.py
python evaluate.py --jobs data/paraphrased_jobs.json --output results/paraphrased.csv
```

The tests cover retrieval, ranking, resume export, input validation and preservation of original bullets. The optional pretrained MiniLM model is not included in the reported evaluation.
