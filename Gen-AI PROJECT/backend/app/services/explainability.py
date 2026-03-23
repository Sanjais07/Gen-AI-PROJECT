def explain_scenario(target: dict, candidates: list[dict]) -> dict:
    costs = [s["cost_usd"] for s in candidates] or [target["cost_usd"]]
    latencies = [s["latency_ms"] for s in candidates] or [target["latency_ms"]]
    diversities = [s["diversity_score"] for s in candidates] or [target["diversity_score"]]

    cost_baseline = sum(costs) / len(costs)
    latency_baseline = sum(latencies) / len(latencies)
    diversity_baseline = sum(diversities) / len(diversities)

    importance = {
        "cost": round(cost_baseline - target["cost_usd"], 4),
        "latency": round(latency_baseline - target["latency_ms"], 4),
        "diversity": round(target["diversity_score"] - diversity_baseline, 4),
        "replicas": target["config"].get("replicas", 1),
        "trigger_cpu": target["scaling_strategy"].get("trigger_cpu", 70),
    }

    summary_parts = []
    if target["cost_usd"] <= cost_baseline:
        summary_parts.append("below-average cost")
    else:
        summary_parts.append("above-average cost")

    if target["latency_ms"] <= latency_baseline:
        summary_parts.append("better latency")
    else:
        summary_parts.append("higher latency")

    summary = f"Scenario shows {', '.join(summary_parts)} relative to candidate pool."

    return {
        "summary": summary,
        "feature_importance": importance,
        "comparison": {
            "target_cost": target["cost_usd"],
            "avg_cost": round(cost_baseline, 3),
            "target_latency": target["latency_ms"],
            "avg_latency": round(latency_baseline, 3),
        },
    }
