"""v0.455（docs/battle-frenzy-preflight-v0.455.md）: わるいリングマの「だいらんとう」の宣言の前の先読みで、面を入れかえても結果が同じ控えのコインを、「うら」→「おもて」の順の並びだけ試す。"""

from __future__ import annotations

import itertools
import random
import unittest
from unittest import mock

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.engine import apply_command_traced
from kyuura_engine.errors import EngineError
from kyuura_engine.resolution import events, preflight
from kyuura_engine.resolution import programs as P
from tests import helpers as H
from tests import test_hand_bench_attack_conditions_v0_121 as T121

HD, TL, W, F, L = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIRE, H.LIGHTNING
USE, LIMIT = UseAttack(0, 1), "UNSUPPORTED_PREFLIGHT_LIMIT"
SUPER, BAND, ELEKID, DOUBLE = "ES2-032", "neo1-088", "neo1-044", "PMCG1-096"
spec = T121.spec


def board(own=(), opponent=H.HITMONCHAN, bench=(), **extra):
    return T121.table(spec(T121.URSARING, (W, W), below=(T121.TEDDIURSA,), **extra), bench=list(own), opponent=opponent if isinstance(opponent, dict) else spec(opponent), opponent_bench=list(bench))


def explored(state, group=True, mode="derived_full"):
    """(受け付けたか・拒否のコードと理由の文, 試した結果の数, 組の番号)。"""
    seen, real, labels = [], preflight.explore, P.same_condition_bench

    def spy(run, targets):
        seen.append(labels(run, targets))
        return seen[-1]

    with mock.patch.object(preflight, "explore", lambda *a, **k: real(*a, **{**k, "group": group})), mock.patch.object(P, "same_condition_bench", spy):
        try:
            _, trace = apply_command_traced(state.clone(), USE, preflight=mode)
        except EngineError as error:
            return (error.code, str(error)), None, seen[0] if seen else None
    return "ok", trace.of(events.PreflightResult)[0].branches, seen[0]


class CoinClassesTest(unittest.TestCase):
    def test_only_the_first_order_of_each_class_is_tried(self):
        """``Oracle.coin_classes``: 試す並びは、組の中で面を入れかえた並びのうち、1 枚ずつ試すときに最初に来るもの。順番も同じ。"""
        for classes in ((0, 1, 1, 0, 1), (0, 0, 0), (0, 1, 2)):
            found, stack = [], [()]
            while stack:
                script = stack.pop()
                try:
                    found.append(preflight.Oracle(script).coin_classes(classes))
                except preflight.NeedToken as need:
                    stack.extend(script + (token,) for token in reversed(range(need.n)))
            kept, seen = [], set()
            for bits in itertools.product((0, 1), repeat=len(classes)):
                key = tuple(sum(b for b, c in zip(bits, classes) if c == label) for label in sorted(set(classes)))
                if key not in seen:
                    seen.add(key)
                    kept.append(bits)
            self.assertEqual(found, kept)

    def test_the_recorded_values_reproduce_the_same_class(self):
        """``RecordingRandom.coin_classes``: 乱数の使い方は 1 枚ずつと同じ。記録した値を ``Oracle`` に渡すと、組ごとの「おもて」の数が同じ並びになる。"""
        classes = (0, 1, 1, 2, 0, 1)
        for seed in range(64):
            state = board()
            state.rng = random.Random(seed)
            recorder = preflight.RecordingRandom(state)
            bits = recorder.coin_classes(classes)
            plain = random.Random(seed)
            self.assertEqual(bits, tuple(plain.getrandbits(1) for _ in classes))
            again = preflight.Oracle(tuple(value for value, _ in recorder.tokens)).coin_classes(classes)
            count = lambda sides: [sum(b for b, c in zip(sides, classes) if c == label) for label in (0, 1, 2)]
            self.assertEqual(count(again), count(bits))


