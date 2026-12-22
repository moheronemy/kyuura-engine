"""v0.378（docs/play-convention-tr84-v0.378.md）: ワザを使うときのコインを、［XXXXX］のコインより先に投げる（XP1）プレイ用の続行規約 PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS@1
（開発用の集合 CS-KYUURA-PLAY-TR84@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

XP1, HD, TL, P = "UNRESOLVED_GROUP_POWER_COIN_ORDER", H.CoinSide.HEADS, H.CoinSide.TAILS, H.PSYCHIC
UNOWN_X, PICHU = "neo4-065", "neo1-042"


def board(key, *, confused=False, smoked=False, opponent=H.ONIX, turn=7):
    """プレイヤー 0 の番。バトル場のアンノーンX が「めざめるパワー」を使う。控えのアンノーンX（場の番号 2）が［XXXXX］を持つ。"""
    active = {"card": UNOWN_X, "energy": [P], **({"confusion": True} if confused else {})}
    foe = {"card": H.HORSEA, "energy": [H.WATER]} if smoked else opponent
    state = H.build_test_state([{"active": active, "bench": [UNOWN_X]}, {"active": foe, "bench": [H.RATTATA]}], current_player=1 if smoked else 0, turn_number=turn - smoked)
    if smoked:
        state = apply_command(state, UseAttack(1, 0))
    return under(state, key)


def use(state, *coins, power=True):
    holder = state.players[0].bench[0].pokemon_id
    return apply_command(H.with_coin_results(state.clone(), *coins), UseAttack(0, 0, with_power=holder if power else None))


def flips(before, after):
    return [(e["source"], e["result"]) for e in after.log[len(before.log):] if e["kind"] == "coin_flip" and e["source"] != "pokemon_check"]


class CoinOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 84, "0.378.0", "PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS", (XP1,)
    DOC, SHEET, CARDS = "play-convention-tr84-v0.378", "play-stop-decision-sheet-v0.370.md", (UNOWN_X,)
    BOARDS = (("confusion", {"confused": True}), ("attack_check", {"smoked": True}), ("baby_rule", {"opponent": PICHU}))

    def stops(self):
        return [(label, lambda key, options=options: board(key, **options), UseAttack(0, 0, with_power=2), XP1) for label, options in self.BOARDS]

    def test_heads_then_the_power_coins(self):
        """先のコインが「おもて」なら、そのあとに［XXXXX］のコインを「うら」が出るまで投げ、ダメージに追加する。"""
        for label, options in self.BOARDS:
            with self.subTest(label=label):
                state = board(tr(84), **options)
                done = use(state, HD, HD, TL)
                self.assertEqual(flips(state, done), [(label, "heads"), ("power", "heads"), ("power", "tails")])
                found = records(done, self.CONV)
                self.assertEqual([(e["player"], e["source"], e["pokemon_id"], tuple(e["pokemon_ids"])) for e in found], [(0, f"{UNOWN_X}#0", state.players[0].active.pokemon_id, (2,))])
                self.audited(done)

    def test_tails_and_no_power_coins(self):
        """先のコインが「うら」なら、ワザは失敗し、［XXXXX］のコインは投げない。"""
        for label, options in self.BOARDS:
            with self.subTest(label=label):
                state = board(tr(84), **options)
                done = use(state, TL)
                self.assertEqual(flips(state, done), [(label, "tails")])
                new = [e["kind"] for e in done.log[len(state.log):]]
                self.assertNotIn("damage", new)
                self.assertNotIn("group_attack_power_coins", new)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.audited(done)

    def test_other_boards_are_unchanged(self):
        """ワザを使うときのコインがない・［XXXXX］を使わないなら、記録はなく、1 つ前の集合と同じログ。"""
        for options, power in (({}, True), ({"confused": True}, False), ({"smoked": True}, False)):
            with self.subTest(options=options, power=power):
                results = [use(board(tr(n), **options), HD, TL, power=power) for n in (83, 84)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                self.assertEqual(records(results[1], self.CONV), [])

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 「えんまく」を受けたアンノーンX が、控えのアンノーンX の［XXXXX］といっしょにワザを使う。"""
        for coins in ((HD, HD, TL), (TL,)):
            with self.subTest(coins=coins):
                g = Game((deck({UNOWN_X: 4, P: 12}), deck({H.HORSEA: 4, H.RATTATA: 4, H.WATER: 8})), ((UNOWN_X, UNOWN_X, P), (H.HORSEA, H.RATTATA, H.WATER)), conventions="CS-KYUURA-PLAY-TR84@1")
                g.place(0, UNOWN_X, (UNOWN_X,)).place(1, H.HORSEA, (H.RATTATA,)).start().attach(0, P).end().attach(1).do(UseAttack(1, 0))
                g.state = use(g.state, *coins)
                self.assertEqual(len(records(g.state, self.CONV)), 1)
                self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = use(board(tr(84), confused=True), HD, HD, TL)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)

        def coins_first(log):
            coins = log.pop(position(log, kind="group_attack_power_coins"))
            log.insert(at(log) + 1, coins)

        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_holder", lambda log: log[at(log)].update(pokemon_ids=(9,))),
                              ("no_holder", lambda log: log[at(log)].update(pokemon_ids=())), ("other_attacker", lambda log: log[at(log)].update(pokemon_id=9)),
                              ("no_first_coin", lambda log: log.pop(position(log, kind="coin_flip", source="confusion"))), ("power_coins_first", coins_first)):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
