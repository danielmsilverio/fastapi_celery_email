from http import HTTPStatus

from fastapi.testclient import TestClient

from fastapi_celery_email import tasks
from fastapi_celery_email.app import app

client = TestClient(app)


def patch_send_email_delay(monkeypatch):
    """Substitui send_email.delay para não depender do Celery real."""
    calls = []

    def fake_delay(to_address: str, subject: str, body: str):
        calls.append((to_address, subject, body))

    monkeypatch.setattr(tasks.send_email, 'delay', fake_delay)
    return calls


def test_root():
    r = client.get('/')

    assert r.status_code == HTTPStatus.OK
    assert r.json() == {'message': 'Welcome to the FastAPI Celery Email Service!'}


def test_healthz():
    r = client.get('/healthz')

    assert r.status_code == HTTPStatus.OK
    assert r.json() == {'status': 'ok'}


def test_enqueue_batch_empty():
    r = client.post('/enqueue_batch/', json={'emails': []})

    assert r.status_code == HTTPStatus.BAD_REQUEST
    assert r.json()['detail'] == 'A lista de e-mails está vazia.'


def test_enqueue_batch_success(monkeypatch):
    expected_calls = 2
    calls = patch_send_email_delay(monkeypatch)
    payload = {
        'emails': [
            {'to': 'user1@example.com', 'subject': 'S1', 'body': 'B1'},
            {'to': 'user2@example.com', 'subject': 'S2', 'body': 'B2'},
        ]
    }
    r = client.post('/enqueue_batch/', json=payload)

    assert r.status_code == HTTPStatus.OK
    assert 'Enfileirados 2 e-mails' in r.json()['message']
    assert len(calls) == expected_calls
    assert calls[0][0] == 'user1@example.com'
    assert calls[1][0] == 'user2@example.com'


def test_enqueue_batch_invalid_email():
    payload = {'emails': [{'to': 'not-an-email', 'subject': 'S', 'body': 'B'}]}
    r = client.post('/enqueue_batch/', json=payload)

    assert r.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_enqueue_email_invalid_count():
    r = client.post('/enqueue_email/0')

    assert r.status_code == HTTPStatus.BAD_REQUEST
    assert r.json()['detail'] == 'Count deve ser > 0'


def test_enqueue_email_success(monkeypatch):
    expected_calls = 3
    calls = patch_send_email_delay(monkeypatch)
    r = client.post('/enqueue_email/3')

    assert r.status_code == HTTPStatus.OK
    assert 'Enfileirados 3 e-mails de teste' in r.json()['message']
    assert len(calls) == expected_calls

    first = calls[0]

    assert first[0] == 'test0@example.com'
    assert first[1].startswith('Olá test 0')
    assert 'usuário 0' in first[2]
