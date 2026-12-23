"""v0.414（docs/play-convention-tr109-v0.414.md）: ［すごいへんしん］のメタモンのエネルギーカードは、数える・トラッシュするときも、どの色としてもあつかう（SV5）プレイ用の続行規約
PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1（開発用の集合 CS-KYUURA-PLAY-TR109@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr28_v0_275 as T28
from tests import test_play_convention_tr51_v0_330 as T51
from tests import test_play_convention_tr97_v0_393 as T97
from tests import test_play_convention_tr105_v0_406 as T105
from tests import test_play_convention_tr107_v0_408 as T107
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

SV5, SUPER = "UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS", "ES2-032"  # メタモン（すごいへんしん。HP 40）
G, P, R, W, HD, TL = H.GRASS, H.PSYCHIC, H.FIRE, H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS

# 場面（名前 → ［へんしん］の規約のテストの盤面・ワザの位置・要素・聞く色・ワザのコイン）
SITES = {
    "water_gun": (lambda key: T28.board("water_gun", key), 0, "extra_energy_damage", "water", ()),
    "ember": (lambda key: T28.board("ember", key), 1, "discard_own_energy", "fire", ()),
    "mixed": (T51.board, 0, "extra_energy_damage_mixed", "water", ()),
    "scorching": (lambda key: T97.board("scorching", key), 0, "discard_each_type", None, (HD,)),
    "inferno": (lambda key: T97.board("inferno", key), 0, "optional_discard_bonus", "fire", ()),
    "spikes": (lambda key: T105.board("spikes", key), 1, "own_energy_coins", "water", (HD, TL, HD, TL)),
}


def transformed(build, key, *coins):
    """［へんしん］のメタモンの盤面 ``build`` の、メタモンを［すごいへんしん］のメタモンにして、相手の対戦ポケモンに変身した状態。"""
    with mock.patch.object(H, "DITTO", SUPER):
        state = build(key)
    state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].active.pokemon_id,)))
    return H.with_coin_results(state, *coins) if coins else state


def site(name, key):
    build, _, _, _, coins = SITES[name]
    return transformed(build, key, *coins)


def finish(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, tuple(d.options[:max(1, d.min_choices)])))
    return state


def dry_up(key, energy=(G, P, G)):
    """プレイヤー 1 の［すごいへんしん］のメタモンが変身したあと、プレイヤー 0 のファイヤーの番。"""
    state = H.build_test_state([{"active": {"card": T107.MOLTRES, "energy": [R, R]}, "bench": [H.RATTATA]}, {"active": {"card": SUPER, "energy": list(energy)}, "bench": [H.CHANSEY]}],
                               current_player=1, turn_number=8)
    state = H.with_coin_results(T107.under(state, key), HD)
    state = apply_command(state, UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
    state = apply_command(state, ResolveDecision(1, state.decision.id, (state.players[0].active.pokemon_id,)))
    return H.with_coin_results(apply_command(state, EndTurn(1)), HD, TL)


class SuperTransformEnergyTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 109, "0.414.0", "PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR", (SV5,)
    PATHS = ("extra_energy_damage", "discard_own_energy", "extra_energy_damage_mixed", "discard_each_type", "optional_discard_bonus", "own_energy_coins", "opponent_discard_until_tails")
    DOC, SHEET, CARDS = "play-convention-tr109-v0.414", "play-stop-decision-sheet-v0.410.md", (SUPER,)

    def stops(self):
        return [(name, lambda key, name=name: site(name, key), UseAttack(0, index), SV5) for name, (_, index, *_) in SITES.items()]

    def test_every_site_gives_the_same_result_as_transform(self):
        """変身のもとが同じなら、［へんしん］のメタモンと同じダメージ・同じ枚数のトラッシュ。"""
        for name, (build, index, element, color, coins) in SITES.items():
            with self.subTest(name=name):
                classic = build(tr(109))
                results = [finish(apply_command(state, UseAttack(0, index))) for state in (H.with_coin_results(classic, *coins) if coins else classic, site(name, tr(109)))]
                seen = [([e["amount"] for e in s.log if e["kind"] == "damage"], sum(e["kind"] == "discard_attached_energy" for e in s.log)) for s in results]
                self.assertEqual(*seen)
                found = records(results[1], self.CONV)
                self.assertEqual({(e["player"], e["target_owner"], e["element"]) for e in found}, {(0, 0, element)})
                if color is not None:
                    self.assertEqual([e["energy_type"] for e in found], [color])
                self.assertEqual(records(results[0], self.CONV), [])
                self.audited(results[1])

    def test_opponent_discards_any_card(self):
        with self.assertRaises(UnsupportedError) as caught:
            state = dry_up(tr(108))
            T107.dry(state, state.players[1].active.pokemon_id)
        self.assertEqual(caught.exception.code, SV5)
        state = dry_up(tr(109))
        state = T107.dry(state, state.players[1].active.pokemon_id)
        energy = tuple(state.players[1].active.energy)
        self.assertEqual(state.decision.options, energy)
        done = apply_command(state, ResolveDecision(0, state.decision.id, (energy[1],)))
        self.assertEqual(T107.discarded(done), [energy[1]])
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["element"], record["energy_type"]), (0, 1, "opponent_discard_until_tails", "water"))
        self.audited(done)

    def test_special_energy_still_stops(self):
        state = transformed(lambda key: T28.board("ember", key, energy=[W, H.DOUBLE_COLORLESS_ENERGY]), tr(109))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 1))
        self.assertEqual(caught.exception.code, SV5)

    def test_other_cases_are_unchanged(self):
        """聞かれた色だけのとき・［へんしん］のメタモンの場面は、TR108 と同じログ。"""
        for make in (lambda n: transformed(lambda key: T28.board("ember", key, energy=[R, R]), tr(n)), lambda n: T28.board("ember", tr(n))):
            self.assertEqual(*[[dict(e) for e in finish(apply_command(make(n), UseAttack(0, 1))).log] for n in (108, 109)])

    def test_from_the_start(self):
        g = Game((deck({SUPER: 4, W: 20}), deck({H.CHARMANDER: 4})), ((SUPER, W, W), (H.CHARMANDER,)), conventions="CS-KYUURA-PLAY-TR109@1")
        g.place(0, SUPER).place(1, H.CHARMANDER).start().attach(0, W).end(2).attach(0, W)
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.active(1).pokemon_id,)).do(UseAttack(0, 1))
        done = g.answer_all().state
        self.assertEqual(E.form_def(done, done.players[0].active).id, H.CHARMANDER)
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(site("ember", tr(109)), UseAttack(0, 1)))
        at = lambda log: position(log, convention=self.CONV)
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("other_owner", lambda log: log[at(log)].update(target_owner=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{H.CHARMANDER}#0")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="colorless")), ("other_element", lambda log: log[at(log)].update(element="opponent_discard_until_tails")),
                              ("other_card", lambda log: log[position(log, kind="super_transform")].update(pokemon_id=99)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
