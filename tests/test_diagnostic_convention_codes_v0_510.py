"""v0.510（docs/diagnostic-convention-codes-v0.510.md）: 続行規約による不正な操作のコードが、すべて診断のコード表にある。"""

import importlib.util
import pathlib
import unittest
from unittest import mock

from kyuura_engine import PlayTrainer
from kyuura_engine import adapter as A
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from tests import test_neo_trainer_components_v0_80 as S80
from tests import test_play_convention_tr11_v0_258 as T11

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODES = (E.STATED_NONE_CODE, E.ZERO_CHOICE_NONE_CODE)


def builder():
    spec = importlib.util.spec_from_file_location("build_diagnostic_catalog_v0_510", ROOT / "scripts" / "build_diagnostic_catalog.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ConventionCodesTest(unittest.TestCase):
    def test_codes_are_in_the_catalog(self):
        for code in CODES:
            with self.subTest(code=code):
                entry = D.default_catalog().get(code)
                self.assertIsNotNone(entry)
                self.assertEqual((entry.category, entry.text), (D.INVALID_INPUT, "選べるカード・ポケモンがないので、このカードは使えません。"))

    def test_real_rejection_is_mapped(self):
        for name, _, card, board in T11.NONE_CASES:
            with self.subTest(case=name):
                state = T11.under(S80.board([card], **board))
                uid = next(u for u in state.players[0].hand if state.cards[u].card_id == card)
                result = A.submit(state, PlayTrainer(0, uid))
                self.assertEqual((result.outcome, result.diagnosis.category, result.diagnosis.diagnostic_id), (D.REJECTED, D.INVALID_INPUT, E.ZERO_CHOICE_NONE_CODE))
                self.assertTrue(result.verifier.mapped)

    def test_codes_are_collected_from_the_calls(self):
        """呼び出しの引数から集める（手で並べない）。読みとれない呼び出しがあれば --check の問題になる。"""
        B = builder()
        codes, unread = B._argument_codes("unresolved_or_convention_rejection", 3)
        self.assertEqual((codes, unread), ({"NO_OPPONENT_BENCH", "NO_BENCH", "NO_DAMAGE_COUNTERS", *CODES}, []))
        with mock.patch.object(B, "_argument_codes", return_value=(codes, ["読みとれない"])):
            self.assertTrue(any("読みとれない" in p for p in B.build()[1]))


if __name__ == "__main__":
    unittest.main()
