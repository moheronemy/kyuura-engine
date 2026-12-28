"""v0.535（docs/pokemon-check-order-v0.535.md）: ポケモンチェックの 1 の「指示されたこと」で、ダメージ（悪エネルギー・くろこげマーカー）ときのみの順番で結果が変わるとき、番を終えたプレイヤーに順番を聞く
（公式ルール 2000.02.14版 p.323。どの規約集合でも同じ動作）。"""

from __future__ import annotations

import unittest
from dataclasses import replace

from kyuura_engine import AttachEnergy, EndTurn, Phase, PlayTrainer, ResolveDecision, UnsupportedError, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import BENCH_GUARD, REACTION_ORDER
from kyuura_engine.legal_actions import ActionHost
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import test_bench_guard_entry_v0_371 as T371
from tests.audit_games import Game, deck
from tests.convention_checks import snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, DK = H.WATER, H.DARKNESS_ENERGY_NEO1
BERRY, GOLD = "neo1-073", "neo1-079"
BY1 = "UNRESOLVED_POKEMON_CHECK_BERRY_ORDER"
SIDE = {"deck": [W] * 12, "prizes": [W] * 3}
DAMAGE, TOOL = 0, 1


def holder(damage, *, card=H.CHANSEY, energy=(DK,), tool=BERRY, **extra):
    return {"card": card, "damage": damage, "energy": list(energy), "trainers": [(tool, None)], **extra}


def board(active=H.CHANSEY, bench=(H.RATTATA,), *, theirs=H.CHANSEY, their_bench=(H.RATTATA,), key=C.DEFAULT_SET):
    return under(H.build_test_state([{**SIDE, "active": active, "bench": list(bench)}, {**SIDE, "active": theirs, "bench": list(their_bench)}], turn_number=7), key)


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


class PokemonCheckOrderTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def asked(self, state):
        mid = apply_command(state, EndTurn(0))
        self.assertEqual((mid.phase, mid.decision.kind, mid.decision.options, mid.decision.min_choices, mid.decision.max_choices), (Phase.DECISION, REACTION_ORDER, (0, 1), 1, 1))
        self.audited(mid)
        return mid

    def test_order_changes_the_result(self):
        """10 + 10 = 20 なら、ダメージが先できのみがはたらいて 0。きのみが先なら、条件を満たさないので 20 のまま、きのみは残る。"""
        for key in (C.DEFAULT_SET, tr(150)):
            for theirs in (False, True):
                for first, damage, tools in ((DAMAGE, 0, 0), (TOOL, 20, 1)):
                    with self.subTest(key=key[0], theirs=theirs, first=first):
                        mid = self.asked(board(theirs=holder(10), key=key) if theirs else board(holder(10), key=key))
                        self.assertEqual(mid.decision.player, 0)  # 相手のポケモンのきのみでも、番を終えたプレイヤーが決める
                        done = answer(mid, first)
                        target = done.players[int(theirs)].active
                        self.assertEqual((done.phase, done.current_player, target.damage, len(target.trainers)), (Phase.MAIN, 1, damage, tools))
                        self.audited(done)

    def test_not_asked_when_the_result_is_the_same(self):
        for name, spec, damage in (("not_reached", holder(0), 10), ("already", holder(30), 20), ("no_damage", holder(30, energy=(W,)), 10)):
            with self.subTest(name=name):
                done = apply_command(board(spec), EndTurn(0))
                self.assertEqual((done.phase, done.players[0].active.damage), (Phase.MAIN, damage))
                self.audited(done)

    def test_each_berry_is_asked(self):
        state = board(holder(10), (holder(10),))
        for choices, expected in (((0, 0), (0, 0)), ((0, 1), (0, 20)), ((1, 0), (20, 0)), ((1, 1), (20, 20))):
            with self.subTest(choices=choices):
                mid = self.asked(state)
                mid = answer(mid, choices[0])
                self.assertEqual(mid.decision.kind, REACTION_ORDER)
                self.audited(mid)
                done = answer(mid, choices[1])
                self.assertEqual((done.players[0].active.damage, done.players[0].bench[0].damage), expected)
                self.audited(done)

    def test_reaching_hp_before_the_berry_is_by1(self):
        """途中で HP に届いてからきのみで回復する順番は、きぜつの時点が決まらない（BY1）。その答えだけを断る。"""
        mid = self.asked(board(holder(30, card=H.PONYTA, tool=GOLD)))  # HP 40
        self.assertEqual((mid.decision.context_value("unresolved_choices"), mid.decision.context_value("unresolved_code")), ((DAMAGE,), BY1))
        with self.assertRaises(UnsupportedError) as caught:
            answer(mid, DAMAGE)
        self.assertEqual(caught.exception.code, BY1)
        done = answer(mid, TOOL)
        self.assertEqual([e["kind"] for e in done.log if e["kind"] in ("darkness_energy_damage", "knock_out", "tool_heal")], ["darkness_energy_damage", "knock_out"])
        self.audited(done)

    def test_guard_after_the_order(self):
        """順番を聞いてから、［ベンチガード］を聞く。かわりに受けたサイドンのきのみの順番も聞く。"""
        rhydon = {**T371.RHYDON, "damage": 10, "trainers": [(BERRY, None)]}
        mid = self.asked(board(bench=({"card": H.RATTATA, "energy": [DK]}, rhydon)))
        for first, use, expected in ((DAMAGE, True, [0, 0]), (TOOL, True, [0, 20]), (DAMAGE, False, [10, 10]), (TOOL, False, [10, 10])):
            with self.subTest(first=first, use=use):
                guard = answer(mid, first)
                self.assertEqual(guard.decision.kind, BENCH_GUARD)
                self.audited(guard)
                done = answer(guard, *(guard.decision.options if use else ()))
                self.assertEqual((done.phase, [p.damage for p in done.players[0].bench]), (Phase.MAIN, expected))
                self.audited(done)

    def test_what_the_player_sees(self):
        """決めるプレイヤーには、答えの意味（ダメージが先か、どのポケモンのどのきのみが先か）が見える。相手には選べるものを見せない。"""
        mid = self.asked(board(holder(10)))
        active = mid.players[0].active
        self.assertEqual([o["first"] for o in observe(mid, 0)["decision"]["options"]],
                         [{"kind": "damage"}, {"kind": "tool", "pokemon_id": active.pokemon_id, "card_id": BERRY}])
        self.assertNotIn("options", observe(mid, 1)["decision"])

    def test_action_host(self):
        host = ActionHost.from_state(board(holder(10), key=tr(150)))
        for kind in ("end_turn", "answer_decision"):
            actor = host.session(0)
            resp = actor.candidates()
            c = next(c for c in resp["candidates"] if c["kind"] == kind)
            stages = actor.inputs(resp["game"], resp["revision"], c["id"])["stages"]
            actor.submit(resp["game"], resp["revision"], c["id"], [stages[0]["options"][1]["id"]] if stages else [])
        self.assertEqual(host.game.state.players[0].active.damage, 20)

    def test_waiting_decision_is_checked(self):
        mid = self.asked(board(holder(10)))
        item = mid.decision.context_value("reaction")
        for label, change in (("options", {"options": (0, 1, 2)}), ("player", {"player": 1}), ("question", {"context": (("reaction", (item[0], ("order", 99, 0, 1), ())),)}),
                              ("answered", {"context": (("reaction", (*item[:2], (("order", item[1][1], (0,)),))),)})):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = replace(bad.decision, **change)
                self.assertNotEqual(check_invariants(bad), [])

    def test_from_the_start(self):
        """正式な対戦開始からの局: 悪エネルギーときのみをつけたポケモンで番を終える。1 回めの後は 10、2 回めに順番を聞く。"""
        for first, damage in ((DAMAGE, 0), (TOOL, 20)):
            g = Game((deck({H.CHANSEY: 4, DK: 4, BERRY: 4}), deck({H.CHANSEY: 4})), ((H.CHANSEY, DK, BERRY), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR150@1")
            g.place(0, H.CHANSEY).place(1, H.CHANSEY).start().end(2)
            g.do(AttachEnergy(0, g.uid(0, DK), g.state.players[0].active.card)).do(PlayTrainer(0, g.uid(0, BERRY)))
            g.answer(g.state.decision.options).end()
            self.assertEqual(g.state.players[0].active.damage, 10)
            g.end()
            self.assertEqual((g.state.decision.kind, g.state.decision.player), (REACTION_ORDER, 1))
            done = g.answer((first,)).state
            self.assertEqual(done.players[0].active.damage, damage)
            self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
