"""v0.409（docs/copied-prehistoric-v0.409.md）: 変身したメタモンが、プテラ（neo3-042）の［げんしのきおく］を写して持てる（エンジンの未対応の解消。新しい裁定・続行規約はない）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, EvolvePokemon, ResolveDecision, Retreat, UseAttack, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

DITTO, SUPER, AERODACTYL, RAICHU, HD, W, F = "PMCG3-042", "ES2-032", "neo3-042", "PMCG1-038", H.CoinSide.HEADS, H.WATER, H.FIGHTING
AERO = {"card": AERODACTYL, "evolved_from": H.MYSTERIOUS_FOSSIL}
EVOLVED = {"card": RAICHU, "evolved_from": H.PIKACHU, "energy": [W, W, W]}


def options(state, player):
    return [(o.card_id, o.attack_index, o.route, o.grantors) for o in E.available_attacks(state, state.players[player].active)]


def super_board(opponent=EVOLVED, key=("CS-KYUURA-CURRENT", 1)):
    """［すごいへんしん］のメタモンが、自分のベンチのプテラに変身した状態。"""
    state = H.build_test_state([{"active": {"card": SUPER, "energy": [W] * 3}, "bench": [AERO, H.RATTATA]}, {"active": opponent, "bench": [H.RATTATA]}], turn_number=7)
    state = apply_command(H.with_coin_results(under(state, key), HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0, card=state.players[0].active.card))
    return apply_command(state, ResolveDecision(0, state.decision.id, (state.players[0].bench[0].pokemon_id,)))


class CopiedPrehistoricTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((s2a_problems(state), observation_problems(state), check_invariants(state)), ([], [], []))

    def test_facing_aerodactyl(self):
        """プテラの前の［へんしん］のメタモン: 姿とワザを写す。メタモンには重なったカードがないので、進化前のワザは増えない。どの集合でも同じ。"""
        for key in (("CS-KYUURA-CURRENT", 1), tr(107)):
            state = under(H.build_test_state([{"active": H.RATTATA, "bench": [AERO]}, {"active": {"card": DITTO, "energy": [W] * 3}, "bench": [H.RATTATA]}], turn_number=7), key)
            done = apply_command(state, Retreat(0, (), state.players[0].bench[0].card))
            self.assertEqual((E.form_problems(done), options(done, 1)), ([], [(AERODACTYL, 0, "form", ())]))
            self.audited(done)
            used = apply_command(H.with_coin_results(apply_command(done, EndTurn(0)), HD), UseAttack(1, 0))  # そらをとぶ
            hit = used.log[position(used.log, kind="damage")]
            self.assertEqual((dict(hit["steps"])["1 基本となる計算"], hit["resistance"], hit["amount"]), (30, True, 0))  # 「闘」の姿なので、プテラの抵抗力（闘 -30）で 0
            self.audited(used)

    def test_the_copied_power_works_for_both_players(self):
        """写した力は、もとのプテラの力といっしょに、進化ポケモンに進化前のワザを許可する。"""
        state = super_board()
        ditto, source = state.players[0].active, state.players[0].bench[0]
        self.assertEqual([o for o in options(state, 1) if o[2] == "prehistoric"], [(H.PIKACHU, i, "prehistoric", (ditto.pokemon_id, source.pokemon_id)) for i in (0, 1)])
        self.assertEqual([o[2] for o in options(state, 0)], ["form"])
        self.audited(state)
        turn = apply_command(state, EndTurn(0))
        used = apply_command(turn, UseAttack(1, 0, card=turn.players[1].active.evolution_stack[-1]))  # ピカチュウの「かじる」
        entry = used.log[position(used.log, kind="attack")]
        self.assertEqual((entry["route"], entry["grantors"], used.players[0].active.damage), ("prehistoric", (ditto.pokemon_id, source.pokemon_id), 10))
        self.audited(used)

    def test_the_copied_power_ends_with_the_form(self):
        """次の自分の番に［すごいへんしん］の「うら」でもどると、もとのプテラの力だけになる。"""
        state = apply_command(apply_command(super_board(), EndTurn(0)), EndTurn(1))
        back = apply_command(H.with_coin_results(state, H.CoinSide.TAILS), UsePokemonPower(0, state.players[0].active.pokemon_id, 0, card=state.players[0].active.card))
        self.assertEqual({o[3] for o in options(back, 1) if o[2] == "prehistoric"}, {(back.players[0].bench[0].pokemon_id,)})
        self.audited(back)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: メタモンの前にプテラが出て、おたがいにワザを使う。"""
        g = Game((deck({H.MYSTERIOUS_FOSSIL: 4, AERODACTYL: 4, H.RATTATA: 4}), deck({DITTO: 4, H.CHANSEY: 4})), ((H.MYSTERIOUS_FOSSIL, AERODACTYL, H.RATTATA), (DITTO, H.CHANSEY)),
                 conventions="CS-KYUURA-PLAY-TR107@1")
        g.place(0, H.RATTATA).place(1, DITTO, (H.CHANSEY,)).start().trainer(0, H.MYSTERIOUS_FOSSIL).end().attach(1).end()
        fossil = g.state.players[0].bench[0]
        g.do(EvolvePokemon(0, g.uid(0, AERODACTYL), fossil.pokemon_id)).do(Retreat(0, (), g.state.players[0].bench[0].card)).end().attach(1).end(2).attach(1)
        g.state = H.with_coin_results(g.state, HD)
        done = g.do(UseAttack(1, 0)).answer_all().end().state
        self.assertEqual([(e["amount"], e["resistance"]) for e in done.log if e["kind"] == "damage"], [(0, True)])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done), check_invariants(done)), ([], [], [], []))


if __name__ == "__main__":
    unittest.main()
