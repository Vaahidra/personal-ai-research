# Personal AI Research

Assistant IA privé de recherche web, d'analyse documentaire et de synthèse d'informations publiques
(lieux, organisations, entreprises, sujets). Il tourne en local, sur votre machine.

## Statut

**Étape 1 : initialisation.** Le socle est en place (frontend, backend, base de données, Docker).
Il n'y a pas encore d'agent IA, ni de collecte OSINT.

## Périmètre éthique

- Informations publiques uniquement, dans le respect des restrictions des plateformes (CGU, robots, limites d'API).
- Aucune identification ni profilage des résidents privés d'une adresse.
- Pas d'OSINT ni d'agent autonome à cette étape.

## Stack

- **Frontend** : Vue 3, Vite, TypeScript, Vuetify 3, Vue Router, Pinia, Axios (pnpm).
- **Backend** : FastAPI, Pydantic v2, SQLAlchemy 2 (async), uv, Python 3.12.
- **Infrastructure** : Docker Compose, PostgreSQL 17 (par défaut), Qdrant (optionnel, profile `vector`).

## Arborescence

```text
.
├── backend/                 API FastAPI (préfixe /api)
├── frontend/                application Vue 3 (Vite)
├── infrastructure/docker/   scripts d'init Postgres et notes Docker
├── docs/                    documentation (architecture.md)
├── docker-compose.yml       Postgres et Qdrant
└── .env.example             modèle de configuration
```

## Prérequis

- Node.js 22 ou plus
- pnpm 10
- Python 3.12 ou plus
- [uv](https://docs.astral.sh/uv/)
- Docker et Docker Compose

## Démarrage

Toutes les commandes se lancent depuis la racine du projet, sauf indication contraire.

1. **Configurer l'environnement**

   ```bash
   cp .env.example .env
   ```

   Adaptez les valeurs si besoin (voir [Variables d'environnement](#variables-denvironnement)).

2. **Lancer la base de données**

   ```bash
   docker compose up -d                    # PostgreSQL seul
   docker compose --profile vector up -d   # PostgreSQL + Qdrant
   ```

3. **Lancer le backend** (dans un terminal)

   ```bash
   cd backend
   uv sync
   uv run uvicorn app.main:app --reload --port 8000
   ```

4. **Lancer le frontend** (dans un autre terminal)

   ```bash
   cd frontend
   cp .env.example .env
   pnpm install
   pnpm dev
   ```

5. **Vérifier**

   - Interface : http://localhost:5173
   - Santé de l'API : http://localhost:8000/api/health
   - Documentation de l'API (Swagger) : http://localhost:8000/api/docs

En développement, le frontend appelle `/api`, relayé vers le backend sur le port 8000.

## Tests et qualité

```bash
# Backend (dans backend/)
uv run pytest
uv run ruff check .

# Frontend (dans frontend/)
pnpm type-check
pnpm build

# Racine
docker compose config -q
```

## Variables d'environnement

Le fichier `.env` racine est lu par le backend, et `frontend/.env` par le frontend.
Les deux sont ignorés par Git. Les modèles sont `.env.example` et `frontend/.env.example`.

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `APP_NAME` | Nom de l'application | `Personal AI Research` |
| `APP_ENV` | Environnement (`development`, `production`) | `development` |
| `APP_VERSION` | Version affichée | `0.1.0` |
| `API_PREFIX` | Préfixe des routes API | `/api` |
| `LOG_LEVEL` | Niveau de logs | `INFO` |
| `BACKEND_CORS_ORIGINS` | Origines CORS autorisées, séparées par des virgules | `http://localhost:5173` |
| `ALLOWED_HOSTS` | Hôtes acceptés dans l'en-tête Host, séparés par des virgules (sinon 400) | `localhost,127.0.0.1` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Identifiants Postgres (obligatoires pour Compose) | `par` / `change-me` / `personal_ai_research` |
| `POSTGRES_PORT` | Port hôte de Postgres | `5433` |
| `DATABASE_URL` | URL de connexion SQLAlchemy (asyncpg) | `postgresql+asyncpg://par:change-me@localhost:5433/personal_ai_research` |
| `QDRANT_URL` | URL de Qdrant | `http://localhost:6333` |
| `QDRANT_ENABLED` | Active Qdrant (à `true` seulement si lancé avec `--profile vector`) | `false` |
| `ANTHROPIC_API_KEY` | Clé API Anthropic (chat en streaming ; sans clé, `POST /api/chat` renvoie 503) | vide |
| `ANTHROPIC_MODEL` | Modèle Claude utilisé par le chat | `claude-opus-5-5` |
| `ANTHROPIC_BASE_URL` | URL de l'API Anthropic (fixée pour ne pas suivre la variable du shell) | `https://api.anthropic.com` |
| `CHAT_MAX_CONCURRENCY` | Nombre maximal de streams chat simultanés (au-delà : 429) | `2` |
| `OPENAI_API_KEY` | Clé API OpenAI (futur) | vide |
| `VITE_API_BASE_URL` (frontend) | URL de base de l'API | `/api` |
| `VITE_APP_NAME` (frontend) | Nom affiché dans l'interface | `Personal AI Research` |

> **Ne jamais versionner `.env` ni une clé API.** Les clés se renseignent uniquement dans votre `.env` local.
> `DATABASE_URL` doit rester cohérent avec `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` et `POSTGRES_PORT`.

## Ports

Tous les services Docker sont liés à `127.0.0.1` : ils ne sont pas accessibles depuis le réseau.

| Service | Port |
|---|---|
| Frontend | 5173 |
| Backend | 8000 |
| PostgreSQL | 5433 (hôte) vers 5432 (conteneur) |
| Qdrant | 6333 (HTTP), 6334 (gRPC) |

### Conflit de port

Si le port 5433 est déjà pris (par exemple par un PostgreSQL local), changez-le à deux endroits dans `.env` :

1. `POSTGRES_PORT` (port exposé par Docker) ;
2. le port dans `DATABASE_URL` (le backend doit le même port).

Puis relancez `docker compose up -d`.

## Prochaines étapes

- Orchestration des agents avec LangGraph.
- Branchement des modèles IA (Anthropic, OpenAI).
- Outils de recherche web et d'analyse documentaire.
- Mise en service de Qdrant pour la recherche sémantique.

## Documentation

- [docs/architecture.md](docs/architecture.md) : architecture, ports, principes.
- [infrastructure/docker/README.md](infrastructure/docker/README.md) : détail de l'infrastructure Docker.

## Licence

Projet distribué sous licence [MIT](LICENSE).
