"""v0.564（docs/play-convention-tr162-v0.564.md）: 錯乱ジムなどを通して使ったエネルギー回収・超エネルギー回収でも、0 枚を選べるプレイ用の続行規約 PC-UP-TO-ZERO-CHOICE-ANY-USE@1
（開発用の集合 CS-KYUURA-PLAY-TR162@1。v0.195・v0.258 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_play_convention_tr4_v0_195 as T4
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_slowking_mind_games_v0_132 as MG
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems

SUPER = "neo1-092"  # 超エネルギー回収
HEADS, TAILS = H.CoinSide.HEADS, H.CoinSide.TAILS
CARDS = {H.ENERGY_RETRIEVAL: (T4.ER9, 1), SUPER: (T4.SR2, 2)}  # カード → (停止コード, 使うためにトラッシュする枚数)
PATHS = ("chaos_heads", "chaos_borrowed", "psychic", "mind_games", "mind_games_tails")
HAND = [H.WATER, H.GRASS, H.PONYTA]


def paid(state, player, card):
    """使うためのトラッシュを終えて、回収の決定を待つところ。"""
    state = apply_command(state, ResolveDecision(player, state.decision.id, state.decision.options[:CARDS[card][1]]))
    assert state.decision.kind == T4.RETRIEVE_ENERGY and state.decision.player == player
    return state


def play(state, player, card):
    return apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", card)[0]))


def waiting(path, card, key):
    side = {"active": H.CHANSEY, "bench": [H.PONYTA], "deck": [H.FIRE] * 8, "discard": [H.WATER, H.FIRE], "prizes": [H.WATER] * 3}
    me, them = {**side, "hand": [card, *HAND]}, {**side, "hand": list(HAND)}
    if path == "psychic":
        me, them = {**me, "hand": [H.SABRINAS_PSYCHIC_CONTROL, *HAND]}, {**them, "discard": [card, H.WATER]}
    elif path.startswith("chaos"):
        me = {**me, "hand": [H.CHAOS_GYM, *me["hand"]]}
    elif path.startswith("mind"):
        them = {**them, "active": MG.slowking()}
    state = T4.with_set(H.build_test_state([me, them], turn_number=7, current_player=0), key)
    if path == "plain":
        return paid(play(state, 0, card), 0, card)
    if path == "psychic":
        state = play(H.with_coin_results(state, HEADS), 0, H.SABRINAS_PSYCHIC_CONTROL)
        return paid(apply_command(state, ResolveDecision(0, state.decision.id, tuple(H.uids(state, 1, "discard", card)[:1]))), 0, card)
    if path.startswith("mind"):
        state = play(state, 0, card)
        used = path == "mind_games_tails"
        return paid(apply_command(H.with_coin_results(state, TAILS), ResolveDecision(1, state.decision.id, state.decision.options[:1] if used else ())), 0, card)
    state = play(state, 0, H.CHAOS_GYM)
    state = play(H.with_coin_results(state, HEADS if path == "chaos_heads" else TAILS), 0, card)
    if path == "chaos_heads":
        return paid(state, 0, card)
    return paid(apply_command(state, ResolveDecision(1, state.decision.id, (1,))), 1, card)


class RetrievalAnyUseTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV = 162, "0.564.0", "PC-UP-TO-ZERO-CHOICE-ANY-USE"
    SCENES = (T4.ER9, *T11.C.CONVENTIONS[(T11.CONV_ID, 1)].scenes)
    REPLACES, PATHS = (T4.ZERO_ID, T11.CONV_ID), ("retrieval_any_use",)
    DOC, SHEET = "play-convention-tr162-v0.564", "play-stop-decision-sheet-v0.562.md"
    CARDS = tuple(CARDS)

    def stops(self):
        for card, (code, _) in CARDS.items():
            for path in PATHS:
                state = waiting(path, card, C.DEFAULT_SET)
                yield f"{path}-{card}", (lambda key, path=path, card=card: waiting(path, card, key)), ResolveDecision(state.decision.player, state.decision.id, ()), code

    def test_zero_is_accepted(self):
        for card, (code, cost) in CARDS.items():
            for path in PATHS:
                with self.subTest(card=card, path=path):
                    state = waiting(path, card, tr(162))
                    user, used, start = state.decision.player, state.trainer_in_use.card, len(state.log)
                    hand, options = list(state.players[user].hand), state.decision.options
                    done = apply_command(state, ResolveDecision(user, state.decision.id, ()))
                    self.audited(done)
                    self.assertEqual([(r["player"], r["available"], r["code"]) for r in records(done, self.CONV)], [(user, len(options), code)])
                    self.assertEqual([e["kind"] for e in done.log[start:]][:2], ["convention_applied", "discard_trainer"])
                    self.assertEqual((done.players[user].hand, done.decision, done.trainer_in_use, done.current_player), (hand, None, None, 0))
                    owner = done.cards[used].owner
                    self.assertEqual(owner, 1 if path == "psychic" else 0)
                    self.assertIn(used, done.players[owner].discard)

    def test_one_or_more_cards_are_the_same_in_every_set(self):
        for card in CARDS:
            for path in PATHS:
                logs = []
                for key in (C.DEFAULT_SET, tr(161), tr(162)):
                    state = waiting(path, card, key)
                    logs.append([dict(e) for e in apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1])).log])
                with self.subTest(card=card, path=path):
                    self.assertEqual(logs[0], logs[1])
                    self.assertEqual(logs[1], logs[2])

    def test_earlier_sites_are_the_same(self):
        """手札からふつうに使った 0 枚と、v0.258 の 0 の場面は、規約の名前のほかは TR161 と同じログ。"""
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        builds = [lambda key: T4.answer(waiting("plain", H.ENERGY_RETRIEVAL, key), 0, ()), lambda key: T4.answer(waiting("plain", SUPER, key), 0, ())]
        builds += [lambda key, make=make: T11.answer(make(key), ()) for make in (T11.gamble, T11.challenge, T11.breeder)]
        for i, build in enumerate(builds):
            with self.subTest(i=i):
                done = [build(key) for key in (tr(161), tr(162))]
                self.assertEqual(name(done[0]), name(done[1]))
                self.assertEqual(len(records(done[1], self.CONV)), 1)
                self.audited(done[1])

    def test_audit_finds_tampering(self):
        for card, path in ((H.ENERGY_RETRIEVAL, "chaos_borrowed"), (SUPER, "mind_games"), (H.ENERGY_RETRIEVAL, "psychic")):
            state = waiting(path, card, tr(162))
            done = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, ()))
            at = lambda log: position(log, convention=self.CONV)
            other = next(c for c in CARDS if c != card)
            for label, change in (("player", lambda log: log[at(log)].update(player=1 - log[at(log)]["player"])), ("available", lambda log: log[at(log)].update(available=0)),
                                  ("code", lambda log: log[at(log)].update(code=CARDS[other][0], scene=CARDS[other][0])), ("moved", lambda log: log.insert(at(log) + 1, log.pop(at(log)))),
                                  ("early", lambda log: log.insert(at(log) - 1, log.pop(at(log))))):
                with self.subTest(path=path, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
