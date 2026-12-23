"""v0.404（docs/play-convention-tr103-v0.404.md）: ［へんしん］のメタモンは、「たねポケモン」としてあつかう進化カードの姿になり、種類も「たねポケモン」としてあつかう（TF3）プレイ用の続行規約
PC-TRANSFORM-COPIES-BASIC-ENTRY@1（開発用の集合 CS-KYUURA-PLAY-TR103@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, Retreat, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF3, DITTO, KABUTO, KABUTOPS, OMANYTE, MEW = "UNRESOLVED_TRANSFORM_REVIVED_BASIC", "PMCG3-042", "neo2-014", "neo2-018", "neo2-032", "PR1-005"
HD, TL, W, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING


def board(key, revived=True, hand=(), bench=(MEW,)):
    """プレイヤー 0 が、バトル場のコラッタを控えのカブトと入れ替えられる番。相手のバトル場はメタモン。プレイヤー 0 の控えに ``bench``。"""
    kabuto = {"card": KABUTO, **({"basic_entry": True} if revived else {"evolved_from": H.MYSTERIOUS_FOSSIL})}
    return under(H.build_test_state([{"active": H.RATTATA, "bench": [kabuto, *bench], "hand": list(hand)}, {"active": {"card": DITTO, "energy": [F, W]}, "bench": [H.CHANSEY]}],
                                    turn_number=7), key)


def meet(key, **kw):
    state = board(key, **kw)
    return apply_command(state, Retreat(0, (), state.players[0].bench[0].card))


class RevivedBasicTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 103, "0.404.0", "PC-TRANSFORM-COPIES-BASIC-ENTRY", (TF3,)
    PATHS, DOC, SHEET, CARDS = ("revived_basic",), "play-convention-tr103-v0.404", "play-stop-decision-sheet-v0.401.md", (DITTO, KABUTO, OMANYTE)

    def stops(self):
        return [("retreat", board, Retreat(0, (), board(tr(103)).players[0].bench[0].card), TF3)]

    def test_takes_the_form_as_a_basic_pokemon(self):
        done = meet(tr(103))
        ditto, source = done.players[1].active, done.players[0].active
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), E.field_stage(done, ditto), E.is_evolution_in_play(done, ditto)), (KABUTO, 50, E.FIELD_BASIC, False))
        self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [(1, ditto.pokemon_id, source.pokemon_id)])
        self.audited(done)
        hit = apply_command(H.with_coin_results(apply_command(done, EndTurn(0)), TL), UseAttack(1, 0))  # 写した「ちからをあわせる」
        self.assertEqual([e["amount"] for e in hit.log if e["kind"] == "damage"], [10])
        self.assertEqual(len(records(hit, self.CONV)), 1)
        self.audited(hit)

    def test_kind_depends_on_the_source(self):
        """復活したカブトの姿なら進化ポケモンではなく、化石から進化したカブトの姿なら進化ポケモンでもある。"""
        for revived, evolved in ((True, False), (False, True)):
            state = meet(tr(103), revived=revived)
            self.assertEqual((E.is_evolution_in_play(state, state.players[1].active), E.FIELD_BASIC in E.field_kinds(state, state.players[1].active)), (evolved, True))

    def test_follows_the_evolution(self):
        state = meet(tr(103), hand=(KABUTOPS,))
        done = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", KABUTOPS)[0], state.players[0].active.pokemon_id))
        ditto = done.players[1].active
        self.assertEqual((E.form_def(done, ditto).id, E.is_evolution_in_play(done, ditto), len(records(done, self.CONV))), (KABUTOPS, True, 1))
        self.audited(done)

    def test_other_cases_are_unchanged(self):
        self.assertEqual(*[[dict(e) for e in meet(tr(n), revived=False).log] for n in (102, 103)])

    def game(self):
        """正式な対戦開始からの局: カブトの［なかまのふっかつ］で出したカブトを、メタモンの前に出す。"""
        g = Game((deck({H.MYSTERIOUS_FOSSIL: 4, KABUTO: 4, H.RATTATA: 4}), deck({DITTO: 4, H.RATTATA: 4, F: 12})), ((H.MYSTERIOUS_FOSSIL, KABUTO, H.RATTATA), (DITTO, F)),
                 conventions="CS-KYUURA-PLAY-TR103@1")
        g.place(0, H.RATTATA).place(1, DITTO).start().trainer(0, H.MYSTERIOUS_FOSSIL).end().attach(1, F).end()
        fossil = g.state.players[0].bench[0]
        g.do(EvolvePokemon(0, g.uid(0, KABUTO), fossil.pokemon_id))
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, fossil.pokemon_id, 0)).answer_all()
        revived = g.state.players[0].bench[-1]
        g.do(Retreat(0, (), revived.card)).end().attach(1, F)
        g.state = H.with_coin_results(g.state, TL)
        return g.do(UseAttack(1, 0)).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for label, change in (("player", edit(player=0)), ("target", edit(target=1)), ("own", lambda log: edit(target=log[position(log, convention=self.CONV)]["pokemon_id"])(log)),
                              ("not_revived", lambda log: log.pop(position(log, kind="bench_as_basic")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
