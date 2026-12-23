"""v0.419（docs/play-convention-tr113-v0.419.md）: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］をはたらかせない（AL3）プレイ用の続行規約
PC-SCRAM-NOT-WHILE-LEAVE-LOCKED@1（開発用の集合 CS-KYUURA-PLAY-TR113@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_active_leave_locks_v0_93 as T93
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

AL3, HD, F, G = "UNRESOLVED_LEAVE_LOCK_SCRAM", H.CoinSide.HEADS, T93.F, T93.G


def primeape(damage, **extra):
    return T93.mon(H.BROCKS_PRIMEAPE, (F, F, F), damage=damage, evolved_from=H.BROCKS_MANKEY, **extra)


def entangled(key, damage=40, hand=(), side=HD):
    """キャタピーの「からまるいと」（10 ダメージ・おもて）を、「どく」のタケシのオコリザル（HP70・ダメージ 40）が受けるところ。ポケモンチェックの「どく」で残りHP「10」になる。"""
    return under(H.with_coin_results(T93.board(T93.m(T93.CATERPIE, (G,)), opponent=primeape(damage, poison=10), opponent_hand=hand), side), key)


def rampage(key, damage=40, lock=True):
    """「からまるいと」を受けたタケシのオコリザルが、「おおあばれ」（自分にも 20 ダメージ）を使えるところ。"""
    active = primeape(damage - 10 if lock else damage)
    state = T93.caterpie_locked(active=active) if lock else T93.board(active, bench=(H.RATTATA,), opponent=T93.m(T93.CATERPIE, (G, G)), opponent_bench=(H.RATTATA,))
    return under(state, key)


class ScramWhileLockedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 113, "0.419.0", "PC-SCRAM-NOT-WHILE-LEAVE-LOCKED", (AL3,)
    DOC, SHEET, CARDS = "play-convention-tr113-v0.419", "play-stop-decision-sheet-v0.417.md", (H.BROCKS_PRIMEAPE, T93.CATERPIE)

    def stops(self):
        return [("rampage", rampage, UseAttack(0, 0), AL3)]

    def scrams(self, state):
        return [e for e in state.log if e["kind"] == "scram"]

    def checked(self, key=None, **kw):
        return apply_command(entangled(key or tr(113), **kw), UseAttack(0, 1))

    def test_strict_and_previous_sets_still_halt(self):
        for key in (C.DEFAULT_SET, tr(112)):
            done = self.checked(key)
            self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, AL3))

    def test_poison_in_the_pokemon_check(self):
        done = self.checked()
        ape = done.players[1].active
        self.assertEqual((done.phase, done.current_player, ape.damage, done.cards[ape.card].card_id, self.scrams(done)), (Phase.MAIN, 1, 60, H.BROCKS_PRIMEAPE, []))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "pokemon_id", "amount")], [1, ape.pokemon_id, 60])
        self.audited(done)

    def test_own_attack_and_after_the_lock_ends(self):
        state = rampage(tr(113))
        ape = state.players[0].active.pokemon_id
        done = apply_command(state, UseAttack(0, 0))
        while done.decision is not None:
            done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, done.decision.options[:1]))
        self.assertEqual((done.players[0].active.pokemon_id, done.players[0].active.damage, self.scrams(done), len(records(done, self.CONV))), (ape, 60, [], 1))
        self.audited(done)
        later = apply_command(apply_command(done, EndTurn(1)), EndTurn(0))  # 「はなれられない」効果は、もう終わっている
        self.assertEqual((T93.effects_of(later.players[0].active, T93.PeriodLeaveLock), later.players[0].active.damage, self.scrams(later), len(records(later, self.CONV))), ([], 60, [], 1))
        self.audited(later)

    def test_works_when_it_becomes_ten_again(self):
        """回復して、効果がなくなってから、もう一度残りHPが「10」になれば、はたらく。"""
        state = self.checked(hand=(H.FULL_HEAL, H.POTION))
        for card in (H.FULL_HEAL, H.POTION):
            state = apply_command(state, PlayTrainer(1, H.uids(state, 1, "hand", card)[0]))
            while state.decision is not None:
                state = apply_command(state, ResolveDecision(1, state.decision.id, (state.players[1].active.pokemon_id,)))
        self.assertEqual(state.players[1].active.damage, 40)
        state = apply_command(apply_command(apply_command(state, EndTurn(1)), EndTurn(0)), EndTurn(1))
        for _ in range(2):  # 「からまるいと」の「うら」（10 ダメージ）を 2 回
            state = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), UseAttack(0, 1))
            if not self.scrams(state):
                state = apply_command(state, EndTurn(1))
        self.assertEqual(len(self.scrams(state)), 1)
        self.audited(state)

    def test_without_the_lock_is_unchanged(self):
        logs = []
        for n in (112, 113):
            state = rampage(tr(n), lock=False)
            logs.append([dict(e) for e in apply_command(state, UseAttack(0, 0)).log])
        self.assertEqual(*logs)
        self.assertIn("scram", [e["kind"] for e in logs[1]])

    def test_audit_detects_tampering(self):
        done = self.checked()
        at = lambda log: position(log, convention=self.CONV)
        pid = done.players[1].active.pokemon_id
        extra = lambda log, **fields: {"kind": "scram", "turn": log[at(log)]["turn"], "player": 1, "pokemon_id": pid, **fields}
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("amount", lambda log: log[at(log)].update(amount=50)), ("pokemon", lambda log: log[at(log)].update(pokemon_id=9999)),
                              ("scram_after", lambda log: log.insert(at(log) + 1, extra(log))), ("no_lock", lambda log: log.pop(position(log, kind="persistent_effect_added", persistent_effect="period_leave_lock")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
