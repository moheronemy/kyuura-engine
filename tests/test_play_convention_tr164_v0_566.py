"""v0.566（docs/play-convention-tr164-v0.566.md）: おもてのカードがある山札を見てもどすとき、おもて・うらを変えない（FU5）プレイ用の続行規約 PC-FACE-UP-DECK-LOOK-KEEPS-FACING@1
（開発用の集合 CS-KYUURA-PLAY-TR164@1）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, UseStadium, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine import faceup, legal_actions
from kyuura_engine.cards import load_card_pool
from kyuura_engine.commands import CheckFaceUpDeckCard
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import test_flash_faceup_deck_v0_126 as T126
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

FU5, W = "UNRESOLVED_FACE_UP_DECK_LOOK_RETURN", H.WATER
FLASH, POKEDEX, RADIO, BILL = T126.FLASH, T126.POKEDEX, T126.RADIO_TOWER, T126.BILL
ATTACKS = {type(entry.effect).__name__: key for key, entry in sorted(E.DEFAULT_EFFECTS._attacks.items(), reverse=True)}
POWERS = {type(entry.effect).__name__: key for key, entry in sorted(E.DEFAULT_EFFECTS._powers.items(), reverse=True)}
PROPHECY, EXACT, SCORCH = (ATTACKS[n] for n in ("ArrangeDeckTopEffect", "ArrangeDeckTopExactlyEffect", "OpponentDeckTopDiscardIfTrainer"))
OBSERVE, CUNNING = (POWERS[n] for n in ("LookOpponentDeckTopKeepOrder", "CoinPeekOpponentDeckTopMayShuffle"))
ORDINARY = [H.RATTATA, H.CHANSEY, W, H.FIRE, H.GRASS, H.PSYCHIC, H.GROWLITHE, H.PONYTA, H.MACHOP, W]
HEADS = H.CoinSide.HEADS
POOL = load_card_pool()


def pokemon(card):
    """``card`` のポケモン（1 進化なら、進化前のカードを重ねる）。"""
    below = next((c for c in sorted(POOL.playable_ids) if POOL.get(c).name_ja == POOL.get(card).evolves_from and POOL.get(c).is_basic_pokemon), None)
    return {"card": card, "energy": [H.PSYCHIC, H.PSYCHIC, H.FIRE, H.FIRE], **({} if below is None else {"evolved_from": [below]})}


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def flashed(key, active=H.CHANSEY, hand=(), left=5, flash=True):
    """プレイヤー 0 が「フラッシュ」を使ったあと、どちらの山札も、おもてのカードを上の ``left`` 枚だけにしたところ（上から引いたのと同じ）。"""
    state = under(H.build_test_state([{"active": pokemon(active), "bench": [H.CHANSEY], "hand": [FLASH, *hand], "deck": ORDINARY},
                                      {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": ORDINARY}], turn_number=7, current_player=0), key)
    if flash:
        state = T126.play_flash(state)
        for side in state.players if left < 5 else ():
            gone, side.deck = side.deck[:5 - left], side.deck[5 - left:]
            side.discard.extend(gone)
            state.add_event("discard_from_deck", player=state.players.index(side), effect="test", cards=tuple(gone))
        faceup.drop_left_marks(state)
    return state


def play(state, card):
    return apply_command(state, PlayTrainer(0, T126.card_in_hand(state, card)))


def tower(key, **options):
    return apply_command(play(flashed(key, hand=(RADIO,), **options), RADIO), UseStadium(0))


def used(key, power, **options):
    state = flashed(key, active=power.card_id, **options)
    return H.with_coin_results(state, HEADS), UsePokemonPower(0, state.players[0].active.pokemon_id, power.power_index)


class LookKeepsFacingTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 164, "0.566.0", "PC-FACE-UP-DECK-LOOK-KEEPS-FACING", (FU5,)
    DOC, SHEET = "play-convention-tr164-v0.566", "play-stop-decision-sheet-v0.562.md"
    CARDS = (FLASH, POKEDEX, RADIO, PROPHECY.card_id, EXACT.card_id, SCORCH.card_id, OBSERVE.card_id, CUNNING.card_id)

    def stops(self):
        asked = tower(C.DEFAULT_SET)
        yield "tower", tower, ResolveDecision(0, asked.decision.id, (2,)), FU5
        for key in (PROPHECY, EXACT, SCORCH):
            yield key.card_id, (lambda s, key=key: flashed(s, active=key.card_id)), UseAttack(0, key.attack_index), FU5
        for power in (OBSERVE, CUNNING):
            yield power.card_id, (lambda s, power=power: used(s, power)[0]), used(C.DEFAULT_SET, power)[1], FU5

    def kept(self, before, done, owner, order):
        """山札 ``owner`` が ``order`` の並びになり、おもてのカードは同じ。"""
        self.assertEqual(done.players[owner].deck, list(order))
        self.assertEqual(set(done.face_up_deck), set(before.face_up_deck))
        self.audited(done)
        top = order[0] if order[0] in before.face_up_deck else None
        for viewer in (0, 1, None):
            view = observe(done, viewer)["players"][owner]["deck"]
            self.assertEqual((view["face_up_top"], view["face_up_count"]), (None if top is None else {"card_id": done.cards[top].card_id}, len(faceup.face_up_in_deck(before, owner))))

    def test_radio_tower(self):
        for left in (5, 1):
            state = tower(tr(164), left=left)
            for count in (1, 2):
                with self.subTest(left=left, count=count):
                    done = answer(state, count)
                    self.kept(state, done, 0, state.players[0].deck)
                    self.assertEqual([(r["player"], r["target_owner"]) for r in records(done, self.CONV)], [(0, 0)])
            self.assertEqual(records(answer(state, 0), self.CONV), [])

    def test_powers_and_scorch(self):
        for power in (OBSERVE, CUNNING):
            state, command = used(tr(164), power)
            done = apply_command(state, command)
            self.assertEqual([(r["player"], r["target_owner"]) for r in records(done, self.CONV)], [(0, 1)])
            self.kept(state, done if done.decision is None else answer(done), 1, state.players[1].deck)
            if power is CUNNING:
                self.assertFalse(faceup.has_face_up(answer(done, 1), 1))  # 切るなら、うらにもどす
        state = flashed(tr(164), active=SCORCH.card_id)
        top = state.players[1].deck[0]
        done = apply_command(state, UseAttack(0, SCORCH.attack_index))  # もどしたあと番が終わり、相手がそのカードを引く
        self.assertIn(top, done.players[1].hand)
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_prophecy_on_either_deck(self):
        for key in (PROPHECY, EXACT):
            for owner in (0, 1):
                with self.subTest(key=str(key), owner=owner):
                    state = apply_command(flashed(tr(164), active=key.card_id, left=2), UseAttack(0, key.attack_index))
                    self.assertEqual(state.decision.context_value("unresolved_choices", ()), ())
                    state = answer(state, owner)
                    state = answer(state, 3) if state.decision.kind == "select_look_count" else state
                    self.audited(state)
                    a, b, c = state.decision.options
                    before = state
                    done = answer(state, c, a, b)  # うらのカードをいちばん上に
                    self.audited(done)
                    self.assertEqual(len(records(done, self.CONV)), 1)
                    if owner == 1:  # 番が終わり、相手がうらの 1 枚を引いて、おもてのカードがまた見える
                        self.assertIn(c, done.players[1].hand)
                        self.assertEqual((done.players[1].deck[:2], faceup.visible_top(done, 1)), ([a, b], a))
                    else:
                        self.assertEqual((done.players[0].deck[:3], faceup.visible_top(done, 0)), ([c, a, b], None))
                    self.assertTrue({a, b} <= set(before.face_up_deck) and c not in before.face_up_deck)

    def test_the_owner_does_not_learn_the_new_order(self):
        """相手が並べ替えた 2 枚の順番が違っても、いちばん上がうらなら、持ち主の観測は同じ。位置のある項目はない。"""
        views = []
        for order in ((2, 0, 1), (2, 1, 0)):
            state = answer(answer(apply_command(flashed(tr(164), active=PROPHECY.card_id, left=2), UseAttack(0, PROPHECY.attack_index)), 1), 3)
            cards = state.decision.options
            deck = state.players[1].deck
            deck[:3] = [cards[i] for i in order]
            state.add_event("arrange_deck_top", player=0, owner=1, count=3, cards=tuple(deck[:3]), effect=str(PROPHECY))
            views.append([observe(state, viewer)["players"][1]["deck"] for viewer in (0, 1, None)])
            self.assertEqual([k["position"] for k in views[-1][1]["known_face_up"]], [None, None])
            self.assertEqual(faceup.prefix_problems(state), [])
            self.assertEqual(legal_actions._face_up_positions(state, 1), [])
            codes = set()
            for at in range(1, len(deck)):
                for player in (0, 1):
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_command(state, CheckFaceUpDeckCard(player, 1, at))
                    codes.add(caught.exception.code)
            self.assertEqual(codes, {"UNRESOLVED_FACE_UP_DECK_CHECK"})
        self.assertEqual(views[0], views[1])

    def test_pokedex_mixes_the_deck(self):
        """おもてが 2 枚の山札を 5 枚見て並べ替える: 向きはカードごとに変わらない。そのあと引く・切る・見直すときも合う。"""
        state = play(flashed(tr(164), hand=(POKEDEX, BILL), left=2), POKEDEX)
        self.assertEqual(state.decision.context_value("unresolved_choices", ()), ())
        state = answer(state, 5)
        a, b, c, d, e = state.decision.options
        for order in ((c, a, d, b, e), (a, c, b, d, e), (c, d, e, a, b), (b, a, c, d, e)):
            with self.subTest(order=order):
                done = answer(state, *order)
                self.kept(state, done, 0, [*order, *state.players[0].deck[5:]])
                known = observe(done, 0)["players"][0]["deck"]["known_face_up"]
                self.assertEqual([k["position"] for k in known], sorted(order.index(x) for x in (a, b)))  # 自分で並べ替えたので知っている
                with self.assertRaises(IllegalActionError):
                    apply_command(done, CheckFaceUpDeckCard(1, 0, 0))
                drawn = play(done, BILL)  # 2 枚引く: 見えないまま引いたおもてのカードは公開する
                self.audited(drawn)
                shown = [e["cards"] for e in drawn.log if e["kind"] == "face_up_deck_taken"]
                self.assertEqual(shown, [(order[1],)] if order[1] in (a, b) else [])
                later = apply_command(done, EndTurn(0))
                for _ in range(6):
                    later = apply_command(later, EndTurn(later.current_player))
                    self.audited(later)

    def test_without_face_up_cards_the_log_is_the_same(self):
        logs = []
        for key in (tr(163), tr(164)):
            state = answer(play(flashed(key, hand=(POKEDEX,), flash=False), POKEDEX), 5)
            logs.append([dict(x) for x in answer(state, *reversed(state.decision.options)).log])
        self.assertEqual(logs[0], logs[1])

    def test_audit_finds_tampering(self):
        state = answer(play(flashed(tr(164), hand=(POKEDEX,), left=2), POKEDEX), 5)
        done = answer(state, *reversed(state.decision.options))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("owner", lambda log: log[at(log)].update(target_owner=1)), ("removed", lambda log: log.pop(at(log))),
                              ("moved", lambda log: log.insert(at(log) - 1, log.pop(at(log))))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
