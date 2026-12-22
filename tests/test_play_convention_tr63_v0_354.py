"""v0.354（docs/play-convention-tr63-v0.354.md）: 残りHPが「10」のまま力がもどった［ずらかる］をはたらかせない（SC2）プレイ用の続行規約 PC-SCRAM-NOT-ON-POWER-RETURN@1
（開発用の集合 CS-KYUURA-PLAY-TR63@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J14 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, Retreat, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests import test_sc2_integrity_v0_144 as T144
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

SC2, HD, TL = "UNRESOLVED_SCRAM_POWER_RESTORED", CoinSide.HEADS, CoinSide.TAILS


def asleep(key, side=HD, **extra):
    """ねむりのタケシのオコリザル（HP70・ダメージ 60）の持ち主が番を終えるところ。ねむりのコインは ``side``。"""
    return under(H.with_coin_results(T61.table(T61.primeape(damage=60, sleep=True), **extra), side), key)


def confused(key, **extra):
    return under(T61.table(T61.primeape((T61.F,), damage=60, confusion=True), **extra), key)


def flee(state):
    return Retreat(0, (state.players[0].active.energy[0],), state.players[0].bench[0].card)


class ScramNotOnPowerReturnTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 63, "0.354.0", "PC-SCRAM-NOT-ON-POWER-RETURN", (SC2,)
    DOC, SHEET, CARDS = "play-convention-tr63-v0.354", "play-stop-decision-sheet-v0.349.md", (H.BROCKS_PRIMEAPE,)

    def stops(self):
        def heads(key):
            return H.with_coin_results(confused(key), HD)
        return [("retreat", heads, flee(confused(tr(63))), SC2)]

    def scrams(self, state):
        return [e for e in state.log if e["kind"] == "scram"]

    def test_strict_and_previous_sets_still_halt(self):
        for key in (C.DEFAULT_SET, tr(62)):
            for state in (asleep(key), under(T144.reported(), key)):
                done = apply_command(state, EndTurn(0))
                self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, SC2))

    def test_waking_up(self):
        done = apply_command(asleep(tr(63)), EndTurn(0))
        primeape = done.players[0].active
        self.assertEqual((done.phase, done.current_player, primeape.damage, primeape.conditions.asleep, self.scrams(done)), (Phase.MAIN, 1, 60, False, []))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "pokemon_id", "amount")], [0, primeape.pokemon_id, 60])
        self.audited(done)
        # 残りHPが変わらないあいだは、次の操作でも、はたらかない（記録も増えない）
        after = apply_command(apply_command(done, EndTurn(1)), EndTurn(0))
        self.assertEqual((self.scrams(after), len(records(after, self.CONV))), ([], 1))
        self.audited(after)

    def test_still_asleep_has_no_record(self):
        done = apply_command(asleep(tr(63), TL), EndTurn(0))
        self.assertEqual((records(done, self.CONV), done.players[0].active.conditions.asleep), ([], True))
        self.audited(done)

    def test_works_when_it_becomes_ten_again(self):
        """回復してから、もう一度残りHPが「10」になれば、はたらく。"""
        state = apply_command(apply_command(asleep(tr(63), hand=(H.POTION,)), EndTurn(0)), EndTurn(1))
        used = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.POTION)[0]))
        while used.decision is not None:
            d = used.decision
            used = apply_command(used, ResolveDecision(d.player, d.id, (used.players[0].active.pokemon_id,) if used.players[0].active.pokemon_id in d.options else d.options[-1:]))
        healed = used.players[0].active.damage
        self.assertLess(healed, 60)
        self.assertEqual(healed, 40)
        done = apply_command(apply_command(used, EndTurn(0)), UseAttack(1, 0))  # エビワラーの「ジャブ」20
        self.assertEqual(len(self.scrams(done)), 1)
        self.audited(done)

    def test_knocked_out_as_usual(self):
        state = apply_command(asleep(tr(63)), EndTurn(0))
        done = apply_command(state, UseAttack(1, 0))
        self.assertEqual([e["kind"] for e in done.log if e["kind"] in ("scram", "knock_out")], ["knock_out"])
        self.audited(done)

    def test_retreat_and_switch(self):
        for side in (HD, TL):
            state = H.with_coin_results(confused(tr(63)), side)
            done = apply_command(state, flee(state))
            self.assertEqual((len(records(done, self.CONV)), self.scrams(done), done.phase), (1 if side is HD else 0, [], Phase.MAIN))
            self.audited(done)
        state = confused(tr(63), hand=(H.SWITCH,))
        done = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.SWITCH)[0]))
        while done.decision is not None:
            done = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options[:1]))
        self.assertEqual((len(records(done, self.CONV)), self.scrams(done)), (1, []))
        self.audited(done)

    def test_gas_leaves_by_poison(self):
        """かがくへんかガスのベトベトンが、ポケモンチェックの「どく」できぜつする。"""
        done = apply_command(under(T144.reported(), tr(63)), EndTurn(0))
        self.assertEqual([e["kind"] for e in done.log if e["kind"] in ("scram", "knock_out")], ["knock_out"])
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_becoming_ten_with_the_power_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(under(T61.table(T61.primeape(damage=50, poison=10)), tr(n)), EndTurn(0)).log] for n in (62, 63)]
        self.assertEqual(*logs)
        self.assertIn("scram", [e["kind"] for e in logs[1]])

    def test_audit_detects_tampering(self):
        used = apply_command(asleep(tr(63)), EndTurn(0))
        at = lambda log: position(log, convention=self.CONV)
        pid = used.players[0].active.pokemon_id
        extra = lambda log, **fields: {"kind": "scram", "turn": log[at(log)]["turn"], "player": 0, "pokemon_id": pid, **fields}
        self.assertEqual(s2a_problems(used), [])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=2)), ("other_amount", lambda log: log[at(log)].update(amount=55)),
                              ("scram_after", lambda log: log.insert(at(log) + 1, extra(log))), ("scram_before", lambda log: log.insert(at(log), extra(log))),
                              ("other_damage", lambda log: log.insert(at(log), extra(log, kind="poison_damage", total_damage=50)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(used, change)))


if __name__ == "__main__":
    unittest.main()
