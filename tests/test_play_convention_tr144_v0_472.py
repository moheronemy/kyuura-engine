"""v0.472（docs/play-convention-tr144-v0.472.md）: ［ガスのからだ］の最大 HP がトレーナー・「にげる」で下がってダメージ以下になったポケモンを、使い終わったすぐあとに「きぜつ」させる（MH1）プレイ用の続行規約
PC-HP-POWER-WEAKENED-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR144@1。v0.434 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine.effects import max_hp
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr106_v0_407 as T106
from tests import test_play_convention_tr112_v0_418 as T112
from tests import test_play_convention_tr125_v0_434 as T125
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

MH1, P, W = T112.MH1, H.PSYCHIC, H.WATER
GASTLY, ABRA = "PMCG6-049", "PMCG6-043"  # ナツメのゴース（HP 40。［ガスのからだ］）・ナツメのケーシィ
SABRINA, REMOVAL, SUPER_REMOVAL, GOOP, SUPER_POTION, CIRCULATE = "PMCG6-098", "PMCG1-070", "PMCG1-088", "PMCG4-056", "PMCG1-075", "PMCG5-067"
knocked = T112.knocked


def ghost(damage=50, count=2, **extra):
    return {"card": GASTLY, "energy": [P] * count, "damage": damage, **extra}


def board(key, card=None, *, mine=None, theirs=None, bench=({"card": ABRA, "energy": [W]}, H.CHANSEY), their_bench=(H.CHANSEY,)):
    mine = ghost() if mine is None else mine
    state = H.build_test_state([{"active": mine, "bench": list(bench), "hand": [card] if card else [], "deck": [W] * 9},
                                {"active": theirs or {"card": H.CHANSEY, "energy": [W, W]}, "bench": list(their_bench), "deck": [W] * 9}], turn_number=7)
    return under(state, key)


def play(state):
    return PlayTrainer(0, state.players[0].hand[0])


def run(state, *, last=None):
    """トレーナーを使い、決定には、ゴースかその「超」エネルギーを先に選んで答える。「いいきずぐすり」の数は ``last``。サイドの決定の前で止まる。"""
    state = apply_command(state, play(state)) if state.players[0].hand else state
    while state.decision is not None and state.decision.resume == "trainer":
        d = state.decision
        gastly = [p for side in state.players for p in side.in_play() if state.cards[p.card].card_id == GASTLY]
        wanted = [p.pokemon_id for p in gastly] + [u for p in gastly for u in p.energy]
        blocked = set(d.context_value("unresolved_choices", ()) or ())
        order = sorted((o for o in d.options if o not in blocked), key=lambda o: o not in wanted)
        if d.kind == "select_counter_count":
            order = [last]
        state = apply_command(state, ResolveDecision(d.player, d.id, tuple(order[:max(1, d.min_choices)])))
    return state


OTHERS = {"theirs": ghost(), "mine": {"card": H.CHANSEY, "energy": [W, W]}}


class HpPowerKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 144, "0.472.0", "PC-HP-POWER-WEAKENED-KNOCKOUT", (MH1,), T125.ReactionSwitchKnockoutTest.CONV
    PATHS = (*T125.ReactionSwitchKnockoutTest.PATHS, "hp_power_trainer", "hp_power_retreat")
    DOC, SHEET, CARDS = "play-convention-tr144-v0.472", "play-stop-decision-sheet-v0.470.md", (GASTLY, SABRINA, REMOVAL)

    def flee(self, state):
        p = state.players[0]
        return Retreat(0, tuple(p.active.energy[:1]), p.bench[0].card)

    def stops(self):
        retreating = lambda key: board(key, mine=ghost())
        goop = lambda key: board(key, GOOP)
        return [("goop", goop, play(goop(tr(144))), MH1), ("retreat", retreating, self.flee(retreating(tr(144))), MH1)]

    def test_knocked_out_after_the_trainer(self):
        for name, card, options, owner in (("sabrina", SABRINA, {}, 0), ("removal", REMOVAL, OTHERS, 1), ("super_removal", SUPER_REMOVAL, OTHERS, 1), ("goop", GOOP, {}, 0), ("goop_theirs", GOOP, OTHERS, 1),
                                           ("circulate", CIRCULATE, {}, 0), ("potion", SUPER_POTION, {}, 0)):
            with self.subTest(name=name):
                done = run(board(tr(144), card, **options), last=0)
                self.assertEqual([k[:3] for k in knocked(done)], [(owner, GASTLY, "trainer")])
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "target_owner", "element")], [0, owner, "hp_power_trainer"])
                self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1 - owner))
                self.audited(done)
                after = T112.finish(done)
                self.assertEqual((after.phase, after.current_player, len(after.players[1 - owner].prizes)), (Phase.MAIN, 0, 5))
                self.audited(after)

    def test_sabrina_moves_the_energy_first(self):
        done = run(board(tr(144), SABRINA))
        self.assertEqual([len(p.energy) for p in done.players[0].bench if done.cards[p.card].card_id == ABRA], [3])

    def test_bench_and_both_players(self):
        for name, options, expected in (("bench", {"mine": H.CHANSEY, "bench": (ghost(), ABRA)}, [0]), ("both", {"theirs": ghost()}, [0, 1])):
            with self.subTest(name=name):
                done = run(board(tr(144), GOOP, **options))
                self.assertEqual(sorted(k[0] for k in knocked(done)), expected)
                self.assertEqual(len(records(done, self.CONV)), len(expected))
                self.audited(done)
                self.assertIs(T112.finish(done).phase, Phase.MAIN)

    def test_healed_before_the_end(self):
        """「いいきずぐすり」: 使い終わったときのダメージで見る。同じ番のあとの操作で下がるのは、別の判定。"""
        for removed, falls in ((0, True), (1, True), (2, False), (4, False)):
            with self.subTest(removed=removed):
                state = board(tr(144), SUPER_POTION, mine=ghost(count=3, damage=60))  # 最大HP 70 → 60
                asked = apply_command(state, play(state))
                while asked.decision.kind != "select_counter_count":
                    self.audited(asked)
                    asked = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
                self.audited(asked)  # 使い終わるまでは、HP 以上のダメージのまま場にいる
                self.assertEqual(max_hp(asked, asked.players[0].active), 60)
                done = apply_command(asked, ResolveDecision(0, asked.decision.id, (removed,)))
                self.assertEqual((len(knocked(done)) == 1), removed == 0)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.audited(done)

    def test_later_drop_in_the_same_turn(self):
        state = under(H.build_test_state([{"active": ghost(count=3, damage=60), "bench": [ABRA], "hand": [SUPER_POTION, GOOP], "deck": [W] * 9}, {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 9}],
                                         turn_number=7), tr(144))
        state = apply_command(state, play(state))
        for choice in (None, None, 1):  # 60 → 50。最大HP は 60
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1] if choice is None else (choice,)))
        self.assertEqual((knocked(state), state.players[0].active.damage), ([], 50))
        done = apply_command(state, play(state))
        self.assertEqual((len(knocked(done)), len(records(done, self.CONV))), (1, 2))
        self.audited(done)

    def test_other_cases_are_unchanged(self):
        for name, card, options in (("sabrina", SABRINA, {"mine": ghost(30)}), ("goop", GOOP, {"mine": ghost(30)}), ("removal", REMOVAL, {**OTHERS, "theirs": ghost(40)}), ("none", GOOP, {"mine": H.CHANSEY})):
            with self.subTest(name=name):
                done = [run(board(tr(n), card, **options)) for n in (143, 144)]
                self.assertEqual(*[[dict(e) for e in state.log] for state in done])
                self.assertEqual(records(done[1], self.CONV), [])

    def test_retreat(self):
        state = board(tr(144))
        done = apply_command(state, self.flee(state))
        self.assertEqual([k[:3] for k in knocked(done)], [(0, GASTLY, "retreat")])
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "target_owner", "element")], [0, 0, "hp_power_retreat"])
        self.audited(done)
        after = T112.finish(done)
        self.assertEqual((after.phase, after.current_player, len(after.players[1].prizes)), (Phase.MAIN, 0, 5))
        self.audited(after)

    def test_retreats_that_still_stop(self):
        for name, options in (("confused", {"mine": ghost(confusion=True)}), ("trap", {"theirs": T112.TRAP}), ("spikes", {"theirs": H.CHANSEY, "their_bench": (T112.SPIKER,), "bench": ({"card": H.RATTATA, "damage": 20},)})):
            with self.subTest(name=name):
                state = board(tr(144), **options)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, self.flee(state))
                self.assertEqual(caught.exception.code, MH1)

    def test_earlier_paths_are_the_same(self):
        boards = {**{name: (build, command) for name, (build, command, _) in T125.ReactionSwitchKnockoutTest.boards(self).items()}, **T112.LeftActiveKnockoutTest.boards(self),
                  "stadium": (lambda key: T106.ready(key, theirs=50), T106.play)}
        for name, (build, command) in boards.items():
            with self.subTest(name=name):
                logs = []
                for n in (143, 144):
                    state = build(tr(n))
                    done = T112.finish(apply_command(state, command(state)))
                    self.audited(done)
                    logs.append([{k: v for k, v in e.items() if k != "convention"} for e in done.log])
                self.assertEqual(*logs)
                self.assertTrue(any(e["kind"] == "convention_applied" for e in logs[1]))

    def game(self):
        """正式な対戦開始からの局: 「超」をつけたゴースが、相手のコラッタの「かみつく」を受けたあと、相手の「エネルギー・リムーブ」で最大HP が下がる。"""
        g = Game((deck({GASTLY: 4, P: 20, H.CHANSEY: 4}), deck({H.RATTATA: 4, REMOVAL: 4})), ((GASTLY, P, P, H.CHANSEY), (H.RATTATA, W, REMOVAL)), conventions="CS-KYUURA-PLAY-TR144@1")
        g.place(0, GASTLY, (H.CHANSEY,)).place(1, H.RATTATA).start().attach(0, P).end().attach(1, W)
        while g.active(0).damage < 40:
            g.do(UseAttack(1, 0)).end()
        g.trainer(1, REMOVAL)
        return g.answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(([k[:3] for k in knocked(done)], len(records(done, self.CONV))), ([(0, GASTLY, "trainer")], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        flee = board(tr(144))
        for name, done in (("trainer", T112.finish(run(board(tr(144), SABRINA)))), ("retreat", T112.finish(apply_command(flee, self.flee(flee))))):
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=1)), ("element", edit(element="hp_power_trainer" if name == "retreat" else "hp_power_retreat")), ("card", edit(card=1)),
                                  ("not_knocked", lambda log: log.pop(position(log, kind="knock_out"))), ("timing", lambda log: log[position(log, kind="knock_out")].update(timing="power")),
                                  ("survivor", edit(pokemon_id=done.players[0].active.pokemon_id)), ("twice", lambda log: log.insert(position(log, convention=self.CONV), dict(log[position(log, convention=self.CONV)])))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
