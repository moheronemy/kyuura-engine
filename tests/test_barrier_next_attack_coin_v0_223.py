"""v0.223: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、ダメージのあと、この要素のコインの
「おもて」で「以後、このワザを受けた相手はワザを使うときにコインを投げ、「うら」ならワザは失敗する」効果（期限のない ``AttackCoinCheck``）を与える 2 つのワザ（カスミのタッツー
PMCG5-024 の［スミをかける］・オクタン neo3-019 の［オクタンほう］）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.45・v0.93〜v0.222 は HC3
``UNRESOLVED_PREVENTED_EFFECT_COIN``）。「おもて」でも、効果は受けたポケモンへの効果なのでバリアーが防ぎ（ログ ``effect_prevented`` の ``attack_check``）、効果はつかない。つかないので、
相手が次にワザを使うときのコイン（``source`` ``attack_check``）もない（``OpponentAttackCheck`` に v0.217 の ``_barrier_lock_coin_path``）。（docs/barrier-next-attack-coin-v0.223.md。
カード文面に基づく実装解釈。当時の直接裁定は未確認）

- すでに受けている効果は変えない: 相手が次にワザを使うときのコインは、すでに受けている効果の 1 枚だけ（2 つ目の効果はつかないので AC13 にならない）
- 守られていなければ今までどおり: ワザを使うたびに（次の番だけでなく以後も）コインを投げ、「うら」ならワザは失敗（ログ ``attack_failed``）。「おもて」なら通常どおり。
  ベンチにもどる（ポケモンいれかえ）・進化で消える。ダメージで HP 以上ならコインを投げない
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザだけを防ぐので、オクタン）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.commands import EvolvePokemon, PlayTrainer
from kyuura_engine import effects as E
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, W, G, DCE = "PMCG1-102", "PMCG1-101", "PMCG1-099", "PMCG1-097", "PMCG1-096"
MEWTWO, DRAGONAIR, DRATINI, MEW, NIDORAN_F, NIDORINA, SWITCH = "PMCG1-050", "neo4-093", "PMCG1-065", "PR1-005", "PMCG2-001", "PMCG2-008", "PMCG1-073"
HORSEA, OCTILLERY, REMORAID = "PMCG5-024", "neo3-019", "neo3-016"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
CHECK = "attack_coin_check"
# 種類: (ワザの位置, 攻撃するポケモン, ダメージ)
ATTACKS = {
    "smoke": (0, {"card": HORSEA, "energy": [W, W]}, 20),
    "octa": (1, {"card": OCTILLERY, "energy": [W, W, W], "evolved_from": REMORAID}, 40),
}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）。HP 60
    "mamori": {"card": DRAGONAIR, "energy": [F, F, DCE], "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）。HP 80
}


def players(attacker, defender):
    return [{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
            {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}], "hand": [NIDORINA, SWITCH], "deck": [RATTATA] * 6}]


def answer(state, player=None):
    while state.decision is not None and (player is None or state.decision.player == player):
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, (state.decision.options[0],)))
    return state


def protected_board(attacker, protection, *coins, prior=None):
    """番 7 の前（プレイヤー 1 が番 6 に守った）。``prior``: 番 5 にプレイヤー 0 がこのワザの位置で効果を与えた（「おもて」。守られていない）。"""
    st = build_test_state(players(attacker, DEFENDERS[protection]), current_player=1, turn_number=4 if prior is not None else 6)
    pre = (H, H) if prior is not None else ()  # 番 5 のワザのコイン・番 6 の手順 4 のコイン
    st = with_coin_results(st, *pre, *((H,) if protection == "mamori" else ()), *coins)
    if prior is not None:
        st = apply_command(apply_command(st, EndTurn(1)), UseAttack(0, prior))
    return answer(apply_command(st, UseAttack(1, 1)), 1)


def plain_board(attacker, defender=None, *coins):
    defender = defender or {"card": MEWTWO, "energy": [P, P, P, DCE]}  # 守られていないミュウツー（HP 60。［サイコキネシス］にコインはない）
    return apply_command(with_coin_results(build_test_state(players(attacker, defender), current_player=1, turn_number=6), *coins), EndTurn(1))


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def sources(before, after):
    return [(e.get("source"), e.get("result")) for e in events(before, after, "coin_flip")]


def checks(state):
    return [e for e in state.players[1].active.persistent_effects if e.kind == CHECK]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class ProtectedTest(unittest.TestCase):
    def test_barrier_and_mamori_flip_and_prevent_the_effect(self):
        for kind, (index, attacker, _) in ATTACKS.items():
            for protection in DEFENDERS:
                for side in (H, T):
                    with self.subTest(kind=kind, protection=protection, side=side):
                        st = protected_board(attacker, protection, side, T, T)
                        after = apply_command(st, UseAttack(0, index))
                        self.assertEqual(sources(st, after), [("attack", side.value)])  # 効果を与えるコイン 1 枚だけ
                        seen = [e["kind"] for e in after.log[len(st.log):]]
                        self.assertLess(seen.index("damage_prevented"), seen.index("coin_flip"))  # ダメージ（バリアーが防ぐ）のあとにコイン
                        self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.ATTACK_CHECK_ELEMENT] if side is H else [])
                        self.assertEqual((events(st, after, "persistent_effect_added"), checks(after)), ([], []))
                        self.assertEqual((after.players[1].active.damage, after.decision, after.current_player), (20, None, 1))  # 番が進む
                        # 相手が次にワザを使うとき、この効果のコインはない（ワザは通常どおり）
                        nxt = apply_command(after, UseAttack(1, 0))
                        self.assertEqual((events(after, nxt, "attack_check"), events(after, nxt, "attack_failed")), ([], []))
                        self.assertEqual(nxt.current_player, 0)

    def test_existing_effect_keeps_one_check(self):
        """すでに受けている効果は残り、次のワザのコインはその 1 枚だけ（2 つ目はつかないので AC13 にならない）。"""
        for kind, (index, attacker, _) in ATTACKS.items():
            for check_side in (H, T):
                with self.subTest(kind=kind, check_side=check_side):
                    st = protected_board(attacker, "mamori", H, check_side, prior=index)
                    self.assertEqual(len(checks(st)), 1)
                    after = apply_command(st, UseAttack(0, index))
                    self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.ATTACK_CHECK_ELEMENT])
                    self.assertEqual(len(checks(after)), 1)
                    nxt = apply_command(after, UseAttack(1, 0))
                    self.assertEqual(sources(after, nxt), [("attack_check", check_side.value)])
                    self.assertEqual([e["reason"] for e in events(after, nxt, "attack_failed")], [] if check_side is H else ["attack_check"])


class UnprotectedTest(unittest.TestCase):
    def test_every_later_attack_flips_until_switch_or_evolution(self):
        for kind, (index, attacker, damage) in ATTACKS.items():
            with self.subTest(kind=kind):
                st = plain_board(attacker, None, H, T, H)
                hit = apply_command(st, UseAttack(0, index))
                self.assertEqual(sources(st, hit), [("attack", "heads")])
                self.assertEqual([e.get("lasting") for e in events(st, hit, "persistent_effect_added")], [True])
                t8 = apply_command(hit, UseAttack(1, 0))  # 「うら」: 失敗（ダメージなし）
                self.assertEqual((sources(hit, t8), [e["reason"] for e in events(hit, t8, "attack_failed")], events(hit, t8, "damage")),
                                 ([("attack_check", "tails")], ["attack_check"], []))
                t10 = apply_command(apply_command(t8, EndTurn(0)), UseAttack(1, 0))  # 番 10 も（期限で消えない）。「おもて」: 通常どおり
                self.assertEqual((sources(t8, t10), events(t8, t10, "attack_failed"), len(events(t8, t10, "damage"))), ([("attack_check", "heads")], [], 1))
                self.assertEqual(len(checks(t10)), 1)
                # ポケモンいれかえ（ベンチにもどる）で消える
                switched = answer(apply_command(hit, PlayTrainer(1, next(u for u in hit.players[1].hand if hit.cards[u].card_id == SWITCH))))
                gone = [(e["persistent_effect"], e["reason"]) for e in events(hit, switched, "persistent_effect_removed")]
                self.assertEqual(gone, [(CHECK, "switch")])
                self.assertEqual(events(switched, apply_command(switched, UseAttack(1, 0)), "coin_flip"), [])
                # 進化で消える
                nido = plain_board(attacker, {"card": NIDORAN_F, "energy": [G, G]}, H)
                hit = apply_command(nido, UseAttack(0, index))
                evolved = apply_command(hit, EvolvePokemon(1, next(u for u in hit.players[1].hand if hit.cards[u].card_id == NIDORINA), hit.players[1].active.pokemon_id))
                self.assertEqual([(e["persistent_effect"], e["reason"]) for e in events(hit, evolved, "persistent_effect_removed")], [(CHECK, "evolve")])
                # 「うら」なら効果はない。ダメージで HP 以上ならコインを投げない
                tails = plain_board(attacker, None, T)
                self.assertEqual(checks(apply_command(tails, UseAttack(0, index))), [])
                ko = plain_board(attacker, {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 60 - damage}, H)
                done = apply_command(ko, UseAttack(0, index))
                self.assertEqual((events(ko, done, "coin_flip"), len(events(ko, done, "knock_out"))), ([], 1))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for kind, (index, attacker, _) in ATTACKS.items():
            for side in (H, T):
                for st in (protected_board(attacker, "barrier", side, T), protected_board(attacker, "mamori", side, T),
                           protected_board(attacker, "mamori", side, T, prior=index), plain_board(attacker, None, side, T)):
                    direct = apply_command(st, UseAttack(0, index))
                    direct8 = apply_command(direct, UseAttack(1, 0))
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(kind=kind, side=side, mode=mode):
                            kernel = apply_kernel(st, UseAttack(0, index), preflight=mode)
                            self.assertEqual(full(kernel), full(direct))
                            self.assertEqual(full(apply_kernel(kernel, UseAttack(1, 0), preflight=mode)), full(direct8))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        index, attacker, _ = ATTACKS["octa"]  # 進化ポケモンのワザ
        boards = [neutral_shield_hc3_board(0), (plain_board(attacker, {"card": MEW, "energy": [P, DCE]}), UseAttack(0, index))]
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)
        # たねポケモンの［スミをかける］は［ニュートラルシールド］が防がないので、ミュウも効果を受ける
        index, attacker, _ = ATTACKS["smoke"]
        st = plain_board(attacker, {"card": MEW, "energy": [P, DCE]}, H)
        self.assertEqual(len(checks(apply_command(st, UseAttack(0, index)))), 1)

    def test_covered_registrations(self):
        """相手がワザを使うときのコインの効果をこの要素のコインで決め、バリアーの経路の形（ほかの要素が条件のないダメージと特殊状態だけ）なのは、この 2 登録だけ。"""
        found = []
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for element in elements:
                if (type(element) is PR.OpponentAttackCheck and element.local_coin is not None
                        and all(PR._whole_coin_barrier_element(x, "") and getattr(x, "gate", None) is None for x in elements if x is not element)):
                    found.append(f"{key.card_id}#{key.attack_index}")
        self.assertEqual(sorted(found), [f"{HORSEA}#0", f"{OCTILLERY}#1"])

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, DRAGONAIR, HORSEA, OCTILLERY):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
