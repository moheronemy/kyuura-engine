"""v0.213: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、移動を禁止するコインのワザを使うとき、宣言を受け付け、コインを文面どおり投げ、バリアーがダメージ・
特殊状態・移動の禁止を防いで番を進める（v0.36〜v0.212 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``。docs/barrier-retreat-lock-coin-v0.213.md。カード文面に基づく処理。当時の
直接裁定は未確認）。

- わるいアリアドス（neo4-011）［どくしばり］: 30・どく。この要素のコインの「おもて」なら、次の相手の番が終わるまで、このワザを受けた相手はバトル場をはなれられない（きぜつは除く）
- わるいオクタン（neo4-037）［しめつづける］: 20。ワザ全体のコインの「おもて」ならマヒ、「うら」なら次の相手の番、にげるエネルギーが 1 個ぶん多い
- わるいゴースト（neo4-055）［とりかこむ］: 20。ワザ全体のコインの「おもて」ならねむり、「うら」なら次の相手の番、にげることができない
- 同じ形（相手の対戦ポケモンへの移動の禁止だけを、この要素のコインで決める）: ［からまるいと］（ES1-002・QSG-002）・［からみつく］（ES2-004）・［クモのす］（neo1-011）
- 範囲の外（HC3 のまま）: ワザの禁止（［こおりつかせる］・［にらみつける］）、成否のコイン、［ベトベトハンド］
"""
from __future__ import annotations

import json
import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, IllegalActionError, ResolveDecision, Retreat, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, W, C = "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-096"
MEWTWO = "PMCG1-050"  # にげる 3
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
CARDS = {c["id"]: c for c in json.loads((ROOT / "kyuura_engine" / "data" / "kyuura_cards.json").read_text(encoding="utf-8"))["cards"]}
BYNAME = {}
for _cid, _c in CARDS.items():
    if _c.get("pokemon"):
        BYNAME.setdefault(_c["name"]["ja"], _cid)


def evolved(card, energy):
    chain, c = [], CARDS[card]
    while c["pokemon"].get("evolves_from"):
        below = BYNAME[c["pokemon"]["evolves_from"]["ja"]]
        chain.insert(0, below)
        c = CARDS[below]
    spec = {"card": card, "energy": energy}
    if chain:
        spec["evolved_from"] = chain if len(chain) > 1 else chain[0]
    return spec


ARIADOS, OCTILLERY, HAUNTER = evolved("neo4-011", [G, G, G]), evolved("neo4-037", [W, C]), evolved("neo4-055", [P, P])
CATERPIE, SPIDER, PILOSWINE = evolved("ES1-002", [G]), evolved("neo1-011", [G]), evolved("neo1-032", [W, W, C])
# (攻撃側, ワザ, コイン, バリアーなしで相手の番に「にげる」が止まるコード（None なら止まらない）)
CASES = (
    (ARIADOS, 1, H, "LEAVE_ACTIVE_PREVENTED"), (ARIADOS, 1, T, None),
    (OCTILLERY, 1, T, "WRONG_RETREAT_COST"), (OCTILLERY, 1, H, "POKEMON_PARALYZED"),
    (HAUNTER, 1, T, "RETREAT_PREVENTED"), (HAUNTER, 1, H, "POKEMON_ASLEEP"),
    (CATERPIE, 1, H, "LEAVE_ACTIVE_PREVENTED"), (SPIDER, 0, H, "RETREAT_PREVENTED"),
)


def board(attacker, *, barrier=True):
    # バリアーで超 1 枚をトラッシュするので、にげる 3 に足りる 3 枚が残るようにする
    mewtwo = {"card": MEWTWO, "energy": [P] * (4 if barrier else 3), "damage": 20 if barrier else 0}
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": mewtwo, "bench": [RATTATA]}], current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, index, *sides, apply=apply_command, **kw):
    st = with_coin_results(state, *sides)
    return st, apply(st, UseAttack(0, index), **kw)


