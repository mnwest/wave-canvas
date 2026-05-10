"""Minimal numpy-based 2-D acoustic FDTD solver.

Role: generate p / ux / uy time-series for medium-motion visualisation.
pyroomacoustics is NOT used here; that library handles RIR / room-acoustics
evaluation and is kept separate from the physical propagation solver.

Update equations (collocated grid, linear acoustics):
  du/dt = -(1/rho) grad p
  dp/dt = -K div u      where K = rho * c^2
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from math import exp as _exp, sqrt

import numpy as np

from .fields import AcousticField


@dataclass(frozen=True)
class Fdtd2dConfig:
    nx: int = 80
    ny: int = 60
    dx: float = 1.0
    c: float = 200.0
    rho: float = 1.0
    steps: int = 400
    save_every: int = 4
    edge_cells: int = 8
    edge_damping: float = 0.982
    # visualisation accumulator parameters (not physics)
    disp_decay: float = 0.95
    disp_gain: float = 4.0
    disp_clamp: float = 0.25

    @property
    def dt(self) -> float:
        """CFL-safe time step: dt <= dx / (c * sqrt(2))."""
        return 0.45 * self.dx / (self.c * sqrt(2.0))


def gaussian_pulse(
    peak: int = 20, width: float = 8.0, amplitude: float = 1.2
) -> Callable[[int], float]:
    """Return a Gaussian source function f(t) centred at `peak`."""

    def fn(t: int) -> float:
        z = (t - peak) / width
        return amplitude * _exp(-z * z)

    return fn


def run(
    config: Fdtd2dConfig | None = None,
    source_ix: int | None = None,
    source_iy: int | None = None,
    source_fn: Callable[[int], float] | None = None,
) -> AcousticField:
    """Run the FDTD solver and return all saved frames as an AcousticField.

    source_ix, source_iy : grid indices of the point source (default: centre-left).
    source_fn            : f(t) -> pressure increment per step.
    """
    if config is None:
        config = Fdtd2dConfig()
    if source_ix is None:
        source_ix = config.nx // 3
    if source_iy is None:
        source_iy = config.ny // 2
    if source_fn is None:
        source_fn = gaussian_pulse()

    dt = config.dt
    bulk = config.rho * config.c ** 2
    mask = _edge_mask(config.ny, config.nx, config.edge_cells, config.edge_damping)

    p = np.zeros((config.ny, config.nx), dtype=np.float64)
    ux = np.zeros_like(p)
    uy = np.zeros_like(p)
    ox = np.zeros_like(p)
    oy = np.zeros_like(p)

    saved_p: list[np.ndarray] = []
    saved_ux: list[np.ndarray] = []
    saved_uy: list[np.ndarray] = []
    saved_ox: list[np.ndarray] = []
    saved_oy: list[np.ndarray] = []

    for t in range(config.steps):
        # velocity update: du/dt = -(1/rho) grad p
        ux[1:-1, 1:-1] -= (dt / config.rho) * (
            (p[1:-1, 2:] - p[1:-1, :-2]) / (2.0 * config.dx)
        )
        uy[1:-1, 1:-1] -= (dt / config.rho) * (
            (p[2:, 1:-1] - p[:-2, 1:-1]) / (2.0 * config.dx)
        )

        # pressure update: dp/dt = -K div u
        p[1:-1, 1:-1] -= dt * bulk * (
            (ux[1:-1, 2:] - ux[1:-1, :-2]) / (2.0 * config.dx) +
            (uy[2:, 1:-1] - uy[:-2, 1:-1]) / (2.0 * config.dx)
        )

        # point source
        p[source_iy, source_ix] += source_fn(t)

        # absorbing boundary
        p *= mask
        ux *= mask
        uy *= mask

        # low-pass displacement accumulator (for visualisation only)
        ox = np.clip(ox * config.disp_decay + ux * config.disp_gain,
                     -config.disp_clamp, config.disp_clamp)
        oy = np.clip(oy * config.disp_decay + uy * config.disp_gain,
                     -config.disp_clamp, config.disp_clamp)

        if t % config.save_every == 0:
            saved_p.append(p.copy())
            saved_ux.append(ux.copy())
            saved_uy.append(uy.copy())
            saved_ox.append(ox.copy())
            saved_oy.append(oy.copy())

    return AcousticField(
        p=np.array(saved_p, dtype=np.float32),
        ux=np.array(saved_ux, dtype=np.float32),
        uy=np.array(saved_uy, dtype=np.float32),
        ox=np.array(saved_ox, dtype=np.float32),
        oy=np.array(saved_oy, dtype=np.float32),
        dx=config.dx,
        dt=dt * config.save_every,
    )


def _edge_mask(ny: int, nx: int, edge_cells: int, edge_damping: float) -> np.ndarray:
    """Pre-compute per-cell absorbing boundary factor."""
    iy = np.arange(ny)
    ix = np.arange(nx)
    dist_y = np.minimum(iy, ny - 1 - iy)
    dist_x = np.minimum(ix, nx - 1 - ix)
    dist = np.minimum(dist_y[:, None], dist_x[None, :])
    return np.where(dist < edge_cells,
                    edge_damping ** (edge_cells - dist), 1.0)
