"""v0.238: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、0.237.0 で HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）のまま残った 4 登録のワザを使う（docs/light-pulse-last-hc3-v0.238.md。v0.228〜v0.237 と同じ、カード文面に
基づく実装解釈。当時の直接裁定は未確認）。

- ［ツイスター］ES3-032#0: 20 → 相手がきぜつせず、もどすカードがあればコイン 1 枚。ダメージは通り、「おもて」の、ついているカードを手札にもどす効果は防ぐ
- ［やみのこえ］PMCG6-054#1: 40 → 相手がきぜつしなければコイン 2 枚。ダメージは通り、すべて「おもて」の、山札にもどす効果は防ぐ（山札も切らない）
- ［エナジーサイクル］neo2-024#0: 控えがいなければ失敗 → コイン 1 枚。「おもて」の、守られたポケモンからはがしてつけ替える効果は防ぎ、はがすカード・つける控えを選ぶ決定を出さない
- ［すくいなげ］neo4-078#0: 控えがいなければ失敗（コインの前）→ コイン 1 枚。「おもて」の手札にもどす効果も、「うら」の入れ替えも防ぎ、入れ替えの決定を出さない
- 守りなしでは今までどおり（選ぶのは文面どおりのプレイヤー）。［ニュートラルシールド］は進化ポケモンのワザで HC3 のまま、［バリアー］は今までどおり受理
"""
from __future__ import annotations

import inspect
import re
import unittest
from types import SimpleNamespace

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
P, F, DCE, DEFENDER = "PMCG1-101", "PMCG1-102", "PMCG1-096", "PMCG1-079"
DRAGONITE, DRAGONAIR, DRATINI, MEW, MEWTWO = "neo4-094", "neo4-093", "PMCG1-065", "PR1-005", "PMCG1-050"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"

