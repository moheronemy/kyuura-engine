"""v0.217: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、コインでワザの禁止を決めるワザ（イノムーの［こおりつかせる］・［にらみつける］7 登録と、同じ形の
［しっぽをふる］6・［あんじをかける］・［かなしばり］・［こわいかお］）と、ワザ全体のコインで相手への処理だけを決める［ねばるみつ］・［やみのこえ］・［エナジーサイクル］・［プレゼント］を
使うとき、宣言を受け付けて通常どおりコインを投げる（v0.31〜v0.216 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。バリアーがダメージと禁止・効果を防ぐので、選ぶ決定も出さない。
（docs/barrier-attack-lock-coin-v0.217.md。``_barrier_lock_coin_path``・``Coin.barrier_whole_coin_path``。カード文面に基づく処理。当時の直接裁定は未確認）

- ［バリアー］なしでは今までどおり: 「おもて」なら次の相手の番、受けたポケモンはワザを使えない（［こおりつかせる］は、バトル場をはなれるまで）。［かなしばり］は選んだワザだけ
- 範囲の外（HC3 のまま）: 選ぶ決定が、効果を受けるかを評価する前に出る［ペイント］（色）・［ミラクルリーフ］（特殊状態。コインの数も相手のエネルギーの数）。
  v0.218（docs/barrier-chosen-effect-coin-v0.218.md）から、この 2 つもバリアーの相手に投げる（選ぶ決定を出さない。tests/test_barrier_chosen_effect_coin_v0_218.py）
"""
from __future__ import annotations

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
F, P, G, W, C = "PMCG1-102", "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-102"
MEWTWO, MAGIKARP, CHANSEY = "PMCG1-050", "PMCG1-031", "PMCG1-068"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
# カード: (ワザの位置, 攻撃するポケモン, 「おもて」で与える持続する効果の型)
LOCKS = {
    "PF1-004": (0, {"card": "PF1-004", "energy": [C]}, "CannotAttackWhileSourceActive"),
    "PMCG2-030": (0, {"card": "PMCG2-030", "energy": [C]}, "CannotAttack"),
    "PRN-008": (0, {"card": "PRN-008", "energy": [C]}, "CannotAttackWhileSourceActive"),
    "PRN-011": (0, {"card": "PRN-011", "energy": [C]}, "CannotAttackWhileSourceActive"),
    "PRN-025": (0, {"card": "PRN-025", "energy": [C], "evolved_from": "PMCG2-017"}, "CannotAttackWhileSourceActive"),
    "neo1-024": (0, {"card": "neo1-024", "energy": [C]}, "CannotAttackWhileSourceActive"),
    "neo4-073": (0, {"card": "neo4-073", "energy": [C]}, "PeriodAttackLock"),
    "neo1-032": (0, {"card": "neo1-032", "energy": [W, W], "evolved_from": "neo1-027"}, "PeriodAttackLock"),
    "ES1-006": (0, {"card": "ES1-006", "energy": [C]}, "CannotAttack"),
    "ES1-025": (1, {"card": "ES1-025", "energy": [C]}, "CannotAttack"),
    "PMCG2-037": (0, {"card": "PMCG2-037", "energy": [C]}, "CannotAttack"),
    "QSG-004": (0, {"card": "QSG-004", "energy": [C]}, "CannotAttack"),
    "QSG-039": (1, {"card": "QSG-039", "energy": [C]}, "CannotAttack"),
    "PRN-003": (0, {"card": "PRN-003", "energy": [C]}, "CannotAttackWhileSourceActive"),
    "PMCG6-045": (0, {"card": "PMCG6-045", "energy": [P]}, "CannotAttack"),
    "ES3-004": (0, {"card": "ES3-004", "energy": [C]}, "CannotUseAttack"),
    "neo1-004": (0, {"card": "neo1-004", "energy": [C]}, "CannotAttack"),
}
WHOLE = {
    "neo1-008": (1, {"card": "neo1-008", "energy": [G, G, C], "evolved_from": "neo1-001"}, (H,), (T,)),
    "PMCG6-054": (1, {"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, (H, H), (H, T)),
    "neo2-024": (0, {"card": "neo2-024", "energy": [P], "evolved_from": "neo2-022"}, (H,), (T,)),
    "neo3-050": (0, {"card": "neo3-050", "energy": [C, C]}, (H, H, H), (T, T, T)),
}


def barrier_board(attacker):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20}, "bench": [{"card": RATTATA, "energy": [F]}]}], current_player=1, turn_number=6)
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def plain_board(attacker, defender):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    return apply_command(st, EndTurn(1))


