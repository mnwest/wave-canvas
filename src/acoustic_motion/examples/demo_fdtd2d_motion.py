"""Point-source acoustic wave demo.

Shows a Gaussian pulse expanding from a point source.
Particles oscillate back and forth; compression/expansion is visible
in spring lengths and particle density.

Run from the project root:
    $env:PYTHONPATH="src"
    .\.venv\Scripts\python src/acoustic_motion/examples/demo_fdtd2d_motion.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# allow running directly without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

import matplotlib.pyplot as plt

from acoustic_motion.fdtd2d import Fdtd2dConfig, gaussian_pulse, run
from acoustic_motion.lattice import triangular_lattice
from acoustic_motion.visualize import animate


def main() -> None:
    config = Fdtd2dConfig(
        nx=80,
        ny=60,
        c=200.0,
        steps=500,
        save_every=4,
    )

    print(f"Running FDTD  grid={config.ny}×{config.nx}  "
          f"steps={config.steps}  dt={config.dt:.5f}s")

    field = run(
        config,
        source_fn=gaussian_pulse(peak=25, width=9.0, amplitude=1.4),
    )
    print(f"Saved {field.num_frames} frames  "
          f"p_max={float(field.p.max()):.4f}")

    e = config.edge_cells
    lattice = triangular_lattice(
        x_min=e + 1, x_max=config.nx - e - 1,
        y_min=e + 1, y_max=config.ny - e - 1,
        spacing=4.5,
    )
    print(f"Lattice: {len(lattice.positions)} particles  "
          f"{len(lattice.edges)} springs")

    anim = animate(
        field,
        lattice,
        displacement_scale=52.0,
        spring_threshold=0.035,
        show_pressure=True,
        interval=40,
    )

    out = Path(__file__).resolve().parent / "demo_output.gif"
    try:
        print(f"Saving to {out} …")
        anim.save(str(out), writer="pillow", fps=24)
        print("Done.")
    except Exception as exc:
        print(f"Could not save gif ({exc}). Showing interactive window.")
        plt.show()


if __name__ == "__main__":
    main()
