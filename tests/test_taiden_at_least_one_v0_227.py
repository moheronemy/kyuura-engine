"""v0.227: マチスのエレブー（PMCG5-041・GD3-010・PR1-040）の［たいでん］「自分のトラッシュに「雷」エネルギーカードがあれば、最大2枚を取り出して、自分につける。」を、
条件に合うカードがあれば 1〜2 枚をつけ、なければ選択を出さずに解決すると読む（docs/taiden-at-least-one-v0.227.md。「あれば」は解決のときの条件、「最大2枚」は選べる枚数の上限。
プレイ用のエンジンの実装解釈。当時の公式の裁定は未確認）。

- 選べるカードがあれば決定の下限は 1（空の答えは通常の不正な入力。状態・乱数・ログは変わらない）。0.226.0 までは空の答えが HC7（UNRESOLVED_ATTACH_FROM_DISCARD_ZERO）
- 選べるカードがない（トラッシュが空・条件に合うカードがない）なら決定を出さずに番が終わる
- 「つけてよい」（［じゅうでん］）の 0 枚・枚数の決まったワザ（マチスのピカチュウの［たいでん］）・ほかの「最大N枚」（［エネルギーきゅうしゅう］の HC7）は変えない
"""
from __future__ import annotations

import inspect
import itertools
import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.errors import EngineError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import apply_kernel, build_test_state

L, P, F, DCE, TR, G = "PMCG1-100", "PMCG1-101", "PMCG1-102", "PMCG1-096", "PMCG1-091", "PMCG1-097"
TAIDEN = ("PMCG5-041", "GD3-010", "PR1-040")
OPP = {"active": {"card": "PMCG1-001"}, "bench": [{"card": "PR1-025"}], "deck": [G] * 8}


def board(card, discard, energy=L, deck=None):
    return build_test_state([OPP, {"active": {"card": card, "energy": [energy], "damage": 20}, "bench": [], "discard": discard, "deck": deck or [energy] * 8}],
                            current_player=1, turn_number=10)


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class TaidenTest(unittest.TestCase):
    def test_at_least_one_card_when_cards_are_there(self):
        for card in TAIDEN:
            for discard, n in (([L, "PMCG1-079", "PMCG1-081", L, L], 3), ([L, TR], 1)):
                with self.subTest(card=card, n=n):
                    st = board(card, discard)
                    at = apply_command(st, UseAttack(1, 0))
                    d = at.decision
                    self.assertEqual((d.kind, d.player, d.min_choices, d.max_choices, len(d.options)), ("attach_from_discard", 1, 1, min(2, n), n))
                    for k in range(1, d.max_choices + 1):
                        for choice in itertools.combinations(d.options, k):
                            done = apply_command(at, ResolveDecision(1, d.id, choice))
                            att = done.players[1].active
                            self.assertEqual(att.energy[1:], list(sorted(choice, key=list(at.players[1].discard).index)))
                            self.assertTrue(all(u not in done.players[1].discard for u in choice))
                            self.assertEqual((done.decision, done.current_player), (None, 0))

    def test_the_empty_answer_is_an_ordinary_invalid_input(self):
        for card in TAIDEN:
            with self.subTest(card=card):
                at = apply_command(board(card, [L, L, L]), UseAttack(1, 0))
                before = full(at)
                with self.assertRaises(EngineError) as raised:
                    apply_command(at, ResolveDecision(1, at.decision.id, ()))
                self.assertEqual(raised.exception.code, "INVALID_CHOICE_COUNT")
                self.assertEqual(full(at), before)

    def test_no_decision_without_a_basic_lightning_card(self):
        for card in TAIDEN:
            for discard in ([], [F, DCE, "PMCG1-079", TR]):
                with self.subTest(card=card, discard=discard):
                    st = board(card, discard)
                    done = apply_command(st, UseAttack(1, 0))
                    self.assertEqual((done.decision, done.current_player), (None, 0))
                    self.assertEqual(done.players[1].active.energy, st.players[1].active.energy)

    def test_the_answer_check_uses_the_same_lower_bound(self):
        # 決定の確かめ（effects.AttachDiscardEnergyToSelf.decision_problems）と要素（programs.AttachFromDiscard(at_least_one=True)）の下限がどちらも 1
        self.assertIn("choices=(1, min(self.max_cards, len(candidates)))", inspect.getsource(E.AttachDiscardEnergyToSelf.decision_problems))
        built = PR.BUILDERS[E.AttachDiscardEnergyToSelf](E.DEFAULT_EFFECTS.attack_entry("PMCG5-041", 0).effect)
        self.assertEqual([(type(x).__name__, x.at_least_one, x.exact, x.max_cards) for x in built], [("AttachFromDiscard", True, False, 2)])
        for key in ("PR1-007", "PR1-008"):
            built = PR.BUILDERS[E.AttachDiscardEnergyCardsToSelf](E.DEFAULT_EFFECTS.attack_entry(key, 0).effect)
            self.assertFalse(built[0].at_least_one)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for card in TAIDEN:
            st = board(card, [L, TR, L])
            at = apply_command(st, UseAttack(1, 0))
            for choice in [c for k in (1, 2) for c in itertools.combinations(at.decision.options, k)]:
                direct = apply_command(at, ResolveDecision(1, at.decision.id, choice))
                for mode in PREFLIGHT_MODES:
                    with self.subTest(card=card, choice=choice, mode=mode):
                        k = apply_kernel(st, UseAttack(1, 0), preflight=mode)
                        k = apply_kernel(k, ResolveDecision(1, k.decision.id, choice), preflight=mode)
                        self.assertEqual(full(k), full(direct))


class UnchangedTest(unittest.TestCase):
    def test_may_attach_still_allows_zero(self):
        st = board("PR1-020", [], deck=[L, G, L, G] * 2)
        at = apply_command(st, UseAttack(1, 0))
        self.assertEqual((at.decision.min_choices, at.decision.max_choices), (0, 1))
        done = apply_command(at, ResolveDecision(1, at.decision.id, ()))
        self.assertIsNone(done.decision)

    def test_exact_count_still_requires_one(self):
        at = apply_command(board("GD3-002", [L, L, TR]), UseAttack(1, 0))
        self.assertEqual((at.decision.min_choices, at.decision.max_choices), (1, 1))

    def test_other_up_to_n_keeps_hc7(self):
        at = apply_command(board("PR1-007", [L, F, TR], energy=P), UseAttack(1, 0))
        self.assertEqual((at.decision.min_choices, at.decision.max_choices), (0, 2))
        with self.assertRaises(EngineError) as raised:
            apply_command(at, ResolveDecision(1, at.decision.id, ()))
        self.assertEqual(raised.exception.code, "UNRESOLVED_ATTACH_FROM_DISCARD_ZERO")


if __name__ == "__main__":
    unittest.main()
