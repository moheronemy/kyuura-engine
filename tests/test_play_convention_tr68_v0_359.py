"""v0.359（docs/play-convention-tr68-v0.359.md）: ［だつりょくえき］は、ダメージを与えたポケモンの残りHPがなくなっていても、説明どおり処理する（DR8）プレイ用の続行規約
PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE@1（開発用の集合 CS-KYUURA-PLAY-TR68@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J9 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr29_v0_276 as T29
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

DR8, HD, TL = T29.DR8, CoinSide.HEADS, CoinSide.TAILS
KANGASKHAN, KAKUNA, WEEDLE = "PMCG2-046", "neo2-007", "neo2-002"  # ガルーラ（1: れんぞくパンチ）・コクーン（0: どくをだす）


def returned(key, side=HD, energy=(H.FIRE, H.WATER), damage=60):
    """キョウのベトベトンの「ヘドロのうず」（40）で、受けたダメージを返す R団のファイヤーの残りHPがなくなり、返すダメージをベトベトンが受ける。"""
    return T29.board(key, coin=side, holder={"card": H.ROCKETS_MOLTRES, "retaliation": 5, "damage": damage, "energy": list(energy)})


def punched(key, *sides):
    """「どくをだす」を使ったコクーン（HP70）に、ガルーラが「れんぞくパンチ」（おもて 4 枚で 80）。控えのベトベトンが 10 ダメージを受ける。"""
    state = H.build_test_state([{"active": {"card": KANGASKHAN, "energy": [H.GRASS] * 4}, "bench": [{"card": H.KOGAS_MUK, "evolved_from": H.KOGAS_GRIMER}]},
                                {"active": {"card": KAKUNA, "evolved_from": WEEDLE, "energy": [H.GRASS, H.GRASS]}, "bench": [H.CHANSEY]}], current_player=1, turn_number=6)
    return under(H.with_coin_results(apply_command(state, UseAttack(1, 0)), *(sides or (HD,) * 5)), key)


class DrainKnockedOutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 68, "0.359.0", "PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE", (DR8,)
    DOC, SHEET, CARDS = "play-convention-tr68-v0.359", "play-stop-decision-sheet-v0.349.md", (H.KOGAS_MUK, KANGASKHAN, KAKUNA)

    def stops(self):
        return [("returned", returned, T29.USE, DR8), ("punched", punched, UseAttack(0, 1), DR8)]

    def check(self, state, command, heads, owner):
        """コイン →「おもて」なら 1 枚選ぶ → きぜつ。"""
        done = apply_command(state, command)
        (record,) = records(done, self.CONV)
        self.assertEqual(record["player"], owner)
        self.audited(done)
        if heads:
            self.assertEqual((done.decision.kind, done.decision.player), ("energy_drain_discard", owner))
            card = done.decision.options[-1]
            done = apply_command(done, ResolveDecision(owner, done.decision.id, (card,)))
            self.assertEqual([e["card"] for e in done.log if e["kind"] == "energy_drain_discard"], [card])
            self.assertIn(card, done.players[1 - owner].discard)
            self.audited(done)
        else:
            self.assertNotIn("energy_drain_discard", [e["kind"] for e in done.log])
        self.assertIn(1 - owner, [e["player"] for e in done.log if e["kind"] == "knock_out"])
        return done

    def test_returned_damage(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                self.check(returned(tr(68), side), T29.USE, side is HD, 1)

    def test_secreted_poison_hits_the_bench(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                self.check(punched(tr(68), HD, HD, HD, HD, side), UseAttack(0, 1), side is HD, 0)

    def test_without_energy_uses_both_conventions(self):
        done = apply_command(returned(tr(68), energy=()), T29.USE)
        self.assertEqual((len(records(done, self.CONV)), len(records(done, T29.CONV_ID))), (1, 1))
        self.assertNotIn("energy_drain_discard", [e["kind"] for e in done.log])
        self.audited(done)

    def test_remaining_hp_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(returned(tr(n), damage=0), T29.USE).log] for n in (67, 68)]
        self.assertEqual(*logs)
        done = apply_command(punched(tr(68), HD, HD, TL, TL, TL), UseAttack(0, 1))  # 40 ダメージ: きぜつしないので、記録はない
        self.assertEqual((records(done, self.CONV), [e["kind"] for e in done.log if e["kind"] == "energy_drain_check"]), ([], ["energy_drain_check"]))

    def test_audit_detects_tampering(self):
        done = self.check(returned(tr(68), TL), T29.USE, False, 1)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_target", lambda log: log[at(log)].update(target=99)), ("no_coin", lambda log: log.pop(at(log) + 1)),
                              ("other_result", lambda log: log[at(log) + 2].update(result="heads")),
                              ("discarded", lambda log: log.insert(at(log) + 3, {"kind": "energy_drain_discard", "turn": log[at(log)]["turn"], "player": 1}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
