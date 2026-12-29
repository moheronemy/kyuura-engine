"""v0.556（docs/play-convention-tr160-v0.556.md）: ［へんしん］のメタモンが「きぜつ」したとき、写した「ふしちょう」を使えるプレイ用の続行規約 PC-COPIED-POWERS-REBIRTH-USABLE@1
（開発用の集合 CS-KYUURA-PLAY-TR160@1。v0.547 の規約と入れかえ）。規約のない集合では、0.555.0 まで内部のエラー（STATE_INTEGRITY）だった場面を、理由のある停止にする。

利用者の決定（2026-12-29。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD9 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import effects as E
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests import test_play_convention_tr157_v0_547 as T157
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, s2a_problems

TF1, SV3 = "UNRESOLVED_TRANSFORM_COPIED_POWER", "UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER"
DITTO, SUPER, MOLTRES, MUK = "PMCG3-042", "ES2-032", "PMCG5-020", "PMCG3-007"
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 4}
FIRED = {"card": MOLTRES, "energy": [H.FIRE] * 4}  # 「ほのおのかべ」（40）
POWER = f"{MOLTRES}@power0"


def board(key, player, mine, theirs, **options):
    """番のプレイヤー ``player`` の場が ``mine``、相手の場が ``theirs`` の盤面。"""
    sides = [{**SIDE, "bench": [H.CHANSEY], **mine}, {**SIDE, "bench": [H.CHANSEY], **theirs}]
    return under(H.build_test_state(sides if player == 0 else sides[::-1], turn_number=9 + player, current_player=player, **options), key)


def struck(key, player=0, **theirs):
    return board(key, player, {"active": dict(FIRED)}, {"active": {"card": DITTO, "damage": 50, "energy": [H.WATER]}, **theirs})


def poisoned(key, player=0, active=None, **theirs):
    return board(key, player, {"active": {"card": MOLTRES}}, {"active": {"card": DITTO, "damage": 50, "poison": 10, "energy": [H.WATER], **(active or {})}, **theirs})


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def kinds(state):
    return [e["kind"] for e in state.log]


class CopiedRebirthTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 160, "0.556.0", "PC-COPIED-POWERS-REBIRTH-USABLE", (TF1,), T157.CopiedWindTest.CONV
    PATHS, DOC, SHEET = (*T157.CopiedWindTest.PATHS, "copied_rebirth"), "play-convention-tr160-v0.556", "play-stop-decision-sheet-v0.541.md"
    CARDS = (DITTO, SUPER, MOLTRES)

    def stops(self):
        return [("attack", struck, UseAttack(0, 0), TF1)]

    def restored(self, state):
        """決定を待つ状態の確かめ（保存と読み直しをふくむ）。"""
        self.audited(state)
        self.assertEqual(s2a_problems(state), [])
        return SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state

    def offered(self, state, command, player):
        """``command`` で、``player`` のメタモンがきぜつし、相手がサイドを取って、使うかを聞かれるところ。"""
        ditto = state.players[player].active.card
        state = self.restored(apply_command(state, command))
        self.assertEqual((state.decision.kind, state.decision.player, records(state, self.CONV)), ("take_prize", 1 - player, []))
        state = self.restored(answer(state, state.decision.options[0]))
        self.assertEqual((state.decision.kind, state.decision.player, state.decision.options, state.decision.context_value("power")), ("post_knockout_power", player, (ditto,), (MOLTRES, 0)))
        (record,) = records(state, self.CONV)
        self.assertEqual({k: record.get(k) for k in ("player", "card", "element", "pokemon_id", "target")}, {"player": player, "card": ditto, "element": "copied_rebirth", "pokemon_id": None, "target": None})
        return state, ditto

    def test_used_and_declined(self):
        for build, command in ((struck, lambda p: UseAttack(p, 0)), (poisoned, EndTurn)):
            for player in (0, 1):
                for use in (True, False):
                    with self.subTest(build=build.__name__, player=player, use=use):
                        owner = 1 - player
                        state, ditto = self.offered(build(tr(160), player), command(player), owner)
                        done = self.restored(answer(state, *((ditto,) if use else ())))
                        me = done.players[owner]
                        self.assertEqual((ditto in me.hand, ditto in me.discard), (use, not use))
                        self.assertEqual([done.cards[u].card_id for u in me.discard if u != ditto], [H.WATER])  # ついていたエネルギーはトラッシュに残る
                        self.assertEqual([e["power"] for e in done.log if e["kind"].startswith("post_knockout_power_")], [POWER])
                        self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", owner))
                        after = self.restored(answer(done, done.decision.options[0]))
                        self.assertEqual((after.phase, after.current_player, len(after.players[player].prizes)), (Phase.MAIN, owner, 3))

    def test_not_offered_when_the_game_ends(self):
        for label, state in (("last prize", board(tr(160), 0, {"active": {"card": MOLTRES}, "prizes": [H.WATER]}, {"active": {"card": DITTO, "damage": 50, "poison": 10}})), ("no bench", poisoned(tr(160), bench=[]))):
            with self.subTest(label=label):
                done = apply_command(state, EndTurn(0))
                done = self.restored(answer(done, done.decision.options[0]))
                self.assertEqual((done.phase, done.result.winner, records(done, self.CONV)), (Phase.GAME_OVER, 0, []))

    def test_not_usable(self):
        """「こんらん」（変身が終わっている）・かがくへんかガス・ポケモンタワー: どの集合でも、決定を出さずに進み、同じログ。"""
        cases = {"confused": lambda key: poisoned(key, active={"confusion": True}),
                 "gas": lambda key: board(key, 0, {"active": {"card": MOLTRES}, "bench": [{"card": MUK, "evolved_from": ["PMCG3-003"]}]}, {"active": {"card": DITTO, "damage": 50, "poison": 10}}),
                 "tower": lambda key: apply_command(state := board(key, 0, {"active": {"card": MOLTRES}, "hand": [H.POKEMON_TOWER]}, {"active": {"card": DITTO, "damage": 50, "poison": 10}}),
                                                            PlayTrainer(0, H.uids(state, 0, "hand", H.POKEMON_TOWER)[0]))}
        for label, build in cases.items():
            logs = []
            for key in (C.DEFAULT_SET, tr(159), tr(160)):
                with self.subTest(label=label, key=key[0]):
                    done = apply_command(build(key), EndTurn(0))
                    done = self.restored(answer(done, done.decision.options[0]))
                    self.assertEqual(done.decision.kind, "promote_active")
                    self.assertNotIn("post_knockout_power_declined", kinds(done))
                    logs.append([dict(e) for e in done.log])
            self.assertEqual(logs[0], logs[1])
            self.assertEqual(logs[1], logs[2])

    def test_pokemon_check_halts_without_the_convention(self):
        """規約がなければ、「どく」のダメージの前に対戦を止める（0.555.0 までは、番を終えられなかった）。"""
        for key in (C.DEFAULT_SET, tr(157), tr(159)):
            with self.subTest(key=key[0]):
                state = poisoned(key)
                done = apply_command(state, EndTurn(0))
                self.assertEqual((done.phase, done.halt.code, done.players[1].active.damage), (Phase.HALTED, TF1, 50))
                self.audited(done)
                self.assertEqual(A.HostedGame(state).submit(EndTurn(0), submitter=0).outcome, D.ACCEPTED)

    def super_formed(self, key, damage):
        state = board(key, 1, {"active": {"card": SUPER, "damage": damage, "poison": 10}}, {"active": dict(FIRED)})
        state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
        return answer(state, state.players[0].active.pokemon_id)

    def test_super_transform_still_stops(self):
        for key in (C.DEFAULT_SET, tr(159), tr(160)):
            with self.subTest(key=key[0]):
                state = apply_command(self.super_formed(key, 30), EndTurn(1))
                self.assertEqual(E.form_def(state, state.players[1].active).id, MOLTRES)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, UseAttack(0, 0))
                self.assertEqual(caught.exception.code, SV3)

    def test_both_owners_still_stop(self):
        """ファイヤーとメタモンが、どちらも使えるまま同時にきぜつする: 持ち主の違う 2 つ（P32）なので、今までどおり止まる。ファイヤーが「ねむり」なら、メタモンだけが使える。"""
        both = lambda key, asleep: board(key, 0, {"active": {"card": MOLTRES, "damage": 50, "poison": 10, **({"sleep": True} if asleep else {})}}, {"active": {"card": DITTO, "damage": 50, "poison": 10}})
        done = apply_command(both(tr(160), False), EndTurn(0))
        self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, "UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT"))
        state = apply_command(both(tr(160), True), EndTurn(0))
        while state.decision.kind != "post_knockout_power":
            state = self.restored(answer(state, state.decision.options[0]))
        self.assertEqual((state.decision.player, len(records(state, self.CONV))), (1, 1))
        done = self.restored(answer(self.restored(state), *state.decision.options))
        self.assertIn("return_to_hand", kinds(done))

    def test_two_powers_of_one_owner(self):
        """メタモンが「どく」、控えのファイヤーがくろこげマーカーで、同時にきぜつする: 持ち主が順番を選ぶ規約（P32）といっしょに使う。"""
        state = poisoned(tr(160), bench=[{"card": MOLTRES, "damage": 40, "markers": ["char"]}, H.CHANSEY])
        ditto, moltres = state.players[1].active.card, state.players[1].bench[0].card
        state = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), EndTurn(0))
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

    def test_earlier_paths_are_the_same(self):
        states = [T157.evolving(tr(n)) for n in (159, 160)]
        logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, T157.evolve(s)).log] for s in states]
        self.assertEqual(*logs)
        self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_finds_tampering(self):
        state, ditto = self.offered(struck(tr(160)), UseAttack(0, 0), 1)
        done = answer(state, ditto)
        at = lambda log: position(log, convention=self.CONV)
        energy = next(u for u in done.players[1].discard if u != ditto)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("card", lambda log: log[at(log)].update(card=energy)), ("element", lambda log: log[at(log)].update(element="other")),
                              ("removed", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))

    def test_audit_with_the_tower_after_a_retreat(self):
        """相手のにげたあとにファイヤーの姿になってきぜつしたメタモンの「ふしちょう」が［ポケモンタワー］で消えたとき: 規約（TR101 の経路 retreat）の記録ときぜつの記録の間に、消えた記録が入る。"""
        for key in (tr(159), tr(160)):
            with self.subTest(key=key):
                state = board(key, 0, {"active": {"card": H.CHANSEY, "energy": [H.FIRE]}, "bench": [{"card": MOLTRES}], "hand": [H.POKEMON_TOWER]}, {"active": {"card": DITTO, "damage": 60}})
                state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.POKEMON_TOWER)[0]))
                active = state.players[0].active
                state = apply_command(state, Retreat(0, tuple(active.energy), state.players[0].bench[0].card))
                log = kinds(state)
                at = log.index("discard_to_hand_suppressed")
                self.assertEqual((log[at - 1:at + 2], state.decision.kind), (["convention_applied", "discard_to_hand_suppressed", "knock_out"], "take_prize"))
                self.assertEqual(s2a_problems(state), [])

    def test_audit_from_the_start(self):
        """正式な対戦開始からの局: 「ほのおのかべ」2 回で、ファイヤーの姿のメタモンがきぜつする。使っても使わなくても、ログの監査に合う。"""
        g = Game((deck({MOLTRES: 4, H.CHANSEY: 4, H.FIRE: 30}), deck({DITTO: 4, H.CHANSEY: 4})), ((MOLTRES, H.FIRE, H.FIRE, H.FIRE), (DITTO, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR160@1")
        g.place(0, MOLTRES).place(1, DITTO, bench=(H.CHANSEY,)).start().attach(0, H.FIRE).end(2).attach(0, H.FIRE).end(2).attach(0, H.FIRE).do(UseAttack(0, 0)).end().do(UseAttack(0, 0)).answer()
        ditto = g.state.decision.options[0]
        self.assertEqual((g.state.decision.kind, g.state.cards[ditto].card_id, log_problems(g.state)), ("post_knockout_power", DITTO, []))
        for choices in ((ditto,), ()):
            with self.subTest(used=bool(choices)):
                done = answer(g.state, *choices)
                self.assertEqual((log_problems(done), s2a_problems(done)), ([], []))
                done = answer(done, done.decision.options[0])
                self.assertEqual((log_problems(done), s2a_problems(done)), ([], []))
        # 姿を写せなかったことにすると（「こんらん」だったなど）、答えが合わない: パワーを書きかえる
        done = answer(g.state, ditto)
        self.assertTrue(log_problems(rewritten(done, lambda log: log[position(log, kind="post_knockout_power_declared")].update(power=f"{DITTO}@power0"))))


if __name__ == "__main__":
    unittest.main()
