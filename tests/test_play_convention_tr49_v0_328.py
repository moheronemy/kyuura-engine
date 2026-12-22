"""v0.328（docs/play-convention-tr49-v0.328.md）: ダメージを受けないポケモンを選んだときも、そのダメージを決めるコインは説明どおり投げる（v0.4b）プレイ用の続行規約
PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR49@1。v0.269 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr22_v0_269 as T22
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

CODE = "UNRESOLVED_PREVENTED_COIN_DAMAGE"
GEODUDE, ARTICUNO = "GD1-007", H.ARTICUNO_ES2  # タケシのイシツブテ（1: ロングショット。選んだ控えに、「おもて」なら 30）・フリーザー（［オーロラヴェール］: 控えはワザのダメージを受けない）
HD, TL = CoinSide.HEADS, CoinSide.TAILS


def board(key, side=HD, active=ARTICUNO, **extra):
    state = T61.table(T61.mon(GEODUDE, (H.FIGHTING,) * 3), opponent_active=T61.mon(active, **extra), opponent_bench=(H.RATTATA, H.CHANSEY))
    return under(H.with_coin_results(state, side), key)


def shoot(state, pick=0):
    asked = apply_command(state, UseAttack(0, 1))
    return asked, apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[pick:pick + 1]))


class ChosenTargetCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 49, "0.328.0", "PC-NULLIFIED-DAMAGE-COIN-FLIPPED", (CODE,), "PC-PREVENTED-COIN-DAMAGE-FLIPPED"
    PATHS, DOC = ("chosen_target",), "play-convention-tr49-v0.328"
    CARDS = (GEODUDE, ARTICUNO)

    def stops(self):
        return [("long_shot", board, UseAttack(0, 1), CODE)]

    def test_the_coin_is_flipped_and_not_used(self):
        for side in (HD, TL):
            for pick in (0, 1):
                with self.subTest(side=side, pick=pick):
                    state = board(tr(49), side)
                    asked, done = shoot(state, pick)
                    self.assertEqual(asked.decision.options, tuple(p.pokemon_id for p in state.players[1].bench))
                    self.assertFalse(asked.decision.context_value("unresolved_choices", ()))
                    self.assertEqual(records(asked, self.CONV), [])  # 記録は、選んだあと・コインの前
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, f"{GEODUDE}#1", (asked.decision.options[pick],)))
                    log = done.log[len(asked.log):]
                    i = next(i for i, e in enumerate(log) if e["kind"] == "convention_applied")
                    self.assertEqual((log[i + 1]["kind"], log[i + 1]["result"]), ("coin_flip", side.value))
                    self.assertEqual([p.damage for p in done.players[1].in_play()], [0, 0, 0])
                    self.audited(asked)
                    self.audited(done)

    def test_the_same_random_sequence_as_an_unprotected_bench(self):
        """コインを投げるので、控えが守られていないときと、そのあとの乱数は同じ。"""
        _, protected = shoot(board(tr(49)))
        _, plain = shoot(board(tr(49), active=ARTICUNO, confusion=True))  # こんらんで［オーロラヴェール］が消えている
        self.assertEqual(protected.rng.getstate(), plain.rng.getstate())
        self.assertEqual((protected.players[1].bench[0].damage, records(plain, self.CONV)), (0, []))

    def test_unprotected_bench_is_unchanged(self):
        logs = [[dict(e) for e in shoot(board(tr(n), active=H.CHANSEY))[1].log] for n in (48, 49)]
        self.assertEqual(*logs)

    def test_earlier_sites_are_the_same(self):
        """v0.269 の箇所は、規約の名前のほかは 1 つ前の集合と同じログ。"""
        for scene in T22.SCENES:
            with self.subTest(scene=scene):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T22.use(scene, T22.board(scene, tr(n))).log] for n in (48, 49)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_detects_tampering(self):
        _, done = shoot(board(tr(49)))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{GEODUDE}#0")),
                              ("no_pokemon", lambda log: log[at(log)].update(pokemon_ids=())), ("no_coin", lambda log: log.pop(at(log) + 1)),
                              ("damaged", lambda log: log.insert(at(log) + 2, {"kind": "damage", "turn": log[at(log)]["turn"], "player": 1, "amount": 30, "effect": f"{GEODUDE}#1",
                                                                               "pokemon_id": log[at(log)]["pokemon_ids"][0]}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
