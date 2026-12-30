"""v0.578（docs/play-convention-tr173-v0.578.md）: 「超エネルギーリムーブ」で、「たねポケモン」でない自分のうらのカード（マチスの秘策）についているエネルギーカードを選んだら、うらのカードごと
トラッシュするので「はがしてすてることによって」を満たさず、相手のエネルギーカードははがせない。プレイ用の続行規約 PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1（開発用の集合 CS-KYUURA-PLAY-TR173@1）。

利用者の決定（2026-12-30。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章）。プレイ用の取り決めで、公式の裁定ではない（厳密側・既存の集合は、今までどおり止まる）。
"""

from __future__ import annotations

import dataclasses
import types
import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command
from kyuura_engine.cards import load_card_pool
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems
from tests import test_play_convention_tr172_v0_577 as B
from tests.test_play_convention_tr172_v0_577 import CODE, DOWN, FIRE, STAND_IN, finish, target
from tests.test_play_convention_tr172_v0_577 import board as face_down_board

REMOVAL = "PMCG1-088"  # 超エネルギーリムーブ
OWN = {"card": H.SQUIRTLE, "energy": [H.WATER]}


def board(key, *, active=OWN, bench=(DOWN,), real=FIRE):
    """［エネエネ］のテストと同じ盤面に、相手の対戦ポケモンのエネルギーカード 2 枚と、手札の「超エネルギーリムーブ」を足す。"""
    state = face_down_board(key, active=active, bench=bench, real=real)
    for player, uid in ((1, state.players[1].deck[0]), (1, state.players[1].deck[1])):
        state.players[player].deck.remove(uid)
        state.players[player].active.energy.append(uid)
    uid = state.players[0].deck[0]
    _replace(state, uid, REMOVAL)
    state.players[0].deck.remove(uid)
    state.players[0].hand.append(uid)
    return state


def _replace(state, uid, card_id):
    cards = {**state.cards, uid: dataclasses.replace(state.cards[uid], card_id=card_id)}
    state.cards = types.MappingProxyType(cards)
    state.definitions = types.MappingProxyType({**state.definitions, card_id: load_card_pool().get(card_id)})


def asked(key, **options):
    """「超エネルギーリムーブ」を使って、はがす自分のエネルギーカードを聞かれている。"""
    state = board(key, **options)
    return apply_command(state, PlayTrainer(0, state.players[0].hand[-1]))


def choose(state):
    return ResolveDecision(0, state.decision.id, (target(state).energy[0],))


class Tr173Test(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 173, "0.578.0", "PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET", (CODE,)
    REPLACES = "PC-BUZZAP-LOST-TARGET-KNOCKED-OUT"
    PATHS, DOC, SHEET, CARDS = ("buzzap_target", "energy_removal_cost"), "play-convention-tr173-v0.578", "face-down-lost-target-v0.574.md", (REMOVAL,)

    def stops(self):
        return [("控えのうらのカード", asked, choose(asked(tr(173))), CODE)]

    def lost(self, state):
        """うらのカードと、ついていたカードと、使ったカードをトラッシュする。相手のエネルギーカードはそのまま。サイドは取られない。"""
        hidden, card, energy = target(state), state.trainer_in_use.card, tuple(state.players[1].active.energy)
        done = apply_command(state, choose(state))
        self.audited(done)
        self.assertEqual(s2a_problems(done), [])
        self.assertTrue({*hidden.cards(), card} <= set(done.players[0].discard))
        self.assertEqual((tuple(done.players[1].active.energy), [len(p.prizes) for p in done.players], done.trainer_in_use), (energy, [3, 3], None))
        self.assertEqual([(r["player"], r["card"]) for r in records(done, self.CONV)], [(0, card)])
        return done

    def test_on_the_bench(self):
        done = self.lost(asked(tr(173)))
        self.assertEqual((done.decision, done.phase, done.current_player, len(done.players[0].active.energy)), (None, Phase.MAIN, 0, 1))

    def test_in_the_active_spot(self):
        done = self.lost(asked(tr(173), active=DOWN, bench=(OWN,)))
        self.assertEqual(done.decision.kind, "promote_active")
        self.assertEqual(finish(done).phase, Phase.MAIN)

    def test_two_energy_cards_on_it(self):
        """2 枚ついていたら、選ばなかった 1 枚もいっしょにトラッシュする。"""
        done = self.lost(asked(tr(173), bench=({"card": STAND_IN, "energy": [FIRE, FIRE]},)))
        self.assertEqual(len(done.players[0].bench), 0)

    def test_other_cards_are_the_same(self):
        """「たねポケモン」のうらのカードと、おもてのポケモンからはがすのは、今までどおり。"""
        for real in (H.RATTATA, None):
            with self.subTest(real=real):
                logs = []
                for number in (172, 173):
                    state = asked(tr(number), real=real)
                    state = apply_command(state, choose(state))
                    while state.decision is not None:
                        d = state.decision
                        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(d.min_choices, 1)]))
                    self.assertEqual(state.players[1].active.energy, [])
                    logs.append([dict(e) for e in state.log])
                self.assertEqual(*logs)

    def test_buzzap_is_the_same(self):
        """［エネエネ］の場面（v0.577）は、規約の名前のほかは同じログ。"""
        logs = []
        for number in (172, 173):
            state = B.asked(tr(number))
            done = finish(apply_command(state, B.choose(state)))
            self.assertEqual(s2a_problems(done), [])
            logs.append([{k: v for k, v in dict(e).items() if k != "convention"} for e in done.log])
        self.assertEqual(*logs)
        self.assertEqual(len(records(done, self.CONV)), 1)

    def test_audit_finds_tampering(self):
        state = asked(tr(173))
        done = apply_command(state, choose(state))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("lost", lambda log: log.pop(at(log) - 1)), ("card", lambda log: log[at(log)].update(card=0))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
