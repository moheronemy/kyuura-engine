"""v0.403（docs/play-convention-tr102-v0.403.md）: ［へんしん］のメタモンは、相手の対戦ポケモンが［すごいへんしん］のメタモンでも同じ姿になる。写した［すごいへんしん］は使えない（TF1）プレイ用の
続行規約 PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1（開発用の集合 CS-KYUURA-PLAY-TR102@1。v0.365 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, ResolveDecision, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr74_v0_365 as T74
from tests import test_play_convention_tr101_v0_402 as T101
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF1, DITTO, SUPER, HD, TL, W = T74.TF1, "PMCG3-042", "ES2-032", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER


def board(key, comes=SUPER, faces=DITTO, bench=(H.CHANSEY,)):
    """プレイヤー 0 が、バトル場のコラッタを控えの ``comes`` と入れ替えられる番。相手のバトル場は ``faces``。"""
    energy = [W, W]
    return under(H.build_test_state([{"active": H.RATTATA, "bench": [{"card": comes, "energy": energy}, H.CHANSEY]},
                                     {"active": {"card": faces, "energy": energy}, "bench": list(bench)}], turn_number=7), key)


def meet(key, **kw):
    state = board(key, **kw)
    return apply_command(state, Retreat(0, (), state.players[0].bench[0].card))


def transform(state, player, target, side=HD):
    """プレイヤー ``player`` のバトル場のメタモンが［すごいへんしん］を使う（「おもて」なら ``target`` を選ぶ）。"""
    state = apply_command(H.with_coin_results(state, side), UsePokemonPower(player, state.players[player].active.pokemon_id, 0))
    return state if side is TL else apply_command(state, ResolveDecision(player, state.decision.id, (target,)))


class TwoDittosTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 102, "0.403.0", "PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM", (TF1,), T74.CopiedShapeshiftTest.CONV
    PATHS, DOC, SHEET, CARDS = ("copied_shapeshift", "copied_super_transform_power"), "play-convention-tr102-v0.403", "play-stop-decision-sheet-v0.401.md", (DITTO, SUPER)

    def stops(self):
        build = {"super_comes": lambda k: board(k), "classic_comes": lambda k: board(k, DITTO, SUPER)}
        return [(name, make, Retreat(0, (), make(tr(102)).players[0].bench[0].card), TF1) for name, make in build.items()]

    def test_takes_the_form_without_the_power(self):
        for player, kw in ((1, {}), (0, {"comes": DITTO, "faces": SUPER})):
            with self.subTest(player=player):
                done = meet(tr(102), **kw)
                ditto, source = done.players[player].active, done.players[1 - player].active
                self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), [slot.card for slot in E.powers_of(done, ditto)]), (SUPER, 40, [ditto.card]))
                self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [(player, ditto.pokemon_id, source.pokemon_id)])
                self.audited(done)
                turn = done if player == 0 else apply_command(done, EndTurn(0))
                for card in (None, source.card):
                    with self.assertRaises(IllegalActionError):
                        apply_command(turn, UsePokemonPower(player, ditto.pokemon_id, 0, **({} if card is None else {"card": card})))
                self.assertEqual(len(records(turn, self.CONV)), 1)

    def test_follows_the_opponents_transformation(self):
        state = meet(tr(102))
        ditto = state.players[1].active.pokemon_id
        done = transform(state, 0, state.players[1].bench[0].pokemon_id)
        form = lambda s: E.form_def(s, s.find_pokemon(ditto)[1]).id
        self.assertEqual((form(done), E.max_hp(done, done.players[1].active)), (H.CHANSEY, E.max_hp(done, done.players[0].active)))
        self.audited(done)
        turn = apply_command(done, EndTurn(0))
        self.assertEqual(form(turn), H.CHANSEY)
        later = apply_command(turn, EndTurn(1))
        back = transform(later, 0, None, TL)
        self.assertEqual((form(back), len(records(back, self.CONV))), (SUPER, 2))
        self.audited(back)

    def test_choosing_the_facing_pokemon_still_stops(self):
        state = meet(tr(102))
        with self.assertRaises(UnsupportedError) as caught:
            transform(state, 0, state.players[1].active.pokemon_id)
        self.assertEqual(caught.exception.code, "UNRESOLVED_SUPER_TRANSFORM_TARGET")

    def test_both_sides_are_simultaneous(self):
        """相手のベンチのライチュウの姿の［すごいへんしん］のメタモンと、それと向かい合う［へんしん］のメタモン。にげると、2 匹とも HP が足りなくなる。"""
        state = under(H.build_test_state([{"active": {"card": SUPER, "energy": [H.WATER]}, "bench": [H.RATTATA, H.CHANSEY]},
                                          {"active": H.RATTATA, "bench": [T101.RAICHU, DITTO, H.CHANSEY]}], turn_number=7), tr(102))
        state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        state = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].bench[0].pokemon_id,)))
        state = apply_command(state, EndTurn(0))
        state = apply_command(state, Retreat(1, (), next(p.card for p in state.players[1].bench if state.cards[p.card].card_id == DITTO)))
        state = apply_command(state, EndTurn(1))
        for player in state.players:
            player.active.damage = 60
        done = apply_command(state, T101.retreat(state))
        self.assertEqual(sorted(k[:3] for k in T101.knocked(done)), [(0, SUPER, "retreat"), (1, DITTO, "retreat")])
        self.audited(done)
        after = T101.finish(done)
        while after.decision is not None:
            after = T101.finish(after)
        self.assertEqual(([len(p.prizes) for p in after.players], after.current_player), ([5, 5], 0))
        self.audited(after)

    def test_earlier_path_is_the_same(self):
        states = [T74.board(tr(n)) for n in (101, 102)]
        logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, T74.flee(s)).log] for s in states]
        self.assertEqual(*logs)
        self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_setup_and_log_audit_from_the_start(self):
        """対戦の準備から: 2 種類のメタモンが向かい合って始まり、［すごいへんしん］で変身してワザを使う。"""
        decks = deck({SUPER: 4, H.RATTATA: 4}), deck({DITTO: 4, H.RATTATA: 4})
        hands = (SUPER, H.RATTATA, W), (DITTO, H.RATTATA, W)
        with self.assertRaises(UnsupportedError) as caught:
            Game(decks, hands, conventions="CS-KYUURA-PLAY-TR101@1").place(0, SUPER, (H.RATTATA,)).place(1, DITTO, (H.RATTATA,)).start()
        self.assertEqual(caught.exception.code, TF1)
        g = Game(decks, hands, conventions="CS-KYUURA-PLAY-TR102@1").place(0, SUPER, (H.RATTATA,)).place(1, DITTO, (H.RATTATA,)).start()
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        g.attach(0)
        g.state = transform(g.state, 0, g.state.players[1].bench[0].pokemon_id)
        g.do(UseAttack(0, 0)).answer_all()  # 写した「かみつく」（無）20
        g.attach(1).do(UseAttack(1, 0)).answer_all()  # ［へんしん］のメタモンも、コラッタの「かみつく」を使える
        done = g.end().state
        self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [20, 20])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = meet(tr(102))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: log[position(log, convention=self.CONV)]
        pid = done.players[1].active.pokemon_id
        for label, change in (("other_player", lambda log: at(log).update(player=0)), ("own_source", lambda log: at(log).update(target=pid)),
                              ("used", lambda log: log.append({"kind": "pokemon_power", "turn": 8, "player": 1, "pokemon_id": pid, "power": "すごいへんしん"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
