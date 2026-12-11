# Resume Wizard — CS 410
Milind Kumar (milindk2)

## Problem
Tailoring resumes repeatedly is tedious. A job posting may describe the same skill differently from a resume. How can retrieval surface relevant evidence without inventing experience?

## Pipeline
Structured resume + plain-text posting → rank bullets → inspect top five and requirement coverage → reorder within each section → generate LaTeX.

## Methods
TF-IDF cosine similarity; BM25 with length normalization; optional MiniLM sentence embeddings and cosine similarity; reciprocal rank fusion.

## Evaluation
12 synthetic bullets, 5 synthetic postings, binary relevance labels.

| Method | P@5 | R@5 | nDCG@5 |
|---|---:|---:|---:|
| Original | .360 | .533 | .477 |
| TF-IDF | .560 | .950 | .960 |
| BM25 | .560 | .950 | .961 |
| Lexical fusion | .560 | .950 | .960 |

## Error analysis
Backend posting: API/PostgreSQL bullet retrieved correctly; deployment bullet missed. The worker pipeline is relevant to concurrent programming but lexical overlap is weak. Mentoring scores higher due to the word programming.

## Demo and limitations
Run `python tailor.py data/resume.json data/backend.txt --method bm25 --requirement PostgreSQL`. The output preserves original bullet text. Seven tests passed; sample LaTeX compiled. Pretrained semantic inference requires a model download and was not verified offline. Results are synthetic and do not prove hiring outcomes. Future work: real postings, independent judgments, semantic evaluation and automatic qualification extraction.
