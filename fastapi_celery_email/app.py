from fastapi import FastAPI, HTTPException

from .schemas import BatchRequest
from .tasks import send_email

app = FastAPI()


@app.get('/')
def read_root():
    return {'message': 'Welcome to the FastAPI Celery Email Service!'}


@app.get('/healthz')
def healthz():
    """Healthcheck simples do serviço HTTP."""
    return {'status': 'ok'}


@app.post('/enqueue_batch/')
def enqueue_batch(payload: BatchRequest):
    """
    Receber uma lista de e-mails e enfileirar as tasks no Celery
    Não processa aqui - apenas enfileira e retorna
    """
    n = len(payload.emails)
    if n == 0:
        raise HTTPException(status_code=400, detail='A lista de e-mails está vazia.')

    for email in payload.emails:
        send_email.delay(email.to, email.subject, email.body)

    return {'message': 'Enfileirados {} e-mails para envio.'.format(n)}


@app.post('/enqueue_email/{count}')
def enqueue_email(count: int):
    """
    Endpoint para testes: enfileirar 'count' emails fake rapidamente.
    Usar com cuidado (no nosso exemplo, 100_000)
    """
    if count <= 0:
        raise HTTPException(status_code=400, detail='Count deve ser > 0')

    for i in range(count):
        send_email.delay(
            to_address=f'test{i}@example.com',
            subject='Olá test {}'.format(i),
            body='Este é um e-mail de teste para o usuário {}'.format(i),
        )

    return {'message': 'Enfileirados {} e-mails de teste para envio.'.format(count)}
