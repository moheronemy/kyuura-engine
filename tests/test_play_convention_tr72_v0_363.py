"""v0.363（docs/play-convention-tr72-v0.363.md）: まきちらせ!ベトベトガスは、使った時に場にいたポケモンの特殊能力だけを止める（GG1）プレイ用の続行規約 PC-GOOP-GAS-IN-PLAY-AT-USE@1
（開発用の集合 CS-KYUURA-PLAY-TR72@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J11 の案 B）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, IllegalActionError, PlayBasicToBench, PlayTrainer, UnsupportedError, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine.continuous import power_suppressed
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

GG1, GAS, W = "UNRESOLVED_GOOP_GAS_NEW_POKEMON", H.GOOP_GAS_ATTACK, H.WATER
BLASTOISE, WARTORTLE, SQUIRTLE, MUK, GRIMER, MEOWTH, PERSIAN = H.BLASTOISE, H.WARTORTLE, H.SQUIRTLE, H.MUK, H.GRIMER, "PMCG6-063", "PMCG6-071"
STAGE1 = {"card": WARTORTLE, "evolved_from": SQUIRTLE, "played_turn": 1, "evolved_turn": 3}


def hand(state, card, player=0):
    return H.uids(state, player, "hand", card)[0]


def gassed(key, cards=(BLASTOISE, H.MR_MIME, H.RATTATA, W), bench=(STAGE1,), opponent_bench=(H.RATTATA,), more=0):
    """プレイヤー 0 が、まきちらせ!ベトベトガスを使った番。バトル場は、前からいるカメックス（［あまごい］）。"""
    old = {"card": BLASTOISE, "evolved_from": [SQUIRTLE, WARTORTLE], "played_turn": 1, "evolved_turn": 5}
    state = under(H.build_test_state([{"active": old, "bench": list(bench), "hand": [GAS] * (1 + more) + list(cards), "deck": [W] * 10},
                                      {"active": H.CHANSEY, "bench": list(opponent_bench), "deck": [W] * 10}], turn_number=7), key)
    return apply_command(state, PlayTrainer(0, hand(state, GAS)))


def evolve(state, card=BLASTOISE, index=0):
    return EvolvePokemon(0, hand(state, card), state.players[0].bench[index].pokemon_id)


def off(state, pokemon):
    return power_suppressed(state, state.card_def(pokemon.card).powers[0], pokemon)


class GoopGasTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 72, "0.363.0", "PC-GOOP-GAS-IN-PLAY-AT-USE", (GG1,)
    PATHS, DOC, SHEET, CARDS = ("enter", "evolve"), "play-convention-tr72-v0.363", "play-stop-decision-sheet-v0.349.md", (GAS, BLASTOISE, MUK)

    def stops(self):
        s = gassed(tr(72))
        return [("evolve", gassed, evolve(s), GG1), ("enter", gassed, PlayBasicToBench(0, hand(s, H.MR_MIME)), GG1)]

    def test_only_pokemon_in_play_at_use_are_stopped(self):
        state = gassed(tr(72))
        done = apply_command(state, evolve(state))
        old, new = done.players[0].active, done.players[0].bench[0]
        self.assertEqual((off(done, old), off(done, new)), (True, False))
        with self.assertRaises(IllegalActionError) as caught:
            apply_command(done, UsePokemonPower(0, old.pokemon_id, 0, energy=hand(done, W), target=old.pokemon_id))
        self.assertEqual(caught.exception.code, "POWER_SUPPRESSED")
        used = apply_command(done, UsePokemonPower(0, new.pokemon_id, 0, energy=hand(done, W), target=new.pokemon_id))
        self.assertEqual(len(used.players[0].bench[0].energy), 1)
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["card"], record["element"]), (0, new.card, "evolve"))
        self.audited(used)

    def test_entered_pokemon_and_the_end_of_the_effect(self):
        state = gassed(tr(72))
        done = apply_command(state, PlayBasicToBench(0, hand(state, H.MR_MIME)))
        self.assertFalse(off(done, done.players[0].bench[-1]))
        self.audited(done)
        ended = apply_command(apply_command(done, EndTurn(0)), EndTurn(1))
        self.assertEqual([off(ended, p) for p in (ended.players[0].active, ended.players[0].bench[-1])], [False, False])
        self.audited(ended)

    def test_a_second_gas_stops_them(self):
        state = gassed(tr(72), more=1)
        done = apply_command(state, evolve(state))
        again = apply_command(done, PlayTrainer(0, hand(done, GAS)))
        self.assertTrue(off(again, again.players[0].bench[0]))
        self.audited(again)

    def test_chemical_gas(self):
        """止まっているかがくへんかガスは、あとから出たポケモンの力を消さない。あとから進化したベトベトンのかがくへんかガスは、はたらく。"""
        muk = {"card": MUK, "evolved_from": GRIMER, "played_turn": 2, "evolved_turn": 4}
        state = gassed(tr(72), opponent_bench=(muk,))
        done = apply_command(state, evolve(state))
        self.assertFalse(off(done, done.players[0].bench[0]))
        self.audited(done)
        state = gassed(tr(72), cards=(BLASTOISE, MUK), bench=(STAGE1, {"card": GRIMER, "played_turn": 1}))
        first = apply_command(state, evolve(state))
        both = apply_command(first, evolve(first, MUK, 1))
        self.assertEqual([off(both, p) for p in both.players[0].bench], [True, False])
        self.audited(both)

    def test_entry_power_can_be_used(self):
        """サカキのペルシアンに進化したら、［ボスをよぶ］の機会がある。"""
        state = gassed(tr(72), cards=(PERSIAN,), bench=({"card": MEOWTH, "played_turn": 1},))
        done = apply_command(state, evolve(state, PERSIAN))
        self.assertEqual(done.decision.kind, "entry_power")
        self.audited(done)

    def test_other_cases_are_unchanged(self):
        logs = []
        for n in (71, 72):
            state = gassed(tr(n))
            logs.append([dict(e) for e in apply_command(state, PlayBasicToBench(0, hand(state, H.RATTATA))).log])
        self.assertEqual(*logs)
        state = gassed(tr(72))
        self.assertIsNone(C.continuation_for_path(state, GG1, "devolve"))
        with self.assertRaises(UnsupportedError) as caught:
            E.goop_gas_entry_check(state, hand(state, BLASTOISE), how="devolve")
        self.assertEqual(caught.exception.code, GG1)

    def test_log_audit_from_the_start(self):
        for basic, card in ((MEOWTH, PERSIAN), (GRIMER, MUK)):
            with self.subTest(card=card):
                g = Game((deck({basic: 4, card: 4, GAS: 4}), deck({H.CHANSEY: 4})), ((basic, card, GAS), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR72@1")
                g.place(0, basic).place(1, H.CHANSEY).start().end(2).trainer(0, GAS).evolve(0, card).answer_all()
                done = g.end(3).state
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        state = gassed(tr(72))
        done = apply_command(state, evolve(state))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: log[position(log, convention=self.CONV)]
        for label, change in (("other_card", lambda log: at(log).update(card=hand(done, H.RATTATA))), ("other_player", lambda log: at(log).update(player=1)),
                              ("other_path", lambda log: at(log).update(element="enter")), ("no_effect", lambda log: log.pop(position(log, kind="trainer_effect_added"))),
                              ("not_evolved", lambda log: log.pop(position(log, kind="evolve")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
