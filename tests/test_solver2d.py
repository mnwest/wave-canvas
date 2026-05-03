import unittest

from soundview.solver2d import AcousticState, SolverConfig, gaussian_pulse, step, total_energy


class Solver2DTest(unittest.TestCase):
    def test_source_adds_energy(self) -> None:
        config = SolverConfig(width=24, height=18, dt=0.001)
        state = AcousticState.zeros(config)

        self.assertEqual(total_energy(state, config), 0.0)
        state = step(state, config, 12, 9, source_strength=gaussian_pulse(24))

        self.assertGreater(total_energy(state, config), 0.0)

    def test_velocity_responds_to_pressure_gradient(self) -> None:
        config = SolverConfig(width=24, height=18, dt=0.001)
        state = AcousticState.zeros(config)
        state.p[9][11] = 1.0
        state.p[9][13] = -1.0

        next_state = step(state, config)

        self.assertNotEqual(next_state.ux[9][12], 0.0)

    def test_rejects_unstable_time_step(self) -> None:
        config = SolverConfig(width=12, height=12, dt=1.0)

        with self.assertRaises(ValueError):
            AcousticState.zeros(config)


if __name__ == "__main__":
    unittest.main()
