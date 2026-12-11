import pytest
from fastapi.testclient import TestClient
from collections import Counter
from webapp import app
from ranking import flatten

client = TestClient(app)


def sample_request():
    data = client.get('/api/sample').json()
    return {'resume': data['resume'], 'job': data['jobs'][0]['text'],
            'method': 'bm25', 'requirements': ['PostgreSQL', 'concurrent programming']}


def test_page():
    response = client.get('/')
    assert response.status_code == 200
    assert 'Resume Wizard' in response.text


@pytest.mark.parametrize('method', ['tfidf', 'bm25', 'lexical', 'offline-hybrid'])
def test_rank_and_preserve(method):
    body = sample_request()
    body['method'] = method
    result = client.post('/api/rank', json=body)
    assert result.status_code == 200
    data = result.json()
    assert len(data['ranked']) == 12
    assert data['ranked'][0]['index'] == 1
    assert Counter(flatten(data['tailored'])) == Counter(flatten(body['resume']))
    assert data['requirements'][0]['evidence'] == [1]
    assert data['requirements'][1]['evidence'] == []
    assert data['latex'].startswith('\\documentclass')


@pytest.mark.parametrize('field,value', [('resume',{}), ('job','  '), ('method','unknown')])
def test_bad_inputs(field,value):
    body = sample_request()
    body[field] = value
    assert client.post('/api/rank',json=body).status_code == 400


def test_no_cross_bullet_evidence():
    body = sample_request()
    body['resume'] = {'name':'Test','sections':{'Work':['Python','API']}}
    body['requirements'] = ['Python API']
    response = client.post('/api/rank', json=body).json()
    assert response['requirements'][0]['evidence'] == []
