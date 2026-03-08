# FastAPI Social Multi-DB

This is a FastAPI backend that will connect to 5 cloud databases:
- Supabase Postgres (Users)
- MongoDB Atlas (Posts)
- Neo4j Aura (Follows)
- Upstash Redis (Likes + Rate limit)
- TiDB Cloud (Notifications)

## Run locally (no Docker)

1) Create venv
```bash
python -m venv .venv
source .venv/bin/activate