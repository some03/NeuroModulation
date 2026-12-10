import unittest

from fundamental.worm.run_config import (ConfigError, effective_config_fingerprint,
    resolve_run_config, resolve_run_configs, resolve_stimulation_definition)


class RunConfigTests(unittest.TestCase):
    def test_defaults_and_explicit_vth(self):
        config = resolve_run_config(explicit_overrides={"seed": 7})
        self.assertEqual((config["solver_backend"], config["vth_policy"]), ("gpu", "frozen"))
        self.assertEqual(config["runs"][0]["effective_config_sha256"], effective_config_fingerprint(config, 7))
        base = resolve_run_config(explicit_overrides={"seed": 7, "vth_policy": "base"})
        self.assertEqual(base["vth_policy"], "base")

    def test_condition_seed_and_solver_are_preserved(self):
        config = resolve_run_config("H_RIV/conditions/riv_assumed_6s_start_pulses",
                                    {"vth_policy": "base"})
        self.assertEqual(config["seeds"], [8202027])
        self.assertEqual(config["solver_backend"], "cpu")
        self.assertEqual(config["duration_s"], 22)
        self.assertEqual(config["tolerances"]["rtol_nv"], 5e-6)
        self.assertEqual(len(config["direct_stimulus_events"]), 4)

    def test_seed_required_and_validated(self):
        with self.assertRaisesRegex(ConfigError, "seed未指定"):
            resolve_run_config(condition_data={})
        with self.assertRaisesRegex(ConfigError, "重複seed"):
            resolve_run_config(explicit_overrides={"seeds": [1, 1]})
        with self.assertRaises(ConfigError):
            resolve_run_config(explicit_overrides={"seed": True})

    def test_multiple_seed_cross_product(self):
        result = resolve_run_configs(
            ["O_PLM/conditions/preset_vs_no_input", "O_ALM_AVM/conditions/preset_vs_no_input"],
            {"seeds": [2, 3]},
        )
        self.assertEqual([(row["seed"], row["condition_id"]) for row in result["runs"]],
                         [(2, "O_PLM/conditions/preset_vs_no_input"),
                          (2, "O_ALM_AVM/conditions/preset_vs_no_input"),
                          (3, "O_PLM/conditions/preset_vs_no_input"),
                          (3, "O_ALM_AVM/conditions/preset_vs_no_input")])
        self.assertEqual(result["runs"][0]["compare_with"], ["O_ALM_AVM/conditions/preset_vs_no_input"])

    def test_zero_false_and_empty_module_selection_survive(self):
        config = resolve_run_config(explicit_overrides={
            "seed": 0, "sensory_gain_pA": 0, "salt_history_off": False, "module_ids": []})
        self.assertEqual(config["seeds"], [0])
        self.assertEqual(config["sensory_gain_pA"], 0)
        self.assertIs(config["salt_history_off"], False)
        self.assertEqual(config["module_ids"], [])
        self.assertIn("module_ids", config["overrides"])

    def test_variant_selection_is_required_and_explicit(self):
        condition = {"seed": 4, "conditions": [{"id": "A", "reversal_modules": []},
                                                  {"id": "B", "reversal_modules": ["avr14"]}]}
        with self.assertRaisesRegex(ConfigError, "variant_idを明示"):
            resolve_run_config(condition_data=condition)
        chosen = resolve_run_config(condition_data=condition, explicit_overrides={"variant_id": "B"})
        self.assertEqual(chosen["module_ids"], ["AVR14_AIB_RIM_Disinhibition"])

    def test_stimulation_definition_is_shared(self):
        resolved = resolve_stimulation_definition("ash_environment_gain5_scale1")
        self.assertEqual(resolved["preset_input"], "gentle_posterior_touch")
        self.assertEqual(resolved["environment"][0]["gain_pA"], 5.0)
        config = resolve_run_config(explicit_overrides={"seed": 5, "stimulus_id": "ash_environment_gain5_scale1"})
        self.assertEqual(config["input"], "gentle_posterior_touch")
        self.assertEqual(config["field_mode"], "smooth_boundary")
        self.assertEqual(config["stimulus_id"], "ash_environment_gain5_scale1")

    def test_stimulation_defaults_do_not_override_condition_or_explicit_values(self):
        config = resolve_run_config(condition_data={
            "seed": 9, "sensory_gain_pA": 0.0, "sensory_current_scale": 3.0,
            "stimulus_id": "ash_environment_gain5_scale1",
        })
        self.assertEqual(config["sensory_gain_pA"], 0.0)
        self.assertEqual(config["sensory_current_scale"], 3.0)
        self.assertEqual(config["sources"]["sensory_gain_pA"], "condition:sensory_gain_pA")

        anchored = resolve_run_config(explicit_overrides={
            "seed": 10, "stimulus_id": "ash_environment_gain5_scale1",
            "field_width_native": 3.0,
            "field_anchors": [{"normal": [-1, 0], "x": 2, "y": 1,
                               "schedule": [{"time": 0, "scale": 1}]}],
            "module_ids": ["Hiroki_2022_Salt_Context_Decoding"],
            "salt_experience_mM": 50,
        })
        self.assertEqual(anchored["field_boundaries"], [[-1.0, 0.0, -2.0, 3.0]])
        self.assertEqual(anchored["field_schedules"][0][0]["scale"], 1)

    def test_experience_schedule_is_canonical_and_validated(self):
        config = resolve_run_config(explicit_overrides={
            "seed": 11,
            "salt_experience_schedule": [{"start_s": 0, "stop_s": 5, "nacl_mM": 50, "food_present": True}],
            "salt_transfer_waits_s": [0, 5], "salt_reverse_experience": False,
            "salt_experience_independent": False,
        })
        self.assertEqual(config["salt_transfer_waits_s"], [0, 5])
        self.assertIs(config["salt_reverse_experience"], False)
        with self.assertRaisesRegex(ConfigError, "経験区間"):
            resolve_run_config(explicit_overrides={"seed": 11, "salt_experience_schedule": [
                {"start_s": 1, "stop_s": 5, "nacl_mM": 50, "food_present": True}]})

    def test_cpu_frozen_is_not_silently_replaced(self):
        with self.assertRaisesRegex(ConfigError, "未対応"):
            resolve_run_config(explicit_overrides={"seed": 1, "solver_backend": "cpu"})


if __name__ == "__main__":
    unittest.main()
