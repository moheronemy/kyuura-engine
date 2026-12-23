"""v0.421（docs/play-convention-tr115-v0.421.md）: オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果も、1 度だけ与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1（開発用の集合 CS-KYUURA-PLAY-TR115@1。v0.367 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import PeriodLeaveLock
from tests import helpers as H
from tests import test_active_leave_locks_v0_93 as T93
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr52_v0_331 as T52
from tests import test_play_convention_tr76_v0_367 as T76
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

OM1, G, HD, TL = T31.OM1, H.GRASS, H.CoinSide.HEADS, H.CoinSide.TAILS
STRING = (T93.CATERPIE, (G,), 1)  # キャタピーの「からまるいと」: 10 ダメージ。「おもて」なら、次の相手の番が終わるまでバトル場をはなれられない
BIND = (T93.TANGELA, (G, G), 0)  # モンジャラの「からみつく」: 同じ（きぜつの例外を書いている）


def locks(state, player=1):
    return T93.effects_of(state.players[player].active, PeriodLeaveLock)


class ReflectLeaveLockTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 115, "0.421.0", "PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK", (OM1,), T76.ReflectDamageTakenTest.CONV
    PATHS, DOC, SHEET = (*T76.ReflectDamageTakenTest.PATHS, "leave_lock"), "play-convention-tr115-v0.421", "play-stop-decision-sheet-v0.417.md"
    CARDS = (H.SPEAROW, T93.CATERPIE, T93.TANGELA)

    def stops(self):
        return [(name, lambda key, opponent=opponent: T31.received(key, opponent, HD), T31.USE, OM1) for name, opponent in (("string", STRING), ("bind", BIND))]

    def test_the_effect_is_given_with_its_own_length(self):
        for opponent, exception in ((STRING, False), (BIND, True)):
            with self.subTest(card=opponent[0]):
                state = T31.received(tr(115), opponent, HD)
                received = state.players[0].active.damage
                done = apply_command(state, T31.USE)
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["element"], record["source"]), (0, "leave_lock", T31.ATTACK))
                (given,) = locks(done)
                turn = state.turn_number
                self.assertEqual((given.source_player, given.created_turn, given.active_turn, given.end_turn, given.knockout_exception), (0, turn, turn, turn + 1, exception))
                self.assertEqual(T76.damages(done, state), [received])
                self.assertEqual([e for e in done.log[len(state.log):] if e["kind"] == "coin_flip"], [])
                self.audited(done)
                target = done.players[1].active
                with self.assertRaises(IllegalActionError):
                    apply_command(done, Retreat(1, tuple(target.energy[:1]), done.players[1].bench[0].card))
                later = apply_command(done, EndTurn(1))  # 次の相手の番が終わったので、効果も終わる
                self.assertEqual(locks(later), [])
                self.audited(later)

    def test_tails_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(T31.received(tr(n), STRING, TL), T31.USE).log] for n in (114, 115)]
        self.assertEqual(*logs)

    def test_other_cases_still_stop(self):
        """「どくしばり」（どくといっしょに受けた）・「くいつく」（このカードがバトル場にいるかぎり）は止まる。"""
        ariados, croconaw = T93.m(T93.DARK_ARIADOS), T93.m(T93.CROCONAW)
        for name, spec, energy, index in (("poison_bind", ariados, [G, G, G], 1), ("jaw_clamp", croconaw, [H.WATER] * 3, 1)):
            with self.subTest(name=name):
                state = H.build_test_state([{"active": {"card": H.SPEAROW, "energy": [G, G, G]}, "bench": [H.RATTATA]}, {"active": {**spec, "energy": energy}, "bench": [H.RATTATA]}],
                                           turn_number=8, current_player=1)
                state = T31.under(H.with_coin_results(state, HD), tr(115))
                state.players[0].active.damage = 0
                state = T31.healed(apply_command(state, UseAttack(1, index)))
                self.assertEqual(state.current_player, 0)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, T31.USE)
                self.assertEqual(caught.exception.code, OM1)

    def test_earlier_effects_are_the_same_as_before(self):
        for opponent in (T31.SING, T31.POISON_STING, T52.AURORA, T52.SMOKE, T76.SCREECH):
            with self.subTest(card=opponent[0]):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(H.with_coin_results(T31.received(tr(n), opponent, HD), HD), T31.USE).log] for n in (114, 115)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self):
        """正式な対戦開始からの局: 「からまるいと」の「おもて」を受けたオニスズメが、「オウムがえし」を使う。"""
        g = Game((deck({H.SPEAROW: 4, G: 8}), deck({T93.CATERPIE: 4, G: 8})), ((H.SPEAROW, G, G, G), (T93.CATERPIE, G)), conventions="CS-KYUURA-PLAY-TR115@1")
        g.place(0, H.SPEAROW).place(1, T93.CATERPIE).start().attach(0, G).end().attach(1, G).end().attach(0, G).end(2).attach(0, G).end()
        g.state = H.with_coin_results(g.state, HD)
        return g.do(UseAttack(1, 1)).do(UseAttack(0, 1)).state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["leave_lock"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = max(i for i, e in enumerate(done.log) if e["kind"] == "persistent_effect_added")
        self.assertTrue(log_problems(rewritten(done, lambda log: log[at].update(end_turn=log[at]["end_turn"] + 2))))

    def test_audit_detects_tampering(self):
        done = apply_command(T31.received(tr(115), STRING, HD), T31.USE)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)),
                              ("dropped", lambda log: log.pop(at(log))), ("old_convention", lambda log: log[at(log)].update(convention=self.REPLACES)),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
