"""v0.538（docs/char-coin-order-v0.538.md）: ポケモンチェックの 1 で、両方のプレイヤーがくろこげマーカーのコインを投げるとき、どちらの場から投げるかを、番を終えたプレイヤーに聞く
（公式ルール 2000.02.14版 p.323。どの規約集合でも同じ動作）。"""

from __future__ import annotations

import copy
import unittest
from dataclasses import replace
from types import MappingProxyType

from kyuura_engine import CoinSide, EndTurn, Phase, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import BENCH_GUARD, REACTION_ORDER
from kyuura_engine.legal_actions import ActionHost
from kyuura_engine.observation import observe
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests import test_bench_guard_entry_v0_371 as T371
from tests.convention_checks import snap, tr, under
from tests.helpers import with_coin_results
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, DK, BERRY = H.WATER, H.DARKNESS_ENERGY_NEO1, "neo1-073"
SIDE = {"deck": [W] * 12, "prizes": [W] * 3}
KEYS = (C.DEFAULT_SET, tr(150), tr(151))
HD, TL = CoinSide.HEADS, CoinSide.TAILS
OWN, OTHER = 0, 1
CODE = "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER"


def char(card=H.CHANSEY, **extra):
    return {"card": card, "markers": [MARKER_CHAR], **extra}


def board(active=char(), bench=(), *, theirs=char(), their_bench=(), key=C.DEFAULT_SET, turn=7, seed=1):
    return under(H.build_test_state([{**SIDE, "active": active, "bench": list(bench)}, {**SIDE, "active": theirs, "bench": list(their_bench)}],
                                    turn_number=turn, current_player=(turn + 1) % 2, seed=seed), key)


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


def flips(state):
    return [(e["player"], e["pokemon_id"], e["result"]) for e in state.log if e["kind"] == "char_check"]


class CharCoinOrderTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def asked(self, state):
        player = state.current_player
        mid = apply_command(state, EndTurn(player))
        self.assertEqual((mid.phase, mid.decision.kind, mid.decision.player, mid.decision.options, mid.decision.min_choices, mid.decision.max_choices),
                         (Phase.DECISION, REACTION_ORDER, player, (0, 1), 1, 1))
        self.assertEqual(mid.decision.context_value("reaction")[1][0], "sides")
        self.assertEqual(flips(mid), [])  # コインの前に聞く
        self.audited(mid)
        return mid

    def test_the_chosen_side_flips_first(self):
        """最初のコイン（うら）が、選んだ場のポケモンに当たる。どちらのプレイヤーの番の終わりでも、番を終えたプレイヤーが決める。"""
        for key in KEYS:
            for turn in (7, 8):
                ending = (turn + 1) % 2
                for value, order in ((OWN, (ending, 1 - ending)), (OTHER, (1 - ending, ending))):
                    with self.subTest(key=key[0], turn=turn, value=value):
                        done = answer(self.asked(with_coin_results(board(key=key, turn=turn), TL, HD)), value)
                        self.assertEqual([(p, r) for p, _, r in flips(done)], [(order[0], "tails"), (order[1], "heads")])
                        self.assertEqual((done.players[order[0]].active.damage, done.players[order[1]].active.damage), (20, 0))
                        self.assertEqual((done.phase, done.current_player), (Phase.MAIN, 1 - ending))
                        self.assertFalse(any(e["kind"] == "convention_applied" for e in done.log))
                        self.audited(done)

    def test_each_side_stays_together(self):
        """1 人のプレイヤーのコインは、今までどおりバトル場 → ベンチの順に続けて投げる。"""
        state = board(bench=(char(H.RATTATA),), their_bench=(H.RATTATA, char(H.RATTATA)))
        ids = [[p.pokemon_id for p in (side.active, *side.bench) if p.markers] for side in state.players]
        for value, order in ((OWN, (0, 1)), (OTHER, (1, 0))):
            done = answer(self.asked(state), value)
            self.assertEqual([(p, i) for p, i, _ in flips(done)], [(p, i) for p in order for i in ids[p]])
            self.audited(done)

    def test_not_asked_when_one_player_flips(self):
        for state in (board(theirs=H.CHANSEY, bench=(char(H.RATTATA),)), board(H.CHANSEY)):
            done = apply_command(state, EndTurn(0))
            self.assertIs(done.phase, Phase.MAIN)
            self.audited(done)

    def test_asked_after_the_other_questions(self):
        """きのみの順番 → ［ベンチガード］ → コインを投げる場の順に聞く。"""
        state = board({"card": H.CHANSEY, "damage": 10, "energy": [DK], "trainers": [(BERRY, None)], "markers": [MARKER_CHAR]}, ({"card": H.RATTATA, "energy": [DK]}, T371.RHYDON))
        mid = apply_command(state, EndTurn(0))
        seen = []
        while mid.phase is Phase.DECISION:
            seen.append((mid.decision.kind, mid.decision.context_value("reaction")[1][0]))
            self.audited(mid)
            mid = answer(mid, *((1,) if mid.decision.kind == REACTION_ORDER else mid.decision.options))
        self.assertEqual(seen, [(REACTION_ORDER, "order"), (BENCH_GUARD, "guard"), (REACTION_ORDER, "sides")])
        self.assertEqual([p for p, _, _ in flips(mid)], [1, 0])
        self.assertEqual([p.damage for p in mid.players[0].bench], [0, 10])
        self.audited(mid)

    def test_stops_do_not_depend_on_the_order(self):
        """どちらの順番でも同じように止まる場面（両方のきぜつの組・コインの上限）では、聞かずに、コインの前に止める。"""
        knocked = board(char(H.RATTATA, damage=20), theirs=char(H.RATTATA, damage=20))
        many = board(bench=[char(H.RATTATA)] * 3, their_bench=[char(H.RATTATA)] * 3)
        for state, code in ((knocked, "UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT"), (many, "UNSUPPORTED_POKEMON_CHECK_CHAR_COINS")):
            with self.subTest(code=code):
                done = apply_command(state, EndTurn(0))
                self.assertEqual((done.phase, done.halt.code, flips(done)), (Phase.HALTED, code, []))
                self.audited(done)

    def test_what_the_player_sees(self):
        for turn in (7, 8):
            mid = self.asked(board(turn=turn))
            ending = mid.decision.player
            self.assertEqual([o["first"] for o in observe(mid, ending)["decision"]["options"]], [{"kind": "char_coins", "owner": ending}, {"kind": "char_coins", "owner": 1 - ending}])
            self.assertNotIn("options", observe(mid, 1 - ending)["decision"])

    def test_action_host(self):
        host = ActionHost.from_state(board(key=tr(151)))
        for kind in ("end_turn", "answer_decision"):
            actor = host.session(0)
            resp = actor.candidates()
            c = next(c for c in resp["candidates"] if c["kind"] == kind)
            stages = actor.inputs(resp["game"], resp["revision"], c["id"])["stages"]
            actor.submit(resp["game"], resp["revision"], c["id"], [stages[0]["options"][1]["id"]] if stages else [])
        self.assertEqual([p for p, _, _ in flips(host.game.state)], [1, 0])

    def test_waiting_decision_is_checked(self):
        mid = self.asked(board())
        item = mid.decision.context_value("reaction")
        for label, change in (("options", {"options": (0,)}), ("player", {"player": 1}), ("question", {"context": (("reaction", (item[0], ("sides", 0, 1, 0), ())),)}),
                              ("answered", {"context": (("reaction", (*item[:2], (("sides", 0, (0,)),))),)})):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = replace(bad.decision, **change)
                self.assertNotEqual(check_invariants(bad), [])

    def test_audit_detects_mixed_sides(self):
        done = answer(self.asked(board(bench=(char(H.RATTATA),))), OWN)
        self.assertEqual([p for p, _, _ in flips(done)], [0, 0, 1])
        log = [dict(e) for e in done.log]
        checks = [k for k, e in enumerate(log) if e["kind"] == "char_check"]
        log[checks[1]], log[checks[2]] = log[checks[2]], log[checks[1]]
        bad = copy.copy(done)
        bad.log = tuple(MappingProxyType(e) for e in log)
        self.assertTrue(any("char_check" in p for p in s2a_problems(bad) + log_problems(bad)))

    def test_the_old_convention_is_unchanged(self):
        """続行規約 PC-CHECK-SIDE-ORDER@1 の内容（照合値）は変えない。両方のねむりのコインには、今までどおりはたらく。"""
        self.assertIn(CODE, C.CONVENTIONS[(C.SIDE_ORDER_ID, 1)].scenes)
        done = apply_command(board({"card": H.CHANSEY, "sleep": True}, theirs={"card": H.CHANSEY, "sleep": True}, key=tr(151)), EndTurn(0))
        self.assertEqual([e["scene"] for e in done.log if e["kind"] == "convention_applied"], ["UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER"])


if __name__ == "__main__":
    unittest.main()
