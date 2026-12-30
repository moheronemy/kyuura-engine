"""v0.568（docs/play-convention-tr166-v0.568.md）: 自分の場についているレインボーエネルギーは、控えのカードを選ぶワザや特殊能力でも「○」エネルギーカードとして数え、選べる（RB1）プレイ用の
続行規約 PC-RAINBOW-AS-TYPED-OWN-FIELD@1（開発用の集合 CS-KYUURA-PLAY-TR166@1。v0.429 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import itertools
import unittest

from kyuura_engine import AttachEnergy, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr120_v0_429 as T120
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

RB1, RAINBOW, R, W, P, G, L = T120.RB1, T120.RAINBOW, H.FIRE, H.WATER, H.PSYCHIC, H.GRASS, H.LIGHTNING
HEADS, TAILS = H.CoinSide.HEADS, H.CoinSide.TAILS
MAGMAR, TYPHLOSION, CHARIZARD, BELLSPROUT, GASTLY, RAIKOU = "QSG-012", "neo4-022", "PF2-009", "PMCG5-010", "PMCG6-049", "neo3-029"
FIRE_BURN, FIRE_RUSH = 0, 1


def mon(card, *energy, **extra):
    below = {TYPHLOSION: ["neo1-018", "neo4-020"], CHARIZARD: ["PMCG1-014", "PMCG1-017"]}.get(card)
    return {"card": card, "energy": list(energy), **({"evolved_from": below} if below else {}), **extra}


def board(key, active, bench=(), hand=(), foe=H.CHANSEY):
    state = H.build_test_state([{"active": active, "bench": list(bench), "hand": list(hand)}, {"active": mon(foe, W, W), "bench": [H.CHANSEY, H.RATTATA]}], turn_number=7, current_player=0)
    return under(state, key)


def burning(key, energy=(RAINBOW,)):
    return board(key, mon(MAGMAR, R, R, R), [mon(H.CHANSEY, *energy)])


def rushing(key):
    return board(key, mon(TYPHLOSION, R, R, R), [mon(H.CHANSEY, RAINBOW)])


def soaking(key):
    return board(key, H.CHANSEY, [mon(BELLSPROUT), mon(H.CHANSEY, G, RAINBOW)])


def raising(key):
    return board(key, H.CHANSEY, [mon(CHARIZARD), mon(H.CHANSEY, RAINBOW)])


def attaching(card, energy=RAINBOW):
    return lambda key: board(key, mon(card), [H.CHANSEY], [energy])


def attach(state, energy=RAINBOW):
    me = state.players[0]
    return AttachEnergy(0, H.uids(state, 0, "hand", energy)[0], me.active.card)


def power(state, at):
    pokemon = state.players[0].bench[at]
    return UsePokemonPower(0, pokemon.pokemon_id, 0)


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


class OwnFieldRainbowTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 166, "0.568.0", "PC-RAINBOW-AS-TYPED-OWN-FIELD", (RB1,), T120.OpponentRainbowTest.CONV
    PATHS = (*T120.OpponentRainbowTest.PATHS, "own_bench_cards", "power_field_cards", "max_hp_cards", "attach_from_hand")
    DOC, SHEET, CARDS = "play-convention-tr166-v0.568", "play-stop-decision-sheet-v0.562.md", (MAGMAR, TYPHLOSION, CHARIZARD, BELLSPROUT, GASTLY, RAIKOU, RAINBOW)

    def stops(self):
        yield "burn", burning, UseAttack(0, FIRE_BURN), RB1
        yield "rush", rushing, UseAttack(0, FIRE_RUSH), RB1
        yield "soak", soaking, power(soaking(C.DEFAULT_SET), 0), RB1
        for card in (GASTLY, RAIKOU):
            build = attaching(card)
            yield card, build, attach(build(C.DEFAULT_SET)), RB1

    def test_fire_burn_with_bench_energy(self):
        state = apply_command(burning(tr(166), (R, RAINBOW, W)), UseAttack(0, FIRE_BURN))
        self.audited(state)
        me = state.players[0]
        rainbow, fire = me.bench[0].energy[1], me.bench[0].energy[0]
        self.assertEqual(set(state.decision.options), {*me.active.energy, fire, rainbow})
        self.assertEqual([(r["pokemon_id"], r["energy_type"], "element" in r) for r in records(state, self.CONV)], [(me.bench[0].pokemon_id, "fire", False)])
        damage = {}
        for cards in ((), (fire,), (rainbow,), (fire, rainbow)):
            done = answer(state, *cards)
            damage[cards] = done.players[1].active.damage
            self.assertTrue(set(cards) <= set(done.players[0].discard))
            self.audited(done)
        self.assertEqual([damage[c] - damage[()] for c in ((fire,), (rainbow,), (fire, rainbow))], [10, 10, 20])

    def test_fire_rush(self):
        state = apply_command(H.with_coin_results(rushing(tr(166)), HEADS, TAILS), UseAttack(0, FIRE_RUSH))
        rainbow = state.players[0].bench[0].energy[0]
        done = answer(state, state.players[0].active.energy[0], rainbow)
        self.assertEqual((done.players[1].active.damage, rainbow in done.players[0].discard), (40, True))
        self.audited(done)

    def test_powers_move_the_rainbow_energy(self):
        """つけかえでは 10 ダメージを受けない。レインボーエネルギーを選ばなければ、記録はない。"""
        for build in (soaking, raising):
            state = build(tr(166))
            state = apply_command(state, power(state, 0))
            self.audited(state)
            holder = state.players[0].bench[1]
            rainbow = holder.energy[-1]
            self.assertIn(rainbow, state.decision.options)
            for cards in itertools.chain([(rainbow,)], [state.decision.options] if len(state.decision.options) > 1 else [], [state.decision.options[:1]] if state.decision.options[0] != rainbow else []):
                with self.subTest(build=build.__name__, cards=cards):
                    done = answer(state, *cards)
                    user = done.players[0].bench[0]
                    self.assertEqual((set(user.energy), user.damage), (set(cards), 0))
                    self.assertEqual([(r["pokemon_id"], r["element"]) for r in records(done, self.CONV)], [(holder.pokemon_id, "power_field_cards")] if rainbow in cards else [])
                    self.audited(done)

    def test_gaseous_form_counts_it(self):
        state = attaching(GASTLY)(tr(166))
        hp = E.max_hp(state, state.players[0].active)
        done = apply_command(state, attach(state))
        pokemon = done.players[0].active
        self.assertEqual((E.max_hp(done, pokemon), pokemon.damage), (hp + 10, 10))
        self.assertEqual([(r["pokemon_id"], r["energy_type"], r["element"]) for r in records(done, self.CONV)], [(pokemon.pokemon_id, "psychic", "max_hp_cards")])
        self.audited(done)
        again = apply_command(done, PlayTrainer(0, H.uids(done, 0, "hand", H.POTION)[0])) if H.uids(done, 0, "hand", H.POTION) else done
        self.assertEqual(len(records(again, self.CONV)), 1)

    def test_raikou_does_not_react(self):
        for energy, switched, count in ((RAINBOW, False, 1), (L, True, 0)):
            with self.subTest(energy=energy):
                state = attaching(RAIKOU, energy)(tr(166))
                foe = state.players[1].active.pokemon_id
                done = apply_command(state, attach(state, energy))
                done = answer(done, done.decision.options[0]) if done.decision is not None else done
                self.assertEqual((done.players[1].active.pokemon_id != foe, done.players[0].active.damage), (switched, 0 if switched else 10))
                self.assertEqual([r["element"] for r in records(done, self.CONV)], ["attach_from_hand"] * count)
                self.audited(done)

    def test_other_powers_still_stop(self):
        """［ほのおでかいふく］は、この規約の場面ではない。"""
        state = attaching("PMCG6-033")(tr(166))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, attach(state))
        self.assertEqual(caught.exception.code, RB1)

    def test_earlier_paths_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for run in (lambda n: T120.T107.dry(T120.dry(tr(n))), lambda n: apply_command(T120.crush(tr(n)), UseAttack(0, T120.CRUSH))):
            done = [run(n) for n in (165, 166)]
            self.assertEqual(name(done[0]), name(done[1]))
            self.assertTrue(records(done[1], self.CONV))
            self.audited(done[1])
        self.assertEqual(*[[dict(e) for e in apply_command(burning(tr(n), (R, W)), UseAttack(0, FIRE_BURN)).log] for n in (165, 166)])

    def test_audit_finds_tampering(self):
        at = lambda log: position(log, convention=self.CONV)
        state = raising(tr(166))
        state = apply_command(state, power(state, 0))
        moved = answer(state, state.decision.options[0])
        gas, thunder = (apply_command(s, attach(s)) for s in (attaching(GASTLY)(tr(166)), attaching(RAIKOU)(tr(166))))
        for done in (moved, gas, thunder):
            for label, change in (("source", lambda log: log[at(log)].update(source="PMCG1-032@power0")), ("color", lambda log: log[at(log)].update(energy_type="grass")),
                                  ("element", lambda log: log[at(log)].update(element="own_bench_cards"))):
                with self.subTest(label=label, element=records(done, self.CONV)[0]["element"]):
                    self.assertTrue(s2a_problems(rewritten(done, change)))
        self.assertTrue(s2a_problems(rewritten(moved, lambda log: log.pop(at(log)))))


if __name__ == "__main__":
    unittest.main()