class SameConditionTest(unittest.TestCase):
    def test_basic_energy_does_not_matter(self):
        same = [spec(H.CHANSEY, (W,)), spec(H.CHANSEY, (F, F)), spec(H.CHANSEY)]
        self.assertEqual(explored(board(own=same)), ("ok", 2 * 2 * 4, (0, 1, 2, 2, 2)))

    def test_different_conditions_are_separate(self):
        plain = spec(H.CHANSEY)
        for name, other in (("card", spec(H.RATTATA)), ("damage", spec(H.CHANSEY, damage=10)), ("tool", spec(H.CHANSEY, trainers=[(BAND, None)])), ("special_energy", spec(H.CHANSEY, (DOUBLE,)))):
            with self.subTest(name=name):
                answer, tried, classes = explored(board(own=[plain, other]))
                self.assertEqual((answer, len(set(classes))), ("ok", 4))
        self.assertEqual(len(set(explored(board(own=[plain], bench=[plain]))[2])), 4)  # おたがいの控えは分ける
        power = {"card": H.HAUNTER, "evolved_from": H.GASTLY}
        self.assertNotIn("ok", explored(board(own=[power, power]))[0])  # ［とうめい］は今までどおり止まる
        lamp = [spec(H.VENUSAUR, below=(H.BULBASAUR, H.IVYSAUR)) for _ in range(2)]
        self.assertEqual(len(set(explored(board(own=lamp))[2])), 4)  # 特殊能力を持つポケモンは分ける

    def test_the_source_of_a_transformation_is_separate(self):
        """［すごいへんしん］のメタモンの変身のもとになっている控えは、きぜつするとメタモンの姿が変わるので、同じカードの控えと分ける。"""
        state = H.build_test_state([{"active": spec(T121.URSARING, (W, W), below=(T121.TEDDIURSA,)), "bench": [H.CHANSEY, H.CHANSEY]}, {"active": {"card": SUPER, "energy": [W]}, "bench": [H.CHANSEY]}],
                                   turn_number=6, current_player=1)
        state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
        source = state.players[0].bench[1].pokemon_id
        state = apply_command(apply_command(state, ResolveDecision(1, state.decision.id, (source,))), EndTurn(1))
        self.assertEqual(len(set(explored(state)[2])), 5)


class PreflightTest(unittest.TestCase):
    BENCH = (spec(H.CHANSEY, damage=100), spec(H.CHANSEY, damage=100), spec(H.CHANSEY), spec(H.RATTATA, (W,)))

    def test_same_answer_as_trying_every_order(self):
        """受け付けるか・拒否のコードと理由の文は、まとめない先読みと同じ。"""
        beast = {"card": H.HAUNTER, "evolved_from": H.GASTLY}
        boards = [board(own=self.BENCH, bench=self.BENCH), board(own=self.BENCH, bench=self.BENCH[:3], confusion=True), board(own=self.BENCH, opponent=ELEKID),
                  board(own=self.BENCH, opponent=spec(H.HITMONCHAN, damage=60, trainers=[(BAND, None)])), board(own=self.BENCH, bench=[beast])]
        fewer = 0
        for state in boards:
            for mode in ("derived_full", "derived"):
                grouped, plain = explored(state, True, mode), explored(state, False, mode)
                self.assertEqual(grouped[0], plain[0])
                fewer += grouped[1] is not None and grouped[1] < plain[1]
        self.assertGreaterEqual(fewer, 6)

    def test_the_stopped_scene_is_accepted(self):
        """対戦で止まった場面の形: 場のポケモン 12 匹で、相手のバトル場がベイビィポケモン（ルールのコインが 1 枚加わる）。"""
        own = [spec(T121.URSARING, (W,), below=(T121.TEDDIURSA,)), spec(H.RATTATA), spec(H.LAPRAS, (W,)), spec(H.LAPRAS), spec(H.LAPRAS)]
        bench = [spec(ELEKID, (L,)), spec(H.PIKACHU, (L,)), spec(H.PIKACHU, (L, L)), spec(H.ELECTABUZZ, (L,)), spec(H.ELECTABUZZ)]
        state = board(own=own, opponent=ELEKID, bench=bench)
        self.assertEqual(explored(state, False)[0][0], LIMIT)
        answer, tried, _ = explored(state)
        self.assertEqual((answer, tried), ("ok", 2 ** 5 * 4 * 3 * 3 + 1))  # 1 匹ずつの 5 匹・ラプラス 3 匹・ピカチュウ 2 匹・エレブー 2 匹と、ルールのコインの「うら」

    def test_the_limit_itself_is_unchanged(self):
        """12 匹がどれも違う条件なら、ほかのコインが加わると今までどおり止まる。"""
        different = [spec(H.CHANSEY, damage=10 * n) for n in range(5)]
        self.assertEqual(preflight.MAX_BRANCHES, 4096)
        self.assertEqual(explored(board(own=different, bench=different, confusion=True))[0][0], LIMIT)

    def test_every_pokemon_still_has_its_own_coin(self):
        """実際のコイン・面と個体の対応・ログは変わらない（同じ条件の控えの、どちらが「おもて」でもよい）。"""
        for sides in ((TL, TL, HD, TL), (TL, TL, TL, HD)):
            state = board(own=[spec(H.CHANSEY), spec(H.CHANSEY)])
            done = apply_command(H.with_coin_results(state, *sides), USE)
            self.assertEqual([p.damage for p in done.players[0].bench], [20 if side is HD else 0 for side in sides[2:]])
            self.assertEqual([e["result"] for e in done.log if e["kind"] == "coin_flip"], [side.value for side in sides])
            (record,) = [e for e in done.log if e["kind"] == "pokemon_coin_results"]
            self.assertEqual(record["results"], tuple(side.value for side in sides))


if __name__ == "__main__":
    unittest.main()
