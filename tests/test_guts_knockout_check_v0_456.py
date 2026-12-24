"""v0.456（docs/guts-knockout-check-v0.456.md）: 「こんじょう」を使うかの決定を待つ状態の検査。控えのサカキのカイリキー・同じワザで同時にきぜつするほかのポケモン・ワザの処理でバトル場をはなれた
ポケモンがいても、正しい状態として扱う（v0.455 までは StateIntegrityError で断った）。新しい裁定はない（控えで使えるのは G8、同時のきぜつは G38）。"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import EvolvePokemon, PromoteActive, ResolveDecision, TakePrize, UseAttack, apply_command, check_invariants
from kyuura_engine.decisions import KO_PREVENTION
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems

HD, TL, W, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING
MACHOP, MACHOKE, MACHAMP = H.GIOVANNIS_MACHOP, H.GIOVANNIS_MACHOKE, H.GIOVANNIS_MACHAMP
HITMONLEE, ARTICUNO, PONYTA = "PMCG3-039", "PMCG3-023", "GD5-009"  # のびるキック・ふぶき・けりにげ
PRIMEAPE, MANKEY, PUPITAR, TYRANITAR = "PMCG5-051", "タケシのマンキー", "neo4-076", "わるいバンギラス"
SET = "CS-KYUURA-PLAY-TR137@1"


def named(name):
    return next(i for i, d in sorted(H.load_card_pool().definitions.items()) if d.name_ja == name and d.supported)


def guts(damage):
    return {"card": MACHAMP, "evolved_from": [MACHOP, MACHOKE], "damage": damage}


def board(attacker, active, bench, **extra):
    return H.build_test_state([{"active": attacker, "bench": [H.CHANSEY], "deck": [W] * 8, **extra}, {"active": active, "bench": list(bench), "deck": [W] * 8}], turn_number=7)


def use(state, *coins, attack=0):
    return apply_command(H.with_coin_results(state, *coins) if coins else state, UseAttack(0, attack))


def answer(state, coin):
    """［こんじょう］に答える（``coin`` がなければ使わない）。(状態, ログの種類の並び)。"""
    d = state.decision
    start = H.with_coin_results(state, coin) if coin else state
    new = apply_command(start, ResolveDecision(d.player, d.id, d.options if coin else ()))
    assert check_invariants(new) == []
    return new, [dict(e) for e in new.log[len(start.log):]]


def knocked(events):
    return [(e["player"], e.get("simultaneous")) for e in events if e["kind"] == "knock_out"]


class NaturalGameTest(unittest.TestCase):
    """正式な対戦開始からの局。どの答えのあとも、ログの監査に通る。"""

    def answers(self, state, heads, tails):
        self.assertEqual((state.decision.kind, state.decision.player), (KO_PREVENTION, 1))
        self.assertEqual(log_problems(state), [])
        for coin, expected in ((HD, heads), (TL, tails), (None, tails)):
            with self.subTest(coin=coin):
                new, events = answer(state, coin)
                self.assertEqual((knocked(events), log_problems(new)), (expected, []))
                machamp = [p.damage for p in new.players[1].in_play() if new.cards[p.card].card_id == MACHAMP]
                self.assertEqual(machamp, [90] if coin is HD else [])

    def test_on_the_bench(self):
        """控えのカイリキーが「のびるキック」（控えに 20）でちょうど HP 分のダメージを受ける。"""
        g = Game((deck({HITMONLEE: 4, F: 30}), deck({MACHOP: 4, MACHOKE: 4, MACHAMP: 4, H.CHANSEY: 4})), ((HITMONLEE, F, F), (MACHOP, MACHOKE, MACHAMP, H.CHANSEY)), conventions=SET)
        g.place(0, HITMONLEE).place(1, H.CHANSEY, (MACHOP,)).start().attach(0, F).end().end().attach(0, F).end()
        for card in (MACHOKE, MACHAMP):
            g.do(EvolvePokemon(1, g.uid(1, card), g.state.players[1].bench[0].pokemon_id)).end()
            if card == MACHOKE:
                g.end()
        for count in range(5):
            g.do(UseAttack(0, 0)).answer((g.state.players[1].bench[0].pokemon_id,))
            if count < 4:
                g.end()
        self.answers(g.state, [], [(1, None)])

    def test_with_a_benched_pokemon(self):
        """バトル場のカイリキーと控えのワンリキーが、同じ「ふぶき」で HP 以上になる。「おもて」なら控えだけ、「うら」・使わないなら 2 匹が同時にきぜつする。"""
        g = Game((deck({ARTICUNO: 4}), deck({MACHOP: 4, MACHOKE: 4, MACHAMP: 4, H.CHANSEY: 4})), ((ARTICUNO, W, W), (MACHOP, MACHOP, MACHOKE, H.CHANSEY)), conventions=SET)
        g.place(0, ARTICUNO).place(1, H.CHANSEY, (MACHOP, MACHOP)).start().attach(0).end().end().attach(0).end()
        g.do(EvolvePokemon(1, g.uid(1, MACHOKE), g.state.players[1].bench[0].pokemon_id)).end()
        for _ in range(2):
            g.attach(0).end().end()
        for count in range(5):
            g.state = H.with_coin_results(g.state, HD)
            g.do(UseAttack(0, 1))
            if count == 4:
                break
            if g.state.phase is Phase.TAKE_PRIZE:
                g.do(TakePrize(0, 0)).do(PromoteActive(1, g.state.players[1].bench[0].card))
            if count == 0:
                g.do(EvolvePokemon(1, g.uid(1, MACHAMP), g.state.players[1].bench[0].pokemon_id))
            g.end()
        self.assertEqual([p.damage for p in g.state.players[1].in_play()], [130, 50])
        self.answers(g.state, [(1, None)], [(1, True), (1, True)])

    def test_after_the_attacker_moved_to_the_bench(self):
        """「けりにげ」の「おもて」で、ワザを使ったポケモンが控えと入れ替わったあとの決定。"""
        g = Game((deck({PONYTA: 4, H.RATTATA: 4, H.FIRE: 30}), deck({MACHOP: 4, MACHOKE: 4, MACHAMP: 4})), ((PONYTA, H.RATTATA, H.FIRE, H.FIRE), (MACHOP, MACHOKE, MACHAMP)), conventions=SET)
        g.place(0, PONYTA, (H.RATTATA,)).place(1, MACHOP).start().attach(0, H.FIRE).end().end().attach(0, H.FIRE).end().evolve(1, MACHOKE).end().end().evolve(1, MACHAMP).end()
        user = g.active(0).pokemon_id
        for count in range(5):
            g.state = H.with_coin_results(g.state, HD if count == 4 else TL)
            g.do(UseAttack(0, 0))
            if count < 4:
                g.end()
        g.answer()
        self.assertEqual([p.pokemon_id for p in g.state.players[0].bench], [user])
        self.answers(g.state, [], [(1, None)])


class BoardTest(unittest.TestCase):
    def test_benched_machamp_and_the_active_pokemon(self):
        """カイリキーが控えで、バトル場のポケモンが同時にきぜつする。"""
        state = use(board({"card": ARTICUNO, "energy": [W] * 4}, {"card": H.CHANSEY, "damage": 80}, [guts(90)]), HD, attack=1)
        for coin, expected in ((HD, [(1, None)]), (TL, [(1, True), (1, True)]), (None, [(1, True), (1, True)])):
            with self.subTest(coin=coin):
                self.assertEqual(knocked(answer(state, coin)[1]), expected)

    def test_the_attacker_evolved(self):
        """「ばくれつしんか」: 控えのカイリキーに 10 ダメージのあと、ワザを使ったポケモンが進化する。"""
        larvitar = H.load_card_pool().get(PUPITAR).evolves_from
        state = use(board({"card": PUPITAR, "evolved_from": [named(larvitar)], "energy": [W] * 3}, H.CHANSEY, [guts(90)], deck=[W, named(TYRANITAR)] + [W] * 6), HD, attack=1)
        while state.decision.kind != KO_PREVENTION:
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        self.assertEqual(state.card_def(state.players[0].active.card).name_ja, TYRANITAR)
        self.assertEqual(knocked(answer(state, TL)[1]), [(1, None)])

    def test_an_empty_active_position(self):
        """［ずらかる］でワザを使ったポケモン（「おおあばれ」の自分への 20）や、ワザを受けた対戦ポケモンが山札にもどり、バトル場が空のまま決定を待つ。かわりは、答えのあとに出す。"""
        mine = use(board({"card": PRIMEAPE, "evolved_from": [named(MANKEY)], "energy": [F] * 3, "damage": 40}, guts(90), [H.CHANSEY]))
        theirs = use(board({"card": ARTICUNO, "energy": [W] * 4}, {"card": PRIMEAPE, "evolved_from": [named(MANKEY)], "damage": 10}, [guts(90), H.CHANSEY]), HD, attack=1)
        for name, state, empty in (("mine", mine, 0), ("theirs", theirs, 1)):
            with self.subTest(name=name):
                self.assertEqual((state.decision.kind, state.players[empty].active), (KO_PREVENTION, None))
                self.assertIsNotNone(state.players[1 - empty].active)
                heads, events = answer(state, HD)
                self.assertEqual((knocked(events), heads.decision.kind, heads.decision.player), ([], "promote_active", empty))
                self.assertEqual(knocked(answer(state, TL)[1]), [(1, None)])

    def test_the_check_still_rejects_wrong_states(self):
        """この決定を待つ間だけの例外。ほかの段階の HP 以上のポケモン・ダメージのログがない対象・別のポケモンのワザ・違うカードは、今までどおり正しくない状態。"""
        state = use(board({"card": ARTICUNO, "energy": [W] * 4}, guts(90), [{"card": H.CHANSEY, "damage": 110}]), HD, attack=1)
        self.assertEqual(check_invariants(state), [])
        d = state.decision

        def broken(change):
            bad = state.clone()
            change(bad)
            return " ".join(check_invariants(bad))

        self.assertIn("ログがない", broken(lambda s: setattr(s.players[1].active, "damage", s.players[1].active.damage + 10)))
        attack = d.context_value("attack")
        for changed, text in (((0, state.players[0].bench[0].pokemon_id, *attack[2:]), "ログ attack のカード"), ((0, state.players[1].bench[0].pokemon_id, *attack[2:]), "番のプレイヤーのポケモン"),
                              ((*attack[:3], 0), "ログ attack がない"), ((0, attack[1], H.CHANSEY, 1), "カード id")):
            context = tuple((k, changed if k == "attack" else v) for k, v in d.context)
            with self.subTest(changed=changed):
                self.assertIn(text, broken(lambda s: setattr(s, "decision", dataclasses.replace(d, context=context))))
        done, _ = answer(state, HD)
        done.players[1].active.damage = 100
        self.assertIn("HP 以上のダメージで場に残っている", " ".join(check_invariants(done)))


if __name__ == "__main__":
    unittest.main()
