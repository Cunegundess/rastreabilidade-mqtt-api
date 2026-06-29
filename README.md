# Rastreabilidade TCC

Comparação experimental entre HTTP/REST e MQTT/Event-Driven em sistemas de rastreabilidade em tempo real, utilizando RFID. Projeto de TCC de Lucas Cunegundes.

## Stack

| Camada        | Tecnologia                                      |
|---------------|-------------------------------------------------|
| Backend       | Django 5.0, Django Ninja, Python 3.12           |
| Banco         | PostgreSQL 16 (com fallback automático SQLite)  |
| Admin         | django-unfold (tema moderno, sidebar, busca)    |
| Dashboard     | Chart.js, Bootstrap 5, BI icons, CSS próprio    |
| Mensageria    | Mosquitto 2 (MQTT), paho-mqtt                   |
| Testes        | pytest, pytest-django, pytest-cov, Ninja TestClient |
| Carga         | k6 (HTTP), Python (MQTT)                        |
| i18n          | pt_BR (padrão) e en                             |
| Logs          | Rotativos (10MB, 5 backups) + JSON paralelo     |

## Arquitetura

```
                      ┌──────────────┐
  HTTP/REST ─────────▶│  Django Ninja │──┐
                      │  /api/events  │  │
                      └──────────────┘  │
                                         ├──▶ ProcessingService ──▶ PostgreSQL
                      ┌──────────────┐  │      (regra única)
  MQTT/Event-Driven ─▶│  Mosquitto   │──┘
                      │  rfid/events │
                      └──────────────┘
                           ▲
                      run_mqtt_consumer
                      (management command)
```

Ambos os protocolos compartilham o mesmo `ProcessingService` — a única diferença é o transporte. Métricas de latência, duplicação e throughput são registradas para cada evento.

## Modelos

| Modelo            | Descrição                                    |
|-------------------|----------------------------------------------|
| `Asset`           | Ativo rastreado (ex: cadeira, notebook)      |
| `RFIDTag`         | Tag EPC associada a um Asset                 |
| `Location`        | Local de leitura (Gate-A, Warehouse-1, etc)  |
| `Event`           | Evento de leitura: tag + local + timestamp + protocolo |
| `ProcessingMetrics` | Métricas detalhadas: latência, duplicação, armazenamento |

## Endpoints

### API REST (Django Ninja)
| Método | Rota             | Descrição                    |
|--------|------------------|------------------------------|
| POST   | `/api/events`    | Submeter evento RFID (HTTP)  |
| GET    | `/api/events`    | Listar eventos recentes      |
| GET    | `/api/metrics`   | Métricas agregadas           |
| GET    | `/api/events/timeline` | Eventos por minuto     |
| GET    | `/api/docs`      | Swagger UI (Ninja)           |

### Dashboard
| Rota                           | Descrição                             |
|--------------------------------|---------------------------------------|
| `/dashboard/`                  | Página principal do dashboard         |
| `/dashboard/api/metrics/`      | JSON com métricas para os charts      |
| `/dashboard/api/timeline/`     | JSON com timeline para gráfico de linha |
| `/dashboard/api/recent/`       | JSON paginado/filtrável de eventos    |

### Admin
| Rota       | Descrição                     |
|------------|-------------------------------|
| `/admin/`  | Django Admin com Unfold theme |

### i18n
| Rota       | Descrição                     |
|------------|-------------------------------|
| `/i18n/`   | `set_language` (toggle pt/en) |

## Dashboard

O dashboard em `/dashboard/` exibe:
- **4 cards** de resumo: total, HTTP, MQTT, latência média
- **Gráfico de barras**: eventos HTTP vs MQTT (total + últimas 24h)
- **Gráfico de barras**: latência p50 / p95 / p99
- **Gráfico de doughnut**: proporção únicos vs duplicatas
- **Gráfico de linha**: throughput (eventos/minuto) nos últimos 30 min
- **Tabela paginada** com filtros por protocolo, duplicata e local
- Auto-refresh a cada 5s nos charts (tabela é manual via paginação)

## Pré-requisitos

- Python 3.12+
- Docker (PostgreSQL + Mosquitto)

## Setup

