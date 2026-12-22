"""v0.333（docs/play-convention-tr54-v0.333.md）: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーカードとして数える・選べる（RB1）プレイ用の続行規約
PC-RAINBOW-AS-TYPED-OWN-CARD@1（開発用の集合 CS-KYUURA-PLAY-TR54@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H10 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.cards import EnergyType
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

RB1 = "UNRESOLVED_RAINBOW_ENERGY_TYPE"
MAREEP, FLAAFFY, CHARMANDER = "neo1-038", "neo1-041", H.CHARMANDER  # モココ（0: ほうでん、1: デンキとばし）・ヒトカゲ（1: ひのこ。「炎」エネルギーカードを 1 枚トラッシュ）
LT, RAINBOW = H.LIGHTNING, H.RAINBOW_ENERGY
HD, TL = CoinSide.HEADS, CoinSide.TAILS


def board(key, card=FLAAFFY, energy=(LT, RAINBOW, LT), *sides, bench=(H.RATTATA,), base=MAREEP):
    active = T61.mon(card, energy) if base is None else T61.mon(card, energy, evolved_from=base)
    return under(H.with_coin_results(T61.table(active, bench=bench, opponent_active=T61.mon(H.CHANSEY)), *(sides or (HD, HD, HD))), key)


def ember(key):
    return board(key, CHARMANDER, (H.FIRE, RAINBOW), base=None)


def rainbow_of(state):
    return next(u for u in state.players[0].active.energy if state.cards[u].card_id == RAINBOW)


class RainbowCardTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 54, "0.333.0", "PC-RAINBOW-AS-TYPED-OWN-CARD", (RB1,)
    PATHS, DOC = ("own_attached_cards",), "play-convention-tr54-v0.333"
    CARDS = (FLAAFFY, RAINBOW)

    def stops(self):
        return [("discharge", board, UseAttack(0, 0), RB1), ("hop", board, UseAttack(0, 1), RB1), ("ember", ember, UseAttack(0, 1), RB1)]

    def test_discharge_counts_the_rainbow_card(self):
        """「ほうでん」: 「雷」2 枚とレインボーエネルギー 1 枚をすべてトラッシュし、3 枚のコインを投げる。"""
        for sides, heads in (((HD, HD, HD), 3), ((HD, TL, TL), 1)):
            with self.subTest(heads=heads):
                state = board(tr(54), FLAAFFY, (LT, RAINBOW, LT), *sides)
                attached = tuple(state.players[0].active.energy)
                done = apply_command(state, UseAttack(0, 0))
                log = done.log[len(state.log):]
                self.assertEqual(tuple(e["energy"] for e in log if e["kind"] == "discard_energy"), attached)
                self.assertEqual(sum(e["kind"] == "coin_flip" for e in log), 3)
                self.assertEqual([e["amount"] for e in log if e["kind"] == "damage"], [30 * heads])
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["source"], record["energy_type"]), (0, f"{FLAAFFY}#0", "lightning"))
                self.audited(done)

    def test_the_rainbow_card_can_be_moved(self):
        """「デンキとばし」: レインボーエネルギーを選んで、控えにつけかえられる（手札から出したのではないので、10 ダメージはない）。"""
        state = board(tr(54))
        asked = apply_command(state, UseAttack(0, 1))
        self.assertEqual(asked.decision.options, tuple(state.players[0].active.energy))
        card = rainbow_of(state)
        chosen = apply_command(asked, ResolveDecision(0, asked.decision.id, (card,)))
        self.audited(chosen)
        done = apply_command(chosen, ResolveDecision(0, chosen.decision.id, chosen.decision.options[:1]))
        self.assertEqual((done.players[0].bench[0].energy, done.players[0].bench[0].damage), ([card], 0))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_either_card_can_be_discarded_for_ember(self):
        state = ember(tr(54))
        asked = apply_command(state, UseAttack(0, 1))
        for card in asked.decision.options:
            done = apply_command(asked, ResolveDecision(0, asked.decision.id, (card,)))
            self.assertIn(card, done.players[0].discard)
            self.audited(done)
        self.assertEqual(asked.decision.options, tuple(state.players[0].active.energy))

    def test_only_during_the_attack(self):
        """数える・選べるカードが広がるのは、規約の記録のあるワザのあいだだけ。"""
        state = board(tr(54))
        active = state.players[0].active
        asked = apply_command(state, UseAttack(0, 1))
        self.assertEqual(len(E.attached_basic_energy(state, active, EnergyType.LIGHTNING)), 2)
        self.assertEqual(len(E.attached_basic_energy(asked, asked.players[0].active, EnergyType.LIGHTNING)), 3)
        self.assertEqual(len(E.attached_basic_energy(asked, asked.players[0].active, EnergyType.FIRE)), 0)
        done = asked
        while done.decision is not None and done.turn_number == state.turn_number:
            done = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options[:1]))
        self.assertEqual(len(E.attached_basic_energy(done, done.players[0].active, EnergyType.LIGHTNING)), 1)

    def test_unchanged_cases(self):
        """レインボーエネルギーがついていなければ、1 つ前の集合と同じログ。「エネルギー」の数を数える「みずでっぽう」は、この集合でも止まる。"""
        logs = [[dict(e) for e in apply_command(board(tr(n), FLAAFFY, (LT, LT)), UseAttack(0, 0)).log] for n in (53, 54)]
        self.assertEqual(*logs)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(54), H.LAPRAS, (H.WATER, H.WATER, RAINBOW), base=None), UseAttack(0, 0))
        self.assertEqual(caught.exception.code, RB1)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 5 番に、「雷」とレインボーエネルギーのついたモココが「ほうでん」を使う。"""
        g = Game((deck({MAREEP: 4, FLAAFFY: 4, LT: 6, RAINBOW: 4}), deck({H.CHANSEY: 4})), ((MAREEP, FLAAFFY, LT, LT, RAINBOW), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR54@1")
        g.place(0, MAREEP).place(1, H.CHANSEY).start().attach(0, LT).end(2).evolve(0, FLAAFFY).attach(0, RAINBOW).end(2).attach(0, LT)
        g.state = H.with_coin_results(g.state, HD, HD, TL)
        done = g.do(UseAttack(0, 0)).answer_all().end().state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "基本エネルギーカードでない" in p])

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(54)), UseAttack(0, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{FLAAFFY}#1")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="darkness")), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
