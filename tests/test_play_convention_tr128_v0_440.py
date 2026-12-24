"""v0.440（docs/play-convention-tr128-v0.440.md）: オニスズメの「オウムがえし」で、受けた「なきごえ」の「-10」の効果も、1 度だけ与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1（開発用の集合 CS-KYUURA-PLAY-TR128@1。v0.433 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr52_v0_331 as T52
from tests import test_play_convention_tr76_v0_367 as T76
from tests import test_play_convention_tr115_v0_421 as T115
from tests import test_play_convention_tr124_v0_433 as T124
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

OM1, G, R, W, HD = T31.OM1, H.GRASS, H.FIRE, H.WATER, T115.HD
CHARMANDER, CUBONE = "QSG-007", "PMCG2-029"
KIND = "reduced_damage_to_source_next_turn"


def received(key, card=CHARMANDER, energy=(R, R), index=0, hand=()):
    """プレイヤー 1 のヒトカゲの「なきごえ」を受けたオニスズメの番。"""
    state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G]}, "bench": [H.RATTATA], "deck": [W] * 10},
                                {"active": {"card": card, "energy": list(energy)}, "bench": [H.RATTATA], "hand": list(hand), "deck": [W] * 10}], turn_number=8, current_player=1)
    return apply_command(T31.under(state, key), UseAttack(1, index))


def given(state):
    return [e for e in state.players[1].active.persistent_effects if e.kind == KIND]


class ReflectGrowlTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 128, "0.440.0", "PC-MIRROR-MOVE-REFLECT-ONCE-GROWL", (OM1,), T124.ReflectSourceLockTest.CONV
    PATHS, DOC, SHEET = (*T124.ReflectSourceLockTest.PATHS, "reduced_damage"), "play-convention-tr128-v0.440", "play-stop-decision-sheet-v0.437.md"
    CARDS = (H.SPEAROW, CHARMANDER)

    def stops(self):
        return [("growl", received, T31.USE, OM1)]

    def test_the_opponent_deals_less_to_the_reflecting_pokemon(self):
        state = received(tr(128))
        done = apply_command(state, T31.USE)
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["element"], record["source"], record["pokemon_id"]), (0, "reduced_damage", T31.ATTACK, state.players[0].active.pokemon_id))
        (effect,) = given(done)
        self.assertEqual((effect.source_player, effect.source_card, effect.active_turn, effect.amount), (0, state.players[0].active.card, state.turn_number + 1, 10))
        self.audited(done)
        hit = apply_command(H.with_coin_results(done, HD), UseAttack(1, 1))  # ほのおのしっぽ（30）
        self.assertEqual(hit.players[0].active.damage, 20)
        self.assertEqual(given(hit), [])
        self.audited(hit)
        later = apply_command(done, EndTurn(1))
        self.assertEqual(given(later), [])

    def test_other_pokemon_receive_full_damage(self):
        """「このカード」はオニスズメ: 突風で別のポケモンがバトル場に出れば、そのポケモンが受けるダメージはへらない。"""
        done = apply_command(received(tr(128), hand=(H.GUST,)), T31.USE)
        gone = apply_command(done, PlayTrainer(1, H.uids(done, 1, "hand", H.GUST)[0]))
        if gone.decision is not None:
            gone = apply_command(gone, ResolveDecision(1, gone.decision.id, gone.decision.options[:1]))
        hit = apply_command(gone, UseAttack(1, 1))
        self.assertEqual([e["amount"] for e in hit.log if e["kind"] == "damage" and e["turn"] == done.turn_number], [30])
        self.audited(hit)

    def test_cubone_attack_still_stops(self):
        """カラカラの「なきつく」（期限の書き方が違う）は、この集合でも止まる。"""
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(received(tr(128), CUBONE, ("PMCG1-102",)), T31.USE)
        self.assertEqual(caught.exception.code, OM1)

    def test_earlier_effects_are_the_same_as_before(self):
        makers = [lambda key, o=o: T31.received(key, o, HD) for o in (T31.SING, T31.POISON_STING, T52.AURORA, T52.SMOKE, T76.SCREECH, T115.STRING, T115.BIND)] + [T124.received]
        for make in makers:
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(H.with_coin_results(make(tr(n)), HD), T31.USE).log] for n in (127, 128)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_log_audit_from_the_start(self):
        g = Game((deck({H.SPEAROW: 4, G: 8}), deck({CHARMANDER: 4, R: 12})), ((H.SPEAROW, G, G), (CHARMANDER, R, R)), conventions="CS-KYUURA-PLAY-TR128@1")
        g.place(0, H.SPEAROW).place(1, CHARMANDER).start().attach(0, G).end().attach(1, R).end().attach(0, G).end().attach(1, R).end().attach(0, W).end()
        done = g.do(UseAttack(1, 0)).do(UseAttack(0, 1)).do(UseAttack(1, 1)).end().state
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["reduced_damage"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(received(tr(128)), T31.USE)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)), ("dropped", lambda log: log.pop(at(log))),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
