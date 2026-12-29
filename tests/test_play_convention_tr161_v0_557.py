"""v0.557（docs/play-convention-tr161-v0.557.md）: ［すごいへんしん］のメタモンが「きぜつ」したとき、写した「ふしちょう」を使えるプレイ用の続行規約 PC-SUPER-COPIED-REBIRTH-USABLE@1
（開発用の集合 CS-KYUURA-PLAY-TR161@1。v0.415 の規約と入れかえ）。

利用者の決定（2026-12-29。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD10 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr93_v0_387 as T93
from tests import test_play_convention_tr99_v0_395 as T99
from tests import test_play_convention_tr110_v0_415 as T110
from tests import test_play_convention_tr160_v0_556 as T160
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, s2a_problems

SV3, SUPER, MOLTRES, DITTO, POWER = T160.SV3, T160.SUPER, T160.MOLTRES, T160.DITTO, T160.POWER
P32 = "UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT"
answer, kinds = T160.answer, T160.kinds


def formed(key, damage=30, poison=False, own=None, foe=None, **mine):
    """プレイヤー 1 の番。［すごいへんしん］のメタモンが、ファイヤーの姿になったところ。変身のもとは、相手の対戦ポケモンか、``own`` があれば自分の控えの 1 匹め。"""
    active = {"card": SUPER, "damage": damage, "energy": [H.WATER], **({"poison": 10} if poison else {})}
    state = T160.board(key, 1, {"active": active, **({"bench": [own, H.CHANSEY]} if own else {}), **mine}, {"active": {**T160.FIRED, **(foe or {})}})
    state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
    return answer(state, (state.players[1].bench[0] if own else state.players[0].active).pokemon_id)


def struck(key, **mine):
    """プレイヤー 0 の番。ファイヤーの姿のメタモン（ダメージ 30）は、「ほのおのかべ」（40）できぜつする。"""
    return apply_command(formed(key, **mine), EndTurn(1))


def poisoned(key, **options):
    """「どく」でちょうどきぜつするところ。変身する前の HP は 40 なので、ダメージ 50 は変身のあとに置く。"""
    state = formed(key, poison=True, **options)
    state.players[1].active.damage = 50
    return state


class SuperCopiedRebirthTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 161, "0.557.0", "PC-SUPER-COPIED-REBIRTH-USABLE", (SV3,), T110.CopiedShapeshiftTest.CONV
    PATHS, DOC, SHEET = (*T110.CopiedShapeshiftTest.PATHS, "copied_super_rebirth"), "play-convention-tr161-v0.557", "play-stop-decision-sheet-v0.541.md"
    CARDS = (DITTO, SUPER, MOLTRES)

    def stops(self):
        return [("attack", struck, UseAttack(0, 0), SV3)]

    restored = T160.CopiedRebirthTest.restored

    def offered(self, state, command):
        """``command`` で、プレイヤー 1 のメタモンがきぜつし、プレイヤー 0 がサイドを取って、使うかを聞かれるところ。"""
        ditto = state.players[1].active.card
        self.assertEqual(E.form_def(state, state.players[1].active).id, MOLTRES)
        state = self.restored(apply_command(state, command))
        self.assertEqual((state.decision.kind, state.decision.player, records(state, self.CONV)), ("take_prize", 0, []))
        state = self.restored(answer(state, state.decision.options[0]))
        self.assertEqual((state.decision.kind, state.decision.player, state.decision.options, state.decision.context_value("power")), ("post_knockout_power", 1, (ditto,), (MOLTRES, 0)))
        self.assertEqual([(r["player"], r["card"], r["element"], r["code"]) for r in records(state, self.CONV)], [(1, ditto, "copied_super_rebirth", SV3)])
        return state, ditto

    def test_used_and_declined(self):
        for build, command in ((struck, UseAttack(0, 0)), (poisoned, EndTurn(1))):
            for use in (True, False):
                with self.subTest(build=build.__name__, use=use):
                    state, ditto = self.offered(build(tr(161)), command)
                    done = self.restored(answer(state, *((ditto,) if use else ())))
                    me = done.players[1]
                    self.assertEqual((ditto in me.hand, ditto in me.discard), (use, not use))
                    self.assertEqual([done.cards[u].card_id for u in me.discard if u != ditto], [H.WATER])  # ついていたエネルギーはトラッシュに残る
                    self.assertEqual([e["power"] for e in done.log if e["kind"].startswith("post_knockout_power_")], [POWER])
                    self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", 1))
                    after = self.restored(answer(done, done.decision.options[0]))
                    self.assertEqual((after.phase, len(after.players[0].prizes)), (Phase.MAIN, 3))

    def test_pokemon_check_halts_without_the_convention(self):
        for key in (C.DEFAULT_SET, tr(160)):
            with self.subTest(key=key[0]):
                done = apply_command(poisoned(key), EndTurn(1))
                self.assertEqual((done.phase, done.halt.code, done.players[1].active.damage), (Phase.HALTED, SV3, 50))
                self.audited(done)

    def test_not_offered_when_the_game_ends(self):
        done = apply_command(poisoned(tr(161), bench=[]), EndTurn(1))
        done = self.restored(answer(done, done.decision.options[0]))
        self.assertEqual((done.phase, done.result.winner, records(done, self.CONV)), (Phase.GAME_OVER, 0, []))

    def test_reverted_by_confusion(self):
        """「こんらん」になるとメタモンにもどる: どの集合でも、使うかを聞かずに進み、同じログ。"""
        logs = []
        for key in (C.DEFAULT_SET, tr(160), tr(161)):
            state = apply_command(T160.board(key, 1, {"active": {"card": SUPER, "damage": 30, "poison": 10, "confusion": True}}, {"active": dict(T160.FIRED)}), EndTurn(1))
            state = self.restored(answer(state, state.decision.options[0])) if state.decision is not None else state
            self.assertNotIn("post_knockout_power_declared", kinds(state))
            logs.append([dict(e) for e in state.log])
        self.assertEqual(logs[0], logs[1])
        self.assertEqual(logs[1], logs[2])

    def test_with_the_source_of_the_same_owner(self):
        """変身のもと（自分の控えのファイヤー）が、くろこげマーカーでいっしょにきぜつする: きぜつの処理の前の姿で決め、持ち主が順番を選ぶ（P32 の規約）。"""
        source = {"card": MOLTRES, "damage": 40, "markers": ["char"]}
        state = poisoned(tr(161), own=source)
        ditto, moltres = state.players[1].active.card, state.players[1].bench[0].card
        state = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), EndTurn(1))
        while state.decision.kind != "post_knockout_power":
            state = self.restored(answer(state, state.decision.options[0]))
        self.assertEqual((set(state.decision.options), [r["card"] for r in records(state, self.CONV)]), ({ditto, moltres}, [ditto]))
        for order in ((ditto, moltres), (moltres, ditto), (moltres, None), (None,)):
            with self.subTest(order=order):
                done = state
                for card in order:
                    done = self.restored(answer(done, *(() if card is None else (card,))))
                self.assertEqual({u for u in (ditto, moltres) if u in done.players[1].hand}, {u for u in order if u is not None})
                self.assertEqual(done.decision.kind, "promote_active")

    def test_with_the_source_of_the_other_owner_still_stops(self):
        done = apply_command(poisoned(tr(161), foe={"damage": 50, "poison": 10}), EndTurn(1))
        self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, P32))

    def test_earlier_paths_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for make in (lambda n: T93.choose(T93.choosing(tr(n))), lambda n: T93.choose(T99.choosing(tr(n))), lambda n: T110.choose(T110.choosing(tr(n)))):
            done = [make(n) for n in (160, 161)]
            self.assertEqual(name(done[0]), name(done[1]))
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])
        self.assertEqual(*[[dict(e) for e in apply_command(T160.struck(tr(n)), UseAttack(0, 0)).log] for n in (160, 161)])

    def test_audit_finds_tampering(self):
        state, ditto = self.offered(struck(tr(161)), UseAttack(0, 0))
        done = answer(state, ditto)
        at = lambda log: position(log, convention=self.CONV)
        energy = next(u for u in done.players[1].discard if u != ditto)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("card", lambda log: log[at(log)].update(card=energy)), ("element", lambda log: log[at(log)].update(element="copied_rebirth")),
                              ("removed", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))

    def test_audit_from_the_start(self):
        """正式な対戦開始からの局: 「ほのおのかべ」2 回で、ファイヤーの姿のメタモンがきぜつする。使っても使わなくても、ログの監査に合う。"""
        g = Game((deck({MOLTRES: 4, H.CHANSEY: 4, H.FIRE: 30}), deck({SUPER: 4, H.CHANSEY: 4})), ((MOLTRES, H.FIRE, H.FIRE, H.FIRE), (SUPER, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR161@1")

        def transform():
            g.state = H.with_coin_results(g.state, H.CoinSide.HEADS)
            g.do(UsePokemonPower(1, g.active(1).pokemon_id, 0)).answer((g.active(0).pokemon_id,))

        g.place(0, MOLTRES).place(1, SUPER, bench=(H.CHANSEY,)).start().attach(0, H.FIRE).end()
        transform()
        g.end().attach(0, H.FIRE).end(2).attach(0, H.FIRE).do(UseAttack(0, 0)).end().do(UseAttack(0, 0)).answer()
        ditto = g.state.decision.options[0]
        self.assertEqual((g.state.decision.kind, g.state.cards[ditto].card_id, log_problems(g.state)), ("post_knockout_power", SUPER, []))
        for choices in ((ditto,), ()):
            with self.subTest(used=bool(choices)):
                done = answer(g.state, *choices)
                self.assertEqual((log_problems(done), s2a_problems(done)), ([], []))
                done = answer(done, done.decision.options[0])
                self.assertEqual((log_problems(done), s2a_problems(done)), ([], []))


if __name__ == "__main__":
    unittest.main()
