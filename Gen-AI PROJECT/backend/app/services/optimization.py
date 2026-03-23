def _dominates(a: dict, b: dict) -> bool:
    return (
        a["cost_usd"] <= b["cost_usd"]
        and a["latency_ms"] <= b["latency_ms"]
        and (a["cost_usd"] < b["cost_usd"] or a["latency_ms"] < b["latency_ms"])
    )


def filter_constraints(
    scenarios: list[dict],
    max_latency_ms: float | None,
    max_cost_usd: float | None,
    min_diversity: float,
) -> list[dict]:
    out = []
    for scenario in scenarios:
        if max_latency_ms is not None and scenario["latency_ms"] > max_latency_ms:
            continue
        if max_cost_usd is not None and scenario["cost_usd"] > max_cost_usd:
            continue
        if scenario["diversity_score"] < min_diversity:
            continue
        out.append(scenario)
    return out


def pareto_front(scenarios: list[dict]) -> list[dict]:
    front = []
    for i, candidate in enumerate(scenarios):
        dominated = False
        for j, challenger in enumerate(scenarios):
            if i != j and _dominates(challenger, candidate):
                dominated = True
                break
        if not dominated:
            front.append(candidate)
    return front


def rank_scenarios(scenarios: list[dict]) -> list[dict]:
    if not scenarios:
        return []

    max_cost = max(s["cost_usd"] for s in scenarios) or 1.0
    max_latency = max(s["latency_ms"] for s in scenarios) or 1.0

    for scenario in scenarios:
        score = (
            0.45 * (scenario["cost_usd"] / max_cost)
            + 0.45 * (scenario["latency_ms"] / max_latency)
            - 0.10 * scenario["diversity_score"]
        )
        scenario["rank_score"] = round(score, 5)

    return sorted(scenarios, key=lambda s: s["rank_score"])
