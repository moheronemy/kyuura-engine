"""v0.521（docs/audit-sweep-v0.521.md）: 新しい seed での無作為の調べで、監査が誤って指摘した場面を直す（エンジンの処理は正しい）。代表の場面と、書きかえた記録を見つけること。"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, PlayTrainer, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems

SET = ("CS-KYUURA-PLAY-TR149", 1)
TR = "CS-KYUURA-PLAY-TR149@1"
HD, TL, W, L = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.LIGHTNING
DITTO, LAPRAS, MISTY, CURMI, PIDGEY, PICHU, TENTACOOL, RECYCLE = "PMCG3-042", "QSG-019", "PR1-073", "neo1-089", "PMCG6-067", "neo1-070", "PMCG3-011", "neo1-096"
VOLTORB, ELECTRODE, RAINBOW, MEW, AMPHAROS, GOOP, PRIMEAPE, MANKEY = "PMCG1-037", "PMCG1-040", "PMCG4-065", "PR1-005", "neo1-043", "PMCG4-056", "PMCG5-051", "PR1-049"


class AuditCase(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def found(self, state, change):
        bad = rewritten(state, change)
        self.assertNotEqual(log_problems(bad) + s2a_problems(bad), [])


class FromTheStartTest(AuditCase):
    def test_misty_heals_the_ditto_in_the_form_of_lapras(self):
        g = Game((deck({DITTO: 4, MISTY: 4, W: 30}), deck({LAPRAS: 4, W: 30})), ((DITTO, MISTY), (LAPRAS, W)), conventions=TR)
        g.place(0, DITTO).place(1, LAPRAS).start().end()
        while g.active(0).damage == 0:
            player = g.state.current_player
            if player == 1 and len(g.active(1).energy) < 2 and H.uids(g.state, 1, "hand", W):
                g.attach(1, W)
            if player == 1 and len(g.active(1).energy) == 2:
                g.do(UseAttack(1, 1))
            else:
                g.end()
        if g.state.current_player == 1:
            g.end()
        g.trainer(0, MISTY).answer_all()
        at = position(g.state.log, kind="remove_damage_counters")
        self.assertEqual(g.state.log[at]["pokemon_id"], g.active(0).pokemon_id)
        self.clean(g.state)

    def test_two_cards_without_the_record(self):
        """クルミ。手札が足りない規約の記録がなければ、もどすのは 2 枚（1 枚もどす場面は、無作為の調べの対戦 26592 で確かめた）。"""
        g = Game((deck({H.CHANSEY: 4, CURMI: 4, W: 52}), deck({H.CHANSEY: 4})), ((H.CHANSEY, CURMI), (H.CHANSEY,)), conventions=TR)
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        self.assertGreaterEqual(len(g.state.players[0].hand), 2)
        g.trainer(0, CURMI).answer_all()
        at = position(g.state.log, kind="hand_to_deck")
        self.assertEqual(len(g.state.log[at]["cards"]), 2)
        self.clean(g.state)
        self.found(g.state, lambda log: log[at].update(cards=log[at]["cards"][:1]))  # 規約の記録がなければ、1 枚は誤り

    def test_messenger_bird_takes_a_baby(self):
        g = Game((deck({PIDGEY: 4, H.CHANSEY: 4, PICHU: 4, W: 30}), deck({H.CHANSEY: 4})), ((PIDGEY, H.CHANSEY, W), (H.CHANSEY,)), conventions=TR)
        g.place(0, PIDGEY, (H.CHANSEY,)).place(1, H.CHANSEY).start().attach(0, W).do(UseAttack(0, 0))
        while g.state.decision is not None:
            baby = next((o for o in g.state.decision.options if o in g.state.cards and g.state.cards[o].card_id == PICHU), None)
            g.answer(None if baby is None else (baby,))
        at = position(g.state.log, kind="reveal_from_deck")
        self.assertEqual(g.state.log[at]["card_id"], PICHU)
        self.clean(g.state)
        water = next(u for u in g.state.players[0].deck if g.state.cards[u].card_id == W)
        self.found(g.state, lambda log: log[at].update(card=water, card_id=W))

    def test_recycled_energy_before_returning(self):
        g = Game((deck({TENTACOOL: 4, H.CHANSEY: 4, RECYCLE: 4}), deck({H.CHANSEY: 4})), ((TENTACOOL, H.CHANSEY, RECYCLE), (H.CHANSEY,)), conventions=TR)
        g.place(0, TENTACOOL, (H.CHANSEY,)).place(1, H.CHANSEY).start().attach(0, RECYCLE).end(2)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer_all()
        at = position(g.state.log, kind="return_in_play_to_hand")
        self.assertEqual(g.state.log[at - 1]["kind"], "energy_returned_to_hand")
        self.clean(g.state)
        self.found(g.state, lambda log: log.pop(at - 2))

    def test_electrode_as_energy(self):
        """マルマインがエネルギーとしてついているポケモンに、レインボーエネルギーをつける。"""
        g = Game((deck({VOLTORB: 4, ELECTRODE: 4, H.CHANSEY: 4, RAINBOW: 4}), deck({H.CHANSEY: 4})), ((VOLTORB, ELECTRODE, H.CHANSEY, RAINBOW), (H.CHANSEY,)), conventions=TR)
        g.place(0, VOLTORB, (H.CHANSEY,)).place(1, H.CHANSEY).start().end(2).evolve(0, ELECTRODE)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer_all()
        self.assertIn(ELECTRODE, [g.state.cards[u].card_id for u in g.active(0).energy])
        g.attach(0, RAINBOW)
        at = position(g.state.log, kind="energy_damage")
        self.clean(g.state)
        self.found(g.state, lambda log: log[at].update(amount=0))


class ConventionRecordTest(AuditCase):
    def board(self, mine, theirs, bench=True, **extra):
        side = {"deck": [W] * 6, "prizes": [W] * 3, "bench": [H.CHANSEY]}
        state = H.build_test_state([{**side, "active": mine, **extra}, {**side, "active": theirs, **({} if bench else {"bench": []})}], turn_number=7, seed=1)
        state.conventions = C.registered_identity(SET)
        return state

    def test_prevented_damage_beside_the_coin(self):
        """［ニュートラルシールド］のミュウへの「ギガショック」。ダメージを受けなかった記録が、コインのあとにある。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                state = self.board({"card": AMPHAROS, "evolved_from": ["neo4-042", "NIP2-026"], "energy": [L] * 4}, MEW, bench=False)
                done = apply_command(H.with_coin_results(state, side), UseAttack(0, 0))
                at = position(done.log, kind="convention_applied")
                self.assertTrue(any(e["kind"] == "damage_prevented" for e in done.log))
                self.assertEqual((s2a_problems(done), observation_problems(done)), ([], []))
                self.found_record(done, lambda log: log[at + 1].update(result="tails" if side is HD else "heads"))

    def found_record(self, state, change):
        self.assertNotEqual(s2a_problems(rewritten(state, change)), [])

    def test_scram_after_a_damage_log_without_a_number(self):
        """まきちらせ!ベトベトガスのあいだのワザのダメージで残り HP 10 になり、力がもどってもはたらかない。"""
        state = self.board({"card": PRIMEAPE, "evolved_from": [MANKEY], "damage": 40}, {"card": H.HITMONCHAN, "energy": [H.FIGHTING]}, hand=[GOOP])
        state = apply_command(apply_command(state, PlayTrainer(0, state.players[0].hand[0])), EndTurn(0))
        done = apply_command(state, UseAttack(1, 0))
        self.assertNotIn("pokemon_id", done.log[position(done.log, kind="damage")])
        at = position(done.log, kind="convention_applied", convention="PC-SCRAM-NOT-ON-POWER-RETURN")
        self.assertEqual((done.log[at]["amount"], done.players[0].active.damage), (60, 60))
        self.assertEqual((s2a_problems(done), observation_problems(done)), ([], []))
        self.found_record(done, lambda log: log[at].update(amount=50))


if __name__ == "__main__":
    unittest.main()
