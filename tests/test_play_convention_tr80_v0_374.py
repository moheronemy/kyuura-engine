"""v0.374（docs/play-convention-tr80-v0.374.md）: ［KEEP］でなくなる、エネルギーカードのトラッシュだけを決めるコインも、説明どおり投げる（KP2）プレイ用の続行規約
PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR80@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

KP2, HD, TL, P = "UNRESOLVED_KEEP_VOIDED_DISCARD_COIN", H.CoinSide.HEADS, H.CoinSide.TAILS, H.PSYCHIC
VENONAT, UNOWN_K, UNOWN_D = "PMCG6-006", "neo3-030", "neo2-025"  # ナツメのコンパン（1: はかいビーム）・アンノーンK（［KEEP］）・アンノーンD
BEAM = UseAttack(0, 1)


def board(key, side=HD, active=UNOWN_K, bench=(H.CHANSEY,), energy=(P, P)):
    state = H.build_test_state([{"active": {"card": VENONAT, "energy": [P, P]}, "bench": [H.RATTATA]}, {"active": {"card": active, "energy": list(energy)}, "bench": list(bench)}], turn_number=7)
    return under(H.with_coin_results(state, side), key)


def use(state):
    done = apply_command(state, BEAM)
    while done.decision is not None:
        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, (done.decision.options[0],)))
    return done


class KeepCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 80, "0.374.0", "PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED", (KP2,)
    DOC, SHEET, CARDS = "play-convention-tr80-v0.374", "play-stop-decision-sheet-v0.370.md", (VENONAT, UNOWN_K, UNOWN_D)

    def stops(self):
        return [("self", board, BEAM, KP2), ("bench_holder", lambda key: board(key, active=UNOWN_D, bench=(UNOWN_K,)), BEAM, KP2)]

    def test_the_coin_is_flipped_and_nothing_is_discarded(self):
        for options in ({}, {"active": UNOWN_D, "bench": (UNOWN_K,)}):
            for side in (HD, TL):
                with self.subTest(side=side, options=options):
                    state = board(tr(80), side, **options)
                    done = use(state)
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    self.assertEqual([e["result"] for e in log if e["kind"] == "coin_flip"], [side.value])
                    self.assertEqual([e["kind"] for e in log if e["kind"] in ("energy_discard_voided", "discard_attached_energy")], ["energy_discard_voided"] if side is HD else [])
                    pid = state.players[1].active.pokemon_id
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["source"], record["target_owner"], tuple(record["pokemon_ids"])), (0, f"{VENONAT}#1", 1, (pid,)))
                    self.audited(done)

    def test_other_opponents_are_unchanged(self):
        for options in ({"energy": ()}, {"active": UNOWN_D}, {"active": H.CHANSEY}):
            logs = [[dict(e) for e in use(board(tr(n), **options)).log] for n in (79, 80)]
            self.assertEqual(*logs)

    def test_audit_detects_tampering(self):
        for side in (HD, TL):
            done = use(board(tr(80), side))
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{VENONAT}#0")),
                                  ("other_pokemon", lambda log: log[at(log)].update(pokemon_ids=(99, 98))), ("no_coin", lambda log: log.pop(at(log) + 1)),
                                  ("other_side", lambda log: log[at(log) + 1].update(result="tails" if side is HD else "heads"))):
                with self.subTest(side=side, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
