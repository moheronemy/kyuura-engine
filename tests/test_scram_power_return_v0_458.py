"""v0.458（docs/scram-power-return-v0.458.md）: 同じコマンドの中で残りHPが「10」になり、そのとき消えていた［ずらかる］の力が、そのあともどる場面。SC2 の続行規約
PC-SCRAM-NOT-ON-POWER-RETURN@1（v0.354）を当てて、はたらかせない（v0.457 までは内部エラーか、規約と違ってはたらいていた）。規約のない集合は SC2 で止まる。新しい裁定はない。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, PromoteActive, ResolveDecision, TakePrize, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.convention_checks import records, under
from tests.log_audit import log_problems

HD, TL, W, G = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.GRASS
SC2, CONV, SET = "UNRESOLVED_SCRAM_POWER_RESTORED", "PC-SCRAM-NOT-ON-POWER-RETURN", ("CS-KYUURA-PLAY-TR137", 1)
WEEPINBELL, ARTICUNO, FLAAFFY, MAGBY = "GD4-007", "PMCG3-023", "neo4-044", "neo1-022"
POOL = H.load_card_pool()


def below(card):
    name = POOL.get(card).evolves_from
    if name is None or POOL.get(card).stage in ("basic", "baby"):
        return []
    under_card = next(i for i, d in sorted(POOL.definitions.items()) if d.name_ja == name and d.supported)
    return below(under_card) + [under_card]


def mon(card, **extra):
    stack = below(card)
    return {"card": card, **({"evolved_from": stack} if stack else {}), **extra}


def ape(damage, **extra):
    return mon(H.BROCKS_PRIMEAPE, damage=damage, **extra)


def board(attacker, active, bench=(H.CHANSEY,), own=(H.CHANSEY,), hand=(), theirs=(), key=SET):
    state = H.build_test_state([{"active": attacker, "bench": list(own), "deck": [W] * 12, "hand": list(hand)}, {"active": active, "bench": list(bench), "deck": [W] * 12, "hand": list(theirs)}], turn_number=7)
    return under(state, key)


def kinds(state, *wanted):
    return [e["kind"] for e in state.log if e["kind"] in wanted]


class PokemonCheckTest(unittest.TestCase):
    def test_natural_game(self):
        """正式な対戦開始からの局で、「どく」のダメージで残りHPが「10」になり、同じポケモンチェックでねむりからさめる。はたらかず、記録を書き、監査に通る。"""
        bell, mankey = below(WEEPINBELL)[0], below(H.BROCKS_PRIMEAPE)[0]
        g = Game((deck({bell: 4, WEEPINBELL: 4, G: 30}), deck({mankey: 4, H.BROCKS_PRIMEAPE: 4})), ((bell, WEEPINBELL, G, G), (mankey, H.BROCKS_PRIMEAPE)), conventions="CS-KYUURA-PLAY-TR137@1")
        g.place(0, bell).place(1, mankey).start().attach(0, G).end().end().evolve(0, WEEPINBELL).attach(0, G).end().evolve(1, H.BROCKS_PRIMEAPE).end()
        for count in range(6):
            g.state = H.with_coin_results(g.state, HD if count == 5 else TL)
            g.do(UseAttack(0, 0) if count % 2 == 0 else EndTurn(1))
        primeape = g.active(1)
        self.assertEqual((primeape.damage, primeape.conditions.asleep, kinds(g.state, "scram")), (60, False, []))
        self.assertEqual([[r[k] for k in ("player", "pokemon_id", "amount")] for r in records(g.state, CONV)], [[1, primeape.pokemon_id, 60]])
        self.assertEqual(log_problems(g.state), [])

    def attack_asleep(self, key, side):
        state = board(mon(H.HITMONCHAN, energy=[H.FIGHTING]), ape(40, sleep=True), key=key)
        return apply_command(H.with_coin_results(state, side), UseAttack(0, 0))

    def test_hit_while_asleep(self):
        """ねむっているあいだにワザで「10」になり、そのポケモンチェックでさめる。さめなければ記録はない。"""
        for side, count in ((HD, 1), (TL, 0)):
            done = self.attack_asleep(SET, side)
            self.assertEqual((done.phase, done.players[1].active.damage, len(records(done, CONV)), kinds(done, "scram")), (Phase.MAIN, 60, count, []))
        after = apply_command(self.attack_asleep(SET, HD), EndTurn(1))  # 残りHPが変わらないあいだは、あとからもはたらかない
        self.assertEqual((len(records(after, CONV)), kinds(after, "scram")), (1, []))

    def test_woken_by_the_same_attack(self):
        """「めざめのキッス」: ねむっているあいだに、弱点で 40 のダメージを受けて「10」になり、同じワザでさめる（v0.457 まではワザの終わりにはたらいた）。規約のない集合は宣言の前に止まる。"""
        jynx = mon("GD6-012", energy=[H.PSYCHIC] * 4)
        done = apply_command(board(jynx, ape(20, sleep=True)), UseAttack(0, 1))
        self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.asleep, kinds(done, "scram"), len(records(done, CONV))), (60, False, [], 1))
        with self.assertRaises(UnsupportedError) as raised:
            apply_command(board(jynx, ape(20, sleep=True), key=C.DEFAULT_SET), UseAttack(0, 1))
        self.assertEqual(raised.exception.code, SC2)

    def test_strict_set_still_halts(self):
        done = self.attack_asleep(C.DEFAULT_SET, HD)
        self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, SC2))


class GasTest(unittest.TestCase):
    def state(self, key):
        return H.with_coin_results(board(mon(ARTICUNO, energy=[W] * 4), mon(H.MUK, damage=20), [ape(50)], key=key), HD)

    def test_the_gas_is_knocked_out_by_the_same_attack(self):
        """「ふぶき」で、かがくへんかガスのベトベトンがきぜつし、控えのオコリザルが「10」になる。"""
        state = apply_command(self.state(SET), UseAttack(0, 1))
        self.assertEqual((state.phase, len(records(state, CONV)), kinds(state, "scram", "knock_out")), (Phase.TAKE_PRIZE, 1, ["knock_out"]))
        state = apply_command(apply_command(state, TakePrize(0, 0)), PromoteActive(1, state.players[1].bench[0].card))
        self.assertEqual((state.phase, state.players[1].active.damage, kinds(state, "scram"), len(records(state, CONV))), (Phase.MAIN, 60, [], 1))
        with self.assertRaises(UnsupportedError) as raised:
            apply_command(self.state(C.DEFAULT_SET), UseAttack(0, 1))
        self.assertEqual(raised.exception.code, SC2)


class ExpiringEffectTest(unittest.TestCase):
    def play(self, key, card, index, energy, damage):
        """力を止めるワザ → 次の自分の番に、入れ替わったエビワラーの「ジャブ」で残りHPが「10」になり、その番の終わりに効果が消える。"""
        state = board(mon(card, energy=energy), ape(damage), own=(mon(H.HITMONCHAN, energy=[H.FIGHTING]),), hand=(H.SWITCH,), key=key)
        state = apply_command(apply_command(state, UseAttack(0, index)), EndTurn(1))
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.SWITCH)[0]))
        while state.decision is not None:
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
        return apply_command(state, UseAttack(0, 0))

    def test_the_power_returns_at_the_end_of_the_turn(self):
        """v0.457 までは、どちらも規約と違ってはたらいた。スタンウェーブのあとは、規約のない集合でも止まらずにはたらいた。"""
        for name, args in (("スタンウェーブ", (FLAAFFY, 1, [H.LIGHTNING] * 2, 10)), ("モクモク", (MAGBY, 0, [H.FIRE], 30))):
            with self.subTest(name=name):
                done = self.play(SET, *args)
                self.assertEqual((done.phase, done.players[1].active.damage, kinds(done, "scram"), len(records(done, CONV))), (Phase.MAIN, 60, [], 1))
                strict = self.play(C.DEFAULT_SET, *args)
                self.assertEqual((strict.phase, strict.halt.code, kinds(strict, "scram")), (Phase.HALTED, SC2, []))


class UnchangedTest(unittest.TestCase):
    def test_works_when_the_power_is_working(self):
        """「10」になった時に力がはたらいていれば、今までどおりはたらく。"""
        for key in (SET, C.DEFAULT_SET):
            done = apply_command(board(mon(H.HITMONCHAN, energy=[H.FIGHTING]), ape(40), key=key), UseAttack(0, 0))
            self.assertEqual((kinds(done, "scram"), records(done, CONV)), (["scram"], []))

    def test_works_when_it_becomes_ten_again(self):
        """はたらかなかったあと、回復してもう一度「10」になれば、はたらく。"""
        state = board(mon(H.HITMONCHAN, energy=[H.FIGHTING]), ape(40, sleep=True), theirs=(H.POTION,))
        state = apply_command(H.with_coin_results(state, HD), UseAttack(0, 0))
        state = apply_command(state, PlayTrainer(1, H.uids(state, 1, "hand", H.POTION)[0]))
        while state.decision is not None:
            d = state.decision
            pid = state.players[1].active.pokemon_id
            state = apply_command(state, ResolveDecision(1, d.id, (pid,) if pid in d.options else d.options[-1:]))
        self.assertEqual(state.players[1].active.damage, 40)
        done = apply_command(apply_command(state, EndTurn(1)), UseAttack(0, 0))
        self.assertEqual(len(kinds(done, "scram")), 1)


if __name__ == "__main__":
    unittest.main()
