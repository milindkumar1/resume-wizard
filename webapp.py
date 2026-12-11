"""Local browser interface for Resume Wizard; no resume data is persisted."""
import json
import os
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from ranking import METHODS, flatten, order, rank_scores, tokenize
from tailor import latex, reorder
from internships import live_discover
from latex_import import import_resume, tailor_template
from job_descriptions import retrieve

ROOT = Path(__file__).parent
app = FastAPI(title='Resume Wizard')


class Request(BaseModel):
    resume: dict
    job: str = Field(min_length=1, max_length=25000)
    method: str = 'lexical'
    template: str | None = Field(default=None, max_length=100000)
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
    if request.template and import_resume(request.template) != request.resume:
        raise ValueError('Imported resume changed; reimport the template or use JSON export')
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
    return {'ranked': rows, 'requirements': requirements, 'tailored': tailored, 'latex': tailor_template(request.template, request.job, request.method, model, scores=scores) if request.template else latex(tailored)}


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

class ImportRequest(BaseModel):
    source: str = Field(min_length=1, max_length=100000)

class DiscoveryRequest(BaseModel):
    resume: dict
    keyword: str = Field(default="", max_length=150)
    degree: str | None = None

@app.post('/api/import')
def import_tex(request: ImportRequest):
    try:
        resume = import_resume(request.source)
        validate_resume(resume)
        return resume
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@app.post('/api/internships')
def internships(request: DiscoveryRequest):
    try:
        validate_resume(request.resume)
        jobs = live_discover(" ".join(flatten(request.resume)), request.keyword, request.degree)
        return {"jobs": jobs[:100], "total": len(jobs)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OSError as exc:
        raise HTTPException(503, "Internship feed unavailable; paste a job description instead.") from exc

class DescriptionRequest(BaseModel):
    url: str = Field(max_length=2000)

@app.post('/api/description')
def description(request: DescriptionRequest):
    try:
        return {"text": retrieve(request.url)}
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise HTTPException(422, "Could not retrieve this description. Open the employer link and paste the full posting.") from exc

@app.post('/api/pdf')
def pdf(request: ImportRequest):
    # Compilation of user-supplied TeX must only occur in an isolated container.
    if os.environ.get("RESUME_WIZARD_PDF") != "1":
        raise HTTPException(503, "PDF export requires the local Docker setup; download LaTeX instead.")
    executable = shutil.which("pdflatex")
    if not executable:
        raise HTTPException(503, "pdflatex is not installed.")
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "resume.tex").write_text(request.source, encoding="utf-8")
            result = subprocess.run([executable, "-no-shell-escape", "-interaction=nonstopmode",
                                     "-halt-on-error", "resume.tex"], cwd=directory,
                                    env={**os.environ, "openin_any": "p", "openout_any": "p"},
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
            output = path / "resume.pdf"
            if result.returncode or not output.exists() or output.stat().st_size > 10_000_000:
                raise HTTPException(422, "Template did not compile. Download LaTeX and compile it locally.")
            return Response(output.read_bytes(), media_type="application/pdf",
                            headers={"Content-Disposition": "attachment; filename=tailored.pdf"})
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(422, "PDF compilation timed out.") from exc
