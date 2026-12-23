"""v0.381（docs/play-convention-tr87-v0.381.md）: 写したワザの、次の自分の番の別のワザのダメージを変える効果を、写したポケモンが持つプレイ用の続行規約 PC-COPIED-NEXT-TURN-EFFECTS-HELD@1
（開発用の集合 CS-KYUURA-PLAY-TR87@1。v0.282 の PC-COPIED-SELF-ATTACK-LOCK-HELD@1 と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K15 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import NextTurnAttackDamage
from tests import helpers as H
from tests import test_play_convention_tr33_v0_282 as T33
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

COPY, MIRROR, W, HD = "UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK", H.WATER, H.CoinSide.HEADS
FEAROW, SPEAROW, RATICATE, MACHOP = "PRN-045", "PMCG2-034", "PMCG5-059", "ES2-021"
OPPONENTS = {FEAROW: {"evolved_from": SPEAROW}, RATICATE: {"evolved_from": "PMCG5-056"}, H.SCYTHER: {}, MACHOP: {}}


def waiting(key, opponent=FEAROW, turn=7):
    """プレイヤー 0 のピッピが「ゆびをふる」を使い、相手のワザを選ぶ決定を待つ状態。"""
    state = H.build_test_state([{"active": {"card": H.CLEFAIRY, "energy": [W, W, W]}, "bench": [H.RATTATA]}, {"active": {"card": opponent, "energy": [W], **OPPONENTS[opponent]}, "bench": [H.CHANSEY]}],
                               current_player=0, turn_number=turn)
    return apply_command(under(state, key), UseAttack(0, 1))


def choose(state, index, *coins):
    return apply_command(H.with_coin_results(state, *coins) if coins else state, ResolveDecision(0, state.decision.id, (index,)))


def again(state, index, *coins):
    """相手の番をワザを使わずに終え、次の自分の番に、また「ゆびをふる」で ``index`` 番目のワザを使う。"""
    return choose(apply_command(apply_command(state, EndTurn(1)), UseAttack(0, 1)), index, *coins)


def held(state):
    return [(e.attack_card, e.attack_index, e.target_attack_index, e.amount, e.active_turn) for e in state.players[0].active.persistent_effects if isinstance(e, NextTurnAttackDamage)]


class CopiedNextTurnDamageTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 87, "0.381.0", "PC-COPIED-NEXT-TURN-EFFECTS-HELD", (COPY, MIRROR), "PC-COPIED-SELF-ATTACK-LOCK-HELD"
    PATHS = ("copied_self_attack_lock", "copied_next_turn_damage")
    DOC, SHEET, CARDS = "play-convention-tr87-v0.381", "play-stop-decision-sheet-v0.370.md", (FEAROW, H.CLEFAIRY)

    def stops(self):
        sample = waiting(tr(86))
        return [(card, lambda key, card=card: waiting(key, card), ResolveDecision(0, sample.decision.id, (0,)), COPY) for card in (FEAROW, H.SCYTHER, RATICATE)]

    def test_the_copier_holds_the_effect_and_the_copied_attack_changes(self):
        """「たかくとぶ」のあとの「ドリルダイブ」は 80、「つるぎのまい」のあとの「きりさく」は 60。効果がなければ 40・30。"""
        for card, changed, printed in ((FEAROW, 80, 40), (H.SCYTHER, 60, 30)):
            with self.subTest(card=card):
                start = waiting(tr(87), card)
                pid = start.players[0].active.pokemon_id
                first = choose(start, 0)
                self.assertEqual([(e["player"], e["source"], e["pokemon_id"], e["copied"]) for e in records(first, self.CONV)], [(0, f"{H.CLEFAIRY}#1", pid, f"{card}#0")])
                self.assertEqual(held(first), [(card, 0, 1, changed, 9)])
                self.audited(first)
                second = again(first, 1)
                hit = [e for e in second.log if e["kind"] == "damage"][-1]
                self.assertEqual(hit["amount"], changed)
                self.audited(second)
                plain = choose(waiting(tr(87), card), 1)
                self.assertEqual([e for e in plain.log if e["kind"] == "damage"][-1]["amount"], printed)

    def test_focus_energy_doubles_both_damages(self):
        """マチスのラッタの「きあいだめ」を写すと、次の自分の番に写した「すてみタックル」は、相手へ 80・自分へ 40。"""
        done = again(choose(waiting(tr(87), RATICATE), 0), 1)
        self.assertEqual([e["amount"] for e in done.log if e["kind"] in ("damage", "self_damage")], [80, 40])
        self.audited(done)

    def test_the_effect_ends_after_the_next_own_turn(self):
        first = choose(waiting(tr(87)), 0)
        idle = apply_command(apply_command(first, EndTurn(1)), EndTurn(0))
        self.assertEqual(held(idle), [])
        late = again(idle, 1)
        self.assertEqual([e for e in late.log if e["kind"] == "damage"][-1]["amount"], 40)
        self.audited(late)

    def test_earlier_scenes_are_the_same_as_before(self):
        """v0.282 の場面（「あわあわ」・「メガバーン」）は、規約の名前のほかは TR86 と同じログ。"""
        for opponent, choice, coins in ((T33.POLIWAG, 0, (T33.TL,)), (T33.ALAKAZAM, 0, ())):
            logs = []
            for number in (86, 87):
                _, done = T33.copied(tr(number), opponent, choice, *coins)
                logs.append([{k: v for k, v in e.items() if k != "convention"} for e in done.log])
                self.assertEqual(s2a_problems(done), [])
            self.assertEqual(*logs)
            self.assertEqual(len(records(done, self.CONV)), 1)

    def test_an_attack_that_may_lock_another_attack_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            choose(waiting(tr(87), MACHOP), 0, HD)
        self.assertEqual(caught.exception.code, COPY)

    def test_audit_detects_tampering(self):
        done = choose(waiting(tr(87)), 0)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_attack", lambda log: log[at(log)].update(copied=f"{FEAROW}#1")), ("no_effect", lambda log: log.pop(at(log) + 1)), ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
