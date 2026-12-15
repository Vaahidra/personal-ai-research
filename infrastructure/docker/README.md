# infrastructure/docker

Support du `docker-compose.yml` racine (dev local, sans GPU, pas d'image applicative).

- `postgres/init/` : scripts montés dans `/docker-entrypoint-initdb.d`. Ils ne s'exécutent
  qu'à la première création du volume `postgres_data`. Actuellement vide (schéma via migrations).
- Qdrant (profile `vector`) : healthcheck via `bash` et `/dev/tcp` (GET `/readyz`), car
  l'image n'a ni `curl` ni `wget`.

Commandes (depuis la racine, avec un `.env` copié de `.env.example`) :

    docker compose up -d                    # postgres
    docker compose --profile vector up -d   # postgres + qdrant
    docker compose --profile vector down    # arrêt, volumes conservés
