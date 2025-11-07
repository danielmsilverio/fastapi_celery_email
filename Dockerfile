FROM python:3.13-slim

# Configurações padrão para containers Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Instala Poetry (sem cache para imagem menor)
RUN pip install --no-cache-dir poetry

# Copia apenas manifestos primeiro para aproveitar cache de dependências
COPY pyproject.toml ./

# Instala as dependências (sem grupo dev)
RUN poetry config installer.max-workers 10 \
    && poetry install --no-interaction --no-ansi --without dev --no-root

# Agora copia o restante do código (não invalida o cache de deps a cada alteração de código)
COPY . .

EXPOSE 8000
CMD ["poetry", "run", "uvicorn", "--host", "0.0.0.0", "fastapi_celery_email.app:app"]