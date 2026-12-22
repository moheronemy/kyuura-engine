"""v0.326（docs/play-convention-tr48-v0.326.md）: 相手のワザの途中で残りHPが「10」になったら、［ずらかる］はその時点ではたらく（SC1）プレイ用の続行規約
PC-SCRAM-AT-REMAINING-HP@1（開発用の集合 CS-KYUURA-PLAY-TR48@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

SC1 = "UNRESOLVED_SCRAM_TIMING"
VENONAT, CATERPIE, PIDGEY = "PMCG2-004", "ES1-002", "PMCG1-059"  # コンパン（0: しびれごな、1: きゅうけつ）・キャタピー（1: からまるいと）・ポッポ（0: かぜおこし）
G = H.GRASS


def board(key, card=VENONAT, damage=50, *, own_damage=20, bench=(H.RATTATA,), **extra):
    """相手の対戦ポケモンは、残りHP ``70 - damage`` のタケシのオコリザル（［ずらかる］）。``card`` はどれも 10 ダメージのワザを使う。"""
    state = T61.table(T61.mon(card, (G, G, G), damage=own_damage), opponent_active=T61.primeape(damage=damage, **extra), opponent_bench=bench)
    return under(H.with_coin_results(state, *[CoinSide.HEADS] * 4), key)


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


class ScramTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 48, "0.326.0", "PC-SCRAM-AT-REMAINING-HP", (SC1 + "#command",)
    DOC = "play-convention-tr48-v0.326"
    CARDS = (T61.BROCKS_PRIMEAPE, VENONAT, CATERPIE)

    def stops(self):
        return [("stun", board, UseAttack(0, 0), SC1), ("drain", board, UseAttack(0, 1), SC1),
                ("string", lambda key: board(key, CATERPIE), UseAttack(0, 1), SC1), ("gust", lambda key: board(key, PIDGEY), UseAttack(0, 0), SC1)]

    def finish(self, state):
        while state.decision is not None:
            d = state.decision
            state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
        return state

    def test_effects_on_the_pokemon_that_left_are_not_done(self):
        """「しびれごな」・「からまるいと」はコインも投げない。「かぜおこし」の入れ替えもしない。相手が、かわりのポケモンを出す。"""
        for label, card, index in (("stun", VENONAT, 0), ("string", CATERPIE, 1), ("gust", PIDGEY, 0)):
            with self.subTest(label=label):
                state = board(tr(48), card)
                after = apply_command(state, UseAttack(0, index))
                got = kinds(state, after)
                i = got.index("convention_applied")
                self.assertEqual(got[i - 1:i + 4], ["damage", "convention_applied", "scram", "return_in_play_to_deck", "shuffle"])
                for kind in ("coin_flip", "special_condition", "persistent_effect_added", "forced_switch", "knock_out"):
                    self.assertNotIn(kind, got)
                self.assertEqual((after.decision.kind, after.decision.player), ("promote_active", 1))
                self.assertEqual(len(after.players[0].prizes), len(state.players[0].prizes))  # きぜつではない
                self.audited(after)
                done = self.finish(after)
                self.assertEqual(done.cards[done.players[1].active.card].card_id, H.RATTATA)
                self.audited(done)

    def test_effects_on_the_user_are_done(self):
        """「きゅうけつ」の回復（与えた 10 のぶん）は行う。"""
        state = board(tr(48))
        done = self.finish(apply_command(state, UseAttack(0, 1)))
        self.assertEqual(done.find_pokemon(state.players[0].active.pokemon_id)[1].damage, 10)
        self.assertIn("drain_heal", kinds(state, done))
        self.audited(done)

    def test_without_a_bench_the_game_ends(self):
        done = apply_command(board(tr(48), bench=()), UseAttack(0, 0))
        self.assertIsNotNone(done.result)
        self.assertEqual(done.result.winner, 0)

    def test_unchanged_cases(self):
        """残りHPが「10」にならない・力がはたらかない・ワザの残りの処理がない場面は、記録なしで、1 つ前の集合と同じログ。"""
        for label, build in (("not_ten", lambda key: board(key, damage=40)), ("more_left", lambda key: board(key, damage=30)), ("confused", lambda key: board(key, confusion=True))):
            with self.subTest(label=label):
                logs = [[dict(e) for e in apply_command(build(tr(n)), UseAttack(0, 0)).log] for n in (47, 48)]
                self.assertEqual(*logs)
                self.assertFalse([e for e in logs[1] if e["kind"] == "convention_applied"])

    def test_passing_ten_still_stops(self):
        """1 つのワザで「10」を通りすぎる場面は、この集合でも止まる。ポケモンチェックの事例は、この規約に入っていない。"""
        machamp = T61.mon(T61.MACHAMP, (), evolved_from=[T61.MACHOP, T61.MACHOKE])
        state = under(T61.table(T61.primeape(damage=40), opponent_active=machamp), tr(48))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 0))
        self.assertEqual(caught.exception.code, SC1)
        self.assertIsNone(C.continuation_for(state, SC1, "pokemon-check"))

    def test_audit_detects_tampering(self):
        done = self.finish(apply_command(board(tr(48)), UseAttack(0, 0)))
        at = lambda log: position(log, convention=self.CONV)
        pid = records(done, self.CONV)[0]["pokemon_id"]
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=pid + 1)),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack"))), ("no_scram", lambda log: log.pop(position(log, kind="scram"))),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("effect_after", lambda log: log.insert(at(log) + 2, {"kind": "special_condition", "turn": log[at(log)]["turn"], "player": 1, "pokemon_id": pid, "condition": "paralysis"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
