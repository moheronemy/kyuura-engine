"""v0.444（docs/play-convention-tr132-v0.444.md）: オニスズメの「オウムがえし」で、受けた回復も、同じ数だけ相手に与えるプレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-HEAL@1（開発用の集合 CS-KYUURA-PLAY-TR132@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_play_convention_tr31_v0_278 as T31
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

CODE, G, W, HD, LAPRAS, DELIBIRD = "UNSUPPORTED_MIRROR_MOVE_EFFECT", H.GRASS, H.WATER, H.CoinSide.HEADS, "SI-018", "neo3-050"


def received(key, own=30, opponent=50):
    """プレイヤー 1 のラプラスの「やさしいうた」を受け、ポケモンチェックの「おもて」で「ねむり」が治ったオニスズメの番。ラプラスも、この番に 2 つ回復している。"""
    state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G], "damage": own}, "bench": [H.RATTATA], "deck": [W] * 10},
                                {"active": {"card": LAPRAS, "energy": [W, W], "damage": opponent}, "bench": [H.RATTATA], "deck": [W] * 10}], turn_number=8, current_player=1)
    state = apply_command(H.with_coin_results(T31.under(state, key), HD), UseAttack(1, 0))
    assert state.players[0].active.conditions.exclusive is None and state.current_player == 0
    return state


def present(key):
    """プレイヤー 1 のデリバードの「プレゼント」（「おもて」2 枚）で、2 個の回復だけを受けたオニスズメの番。"""
    state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G], "damage": 20}, "bench": [H.RATTATA], "deck": [W] * 10},
                                {"active": {"card": DELIBIRD, "energy": [W, W], "damage": 30}, "bench": [H.RATTATA], "deck": [W] * 10}], turn_number=8, current_player=1)
    return apply_command(H.with_coin_results(T31.under(state, key), HD, HD, H.CoinSide.TAILS), UseAttack(1, 0))


class ReflectHealTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 132, "0.444.0", "PC-MIRROR-MOVE-REFLECT-HEAL", (CODE,)
    DOC, SHEET, CARDS = "play-convention-tr132-v0.444", "play-stop-decision-sheet-v0.437.md", (H.SPEAROW, LAPRAS)

    def stops(self):
        return [("present", present, T31.USE, CODE)]

    def test_gentle_song_stops_in_the_previous_set(self):
        """「ねむり」もいっしょに受けるので、既定の集合は OM1、1 つ前の集合はこの停止コード。"""
        for key, code in ((C.DEFAULT_SET, T31.OM1), (tr(131), CODE)):
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(received(key), T31.USE)
            self.assertEqual(caught.exception.code, code)

    def test_healing_alone(self):
        """デリバードの「プレゼント」の「おもて」2 枚: 3 個の回復だけを受ける（のっていたのは 2 個）。"""
        state = present(tr(132))
        done = apply_command(state, T31.USE)
        self.assertEqual([r["processed"] for r in records(done, self.CONV)], [2])
        self.assertEqual((state.players[1].active.damage, done.players[1].active.damage), (30, 10))
        self.audited(done)

    def test_the_same_number_is_removed_then_sleep(self):
        """（オニスズメのダメージ, ラプラスの「やさしいうた」の前のダメージ） → とりのぞいた数。ラプラスは自分のワザでも 2 つ回復している。"""
        for own, opponent, count, removed in ((30, 50, 2, 2), (30, 30, 2, 1), (30, 0, 2, 0), (10, 50, 1, 1)):
            with self.subTest(own=own, opponent=opponent):
                state = received(tr(132), own, opponent)
                before = state.players[1].active.damage
                done = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), T31.USE)
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "element", "processed")], [0, T31.ATTACK, state.players[0].active.pokemon_id, "heal", count])
                self.assertEqual(done.players[1].active.damage, before - removed * 10)
                new = [e["kind"] for e in done.log[len(state.log):] if e["kind"] in ("damage", "attack_heal", "special_condition")]
                self.assertEqual(new, (["attack_heal"] if removed else []) + ["special_condition"])
                self.audited(done)

    def test_without_healing_it_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(received(tr(n), own=0), T31.USE).log] for n in (131, 132)]
        self.assertEqual(*logs)

    def test_only_the_last_turn_counts(self):
        """1 度与えたあとの、その次の自分の番には、受けたものがない。"""
        done = apply_command(H.with_coin_results(received(tr(132)), HD), T31.USE)
        later = apply_command(apply_command(done, EndTurn(1)), T31.USE)
        self.assertEqual(len(records(later, self.CONV)), 1)
        self.audited(later)

    def test_log_audit_from_the_start(self):
        g = Game((deck({H.SPEAROW: 4, G: 12}), deck({LAPRAS: 4})), ((H.SPEAROW, G, G), (LAPRAS, W, W)), conventions="CS-KYUURA-PLAY-TR132@1")
        g.place(0, H.SPEAROW).place(1, LAPRAS).start().attach(0, G).end().attach(1, W).end().attach(0, G).end().attach(1, W)
        g.state = H.with_coin_results(g.state, H.CoinSide.TAILS)
        g.do(UseAttack(1, 1)).attach(0, W).do(UseAttack(0, 0))  # れいとうビーム（20）と、つつく（10）
        g.state = H.with_coin_results(g.state, HD, HD)
        done = g.do(UseAttack(1, 0)).do(UseAttack(0, 1)).state
        self.assertEqual([r["processed"] for r in records(done, self.CONV)], [2])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(received(tr(132)), T31.USE)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("count", lambda log: log[at(log)].update(processed=3)), ("element", lambda log: log[at(log)].update(element="poison")),
                              ("dropped", lambda log: log.pop(at(log))), ("removed_more", lambda log: log[position(log, kind="attack_heal")].update(counters=3)),
                              ("not_given", lambda log: log[position(log, kind="reflect_received")].update(effects=("sleep",)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