def retreat(state):
    mewtwo = state.players[1].active
    return apply_command(state, Retreat(1, tuple(mewtwo.energy), state.players[1].bench[0].card))


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class BarrierRetreatLockTest(unittest.TestCase):
    def test_barrier_prevents_the_lock_and_the_opponent_can_retreat(self):
        for attacker, index, side, _ in CASES:
            with self.subTest(card=attacker["card"], side=side):
                st, after = attack(board(attacker), index, side)
                ev = [dict(e) for e in after.log[len(st.log):]]
                self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip" and e["source"] == "attack"], [side.value])
                self.assertEqual([e for e in ev if e["kind"] in ("damage", "special_condition", "persistent_effect_added") and e.get("player", 1) == 1], [])
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.names(), mewtwo.persistent_effects), (20, (), ()))
                self.assertEqual((after.decision, after.current_player), (None, 1))
                moved = retreat(after)  # このワザによる移動の禁止で拒否されない
                self.assertIsNot(moved.players[1].active.card, mewtwo.card)

    def test_without_barrier_the_lock_applies_and_expires(self):
        for attacker, index, side, code in CASES:
            with self.subTest(card=attacker["card"], side=side):
                _, after = attack(board(attacker, barrier=False), index, side)
                if code is None:
                    retreat(after)
                    continue
                with self.assertRaises(IllegalActionError) as caught:
                    retreat(after)
                self.assertEqual(caught.exception.code, code)
                ended = apply_command(after, EndTurn(1))
                effects = sorted(type(x).__name__ for x in ended.players[1].active.persistent_effects)
                # 次の相手の番の終わりに消える。［クモのす］は「以後」（バトル場をはなれるまで）
                self.assertEqual(effects, ["PeriodRetreatLock"] if attacker is SPIDER else [])

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, index, side, _ in CASES:
            state = board(attacker)
            _, direct = attack(state, index, side)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], side=side, mode=mode):
                    self.assertEqual(full(attack(state, index, side, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_attack_lock_and_failure_coin_still_hc3_without_changing_the_state(self):
        # v0.214（docs/barrier-failure-coin-v0.214.md）: 成否のコインもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例はキョウのベトベターのベトベトハンド（PMCG6-007）
        # v0.215（docs/barrier-switch-coin-v0.215.md）: ベトベトハンドもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、コインが入れ替えだけを決めるブルーのほえる（neo1-061）
        # v0.216（docs/barrier-forced-switch-coin-v0.216.md）: ほえる（入れ替えだけのコイン）もバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、バリアーでない無効（わるいペルシアンのゆうわくを、ミュウの［ニュートラルシールド］に。tests.helpers.neutral_shield_hc3_board）
        # v0.217（docs/barrier-attack-lock-coin-v0.217.md）: こおりつかせる（ワザの禁止）もバリアーの相手に投げるようになったので、拒否の巻き戻しの例はニュートラルシールドだけ
        for state, command in (neutral_shield_hc3_board(0),):
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        lock, whole = {}, {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            name = type(effect).__name__
            for x in elements:
                if (isinstance(x, PR.OpponentPeriodLock) and x.lock in (E.LOCK_LEAVE, E.LOCK_RETREAT) and x.local_coin is not None and x.gate is None
                        and not x.while_source_active and not x.ends_on
                        and all(PR._whole_coin_barrier_element(y, "") and getattr(y, "gate", None) is None for y in elements if y is not x)):
                    lock[name] = lock.get(name, 0) + 1
                if isinstance(x, PR.Coin) and x.per_attached is None and not x.per_opponent_energy and x.per_own_typed is None and x.per_pokemon is None:
                    others = [y for y in elements if y is not x]
                    if all(PR._whole_coin_barrier_element(y, x.name) for y in others) and any(
                            isinstance(y, (PR.OpponentRetreatCostIncrease, PR.OpponentRetreatLock)) for y in others):
                        whole[name] = whole.get(name, 0) + 1
        self.assertEqual(lock, {"DamageThenPeriodLock": 3, "PeriodLockAttack": 1, "DamageThenPoisonThenLeaveLockOnHeads": 1})
        self.assertEqual(whole, {"DamageThenParalyzeOnHeadsElseRetreatCost": 1, "DamageThenSleepOnHeadsElseRetreatLock": 1})

    def test_registration_and_resolution_agree(self):
        for card, kind, elements in (("neo4-011", E.DamageThenPoisonThenLeaveLockOnHeads, (E.POISON, E._period_lock_element(E.LOCK_LEAVE))),
                                     ("neo4-037", E.DamageThenParalyzeOnHeadsElseRetreatCost, (E.PARALYSIS, E.RETREAT_COST_ELEMENT)),
                                     ("neo4-055", E.DamageThenSleepOnHeadsElseRetreatLock, (E.SLEEP, E.RETREAT_LOCK_ELEMENT))):
            effect = E.DEFAULT_EFFECTS.attack_entry(card, 1).effect
            self.assertIs(type(effect), kind)
            self.assertEqual(tuple(kind.opponent_effect_elements), elements)
            built = PR.BUILDERS[kind](effect)
            self.assertEqual({x.target for x in built if hasattr(x, "target")}, {PR.OPP})  # 使用者・控えへの要素はない

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, "neo4-011", "neo4-037", "neo4-055"):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
