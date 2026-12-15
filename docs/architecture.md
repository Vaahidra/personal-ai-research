# Architecture

Monorepo "Personal AI Research".

## Dossiers
- `frontend/` : application Vue 3 (Vite), port 5173.
- `backend/` : API FastAPI, port 8000, préfixe `/api`.
- `infrastructure/docker/` : init Postgres et notes du compose.
- `docker-compose.yml` : Postgres (par défaut) et Qdrant (profile `vector`).
- `docs/` : documentation.

## Ports (tous liés à 127.0.0.1 pour les services Docker)
| Service | Port |
|---|---|
| Frontend | 5173 |
| Backend | 8000 |
| Postgres | 5433 (hôte) -> 5432 |
| Qdrant | 6333 (HTTP), 6334 (gRPC) |

## Principes
- Aucune clé ou secret en dur : tout passe par `.env` (ignoré), modèle dans `.env.example`.
- Les bases de données ne sont jamais exposées hors de localhost.
- Pas de GPU requis.

## Périmètre éthique
- Informations publiques uniquement, dans le respect des restrictions des plateformes.
- Aucune identification ni profilage des résidents privés d'une adresse.
- Pas d'OSINT ni d'agent autonome à cette étape.
