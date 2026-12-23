"""v0.384（docs/play-convention-tr90-v0.384.md）: 「オウムがえし」は、ほかのワザを使うワザを受けたとき、実際に処理したワザを出す（MM1 の一部）プレイ用の続行規約
PC-MIRROR-MOVE-USES-PROCESSED-ATTACK@1（開発用の集合 CS-KYUURA-PLAY-TR90@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K12 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

MM1, HD, TL, W, G = "UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.GRASS
KINGDRA, SEADRA, HORSEA = "neo3-020", "PMCG3-020", "PMCG3-014"  # キングドラ（1: りゅうのいでんし）


def received(key, *, attacker=KINGDRA, index=0, choice=0, coins=(HD, HD), **pidgeotto):
    """プレイヤー 1 が 6 番に、ほかのワザを使うワザ（``choice`` 番目のワザを写す）をピジョンに使ったあとの、プレイヤー 0 の 7 番。"""
    foe = {KINGDRA: {"evolved_from": [HORSEA, SEADRA], "energy": [G, G]}, H.CLEFAIRY: {"energy": [W, W, W]}, H.RATTATA: {"energy": [W]}}[attacker]
    state = H.build_test_state([{"active": {"card": H.PIDGEOTTO, "evolved_from": H.PIDGEY, "energy": [G, G, G], **pidgeotto}, "bench": [H.CHANSEY]}, {"active": {"card": attacker, **foe}, "bench": [H.CHANSEY]}],
                               current_player=1, turn_number=6)
    state = apply_command(H.with_coin_results(under(state, key), *coins), UseAttack(1, index))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (d.options[choice],) if d.kind == "select_attack" else d.options[:1]))
    return state


def mirror(state, *coins):
    done = apply_command(H.with_coin_results(state, *coins) if coins else state, UseAttack(0, 1))
    while done.decision is not None:
        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, done.decision.options[:1]))
    return done


class ProcessedAttackTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 90, "0.384.0", "PC-MIRROR-MOVE-USES-PROCESSED-ATTACK", (MM1,), ("copied_attack",)
    DOC, SHEET, CARDS = "play-convention-tr90-v0.384", "play-stop-decision-sheet-v0.370.md", (KINGDRA, H.PIDGEOTTO)

    def stops(self):
        return [("kingdra", received, UseAttack(0, 1), MM1)]

    def test_the_processed_attack_is_used(self):
        state = received(tr(90))
        copied = [e for e in state.log if e["kind"] == "copy_attack"][-1]["copied"]
        self.assertNotEqual(copied, f"{KINGDRA}#0")
        done = mirror(state, HD, HD)
        self.assertEqual([(e["player"], e["source"], e["pokemon_id"], e["copied"]) for e in records(done, self.CONV)], [(0, f"{H.PIDGEOTTO}#1", state.players[0].active.pokemon_id, copied)])
        last = [e for e in done.log if e["kind"] == "copy_attack"][-1]
        self.assertEqual((last["copied"], last["received_turn"]), (copied, 6))
        self.assertGreater(done.players[1].active.damage, 0)
        self.audited(done)

    def test_other_boards_are_unchanged(self):
        """ふつうのワザを受けたら、記録はなく、1 つ前の集合と同じログ。ダメージだけを受けなかったら、この集合でも止まる。"""
        results = [mirror(received(tr(n), attacker=H.RATTATA)) for n in (89, 90)]
        self.assertEqual(*[[dict(e) for e in done.log] for done in results])
        self.assertEqual(records(results[1], self.CONV), [])
        with self.assertRaises(UnsupportedError) as caught:
            mirror(received(tr(90), attacker=H.RATTATA, prevent_damage=5))
        self.assertEqual(caught.exception.code, MM1)

    def test_audit_detects_tampering(self):
        done = mirror(received(tr(90)), HD, HD)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("declared_attack", lambda log: log[at(log)].update(copied=f"{KINGDRA}#0")), ("no_record", lambda log: log.pop(at(log))), ("no_copy", lambda log: log.pop(position(log, kind="copy_attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
