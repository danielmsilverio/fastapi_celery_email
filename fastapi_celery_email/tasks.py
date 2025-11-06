from .celery_app import celery_app
import time
import random


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def send_email(self, to_address: str, subject: str, body: str) -> dict:
    try:
        # Simula o envio de e-mail
        time.sleep(random.uniform(0.05, 0.1))  # 50ms a 100ms
        return {"status": "sent", "to": to_address}
    except Exception as e:
        self.retry(exc=e)
