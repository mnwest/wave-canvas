"""Minimal 2D acoustic solver with pressure p and particle velocity u.

This module keeps the physical state separate from any display particles.
The numerical scheme is intentionally small and conservative for the first
prototype: a damped finite-difference time-domain update on a collocated grid.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, sqrt


Grid = list[list[float]]


@dataclass(frozen=True)
class SolverConfig:
    width: int = 96
    height: int = 64
    dx: float = 1.0
    dt: float = 0.0015
    sound_speed: float = 240.0
    density: float = 1.0
    edge_damping: float = 0.985

    def validate(self) -> None:
        if self.width < 5 or self.height < 5:
            raise ValueError("width and height must be at least 5")
        if self.dx <= 0 or self.dt <= 0:
            raise ValueError("dx and dt must be positive")
        if self.sound_speed <= 0 or self.density <= 0:
            raise ValueError("sound_speed and density must be positive")

        cfl_limit = self.dx / (self.sound_speed * sqrt(2.0))
        if self.dt > cfl_limit:
            raise ValueError(
                f"dt={self.dt} exceeds 2D CFL limit {cfl_limit:.6f}; reduce dt"
            )


@dataclass
class AcousticState:
    p: Grid
    ux: Grid
    uy: Grid

    @classmethod
    def zeros(cls, config: SolverConfig) -> "AcousticState":
        config.validate()
        return cls(
            p=_zeros(config.width, config.height),
            ux=_zeros(config.width, config.height),
            uy=_zeros(config.width, config.height),
        )


def step(
    state: AcousticState,
    config: SolverConfig,
    source_x: int | None = None,
    source_y: int | None = None,
    source_strength: float = 0.0,
) -> AcousticState:
    """Advance the acoustic state by one time step.

    The update follows the linear acoustic equations:
    dp/dt = -rho c^2 div(u)
    du/dt = -(1/rho) grad(p)
    """

    config.validate()
    width = config.width
    height = config.height
    pressure = _copy_grid(state.p)
    ux = _copy_grid(state.ux)
    uy = _copy_grid(state.uy)

    for y in range(1, height - 1):
        for x in range(1, width - 1):
            dpdx = (state.p[y][x + 1] - state.p[y][x - 1]) / (2.0 * config.dx)
            dpdy = (state.p[y + 1][x] - state.p[y - 1][x]) / (2.0 * config.dx)
            ux[y][x] = state.ux[y][x] - (config.dt / config.density) * dpdx
            uy[y][x] = state.uy[y][x] - (config.dt / config.density) * dpdy

    bulk = config.density * config.sound_speed * config.sound_speed
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            dudx = (ux[y][x + 1] - ux[y][x - 1]) / (2.0 * config.dx)
            dudy = (uy[y + 1][x] - uy[y - 1][x]) / (2.0 * config.dx)
            pressure[y][x] = state.p[y][x] - config.dt * bulk * (dudx + dudy)

    if source_x is not None and source_y is not None:
        if 1 <= source_x < width - 1 and 1 <= source_y < height - 1:
            pressure[source_y][source_x] += source_strength

    _apply_edge_damping(pressure, ux, uy, config.edge_damping)
    return AcousticState(p=pressure, ux=ux, uy=uy)


def gaussian_pulse(tick: int, center: float = 24.0, width: float = 7.0) -> float:
    """Return a compact pulse useful for demos and tests."""

    z = (tick - center) / width
    return exp(-(z * z)) * 0.8


def total_energy(state: AcousticState, config: SolverConfig) -> float:
    """Approximate acoustic energy for sanity checks."""

    bulk = config.density * config.sound_speed * config.sound_speed
    energy = 0.0
    for y in range(config.height):
        for x in range(config.width):
            p = state.p[y][x]
            ux = state.ux[y][x]
            uy = state.uy[y][x]
            energy += (p * p) / (2.0 * bulk)
            energy += 0.5 * config.density * (ux * ux + uy * uy)
    return energy


def _zeros(width: int, height: int) -> Grid:
    return [[0.0 for _ in range(width)] for _ in range(height)]


def _copy_grid(grid: Grid) -> Grid:
    return [row[:] for row in grid]


def _apply_edge_damping(pressure: Grid, ux: Grid, uy: Grid, damping: float) -> None:
    height = len(pressure)
    width = len(pressure[0])
    edge = 6

    for y in range(height):
        for x in range(width):
            distance = min(x, y, width - 1 - x, height - 1 - y)
            if distance >= edge:
                continue
            factor = damping ** (edge - distance)
            pressure[y][x] *= factor
            ux[y][x] *= factor
            uy[y][x] *= factor
