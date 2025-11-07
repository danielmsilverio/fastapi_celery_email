# VALIDANDO ENVIO DE 100K EMAILS

> ⚠️ Recentemente vi um desafio interessante sobre envio de 100k e-mails com pyhon. Descrevi melhor sobre esse [projeto em aqui](/ABOUT.md) ⚠️

Esse é um app de demonstração que usa FastAPI + Celery + RabbitMQ (como broker) para simular o envio de 100k e-mails e observar throughput/saúde do sistema com Flower.

## Stack

- FastAPI (API para enfileirar envios)
- Celery (orquestra tarefas)
- RabbitMQ (broker AMQP; sem backend de resultados)
- Flower (UI para monitorar filas/workers)

## Requisitos

- Docker e Docker Compose

## Configuração

1) Copie o arquivo de exemplo e ajuste se necessário:

```bash
cp .env.example .env
```

Variáveis principais:

- `BROKER_URL` — URL do RabbitMQ (AMQP). O default do compose já funciona.
- `SEND_EMAIL_RATE_LIMIT` — limite de taxa por task (ex.: `100/s`, `600/m`).

## Como rodar (Docker)

```bash
docker compose build
docker compose up -d
```

Serviços e portas:

- API: http://localhost:8000
- Flower (Celery UI): http://localhost:5555
- RabbitMQ Management UI: http://localhost:15672 (user: guest, pass: guest)

Healthchecks foram configurados em todos os serviços. Você pode ver o status com:

```bash
docker compose ps
```

## Endpoints

- `POST /enqueue_batch/` — recebe um JSON com lista de e-mails e enfileira cada envio
- `POST /enqueue_email/{count}` — enfileira `count` e-mails fake (apenas para testes de carga)

Modelos (Pydantic):

```json
{
	"emails": [
		{"to": "exemplo@dominio.com", "subject": "Assunto", "body": "Corpo"}
	]
}
```

## Simular 100k

- Use o endpoint de teste com cuidado. Por exemplo:

```bash
curl -X POST http://localhost:8000/enqueue_email/100000
```

Observações:

- Para volumes altos, prefira enviar lotes menores ou enfileirar por referência (ID de lote/arquivo), não um único payload gigante.
- A taxa de processamento depende de `--concurrency` dos workers, do tipo de pool e do tempo de cada task.

## Observabilidade

- Acesse o Flower em http://localhost:5555 para ver:
	- Workers, filas, número de tasks, duração média, throughput
- Logs estruturados e métricas podem ser adicionados conforme necessidade.

## Tuning rápido

- Ajuste concorrência do worker no `compose.yaml` (parâmetro `--concurrency`).
- Em `fastapi_celery_email/celery_app.py`:
	- `worker_prefetch_multiplier=1` (fair dispatch)
	- `task_acks_late=True` (ACK após concluir)
	- `task_compression="zlib"` (reduz payload no broker)
	- `task_time_limit` / `task_soft_time_limit` (evita travas)
	- `task_annotations` com `SEND_EMAIL_RATE_LIMIT` (protege contra ban/429)
	- Sem backend de resultados por padrão (foco em fire-and-forget para alto volume).

## Rodar local (sem Docker)

Requer Python 3.13 e RabbitMQ disponível. Resumo:

```bash
poetry install
export BROKER_URL=amqp://guest:guest@localhost:5672//
poetry run uvicorn fastapi_celery_email.app:app --host 0.0.0.0 --port 8000
# Em outro terminal
poetry run celery -A fastapi_celery_email.celery_app.celery_app worker --loglevel=info --concurrency=4
```

## Avisos

- O endpoint `enqueue_email/{count}` é apenas para teste/local. Em produção, proteja por autenticação e aplique rate limiting.
- Para cargas grandes, prefira enfileirar por ID de lote/arquivo e dividir processamento em chunks.
