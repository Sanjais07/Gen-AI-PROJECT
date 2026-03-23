import random
import uuid

import numpy as np

from app.services.twin_engine import estimate_cost, estimate_latency
from app.services.vae_pipeline import generate_workloads_vae, train_vae


def _sample_config(pricing: dict) -> tuple[str, dict]:
    instance_type = random.choice(list(pricing.keys()))
    vcpu_map = {
        "t3.medium": 2,
        "c6i.large": 2,
        "m6i.xlarge": 4,
        "e2-standard-2": 2,
        "c3-standard-4": 4,
        "n2-standard-8": 8,
        "D2as_v5": 2,
        "F4s_v2": 4,
        "D8as_v5": 8,
    }
    replicas = random.randint(1, 8)
    config = {
        "instance_type": instance_type,
        "pricing_model": random.choice(["on_demand", "spot"]),
        "vcpu": vcpu_map.get(instance_type, 2),
        "replicas": replicas,
    }
    return instance_type, config


def _sample_scaling_strategy() -> dict:
    return {
        "trigger_cpu": round(random.uniform(50, 85), 2),
        "max_scale_out": random.randint(1, 5),
        "cooldown_sec": random.choice([60, 120, 180, 240]),
        "aggressiveness": round(random.uniform(0.2, 1.0), 2),
    }


def _default_workload(horizon: int) -> list[dict]:
    return [
        {
            "timestamp": i,
            "cpu": random.uniform(25, 70),
            "memory": random.uniform(20, 60),
            "traffic": random.uniform(60, 260),
        }
        for i in range(horizon)
    ]


def generate_scenarios(base_workload: list[dict], num_scenarios: int, horizon: int, pricing: dict) -> list[dict]:
    scenarios = []
    workloads = []

    training_base = base_workload or _default_workload(horizon)
    vae, latent_dim = train_vae(training_base, horizon=horizon, epochs=40)
    generated_workloads = generate_workloads_vae(vae, latent_dim, horizon, num_scenarios)

    for workload in generated_workloads:
        instance_type, config = _sample_config(pricing)
        scaling = _sample_scaling_strategy()
        price = pricing[instance_type][config["pricing_model"]]

        latency = estimate_latency(workload, config, scaling)
        cost = estimate_cost(workload, price, config, scaling)
        diversity = float(np.std([w["traffic"] for w in workload]) / 100.0)

        uncertainty = {
            "best_case": round(cost * 0.88, 3),
            "expected": round(cost, 3),
            "worst_case": round(cost * 1.2, 3),
        }

        scenarios.append(
            {
                "scenario_id": str(uuid.uuid4())[:8],
                "workload_pattern": workload,
                "config": config,
                "scaling_strategy": scaling,
                "latency_ms": round(latency, 3),
                "cost_usd": round(cost, 3),
                "diversity_score": round(diversity, 4),
                "cost_uncertainty": uncertainty,
            }
        )
        workloads.append(workload)

    if workloads:
        all_patterns = np.array([[p["traffic"] for p in w] for w in workloads])
        centroid = np.mean(all_patterns, axis=0)
        for idx, sc in enumerate(scenarios):
            distance = np.linalg.norm(all_patterns[idx] - centroid) / (len(centroid) * 50)
            sc["diversity_score"] = round(float(distance), 4)

    return scenarios
