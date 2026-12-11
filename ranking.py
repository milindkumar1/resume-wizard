"""Rank resume bullets with lexical, semantic and fused retrieval."""
import re
from collections import Counter
from math import log
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def tokenize(text):
    return re.findall(r"[a-z0-9]+(?:[+#]+)?", text.lower())


def tfidf(bullets, query):
    if not bullets or not tokenize(query):
        return np.zeros(len(bullets))
    vectorizer = TfidfVectorizer(tokenizer=tokenize, token_pattern=None)
    try:
        matrix = vectorizer.fit_transform(bullets)
    except ValueError:
        return np.zeros(len(bullets))
    return (matrix @ vectorizer.transform([query]).T).toarray().ravel()


def bm25(bullets, query, k1=1.5, b=0.75):
    docs = [Counter(tokenize(x)) for x in bullets]
    lengths = [sum(d.values()) for d in docs]
    avg = sum(lengths) / len(docs) if docs else 0
    scores = np.zeros(len(docs))
    if not avg:
        return scores
    for term in set(tokenize(query)):
        df = sum(term in d for d in docs)
        idf = log(1 + (len(docs) - df + .5) / (df + .5))
        for i, doc in enumerate(docs):
            f = doc[term]
            scores[i] += idf * f * (k1 + 1) / (f + k1 * (1-b+b*lengths[i]/avg))
    return scores


def semantic(bullets, query, model=None):
    if not bullets or not query.strip():
        return np.zeros(len(bullets))
    if model is None:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    vectors = np.asarray(model.encode([query, *bullets], normalize_embeddings=True))
    return vectors[1:] @ vectors[0]


def order(scores):
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def fuse(*scores, k=60):
    if not scores:
        return np.array([])
    if any(len(s) != len(scores[0]) for s in scores):
        raise ValueError('Score vectors must have equal length')
    result = np.zeros(len(scores[0]))
    for s in scores:
        for rank, i in enumerate(order(s), 1):
            if s[i] > 0:
                result[i] += 1 / (k + rank)
    return result


def flatten(resume):
    return [bullet for bullets in resume['sections'].values() for bullet in bullets]
