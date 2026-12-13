# Automated Retail Systems Using AI and Cloud

A dependency-free Python base project: a cloud-deployable retail API with built-in AI.

| Part | File | What it does |
|---|---|---|
| Cloud API | `app.py` | REST endpoints, reads `PORT` from env (Cloud Run / Heroku / ECS ready) |
| Data | `db.py` | SQLite store + generated 30-day sales history |
| AI | `ai.py` | Demand forecasting (linear trend), "bought together" recommendations, automatic restock plan |
| Deploy | `Dockerfile` | Container image for any cloud |

## Run locally
    python app.py
    curl localhost:8080/products
    curl localhost:8080/forecast/milk       # 7-day demand forecast
    curl localhost:8080/recommend/bread     # AI recommendations
    curl localhost:8080/restock             # automated reorder plan
    curl -X POST localhost:8080/orders -d '{"items":[{"sku":"milk","qty":2}]}'

## Deploy to the cloud
    docker build -t retail-ai .
    gcloud run deploy retail-ai --source .      # or push the image to AWS ECS / Azure Container Apps

## Productionize
Replace SQLite with Cloud SQL/RDS, add auth, and swap `ai.py` for a real ML model
(e.g. Vertex AI / SageMaker) or an LLM behind the same endpoints.
