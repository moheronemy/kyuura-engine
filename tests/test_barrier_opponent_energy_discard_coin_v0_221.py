"""v0.221: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、ダメージのあとのこの要素のコインで
相手についているエネルギーカードを 1 枚トラッシュする 8 つのワザ（``DamageThenDiscardOpponentEnergy(on_heads=True)``。［ようかい］・［サイコブラスト］・［はかいでんぱ］2 版・
［はかいビーム］2 版・［はかいのうず］・［はかいのいちげき］）を使うとき、宣言を受け付けて通常どおりダメージのあとにコインを投げる（v0.31・v0.33・v0.88〜v0.220 は HC3
``UNRESOLVED_PREVENTED_EFFECT_COIN``）。「おもて」でも、トラッシュは受けたポケモンへの効果なのでバリアーが防ぎ、トラッシュするカードを選ぶ決定を出さない（エネルギーは残る。
``DiscardOpponentEnergy.barrier_coin_path``。v0.217 の ``_barrier_lock_coin_path`` と同じ条件）。（docs/barrier-opponent-energy-discard-coin-v0.221.md。カード文面に基づく実装解釈。
当時の直接裁定は未確認）

- 守られていなければ今までどおり: 「おもて」なら、ワザを使ったプレイヤーが相手の対戦ポケモンについているエネルギーカード（基本・特殊。1 枚は 1 枚）を 1 枚選び、そのカードだけを
  トラッシュする。「うら」ならトラッシュしない。エネルギーカードがついていない・ダメージで HP 以上になったならコインを投げない
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザだけを防ぐ）。控え全員の［スーパーデストロイ］と、選んだ個体の要素
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import DISCARD_OPPONENT_ENERGY
from kyuura_engine import effects as E
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, G, W, L, DCE = "PMCG1-102", "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-100", "PMCG1-096"
MEWTWO, ZAPDOS, DRAGONAIR, DRATINI, MEW = "PMCG1-050", "PMCG1-042", "neo4-093", "PMCG1-065", "PR1-005"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
# カード: (ワザの位置, 攻撃するポケモン, ダメージ)
ATTACKS = {
    "ES3-006": (1, {"card": "ES3-006", "energy": [G, G], "evolved_from": "ES3-005"}, 20),
    "ES3-026": (1, {"card": "ES3-026", "energy": [P, P, F]}, 30),
    "GD3-004": (0, {"card": "GD3-004", "energy": [L]}, 10),
    "NIP2X-003": (1, {"card": "NIP2X-003", "energy": [P]}, 10),
    "PMCG5-029": (0, {"card": "PMCG5-029", "energy": [W, F], "evolved_from": "PMCG5-022"}, 20),
    "PMCG5-039": (0, {"card": "PMCG5-039", "energy": [L]}, 10),
    "PMCG6-006": (1, {"card": "PMCG6-006", "energy": [P, F]}, 20),
    "neo4-039": (0, {"card": "neo4-039", "energy": [W, W, W], "evolved_from": ["neo1-024", "neo4-036"]}, 50),
}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）
    "mamori": {"card": DRAGONAIR, "energy": [F, F, DCE], "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）
}


def players(attacker, defender):
    return [{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 5},
            {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}], "deck": [RATTATA] * 5}]


def protected_board(attacker, protection):
    st = build_test_state(players(attacker, DEFENDERS[protection]), current_player=1, turn_number=6)
    st = apply_command(with_coin_results(st, H), UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def plain_board(attacker, defender=None):
    defender = defender or {"card": ZAPDOS, "energy": [F, DCE], "damage": 20}  # サンダー: 弱点なし・抵抗力は闘だけ
    return apply_command(build_test_state(players(attacker, defender), current_player=1, turn_number=6), EndTurn(1))


def attack(state, index, side, pick=None, apply=apply_command, **kw):
    """ワザを使い、トラッシュするカードを選ぶ決定には ``pick``（カード id）のカードで答える。(前の状態, あとの状態, 決定の [(選べたカード id, それまでのコインの数)])"""
    st = with_coin_results(state, side)
    new = apply(st, UseAttack(0, index), **kw)
    asked = []
    while new.decision is not None and new.decision.kind == DISCARD_OPPONENT_ENERGY:
        asked.append((sorted(new.cards[o].card_id for o in new.decision.options), sum(1 for e in new.log[len(st.log):] if e["kind"] == "coin_flip")))
        value = next(o for o in new.decision.options if pick is None or new.cards[o].card_id == pick)
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (value,)), **kw)
    return st, new, asked


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class ProtectedTest(unittest.TestCase):
    def test_barrier_and_mamori_flip_without_the_choice(self):
        for card, (index, attacker, _) in ATTACKS.items():
            for protection in DEFENDERS:
                for side in (H, T):
                    with self.subTest(card=card, protection=protection, side=side):
                        board = protected_board(attacker, protection)
                        energy = list(board.players[1].active.energy)
                        st, after, asked = attack(board, index, side)
                        attack_coins = [e for e in events(st, after, "coin_flip") if e.get("source") == "attack"]
                        self.assertEqual((len(attack_coins), asked), (1, []))
                        kinds = [e["kind"] for e in after.log[len(st.log):]]
                        self.assertLess(kinds.index("damage_prevented"), kinds.index("coin_flip"))  # ダメージ（バリアーが防ぐ）のあとにコイン
                        self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.ENERGY_DISCARD_ELEMENT] if side is H else [])
                        self.assertEqual(events(st, after, "discard_attached_energy"), [])
                        mon = after.players[1].active
                        self.assertEqual((list(mon.energy), mon.damage, after.decision, after.current_player), (energy, 20, None, 1))  # エネルギーは残り、番が進む


class UnprotectedTest(unittest.TestCase):
    def test_heads_discards_only_the_chosen_card(self):
        for card, (index, attacker, damage) in ATTACKS.items():
            for pick in (F, DCE):
                with self.subTest(card=card, pick=pick):
                    st, after, asked = attack(plain_board(attacker), index, H, pick)
                    self.assertEqual(asked, [(sorted([F, DCE]), 1)])  # ダメージとコインのあとに 1 回だけ選ぶ（選ぶのはワザを使ったプレイヤー）
                    [discard] = events(st, after, "discard_attached_energy")
                    self.assertEqual(after.cards[discard["energy"]].card_id, pick)  # 無色2個エネルギーも 1 枚
                    mon = after.players[1].active
                    self.assertEqual(([after.cards[u].card_id for u in mon.energy], mon.damage), ([DCE if pick == F else F], 20 + damage))
                    self.assertIn(discard["energy"], after.players[1].discard)

    def test_tails_no_energy_and_knock_out(self):
        for card, (index, attacker, damage) in ATTACKS.items():
            with self.subTest(card=card):
                st, after, asked = attack(plain_board(attacker), index, T)
                self.assertEqual((asked, events(st, after, "discard_attached_energy"), len(events(st, after, "coin_flip"))), ([], [], 1))
                # エネルギーカードがついていなければ、コインを投げない（処理の対象がない）
                st, after, asked = attack(plain_board(attacker, {"card": ZAPDOS, "damage": 20}), index, H)
                self.assertEqual((asked, events(st, after, "coin_flip")), ([], []))
                # ダメージで HP 以上になれば、コインを投げない
                st, after, asked = attack(plain_board(attacker, {"card": ZAPDOS, "energy": [F, DCE], "damage": 90 - damage}), index, H)
                self.assertEqual((asked, events(st, after, "coin_flip"), len(events(st, after, "knock_out"))), ([], [], 1))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for card, (index, attacker, _) in ATTACKS.items():
            for state in (protected_board(attacker, "barrier"), protected_board(attacker, "mamori"), plain_board(attacker)):
                for side in (H, T):
                    _, direct, asked = attack(state, index, side, DCE)
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(card=card, side=side, mode=mode):
                            _, done, done_asked = attack(state, index, side, DCE, apply=apply_kernel, preflight=mode)
                            self.assertEqual((full(done), done_asked), (full(direct), asked))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        boards = [neutral_shield_hc3_board(0)] + [(plain_board(ATTACKS[card][1], {"card": MEW, "energy": [P, DCE]}), UseAttack(0, ATTACKS[card][0]))
                                                  for card in ("ES3-006", "PMCG5-029", "neo4-039")]  # 進化ポケモンのワザ
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        """相手の対戦ポケモンだけのエネルギーカードのトラッシュをこの要素のコインで決め、バリアーの経路の形（ほかの要素が条件のないダメージと特殊状態だけ）なのは、この 8 登録だけ。"""
        found = []
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for element in elements:
                if (type(element) is PR.DiscardOpponentEnergy and element.local_coin is not None and not element.each_bench and element.chosen is None
                        and all(PR._whole_coin_barrier_element(x, "") and getattr(x, "gate", None) is None for x in elements if x is not element)):
                    found.append(key.card_id)
        self.assertEqual(sorted(found), sorted(ATTACKS))

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, DRAGONAIR, *ATTACKS):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
