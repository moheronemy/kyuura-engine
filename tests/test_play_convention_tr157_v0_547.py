"""v0.547（docs/play-convention-tr157-v0.547.md）: ［へんしん］のメタモンが、やさしいカイリューの姿にもなり、写した［きせきのかぜ］も書いてあるとおりはたらくプレイ用の続行規約
PC-COPIED-POWERS-WIND-WORKS@1（開発用の集合 CS-KYUURA-PLAY-TR157@1。v0.428 の規約と入れかえ）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, Phase, ResolveDecision, UnsupportedError, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr119_v0_428 as T119
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF1, DITTO, SUPER = T119.TF1, T119.DITTO, "ES2-032"
DRAGONITE, DRAGONAIR, DRATINI, DK = "neo4-094", "neo4-093", "PMCG1-065", H.DARKNESS_ENERGY_NEO1
LIGHT = {"card": DRAGONITE, "evolved_from": [DRATINI, DRAGONAIR]}
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}


def evolving(key, copier=DITTO):
    """プレイヤー 0 のハクリューが、相手のメタモンの前で、やさしいカイリューに進化できる番。"""
    return under(H.build_test_state([{**SIDE, "active": {"card": DRAGONAIR, "evolved_from": DRATINI}, "bench": [H.CHANSEY], "hand": [DRAGONITE]},
                                     {**SIDE, "active": {"card": copier, "energy": [DK]}, "bench": [{"card": H.CHANSEY, "energy": [DK]}]}], turn_number=9), key)


def evolve(state):
    return EvolvePokemon(0, H.uids(state, 0, "hand", DRAGONITE)[0], state.players[0].active.pokemon_id)


def promoting(key, bench=(DITTO,)):
    """やさしいカイリューの前で、相手の対戦ポケモンが「どく」できぜつし、控えから出すところ。"""
    state = under(H.build_test_state([{**SIDE, "active": dict(LIGHT), "bench": [H.CHANSEY]}, {**SIDE, "active": {"card": H.CHANSEY, "damage": 110, "poison": 10}, "bench": list(bench)}], turn_number=9), key)
    state = apply_command(state, EndTurn(0))
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))


def promote(state, index=0):
    return ResolveDecision(1, state.decision.id, state.decision.options[index:index + 1])


class CopiedWindTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 157, "0.547.0", "PC-COPIED-POWERS-WIND-WORKS", (TF1,), T119.CopiedScareTest.CONV
    PATHS, DOC, SHEET = (*T119.CopiedScareTest.PATHS, "copied_miraculous_wind"), "play-convention-tr157-v0.547", "play-stop-decision-sheet-v0.541.md"
    CARDS = (DITTO, DRAGONITE)

    def stops(self):
        two = lambda key: promoting(key, (DITTO, H.CHANSEY))
        return [("evolve", evolving, evolve(evolving(tr(157))), TF1), ("promote", two, promote(two(tr(157))), TF1)]

    def test_both_winds_work(self):
        state = evolving(tr(157))
        done = apply_command(state, evolve(state))
        dragonite, ditto = done.players[0].active, done.players[1].active
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto)), (DRAGONITE, 100))
        self.assertEqual(sorted(E.miraculous_wind_sources(done)), sorted((dragonite.pokemon_id, ditto.pokemon_id)))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "pokemon_id", "target")], [1, ditto.pokemon_id, dragonite.pokemon_id])
        self.audited(done)
        turn = apply_command(done, EndTurn(0))
        self.assertNotIn("darkness_energy_damage", [e["kind"] for e in turn.log])  # 控えのラッキーの悪エネルギーの効果も消える
        self.assertEqual(len(records(turn, self.CONV)), 1)  # 同じ組で続くあいだは書かない
        self.audited(turn)

    def test_the_copied_wind_alone(self):
        """カイリューが「ねむり」でも、メタモンの写した力ははたらく。メタモンが「ねむり」なら変身が終わり、どちらもはたらかない。"""
        for sleeper, sources in (("dragonite", 1), ("both", 0)):
            sides = [{**SIDE, "active": {**LIGHT, "sleep": True}, "bench": [H.CHANSEY]},
                     {**SIDE, "active": {"card": DITTO, **({"sleep": True} if sleeper == "both" else {})}, "bench": [{"card": H.CHANSEY, "energy": [DK]}]}]
            state = under(H.build_test_state(sides, turn_number=9), tr(157))
            self.assertEqual(len(E.miraculous_wind_sources(state)), sources)

    def test_dead_end_continues(self):
        """控えがメタモンだけ: 前の集合では対戦が止まる。"""
        for key in (C.DEFAULT_SET, tr(156)):
            state = promoting(key)
            halted = apply_command(state, promote(state)) if state.decision is not None else state
            self.assertEqual((halted.phase, halted.halt.code), (Phase.HALTED, TF1))
        state = promoting(tr(157))
        done = apply_command(state, promote(state))
        self.assertEqual((done.phase, done.current_player, E.form_def(done, done.players[1].active).id), (Phase.MAIN, 1, DRAGONITE))
        self.audited(done)

    def test_super_transform_still_stops(self):
        state = under(H.build_test_state([{**SIDE, "active": {"card": SUPER}, "bench": [H.CHANSEY]}, {**SIDE, "active": dict(LIGHT), "bench": [H.CHANSEY]}], turn_number=9), tr(157))
        state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].active.pokemon_id,)))
        self.assertIn(caught.exception.code, ("UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER", "UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM"))

    def test_earlier_paths_are_the_same(self):
        for build, command in ((T119.evolving, T119.evolve), (T119.arriving, T119.arrive)):
            states = [build(tr(n)) for n in (156, 157)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, command(s)).log] for s in states]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: ミニリュウから、メタモンの前で、やさしいカイリューまで進化する。メタモンには悪エネルギーがついている。"""
        g = Game((deck({DRATINI: 4, DRAGONAIR: 4, DRAGONITE: 4}), deck({DITTO: 4, H.CHANSEY: 4, DK: 4})), ((DRATINI, DRAGONAIR, DRAGONITE), (DITTO, DK)), conventions="CS-KYUURA-PLAY-TR157@1")
        g.place(0, DRATINI).place(1, DITTO).start().end().attach(1, DK).end().evolve(0, DRAGONAIR).end(2).evolve(0, DRAGONITE).end(3)
        done = g.state
        self.assertEqual((len(records(done, self.CONV)), max(e["turn"] for e in done.log if e["kind"] == "darkness_energy_damage")), (1, 4))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("target", lambda log: log[at(log)].update(target=log[at(log)]["pokemon_id"]))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
