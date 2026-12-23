"""v0.427（docs/play-convention-tr118-v0.427.md）: ベイビィポケモンのルールのコインを先に投げ、「うら」なら、こんらんなどのコインは投げない（BQ1）プレイ用の続行規約
PC-BABY-RULE-COIN-FIRST@1（開発用の集合 CS-KYUURA-PLAY-TR118@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_sand_attack_retreat_lock_v0_36 as T36
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

BQ1, HD, TL, W = "UNRESOLVED_BABY_RULE_COIN_ORDER", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
PICHU, PSYDUCK = "neo1-042", "PMCG6-036"


def confused(key, *sides, confusion=True):
    """こんらんのコラッタが、相手のピチューにワザを使えるところ。コインはルール・こんらんの順。"""
    state = H.build_test_state([{"active": {"card": H.RATTATA, "energy": [W], **({"confusion": True} if confusion else {})}, "bench": [H.CHANSEY]}, {"active": PICHU, "bench": [H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (TL,))), key)


def smoke(key, *sides, confusion=False):
    """前の番に「えんまく」を受けたエビワラー（プレイヤー 1）が、相手のピチューにワザを使えるところ。コインはルール・「えんまく」（・こんらん）の順。"""
    _, state = T36.given((H.HORSEA, 0), T36.mon(H.HITMONCHAN, (H.FIGHTING, H.FIGHTING), confusion=confusion), bench=(PICHU,))
    p = state.players[0]
    p.active, p.bench[0] = p.bench[0], p.active
    return under(H.with_coin_results(state, *(sides or (TL,))), key)


def coins(state):
    return [(e["source"], e["result"]) for e in state.log if e["kind"] == "coin_flip" and e["source"] in ("baby_rule", "attack_check", "confusion")]


class BabyCoinFirstTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 118, "0.427.0", "PC-BABY-RULE-COIN-FIRST", (BQ1,)
    DOC, SHEET, CARDS = "play-convention-tr118-v0.427", "play-stop-decision-sheet-v0.426.md", (PICHU,)

    def stops(self):
        return [("confused", confused, UseAttack(0, 0), BQ1), ("smoke", smoke, UseAttack(1, 0), BQ1)]

    def test_confused(self):
        """「うら」なら失敗してこんらんのコインはない。「おもて」ならこんらんのコイン。"""
        for sides, seen, damages in (((TL,), [("baby_rule", "tails")], (0, 0)), ((HD, TL), [("baby_rule", "heads"), ("confusion", "tails")], (20, 0)),
                                     ((HD, HD), [("baby_rule", "heads"), ("confusion", "heads")], (0, 20))):
            with self.subTest(sides=sides):
                state = confused(tr(118), *sides)
                done = apply_command(state, UseAttack(0, 0))
                self.assertEqual((coins(done), tuple(p.active.damage for p in done.players), done.current_player), (seen, damages, 1))
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "target")], [0, f"{H.RATTATA}#0", state.players[0].active.pokemon_id, state.players[1].active.pokemon_id])
                self.audited(done)

    def test_smokescreen(self):
        for confusion, sides, seen in ((False, (TL,), ["baby_rule"]), (False, (HD, TL), ["baby_rule", "attack_check"]), (False, (HD, HD), ["baby_rule", "attack_check"]),
                                       (True, (HD, TL), ["baby_rule", "attack_check"]), (True, (HD, HD, TL), ["baby_rule", "attack_check", "confusion"])):
            with self.subTest(confusion=confusion, sides=sides):
                done = apply_command(smoke(tr(118), *sides, confusion=confusion), UseAttack(1, 0))
                self.assertEqual([c[0] for c in coins(done)], seen)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual(s2a_problems(done), [])

    def test_rebellion_still_stops(self):
        state = H.build_test_state([{"active": {"card": H.MISTYS_GYARADOS, "evolved_from": H.MISTYS_MAGIKARP, "energy": [W] * 4}, "bench": [H.CHANSEY]}, {"active": PICHU, "bench": [H.CHANSEY]}], turn_number=7)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(under(state, tr(118)), UseAttack(0, 0))
        self.assertEqual(caught.exception.code, BQ1)

    def test_plain_is_unchanged(self):
        for sides in ((TL,), (HD,)):
            self.assertEqual(*[[dict(e) for e in apply_command(confused(tr(n), *sides, confusion=False), UseAttack(0, 0)).log] for n in (117, 118)])

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: ナツメのコダックが、ピチューの前で「こまったねんりき」の「うら」でこんらんし、次の自分の番にまたワザを使う（対戦で止まった場面と同じ組）。"""
        P = H.PSYCHIC
        for sides in ((TL,), (HD, TL), (HD, HD, HD)):
            with self.subTest(sides=sides):
                g = Game((deck({PSYDUCK: 4, P: 12}), deck({PICHU: 4, H.CHANSEY: 4})), ((PSYDUCK, P, P), (PICHU, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR118@1")
                g.place(0, PSYDUCK).place(1, PICHU, (H.CHANSEY,)).start().attach(0, P).end(2).attach(0, P)
                g.state = H.with_coin_results(g.state, HD, TL)
                g.do(UseAttack(0, 1)).end()
                self.assertTrue(g.active(0).conditions.confused)
                g.state = H.with_coin_results(g.state, *sides)
                done = g.do(UseAttack(0, 1)).answer_all().end().state
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        for sides in ((TL,), (HD, TL)):
            done = apply_command(confused(tr(118), *sides), UseAttack(0, 0))
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("attack", lambda log: log[at(log)].update(source=f"{H.RATTATA}#1")), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                                  ("baby", lambda log: log[at(log)].update(target=99)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("no_coin", lambda log: log.pop(position(log, kind="coin_flip", source="baby_rule"))),
                                  ("other_side", lambda log: log[position(log, kind="baby_rule_coin")].update(heads=sides[0] is TL))):
                with self.subTest(sides=sides, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