TWISTER = ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)  # ピジョン（1 進化）
CALL_OF_THE_NIGHT = ({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1)  # ナツメのゲンガー（2 進化）
ENERGY_CYCLE = ({"card": "neo2-024", "energy": [P], "evolved_from": "neo2-022"}, 0)  # ネイティオ（1 進化）
TUSK_TOSS = ({"card": "neo4-078", "energy": [F, F], "evolved_from": "neo4-072"}, 0)  # わるいドンファン（1 進化）


def board(spec, kind="guard", coins=(H,), damage=20, bench=2, trainers=0):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］（主体 0 に 40）を使うやさしいカイリュー（HP 100。闘 闘 無色2個）、none: 使わずに番を終えるカイリュー、
    neutral: ミュウ、barrier: 番 6 に［バリアー］を使うミュウツー）のダメージは ``damage``、控えはコラッタ ``bench`` 匹、ついているディフェンダーは ``trainers`` 枚。
    番 7 に主体 0 がワザを使う。コインは ``coins``、そのあとは「うら」。"""
    attacker, _ = spec
    if kind == "neutral":
        defender = {"card": MEW, "energy": [P, DCE]}
    elif kind == "barrier":
        defender = {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": damage}
    else:
        defender = {"card": DRAGONITE, "energy": [F, F, DCE], "evolved_from": [DRATINI, DRAGONAIR], "damage": damage,
                    "trainers": [(DEFENDER, 7)] * trainers}
    st = build_test_state([{"active": attacker, "bench": [RATTATA, RATTATA], "deck": [RATTATA] * 6},
                           {"active": defender, "bench": [{"card": RATTATA}] * bench, "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins, *([T] * 6))
    if kind in ("guard", "barrier"):
        st, _ = settle(apply_command(st, UseAttack(1, 0 if kind == "guard" else 1)))
    else:
        st = apply_command(st, EndTurn(1))
    assert (st.current_player, st.turn_number, st.decision) == (0, 7, None)
    return st


def settle(state, apply=apply_command, pick=None, **kw):
    """決定に答える（主体 0 の決定は ``pick`` の種類ごとの番目、ほかは最初の選択肢）。答えた決定の (主体, 種類, 選択肢の数) の一覧も返す。"""
    answered = []
    while state.decision is not None:
        d = state.decision
        i = (pick or {}).get(d.kind, 0) if d.player == 0 else 0
        answered.append((d.player, d.kind, len(d.options)))
        state = apply(state, ResolveDecision(d.player, d.id, tuple(d.options[i:i + max(1, d.min_choices)])), **kw)
    return state, answered


def attack(state, spec, apply=apply_command, pick=None, **kw):
    new, answered = settle(apply(state, UseAttack(0, spec[1]), **kw), apply, pick, **kw)
    return new, [dict(e) for e in new.log[len(state.log):]], answered


def coins(events):
    return [e["result"] for e in events if e["kind"] == "coin_flip" and e["source"] == "attack"]


def kinds(events, *names):
    return [e for e in events if e["kind"] in names]


def prevented(events):
    return [(e["pokemon_id"], e["element"]) for e in kinds(events, "effect_prevented")]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


def card_ids(state, cards):
    return sorted(state.cards[c].card_id for c in cards)


MOVES = ("attached_cards_to_hand", "return_in_play_to_deck", "return_in_play_to_hand", "forced_switch", "move_opponent_energy", "shuffle")


class GuardedTest(unittest.TestCase):
    def assert_unmoved(self, st, done, events):
        guard = st.players[1].active
        self.assertEqual(done.players[1].active.pokemon_id, guard.pokemon_id)
        self.assertEqual(done.players[1].active.energy, guard.energy)
        self.assertEqual(card_ids(done, done.players[1].hand), sorted(card_ids(st, st.players[1].hand) + [RATTATA]))  # 番 8 のはじめに 1 枚引く
        self.assertEqual((len(done.players[1].deck), len(done.players[1].bench)), (len(st.players[1].deck) - 1, len(st.players[1].bench)))
        self.assertEqual(kinds(events, *MOVES), [])
        self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_twister_damage_and_return_prevented(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(TWISTER, coins=(side,))
                done, ev, answered = attack(st, TWISTER)
                self.assertEqual([(e["player"], e["amount"]) for e in kinds(ev, "damage")], [(1, 20)])
                self.assertEqual(coins(ev), [side.value])
                self.assertEqual(prevented(ev), [(st.players[1].active.pokemon_id, "attached_return")] if side is H else [])
                self.assertEqual((answered, done.players[1].active.damage), ([], 40))
                self.assert_unmoved(st, done, ev)

    def test_call_of_the_night_damage_and_return_to_deck_prevented(self):
        for flips in ((H, H), (H, T), (T, T)):
            with self.subTest(flips=flips):
                st = board(CALL_OF_THE_NIGHT, coins=flips)
                done, ev, answered = attack(st, CALL_OF_THE_NIGHT)
                self.assertEqual([(e["player"], e["amount"]) for e in kinds(ev, "damage")], [(1, 40)])
                self.assertEqual(coins(ev), [[side.value for side in flips]] if len(coins(ev)) == 1 else [side.value for side in flips])
                self.assertEqual(prevented(ev), [(st.players[1].active.pokemon_id, "return_in_play_to_deck")] if flips == (H, H) else [])
                self.assertEqual((answered, done.players[1].active.damage), ([], 60))
                self.assert_unmoved(st, done, ev)

    def test_damage_knock_out_flips_no_coin(self):
        for spec, damage in ((TWISTER, 20), (CALL_OF_THE_NIGHT, 40)):
            for kind in ("guard", "none"):
                with self.subTest(card=spec[0]["card"], kind=kind):
                    st = board(spec, kind, coins=(H, H), damage=100 - damage)
                    done, ev, answered = attack(st, spec)
                    self.assertEqual(coins(ev), [])
                    order = [e["kind"] for e in kinds(ev, "damage", "coin_flip", "effect_prevented", "knock_out", "take_prize")]
                    self.assertEqual(order, ["damage", "knock_out", "take_prize"])
                    self.assertEqual(answered, [(0, "take_prize", 6), (1, "promote_active", 2)])
                    self.assertEqual((len(done.players[0].prizes), done.current_player, done.turn_number), (5, 1, 8))

    def test_energy_cycle_move_prevented_without_choices(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(ENERGY_CYCLE, coins=(side,))
                new = apply_command(st, UseAttack(0, 0))
                self.assertIsNone(new.decision)  # はがすカード・つける控えを選ぶ決定を出さない
                done, ev, answered = attack(st, ENERGY_CYCLE)
                self.assertEqual((coins(ev), kinds(ev, "damage"), answered), ([side.value], [], []))
                self.assertEqual(prevented(ev), [(st.players[1].active.pokemon_id, "energy_move")] if side is H else [])
                self.assertEqual([p.energy for p in done.players[1].bench], [[], []])
                self.assert_unmoved(st, done, ev)

    def test_tusk_toss_both_sides_prevented_without_choice(self):
        for side, element in ((H, "return_in_play_to_hand"), (T, "forced_switch")):
            with self.subTest(side=side):
                st = board(TUSK_TOSS, coins=(side,))
                self.assertIsNone(apply_command(st, UseAttack(0, 0)).decision)  # 入れ替えの決定を出さない
                done, ev, answered = attack(st, TUSK_TOSS)
                self.assertEqual((coins(ev), kinds(ev, "damage"), answered), ([side.value], [], []))
                self.assertEqual(prevented(ev), [(st.players[1].active.pokemon_id, element)])
                self.assert_unmoved(st, done, ev)

    def test_no_bench_fails_before_the_coin(self):
        for spec in (ENERGY_CYCLE, TUSK_TOSS):
            for kind in ("guard", "none"):
                with self.subTest(card=spec[0]["card"], kind=kind):
                    st = board(spec, kind, bench=0)
                    done, ev, answered = attack(st, spec)
                    self.assertEqual((coins(ev), prevented(ev), answered), ([], [], []))
                    self.assertEqual([e["kind"] for e in kinds(ev, "attack_failed")], ["attack_failed"])
                    self.assertEqual((done.players[1].active.energy, done.current_player, done.turn_number), (st.players[1].active.energy, 1, 8))

    def test_preflight_modes_match_direct(self):
        for spec, flips in ((TWISTER, (H,)), (CALL_OF_THE_NIGHT, (H, H)), (ENERGY_CYCLE, (H,)), (TUSK_TOSS, (H,)), (TUSK_TOSS, (T,))):
            with self.subTest(card=spec[0]["card"], flips=flips):
                st = board(spec, coins=flips)
                direct = attack(st, spec)[0]
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(attack(st, spec, apply_kernel, preflight=mode)[0]), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_twister_returns_energy_and_trainer_cards(self):
        st = board(TWISTER, "none", trainers=1)
        done, ev, answered = attack(st, TWISTER)
        self.assertEqual(coins(ev), ["heads"])
        self.assertEqual(done.players[1].active.energy, [])
        self.assertEqual(card_ids(done, done.players[1].hand), sorted([RATTATA, F, F, DCE, DEFENDER]))
        self.assertEqual(len(kinds(ev, "attached_cards_to_hand")), 1)

    def test_call_of_the_night_returns_to_deck(self):
        st = board(CALL_OF_THE_NIGHT, "none", coins=(H, H))
        done, ev, answered = attack(st, CALL_OF_THE_NIGHT)
        self.assertEqual([e["kind"] for e in kinds(ev, "return_in_play_to_deck", "shuffle")], ["return_in_play_to_deck", "shuffle"])
        self.assertEqual(answered, [(1, "promote_active", 2)])
        self.assertEqual((len(done.players[1].deck), card_ids(done, [done.players[1].active.card])), (5 + 6, [RATTATA]))

    def test_energy_cycle_attacker_chooses_card_then_bench(self):
        st = board(ENERGY_CYCLE, "none")
        new = apply_command(st, UseAttack(0, 0))
        self.assertEqual((new.decision.player, new.decision.kind, len(new.decision.options)), (0, "move_opponent_energy", 3))
        dce = st.players[1].active.energy[2]
        done, ev, answered = attack(st, ENERGY_CYCLE, pick={"move_opponent_energy": 2, "select_pokemon": 1})
        self.assertEqual(answered, [(0, "move_opponent_energy", 3), (0, "select_pokemon", 2)])
        self.assertEqual((done.players[1].bench[1].energy, done.players[1].bench[0].energy), ([dce], []))
        self.assertNotIn(dce, done.players[1].active.energy)

    def test_tusk_toss_heads_hand_tails_opponent_chooses(self):
        done, ev, answered = attack(board(TUSK_TOSS, "none", coins=(H,)), TUSK_TOSS)
        self.assertEqual((answered, len(kinds(ev, "return_in_play_to_hand"))), ([(1, "promote_active", 2)], 1))
        self.assertIn(DRAGONITE, card_ids(done, done.players[1].hand))
        st = board(TUSK_TOSS, "none", coins=(T,))
        new = apply_command(st, UseAttack(0, 0))
        self.assertEqual((new.decision.player, new.decision.kind), (1, "forced_switch"))
        done, ev, answered = attack(st, TUSK_TOSS)
        self.assertEqual(card_ids(done, [done.players[1].active.card]), [RATTATA])
        self.assertIn(st.players[1].active.pokemon_id, [p.pokemon_id for p in done.players[1].bench])


class ExcludedTest(unittest.TestCase):
    def test_neutral_shield_keeps_hc3_and_barrier_unchanged(self):
        for spec in (TWISTER, CALL_OF_THE_NIGHT, ENERGY_CYCLE, TUSK_TOSS):
            with self.subTest(card=spec[0]["card"]):
                st = board(spec, "neutral", coins=(H, H))
                before = full(st)
                self.assertEqual(code_of(self, lambda: apply_command(st, UseAttack(0, spec[1]))), HC3)  # 進化ポケモンのワザ
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(code_of(self, lambda: apply_kernel(st, UseAttack(0, spec[1]), preflight=mode)), HC3)
                self.assertEqual(full(st), before)
                done, ev, answered = attack(board(spec, "barrier", coins=(H, H)), spec)
                self.assertEqual((kinds(ev, "damage"), answered, len(prevented(ev))), ([], [], 1))

    def test_paths_only_for_the_printed_shapes(self):
        def whole(program):
            coin = next(e for e in program if isinstance(e, PR.Coin))
            return coin.light_pulse_whole_coin_path(SimpleNamespace(program=program, redirect=None))

        def own(program):
            index = len(program) - 1
            return program[index].light_pulse_effect_coin_path(SimpleNamespace(program=program, index=index, redirect=None))

        damage, coin, fail = PR.Damage(PR.OPP, PR.Printed()), PR.Coin("coin"), PR.FailWithoutOpponentBench()
        to_deck = PR.ReturnOpponentToDeck(required=False, gate=("coin", PR.AtLeast(2)))
        self.assertTrue(whole((damage, PR.Coin("coin", count=2), to_deck)))
        self.assertTrue(whole((fail, coin, PR.MoveOpponentEnergyToBench(any_card=True, gate=("coin", H)))))
        self.assertTrue(whole((fail, coin, PR.ReturnOpponentToHand(gate=("coin", H)), PR.ForceSwitch(gate=("coin", T)))))
        self.assertTrue(own((damage, PR.ReturnAttachedCardsToHand())))
        rejected = {
            "fail check only": (fail, coin),
            "damage after the coin": (PR.Coin("coin", count=2), damage, to_deck),
            "optional switch": (fail, coin, PR.ForceSwitch(gate=("coin", T), optional=True)),
            "switch after damage": (damage, coin, PR.ForceSwitch(gate=("coin", T), after_damage="damage")),
            "with a status": (damage, coin, PR.Status(PR.SLEEP, gate=("coin", H)), PR.ForceSwitch(gate=("coin", T))),
            "with a heal": (coin, PR.HealCounters(PR.E.HEAL_OPPONENT_ACTIVE, gate=("coin", H)), PR.ForceSwitch(gate=("coin", T))),
            "coin by opponent energy": (PR.Coin("coin", count=0, per_opponent_energy=True), to_deck),
            "bonus damage": (coin, PR.Damage(PR.OPP, PR.PrintedPlusBonus("coin", 10)), PR.ForceSwitch(gate=("coin", T))),
        }
        for name, program in rejected.items():
            with self.subTest(name=name):
                self.assertFalse(whole(program))
        self.assertFalse(own((PR.Damage(PR.SELF, PR.Fixed(10), name="self_damage"), PR.ReturnAttachedCardsToHand())))
        self.assertFalse(own((damage, PR.Status(PR.SLEEP, local_coin=H), PR.ReturnAttachedCardsToHand())))

    def test_the_paths_are_shared_code(self):
        self.assertIn("_whole_coin_barrier_move", inspect.getsource(PR._light_pulse_whole_coin_move))
        self.assertIn("_light_pulse_whole_coin_move", inspect.getsource(PR.Coin.light_pulse_whole_coin_path))
        self.assertIn("_light_pulse_own_coin_path", inspect.getsource(PR.ReturnAttachedCardsToHand.light_pulse_effect_coin_path))
        for fn in (PR.Coin.light_pulse_whole_coin_path, PR._light_pulse_whole_coin_move, PR.ReturnAttachedCardsToHand.light_pulse_effect_coin_path):
            self.assertIsNone(re.search(r'"(?:PMCG|PR|PRN|neo|ES|QSG|GD)\d*-\d+"', inspect.getsource(fn)))  # カード ID で分けない


if __name__ == "__main__":
    unittest.main()
