"""v0.325（docs/lost-target-decision-v0.325.md）: ワザの途中で相手の対戦ポケモンが場をはなれた（エンテイ PF2-008 の［はしりさる］の「おもて」）あとの、ワザの残りの要素。

直す前は、相手のエネルギーのトラッシュ・入れ替えなどの要素で内部エラー、残りの要素が決定を待つと ``STATE_INTEGRITY`` になった（既定の集合でも）。
"""

from __future__ import annotations

import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from kyuura_engine.coins import CoinSide
from kyuura_engine.engine import check_invariants
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_reactive_powers_trainer_damage_v0_61 as T61

ROOT = pathlib.Path(__file__).resolve().parent.parent
POOL = load_card_pool().definitions
ENTEI = "PF2-008"
ENERGY = {"grass": H.GRASS, "fire": H.FIRE, "water": H.WATER, "lightning": H.LIGHTNING, "psychic": "PMCG1-101", "fighting": H.FIGHTING, "colorless": H.WATER, "metal": H.METAL_ENERGY_NEO1}
# 残りの要素の形がちがうワザ（カード → ワザの名前）
LOST = {"PMCG1-059": "かぜおこし", "PMCG1-069": "はかいこうせん", "PMCG4-030": "じりょくせん", "PMCG6-025": "メラメラ", "neo2-044": "こうそくスピン",
        "neo2-011": "しょうげきは"}
WAITS = {"ES1-009": "きゅうけつ", "PR1-040": "デンキとばし", "PMCG4-014": "ひばしら", "PMCG4-028": "エナジーボム", "GD5-001": "ファイヤーテール", "neo4-095": "てんしのキッス",
         "PRN-033": "はしゃぐ", "neo4-076": "ばくれつしんか"}


def bolted(card, name):
    """``card`` のワザ ``name`` をエンテイに使い、コインがすべて「おもて」で、エンテイが山札にもどったところ。"""
    definition = POOL[card]
    index = next(i for i, a in enumerate(definition.attacks) if a.name_ja == name)
    spec = {"card": card, "energy": [ENERGY[t.value] for t in definition.attacks[index].cost] + [H.WATER], "damage": 10}
    if definition.is_evolution_pokemon:
        spec["evolved_from"] = next(c for c, d in POOL.items() if d.name_ja == definition.evolves_from)
    state = H.with_coin_results(T61.table(spec, opponent_active=T61.mon(ENTEI, (H.FIRE,))), *[CoinSide.HEADS] * 6)
    return state, apply_command(state, UseAttack(0, index))


class LostTargetTest(unittest.TestCase):
    def finish(self, before, state):
        while state.decision is not None and state.turn_number == before.turn_number:
            T11.audited(self, state)
            d = state.decision
            stops = set(d.context_value("unresolved_choices", ()) or ())
            options = [o for o in d.options if o not in stops]
            state = apply_command(state, ResolveDecision(d.player, d.id, tuple(options[:max(1, d.min_choices)]) if d.max_choices else ()))
        return state

    def test_the_rest_of_the_attack_goes_on(self):
        for card, name in {**LOST, **WAITS}.items():
            with self.subTest(card=card, name=name):
                before, state = bolted(card, name)
                self.assertTrue([e for e in state.log if e["kind"] == "bolt_check" and e["returned"]])
                self.assertIsNone(state.players[1].active)
                if card in WAITS:
                    self.assertEqual(state.decision.resume, "attack")  # 残りの要素の決定を待つあいだ、相手のバトル場は空
                done = self.finish(before, state)
                self.assertIsNotNone(done.players[1].active)  # 相手が、かわりの対戦ポケモンを出した
                T11.audited(self, done)

    def test_an_empty_active_spot_is_still_detected(self):
        """続きの情報に、場をはなれた相手の対戦ポケモンの記録がなければ、今までどおり見つける。"""
        _, state = bolted("PR1-040", WAITS["PR1-040"])
        self.assertEqual(check_invariants(state), [])
        bad = state.clone()
        context = tuple((k, tuple(x for x in v if x[0] != "secret_lost") if k == "frame" else v) for k, v in state.decision.context)
        bad.decision = type(state.decision)(**{**state.decision.__dict__, "context": context})
        self.assertTrue([p for p in check_invariants(bad) if "バトル場にポケモンがいないまま" in p])

    def test_document(self):
        doc = (ROOT / "docs" / "lost-target-decision-v0.325.md").read_text(encoding="utf-8")
        for word in (ENTEI, "はしりさる", "STATE_INTEGRITY", "70 とおり"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("lost-target-decision-v0.325.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
