def _extract_latency_limit(query: str) -> float | None:
    numbers = []
    current = ""
    for char in query:
        if char.isdigit() or char == ".":
            current += char
        elif current:
            numbers.append(float(current))
            current = ""
    if current:
        numbers.append(float(current))

    if "latency" in query.lower() and numbers:
        return numbers[0]
    return None


def agentic_decision(query: str, scenarios: list[dict]) -> tuple[dict, str, list[str]]:
    if not scenarios:
        raise ValueError("No scenarios provided to the agent.")

    trace = ["Analyst Agent: parsed request."]
    latency_limit = _extract_latency_limit(query)
    working_set = scenarios

    if latency_limit is not None:
        filtered = [s for s in scenarios if s["latency_ms"] <= latency_limit]
        if filtered:
            working_set = filtered
            trace.append(f"Cost Optimizer Agent: kept {len(filtered)} scenarios under {latency_limit}ms.")
        else:
            trace.append("Cost Optimizer Agent: no scenario met strict latency limit, using full set.")

    wants_cheapest = "cheap" in query.lower() or "cost" in query.lower()
    if wants_cheapest:
        selected = min(working_set, key=lambda s: s["cost_usd"])
        trace.append("Deployment Advisor Agent: selected minimum-cost candidate.")
    else:
        selected = min(working_set, key=lambda s: (s["latency_ms"], s["cost_usd"]))
        trace.append("Deployment Advisor Agent: selected lowest latency with cost tie-break.")

    rationale = (
        f"Selected scenario {selected['scenario_id']} with cost ${selected['cost_usd']} and "
        f"latency {selected['latency_ms']}ms based on query intent."
    )

    return selected, rationale, trace
