import numpy as np
import pytest
from collections import Counter
from ranking import tfidf,bm25,lsa,semantic,fuse,order,flatten,rank_scores
from tailor import reorder,latex,gaps
from evaluate import metrics

@pytest.mark.parametrize('method',[tfidf,bm25])
def test_lexical(method):
    assert order(method(['Python API','event planning'],'Python')) == [0,1]
    assert list(method(['Python API'],'unknown')) == [0]
    assert len(method([], 'query')) == 0
    assert list(method([''],'')) == [0]

class FakeEncoder:
    def encode(self, texts, normalize_embeddings):
        assert normalize_embeddings
        return [[1,0],[0,1],[1,0]]

def test_semantic_interface():
    assert order(semantic(['unrelated','relevant'],'query',FakeEncoder())) == [1,0]

def test_fusion():
    assert order(fuse([1,2,0],[0,3,1]))[0] == 1
    assert list(fuse([0,0],[0,0])) == [0,0]
    with pytest.raises(ValueError): fuse([1],[1,2])

def test_preservation():
    resume={'name':'A & B','sections':{'Work':['first','second'],'Other':['100%']}}
    updated=reorder(resume,[0,1,2])
    assert updated['sections']['Work']==['second','first']
    assert Counter(flatten(updated))==Counter(flatten(resume))
    assert resume['sections']['Work']==['first','second']
    assert r'A \& B' in latex(updated)
    assert r'100\%' in latex(updated)
    with pytest.raises(ValueError): reorder(resume,[1])

def test_gaps():
    assert gaps(['Python API'],['Python','Go'])=={'Python':'exact terms present','Go':'review manually'}

def test_metrics():
    assert metrics([1,2,3,4,5],{1,2}) == (.4,1,1)
    assert metrics([1,2,3,4,5],set()) == (0,0,0)


def test_lsa():
    docs = ['Python API service', 'Python database', 'event planning budget']
    scores = lsa(docs, 'Python API')
    assert np.isfinite(scores).all()
    assert order(scores)[0] in [0, 1]
    assert list(lsa(docs, 'unseen')) == [0, 0, 0]
    assert len(lsa([], 'query')) == 0
    assert np.isfinite(lsa(['Python'], 'Python')).all()
    assert np.allclose(lsa(docs, 'Python API'), scores)


def test_dispatch():
    docs = ['Python API', 'event planning']
    assert len(rank_scores(docs, 'Python', 'offline-hybrid')) == 2
    with pytest.raises(ValueError): rank_scores(docs, 'Python', 'unknown')
