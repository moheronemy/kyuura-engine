"""v0.416（docs/play-convention-tr111-v0.416.md）: ［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら、「たねポケモン」だけとしてあつかうプレイ用の続行規約
PC-TRANSFORMS-COPY-BASIC-ENTRY@1（開発用の集合 CS-KYUURA-PLAY-TR111@1。v0.404 の規約と入れかえ）。止まらない場面の結果が変わるので、この集合だけで有効。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（既定の集合・今までの集合の動作は変えない）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, ResolveDecision, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr103_v0_404 as T103
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF3, HD, TL, W, SUPER = "UNRESOLVED_TRANSFORM_REVIVED_BASIC", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, "ES2-032"
KABUTO, KABUTOPS, SHIELD = T103.KABUTO, T103.KABUTOPS, "PR1-005"  # ミュウ（ニュートラルシールド）


def transformed(key, revived=True, own=False, hand=()):
    """［すごいへんしん］で、ベンチのカブト（``own`` なら自分のベンチ）に変身したメタモン。相手のバトル場は、ニュートラルシールドのミュウ。"""
    kabuto = {"card": KABUTO, **({"basic_entry": True} if revived else {"evolved_from": H.MYSTERIOUS_FOSSIL})}
    mine, theirs = [H.RATTATA], [H.CHANSEY]
    (mine if own else theirs).append(kabuto)
    state = under(H.build_test_state([{"active": {"card": SUPER, "energy": [W, W]}, "bench": mine}, {"active": SHIELD, "bench": theirs, "hand": list(hand)}], current_player=0, turn_number=7), key)
    state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, (state.players[0 if own else 1].bench[1].pokemon_id,)))


def hit(state):
    done = apply_command(H.with_coin_results(state, TL), UseAttack(0, 0))  # 写した「ちからをあわせる」
    return sum(e["amount"] for e in done.log if e["kind"] == "damage" and e["player"] == 1), done


class SuperRevivedBasicTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 111, "0.416.0", "PC-TRANSFORMS-COPY-BASIC-ENTRY", (TF3,), T103.RevivedBasicTest.CONV
    PATHS, DOC, SHEET = ("revived_basic", "super_revived_basic"), "play-convention-tr111-v0.416", "play-stop-decision-sheet-v0.410.md"
    CARDS = (SUPER, KABUTO, SHIELD)

    def stops(self):
        return []  # 新しい経路は、止まらない場面

    def test_kind_and_the_shield(self):
        """「たねポケモン」だけとしてあつかい、ミュウはダメージを受ける。今までの集合では「進化ポケモン」でもあり、受けない。"""
        for own in (False, True):
            for key, evolved in ((C.DEFAULT_SET, True), (tr(110), True), (tr(111), False)):
                with self.subTest(own=own, key=key[0]):
                    state = transformed(key, own=own)
                    ditto = state.players[0].active
                    self.assertEqual((E.form_def(state, ditto).id, E.is_evolution_in_play(state, ditto), E.FIELD_BASIC in E.field_kinds(state, ditto)), (KABUTO, evolved, True))
                    if key == C.DEFAULT_SET:  # ダメージを受けない相手への、ダメージを決めるコインが未決なので、ワザは宣言の前に止まる（今までどおり）
                        with self.assertRaises(UnsupportedError):
                            hit(state)
                        continue
                    amount, done = hit(state)
                    self.assertEqual(amount > 0, not evolved)
                    source = state.players[0 if own else 1].bench[1].pokemon_id
                    self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [] if evolved else [(0, ditto.pokemon_id, source)])
                    if not evolved:
                        self.audited(done)

    def test_follows_the_evolution(self):
        state = apply_command(transformed(tr(111), hand=(KABUTOPS,)), EndTurn(0))
        done = apply_command(state, EvolvePokemon(1, H.uids(state, 1, "hand", KABUTOPS)[0], state.players[1].bench[1].pokemon_id))
        ditto = done.players[0].active
        self.assertEqual((E.form_def(done, ditto).id, E.is_evolution_in_play(done, ditto), len(records(done, self.CONV))), (KABUTOPS, True, 1))
        self.audited(done)

    def test_on_the_bench(self):
        """控えにもどると変身がとけて、もとのメタモンとしてあつかう。記録はふえない。"""
        state = transformed(tr(111))
        ditto = state.players[0].active
        done = apply_command(state, Retreat(0, tuple(ditto.energy[:E.form_def(state, ditto).retreat_cost]), state.players[0].bench[0].card))
        moved = next(p for p in done.players[0].bench if p.pokemon_id == ditto.pokemon_id)
        self.assertEqual((E.form_def(done, moved).id, E.is_evolution_in_play(done, moved), len(records(done, self.CONV))), (SUPER, False, 1))
        self.audited(done)

    def test_other_cases_are_unchanged(self):
        self.assertEqual(*[[dict(e) for e in hit(transformed(tr(n), revived=False))[1].log] for n in (110, 111)])
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        done = [T103.meet(tr(n)) for n in (110, 111)]
        self.assertEqual(name(done[0]), name(done[1]))
        self.assertEqual(len(records(done[1], self.CONV)), 1)
        self.audited(done[1])

    def game(self):
        """正式な対戦開始からの局: カブトの［なかまのふっかつ］で出したカブトに、メタモンが［すごいへんしん］で変身する。"""
        g = Game((deck({H.MYSTERIOUS_FOSSIL: 4, KABUTO: 4, H.RATTATA: 4}), deck({SUPER: 4, W: 12})), ((H.MYSTERIOUS_FOSSIL, KABUTO, H.RATTATA), (SUPER, W)), conventions="CS-KYUURA-PLAY-TR111@1")
        g.place(0, H.RATTATA).place(1, SUPER).start().trainer(0, H.MYSTERIOUS_FOSSIL).end().attach(1, W).end()
        fossil = g.state.players[0].bench[0]
        g.do(EvolvePokemon(0, g.uid(0, KABUTO), fossil.pokemon_id))
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, fossil.pokemon_id, 0)).answer_all()
        revived = g.state.players[0].bench[-1]
        g.end().attach(1, W)
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(1, g.active(1).pokemon_id, 0)).answer((revived.pokemon_id,))
        g.state = H.with_coin_results(g.state, TL)
        return g.do(UseAttack(1, 0)).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for label, change in (("player", edit(player=0)), ("target", edit(target=1)), ("not_revived", lambda log: log.pop(position(log, kind="bench_as_basic")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
