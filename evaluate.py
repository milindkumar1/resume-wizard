"""Evaluate rankings against hand-authored synthetic relevance labels."""
import argparse
import csv
import json
from math import log2
from pathlib import Path
from statistics import mean
from ranking import tfidf, bm25, lsa, semantic, fuse, order, flatten


def metrics(ranking, relevant, k=5):
    top = ranking[:k]
    hits = [i in relevant for i in top]
    dcg = sum(hit / log2(i+2) for i,hit in enumerate(hits))
    ideal = sum(1/log2(i+2) for i in range(min(k,len(relevant))))
    return (sum(hits)/k, sum(hits)/len(relevant) if relevant else 0, dcg/ideal if ideal else 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--semantic', action='store_true')
    p.add_argument('--jobs', type=Path, help='Alternate JSON relevance fixture')
    p.add_argument('--output', type=Path, help='CSV output path')
    args = p.parse_args()
    root = Path(__file__).parent
    bullets = flatten(json.loads((root/'data/resume.json').read_text()))
    jobs = json.loads((args.jobs or root/'data/jobs.json').read_text())
    model = None
    if args.semantic:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    rows = []
    for job in jobs:
        q = job['text']
        a,b,c = tfidf(bullets,q),bm25(bullets,q),lsa(bullets,q)
        methods = {'original': list(range(len(bullets))), 'tfidf':order(a), 'bm25':order(b), 'lexical':order(fuse(a,b)), 'lsa':order(c), 'offline-hybrid':order(fuse(a,b,c))}
        if model is not None:
            c = semantic(bullets,q,model)
            methods.update(semantic=order(c),hybrid=order(fuse(a,b,c)))
        for name, ranking in methods.items():
            rows.append([job['id'],name,*metrics(ranking,set(job['relevant'])), ' '.join(map(str,ranking[:5]))])
    output = args.output or root/'results/evaluation.csv'
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w', newline='') as f:
        w=csv.writer(f); w.writerow(['job','method','precision@5','recall@5','ndcg@5','top5_indices']); w.writerows(rows)
    for name in dict.fromkeys(r[1] for r in rows):
        print(name, *(f'{mean(r[i] for r in rows if r[1]==name):.3f}' for i in (2,3,4)))

if __name__=='__main__':
    main()
