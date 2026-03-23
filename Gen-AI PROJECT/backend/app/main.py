from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models.schemas import (
    AgentDecisionRequest,
    AgentDecisionResponse,
    DeployRequest,
    DeployResponse,
    ExplainRequest,
    ExplainResponse,
    GenerateRequest,
    OptimizeRequest,
    OptimizeResponse,
    ScenarioListResponse,
)
from app.services.agentic import agentic_decision
from app.services.cloud_integration import generate_terraform_config
from app.services.data_layer import collect_historical_metrics, fetch_cloud_pricing
from app.services.explainability import explain_scenario
from app.services.genai_engine import generate_scenarios
from app.services.optimization import filter_constraints, pareto_front, rank_scenarios
from app.services.persistence import init_persistence, log_run

app = FastAPI(title="CloudTwin-X++ API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event() -> None:
    init_persistence()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/generate_scenarios", response_model=ScenarioListResponse)
def generate(request: GenerateRequest) -> ScenarioListResponse:
    pricing = fetch_cloud_pricing(request.cloud_provider)
    base = [w.model_dump() for w in request.base_workload] or collect_historical_metrics(
        request.horizon, provider=request.cloud_provider, resource_id=request.resource_id
    )
    scenarios = generate_scenarios(base, request.num_scenarios, request.horizon, pricing)

    log_run(
        stage="generation",
        provider=request.cloud_provider,
        request_payload=request.model_dump(),
        result_payload={"scenario_count": len(scenarios), "scenarios": scenarios},
        mlflow_params={
            "provider": request.cloud_provider,
            "num_scenarios": request.num_scenarios,
            "horizon": request.horizon,
        },
        mlflow_metrics={
            "avg_cost": sum(s["cost_usd"] for s in scenarios) / max(len(scenarios), 1),
            "avg_latency": sum(s["latency_ms"] for s in scenarios) / max(len(scenarios), 1),
            "avg_diversity": sum(s["diversity_score"] for s in scenarios) / max(len(scenarios), 1),
        },
    )

    return ScenarioListResponse(scenarios=scenarios)


@app.post("/optimize", response_model=OptimizeResponse)
def optimize(request: OptimizeRequest) -> OptimizeResponse:
    scenarios = [s.model_dump() for s in request.scenarios]
    filtered = filter_constraints(
        scenarios,
        request.max_latency_ms,
        request.max_cost_usd,
        request.min_diversity,
    )

    if not filtered:
        raise HTTPException(status_code=400, detail="No scenarios satisfy the constraints")

    front = pareto_front(filtered)
    ranked = rank_scenarios(filtered)

    log_run(
        stage="optimization",
        provider="mixed",
        request_payload=request.model_dump(),
        result_payload={"pareto_count": len(front), "ranked_count": len(ranked)},
        mlflow_params={
            "max_latency_ms": request.max_latency_ms,
            "max_cost_usd": request.max_cost_usd,
            "min_diversity": request.min_diversity,
        },
        mlflow_metrics={
            "pareto_count": float(len(front)),
            "ranked_count": float(len(ranked)),
            "best_cost": min(s["cost_usd"] for s in ranked),
            "best_latency": min(s["latency_ms"] for s in ranked),
        },
    )

    return OptimizeResponse(pareto_front=front, ranked=ranked)


@app.post("/explain", response_model=ExplainResponse)
def explain(request: ExplainRequest) -> ExplainResponse:
    scenarios = [s.model_dump() for s in request.scenarios]
    target = next((s for s in scenarios if s["scenario_id"] == request.scenario_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Scenario not found")

    explanation = explain_scenario(target, scenarios)
    return ExplainResponse(scenario_id=request.scenario_id, explanation=explanation)


@app.post("/deploy_config", response_model=DeployResponse)
def deploy_config(request: DeployRequest) -> DeployResponse:
    terraform = generate_terraform_config(
        request.scenario.model_dump(), request.cloud_provider, request.region
    )
    return DeployResponse(provider=request.cloud_provider, terraform=terraform)


@app.post("/agent_decide", response_model=AgentDecisionResponse)
def agent_decide(request: AgentDecisionRequest) -> AgentDecisionResponse:
    scenarios = [s.model_dump() for s in request.scenarios]
    selected, rationale, trace = agentic_decision(request.query, scenarios)
    return AgentDecisionResponse(
        selected_scenario=selected,
        rationale=rationale,
        agent_trace=trace,
    )
