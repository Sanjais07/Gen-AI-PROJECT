from typing import Any

from pydantic import BaseModel, Field


class WorkloadPoint(BaseModel):
    timestamp: int
    cpu: float = Field(ge=0, le=100)
    memory: float = Field(ge=0, le=100)
    traffic: float = Field(ge=0)


class Scenario(BaseModel):
    scenario_id: str
    workload_pattern: list[WorkloadPoint]
    config: dict[str, Any]
    scaling_strategy: dict[str, Any]
    latency_ms: float
    cost_usd: float
    diversity_score: float
    cost_uncertainty: dict[str, float]


class GenerateRequest(BaseModel):
    base_workload: list[WorkloadPoint] = Field(default_factory=list)
    num_scenarios: int = Field(default=20, ge=5, le=200)
    horizon: int = Field(default=24, ge=6, le=168)
    cloud_provider: str = Field(default="aws")
    resource_id: str | None = None


class OptimizeRequest(BaseModel):
    scenarios: list[Scenario]
    max_latency_ms: float | None = None
    max_cost_usd: float | None = None
    min_diversity: float = 0.0


class ExplainRequest(BaseModel):
    scenario_id: str
    scenarios: list[Scenario]


class DeployRequest(BaseModel):
    scenario: Scenario
    cloud_provider: str = Field(default="aws")
    region: str = Field(default="us-east-1")


class AgentDecisionRequest(BaseModel):
    query: str
    scenarios: list[Scenario]


class ScenarioListResponse(BaseModel):
    scenarios: list[Scenario]


class OptimizeResponse(BaseModel):
    pareto_front: list[Scenario]
    ranked: list[Scenario]


class ExplainResponse(BaseModel):
    scenario_id: str
    explanation: dict[str, Any]


class DeployResponse(BaseModel):
    provider: str
    terraform: str


class AgentDecisionResponse(BaseModel):
    selected_scenario: Scenario
    rationale: str
    agent_trace: list[str]
