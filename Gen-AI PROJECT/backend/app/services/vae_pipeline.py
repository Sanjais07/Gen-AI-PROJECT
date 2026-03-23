import random
from typing import Any

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim


class ScenarioVAE(nn.Module):
    def __init__(self, input_dim: int, latent_dim: int = 16):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
        )
        self.mu = nn.Linear(64, latent_dim)
        self.logvar = nn.Linear(64, latent_dim)
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, input_dim),
        )

    def encode(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        hidden = self.encoder(x)
        return self.mu(hidden), self.logvar(hidden)

    def reparameterize(self, mu: torch.Tensor, logvar: torch.Tensor) -> torch.Tensor:
        std = torch.exp(0.5 * logvar)
        epsilon = torch.randn_like(std)
        return mu + epsilon * std

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        mu, logvar = self.encode(x)
        z = self.reparameterize(mu, logvar)
        reconstructed = self.decode(z)
        return reconstructed, mu, logvar


def _to_feature_vector(workload: list[dict], horizon: int) -> np.ndarray:
    points = workload[:horizon]
    if len(points) < horizon:
        points = points + [points[-1]] * (horizon - len(points))

    vec: list[float] = []
    for p in points:
        vec.extend([p["cpu"] / 100.0, p["memory"] / 100.0, min(p["traffic"] / 500.0, 3.0)])
    return np.array(vec, dtype=np.float32)


def _from_feature_vector(vec: np.ndarray, horizon: int) -> list[dict[str, Any]]:
    out = []
    clipped = np.clip(vec, 0.0, 3.0)
    for t in range(horizon):
        idx = t * 3
        cpu = float(np.clip(clipped[idx] * 100.0, 1, 99))
        memory = float(np.clip(clipped[idx + 1] * 100.0, 1, 99))
        traffic = float(max(10.0, clipped[idx + 2] * 500.0))
        out.append(
            {
                "timestamp": t,
                "cpu": round(cpu, 2),
                "memory": round(memory, 2),
                "traffic": round(traffic, 2),
            }
        )
    return out


def _augment(base_workload: list[dict], horizon: int, augment_size: int = 128) -> np.ndarray:
    base_vec = _to_feature_vector(base_workload, horizon)
    samples = []
    for _ in range(augment_size):
        noise = np.random.normal(0, 0.035, size=base_vec.shape).astype(np.float32)
        seasonal = np.sin(np.linspace(0, random.uniform(4.0, 8.0), len(base_vec))).astype(np.float32) * 0.015
        samples.append(np.clip(base_vec + noise + seasonal, 0.0, 3.0))
    return np.stack(samples)


def train_vae(base_workload: list[dict], horizon: int, epochs: int = 40) -> tuple[ScenarioVAE, int]:
    input_dim = horizon * 3
    model = ScenarioVAE(input_dim=input_dim, latent_dim=16)

    data = _augment(base_workload, horizon)
    tensor_data = torch.tensor(data, dtype=torch.float32)

    optimizer = optim.Adam(model.parameters(), lr=1e-3)
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        reconstructed, mu, logvar = model(tensor_data)
        recon_loss = nn.functional.mse_loss(reconstructed, tensor_data)
        kl_loss = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
        loss = recon_loss + 0.01 * kl_loss
        loss.backward()
        optimizer.step()

    return model, model.mu.out_features


def generate_workloads_vae(
    model: ScenarioVAE,
    latent_dim: int,
    horizon: int,
    num_scenarios: int,
) -> list[list[dict[str, Any]]]:
    model.eval()
    with torch.no_grad():
        z = torch.randn(num_scenarios, latent_dim)
        decoded = model.decode(z).cpu().numpy()

    return [_from_feature_vector(vec, horizon) for vec in decoded]
