"""Rank resume bullets with lexical, semantic and fused retrieval."""
import re
from collections import Counter
from math import log
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize


# Remove grammatical function words, while retaining technical tokens such as C, R and Go.
STOP_WORDS = frozenset('a an the and or of to for in on at by with from as is are was were be been being that this these those it its their our your we you they can will would should must have has had'.split())


def tokenize(text):
    return [term for term in re.findall(r"[a-z0-9]+(?:[+#]+)?", text.lower())
            if term not in STOP_WORDS]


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


def lsa(bullets, query, dimensions=8):
    """Project resume TF-IDF vectors into a low-rank latent semantic space."""
    if not bullets or not tokenize(query):
        return np.zeros(len(bullets))
    vectorizer = TfidfVectorizer(tokenizer=tokenize, token_pattern=None)
    try:
        matrix = vectorizer.fit_transform(bullets)
    except ValueError:
        return np.zeros(len(bullets))
    n = min(dimensions, matrix.shape[0] - 1, matrix.shape[1] - 1)
    if n < 1:
        return tfidf(bullets, query)
    projection = TruncatedSVD(n_components=n, random_state=0)
    documents = normalize(projection.fit_transform(matrix))
    embedded_query = normalize(projection.transform(vectorizer.transform([query])))
    return (documents @ embedded_query.T).ravel()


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


METHODS = ('tfidf', 'bm25', 'lsa', 'lexical', 'offline-hybrid', 'semantic', 'hybrid')


def rank_scores(bullets, query, method='lexical', model=None):
    if method == 'lexical':
        return fuse(tfidf(bullets, query), bm25(bullets, query))
    if method == 'offline-hybrid':
        return fuse(tfidf(bullets, query), bm25(bullets, query), lsa(bullets, query))
    if method == 'hybrid':
        return fuse(tfidf(bullets, query), bm25(bullets, query), semantic(bullets, query, model))
    if method == 'semantic':
        return semantic(bullets, query, model)
    methods = {'tfidf': tfidf, 'bm25': bm25, 'lsa': lsa}
    if method not in methods:
        raise ValueError('Unknown retrieval method')
    return methods[method](bullets, query)
