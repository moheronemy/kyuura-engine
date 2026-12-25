"""v0.468（docs/play-convention-tr142-v0.468.md）: 相手の「サイコクラッシュ」「ろうでん」「コアストリーム」は、［へんしん］のメタモンについているどの色のエネルギーカードも、その色として数える（TE1）プレイ用の
続行規約 PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1（開発用の集合 CS-KYUURA-PLAY-TR142@1。v0.420 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr107_v0_408 as T107
from tests import test_play_convention_tr109_v0_414 as T109
from tests import test_play_convention_tr114_v0_420 as T114
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TE1, SV5 = T107.TE1, T109.SV5
G, P, W, L = H.GRASS, H.PSYCHIC, H.WATER, H.LIGHTNING
MEWTWO, RAICHU, STARMIE = "ES1-022", "ES2-013", "neo3-034"
# ワザを使うポケモン: (盤面の書き方, ワザの位置, 経路, 聞く色)
ATTACKS = {"crash": ({"card": MEWTWO, "energy": [P]}, 0, "opponent_energy_cards", "psychic"),
           "storage": ({"card": RAICHU, "evolved_from": None, "energy": [L, L]}, 0, "opponent_energy_units", "water"),
           "core": ({"card": STARMIE, "evolved_from": None, "energy": [P, P, W]}, 1, "opponent_energy_presence", None)}


def fixed_evolution(card):
    from kyuura_engine.cards import load_card_pool

    pool = load_card_pool().definitions
    return next(c for c, d in sorted(pool.items()) if d.name_ja == pool[card].evolves_from and d.supported)


for _, (spec, *_rest) in ATTACKS.items():
    if "evolved_from" in spec:
        spec["evolved_from"] = fixed_evolution(spec["card"])


def board(name, key, energy=(W, G, P), bench=(H.CHANSEY,), active=None):
    """プレイヤー 0 のワザの前に、エネルギーカード ``energy`` のついたメタモン。"""
    state = H.build_test_state([{"active": dict(ATTACKS[name][0]), "bench": [H.CHANSEY], "deck": [W] * 9}, {"active": active or {"card": H.DITTO, "energy": list(energy)}, "bench": list(bench), "deck": [W] * 9}],
                               turn_number=7)
    return under(state, key)


def finish(state, color=None):
    """決定に答える: ポケモンは相手の対戦ポケモン、色は ``color``。"""
    while state.decision is not None and state.players[1].active is not None:
        d = state.decision
        pick = E.COLORS.index(color) if d.kind == E.SELECT_COLOR else state.players[1].active.pokemon_id if state.players[1].active.pokemon_id in d.options else d.options[0]
        state = apply_command(state, ResolveDecision(d.player, d.id, (pick,)))
    return state


def use(name):
    return UseAttack(0, ATTACKS[name][1])


def base(state, target="opponent_active"):
    return [e["steps"][0][1] for e in state.log if e["kind"] == "damage" and (e.get("target") or "opponent_active") == target]


class OpponentCountsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 142, "0.468.0", "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS", (TE1, SV5)
    REPLACES = T114.MoveEnergyTest.CONV
    PATHS = (*T114.MoveEnergyTest.PATHS, "opponent_energy_cards", "opponent_energy_units", "opponent_energy_presence")
    DOC, SHEET, CARDS = "play-convention-tr142-v0.468", "play-stop-decision-sheet-v0.465.md", (H.DITTO, MEWTWO, RAICHU, STARMIE)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), use(name), TE1) for name in ("crash", "core")]

    def test_the_previous_set_cannot_choose_the_transformed_pokemon(self):
        """「ろうでん」は、ほかのポケモンを選べるので宣言できる。メタモンだけが、選ぶと止まるポケモンだった。"""
        for n in (141, 142):
            state = apply_command(board("storage", tr(n)), use("storage"))
            ditto = state.players[1].active.pokemon_id
            self.assertEqual(ditto in state.decision.context_value("unresolved_choices", ()), n == 141)
            self.assertEqual(records(state, self.CONV), [])
            answer = ResolveDecision(0, state.decision.id, (ditto,))
            if n == 141:
                self.assertRaises(UnsupportedError, apply_command, state, answer)
            other = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].bench[0].pokemon_id,)))
            self.assertEqual(records(other, self.CONV), [])

    def test_counts_every_card(self):
        for name, energy in (("crash", (W, G, P)), ("crash", (W, W, W, W, P)), ("crash", (G,)), ("storage", (W, G, P)), ("storage", (G, G))):
            with self.subTest(name=name, energy=energy):
                state = board(name, tr(142), energy, bench=({"card": H.CHANSEY, "energy": [P, W, W]},))
                self.audited(state)
                done = finish(apply_command(state, use(name)))
                ditto = state.players[1].active
                extra = 1 if name == "crash" else 0  # 控えのポケモンについているカードは、もとの色で数える
                self.assertEqual(base(done), [10 * (len(energy) + extra)])
                (record,) = records(done, self.CONV)
                spec, index, element, color = ATTACKS[name]
                self.assertEqual([record[k] for k in ("player", "target_owner", "pokemon_id", "source", "element", "energy_type", "code")],
                                 [0, 1, ditto.pokemon_id, f"{spec['card']}#{index}", element, color, TE1])
                self.audited(done)

    def test_core_stream_hits_with_any_color(self):
        for color in E.EIGHT_COLORS:
            with self.subTest(color=color):
                state = board("core", tr(142), (G,), bench=({"card": H.CHANSEY, "energy": [W]}, H.CHANSEY))
                done = finish(apply_command(state, use("core")), color)
                self.assertEqual(done.players[1].active.damage, 20)
                self.assertEqual([p.damage for p in done.players[1].bench], [20 if color is E.EnergyType.WATER else 0, 0])
                self.assertEqual([r["energy_type"] for r in records(done, self.CONV)], [] if color is E.EnergyType.GRASS else [color.value])
                self.audited(done)

    def test_other_cases_are_unchanged(self):
        """控えのメタモン・聞かれた色のカードだけのメタモン・エネルギーのないメタモン。"""
        bench = {"active": {"card": H.CHANSEY, "energy": [P, W]}, "bench": ({"card": H.DITTO, "energy": [G, W, P]},)}
        for name, options in (("crash", bench), ("storage", bench), ("core", bench), ("crash", {"energy": (P, P)}), ("storage", {"energy": (W, W)}), ("crash", {"energy": ()}), ("core", {"energy": ()})):
            with self.subTest(name=name, options=options):
                done = [finish(apply_command(board(name, tr(n), **options), use(name)), E.EnergyType.WATER) for n in (141, 142)]
                self.assertEqual(*[[dict(e) for e in state.log] for state in done])
                self.assertEqual(records(done[1], self.CONV), [])
                self.audited(done[1])

    def test_special_energy_still_stops(self):
        for name in ("crash", "core"):
            with self.subTest(name=name), self.assertRaises(UnsupportedError) as caught:
                apply_command(board(name, tr(142), (G, H.DOUBLE_COLORLESS_ENERGY)), use(name))
            self.assertEqual(caught.exception.code, TE1)

    def test_super_transform_still_stops(self):
        for name in ("crash", "core"):
            state = H.build_test_state([{"active": dict(ATTACKS[name][0]), "bench": [H.CHANSEY], "deck": [W] * 9},
                                        {"active": {"card": T109.SUPER, "energy": [G, W]}, "bench": [H.CHANSEY], "deck": [W] * 9}], current_player=1, turn_number=8)
            state = H.with_coin_results(under(state, tr(142)), H.CoinSide.HEADS)
            state = apply_command(state, UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
            state = apply_command(state, ResolveDecision(1, state.decision.id, (state.players[0].active.pokemon_id,)))
            state = apply_command(state, EndTurn(1))
            with self.subTest(name=name), self.assertRaises(UnsupportedError) as caught:
                apply_command(state, use(name))
            self.assertEqual(caught.exception.code, SV5)

    def test_earlier_sites_are_the_same(self):
        """入れかえた規約の場面は、規約の名前のほかは TR141 と同じログ。"""
        plain = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        makes = {name: (lambda key, build=build, index=index, coins=coins: T109.finish(apply_command(H.with_coin_results(build(key), *coins) if coins else build(key), UseAttack(0, index))))
                 for name, (build, index, *_, coins) in T109.SITES.items()}
        makes |= {f"super_{name}": (lambda key, name=name, index=site[1]: T109.finish(apply_command(T109.site(name, key), UseAttack(0, index)))) for name, site in T109.SITES.items()}
        makes |= {f"move_{name}": (lambda key, build=build: T109.finish(apply_command(build(key), UseAttack(0, 1)))) for name, (build, _) in T114.BOARDS.items()}
        makes["dry_up"] = lambda key: T107.dry(T107.board(key))
        for name, make in makes.items():
            with self.subTest(name=name):
                done = [make(tr(n)) for n in (141, 142)]
                self.assertEqual(plain(done[0]), plain(done[1]))
                self.assertTrue(records(done[1], self.CONV))
                self.audited(done[1])

    def game(self, name):
        """正式な対戦開始からの局: 違う色のカードのついた、バトル場のメタモンに、ワザを使う。"""
        if name != "crash":
            spec, index = ATTACKS[name][:2]
            low, costs = spec["evolved_from"], spec["energy"]
            g = Game((deck({low: 4, spec["card"]: 4, costs[0]: 40}), deck({H.DITTO: 4, G: 10})), ((low, spec["card"], *costs[:2]), (H.DITTO, G, W)), conventions="CS-KYUURA-PLAY-TR142@1")
            g.place(0, low).place(1, H.DITTO).start().attach(0, costs[0]).end().attach(1, G).end().attach(0, costs[0]).evolve(0, spec["card"]).end().attach(1, W).end().attach(0, costs[0])
            g.do(UseAttack(0, index))
            g.state = finish(g.state, E.EnergyType.FIRE)
            return g.state
        g = Game((deck({MEWTWO: 4, P: 20}), deck({H.DITTO: 4, G: 10})), ((MEWTWO, P), (H.DITTO, G, W)), conventions="CS-KYUURA-PLAY-TR142@1")
        g.place(0, MEWTWO).place(1, H.DITTO).start().end().attach(1, G).end().end().attach(1, W).end().attach(0, P).do(UseAttack(0, 0))
        return g.answer_all().state

    def test_log_audit_from_the_start(self):
        done = self.game("crash")
        self.assertEqual((base(done), len(records(done, self.CONV))), ([20], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_log_audit_of_the_other_attacks_from_the_start(self):
        for name, expected in (("storage", 20), ("core", 20)):
            with self.subTest(name=name):
                done = self.game(name)
                self.assertEqual((base(done), len(records(done, self.CONV)), log_problems(done), s2a_problems(done), observation_problems(done)), ([expected], 1, [], [], []))
        done = self.game("storage")

        def more(log):
            hit = log[position(log, kind="damage")]
            hit["steps"] = ((hit["steps"][0][0], 10), *hit["steps"][1:])

        self.assertTrue([p for p in log_problems(rewritten(done, more)) if "［へんしん］のメタモン" in p])

    def test_audit_detects_tampering(self):
        at = lambda log: position(log, convention=self.CONV)
        for name in ATTACKS:
            done = finish(apply_command(board(name, tr(142)), use(name)), E.EnergyType.FIRE)
            self.assertEqual(s2a_problems(done), [])
            changes = [("owner", lambda log: log[at(log)].update(target_owner=0)), ("attack", lambda log: log[at(log)].update(source="PMCG1-001#7")), ("color", lambda log: log[at(log)].update(energy_type="colorless")),
                       ("element", lambda log: log[at(log)].update(element="own_energy_coins")), ("code", lambda log: log[at(log)].update(code=SV5, scene=SV5)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))]
            if name == "core":
                changes.append(("other_color", lambda log: log[at(log)].update(energy_type="grass")))
            for label, change in changes:
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
