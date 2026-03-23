import numpy as np


def estimate_latency(workload: list[dict], config: dict, scaling: dict) -> float:
    vcpu = config["vcpu"]
    replicas = config["replicas"]
    scale_aggr = scaling["aggressiveness"]

    traffic = np.array([point["traffic"] for point in workload], dtype=float)
    cpu = np.array([point["cpu"] for point in workload], dtype=float)

    capacity = max(1.0, vcpu * replicas * (1.0 + 0.4 * scale_aggr))
    pressure = np.maximum(0.0, (traffic / 40.0 + cpu / 30.0) / capacity)
    latency = 35 + 120 * pressure + np.random.normal(0, 6, size=pressure.shape)

    return float(np.clip(np.mean(latency), 20, 1200))


def estimate_cost(workload: list[dict], price_per_hour: float, config: dict, scaling: dict) -> float:
    avg_traffic = float(np.mean([w["traffic"] for w in workload]))
    utilization_factor = np.clip(avg_traffic / 180.0, 0.5, 2.2)
    replicas = config["replicas"]
    burst_buffer = 1 + 0.2 * scaling["max_scale_out"]

    base = price_per_hour * replicas * len(workload) * utilization_factor * burst_buffer
    return float(round(base, 3))
