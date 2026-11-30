"""v0.220: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、この要素のコインで次の相手の番の
「にげる」を禁止するワザ（イワークの［いわふうじ］・ウツボットの［ようかいえき］・ナツメのルージュラの［だきつく］。``OpponentRetreatLock``）と、エネルギーカードをつけることを禁止する
ワザ（カスミのメノクラゲの［クリスタルビーム］。``OpponentAttachLock``）を使うとき、宣言を受け付けて通常どおりダメージのあとにコインを投げる（v0.41・v0.59・v0.88〜v0.219 は HC3
``UNRESOLVED_PREVENTED_EFFECT_COIN``）。「おもて」でも、禁止は「このワザを受けた相手」への効果なのでバリアーが防ぐ（``_barrier_lock_coin_path``。v0.217 のワザの禁止のコインと同じ条件）。
（docs/barrier-element-coin-move-lock-v0.220.md。カード文面に基づく実装解釈。当時の直接裁定は未確認）

- 守られていなければ今までどおり: 「おもて」なら、次の相手の番、受けたポケモンは「にげる」ことができない（エネルギーカードをつけることができない）。ほかの行動・ほかのポケモンは
  制限しない。ポケモンいれかえでベンチにもどると消え、次の相手の番が終わると消える。「うら」なら与えない。ダメージで HP 以上なら投げない
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザだけを防ぐので、当てはまるのはウツボット）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import (AttachEnergy, EndTurn, EngineError, IllegalActionError, PlayTrainer, ResolveDecision, Retreat, UseAttack, apply_command,
                           state_to_dict)
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.state import CannotAttachEnergy, CannotRetreat
from tests.helpers import RATTATA, SWITCH, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, G, W = "PMCG1-102", "PMCG1-101", "PMCG1-097", "PMCG1-099"
MEWTWO, CHANSEY, DRAGONAIR, DRATINI, MEW = "PMCG1-050", "PMCG1-068", "neo4-093", "PMCG1-065", "PR1-005"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
RETREAT, ATTACH = "retreat", "attach"
# カード: (ワザの位置, 攻撃するポケモン, 禁止の種類)
ATTACKS = {
    "ES2-024": (1, {"card": "ES2-024", "energy": [F, F]}, RETREAT),
    "QSG-037": (1, {"card": "QSG-037", "energy": [F, F]}, RETREAT),
    "PMCG2-016": (1, {"card": "PMCG2-016", "energy": [G, G], "evolved_from": ["PMCG2-005", "PMCG2-011"]}, RETREAT),
    "PMCG6-052": (1, {"card": "PMCG6-052", "energy": [P, F]}, RETREAT),
    "PMCG5-030": (0, {"card": "PMCG5-030", "energy": [W, F]}, ATTACH),
    "PR1-048": (0, {"card": "PR1-048", "energy": [W, F]}, ATTACH),
}
LOCK = {RETREAT: (CannotRetreat, E.RETREAT_LOCK_ELEMENT, "RETREAT_PREVENTED"), ATTACH: (CannotAttachEnergy, E.ATTACH_LOCK_ELEMENT, "ENERGY_ATTACH_PREVENTED")}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P] * 6, "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）
    "mamori": {"card": DRAGONAIR, "energy": [F] * 5, "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）
}
NONE = {"card": CHANSEY, "energy": [F] * 3, "damage": 20}


def players(attacker, defender):
    return [{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 5},
            {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}], "hand": [F, F, SWITCH], "deck": [RATTATA] * 5}]


def protected_board(attacker, protection):
    st = build_test_state(players(attacker, DEFENDERS[protection]), current_player=1, turn_number=6)
    st = apply_command(with_coin_results(st, H), UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def plain_board(attacker, defender=NONE):
    return apply_command(build_test_state(players(attacker, defender), current_player=1, turn_number=6), EndTurn(1))


def attack(state, index, side, apply=apply_command, **kw):
    st = with_coin_results(state, side)
    return st, apply(st, UseAttack(0, index), **kw)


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


def hand(state, card_id):
    return next(u for u in state.players[1].hand if state.cards[u].card_id == card_id)


def retreat(state):
    me = state.players[1]
    return Retreat(1, tuple(me.active.energy[:E.retreat_cost(state, 1).printed]), me.bench[0].card)


def locked_action(state, lock):
    return retreat(state) if lock == RETREAT else AttachEnergy(1, hand(state, F), state.players[1].active.card)


class ProtectedTest(unittest.TestCase):
    def test_barrier_and_mamori_flip_and_prevent_the_lock(self):
        for card, (index, attacker, lock) in ATTACKS.items():
            kind, element, _ = LOCK[lock]
            for protection in DEFENDERS:
                for side in (H, T):
                    with self.subTest(card=card, protection=protection, side=side):
                        st, after = attack(protected_board(attacker, protection), index, side)
                        attack_coins = [e for e in events(st, after, "coin_flip") if e.get("source") == "attack"]
                        self.assertEqual(len(attack_coins), 1)
                        kinds = [e["kind"] for e in after.log[len(st.log):]]
                        self.assertLess(kinds.index("damage_prevented"), kinds.index("coin_flip"))  # ダメージ（バリアーが防ぐ）のあとにコイン
                        self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [element] if side is H else [])
                        self.assertEqual(events(st, after, "persistent_effect_added"), [])
                        mon = after.players[1].active
                        self.assertFalse(any(isinstance(x, kind) for x in mon.persistent_effects))
                        self.assertEqual((mon.damage, after.decision, after.current_player), (20, None, 1))
                        self.assertEqual(declares(after, locked_action(after, lock)), "accepted")  # 次の相手の番に「にげる」・つけることができる


class UnprotectedTest(unittest.TestCase):
    def test_heads_locks_until_switched_out_or_the_turn_ends(self):
        for card, (index, attacker, lock) in ATTACKS.items():
            kind, _, code = LOCK[lock]
            with self.subTest(card=card):
                st, after = attack(plain_board(attacker), index, H)
                kinds = [e["kind"] for e in after.log[len(st.log):]]
                self.assertLess(kinds.index("damage"), kinds.index("coin_flip"))
                self.assertTrue(any(isinstance(x, kind) for x in after.players[1].active.persistent_effects))
                self.assertEqual(declares(after, locked_action(after, lock)), code)
                # 対象外の行動・ほかのポケモン
                other = AttachEnergy(1, hand(after, F), after.players[1].active.card) if lock == RETREAT else retreat(after)
                self.assertEqual(declares(after, other), "accepted")
                self.assertEqual(declares(after, AttachEnergy(1, hand(after, F), after.players[1].bench[0].card)), "accepted")
                self.assertEqual(declares(after, UseAttack(1, 0)), "accepted")
                # ポケモンいれかえでベンチにもどると消える
                old = after.players[1].active
                sw = apply_command(after, PlayTrainer(1, hand(after, SWITCH)))
                while sw.decision is not None and sw.decision.player == 1:
                    sw = apply_command(sw, ResolveDecision(1, sw.decision.id, (sw.decision.options[0],)))
                benched = next(p for p in sw.players[1].bench if p.pokemon_id == old.pokemon_id)
                self.assertEqual(benched.persistent_effects, ())
                if lock == ATTACH:
                    self.assertEqual(declares(sw, AttachEnergy(1, hand(sw, F), benched.card)), "accepted")
                # 次の相手の番が終わると消える
                later = apply_command(apply_command(after, EndTurn(1)), EndTurn(0))
                self.assertEqual((later.turn_number, later.current_player), (10, 1))
                self.assertFalse(any(isinstance(x, kind) for x in later.players[1].active.persistent_effects))
                self.assertEqual(declares(later, locked_action(later, lock)), "accepted")

    def test_tails_and_knock_out(self):
        for card, (index, attacker, lock) in ATTACKS.items():
            with self.subTest(card=card):
                st, after = attack(plain_board(attacker), index, T)
                self.assertEqual(events(st, after, "persistent_effect_added"), [])
                self.assertEqual(declares(after, locked_action(after, lock)), "accepted")
        # ダメージで HP 以上ならコインを投げない（ナツメのルージュラの［だきつく］は、超の弱点のミュウを 40 できぜつさせる）
        index, attacker, _ = ATTACKS["PMCG6-052"]
        st, after = attack(plain_board(attacker, {"card": MEW, "energy": [P]}), index, H)
        self.assertEqual((events(st, after, "coin_flip"), len(events(st, after, "knock_out"))), ([], 1))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for card, (index, attacker, _) in ATTACKS.items():
            for state in (protected_board(attacker, "barrier"), protected_board(attacker, "mamori"), plain_board(attacker)):
                for side in (H, T):
                    _, direct = attack(state, index, side)
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(card=card, side=side, mode=mode):
                            _, done = attack(state, index, side, apply=apply_kernel, preflight=mode)
                            self.assertEqual(full(done), full(direct))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        index, attacker, _ = ATTACKS["PMCG2-016"]
        for state, command in (neutral_shield_hc3_board(0), (plain_board(attacker, {"card": MEW, "energy": [P]}), UseAttack(0, index))):
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        """この要素のコインの「にげる」・つける禁止で、バリアーの経路の形（ほかの要素が条件のないダメージと特殊状態だけ）なのは、この 6 登録だけ。"""
        found = []
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for element in elements:
                if type(element) in (PR.OpponentRetreatLock, PR.OpponentAttachLock) and element.local_coin is not None and element.gate is None and all(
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
