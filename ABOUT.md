# Estrutura simples para envio de 100k

Recentemente vi uma pergunta que despertou uma certa curiosidade em mim:
```
Como processar 100k tarefas (ex: envio de e-amails) utilizando pytnon?
```

No começo veio a frase "envio de e-mail é só uma request", mas os 100k chamou minha atenção, pois o sistema principal não poderia travar.
Pensando em criar tarefas à parte, lembrei do uso de Celery, mas fazia tempo que não mexia com essa lib. Foi então que resolvi montar esse projetinho para recordar alguns pontos.

### Decisões da stack (explicando de forma simples)
Meu objetivo era colocar muita coisa na fila rápido, sem travar a API, e deixar “os ajudantes” (workers) fazerem o trabalho no tempo deles. Pensando nisso, resolvi escolher os seguintes pontos:

- FastAPI
  - É leve e rápido de montar uma API. Já valida os dados pra gente e gera docs automáticas. Perfeito pra um endpoint “recebe a lista e põe na fila”.

- Celery (o “orquestrador de tarefas”)
  - Em vez de falar direto com o broker na unha (ex.: usando uma lib de baixo nível), o Celery resolve vários pepinos do mundo real: tentar de novo com espera (backoff), limitar a taxa, confirmar quando terminou, dividir bem o trabalho entre processos, programar execução pra depois, etc. Tudo pronto.

- RabbitMQ (o “correio” das mensagens)
  - Ele é o carteiro: recebe os pedidos (mensagens) e distribui para quem vai executar (workers). A gente não salva resultado, então só precisamos de um bom correio. O RabbitMQ faz isso muito bem e ainda tem uma tela web pra acompanhar o que está acontecendo.
  - A escolha aqui foi “só broker, sem armazenar resultados”. Para 100k mensagens, isso evita usar memória à toa e deixa o sistema mais estável.

### Como as peças conversam (do app até os workers)
Para ter uma estrutura "funcionando", o projeto possui alguns componentes:

- web (FastAPI): recebe sua requisição e manda um “recado” pro correio via Celery (`send_email.delay(...)`).
- rabbitmq: o correio. Ele coloca cada recado na fila certa e garante a entrega.
- worker (Celery): o ajudante que pega recados na fila e faz o trabalho (aqui, simula o envio de e‑mail).
- flower: painel pra ver como estão as filas e os ajudantes.

Um fluxo para ajudar a entender como seria a comunicação entre esses componentes:

```mermaid
sequenceDiagram
    participant C as Cliente
    participant W as FastAPI (web)
    participant Ce as Celery (publica)
    participant R as RabbitMQ
    participant WK as Worker Celery

    C->>W: POST /enqueue_email/{count}
    W->>Ce: send_email.delay(to, subject, body)
    Ce->>R: Publica mensagem (AMQP)
    R-->>WK: Entrega (QoS/prefetch)
    WK->>WK: Executa send_email()
    WK-->>R: ACK (só após concluir)
    W-->>C: 200 OK ("Enfileirado")

    Note over WK: Retries com backoff/jitter em caso de falha
    Note over R: Sem backend de resultados (fire-and-forget)
```

Algumas configurações que busquei ter no projeto para deixam tudo mais seguro:

- `task_acks_late=True`: o worker só “assina o recebido” depois de terminar. Se cair no meio, a mensagem volta pra fila.
- `worker_prefetch_multiplier=1`: cada processo pega um por vez, não deixa um worker “sequestrar” a fila toda.
- `task_ignore_result=True`: não guardamos resultado — foco em velocidade.
- Concorrência ajustável: por variável de ambiente (`WORKER_CONCURRENCY`) e pelo número de réplicas (`--scale worker=N`).
- Pode limitar a taxa (`SEND_EMAIL_RATE_LIMIT`) pra não levar bloqueio de provedor.

### Como isso resolve o problema (sem travar nada)
O envio de 100k e‑mails é pesado — mas não precisa acontecer na mesma hora que o usuário clica no botão. A solução é separar as coisas:

- A API só valida e coloca o pedido na fila. Isso é rápido e previsível.
- O RabbitMQ segura o tranco (fila = amortecedor de pico).
- Os workers vão pegando e processando no ritmo que você configurar.

Escalar fica fácil:

- Mais ajudantes (horizontal): `docker compose up --scale worker=3` (ou 5, 10…)
- Mais força por ajudante (vertical): aumente `WORKER_CONCURRENCY` no `.env`.

E se algo dá errado no caminho? Temos ACK tardio, tentativas com espera (backoff + jitter), e limite de taxa pra não apanhar do provedor.

Regra de bolso (simulação): se cada envio leva ~50–500 ms e você roda 3 workers com 8 processos cada, dá pra chegar a centenas de e‑mails por segundo. 100k saem em minutos — dependendo da rede/fornecedor.

Como é um projeto de estudo, preferi deixar simples: sem armazenar resultados e sem anexar grandes conteúdos nas mensagens. O foco é ver a fila andar, medir e aprender.

### Glossário rapidinho
- Broker: o “correio” das mensagens (RabbitMQ). Recebe, roteia e entrega para os workers.
- Worker: o processo que consome a fila e executa as tarefas.
- Enfileirar: colocar uma mensagem (tarefa) na fila para ser processada depois.
- ACK: confirmação de que a tarefa foi executada com sucesso.

### Experimente
- Suba mais de um worker e veja a diferença no Flower.
- Aumente `WORKER_CONCURRENCY` e observe o throughput.
- Teste `SEND_EMAIL_RATE_LIMIT` com valores diferentes (ex.: `200/s`, `600/m`).
- Mude o tamanho do lote no endpoint de teste: `/enqueue_email/100000`.

### Agradecimentos/referências
Apesar de já conhecer um pouco das stacks, precisei reciclar um pouco do que apresentei aqui:

- Para o FastAPI, recentemente resolvi concluir o curso que o Dunossauro criou, o [FastAPI do Zero](https://fastapidozero.dunossauro.com/). Já conclui e tenho esse projeto [neste repositório](https://github.com/danielmsilverio/fast-zero).
- Para o Celery, além de [acompanhar a documentação](https://docs.celeryq.dev/en/v5.5.3/getting-started/introduction.html), aproveitei o ótimo material do Dunossauro na [Live de Pythoin #159 - Celery](https://www.youtube.com/watch?v=ig9hbt-yKkM).
