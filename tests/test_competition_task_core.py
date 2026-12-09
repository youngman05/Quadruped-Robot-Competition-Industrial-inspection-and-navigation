"""Tests for the confirmed two-zone competition task queue."""

import ast
import itertools
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nodes.decision.competition_task_core import (  # noqa: E402
    ZoneAssessment,
    freeze_two_zone_tasks,
)


def assessment(letter, abnormal=False, confidence=0.0):
    return ZoneAssessment(letter, abnormal, confidence)


class CompetitionTaskCoreTests(unittest.TestCase):
    def test_all_two_zone_combinations_sort_by_physical_order(self):
        for pair in itertools.combinations("ABCD", 2):
            for source_order in itertools.permutations("ABCD"):
                with self.subTest(pair=pair, source_order=source_order):
                    readings = [
                        assessment(letter, letter in pair, (index + 1) / 10.0)
                        for index, letter in enumerate(source_order)
                    ]
                    self.assertEqual(freeze_two_zone_tasks(readings), pair)

    def test_confidence_and_legacy_order_never_reorder_confirmed_targets(self):
        readings = [assessment("D", True, 0.99), assessment("A", True, 0.01)]
        for legacy_order in itertools.permutations("ABCD"):
            with self.subTest(legacy_order=legacy_order):
                self.assertEqual(
                    freeze_two_zone_tasks(readings, legacy_order), ("A", "D")
                )

    def test_zero_one_three_or_four_abnormal_results_fail_closed(self):
        for count in (0, 1, 3, 4):
            with self.subTest(count=count):
                readings = [
                    assessment(letter, index < count, 0.9)
                    for index, letter in enumerate("ABCD")
                ]
                with self.assertRaisesRegex(ValueError, "exactly two confirmed"):
                    freeze_two_zone_tasks(readings, tuple("DCBA"))
        with self.assertRaisesRegex(ValueError, "exactly two confirmed"):
            freeze_two_zone_tasks([])

    def test_two_confirmed_assessments_need_no_guessed_normal_zones(self):
        result = freeze_two_zone_tasks(
            (assessment(letter, True) for letter in ("C", "A"))
        )
        self.assertEqual(result, ("A", "C"))

    def test_letter_normalization_preserves_api_compatibility(self):
        self.assertEqual(
            freeze_two_zone_tasks(
                [assessment(" c ", True), assessment("a", True)]
            ),
            ("A", "C"),
        )

    def test_invalid_or_duplicate_letters_fail_even_with_two_abnormal_zones(self):
        for letter in ("", "E", "AB", None, 1):
            with self.subTest(letter=letter):
                with self.assertRaisesRegex(ValueError, "letter must be A/B/C/D"):
                    freeze_two_zone_tasks(
                        [
                            assessment("A", True),
                            assessment("C", True),
                            assessment(letter),
                        ]
                    )
        for duplicate in ("A", " a "):
            with self.subTest(duplicate=duplicate):
                with self.assertRaisesRegex(ValueError, "duplicates"):
                    freeze_two_zone_tasks(
                        [
                            assessment("A", True),
                            assessment("C", True),
                            assessment(duplicate),
                        ]
                    )

    def test_ambiguous_abnormal_flags_fail_instead_of_becoming_truthy(self):
        for abnormal in (None, "true", "false", 0, 1, [], object()):
            with self.subTest(abnormal=abnormal):
                with self.assertRaisesRegex(ValueError, "confirmed boolean"):
                    freeze_two_zone_tasks(
                        [
                            assessment("A", True),
                            assessment("C", True),
                            assessment("D", abnormal),
                        ]
                    )

    def test_invalid_confidence_is_rejected_without_ranking_targets(self):
        for confidence in (float("nan"), float("inf"), -1.0, None, "invalid"):
            with self.subTest(confidence=confidence):
                with self.assertRaisesRegex(ValueError, "confidence must be finite"):
                    freeze_two_zone_tasks(
                        [assessment("A", True, confidence), assessment("C", True)]
                    )

    def test_legacy_order_still_requires_valid_configuration(self):
        for legacy_order in (
            None,
            (),
            ("A", "B"),
            tuple("AABC"),
            tuple("ABCE"),
        ):
            with self.subTest(legacy_order=legacy_order):
                with self.assertRaisesRegex(ValueError, "permutation"):
                    freeze_two_zone_tasks(
                        [assessment("A", True), assessment("C", True)],
                        fallback_order=legacy_order,
                    )

    def test_result_is_an_immutable_two_item_snapshot(self):
        source = [assessment("C", True, 0.9), assessment("A", True, 0.8)]
        result = freeze_two_zone_tasks(source, tuple("DCBA"))
        source.append(assessment("D", True, 1.0))
        self.assertEqual(result, ("A", "C"))
        self.assertIsInstance(result, tuple)


class TaskManagerSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "src" / "nodes" / "decision" / "task_manager.py"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        method = next(
            node for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == "_tick_inspect_gauges"
        )
        stages = SimpleNamespace(COMPLETE="complete", ABORTED="aborted")
        namespace = {
            "ZoneAssessment": ZoneAssessment,
            "freeze_two_zone_tasks": freeze_two_zone_tasks,
            "InspectionStage": stages,
        }
        exec(compile(ast.get_source_segment(source, method), str(path), "exec"), namespace)
        cls.tick = staticmethod(namespace["_tick_inspect_gauges"])

    @staticmethod
    def state(abnormal_letters):
        info = {
            letter: SimpleNamespace(
                letter=letter,
                status="high" if letter in abnormal_letters else "normal",
                detected=True,
                stable_detected=True,
                confidence=0.8,
            )
            for letter in "ABCD"
        }
        return SimpleNamespace(
            _handle_timeout=mock.Mock(return_value=False),
            _inspection_workflow=SimpleNamespace(stage="complete", uncertain_attempts=[]),
            _gauge_info=info,
            _abnormal_zone_fallback_order=tuple("DCBA"),
            _abnormal_zones=(),
            _task_queue_frozen=False,
            _inspection_only=False,
            _finish_after_inspection=False,
            _enable_manipulation=True,
            _abort=mock.Mock(),
            _advance_to_next_phase=mock.Mock(),
            get_logger=mock.Mock(return_value=mock.Mock()),
        )

    def test_ambiguous_count_aborts_without_freezing_or_advancing(self):
        for letters in ("", "A", "ABC", "ABCD"):
            with self.subTest(letters=letters):
                state = self.state(letters)
                self.tick(state, 0.0)
                state._abort.assert_called_once()
                state._advance_to_next_phase.assert_not_called()
                self.assertFalse(state._task_queue_frozen)
                self.assertIn("exactly two confirmed", state._abort.call_args[0][0])

    def test_two_confirmed_zones_freeze_in_physical_order_then_advance(self):
        state = self.state("AC")
        state._gauge_info = dict(reversed(list(state._gauge_info.items())))
        self.tick(state, 0.0)
        self.assertEqual(state._abnormal_zones, ("A", "C"))
        self.assertTrue(state._task_queue_frozen)
        state._abort.assert_not_called()
        state._advance_to_next_phase.assert_called_once_with()

    def test_unconfirmed_or_invalid_status_does_not_become_an_abnormal_target(self):
        for key, value in (("detected", False), ("stable_detected", False), ("status", "unknown")):
            with self.subTest(key=key):
                state = self.state("AC")
                setattr(state._gauge_info["C"], key, value)
                self.tick(state, 0.0)
                state._abort.assert_called_once()
                state._advance_to_next_phase.assert_not_called()
                self.assertFalse(state._task_queue_frozen)


if __name__ == "__main__":
    unittest.main()