```bash
git clone https://github.com/lucascunegundes/rastreabilidade-tcc
cd rastreabilidade-tcc

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Opcional: sobe PostgreSQL 16 + Mosquitto 2
docker compose up -d

python manage.py migrate
python manage.py createsuperuser

# Compila mensagens de tradução
python manage.py compilemessages

# Inicia o servidor
python manage.py runserver
```

Acesse:
- **Dashboard**: http://localhost:8000/dashboard/
- **Admin**: http://localhost:8000/admin/ (superuser criado acima)
- **API Docs**: http://localhost:8000/api/docs

## Comandos de Simulação

```bash
# Consumidor MQTT (mantém-se ouvindo rfid/events)
python manage.py run_mqtt_consumer

# Simulador de eventos (gera dados HTTP e/ou MQTT)
python manage.py run_simulator --protocol both --count 50 --interval 0.5
```

## Testes de Carga

### HTTP (k6)
```bash
k6 run k6/rest-test.js
```
Ramp-up: 10 → 50 → 100 VUs, thresholds: p95 < 500ms, p99 < 1000ms, erro < 5%.

### MQTT (Python)
```bash
python k6/mqtt-simulator.py --broker localhost --count 1000 --rate 50
```
Publica no tópico `rfid/events`, relata throughput e latências p50/p95/p99.

## Testes

```bash
# Unitários
pytest

# Com cobertura
pytest --cov=events --cov=api --cov=dashboard --cov-report=html
```

15 testes: models (6), services (5), API (4).

## Logs

| Arquivo                          | Formato | Rotação   |
|----------------------------------|---------|-----------|
| `logs/traceability.log`          | Texto   | 10MB / 5  |
| `logs/traceability.json.log`     | JSON    | 10MB / 5  |

## i18n

- Idioma padrão: `pt-br`
- Alternância via botão globo no navbar
- Mensagens em `locale/pt_BR/` e `locale/en/`
- Recompilar após alterações: `python manage.py compilemessages`

## Configuração

Variáveis de ambiente (opcionais):

| Variável            | Padrão           | Descrição              |
|---------------------|------------------|------------------------|
| `POSTGRES_HOST`     | `localhost`      | Host do PostgreSQL     |
| `POSTGRES_PORT`     | `5432`           | Porta PostgreSQL       |
| `POSTGRES_DB`       | `traceability`   | Database name          |
| `POSTGRES_USER`     | `tcc`            | Database user          |
| `POSTGRES_PASSWORD` | `tcc_pass`       | Database password      |
| `MQTT_BROKER`       | `localhost`      | Broker MQTT            |
| `MQTT_PORT`         | `1883`           | Porta MQTT             |
| `MQTT_TOPIC`        | `rfid/events`    | Tópico MQTT            |
| `DJANGO_SECRET_KEY` | `dev-secret...`  | Secret key             |
| `DJANGO_DEBUG`      | `True`           | Debug mode             |

## Superusuário padrão (dev)

- Usuário: `admin`
- Senha: `admin123`

## Estrutura do Projeto

```
rastreabilidade-tcc/
├── api/
│   ├── endpoints.py      # Django Ninja API (POST/GET events, metrics)
│   ├── schemas.py        # Pydantic schemas
│   └── urls.py
├── core/
│   ├── settings.py       # Config geral, Unfold, logging, DB
│   └── urls.py           # Rotas raiz, admin, api, dashboard, i18n
├── dashboard/
│   ├── static/dashboard/
│   │   ├── css/dashboard.css
│   │   └── js/charts.js
│   ├── templates/dashboard/index.html
│   ├── urls.py
│   └── views.py
├── events/
│   ├── management/commands/
│   │   ├── run_mqtt_consumer.py
│   │   └── run_simulator.py
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_models.py
│   │   └── test_services.py
│   ├── admin.py
│   ├── models.py
│   ├── services.py
│   └── signals.py
├── k6/
│   ├── rest-test.js
│   └── mqtt-simulator.py
├── locale/
│   ├── en/
│   └── pt_BR/
├── templates/
│   └── base.html
├── docker-compose.yml    # PostgreSQL 16 + Mosquitto 2
├── requirements.txt
└── setup.cfg
```

## Sugestão de Nome do Repositório

**`rastreabilidade-tcc`**
