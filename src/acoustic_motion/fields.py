"""AcousticField: time-series output from the FDTD solver."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class AcousticField:
    """Saved frames from a 2-D acoustic FDTD run.

    Arrays have shape (T, Ny, Nx).
      p, ux, uy : pressure and particle velocity (physics quantities).
      ox, oy    : low-pass filtered displacement for visualisation
                  (not physical units — scale with displacement_scale).
    dx : spatial step size [grid units per cell].
    dt : time between saved frames [s per frame].
    """

    p: np.ndarray
    ux: np.ndarray
    uy: np.ndarray
    ox: np.ndarray
    oy: np.ndarray
    dx: float
    dt: float

    @property
    def num_frames(self) -> int:
        return int(self.p.shape[0])

    @property
    def ny(self) -> int:
        return int(self.p.shape[1])

    @property
    def nx(self) -> int:
        return int(self.p.shape[2])
