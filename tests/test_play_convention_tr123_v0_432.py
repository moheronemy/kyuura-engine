"""v0.432（docs/play-convention-tr123-v0.432.md）: ワザの効果を受けない相手に「ロックオン」を使っても、自分への効果ははたらく（LO1）プレイ用の続行規約 PC-LOCK-ON-PROTECTED-TARGET@1
（開発用の集合 CS-KYUURA-PLAY-TR123@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Retreat, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

LO1, HD, TL, L, W = "UNRESOLVED_LOCK_ON_PROTECTED_TARGET", H.CoinSide.HEADS, H.CoinSide.TAILS, H.LIGHTNING, H.WATER
MAGNEMITE, HORSEA, HAUNTER, GASTLY = "neo2-043", "ES3-015", "PMCG3-030", "ES3-022"  # ロックオン・でんじほう／かくれる／［とうめい］
USE = UseAttack(0, 0)


def board(key, card=HORSEA):
    """プレイヤー 1 の ``card``（タッツーは前の番に「かくれる」の「おもて」）に、プレイヤー 0 のコイルが「ロックオン」を使う番。"""
    active = {"card": card, "energy": [W, W], **({"evolved_from": GASTLY} if card == HAUNTER else {})}
    state = under(H.build_test_state([{"active": {"card": MAGNEMITE, "energy": [L, L]}, "bench": [H.RATTATA], "deck": [W] * 10},
                                      {"active": active, "bench": [H.CHANSEY], "deck": [W] * 10}], turn_number=8, current_player=1), key)
    return apply_command(H.with_coin_results(state, HD), UseAttack(1, 0) if card == HORSEA else EndTurn(1))


def since(state, before, *kinds):
    return [e["kind"] for e in state.log[len(before.log):] if e["kind"] in kinds]


class LockOnProtectedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 123, "0.432.0", "PC-LOCK-ON-PROTECTED-TARGET", (LO1,)
    DOC, SHEET, CARDS = "play-convention-tr123-v0.432", "play-stop-decision-sheet-v0.426.md", (MAGNEMITE, HORSEA)

    def stops(self):
        return [("hide", board, USE, LO1), ("transparent", lambda key: board(key, HAUNTER), USE, LO1)]

    def test_the_effect_is_given_without_a_coin(self):
        for card in (HORSEA, HAUNTER):
            with self.subTest(card=card):
                state = board(tr(123), card)
                done = apply_command(state, USE)
                mine, theirs = (p.active.pokemon_id for p in state.players)
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "target_owner", "target")], [0, f"{MAGNEMITE}#0", mine, 1, theirs])
                (effect,) = done.players[0].active.persistent_effects
                self.assertEqual((effect.kind, effect.active_turn, effect.target_pokemon), ("next_turn_failure_waiver", 11, theirs))
                self.assertEqual(since(done, state, "coin_flip"), [])
                self.audited(done)

    def test_zap_cannon_does_not_fail_next_turn(self):
        later = apply_command(apply_command(board(tr(123)), USE), EndTurn(1))
        bolt = apply_command(H.with_coin_results(later, TL, TL), UseAttack(0, 1))
        self.assertEqual(since(bolt, later, "attack_failure_waived", "attack_failed", "damage"), ["attack_failure_waived", "damage"])
        self.audited(bolt)

    def test_the_effect_ends_when_the_target_leaves(self):
        locked = apply_command(board(tr(123)), USE)
        horsea = locked.players[1]
        away = apply_command(locked, Retreat(1, (), horsea.bench[0].card))
        self.assertEqual(away.players[0].active.persistent_effects, ())
        self.audited(away)

    def test_an_ordinary_target_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(board(tr(n), H.CHANSEY), USE).log] for n in (122, 123)]
        self.assertEqual(*logs)

    def game(self):
        """正式な対戦開始からの局: タッツーが「かくれる」（「おもて」）を使い、コイルが「ロックオン」を使う。"""
        g = Game((deck({MAGNEMITE: 4, L: 12}), deck({HORSEA: 4, W: 12})), ((MAGNEMITE, L), (HORSEA, W)), conventions="CS-KYUURA-PLAY-TR123@1")
        g.place(0, MAGNEMITE).place(1, HORSEA).start().attach(0, L).end().attach(1, W)
        g.state = H.with_coin_results(g.state, HD)
        return g.do(UseAttack(1, 0)).do(UseAttack(0, 0)).state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("source", lambda log: log[at(log)].update(source=f"{MAGNEMITE}#1")), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("target", lambda log: log[at(log)].update(target=99)), ("owner", lambda log: log[at(log)].update(target_owner=0)), ("no_effect", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
