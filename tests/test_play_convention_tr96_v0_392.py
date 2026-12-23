"""v0.392（docs/play-convention-tr96-v0.392.md）: 「どく」のポケモンが、ダメージの違う「どく」を受けたら、新しく受けた「どく」に置きかわる（TP3）プレイ用の続行規約
PC-NEW-POISON-REPLACES@1（開発用の集合 CS-KYUURA-PLAY-TR96@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import Poison
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TP3, HD, TL, G, W = "UNRESOLVED_SPECIAL_POISON_OVERWRITE", H.CoinSide.HEADS, H.CoinSide.TAILS, H.GRASS, H.WATER
KAKUNA, K_WEEDLE, NIDOKING, SHUCKLE = "PMCG6-011", "PMCG6-001", "PMCG1-013", "neo3-040"
# 場面 → (使うポケモン, ワザの位置, コインの枚数, 新しいどく)
CASES = {"poison_fluid": ({"card": KAKUNA, "evolved_from": K_WEEDLE, "energy": [G]}, 0, 1, Poison(damage=20)),  # どくどくえき
         "toxic": ({"card": NIDOKING, "evolved_from": ["PMCG1-005", "PMCG1-010"], "energy": [G, G, G]}, 1, 0, Poison(damage=20)),  # どくどく
         "toxic_extract": ({"card": SHUCKLE, "energy": [G, G]}, 0, 1, Poison(damage=10, multiplier=2))}  # どくどくエキス（ダメージカウンターの数が 2 倍）


def board(name, key, *sides, poison=10):
    """相手は、受けるダメージ ``poison`` の「どく」状態（0 なら「どく」でない）のラッキー。"""
    opponent = {"card": H.CHANSEY, **({"poison": poison} if poison else {})}
    state = H.build_test_state([{"active": dict(CASES[name][0]), "bench": [H.RATTATA]}, {"active": opponent, "bench": [H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD,))), key)


class PoisonTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 96, "0.392.0", "PC-NEW-POISON-REPLACES", (TP3,)
    DOC, SHEET, CARDS = "play-convention-tr96-v0.392", "play-stop-decision-sheet-v0.389.md", (KAKUNA, NIDOKING)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, spec[1]), TP3) for name, spec in CASES.items()]

    def test_the_new_poison_replaces(self):
        for name, (_, index, coins, wanted) in CASES.items():
            with self.subTest(name=name):
                state = board(name, tr(96))
                done = apply_command(state, UseAttack(0, index))
                log = done.log[len(state.log):]
                self.assertEqual(done.players[1].active.conditions.poison, wanted)
                self.assertEqual([e["amount"] for e in log if e["kind"] == "poison_damage"], [20])
                self.assertEqual(sum(e["kind"] == "coin_flip" for e in log), coins)
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "target_owner", "pokemon_id", "amount")], [0, 1, done.players[1].active.pokemon_id, 20])
                self.audited(done)

    def test_tails_keeps_the_poison(self):
        done = apply_command(board("poison_fluid", tr(96), TL), UseAttack(0, 0))
        self.assertEqual((done.players[1].active.conditions.poison, records(done, self.CONV)), (Poison(damage=10), []))
        self.audited(done)

    def test_other_boards_are_unchanged(self):
        """「どく」でない・同じダメージの「どく」なら、記録はなく、1 つ前の集合と同じログ。"""
        for name, spec in CASES.items():
            for poison in (0, 20) if name != "toxic_extract" else (0,):  # 20 ダメージと、10 ダメージの 2 倍は、性質の違う「どく」
                logs = [[dict(e) for e in apply_command(board(name, tr(n), poison=poison), UseAttack(0, spec[1])).log] for n in (95, 96)]
                self.assertEqual(*logs)

    def test_normal_poison_still_replaces_the_special_one(self):
        """逆の向き（p.322）は今までどおり: ふつうの「どく」になる。規約の記録はない。"""
        state = H.build_test_state([{"active": {"card": K_WEEDLE, "energy": [G, G, G]}}, {"active": {"card": H.CHANSEY, "poison": 20}}], turn_number=7)
        done = apply_command(under(H.with_coin_results(state, HD), tr(96)), UseAttack(0, 1))
        self.assertEqual((done.players[1].active.conditions.poison, records(done, self.CONV)), (Poison(damage=10), []))

    def test_from_the_start(self):
        """はじめからの局: 「きけんなはり」の「どく」のあと、進化したコクーンの「どくどくえき」。"""
        g = Game((deck({K_WEEDLE: 4, KAKUNA: 4, G: 30}), deck({H.CHANSEY: 4})), ((K_WEEDLE, KAKUNA, G), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR96@1")
        g.place(0, K_WEEDLE).place(1, H.CHANSEY).start()
        for _ in range(3):
            g.attach(0, G).end(2)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(UseAttack(0, 1)).end().evolve(0, KAKUNA).do(UseAttack(0, 0))
        self.assertEqual(g.state.players[1].active.conditions.poison, Poison(damage=20))
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        at = position(g.state.log, convention=self.CONV)
        self.assertTrue(log_problems(rewritten(g.state, lambda log: log.pop(at))))

    def test_audit_detects_tampering(self):
        done = apply_command(board("poison_fluid", tr(96)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        at = position(done.log, convention=self.CONV)
        for label, change in (("other_player", {"player": 1}), ("other_amount", {"amount": 10}), ("other_pokemon", {"pokemon_id": 99}), ("other_attack", {"source": f"{K_WEEDLE}#0"})):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, lambda log: log[at].update(change))))
        self.assertTrue(s2a_problems(rewritten(done, lambda log: log.pop(at + 1))))


if __name__ == "__main__":
    unittest.main()
