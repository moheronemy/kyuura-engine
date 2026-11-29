"""v0.212: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、「おもて」の数 × 20 のダメージのあとに「おもて」の数で特殊状態を決める 2 つのワザを使うとき、宣言を
受け付ける（v0.84・v0.116〜v0.211 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。コインは文面どおりすべて投げ、算出したダメージと、条件を満たした特殊状態をバリアーが防ぎ、番を
進める（docs/barrier-coin-count-status-v0.212.md。v0.211 の ``Coin.barrier_whole_coin_path`` に、ダメージの値 ``HeadsOfCoin`` を加えた。カード文面に基づく処理。当時の直接裁定は
未確認）。

- クロバット（neo3-006）［クロスアタック］: 4 枚。「おもて」の数 × 20。「おもて」が 2 枚以上なら相手をこんらん
- やさしいサンダース（neo4-043）［サンダーニードル］: 3 枚。「おもて」の数 × 20。2 枚以上「おもて」なら相手をマヒ
- 特殊状態の条件は「おもて」の数だけ（ダメージを与えたことを条件にしない）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, L, C = "PMCG1-101", "PMCG1-097", "PMCG1-100", "PMCG1-096"
MEWTWO, CROBAT_ID, JOLTEON_ID = "PMCG1-050", "neo3-006", "neo4-043"
CROBAT = {"card": CROBAT_ID, "energy": [G, G, C], "evolved_from": ["neo3-001", "neo3-004"]}
JOLTEON = {"card": JOLTEON_ID, "energy": [L, L, C], "evolved_from": "neo2-049"}
# v0.215（docs/barrier-switch-coin-v0.215.md）: ベトベトハンドもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、コインが入れ替えだけを決めるブルーのほえる（neo1-061）
WEEDLE = {"card": "neo1-061", "energy": [G]}  # v0.214（docs/barrier-failure-coin-v0.214.md）: 成否のコインもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例はキョウのベトベターのベトベトハンド（PMCG6-007）（名前は前の版のまま）
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"


def board(attacker, *, barrier=True):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20 if barrier else 0}, "bench": [RATTATA]}], current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, index, *sides, apply=apply_command, **kw):
    st = with_coin_results(state, *sides)
    return st, apply(st, UseAttack(0, index), **kw)


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


# (攻撃側, コイン, バリアーなしでの相手へのダメージ, バリアーなしでの特殊状態)
CASES = (
    (CROBAT, (T, T, T, T), [0], []), (CROBAT, (H, T, T, T), [20], []), (CROBAT, (H, H, T, T), [40], ["confusion"]), (CROBAT, (T, H, T, H), [40], ["confusion"]),
    (JOLTEON, (T, T, T), [0], []), (JOLTEON, (H, T, T), [20], []), (JOLTEON, (H, H, T), [40], ["paralysis"]), (JOLTEON, (T, H, H), [40], ["paralysis"]),
)


class BarrierCoinCountStatusTest(unittest.TestCase):
    def test_all_coins_flip_and_barrier_prevents_damage_and_status(self):
        for attacker, sides in [(a, s) for a, s, _, _ in CASES] + [(CROBAT, (H,) * 4), (JOLTEON, (H,) * 3)]:
            with self.subTest(card=attacker["card"], sides=sides):
                st, after = attack(board(attacker), 1, *sides)
                ev = events(st, after)
                self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip" and e["source"] == "attack"], [s.value for s in sides])
                kinds = [e["kind"] for e in ev]
                self.assertEqual(kinds.index("damage_prevented"), 1 + len(sides))  # コインのあとにダメージ
                self.assertEqual(kinds.count("effect_prevented"), 1 if sides.count(H) >= 2 else 0)
                self.assertEqual([e for e in ev if e["kind"] in ("damage", "special_condition")], [])
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.names()), (20, ()))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_as_printed(self):
        for attacker, sides, damage, conditions in CASES:
            with self.subTest(card=attacker["card"], sides=sides):
                st, after = attack(board(attacker, barrier=False), 1, *sides)
                ev = events(st, after)
                self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], damage)
                self.assertEqual([e["condition"] for e in ev if e["kind"] == "special_condition"], conditions)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, sides, _, _ in CASES:
            state = board(attacker)
            _, direct = attack(state, 1, *sides)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], sides=sides, mode=mode):
                    self.assertEqual(full(attack(state, 1, *sides, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_failure_coin_still_hc3_without_changing_the_state(self):
        # v0.216（docs/barrier-forced-switch-coin-v0.216.md）: ほえる（入れ替えだけのコイン）もバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、バリアーでない無効（わるいペルシアンのゆうわくを、ミュウの［ニュートラルシールド］に。tests.helpers.neutral_shield_hc3_board）
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode), self.assertRaises(EngineError) as caught:
                apply_kernel(with_coin_results(state, H), command, preflight=mode)
            self.assertEqual(caught.exception.code, HC3)
        self.assertEqual(full(state), before)

    def test_heads_of_coin_damage_only_in_these_two_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for coin in (x for x in elements if isinstance(x, PR.Coin)):
                others = [x for x in elements if x is not coin]
                if (any(isinstance(x, PR.Damage) and type(x.base) is PR.HeadsOfCoin for x in others)
                        and all(PR._whole_coin_barrier_element(x, coin.name) for x in others) and any(isinstance(x, PR.Status) for x in others)):
                    found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"CoinsTimesDamageThenConfuseIfAtLeast": 1, "CoinsTimesDamageThenParalyzeIfAtLeast": 1})

    def test_registration_and_resolution_agree(self):
        for card, kind, condition in ((CROBAT_ID, E.CoinsTimesDamageThenConfuseIfAtLeast, E.CONFUSION), (JOLTEON_ID, E.CoinsTimesDamageThenParalyzeIfAtLeast, E.PARALYSIS)):
            effect = E.DEFAULT_EFFECTS.attack_entry(card, 1).effect
            self.assertIs(type(effect), kind)
            self.assertEqual(kind.opponent_effect_elements, (condition,))
            elements = [x for x in PR.BUILDERS[kind](effect) if not isinstance(x, PR.ReparalysisGuard)]
            self.assertEqual([type(x).__name__ for x in elements], ["Coin", "Damage", "Status"])
            coin, damage, status = elements
            self.assertEqual((coin.count, damage.base.per, status.gate[1].count, status.condition), (effect.coins, effect.per, effect.at_least, condition))

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, CROBAT_ID, JOLTEON_ID):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
