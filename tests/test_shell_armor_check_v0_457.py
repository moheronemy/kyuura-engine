"""v0.457（docs/shell-armor-check-v0.457.md）: 順に与えるダメージ（「だいらんとう」など）の中の［シェルアーマー］を使うかの決定。対戦ポケモンが受けるとき（v0.456 までは StateIntegrityError で断った）と、
「ひばしら」の控えへのダメージのとき（v0.456 までは内部エラー）も続けられる。新しい裁定はない（v0.119 の文書の 3.1 節のとおり、受けるたびに持ち主が選ぶ）。"""

from __future__ import annotations

import dataclasses
import pickle
import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine.decisions import DAMAGE_OPTION
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems

HD, TL, W, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIRE
SHELL, URSARING, TEDDIURSA = "GD2-007", "neo4-096", "neo1-066"  # カスミのパルシェン・わるいリングマ
SET = "CS-KYUURA-PLAY-TR137@1"


def definition(card):
    return H.load_card_pool().get(card)


def below(card):
    """進化の重なり（下から）。"""
    name = definition(card).evolves_from
    if name is None:
        return []
    under = next(i for i, d in sorted(H.load_card_pool().definitions.items()) if d.name_ja == name and d.supported)
    return below(under) + [under]


def mon(card, **extra):
    stack = below(card)
    return {"card": card, **({"evolved_from": stack} if stack else {}), **extra}


def board(attacker, active, bench=(), own=()):
    return H.build_test_state([{"active": attacker, "bench": list(own) or [H.CHANSEY], "deck": [W] * 8}, {"active": active, "bench": list(bench) or [H.CHANSEY], "deck": [W] * 8}], turn_number=7)


def frenzy(state, *coins):
    return apply_command(H.with_coin_results(state, *coins), UseAttack(0, 1))


def answer(state, choices):
    d = state.decision
    new = apply_command(state, ResolveDecision(d.player, d.id, tuple(choices)))
    assert check_invariants(new) == []
    return new


def damages(state):
    return [(e["player"], e["amount"], e.get("target", "opponent_active")) for e in state.log if e["kind"] == "damage"]


class BattleFrenzyTest(unittest.TestCase):
    def test_natural_game(self):
        """正式な対戦開始からの局で、対戦ポケモンのパルシェンが「だいらんとう」を受ける。使えば 10、使わなければ 20。ログの監査に通る。"""
        shellder = below(SHELL)[0]
        teddy = below(URSARING)[0]
        g = Game((deck({teddy: 4, URSARING: 4}), deck({shellder: 4, SHELL: 4})), ((teddy, URSARING, W, W), (shellder, SHELL)), conventions=SET)
        g.place(0, teddy).place(1, shellder).start().attach(0).end().end().evolve(0, URSARING).attach(0).end().evolve(1, SHELL).end()
        state = frenzy(g.state, HD, TL)
        self.assertEqual((state.decision.kind, state.decision.player), (DAMAGE_OPTION, 1))
        for choices, amount in ((state.decision.options, 10), ((), 20)):
            with self.subTest(amount=amount):
                new = answer(state, choices)
                self.assertEqual((damages(new), log_problems(new)), ([(1, amount, "opponent_active")], []))

    def test_every_place(self):
        """相手の対戦ポケモン・相手の控え・自分の控えの順に、それぞれの持ち主が選ぶ。途中で保存して再開しても同じ。"""
        state = frenzy(board(mon(URSARING, energy=[W, W]), mon(SHELL), [mon(SHELL)], own=[mon(SHELL)]), HD, HD, HD, HD)
        asked = []
        while state.decision is not None and state.decision.kind == DAMAGE_OPTION:
            asked.append(state.decision.player)
            choices = state.decision.options if len(asked) != 2 else ()
            resumed = answer(pickle.loads(pickle.dumps(state)), choices)
            state = answer(state, choices)
            self.assertEqual(damages(resumed), damages(state))
        self.assertEqual(asked, [1, 1, 0])
        self.assertEqual(damages(state), [(1, 10, "opponent_active"), (1, 20, "opponent_bench"), (0, 20, "self"), (0, 10, "self_bench")])

    def test_wrong_places_are_still_rejected(self):
        """続きの情報の受けるものと、場のポケモンの位置が合わなければ、今までどおり正しくない状態。"""
        state = frenzy(board(mon(URSARING, energy=[W, W]), mon(SHELL), [mon(SHELL)]), HD, HD, TL, TL)
        self.assertEqual(check_invariants(state), [])
        d = state.decision
        entries, after, record = d.context_value("bench_guard")
        for target, pid in (("opponent_bench", entries[0][1]), ("self", entries[0][1]), ("opponent_active", entries[1][1]), ("elsewhere", entries[0][1]), ("opponent_active", 999)):
            changed = (((target, pid, *entries[0][2:]), *entries[1:]), after, record)
            bad = state.clone()
            bad.decision = dataclasses.replace(d, context=tuple((k, changed if k == "bench_guard" else v) for k, v in d.context))
            with self.subTest(target=target, pid=pid):
                self.assertIn("ではない", " ".join(check_invariants(bad)))


class OtherAttacksTest(unittest.TestCase):
    def finish(self, state, use):
        """［シェルアーマー］に ``use`` で答え、ほかの決定は最初の答えを選ぶ。［シェルアーマー］を聞いた数と、終わりの状態。"""
        asked = 0
        while state.decision is not None and state.decision.kind in (DAMAGE_OPTION, "discard_energy", "select_pokemon"):
            option = state.decision.kind == DAMAGE_OPTION
            asked += option
            state = answer(state, state.decision.options[:1] if use or not option else ())
        return asked, state

    def test_flame_pillar_on_the_bench(self):
        """「ひばしら」・「かえんだん」: エネルギーをトラッシュして選んだ控えのパルシェンへのダメージ。"""
        for card, amount in (("PMCG4-014", 10), ("neo4-023", 20)):
            index = next(i for i, a in enumerate(definition(card).attacks) if a.name_ja in ("ひばしら", "かえんだん"))
            for use in (True, False):
                with self.subTest(card=card, use=use):
                    state = board(mon(card, energy=[F] * 4), H.CHANSEY, [mon(SHELL)])
                    asked, state = self.finish(apply_command(state, UseAttack(0, index)), use)
                    self.assertEqual((asked, state.players[1].bench[0].damage), (1, amount - 10 * use))


if __name__ == "__main__":
    unittest.main()
