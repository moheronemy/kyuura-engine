"""v0.420（docs/play-convention-tr114-v0.420.md）: 変身しているメタモンの「デンキとばし」は、どの色の基本エネルギーカードも「雷」として、控えにつけかえられる（TE1・SV5）プレイ用の続行規約
PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1（開発用の集合 CS-KYUURA-PLAY-TR114@1。v0.408 と v0.414 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr107_v0_408 as T107
from tests import test_play_convention_tr109_v0_414 as T109
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TE1, SV5, SUPER = T107.TE1, T109.SV5, T109.SUPER
G, P, L, W, HD = H.GRASS, H.PSYCHIC, H.LIGHTNING, H.WATER, H.CoinSide.HEADS
ELECTABUZZ, ELECTABUZZ_PROMO, FLAAFFY = "GD3-010", "PR1-040", {"card": "neo1-041", "evolved_from": "NIP2-018"}  # マチスのエレブー（2 枚）・モココ（どれも 1: デンキとばし）


def classic(key, energy=(P, G), bench=(H.CHANSEY, H.RATTATA), target=ELECTABUZZ):
    """［へんしん］のメタモンが、相手のマチスのエレブーの姿になっている番。"""
    return under(H.build_test_state([{"active": {"card": H.DITTO, "energy": list(energy)}, "bench": list(bench)}, {"active": target, "bench": [H.RATTATA]}], turn_number=7), key)


def super_form(key, energy=(P, G), bench=(H.CHANSEY, H.RATTATA)):
    return T109.transformed(lambda k: classic(k, energy, bench), key)


BOARDS = {"transform": (classic, TE1), "super": (super_form, SV5)}


def answer(state, choice):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, (choice,)))


class MoveEnergyTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 114, "0.420.0", "PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED", (TE1, SV5)
    REPLACES = (T107.OpponentDiscardTest.CONV, T109.SuperTransformEnergyTest.CONV)
    PATHS = (*T109.SuperTransformEnergyTest.PATHS, "move_one_energy")
    DOC, SHEET, CARDS = "play-convention-tr114-v0.420", "play-stop-decision-sheet-v0.417.md", (H.DITTO, SUPER, ELECTABUZZ)

    def stops(self):
        return [(name, build, UseAttack(0, 1), code) for name, (build, code) in BOARDS.items()]

    def test_moves_any_card_to_the_bench(self):
        for name, (build, code) in BOARDS.items():
            for pick in (0, 1):
                with self.subTest(name=name, pick=pick):
                    state = apply_command(build(tr(114)), UseAttack(0, 1))
                    ditto = state.players[0].active
                    cards = tuple(ditto.energy)
                    self.assertEqual((state.decision.kind, state.decision.player, state.decision.options, state.decision.min_choices), ("move_energy", 0, cards, 1))
                    (record,) = records(state, self.CONV)
                    self.assertEqual([record[k] for k in ("player", "target_owner", "pokemon_id", "source", "element", "energy_type", "code")],
                                     [0, 0, ditto.pokemon_id, f"{ELECTABUZZ}#1", "move_one_energy", "lightning", code])
                    self.audited(state)
                    state = answer(state, cards[pick])
                    self.audited(state)
                    target = state.players[0].bench[1]
                    done = answer(state, target.pokemon_id)
                    self.assertEqual((done.players[0].bench[1].energy, done.players[0].active.energy, done.current_player), ([cards[pick]], [cards[1 - pick]], 1))
                    self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [20])
                    self.assertEqual(len(records(done, self.CONV)), 1)
                    self.audited(done)

    def test_without_a_bench_the_card_is_discarded(self):
        for name, (build, _) in BOARDS.items():
            with self.subTest(name=name):
                state = apply_command(build(tr(114), bench=()), UseAttack(0, 1))
                card = state.decision.options[1]
                done = answer(state, card)
                self.assertIn(card, done.players[0].discard)
                self.assertEqual(len(done.players[0].active.energy), 1)
                self.audited(done)

    def test_the_other_cards_with_the_attack(self):
        for target in (ELECTABUZZ_PROMO, FLAAFFY):
            state = apply_command(classic(tr(114), energy=(P, G, W), target=target), UseAttack(0, 1))
            self.assertEqual(len(state.decision.options), 3)

    def test_special_energy_still_stops(self):
        for name, (build, _) in BOARDS.items():
            with self.subTest(name=name), self.assertRaises(UnsupportedError) as caught:
                apply_command(build(tr(114), energy=(P, H.DOUBLE_COLORLESS_ENERGY)), UseAttack(0, 1))
            self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_SPECIAL_ENERGY")  # TE2（ワザに必要なエネルギーの確かめが先に止める）

    def test_lightning_only_is_unchanged(self):
        for name, (build, _) in BOARDS.items():
            with self.subTest(name=name):
                self.assertEqual(*[[dict(e) for e in T109.finish(apply_command(build(tr(n), energy=(L, L)), UseAttack(0, 1))).log] for n in (113, 114)])

    def test_earlier_sites_are_the_same(self):
        """入れかえた 2 つの規約の場面は、規約の名前のほかは TR113 と同じログ。"""
        plain = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for name, (build, index, *_, coins) in T109.SITES.items():
            for label, make in (("transform", lambda key: H.with_coin_results(build(key), *coins) if coins else build(key)), ("super", lambda key: T109.site(name, key))):
                with self.subTest(name=name, label=label):
                    done = [T109.finish(apply_command(make(tr(n)), UseAttack(0, index))) for n in (113, 114)]
                    self.assertEqual(plain(done[0]), plain(done[1]))
                    self.assertTrue(records(done[1], self.CONV))
                    self.audited(done[1])
        done = [T107.dry(T107.board(tr(n))) for n in (113, 114)]
        self.assertEqual(plain(done[0]), plain(done[1]))
        self.audited(done[1])
        done = []
        for n in (113, 114):
            state = T109.dry_up(tr(n))
            done.append(T107.dry(state, state.players[1].active.pokemon_id))
        self.assertEqual(plain(done[0]), plain(done[1]))
        self.audited(done[1])

    def test_from_the_start(self):
        g = Game((deck({H.DITTO: 4, H.CHANSEY: 4, W: 20}), deck({ELECTABUZZ: 4})), ((H.DITTO, H.CHANSEY, W, W), (ELECTABUZZ,)), conventions="CS-KYUURA-PLAY-TR114@1")
        g.place(0, H.DITTO, (H.CHANSEY,)).place(1, ELECTABUZZ).start().attach(0, W).end(2).attach(0, W).do(UseAttack(0, 1))
        done = g.answer_all().state
        self.assertEqual((len(done.players[0].bench[0].energy), len(records(done, self.CONV))), (1, 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        at = lambda log: position(log, convention=self.CONV)
        for name, (build, code) in BOARDS.items():
            done = T109.finish(apply_command(build(tr(114)), UseAttack(0, 1)))
            self.assertEqual(s2a_problems(done), [])
            other = SV5 if code == TE1 else TE1
            for label, change in (("owner", lambda log: log[at(log)].update(target_owner=1)), ("attack", lambda log: log[at(log)].update(source=f"{ELECTABUZZ}#0")),
                                  ("color", lambda log: log[at(log)].update(energy_type="colorless")), ("element", lambda log: log[at(log)].update(element="move_all_energy")),
                                  ("code", lambda log: log[at(log)].update(code=other, scene=other)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
