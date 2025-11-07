import random
import time

from .celery_app import celery_app

# Como
# retry_backoff=True,  # backoff exponencial
# retry_backoff_max=60,  # backoff máximo (s)


@celery_app.task(
    name='send_email',
    bind=True,
    autoretry_for=(Exception,),  # se der erro, tenta de novo automaticamente
    retry_kwargs={'max_retries': 3},  # até 3 tentativas
    retry_jitter=True,  # adiciona jitter para evitar thundering herd
)
def send_email(self, to_address: str, subject: str, body: str) -> dict:
    # Simula o envio de e-mail (I/O)
    time.sleep(random.uniform(0.05, 0.5))  # 50ms a 500ms
    return {'status': 'sent', 'to': to_address}