def attack(state, index, *sides, apply=apply_command, **kw):
    st = with_coin_results(state, *sides)
    new = apply(st, UseAttack(0, index), **kw)
    while new.decision is not None and new.decision.kind in ("select_opponent_attack", "move_opponent_energy", "select_pokemon"):
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)), **kw)
    return st, new


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


def effects_on(state):
    return [type(x).__name__ for x in state.players[1].active.persistent_effects]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def declares(state, command):
    try:
        apply_command(state, command)
        return "accepted"
    except (EngineError, IllegalActionError) as ex:
        return ex.code


def next_opponent_turn(state):
    state = apply_command(state, EndTurn(1))
    return apply_command(state, EndTurn(0))


class BarrierAttackLockTest(unittest.TestCase):
    def test_barrier_prevents_the_lock_on_both_sides(self):
        for card, (index, attacker, _) in LOCKS.items():
            for side in (H, T):
                with self.subTest(card=card, side=side):
                    st, after = attack(barrier_board(attacker), index, side)
                    ks = kinds(st, after)
                    self.assertEqual(ks.count("coin_flip"), 1)
                    self.assertEqual(ks.count("effect_prevented"), (2 if card == "neo1-004" else 1) if side is H else 0)
                    self.assertNotIn("persistent_effect_added", ks)
                    self.assertEqual("damage_prevented" in ks, card == "neo1-032")  # こおりつかせる: ダメージ（バリアーが防ぐ）のあとにコイン
                    if card == "neo1-032":
                        self.assertLess(ks.index("damage_prevented"), ks.index("coin_flip"))
                    self.assertEqual((effects_on(after), after.players[1].active.damage, after.decision, after.current_player), ([], 20, None, 1))
                    self.assertEqual(declares(after, UseAttack(1, 0)), "accepted")  # 次の相手の番、ワザを使える

    def test_whole_coin_attacks_are_prevented_on_every_outcome(self):
        for card, (index, attacker, effect_sides, other_sides) in WHOLE.items():
            for sides in (effect_sides, other_sides):
                with self.subTest(card=card, sides=sides):
                    st, after = attack(barrier_board(attacker), index, *sides)
                    ks = kinds(st, after)
                    self.assertEqual(ks.count("coin_flip"), len(sides))
                    for kind in ("damage", "persistent_effect_added", "return_in_play_to_deck", "move_opponent_energy"):
                        self.assertNotIn(kind, ks)
                    self.assertEqual((effects_on(after), after.players[1].active.damage, after.decision, after.current_player), ([], 20, None, 1))

    def test_without_barrier_the_lock_works_for_the_next_turn(self):
        for card, (index, attacker, effect) in LOCKS.items():
            defender = {"card": MAGIKARP, "energy": [W]} if card == "ES3-004" else {"card": RATTATA, "energy": [F]}
            with self.subTest(card=card):
                _, locked = attack(plain_board(attacker, defender), index, H)
                self.assertIn(effect, effects_on(locked))
                self.assertNotEqual(declares(locked, UseAttack(1, 0)), "accepted")
                if card == "ES3-004":
                    self.assertEqual(declares(locked, UseAttack(1, 1)), "accepted")  # 選ばなかったワザは使える
                bench = locked.players[1].bench[0].card
                if card != "neo1-004":  # こわいかおは「にげる」こともできない
                    moved = apply_command(locked, Retreat(1, tuple(locked.players[1].active.energy)[:1 if card == "ES3-004" else 0], bench))
                    self.assertEqual(declares(moved, UseAttack(1, 0)), "accepted")  # 受けていないポケモンは使える
                else:
                    self.assertNotEqual(declares(locked, Retreat(1, (), bench)), "accepted")
                later = next_opponent_turn(locked)
                self.assertEqual(declares(later, UseAttack(1, 0)), "accepted" if card != "neo1-032" else "ATTACK_PREVENTED")
                _, tails = attack(plain_board(attacker, defender), index, T)
                self.assertEqual(declares(tails, UseAttack(1, 0)), "accepted")

    def test_freeze_ends_when_the_pokemon_leaves(self):
        """こおりつかせる: 「以後」（期限なし）。バトル場をはなれると消え、もどったあとはワザを使える。"""
        index, attacker, _ = LOCKS["neo1-032"]
        _, locked = attack(plain_board(attacker, {"card": RATTATA, "energy": [F]}), index, H)
        frozen = locked.players[1].active.pokemon_id
        moved = apply_command(locked, Retreat(1, (), locked.players[1].bench[0].card))
        moved = apply_command(moved, UseAttack(1, 0))
        moved = apply_command(moved, EndTurn(0))
        back = apply_command(moved, Retreat(1, (), moved.players[1].bench[0].card))
        self.assertEqual((back.players[1].active.pokemon_id, effects_on(back)), (frozen, []))
        self.assertEqual(declares(back, UseAttack(1, 0)), "accepted")

    def test_whole_coin_without_barrier(self):
        chansey = {"card": CHANSEY, "energy": [F], "damage": 20}
        st, after = attack(plain_board(WHOLE["neo1-008"][1], chansey), 1, H)
        self.assertEqual((after.players[1].active.damage, effects_on(after)), (50, ["PeriodLeaveLock"]))
        st, after = attack(plain_board(WHOLE["PMCG6-054"][1], chansey), 1, H, H)
        self.assertIn("return_in_play_to_deck", kinds(st, after))
        st, after = attack(plain_board(WHOLE["neo2-024"][1], chansey), 0, H)
        self.assertEqual(([len(p.energy) for p in after.players[1].bench], len(after.players[1].active.energy)), ([2], 0))
        for sides, damage in (((H, H, H), 80), ((H, H, T), 0), ((H, T, T), 60), ((T, T, T), 0)):
            st, after = attack(plain_board(WHOLE["neo3-050"][1], chansey), 0, *sides)
            self.assertEqual(after.players[1].active.damage, damage)

    def test_every_preflight_mode_matches_the_direct_command(self):
        cases = [(attacker, index, (side,)) for index, attacker, _ in LOCKS.values() for side in (H, T)]
        cases += [(attacker, index, sides) for index, attacker, a, b in WHOLE.values() for sides in (a, b)]
        for attacker, index, sides in cases:
            for state in (barrier_board(attacker), plain_board(attacker, {"card": CHANSEY, "energy": [F], "damage": 20})):
                _, direct = attack(state, index, *sides)
                for mode in PREFLIGHT_MODES:
                    with self.subTest(card=attacker["card"], sides=sides, mode=mode):
                        self.assertEqual(full(attack(state, index, *sides, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_other_void_and_choice_first_coins_still_hc3_without_changing_the_state(self):
        # v0.218（docs/barrier-chosen-effect-coin-v0.218.md）: ［ペイント］・［ミラクルリーフ］もバリアーの相手に投げるようになったので、拒否の例はニュートラルシールドだけ
        boards = [neutral_shield_hc3_board(0)]
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H, H, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        locks, whole = {}, {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            name = type(effect).__name__
            for lock in elements:
                is_lock = isinstance(lock, (PR.OpponentCannotAttack, PR.OpponentAttackLock, PR.OpponentAttackLockWhileSourceActive)) or (
                    isinstance(lock, PR.OpponentPeriodLock) and lock.lock == E.LOCK_ATTACK)
                if is_lock and getattr(lock, "local_coin", None) is not None and getattr(lock, "gate", None) is None and all(
                        PR._whole_coin_barrier_element(x, "") and getattr(x, "gate", None) is None for x in elements if x is not lock):
                    locks[name] = locks.get(name, 0) + 1
            coins = [x for x in elements if isinstance(x, PR.Coin)]
            if coins and coins[0].per_opponent_energy is False and coins[0].per_attached is None and coins[0].per_own_typed is None and coins[0].per_pokemon is None:
                others = [x for x in elements if x is not coins[0]]
                if all(PR._whole_coin_barrier_element(x, coins[0].name) or PR._whole_coin_barrier_move(x, coins[0].name) for x in others) and any(
                        isinstance(x, (PR.OpponentCannotAttack, PR.OpponentPeriodLock, PR.ReturnOpponentToDeck, PR.MoveOpponentEnergyToBench, PR.HealCounters))
                        for x in others):
                    whole[name] = whole.get(name, 0) + 1
        self.assertEqual(locks, {"AttackLockWhileSourceActiveOnHeads": 6, "CannotAttackOnHeads": 7, "PeriodLockAttack": 1, "DamageThenPeriodLock": 1,
                                 "LockOpponentAttackOnHeads": 1})
        self.assertEqual(whole, {"CoinAttackAndRetreatLock": 1, "CoinBonusDamageThenLeaveLock": 1, "DamageThenCoinsReturnOpponentToDeck": 1,
                                 "CoinMoveOpponentEnergyCardToBenchOrFail": 1, "ThreeCoinDamageOrOpponentHeal": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        cards = [MEWTWO, *LOCKS, *WHOLE]
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in cards:
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
