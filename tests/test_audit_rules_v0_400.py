"""v0.400（docs/audit-rules-v0.400.md）: 0.398.0 の全デッキの対戦の監査で出た、ログの監査の規則の抜けを直す（エンジンの処理は正しい）。"""

from __future__ import annotations

import functools
import unittest

from kyuura_engine import EvolvePokemon, Retreat, UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, TL = CoinSide.HEADS, CoinSide.TAILS
SET = "CS-KYUURA-PLAY-TR100@1"
P_, G_, L_ = H.PSYCHIC, H.GRASS, H.LIGHTNING
MEW, KAKUNA, GASTLY, HAUNTER = "PR1-005", "neo2-007", "PMCG3-029", "PMCG3-030"  # ミュウ［ニュートラルシールド］・コクーン（どくをだす）・ゴース・ゴースト［とうめい］
UNOWN_P, DROWZEE = "neo4-058", "PMCG1-045"  # アンノーンP［PERFORM］・スリープ（1: あやしいひかり）
MEWTWO, SPEAROW = "neo4-068", "PMCG2-034"  # ひかるミュウツー（リフレクトシールド）・オニスズメ（つつく）
PINECO, FORRETRESS = H.PINECO_NEO4, H.FORRETRESS_NEO2  # クヌギダマ・フォレトス［まきびし］


def coins(g, *sides):
    g.state = H.with_coin_results(g.state, *sides)
    return g


def poisoned(mine, first, bench, hand, attack, *sides, evolve=None):
    """4 番のコクーンの「どくをだす」のあと、5 番に ``first`` がワザ ``attack`` を使った局。``evolve`` は 3 番に進化させる（場の位置, カード）。"""
    g = Game((deck({**mine, P_: 20}), deck({H.WEEDLE: 4, KAKUNA: 4, G_: 20})), ((first, *bench, *hand, P_, P_), (H.WEEDLE, KAKUNA, G_, G_)), conventions=SET)
    g.place(0, first, bench).place(1, H.WEEDLE).start().attach(0, P_).end().attach(1, G_).end().attach(0, P_)
    if evolve is not None:
        where, card = evolve
        g.do(EvolvePokemon(0, g.uid(0, card), g.state.players[0].in_play()[where].pokemon_id))
    g.end().evolve(1, KAKUNA).attach(1, G_).do(UseAttack(1, 0))
    return coins(g, *sides).do(UseAttack(0, attack)).answer_all().end().state


@functools.lru_cache(maxsize=None)
def shield_bench():
    return poisoned({H.RATTATA: 4, MEW: 4}, H.RATTATA, (MEW, H.RATTATA), (), 0)


@functools.lru_cache(maxsize=None)
def shield_active():
    return poisoned({H.RATTATA: 4, MEW: 4}, MEW, (H.RATTATA,), (), 0, TL)


@functools.lru_cache(maxsize=None)
def clear_active(side):
    return poisoned({GASTLY: 4, HAUNTER: 4, H.RATTATA: 4}, GASTLY, (H.RATTATA,), (HAUNTER,), 0, side, TL, evolve=(0, HAUNTER))


@functools.lru_cache(maxsize=None)
def clear_bench(side):
    return poisoned({GASTLY: 4, HAUNTER: 4, H.RATTATA: 4}, H.RATTATA, (GASTLY, H.RATTATA), (HAUNTER,), 0, side, evolve=(1, HAUNTER))


@functools.lru_cache(maxsize=None)
def confused():
    """［PERFORM］のアンノーンP が、前の番にダメージを受けてこんらんし、ワザを使うときのコインが「うら」。"""
    g = Game((deck({UNOWN_P: 4, H.RATTATA: 4, P_: 20}), deck({DROWZEE: 4, P_: 20})), ((UNOWN_P, H.RATTATA, P_, P_), (DROWZEE, P_, P_)), conventions=SET)
    g.place(0, UNOWN_P, (H.RATTATA,)).place(1, DROWZEE).start().attach(0, P_).end().attach(1, P_).end().attach(0, P_).end().attach(1, P_)
    coins(g, HD).do(UseAttack(1, 1))
    return coins(g, TL).do(UseAttack(0, 0)).answer_all().end().state


@functools.lru_cache(maxsize=None)
def reflected():
    g = Game((deck({MEWTWO: 1, H.RATTATA: 4, P_: 12, L_: 12}), deck({SPEAROW: 4})), ((MEWTWO, H.RATTATA, P_, L_), (SPEAROW, H.WATER)), conventions=SET)
    g.place(0, MEWTWO, (H.RATTATA,)).place(1, SPEAROW).start().attach(0, P_).end().attach(1).end().attach(0, L_).do(UseAttack(0, 0))
    return coins(g, HD).do(UseAttack(1, 0)).answer_all().end().state


