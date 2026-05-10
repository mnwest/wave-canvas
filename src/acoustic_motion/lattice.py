"""Display-particle lattice for acoustic medium visualisation.

The lattice is purely a rendering construct — it is separate from the FDTD
physics grid.  Particles sit at base positions in FDTD grid coordinates; their
displayed positions are shifted by interpolated displacement from the solver.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

import numpy as np


@dataclass
class Lattice:
    """Triangular lattice of display particles.

    positions   : (N, 2) base positions [x, y] in FDTD grid units.
    edges       : (E, 2) index pairs of neighbouring particles.
    rest_lengths: (E,)   Euclidean rest distances in grid units.
    """

    positions: np.ndarray
    edges: np.ndarray
    rest_lengths: np.ndarray


def triangular_lattice(
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    spacing: float = 4.5,
) -> Lattice:
    """Build a 2-D triangular lattice inside the given bounding box.

    spacing : nearest-neighbour distance in FDTD grid units.
    """
    row_height = spacing * sqrt(3.0) / 2.0
    positions: list[list[float]] = []

    row = 0
    y = float(y_min)
    while y <= y_max + 1e-9:
        x_offset = 0.5 * spacing if row % 2 == 1 else 0.0
        x = x_min + x_offset
        while x <= x_max + 1e-9:
            positions.append([x, y])
            x += spacing
        y += row_height
        row += 1

    pos = np.array(positions, dtype=np.float64)

    # connect pairs within 1.15 * spacing (captures all 6 triangular neighbours)
    threshold = spacing * 1.15
    i_list: list[int] = []
    j_list: list[int] = []
    n = len(pos)
    for i in range(n):
        for j in range(i + 1, n):
            if np.linalg.norm(pos[i] - pos[j]) <= threshold:
                i_list.append(i)
                j_list.append(j)

    if i_list:
        edges = np.column_stack([i_list, j_list])
        rest_lengths = np.linalg.norm(
            pos[edges[:, 0]] - pos[edges[:, 1]], axis=1
        )
    else:
        edges = np.empty((0, 2), dtype=np.int64)
        rest_lengths = np.empty(0, dtype=np.float64)

    return Lattice(positions=pos, edges=edges, rest_lengths=rest_lengths)
