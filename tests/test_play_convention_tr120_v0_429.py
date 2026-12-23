"""v0.429（docs/play-convention-tr120-v0.429.md）: 相手のポケモンについているレインボーエネルギーも、ワザの説明の「○」エネルギーカードとして数え、選べる（RB1）プレイ用の続行規約
PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1（開発用の集合 CS-KYUURA-PLAY-TR120@1。v0.357 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr66_v0_357 as T66
from tests import test_play_convention_tr107_v0_408 as T107
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

RB1, RAINBOW, W, R, P, HD, TL = T66.RB1, H.RAINBOW_ENERGY, H.WATER, H.FIRE, H.PSYCHIC, H.CoinSide.HEADS, H.CoinSide.TAILS
MOLTRES, MEWTWO = T107.MOLTRES, "ES1-022"  # ファイヤー（0: ドライアップ）・ミュウツー（サイコクラッシュ）


def dry(key, *sides, energy=(P, W, RAINBOW), bench=()):
    state = H.build_test_state([{"active": {"card": MOLTRES, "energy": [R, R]}, "bench": [H.RATTATA]}, {"active": {"card": H.CHANSEY, "energy": list(energy)}, "bench": list(bench)}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD, TL))), key)


def crush(key, active=(P, RAINBOW), bench=(RAINBOW, W)):
    state = H.build_test_state([{"active": {"card": MEWTWO, "energy": [P, P, P]}, "bench": [H.RATTATA]},
                                {"active": {"card": H.LAPRAS, "energy": list(active)}, "bench": [{"card": H.RATTATA, "energy": list(bench)}]}], turn_number=7)
    return under(state, key)


CRUSH = next(i for i, a in enumerate(T66.POOL[MEWTWO].attacks) if a.name_ja == "サイコクラッシュ")


class OpponentRainbowTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 120, "0.429.0", "PC-RAINBOW-AS-TYPED-OPPONENT-CARD", (RB1,), T66.RainbowUnitsTest.CONV
    PATHS, DOC, SHEET = (*T66.RainbowUnitsTest.PATHS, "opponent_attached_cards"), "play-convention-tr120-v0.429", "play-stop-decision-sheet-v0.426.md"
    CARDS = (MOLTRES, MEWTWO, RAINBOW)

    def stops(self):
        return [("dry_up", dry, UseAttack(0, 0), RB1), ("psychic_crush", crush, UseAttack(0, CRUSH), RB1)]

    def test_dry_up_chooses_the_rainbow_energy(self):
        state = T107.dry(dry(tr(120)))
        psychic, water, rainbow = state.players[1].active.energy
        self.assertEqual((state.decision.player, state.decision.options, state.decision.min_choices), (0, (water, rainbow), 1))
        self.audited(state)
        for card in (water, rainbow):
            done = apply_command(state, ResolveDecision(0, state.decision.id, (card,)))
            self.assertEqual((T107.discarded(done), card in done.players[1].discard), ([card], True))
            (record,) = records(done, self.CONV)
            self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "energy_type")], [0, f"{MOLTRES}#0", done.players[1].active.pokemon_id, "water"])
            self.audited(done)

    def test_dry_up_with_other_numbers_of_heads(self):
        for heads, count in ((0, 0), (2, 2), (4, 2)):
            with self.subTest(heads=heads):
                done = T107.dry(dry(tr(120), *(HD,) * heads, TL))
                self.assertIsNone(done.decision)
                self.assertEqual((len(T107.discarded(done)), len(records(done, self.CONV))), (count, 1))
                self.audited(done)

    def test_psychic_crush_counts_it(self):
        """相手の場の「超」1 枚とレインボーエネルギー 2 枚で、30 ダメージ。"""
        done = apply_command(crush(tr(120)), UseAttack(0, CRUSH))
        self.assertEqual(done.players[1].active.damage, 30)
        self.assertEqual({r["pokemon_id"] for r in records(done, self.CONV)}, {p.pokemon_id for p in done.players[1].in_play()})
        self.audited(done)

    def test_the_number_of_energy_still_stops(self):
        state = T66.board(tr(120), T66.RAICHU, (H.LIGHTNING, H.LIGHTNING), opponent=T66.T61.mon(H.CHANSEY, (W, RAINBOW)))
        with self.assertRaises(UnsupportedError) as caught:
            T66.finish(apply_command(state, UseAttack(0, 0)))
        self.assertEqual(caught.exception.code, RB1)

    def test_other_cases_are_unchanged(self):
        for run in (lambda n: T107.dry(dry(tr(n), energy=(P, W, W))), lambda n: apply_command(crush(tr(n), (P, W), (P,)), UseAttack(0, CRUSH))):
            self.assertEqual(*[[dict(e) for e in run(n).log] for n in (119, 120)])
        for build, index in ((T66.board, 0), (T66.T54.board, 0), (T66.T54.board, 1)):
            done = [T66.finish(apply_command(build(tr(n)), UseAttack(0, index))) for n in (119, 120)]
            self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in d.log] for d in done])
            self.assertTrue(records(done[1], self.CONV))
            self.audited(done[1])

    def game(self):
        """正式な対戦開始からの局: レインボーエネルギーのついた相手に、「おもて」2 回の「ドライアップ」を使う。"""
        g = Game((deck({MOLTRES: 4, R: 12}), deck({H.CHANSEY: 4, RAINBOW: 4})), ((MOLTRES, R, R), (H.CHANSEY, RAINBOW, W)), conventions="CS-KYUURA-PLAY-TR120@1")
        g.place(0, MOLTRES).place(1, H.CHANSEY).start().attach(0, R).end().attach(1, RAINBOW).end().attach(0, R).end().attach(1, W).end()
        g.state = H.with_coin_results(g.state, HD, HD, TL)
        return g.do(UseAttack(0, 0)).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((len(records(done, self.CONV)), len(T107.discarded(done))), (1, 2))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_log_audit_of_psychic_crush(self):
        g = Game((deck({MEWTWO: 4, P: 20}), deck({H.LAPRAS: 4, RAINBOW: 4})), ((MEWTWO, P, P, P), (H.LAPRAS, RAINBOW)), conventions="CS-KYUURA-PLAY-TR120@1")
        g.place(0, MEWTWO).place(1, H.LAPRAS).start().attach(0, P).end().attach(1, RAINBOW).end().attach(0, P).end(2).attach(0, P)
        done = g.do(UseAttack(0, CRUSH)).end().state
        self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [10])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("attack", lambda log: log[at(log)].update(source=f"{MOLTRES}#1")), ("color", lambda log: log[at(log)].update(energy_type="colorless")),
                              ("pokemon", lambda log: log[at(log)].update(pokemon_id=None)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
