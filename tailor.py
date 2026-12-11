"""Generate an evidence-preserving resume and inspect requirement coverage."""
import argparse
import json
from pathlib import Path
from ranking import bm25, tfidf, semantic, fuse, order, flatten, tokenize


def reorder(resume, scores):
    if len(scores) != len(flatten(resume)):
        raise ValueError('One score is required per bullet')
    sections = {}
    offset = 0
    for name, bullets in resume['sections'].items():
        sections[name] = [bullets[i] for i in order(scores[offset:offset+len(bullets)])]
        offset += len(bullets)
    return {**resume, 'sections': sections}


def escape(text):
    chars = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(chars.get(c,c) for c in text)


def latex(resume):
    lines = [r'\documentclass[10pt]{article}', r'\usepackage[margin=0.75in]{geometry}', r'\usepackage[T1]{fontenc}', r'\begin{document}', r'\section*{'+escape(resume['name'])+'}']
    for name, bullets in resume['sections'].items():
        if bullets:
            lines.extend([r'\subsection*{'+escape(name)+'}', r'\begin{itemize}', *[r'\item '+escape(b) for b in bullets], r'\end{itemize}'])
    return '\n'.join(lines+[r'\end{document}'])+'\n'


def gaps(bullets, requirements):
    vocabulary = set(tokenize(' '.join(bullets)))
    return {r: ('exact terms present' if set(tokenize(r)) <= vocabulary else 'review manually') for r in requirements if tokenize(r)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('resume', type=Path)
    p.add_argument('job', type=Path)
    p.add_argument('--method', choices=['tfidf','bm25','semantic','hybrid','lexical'], default='lexical')
    p.add_argument('--output', type=Path, default=Path('output/resume.tex'))
    p.add_argument('--requirement', action='append', default=[])
    args = p.parse_args()
    resume = json.loads(args.resume.read_text())
    query = args.job.read_text()
    bullets = flatten(resume)
    if not bullets or not query.strip():
        p.error('Resume and job must contain text')
    methods = {'tfidf':tfidf,'bm25':bm25,'semantic':semantic}
    if args.method == 'lexical':
        scores = fuse(tfidf(bullets,query),bm25(bullets,query))
    elif args.method == 'hybrid':
        scores = fuse(tfidf(bullets,query),bm25(bullets,query),semantic(bullets,query))
    else:
        scores = methods[args.method](bullets,query)
    for i in order(scores)[:5]:
        print(f'{scores[i]:.4f}  {bullets[i]}')
    for requirement, status in gaps(bullets,args.requirement).items():
        print(f'{requirement}: {status}')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(latex(reorder(resume,scores)))
    print(f'Saved {args.output}')

if __name__ == '__main__':
    main()
