"""Local browser interface for Resume Wizard; no resume data is persisted."""
import json
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ranking import METHODS, flatten, order, rank_scores, tokenize
from tailor import latex, reorder

ROOT = Path(__file__).parent
app = FastAPI(title='Resume Wizard')


class Request(BaseModel):
    resume: dict
    job: str = Field(min_length=1, max_length=25000)
    method: str = 'lexical'
    requirements: list[str] = Field(default_factory=list, max_length=50)


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')


def validate_resume(resume):
    if not isinstance(resume.get('name'), str) or not resume['name'].strip():
        raise ValueError('Resume needs a name')
    sections = resume.get('sections')
    if not isinstance(sections, dict) or not sections:
        raise ValueError('Resume needs a sections object')
    for name, bullets in sections.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(bullets, list):
            raise ValueError('Each section must contain a list of bullets')
        if any(not isinstance(b, str) or not b.strip() or len(b) > 3000 for b in bullets):
            raise ValueError('Bullets must be nonempty strings of at most 3000 characters')
    if not 1 <= len(flatten(resume)) <= 250:
        raise ValueError('Resume must have between 1 and 250 bullets')


def rank_request(request):
    validate_resume(request.resume)
    if not tokenize(request.job):
        raise ValueError('Job description must contain searchable text')
    if request.method not in METHODS:
        raise ValueError('Unknown retrieval method')
    bullets = flatten(request.resume)
    sections = [name for name, items in request.resume['sections'].items() for _ in items]
    model = encoder() if request.method in ('semantic', 'hybrid') else None
    scores = rank_scores(bullets, request.job, request.method, model)
    query_terms = set(tokenize(request.job))
    rows = [{'index': i, 'section': sections[i], 'bullet': bullets[i],
             'score': float(scores[i]), 'terms': sorted(query_terms & set(tokenize(bullets[i])))}
            for i in order(scores)]
    requirements = []
    for requirement in request.requirements:
        terms = set(tokenize(requirement))
        if not terms:
            continue
        evidence = [i for i, bullet in enumerate(bullets) if terms <= set(tokenize(bullet))]
        requirements.append({'requirement': requirement, 'evidence': evidence})
    tailored = reorder(request.resume, scores)
    return {'ranked': rows, 'requirements': requirements, 'tailored': tailored, 'latex': latex(tailored)}


@app.get('/')
def index():
    return FileResponse(ROOT / 'web' / 'index.html')


@app.get('/api/sample')
def sample():
    return {'resume': json.loads((ROOT / 'data/resume.json').read_text()),
            'jobs': json.loads((ROOT / 'data/jobs.json').read_text())}


@app.post('/api/rank')
def rank(request: Request):
    try:
        return rank_request(request)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except (ImportError, OSError, RuntimeError) as exc:
        raise HTTPException(503, 'Retrieval unavailable. Semantic methods require the optional model and dependencies.') from exc
