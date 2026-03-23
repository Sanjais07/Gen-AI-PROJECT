# CloudTwin-X++

Generative AI-driven autonomous cloud scenario simulator and optimizer with:

- Agentic decision-making
- Real-time pricing-aware cloud simulation
- Interactive React what-if dashboard
- Multi-objective optimization (cost + latency)
- Explainability and Terraform generation
- PostgreSQL persistence + MLflow experiment tracking

## Architecture Mapping

- Data Ingestion Module (live AWS/GCP/Azure connectors): `backend/app/services/data_layer.py`
- Digital Twin Simulation Module: `backend/app/services/twin_engine.py`
- Generative Scenario Engine (VAE): `backend/app/services/genai_engine.py`, `backend/app/services/vae_pipeline.py`
- Scenario Evaluation + Optimization: `backend/app/services/optimization.py`
- Explainability Module: `backend/app/services/explainability.py`
- Agentic Decision Module: `backend/app/services/agentic.py`
- Cloud Integration Module: `backend/app/services/cloud_integration.py`
- Persistence + Experiment Tracking: `backend/app/services/persistence.py`
- API Service Module: `backend/app/main.py`
- Visualization Dashboard: `frontend/src/App.jsx`

## Research-Grade Setup (PostgreSQL + MLflow)

Start local experiment infrastructure:

```bash
docker compose up -d
```

This starts:

- PostgreSQL at `localhost:5432`
- MLflow at `http://localhost:5000`

Backend environment setup:

```bash
cd backend
copy .env.example .env
```

If your shell does not support `copy`, create `.env` manually from `.env.example`.

## Backend Setup (FastAPI)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On startup, the API auto-creates database tables and tracks experiments to MLflow.

## Frontend Setup (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`, backend at `http://localhost:8000`.

## Main Endpoints

- `POST /generate_scenarios`
- `POST /optimize`
- `POST /explain`
- `POST /deploy_config`
- `POST /agent_decide`
- `GET /health`

## Live Cloud Usage

For live metric collection, send `resource_id` in `POST /generate_scenarios`.

- AWS: `resource_id` = EC2 instance ID (example: `i-0123456789abcdef0`)
- GCP: `resource_id` = GCP project ID for Cloud Monitoring scope
- Azure: `resource_id` = full Azure resource URI

If credentials or resource access are missing, service automatically falls back to synthetic metrics/pricing.

## Example Agent Query

`Give cheapest config under 200ms latency`

## Notes

- Pricing now uses static provider catalogs; metrics still attempt live provider integrations first and fall back to synthetic simulation when unavailable.
- Scenario generation now uses a train-then-sample VAE pipeline.
