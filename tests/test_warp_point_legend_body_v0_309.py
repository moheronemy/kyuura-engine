"""v0.309（docs/warp-point-legend-body-v0.309.md）: ワープポイント（PMCG6-080。お互いの対戦ポケモンを、それぞれ控えポケモンと入れ替える。入れ替えは相手プレイヤーが先）で、
相手の対戦ポケモンが［でんせつのからだ］で入れ替わらない（v0.117 の ``legend_body_skip``。ログ ``trainer_effect_blocked``）とき、使ったプレイヤーの入れ替えの決定を、エンジンの
状態の確かめ（``SwitchBothActivesTrainer.decision_problems``）が「相手プレイヤーの入れ替えのまえに出ている」として止めていた（``STATE_INTEGRITY``）。

0.308.0 の全デッキの対戦（2,144 局）の 2 局（L117 対 M93）で見つかった。確かめる側が、相手の ``trainer_effect_blocked`` も相手の側を終えた印として数える。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import PlaceStartingPokemon, PlayTrainer, ResolveDecision, apply_command, new_game
from kyuura_engine.engine import check_invariants
from tests import helpers as H
from tests import test_retreat_return_active_powers_v0_117 as T117
from tests.log_audit import log_problems, observation_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAIKOU = T117.RAIKOU  # ライコウ（PF3-004。［でんせつのからだ］）
DECK0 = [H.RATTATA] * 4 + [H.MACHOP] * 4 + [H.WARP_POINT] * 4 + [H.WATER] * 48
DECK1 = [RAIKOU] * 4 + [H.RATTATA] * 4 + [H.WATER] * 52
NEEDLE = "相手プレイヤーの入れ替えのまえに出ている"


def board(me, opponent):
    return T117.board(me, hand=(H.WARP_POINT,), opponent=opponent)


def warp(state):
    return apply_command(state, PlayTrainer(0, T117.uid(state, H.WARP_POINT)))


def opening(state):
    mine = [state.cards[u].card_id for u in state.players[0].hand]
    theirs = [state.cards[u].card_id for u in state.players[1].hand]
    return state.mulligan_rounds == () and H.RATTATA in mine and H.MACHOP in mine and H.WARP_POINT in mine and RAIKOU in theirs and H.RATTATA in theirs


@functools.lru_cache(maxsize=None)
def seed():
    return H.find_seed(DECK0, DECK1, opening, limit=40000)


def game():
    """正式な対戦開始（集合 CS-KYUURA-PLAY-TR45@1）から、1 番にプレイヤー 0 がワープポイントを使う（相手のバトル場はライコウ）。"""
    state = new_game(DECK0, DECK1, seed(), conventions="CS-KYUURA-PLAY-TR45@1")
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", H.RATTATA)[0], (H.uids(state, 0, "hand", H.MACHOP)[0],)))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", RAIKOU)[0], (H.uids(state, 1, "hand", H.RATTATA)[0],)))
    return H.finish_setup(state, janken_winner=0)


class WarpPointLegendBodyTest(unittest.TestCase):
    def test_the_user_switches_after_the_blocked_opponent(self):
        state = board(T117.mon(H.HITMONCHAN), T117.mon(RAIKOU))
        asked = warp(state)
        self.assertEqual((asked.decision.kind, asked.decision.player), ("select_pokemon", 0))
        self.assertEqual([e["kind"] for e in asked.log[len(state.log):]], ["play_trainer", "trainer_effect_blocked"])
        self.assertEqual(check_invariants(asked), [])
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
        self.assertEqual(done.cards[done.players[1].active.card].card_id, RAIKOU)  # 相手は入れ替わらない
        self.assertEqual(done.cards[done.players[0].active.card].card_id, H.RATTATA)  # 使ったプレイヤーは入れ替わる

    def test_unchanged_cases(self):
        """自分の側が［でんせつのからだ］（相手が先に選ぶ）・両方が［でんせつのからだ］（どちらも入れ替わらない）は、今までどおり。"""
        asked = warp(board(T117.mon(RAIKOU), T117.mon(H.HITMONCHAN)))
        self.assertEqual((asked.decision.kind, asked.decision.player), ("select_pokemon", 1))
        both = warp(board(T117.mon(RAIKOU), T117.mon(T117.ENTEI)))
        self.assertIsNone(both.decision)
        self.assertEqual([e["kind"] for e in both.log if e["kind"] == "trainer_effect_blocked"], ["trainer_effect_blocked"] * 2)

    def test_the_check_still_detects_a_decision_before_the_opponent(self):
        asked = warp(board(T117.mon(H.HITMONCHAN), T117.mon(RAIKOU)))
        bad = asked.clone()
        bad.log = tuple(MappingProxyType(dict(e)) for e in asked.log if e["kind"] != "trainer_effect_blocked")
        self.assertTrue([p for p in check_invariants(bad) if NEEDLE in p])

    def test_a_real_game_passes_the_audits(self):
        state = game()
        asked = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.WARP_POINT)[0]))
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
        self.assertEqual([(e["kind"], e.get("player")) for e in done.log[len(state.log):]],
                         [("play_trainer", 0), ("trainer_effect_blocked", 1), ("switch", 0), ("discard_trainer", 0)])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_document(self):
        doc = (ROOT / "docs" / "warp-point-legend-body-v0.309.md").read_text(encoding="utf-8")
        for word in ("PMCG6-080", "trainer_effect_blocked", "STATE_INTEGRITY", "2,144 局", "L117", "M93"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("warp-point-legend-body-v0.309.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
