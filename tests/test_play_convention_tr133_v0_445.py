"""v0.445（docs/play-convention-tr133-v0.445.md）: オニスズメの「オウムがえし」で、受けた「選んだワザを使えない」効果を、相手のワザを新しく 1 つ選んで与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1（開発用の集合 CS-KYUURA-PLAY-TR133@1。v0.440 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr52_v0_331 as T52
from tests import test_play_convention_tr76_v0_367 as T76
from tests import test_play_convention_tr115_v0_421 as T115
from tests import test_play_convention_tr124_v0_433 as T124
from tests import test_play_convention_tr128_v0_440 as T128
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

OM1, G, W, P, HD = T31.OM1, H.GRASS, H.WATER, H.PSYCHIC, T115.HD
STANTLER, VENONAT, SLOWPOKE = "neo3-049", "ES3-004", "PR1-006"
USED = {STANTLER: (0, (W, W, W)), VENONAT: (0, (G, G)), SLOWPOKE: (1, (P, P))}  # カード → (ワザを使えなくするワザの位置, エネルギー)


def received(key, card=STANTLER, locked=0):
    """プレイヤー 1 のワザで、``locked`` 番目のワザを使えなくされたオニスズメの番。"""
    index, energy = USED[card]
    state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G]}, "bench": [H.RATTATA], "deck": [W] * 10},
                                {"active": {"card": card, "energy": list(energy)}, "bench": [H.RATTATA], "deck": [W] * 10}], turn_number=8, current_player=1)
    state = apply_command(H.with_coin_results(T31.under(state, key), HD), UseAttack(1, index))
    return apply_command(state, ResolveDecision(1, state.decision.id, (locked,)))


def locks(state, player=1):
    return [e for e in state.players[player].active.persistent_effects if e.kind == "cannot_use_attack"]


class ReflectAttackLockTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 133, "0.445.0", "PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK", (OM1,), T128.ReflectGrowlTest.CONV
    PATHS, DOC, SHEET = (*T128.ReflectGrowlTest.PATHS, "attack_lock"), "play-convention-tr133-v0.445", "play-stop-decision-sheet-v0.437.md"
    CARDS = (H.SPEAROW, STANTLER, VENONAT)

    def stops(self):
        return [(card, lambda key, card=card: received(key, card), T31.USE, OM1) for card in USED]

    def test_a_new_attack_is_chosen_and_locked(self):
        for card in USED:
            attacks = received(tr(133), card).definitions[card].attacks
            for index in range(len(attacks)):
                with self.subTest(card=card, index=index):
                    state = received(tr(133), card)
                    asked = apply_command(state, T31.USE)
                    self.assertEqual((asked.decision.kind, asked.decision.player, asked.decision.options), ("select_opponent_attack", 0, tuple(range(len(attacks)))))
                    self.assertEqual(sum(e["kind"] == "coin_flip" for e in asked.log), sum(e["kind"] == "coin_flip" for e in state.log))  # コインは投げない
                    self.audited(asked)
                    done = apply_command(asked, ResolveDecision(0, asked.decision.id, (index,)))
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["element"], record["source"]), (0, "attack_lock", T31.ATTACK))
                    (lock,) = locks(done)
                    self.assertEqual((lock.source_player, lock.target_attack_index, lock.active_turn), (0, index, state.turn_number + 1))
                    self.audited(done)
                    with self.assertRaises(IllegalActionError):
                        apply_command(done, UseAttack(1, index))
                    other = next((i for i in range(len(attacks)) if i != index), None)
                    if other is not None:
                        used = apply_command(H.with_coin_results(done, HD), UseAttack(1, other))  # 選ばなかったワザは使える
                        self.assertEqual([(e["player"], e["attack_index"]) for e in used.log if e["kind"] == "attack"][-1], (1, other))
                    later = apply_command(done, EndTurn(1))
                    self.assertEqual(locks(later), [])
                    self.audited(later)

    def test_the_attack_itself_may_be_locked(self):
        """「オウムがえし」を選ばれたら、今までどおり、その番は使えない。"""
        with self.assertRaises(IllegalActionError):
            apply_command(received(tr(133), locked=1), T31.USE)

    def test_cubone_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(T128.received(tr(133), T128.CUBONE, ("PMCG1-102",)), T31.USE)
        self.assertEqual(caught.exception.code, OM1)

    def test_earlier_effects_are_the_same_as_before(self):
        makers = [lambda key, o=o: T31.received(key, o, HD) for o in (T31.SING, T31.POISON_STING, T52.AURORA, T52.SMOKE, T76.SCREECH, T115.STRING, T115.BIND)] + [T124.received, T128.received]
        for make in makers:
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(H.with_coin_results(make(tr(n)), HD), T31.USE).log] for n in (132, 133)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_log_audit_from_the_start(self):
        g = Game((deck({H.SPEAROW: 4, G: 12}), deck({STANTLER: 4, H.CHANSEY: 4})), ((H.SPEAROW, G, G), (STANTLER, W, W)), conventions="CS-KYUURA-PLAY-TR133@1")
        g.place(0, H.SPEAROW).place(1, STANTLER).start().attach(0, G).end().attach(1, W).end().attach(0, G).end().attach(1, W).end().attach(0, W).end()
        done = g.do(UseAttack(1, 0)).answer((0,)).do(UseAttack(0, 1)).answer((1,)).end().state
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["attack_lock"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        asked = apply_command(received(tr(133)), T31.USE)
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, (0,)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)), ("dropped", lambda log: log.pop(at(log))),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
