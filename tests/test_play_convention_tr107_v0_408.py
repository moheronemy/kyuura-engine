"""v0.408（docs/play-convention-tr107-v0.408.md）: 相手の「ドライアップ」は、［へんしん］のメタモンについているどの色のエネルギーカードも「水」としてトラッシュさせる（TE1）プレイ用の続行規約
PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1（開発用の集合 CS-KYUURA-PLAY-TR107@1。v0.406 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr28_v0_275 as T28
from tests import test_play_convention_tr51_v0_330 as T51
from tests import test_play_convention_tr97_v0_393 as T97
from tests import test_play_convention_tr105_v0_406 as T105
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TE1, G, P, R, W, HD, TL = T28.TE1, H.GRASS, H.PSYCHIC, H.FIRE, H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS
MOLTRES = "QSG-055"  # ファイヤー（0: ドライアップ）


def board(key, energy=(G, P, G), sides=(HD, TL), bench=()):
    """プレイヤー 0 のファイヤーの前に、エネルギーカード ``energy`` のついたメタモン。"""
    state = H.build_test_state([{"active": {"card": MOLTRES, "energy": [R, R]}, "bench": [H.RATTATA]}, {"active": {"card": H.DITTO, "energy": list(energy)}, "bench": list(bench)}], turn_number=7)
    return under(H.with_coin_results(state, *sides), key)


def dry(state, target=None):
    """「ドライアップ」を使い、ポケモンを選ぶ決定があれば ``target``（なければメタモン）を選ぶ。"""
    state = apply_command(state, UseAttack(0, 0))
    while state.decision is not None and state.decision.kind != "discard_opponent_energy":
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (target if target in d.options else d.options[0],)))
    return state


def discarded(state):
    return [e["energy"] for e in state.log if e["kind"] == "discard_attached_energy"]


class OpponentDiscardTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 107, "0.408.0", "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD", (TE1,), T105.CoinsTest.CONV
    PATHS = (*T105.CoinsTest.PATHS, "opponent_discard_until_tails")
    DOC, SHEET, CARDS = "play-convention-tr107-v0.408", "play-stop-decision-sheet-v0.401.md", (MOLTRES, H.DITTO)

    def stops(self):
        return [("dry_up", board, UseAttack(0, 0), TE1)]

    def test_chooses_any_card(self):
        state = dry(board(tr(107)))
        energy = tuple(state.players[1].active.energy)
        self.assertEqual((state.decision.player, state.decision.options, state.decision.min_choices, state.decision.max_choices), (0, energy, 1, 1))
        self.audited(state)
        done = apply_command(state, ResolveDecision(0, state.decision.id, (energy[1],)))
        self.assertEqual((discarded(done), len(done.players[1].active.energy)), ([energy[1]], 2))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["source"], record["element"], record["energy_type"]), (0, 1, f"{MOLTRES}#0", "opponent_discard_until_tails", "water"))
        self.audited(done)

    def test_other_numbers_of_heads(self):
        for heads, count in ((0, 0), (3, 3), (5, 3)):
            with self.subTest(heads=heads):
                done = dry(board(tr(107), sides=(HD,) * heads + (TL,)))
                self.assertIsNone(done.decision)
                self.assertEqual((len(discarded(done)), len(records(done, self.CONV))), (count, 1))
                self.audited(done)

    def test_other_cases_are_unchanged(self):
        logs = [[dict(e) for e in dry(board(tr(n), energy=(W, W), sides=(HD, HD, TL))).log] for n in (106, 107)]
        self.assertEqual(*logs)
        logs = []
        for n in (106, 107):  # ベンチのメタモンは、カードのもとの色で見る
            state = H.build_test_state([{"active": {"card": MOLTRES, "energy": [R, R]}, "bench": [H.RATTATA]}, {"active": H.CHANSEY, "bench": [{"card": H.DITTO, "energy": [G, W]}]}], turn_number=7)
            state = under(H.with_coin_results(state, HD, TL), tr(n))
            ditto = state.players[1].bench[0]
            done = dry(state, ditto.pokemon_id)
            self.assertEqual(discarded(done), [ditto.energy[1]])
            logs.append([dict(e) for e in done.log])
        self.assertEqual(*logs)

    def test_special_energy_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(107), energy=(G, H.DOUBLE_COLORLESS_ENERGY)), UseAttack(0, 0))
        self.assertEqual(caught.exception.code, TE1)

    def test_probing_writes_no_record(self):
        """ほかのポケモンを選んだら、メタモンについての記録はない。"""
        state = apply_command(board(tr(107), bench=[{"card": H.RATTATA, "energy": [W]}]), UseAttack(0, 0))
        self.assertEqual(records(state, self.CONV), [])
        other = state.players[1].bench[0].pokemon_id
        done = apply_command(state, ResolveDecision(0, state.decision.id, (other,)))
        self.assertEqual((records(done, self.CONV), len(discarded(done))), ([], 1))

    def test_earlier_sites_are_the_same(self):
        name = lambda log: [{k: v for k, v in e.items() if k != "convention"} for e in log]
        for make in (*(lambda n, scene=scene: T28.played(scene, tr(n))[1] for scene in T28.SCENES), lambda n: apply_command(T51.board(tr(n)), UseAttack(0, 0)),
                     lambda n: apply_command(T97.board("scorching", tr(n)), UseAttack(0, 0)), lambda n: apply_command(T105.board("spikes", tr(n)), UseAttack(0, 1))):
            done = [make(n) for n in (106, 107)]
            self.assertEqual(name(done[0].log), name(done[1].log))
            self.assertTrue(records(done[1], self.CONV))

    def test_from_the_start(self):
        g = Game((deck({MOLTRES: 4, R: 20}), deck({H.DITTO: 4, G: 20})), ((MOLTRES, R, R), (H.DITTO, G, G)), conventions="CS-KYUURA-PLAY-TR107@1")
        g.place(0, MOLTRES).place(1, H.DITTO).start().attach(0, R).end().attach(1, G).end().attach(0, R).end().attach(1, G).end()
        g.state = dry(H.with_coin_results(g.state, HD, TL))
        done = g.answer_all().end().state
        self.assertEqual((len(discarded(done)), len(records(done, self.CONV))), (1, 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = dry(board(tr(107), sides=(HD, HD, HD, TL)))
        at = lambda log: position(log, convention=self.CONV)
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("other_owner", lambda log: log[at(log)].update(target_owner=0)), ("other_attack", lambda log: log[at(log)].update(source=f"{MOLTRES}#1")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="metal")), ("other_element", lambda log: log[at(log)].update(element="own_energy_coins")),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
