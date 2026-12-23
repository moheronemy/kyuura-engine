"""v0.406（docs/play-convention-tr105-v0.406.md）: ［へんしん］のメタモンは、「○」エネルギーの数ぶんコインを投げるワザでも、どの色のエネルギーも数える（TE1）プレイ用の続行規約
PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1（開発用の集合 CS-KYUURA-PLAY-TR105@1。v0.393 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, Retreat, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr28_v0_275 as T28
from tests import test_play_convention_tr51_v0_330 as T51
from tests import test_play_convention_tr97_v0_393 as T97
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TE1, P, W, HD, TL = T28.TE1, H.PSYCHIC, H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS
OMANYTE, OMASTAR, TENTACRUEL = "neo2-032", "neo2-035", "SI-016"  # オムスター（1: とげとげMAX）・ドククラゲ（0: しょくしゅをつかう）
OPPONENTS = {"spikes": ({"card": OMASTAR, "evolved_from": [H.MYSTERIOUS_FOSSIL, OMANYTE]}, 1), "tentacles": ({"card": TENTACRUEL, "evolved_from": "PMCG3-011"}, 0)}


def board(name, key, energy=(P,) * 4, sides=(HD, TL, HD, TL, TL, TL)):
    state = H.build_test_state([{"active": {"card": H.DITTO, "energy": list(energy)}, "bench": [H.RATTATA], "deck": [H.RATTATA] * 12}, {"active": dict(OPPONENTS[name][0]), "bench": [H.CHANSEY]}],
                               turn_number=7)
    return under(H.with_coin_results(state, *sides), key)


def coins(state):
    return sum(e["kind"] == "coin_flip" and e["source"] == "attack" for e in state.log)


class CoinsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 105, "0.406.0", "PC-TRANSFORM-ENERGY-ANY-COLOR-COINS", (TE1,), T97.DiscardsTest.CONV
    PATHS = (*T97.DiscardsTest.PATHS, "own_energy_coins")
    DOC, SHEET, CARDS = "play-convention-tr105-v0.406", "play-stop-decision-sheet-v0.401.md", (OMASTAR, TENTACRUEL, H.DITTO)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, index), TE1) for name, (_, index) in OPPONENTS.items()]

    def test_counts_every_energy(self):
        for name, (spec, index) in OPPONENTS.items():
            with self.subTest(name=name):
                done = apply_command(board(name, tr(105)), UseAttack(0, index))
                self.assertEqual(coins(done), 4)
                (record,) = records(done, self.CONV)
                self.assertEqual((record["source"], record["element"], record["energy_type"], record["target_owner"]), (f"{spec['card']}#{index}", "own_energy_coins", "water", 0))
                if name == "spikes":
                    self.assertEqual(T97.dealt(done), [60])  # 20 + 2 × 20
                else:
                    self.assertEqual(sum(len(e["cards"]) for e in done.log if e["kind"] == "draw" and e["player"] == 0), 4)  # 「おもて」2 × 2 枚
                self.audited(done)

    def test_only_the_color_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(board("spikes", tr(n), (W,) * 3), UseAttack(0, 1)).log] for n in (104, 105)]
        self.assertEqual(*logs)
        self.assertNotIn("convention_applied", [e["kind"] for e in logs[1]])

    def test_special_energy_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board("spikes", tr(105), (P, P, P, H.DOUBLE_COLORLESS_ENERGY)), UseAttack(0, 1))
        self.assertEqual(caught.exception.code, TE1)

    def test_earlier_sites_are_the_same(self):
        name = lambda log: [{k: v for k, v in e.items() if k != "convention"} for e in log]
        for make in (*(lambda n, scene=scene: T28.played(scene, tr(n))[1] for scene in T28.SCENES), lambda n: apply_command(T51.board(tr(n)), UseAttack(0, 0)),
                     lambda n: apply_command(T97.board("scorching", tr(n)), UseAttack(0, 0)), lambda n: apply_command(T97.board("inferno", tr(n)), UseAttack(0, 0))):
            done = [make(n) for n in (104, 105)]
            self.assertEqual(name(done[0].log), name(done[1].log))
            self.assertTrue(records(done[1], self.CONV))

    def test_from_the_start(self):
        """正式な対戦開始からの局: メタモンがオムスターの姿で「とげとげMAX」を使う。"""
        g = Game((deck({H.DITTO: 4, P: 30}), deck({H.MYSTERIOUS_FOSSIL: 4, H.CHANSEY: 4, OMANYTE: 4, OMASTAR: 4})), ((H.DITTO, P), (H.MYSTERIOUS_FOSSIL, H.CHANSEY, OMANYTE, OMASTAR)),
                 conventions="CS-KYUURA-PLAY-TR105@1")
        g.place(0, H.DITTO).place(1, H.CHANSEY).start().attach(0, P).end().trainer(1, H.MYSTERIOUS_FOSSIL).attach(1).end().attach(0, P).end()
        fossil = g.state.players[1].bench[0].pokemon_id
        g.do(EvolvePokemon(1, g.uid(1, OMANYTE), fossil)).end().attach(0, P).end()
        g.do(EvolvePokemon(1, g.uid(1, OMASTAR), fossil)).do(Retreat(1, tuple(g.active(1).energy), g.state.players[1].bench[0].card)).end().attach(0, P)
        g.state = H.with_coin_results(g.state, HD, TL, HD, TL)
        done = g.do(UseAttack(0, 1)).end().state
        self.assertEqual((coins(done), T97.dealt(done), len(records(done, self.CONV))), (4, [60], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = apply_command(board("spikes", tr(105)), UseAttack(0, 1))
        at = lambda log: position(log, convention=self.CONV)
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{OMASTAR}#0")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="metal")), ("other_element", lambda log: log[at(log)].update(element="coins")),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
