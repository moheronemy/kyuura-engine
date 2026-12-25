"""v0.486（docs/copied-power-decision-v0.486.md）: 変身したメタモンが写した、決定を出す特殊能力（わるいユンゲラーの［ぶっしつこうかん］・ラフレシアの［ヒーリング］）を使う。
v0.485 までは、状態の確かめが、決定の続きの特殊能力のカードを「ばける」のものだけとみなし、内部エラーで断っていた。"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import EvolvePokemon, IllegalActionError, ResolveDecision, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.cards import load_card_pool
from kyuura_engine.effects import current_form
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HD, W = H.CoinSide.HEADS, H.WATER
SUPER_DITTO = "ES2-032"
CARDS = load_card_pool().definitions
ABRA, ODDISH, GLOOM = (next(i for i, d in sorted(CARDS.items()) if d.name_ja == name) for name in ("ケーシィ", "ナゾノクサ", "クサイハナ"))
KADABRA = {"card": H.DARK_KADABRA, "evolved_from": ABRA}  # わるいユンゲラー（［ぶっしつこうかん］）
VILEPLUME = {"card": "PMCG2-014", "evolved_from": [ODDISH, GLOOM]}  # ラフレシア（［ヒーリング］）


def board(key, opponent, own=H.DITTO, bench=(H.CHANSEY,)):
    return under(H.build_test_state([{"active": own, "bench": list(bench), "hand": [H.RATTATA, W], "deck": [W] * 5},
                                     {"active": opponent, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


def use(state):
    """写した特殊能力（0 番）を、写したカードを書いて使う。"""
    ditto = state.players[0].active
    return apply_command(state, UsePokemonPower(0, ditto.pokemon_id, 0, card=current_form(state, ditto).card))


class CopiedPowerDecisionTest(unittest.TestCase):
    KEYS = (C.DEFAULT_SET, tr(149))

    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision), ("restored", state.decision))
        return report.state

    def exchange(self, state):
        """［ぶっしつこうかん］: 手札 1 枚をトラッシュして 1 枚引く。同じ番に 2 回は使えない。"""
        asked = use(state)
        self.assertEqual((asked.decision.kind, asked.decision.options), ("discard_from_hand", tuple(state.players[0].hand)))
        restored = self.clean(asked)
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
        self.assertEqual(apply_command(restored, ResolveDecision(0, asked.decision.id, asked.decision.options[:1])).log, done.log)
        self.assertEqual((len(done.players[0].hand), len(done.players[0].deck), done.players[0].discard[-1]), (2, 4, asked.decision.options[0]))
        self.clean(done)
        with self.assertRaises(IllegalActionError) as caught:
            use(done)
        self.assertEqual(caught.exception.code, "POWER_ALREADY_USED")
        return done

    def test_transform(self):
        for key in self.KEYS:
            with self.subTest(key=key[0]):
                self.exchange(board(key, KADABRA))

    def test_super_transform(self):
        """［すごいへんしん］で控えのわるいユンゲラーになったとき。"""
        for key in self.KEYS:
            with self.subTest(key=key[0]):
                state = H.with_coin_results(board(key, H.CHANSEY, SUPER_DITTO, (KADABRA,)), HD)
                asked = apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
                self.exchange(apply_command(asked, ResolveDecision(0, asked.decision.id, (state.players[0].bench[0].pokemon_id,))))

    def test_healing(self):
        """［ヒーリング］: コインが「おもて」なら、選んだ自分のポケモンのダメージカウンターを 1 個とりのぞく。"""
        for key in self.KEYS:
            with self.subTest(key=key[0]):
                state = H.with_coin_results(board(key, VILEPLUME, bench=({"card": H.CHANSEY, "damage": 30}, {"card": H.CHANSEY, "damage": 20})), HD)
                asked = use(state)
                self.clean(asked)
                self.assertEqual(len(asked.decision.options), 2)
                done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[-1:]))
                self.assertEqual([p.damage for p in done.players[0].bench], [30, 10])
                self.clean(done)

    def test_the_state_check_still_finds_a_wrong_card(self):
        """写したカードでもいちばん上のカードでもないカードなら、今までどおり見つける。"""
        asked = use(board(C.DEFAULT_SET, KADABRA))
        for card in (asked.players[0].bench[0].card, asked.players[0].active.card, asked.players[1].bench[0].card):
            bad = asked.clone()
            bad.decision = dataclasses.replace(bad.decision, context=tuple((k, card if k == "power_card" else v) for k, v in bad.decision.context))
            self.assertTrue([p for p in check_invariants(bad) if "特殊能力の決定の続きの" in p], card)

    def test_audit(self):
        """正式な対戦開始からの局。監査は指摘せず、トラッシュの記録を消すと見つける。"""
        g = Game((deck({H.DITTO: 4}), deck({ABRA: 4, H.DARK_KADABRA: 4})), ((H.DITTO, W, W), (ABRA, H.DARK_KADABRA)), conventions="CS-KYUURA-PLAY-TR149@1")
        g.place(0, H.DITTO).place(1, ABRA).start().end(3).do(EvolvePokemon(1, g.uid(1, H.DARK_KADABRA), g.active(1).pokemon_id)).end()
        g.state = use(g.state)
        done = g.answer_all().end().state
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, kind="discard_from_hand")))))
        at = position(done.log, kind="pokemon_power")
        self.assertTrue(log_problems(rewritten(done, lambda log: log[at].update(card=done.players[1].deck[0]))))


if __name__ == "__main__":
    unittest.main()
