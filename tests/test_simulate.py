"""The simulator runs the real runtime, and the shipped gate policy beats the 2.23 rule on a small run."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location("anyapp_simulate", ROOT / "tools" / "simulate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Simulate(unittest.TestCase):
    def test_small_run_ranks_the_policies(self):
        sim = load()
        now = sim.simulate("current", 1200, 60, 11)
        old = sim.simulate("streak3", 1200, 60, 11)
        for row in (now, old):
            self.assertEqual(row["rounds"], 1200)
            self.assertGreater(row["people"], 0)
        self.assertLess(now["miss_rate"], old["miss_rate"] / 2, "far fewer units arrive wrong")
        self.assertLess(now["cost_per_unit"], old["cost_per_unit"])
        self.assertGreater(now["stars"], old["stars"])
        self.assertEqual(sim.APP.GATE_POLICY, sim.DEFAULT_GATE, "the run leaves the runtime as it found it")

    def test_policy_variants_parse(self):
        sim = load()
        self.assertEqual(sim.policy_for("adaptive:max_off=0.2,min_answers=4")["gate"],
                         {"mode": "adaptive", "max_off": 0.2, "min_answers": 4})
        with self.assertRaises(KeyError):
            sim.policy_for("nope")
        self.assertEqual(sim.cadence({"rhythm": {"trigger": "schedule", "default": {"en": "weekly mon wed fri 20:00"}}}),
                         7 / 3)


if __name__ == "__main__":
    unittest.main()
