"""v0.396（docs/play-convention-tr100-v0.396.md）: ［すごいへんしん］で選んだポケモンがあとで進化したら、メタモンも進化したあとの姿になる（SV2 の一部）プレイ用の続行規約
PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION@1（開発用の集合 CS-KYUURA-PLAY-TR100@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

SV2, SUPER, HD, W, R = "UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE", "ES2-032", H.CoinSide.HEADS, H.WATER, H.FIRE
DRATINI, DRAGONAIR, CHARMELEON, DEVOLUTION_SPRAY = "PMCG5-063", "PMCG5-066", "PMCG1-017", "PMCG1-086"  # エリカのミニリュウ・ハクリュー・リザード・退化スプレー


def transformed(key, source=DRATINI, side=1, *, hand=(DRAGONAIR,), damage=20):
    """プレイヤー 0 のメタモンが、プレイヤー ``side`` のベンチの ``source`` に変身し、プレイヤー ``side`` の番になった状態（その手札に ``hand``）。"""
    active = {"card": SUPER, "energy": [W, W, W], "damage": damage}
    players = [{"active": active, "bench": [H.RATTATA]}, {"active": H.CHANSEY, "bench": [H.RATTATA]}]
    players[side]["bench"] = [source, H.RATTATA]
    players[side]["hand"] = list(hand)
    state = under(H.with_coin_results(H.build_test_state(players, turn_number=7), HD), key)
    state = apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[side].bench[0].pokemon_id,)))
    return apply_command(state, EndTurn(0)) if side == 1 else state


def evolution(state, side=1, index=0, card=DRAGONAIR):
    return EvolvePokemon(side, H.uids(state, side, "hand", card)[0], state.players[side].bench[index].pokemon_id)


class FollowsEvolutionTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 100, "0.396.0", "PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION", (SV2,), ("source_evolved",)
    DOC, SHEET, CARDS = "play-convention-tr100-v0.396", "play-stop-decision-sheet-v0.389.md", (SUPER, DRATINI, DRAGONAIR)

    def stops(self):
        own = lambda key: transformed(key, H.CHARMANDER, 0, hand=(CHARMELEON,))
        return [("theirs", transformed, evolution(transformed(tr(99))), SV2), ("own", own, evolution(own(tr(99)), 0, 0, CHARMELEON), SV2)]

    def test_the_new_form(self):
        state = transformed(tr(100))
        before = state.players[0].active
        done = apply_command(state, evolution(state))
        ditto, source = done.players[0].active, done.players[1].bench[0]
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), E.current_form(done, ditto).kind), (DRAGONAIR, 80, E.FORM_SUPER_TRANSFORM))
        self.assertEqual((ditto.card, ditto.damage, ditto.energy, ditto.evolution_stack, ditto.evolved_turn), (before.card, 20, before.energy, (), None))
        self.assertEqual([(e["player"], e["pokemon_id"], e["target"], e["card"]) for e in records(done, self.CONV)], [(0, ditto.pokemon_id, source.pokemon_id, source.card)])
        self.audited(done)
        attacked = apply_command(H.with_coin_results(apply_command(done, EndTurn(1)), HD), UseAttack(0, 0))  # ふぶき（「おもて」なら相手の控え全員に 10）
        self.assertEqual([p.damage for p in attacked.players[1].bench], [10, 10])
        self.audited(attacked)

    def test_own_source(self):
        state = transformed(tr(100), H.CHARMANDER, 0, hand=(CHARMELEON,))
        done = apply_command(state, evolution(state, 0, 0, CHARMELEON))
        self.assertEqual(E.form_def(done, done.players[0].active).id, CHARMELEON)
        slashed = apply_command(done, UseAttack(0, 0))  # きりさく（同じ番に使える）
        self.assertEqual([e["amount"] for e in slashed.log if e["kind"] == "damage"], [30])
        self.audited(slashed)

    def test_evolution_by_a_trainer(self):
        """トレーナー（ポケモン育て屋さん）の処理の途中で進化したときは、処理が終わってから姿が変わる。"""
        charizard, breeder = "PMCG1-021", next(i for i, d in load_card_pool().definitions.items() if d.name_ja == "ポケモン育て屋さん")
        state = transformed(tr(100), H.CHARMANDER, 0, hand=(charizard, breeder))
        done = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", breeder)[0]))
        while done.decision is not None:
            done = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options[:1]))
        self.assertEqual((E.form_def(done, done.players[0].active).id, len(records(done, self.CONV))), (charizard, 1))
        kinds = [e["kind"] for e in done.log]
        self.assertLess(kinds.index("evolve"), kinds.index("convention_applied"))
        self.audited(done)

    def test_devolution_still_stops(self):
        """変身のもとの退化は、この集合でも止まる。"""
        state = transformed(tr(100), {"card": CHARMELEON, "evolved_from": H.CHARMANDER}, 0, hand=(DEVOLUTION_SPRAY,))
        with self.assertRaises(UnsupportedError) as caught:
            after = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", DEVOLUTION_SPRAY)[0]))
            while after.decision is not None:
                d = after.decision
                after = apply_command(after, ResolveDecision(0, d.id, d.options[-1:]))  # リザードを 1 枚退化させる
        self.assertEqual(caught.exception.code, SV2)

    def test_other_evolution_is_unchanged(self):
        logs = []
        for n in (99, 100):
            state = transformed(tr(n), H.RATTATA, 1, hand=("PMCG1-062",))
            logs.append([dict(e) for e in apply_command(state, evolution(state, 1, 1, "PMCG1-062")).log])
        self.assertEqual(*logs)

    def test_the_ditto_returns_when_the_source_leaves(self):
        """進化した変身のもとがきぜつすると、メタモンにもどる。"""
        state = transformed(tr(100), damage=0)
        state = apply_command(state, evolution(state))
        state.players[1].bench[0].damage = 70
        done = apply_command(H.with_coin_results(apply_command(state, EndTurn(1)), HD), UseAttack(0, 0))
        while done.decision is not None:
            d = done.decision
            done = apply_command(done, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
        self.assertIn("super_transform_reverted", [e["kind"] for e in done.log])
        self.assertEqual(E.form_def(done, done.players[0].active).id, SUPER)

    def test_from_the_start(self):
        g = Game((deck({SUPER: 4, H.RATTATA: 4}), deck({DRATINI: 4, DRAGONAIR: 4, H.CHANSEY: 4})), ((SUPER,), (DRATINI, DRAGONAIR, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR100@1")
        g.place(0, SUPER).place(1, H.CHANSEY, (DRATINI,)).start().attach(0).end(2)
        g.state = H.with_coin_results(g.state, HD)
        source = g.state.players[1].bench[0].pokemon_id
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((source,)).end()
        g.do(EvolvePokemon(1, g.uid(1, DRAGONAIR), source)).end(2)
        self.assertEqual(E.form_def(g.state, g.active(0)).id, DRAGONAIR)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        self.assertTrue(s2a_problems(rewritten(g.state, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        state = transformed(tr(100))
        done = apply_command(state, evolution(state))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", {"player": 1}), ("other_pokemon", {"pokemon_id": 99}), ("other_source", {"target": 99}), ("other_card", {"card": done.players[0].active.card})):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, lambda log: log[at(log)].update(change))))


if __name__ == "__main__":
    unittest.main()
