"""v0.324（docs/play-convention-tr47-v0.324.md）: 「やみのはどう」・「モクモク」（おたがいの場にいるすべてのポケモンは、特殊能力を使うことができず、それらの力も消える）の効果の間に、
場に出た・進化したポケモンの特殊能力も止まる（DW1）プレイ用の続行規約 PC-FIELD-SUPPRESSION-NEW-POKEMON@1（開発用の集合 CS-KYUURA-PLAY-TR47@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, PlayBasicToBench, UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine.continuous import power_suppressed
from tests import helpers as H
from tests import test_power_suppression_lasting_locks_v0_92 as T92
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

DW1 = T92.DW1
MEOWTH, PERSIAN, MAGBY = "PMCG6-063", "PMCG6-071", "neo1-022"  # サカキのニャース・サカキのペルシアン（［ボスをよぶ］: 手札から出して進化させたとき）・ブビィ（「モクモク」）


def waved(key, attacker=None):
    """プレイヤー 0 が場の特殊能力を止めるワザを使った次の番（プレイヤー 1 の番）。手札は、特殊能力を持つバリヤード・サカキのペルシアンと、持たないコラッタ。"""
    state = T92.board(attacker or T92.gengar(), opponent=T92.mon(H.CHANSEY, (T92.W,)), opponent_bench=(T92.mon(MEOWTH, played_turn=1),),
                      opponent_hand=(H.MR_MIME, H.RATTATA, PERSIAN))
    return T92.declare(under(state, key), 0)


def enter(state, card=H.MR_MIME):
    return PlayBasicToBench(1, T92.uid(state, card, 1))


def evolve(state):
    return EvolvePokemon(1, T92.uid(state, PERSIAN, 1), state.players[1].bench[0].pokemon_id)


class NewPokemonTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 47, "0.324.0", "PC-FIELD-SUPPRESSION-NEW-POKEMON", (DW1,)
    PATHS, DOC = ("enter", "evolve"), "play-convention-tr47-v0.324"
    CARDS = (MAGBY, "GD6-008", PERSIAN)

    def stops(self):
        sample = waved(tr(47))
        return [("enter", waved, enter(sample), DW1), ("evolve", waved, evolve(sample), DW1),
                ("magby", lambda key: waved(key, T92.mon(MAGBY, (H.FIRE,))), enter(waved(tr(47), T92.mon(MAGBY, (H.FIRE,)))), DW1)]

    def test_entered_pokemon_has_no_power_until_the_end(self):
        state = waved(tr(47))
        done = apply_command(state, enter(state))
        kinds = [(e["kind"], e.get("element")) for e in done.log[len(state.log):]]
        self.assertEqual(kinds, [("convention_applied", "enter"), ("play_to_bench", None)])
        mime = done.players[1].bench[-1]
        power = done.card_def(mime.card).powers[0]
        self.assertTrue(power_suppressed(done, power, mime))
        self.audited(done)
        later = T92.end(done)  # 次の相手の番の終わりに、効果が消える
        self.assertFalse(power_suppressed(later, power, later.find_pokemon(mime.pokemon_id)[1]))
        self.audited(later)

    def test_no_entry_power_when_evolving(self):
        """サカキのペルシアンに進化しても、［ボスをよぶ］を使う機会はない。効果がなければ、機会がある。"""
        state = waved(tr(47))
        done = apply_command(state, evolve(state))
        self.assertIsNone(done.decision)
        self.assertEqual([e["element"] for e in records(done, self.CONV)], ["evolve"])
        self.audited(done)
        plain = under(T92.board(T92.mon(H.CHANSEY), bench=(T92.mon(MEOWTH, played_turn=1),), hand=(PERSIAN,)), tr(47))
        plain = apply_command(plain, EvolvePokemon(0, T92.uid(plain, PERSIAN), plain.players[0].bench[0].pokemon_id))
        self.assertEqual((plain.decision.kind, records(plain, self.CONV)), ("entry_power", []))

    def test_log_audit_reads_the_missing_opportunity(self):
        """正式な対戦開始からの局で、ログの監査が、力の止まっている間の進化に［ボスをよぶ］の機会を求めない（ブビィの「モクモク」）。"""
        g = Game((deck({MAGBY: 4, H.FIRE: 4}), deck({MEOWTH: 4, PERSIAN: 4})), ((MAGBY, H.FIRE), (MEOWTH, PERSIAN)), conventions="CS-KYUURA-PLAY-TR47@1")
        g.place(0, MAGBY).place(1, MEOWTH).start().end(2).attach(0, H.FIRE).do(UseAttack(0, 0)).evolve(1, PERSIAN)
        self.assertIsNone(g.state.decision)
        done = g.end().state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_unchanged_cases(self):
        """特殊能力を持たないポケモンは、記録なしで今までどおり。退化の経路は、この集合でも止まる。"""
        state = waved(tr(47))
        done = apply_command(state, enter(state, H.RATTATA))
        self.assertEqual(records(done, self.CONV), [])
        self.assertIsNone(C.continuation_for_path(state, DW1, "devolve"))
        with self.assertRaises(UnsupportedError) as caught:
            E.attack_field_power_suppression_entry_check(state, T92.uid(state, PERSIAN, 1), "devolve")
        self.assertEqual(caught.exception.code, DW1)

    def test_audit_detects_tampering(self):
        state = waved(tr(47))
        done = apply_command(state, enter(state))
        other = T92.uid(state, H.RATTATA, 1)
        at = lambda log: log[position(log, convention=self.CONV)]
        for label, change in (("other_card", lambda log: at(log).update(card=other)), ("other_player", lambda log: at(log).update(player=0)), ("other_path", lambda log: at(log).update(element="evolve")),
                              ("no_effect", lambda log: log.pop(position(log, kind="trainer_effect_added"))), ("not_entered", lambda log: log.pop(position(log, kind="play_to_bench"))),
                              ("expired", lambda log: log[position(log, kind="trainer_effect_added")].update(expires_turn=log[-1]["turn"] - 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
