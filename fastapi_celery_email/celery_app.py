import os

from celery import Celery

# Broker RabbitMQ (AMQP). Usa BROKER_URL se definido, ou valor padrão do compose.
BROKER_URL = os.getenv('BROKER_URL') or 'amqp://guest:guest@rabbitmq:5672//'

celery_app = Celery(
    'fastapi_celery_email',
    broker=BROKER_URL,  # só broker; sem backend de resultados
    backend=None,
    include=['fastapi_celery_email.tasks'],
)

# Configs enxutas (sem guardar resultados)
celery_app.conf.task_ignore_result = True  # não guarda resultado (projeto simples e alto volume)
celery_app.conf.task_acks_late = True  # ACK após conclusão
celery_app.conf.worker_prefetch_multiplier = 1  # fair dispatch

# Configurações para avaliar no futuro se necessário
# celery_app.conf.task_serializer = 'json'
# celery_app.conf.accept_content = ['json']
# celery_app.conf.task_compression = 'zlib'  # compacta mensagens