@functools.lru_cache(maxsize=None)
def spiked():
    """［まきびし］2 匹。交代で出たコラッタ（ダメージ 20）が、1 匹めの［まきびし］できぜつし、2 匹めのダメージは処理しない。"""
    g = Game((deck({H.RATTATA: 4}), deck({PINECO: 4, FORRETRESS: 4})), ((H.RATTATA,) * 2, (PINECO, PINECO, FORRETRESS, FORRETRESS)), conventions=SET)
    g.place(0, H.RATTATA, (H.RATTATA,)).place(1, PINECO, (PINECO,)).start().end(3).evolve(1, FORRETRESS)
    g.do(EvolvePokemon(1, g.uid(1, FORRETRESS), g.state.players[1].bench[0].pokemon_id)).end()
    first, second = g.active(0), g.state.players[0].bench[0]
    for card in (second.card, first.card, second.card):
        g.do(Retreat(0, (), card))
    while g.state.decision is not None:
        g.answer()
    return g.state


class AuditRulesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, word, change):
        self.assertTrue([p for p in log_problems(rewritten(state, change)) if word in p])

    def test_secrete_poison_against_neutral_shield(self):
        """［ニュートラルシールド］のミュウは、コクーンの「どくをだす」のダメージ・どくを受けない。発生元は、ワザを使った側ではなくコクーン。"""
        bench, active = shield_bench(), shield_active()
        i, j = position(bench.log, kind="damage_prevented", persistent_effect="neutral_shield"), position(active.log, kind="effect_prevented", persistent_effect="neutral_shield")
        self.assertEqual((bench.log[i]["attacker"], active.log[j]["attacker"], active.log[j]["element"]), (1, 1, "poison"))
        self.clean(bench)
        self.clean(active)
        self.found(bench, "ログから組み立てた発生元", lambda log: log[i].update(attacker=0))
        self.found(active, "ログから組み立てた発生元", lambda log: log[j].update(attacker_pokemon_id=99))
        self.found(bench, "が、相手の控え全員", lambda log: log.pop(i))
        self.found(bench, "が、相手の控えの 1 回ではない", lambda log: log.insert(i, dict(log[i])))

    def test_secrete_poison_against_invisible_wall(self):
        """［とうめい］は、「どくをだす」のワザで 1 回だけ判定する（バトル場のどく・控えのダメージ）。"""
        for side in (HD, TL):
            for where, state in (("active", clear_active(side)), ("bench", clear_bench(side))):
                with self.subTest(where=where, side=side.value):
                    i = position(state.log, kind="evade_check", effect=f"{KAKUNA}#0")
                    self.assertEqual((state.log[i]["attacker"], state.log[i]["evaded"]), (1, side is HD))
                    self.clean(state)
                    self.found(state, "の処理の中にない", lambda log: log[i].update(attacker=0))
        self.found(clear_active(TL), "判定（evade_check）なしで受けた", lambda log: log.pop(position(log, kind="evade_check", effect=f"{KAKUNA}#0")))

    def test_confusion_damage_ignores_perform(self):
        state = confused()
        i = position(state.log, kind="confusion_damage")
        self.assertEqual(state.log[i]["steps"], (("こんらん", 20), ("弱点", 40)))
        self.clean(state)

    def test_reflect_shield_damage(self):
        state = reflected()
        i = position(state.log, kind="reflect_shield_damage")
        self.assertEqual([(e["kind"], e["amount"]) for e in state.log[i:i + 2]], [("reflect_shield_damage", 20), ("damage", 20)])
        self.clean(state)
        self.found(state, "そのダメージが 1 回", lambda log: log.pop(i))
        self.found(state, "の登録と合わない", lambda log: log[i].update(amount=30))
        self.found(state, "「おもて」の判定がない", lambda log: log[position(log, kind="reflect_shield_check")].update(reflected=False))
        self.found(state, "ダメージを与えたワザの処理の中にない", lambda log: log[i].update(trigger=f"{SPEAROW}#1"))

    def test_promoted_pokemon_knocked_out_by_the_first_of_two_spikes(self):
        state = spiked()
        i = position(state.log, kind="knock_out")
        self.assertEqual([e["kind"] for e in state.log[i - 3:i + 1]], ["promote_active", "spikes_damage", "movement_damage_skipped", "knock_out"])
        self.assertEqual(state.log[i]["timing"], "power")
        self.clean(state)
        for label, change in (("not_knocked_out", lambda log: log[i - 2].update(knocked_out=False)), ("other_target", lambda log: log[i - 1].update(target_pokemon_id=99))):
            with self.subTest(label=label):
                self.found(state, "が、特殊能力の処理のすぐあとのきぜつと合わない", change)


if __name__ == "__main__":
    unittest.main()
