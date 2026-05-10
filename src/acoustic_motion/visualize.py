"""matplotlib-based visualisation of acoustic medium motion.

Renders display particles displaced by the solver's accumulated ox/oy fields,
with optional spring lines and a pressure heatmap background.
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.collections import LineCollection

from .fields import AcousticField
from .lattice import Lattice


def _sample_field(arr2d: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Nearest-neighbour sample of a (Ny, Nx) array at (N,2) grid positions."""
    ny, nx = arr2d.shape
    ix = np.clip(np.round(positions[:, 0]).astype(int), 0, nx - 1)
    iy = np.clip(np.round(positions[:, 1]).astype(int), 0, ny - 1)
    return arr2d[iy, ix]


def animate(
    field: AcousticField,
    lattice: Lattice,
    displacement_scale: float = 48.0,
    spring_threshold: float = 0.04,
    show_pressure: bool = True,
    figsize: tuple[int, int] = (11, 8),
    interval: int = 40,
) -> animation.FuncAnimation:
    """Return a FuncAnimation of particle motion from an AcousticField.

    displacement_scale : amplification applied to ox/oy before shifting particles.
    spring_threshold   : minimum strain fraction (|ΔL|/L₀) to draw a spring.
    interval           : milliseconds between frames.
    """
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_aspect("equal")
    ax.set_facecolor("#0d0f10")
    fig.patch.set_facecolor("#101114")
    ax.set_xlim(-1, field.nx + 1)
    ax.set_ylim(-1, field.ny + 1)
    ax.set_xticks([])
    ax.set_yticks([])

    # pressure heatmap background
    if show_pressure:
        p_max = float(np.abs(field.p).max()) or 1.0
        pressure_img = ax.imshow(
            field.p[0],
            origin="lower",
            extent=[0, field.nx, 0, field.ny],
            vmin=-p_max, vmax=p_max,
            cmap="RdBu_r",
            alpha=0.28,
            interpolation="bilinear",
            zorder=0,
        )
    else:
        pressure_img = None

    # spring lines
    spring_coll = LineCollection([], linewidths=0.9, zorder=1)
    ax.add_collection(spring_coll)

    # particles
    scat = ax.scatter(
        lattice.positions[:, 0],
        lattice.positions[:, 1],
        s=5, c="#f2f0e9", zorder=2, linewidths=0,
    )

    info = ax.text(
        0.01, 0.98, "",
        transform=ax.transAxes,
        color="#aeb7b0", fontsize=8, va="top", family="monospace",
    )

    has_edges = len(lattice.edges) > 0

    def update(frame: int) -> list:
        ox_vals = _sample_field(field.ox[frame], lattice.positions)
        oy_vals = _sample_field(field.oy[frame], lattice.positions)
        disp = np.column_stack([ox_vals, oy_vals]) * displacement_scale
        disp_pos = lattice.positions + disp

        # springs: draw only those with significant strain
        if has_edges:
            a = disp_pos[lattice.edges[:, 0]]
            b = disp_pos[lattice.edges[:, 1]]
            lengths = np.linalg.norm(b - a, axis=1)
            strain = np.abs(lengths - lattice.rest_lengths) / lattice.rest_lengths
            vis = strain > spring_threshold
            segs = np.stack([a[vis], b[vis]], axis=1)
            spring_coll.set_segments(segs)
            compressed = lengths[vis] < lattice.rest_lengths[vis]
            colors = np.where(
                compressed[:, None],
                np.array([[0.95, 0.94, 0.91, 0.85]]),
                np.array([[0.56, 0.83, 0.74, 0.75]]),
            )
            spring_coll.set_color(colors)

        # particles: size reflects local pressure
        scat.set_offsets(disp_pos)
        local_p = _sample_field(field.p[frame], lattice.positions)
        sizes = 5.0 + np.clip(np.abs(local_p) * 80.0, 0.0, 18.0)
        scat.set_sizes(sizes)

        if pressure_img is not None:
            pressure_img.set_data(field.p[frame])

        info.set_text(
            f"frame {frame + 1}/{field.num_frames}  "
            f"grid {field.ny}×{field.nx}"
        )
        artists: list = [spring_coll, scat, info]
        if pressure_img is not None:
            artists.append(pressure_img)
        return artists

    anim = animation.FuncAnimation(
        fig, update,
        frames=field.num_frames,
        interval=interval,
        blit=True,
    )
    return anim
