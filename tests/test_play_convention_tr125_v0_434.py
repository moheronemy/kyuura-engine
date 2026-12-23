"""v0.434（docs/play-convention-tr125-v0.434.md）: ［いなびかり］・［つるでひっぱる］で控えにもどって最大HP が下がったポケモンを、同じ時点の反応がすべて終わってから「きぜつ」させる（MH1）プレイ用の
続行規約 PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR125@1。v0.418 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, Phase, ResolveDecision, Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_play_convention_tr106_v0_407 as T106
from tests import test_play_convention_tr112_v0_418 as T112
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

MH1, DITTO, RAIKOU, IVYSAUR = T112.MH1, T112.DITTO, T112.LIGHTNING_BURST, "PRN-039"  # ライコウ［いなびかり］・わるいフシギソウ［つるでひっぱる］
POOL = load_card_pool().definitions
IVY = {"card": IVYSAUR, "energy": [H.GRASS, H.GRASS], "evolved_from": next(i for i, d in sorted(POOL.items()) if d.name_ja == POOL[IVYSAUR].evolves_from and d.supported)}
grown, knocked, finish = T112.grown, T112.knocked, T112.finish


def burst(key, damage=60):
    return grown(key, damage, me=1, other=RAIKOU, hands=((), (H.LIGHTNING,)))


def attach(state):
    return AttachEnergy(1, H.uids(state, 1, "hand", H.LIGHTNING)[0], state.players[1].active.card)


def vine(key, damage=60, mine=H.RATTATA, bench_damage=0):
    """わるいフシギソウの番。``mine`` は、プレイヤー 0（キョウのメタモンの持ち主）の控え。"""
    state = grown(key, damage, me=1, other=IVY, bench=mine)
    state.players[1].bench[0].damage = bench_damage
    return state


def leave(state):
    p = state.players[1]
    return Retreat(1, tuple(p.active.energy[:2]), p.bench[0].card)


def choose(state, index=0):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, (state.decision.options[index],)))


class ReactionSwitchKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 125, "0.434.0", "PC-REACTION-SWITCH-MAX-HP-KNOCKOUT", (MH1,), T112.LeftActiveKnockoutTest.CONV
    PATHS = (*T112.LeftActiveKnockoutTest.PATHS, "left_active_reaction")
    DOC, SHEET, CARDS = "play-convention-tr125-v0.434", "play-stop-decision-sheet-v0.426.md", (DITTO, RAIKOU, IVYSAUR)

    def boards(self):
        return {"burst": (burst, attach, "energy"), "vine": (vine, leave, "retreat")}

    def stops(self):
        return [(name, build, command(build(tr(125))), MH1) for name, (build, command, _) in self.boards().items()]

    def test_knocked_out_after_the_reactions(self):
        for name, (build, command, timing) in self.boards().items():
            with self.subTest(name=name):
                state = build(tr(125))
                ditto = state.players[0].active
                asked = apply_command(state, command(state))
                self.assertEqual((asked.decision.kind, asked.decision.player, knocked(asked)), ("select_pokemon", 0, []))
                self.audited(asked)
                done = choose(asked)
                self.assertEqual(knocked(done), [(0, DITTO, timing, False)])
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "pokemon_id", "target_owner", "element")], [1, ditto.pokemon_id, 0, "left_active_reaction"])
                self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
                self.audited(done)
                after = finish(done)
                self.assertEqual((after.phase, after.current_player, len(after.players[1].prizes), after.players[0].bench), (Phase.MAIN, 1, 5, []))
                self.audited(after)

    def test_spikes_in_either_order(self):
        """控えから出たポケモンへの［まきびし］が同じ時点に起こる: どちらを先にしても、両方が終わってからきぜつする。"""
        for index in (0, 1):
            with self.subTest(index=index):
                state = vine(tr(125), mine=T112.SPIKER)
                state = apply_command(state, leave(state))
                self.assertEqual(state.decision.kind, "reaction_order")
                state = choose(state, index)
                if state.decision.kind == "select_pokemon":
                    state = choose(state)
                self.audited(state)
                self.assertEqual((knocked(state), state.players[1].active.damage), ([(0, DITTO, "retreat", False)], 10))
                last = [e["kind"] for e in state.log if e["kind"] in ("spikes_damage", "switch", "knock_out")]
                self.assertEqual((last[-1], sorted(last[-3:-1])), ("knock_out", ["spikes_damage", "switch"]))

    def test_other_damage_still_stops(self):
        """［おとしあな］が重なる・出たポケモンが［まきびし］できぜつする「にげる」は止まる。"""
        for name, options in (("trap", {"mine": T112.TRAP}), ("spikes", {"mine": T112.SPIKER, "bench_damage": 20})):
            with self.subTest(name=name):
                state = vine(tr(125), **options)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, leave(state))
                self.assertEqual(caught.exception.code, MH1)

    def test_other_cases_are_unchanged(self):
        for name, (build, command, _) in self.boards().items():
            with self.subTest(name=name):
                logs = []
                for n in (124, 125):
                    state = build(tr(n), 30)
                    done = choose(apply_command(state, command(state)))
                    self.assertEqual(knocked(done), [])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        boards = {**T112.LeftActiveKnockoutTest.boards(self), "stadium": (lambda key: T106.ready(key, theirs=50), T106.play)}
        for name, (build, command) in boards.items():
            with self.subTest(name=name):
                logs = []
                for n in (124, 125):
                    state = build(tr(n))
                    done = finish(apply_command(state, command(state)))
                    self.audited(done)
                    logs.append([{k: v for k, v in e.items() if k != "convention"} for e in done.log])
                self.assertEqual(*logs)
                self.assertTrue(any(e["kind"] == "convention_applied" for e in logs[1]))

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: v0.418 と同じ、キョウのメタモンが「にげる」場面。"""
        g = Game((deck({DITTO: 4, H.RATTATA: 4}), deck({H.RATTATA: 4, H.CHANSEY: 4})), ((DITTO, H.RATTATA, H.WATER), (H.RATTATA,)), conventions="CS-KYUURA-PLAY-TR125@1")
        g.place(0, DITTO, (H.RATTATA,)).place(1, H.RATTATA).start().attach(0)
        while not g.active(0).persistent_effects:
            g.do(UseAttack(0, 0)).end()
        if not g.active(1).energy:
            g.end().attach(1).end()
        while g.active(0).damage < 40:
            g.end().do(UseAttack(1, 0))
        done = g.do(T112.retreat(g.state)).answer_all().end().state
        self.assertEqual(([k[:3] for k in knocked(done)], len(records(done, self.CONV))), ([(0, DITTO, "retreat")], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for name, (build, command, _) in self.boards().items():
            state = build(tr(125))
            done = finish(choose(apply_command(state, command(state))))
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("player", edit(player=0)), ("owner", edit(target_owner=1)), ("pokemon", edit(pokemon_id=9999)), ("element", edit(element="left_active")), ("card", edit(card=1)),
                                  ("not_knocked", lambda log: log.pop(position(log, kind="knock_out"))), ("timing", lambda log: log[position(log, kind="knock_out")].update(timing="entry")),
                                  ("effect_kept", lambda log: log.pop(position(log, kind="persistent_effect_removed", persistent_effect="max_hp_set"))),
                                  ("not_moved", lambda log: log.pop(position(log, kind="switch"))), ("no_power", lambda log: log.pop(position(log, kind="pokemon_power"))),
                                  ("twice", lambda log: log.insert(position(log, convention=self.CONV), dict(log[position(log, convention=self.CONV)])))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
