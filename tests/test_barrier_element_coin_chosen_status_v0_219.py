"""v0.219: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、この要素のコインで特殊状態を選ぶ
ワザ（エリカのクサイハナの［ミラクルかふん］・バタフリーの［ミラクルりんぷん］・ポリゴン2の［デルタビーム］）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.41・v0.88〜
v0.218 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。選ぶ特殊状態は相手に与える効果の内容だけを決めるので、「おもて」でもバリアーが防ぎ、選ぶ決定を出さない（v0.218 の
``voided_before_choice``）。（docs/barrier-element-coin-chosen-status-v0.219.md。``_barrier_lock_coin_path``。カード文面に基づく実装解釈。当時の直接裁定は未確認）

- 守られていなければ今までどおり: 「おもて」なら選ぶ決定を 1 回出し、選んだ特殊状態にする。「うら」なら選ばない
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。3 つとも進化ポケモンのワザ）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, IllegalActionError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, G = "PMCG1-102", "PMCG1-101", "PMCG1-097"
MEWTWO, CHANSEY, DRAGONAIR, DRATINI, MEW = "PMCG1-050", "PMCG1-068", "neo4-093", "PMCG1-065", "PR1-005"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
# カード: (ワザの位置, 攻撃するポケモン, 選べる特殊状態)
ATTACKS = {
    "PMCG5-009": (1, {"card": "PMCG5-009", "energy": [G, G, G], "evolved_from": "PMCG5-002"}, E.CHOSEN_CONDITIONS),
    "neo2-009": (0, {"card": "neo2-009", "energy": [G, F], "evolved_from": ["neo2-001", "neo2-006"]}, E.MAGIC_DUST_CONDITIONS),
    "neo3-051": (0, {"card": "neo3-051", "energy": [F, F, F], "evolved_from": "PRN-023"}, E.DELTA_BEAM_CONDITIONS),
}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P], "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）
    "mamori": {"card": DRAGONAIR, "energy": [F, F, F], "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）
}


def protected_board(attacker, protection):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": DEFENDERS[protection], "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    st = apply_command(with_coin_results(st, H), UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def plain_board(attacker, defender):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    return apply_command(st, EndTurn(1))


def attack(state, index, side, pick=None, apply=apply_command, **kw):
    st = with_coin_results(state, side)
    new = apply(st, UseAttack(0, index), **kw)
    asked = []
    while new.decision is not None and new.decision.kind == "select_special_condition":
        asked.append((tuple(new.decision.options), sum(1 for e in new.log[len(st.log):] if e["kind"] == "coin_flip")))
        value = pick if pick in new.decision.options else new.decision.options[0]
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (value,)), **kw)
    return st, new, asked


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def declares(state, command):
    try:
        apply_command(state, command)
        return "accepted"
    except (EngineError, IllegalActionError) as ex:
        return ex.code


class ProtectedTest(unittest.TestCase):
    def test_barrier_and_mamori_flip_without_the_choice(self):
        for card, (index, attacker, _) in ATTACKS.items():
            for protection in DEFENDERS:
                for side in (H, T):
                    with self.subTest(card=card, protection=protection, side=side):
                        st, after, asked = attack(protected_board(attacker, protection), index, side)
                        attack_coins = [e for e in events(st, after, "coin_flip") if e.get("source") == "attack"]
                        self.assertEqual((len(attack_coins), asked), (1, []))
                        kinds = [e["kind"] for e in after.log[len(st.log):]]
                        self.assertLess(kinds.index("damage_prevented"), kinds.index("coin_flip"))  # ダメージ（バリアーが防ぐ）のあとにコイン
                        self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.CHOSEN_CONDITION_ELEMENT] if side is H else [])
                        self.assertEqual(events(st, after, "special_condition"), [])
                        mon = after.players[1].active
                        self.assertEqual((sorted(mon.conditions.names()), mon.damage, after.decision, after.current_player), ([], 20, None, 1))
                        self.assertEqual(declares(after, UseAttack(1, 0)), "accepted")  # 次の相手の番に進み、ワザを使える


class UnprotectedTest(unittest.TestCase):
    def test_the_chosen_condition_is_given(self):
        for card, (index, attacker, conditions) in ATTACKS.items():
            choices = tuple(sorted(E.CHOSEN_CONDITIONS.index(c) for c in conditions))
            for value in choices:
                with self.subTest(card=card, condition=E.CHOSEN_CONDITIONS[value]):
                    st, after, asked = attack(plain_board(attacker, {"card": CHANSEY, "energy": [F], "damage": 20}), index, H, pick=value)
                    self.assertEqual(asked, [(choices, 1)])  # ダメージとコインのあとに 1 回だけ選ぶ
                    self.assertEqual([e["condition"] for e in events(st, after, "special_condition")], [E.CHOSEN_CONDITIONS[value]])
                    if E.CHOSEN_CONDITIONS[value] != E.SLEEP:  # ねむりは番の終わりのコインで回復することがある（与えたことは上のログで確かめる）
                        self.assertIn(E.CHOSEN_CONDITIONS[value], after.players[1].active.conditions.names())
            st, after, asked = attack(plain_board(attacker, {"card": CHANSEY, "energy": [F], "damage": 20}), index, T)
            self.assertEqual((asked, events(st, after, "special_condition")), ([], []))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for card, (index, attacker, conditions) in ATTACKS.items():
            pick = E.CHOSEN_CONDITIONS.index(conditions[-1])
            boards = [protected_board(attacker, "barrier"), protected_board(attacker, "mamori"), plain_board(attacker, {"card": CHANSEY, "energy": [F], "damage": 20})]
            for state in boards:
                for side in (H, T):
                    _, direct, asked = attack(state, index, side, pick)
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(card=card, side=side, mode=mode):
                            _, done, done_asked = attack(state, index, side, pick, apply=apply_kernel, preflight=mode)
                            self.assertEqual((full(done), done_asked), (full(direct), asked))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        boards = [neutral_shield_hc3_board(0)] + [(plain_board(attacker, {"card": MEW, "energy": [P]}), UseAttack(0, index)) for index, attacker, _ in ATTACKS.values()]
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        """この要素のコインの特殊状態の選択で、バリアーの経路の形（ほかの要素が条件のないダメージと特殊状態だけ）なのは、この 3 登録だけ。"""
        found = []
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for element in elements:
                if isinstance(element, PR.ChosenStatus) and element.local_coin is not None and all(
                        PR._whole_coin_barrier_element(x, "") and getattr(x, "gate", None) is None for x in elements if x is not element):
                    found.append(key.card_id)
        self.assertEqual(sorted(found), sorted(ATTACKS))

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, DRAGONAIR, *ATTACKS):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
