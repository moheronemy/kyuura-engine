"""v0.229: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、ワザ全体のコインで相手の対戦ポケモンの複数の特殊状態を決めるワザを使う（docs/light-pulse-multi-status-coin-v0.229.md。v0.228 と同じ、カード文面に基づく
実装解釈。当時の直接裁定は未確認）。

- 1 回のコインで 2 つの特殊状態を決める［ぜんしんばり］・［りんぷん］・［しんけいどく］（2 登録）、2 枚の［とつぜんどく］、コインの前にダメージのない［オーロラウェーブ］、3 枚の
  ［フラッシュアイ］と、コインによらない「どく」もある［いやなかふん］: 0.228.0 では HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。0.229.0 はダメージを通常どおり
  与え（抵抗力も今までどおり）、コインを文面どおり投げ、発動した特殊状態をすべて［ひかりのはどう］が防ぐ（``effect_prevented``）
- ダメージで相手がきぜつするときは今までどおり（ダメージのあとのコインは投げない。［オーロラウェーブ］はダメージの前にコインを投げ、特殊状態はない）
- 守りなしでは文面どおりの特殊状態になる。バリアー（［まもりのはどう］）の処理は変えない
- 当てはめない形（自分の「ねむり」のある［ねころぶ］・エネルギーをつける禁止の［クリスタルビーム］）と［ニュートラルシールド］は今までどおり HC3（v0.230 から、特殊状態が 1 つの
  ［げんかくおんぱ］・「うら」の「にげる」の効果のある［しめつづける］は受理する。tests/test_light_pulse_whole_coin_effects_v0_230.py。ここの当てはめない形の例は［からまるいと］に変え、v0.231 から［からまるいと］も受理するので［クリスタルビーム］に変え、v0.232 から［クリスタルビーム］も受理するので［スミをかける］に変え、v0.233 から［スミをかける］も受理するので［はかいのうず］に変えた。v0.237 から［ねころぶ］も受理するので［やみのこえ］に変えた。tests/test_light_pulse_self_side_coin_v0_237.py・tests/test_light_pulse_move_lock_switch_coin_v0_231.py・tests/test_light_pulse_attack_attach_lock_coin_v0_232.py）
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError
from kyuura_engine.persistent import attack_barrier, attack_effect_guard
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, R, W, L, P, F = "PMCG1-097", "PMCG1-098", "PMCG1-099", "PMCG1-100", "PMCG1-101", "PMCG1-102"
PO, SL, CO, PA = "poison", "sleep", "confusion", "paralysis"

# (ワザを使うポケモン, ワザの番号, 与えるダメージ, {コインの面: 発動する特殊状態}, コインの前にダメージがあるか)
APPLIED = {
    "GD1-004#0": ({"card": "GD1-004", "energy": [F, F], "evolved_from": "PMCG5-043"}, 0, 0,  # 闘: カイリューの抵抗力 -20 で 0
                  {"H": (PO, PA), "T": ()}, True),
    "PMCG2-015#0": ({"card": "PMCG2-015", "energy": [G, G], "evolved_from": "PMCG2-004"}, 0, 10, {"H": (PO, CO), "T": ()}, True),
    "PMCG6-002#0": ({"card": "PMCG6-002", "energy": [G]}, 0, 10, {"HH": (PO, CO), "HT": (), "TH": (), "TT": ()}, True),
    "PMCG6-018#0": ({"card": "PMCG6-018", "energy": [G, G], "evolved_from": ["PMCG6-001", "PMCG6-011"]}, 0, 20, {"H": (PO, PA), "T": ()}, True),
    "neo4-071#0": ({"card": "neo4-071", "energy": [F, F]}, 0, 0, {"H": (PO, PA), "T": ()}, True),
    "PRN-040#0": ({"card": "PRN-040", "energy": [G, G, G], "evolved_from": ["PMCG1-001", "PRN-039"]}, 0, 30,
                  {"HH": (PO, CO), "HT": (PO, SL), "TH": (PO, SL), "TT": (PO, PA)}, True),
    "neo3-021#0": ({"card": "neo3-021", "energy": [W, W, W]}, 0, 30, {"HH": (PA,), "HT": (SL,), "TT": ()}, False),
    "neo4-098#0": ({"card": "neo4-098", "energy": [P, L, F]}, 0, 30, {"HHH": (PA,), "HHT": (CO,), "HTT": (SL,), "TTT": ()}, True),
}
GENGAR = {"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
JELLYFISH = {"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}  # ピジョン（［ツイスター］。v0.234 で［はかいのうず］（相手のエネルギーのトラッシュ。受理）から変えた。v0.230 で［げんかくおんぱ］・［しめつづける］から［からまるいと］に、v0.231 で［クリスタルビーム］に、v0.232 で［スミをかける］に、v0.233 で［はかいのうず］に変えた。名前はそのまま）


def sides(text):
    return [H if x == "H" else T for x in text]


def board(attacker, defender="guard", coins="H", damage=20):
    """主体 1 のやさしいカイリューが番 6 に［ひかりのはどう］を使い（guard）、または使わずに番を終え（none）、またはやさしいハクリューが［まもりのはどう］の「おもて」で
    バリアーになり（barrier）、主体 0 の番 7。主体 0 のワザのコインは ``coins`` の順（そのあとは「うら」）。"""
    if defender == "barrier":
        active = {"card": "neo4-093", "energy": [F, F, F], "damage": 20, "evolved_from": "PMCG1-065"}
    else:
        active = {"card": "neo4-094", "energy": [F, F, F], "damage": damage, "evolved_from": ["PMCG1-065", "neo4-093"]}
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": active, "bench": [RATTATA], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    if defender == "none":
        st = apply_command(st, EndTurn(1))
    else:
        st = apply_command(with_coin_results(st, H), UseAttack(1, 1 if defender == "barrier" else 0))
    return with_coin_results(st, *sides(coins), *([T] * 4))


def run(st, attack, apply=apply_command, **kw):
    new = apply(st, UseAttack(0, attack), **kw)
    while new.decision is not None:
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)), **kw)
    return new


def attack_events(before, after):
    """主体 0 の番 7 の、ワザの処理の記録（番の終わりより前）。"""
    out = []
    for e in after.log[len(before.log):]:
        if e["kind"] == "turn_end":
            break
        out.append(dict(e))
    return out


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class GuardedTest(unittest.TestCase):
    def test_damage_coins_and_every_condition_prevented(self):
        for rid, (attacker, attack, dealt, branches, damage_first) in APPLIED.items():
            for coins, conditions in branches.items():
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "guard", coins)
                    target = st.players[1].active
                    self.assertIsNotNone(attack_effect_guard(st, target))
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    flips = [e for e in ev if e["kind"] == "coin_flip"]
                    self.assertEqual([(e["player"], e["result"]) for e in flips], [(0, s.value) for s in sides(coins)])
                    order = [e["kind"] for e in ev if e["kind"] in ("damage", "coin_flip")]
                    self.assertEqual(order, ["damage"] + ["coin_flip"] * len(coins) if damage_first else ["coin_flip"] * len(coins) + ["damage"])
                    self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], [dealt])
                    self.assertEqual([(e["pokemon_id"], e["element"]) for e in ev if e["kind"] == "effect_prevented"],
                                     [(target.pokemon_id, c) for c in conditions])
                    self.assertEqual([e for e in ev if e["kind"] == "special_condition"], [])
                    self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (20 + dealt, ()))
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_knocked_out_by_the_damage(self):
        for rid, (attacker, attack, dealt, branches, damage_first) in APPLIED.items():
            if dealt == 0:
                continue  # 闘のワザはカイリューの抵抗力でダメージが 0（きぜつの盤面はない）
            for coins in branches:
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "guard", coins, damage=100 - dealt)
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip"], [] if damage_first else [s.value for s in sides(coins)])
                    self.assertEqual([e for e in ev if e["kind"] in ("effect_prevented", "special_condition")], [])
                    self.assertEqual(len(done.players[0].prizes), 5)
                    self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_every_preflight_mode_matches_the_direct_command(self):
        for rid, (attacker, attack, dealt, branches, _first) in APPLIED.items():
            for coins in branches:
                for defender, damage in (("guard", 20), ("none", 20)) + ((("guard", 100 - dealt),) if dealt else ()):
                    st = board(attacker, defender, coins, damage)
                    direct = run(st, attack)
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(registration=rid, coins=coins, defender=defender, damage=damage, mode=mode):
                            self.assertEqual(full(run(st, attack, apply_kernel, preflight=mode)), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_without_the_guard_the_text_applies(self):
        for rid, (attacker, attack, dealt, branches, _first) in APPLIED.items():
            for coins, conditions in branches.items():
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "none", coins)
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip"], [s.value for s in sides(coins)])
                    self.assertEqual([e for e in ev if e["kind"] == "effect_prevented"], [])
                    self.assertEqual(done.players[1].active.conditions.names(), conditions)
                    # どくのダメージは番の終わりのポケモンチェックで 10
                    self.assertEqual(done.players[1].active.damage, 20 + dealt + (10 if PO in conditions else 0))

    def test_barrier_unchanged(self):
        for rid, (attacker, attack, _dealt, branches, _first) in APPLIED.items():
            for coins, conditions in branches.items():
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "barrier", coins)
                    self.assertIsNotNone(attack_barrier(st, st.players[1].active))
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip"], [s.value for s in sides(coins)])
                    self.assertEqual([e["element"] for e in ev if e["kind"] == "effect_prevented"], list(conditions))
                    self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (20, ()))


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        for attacker, attack in ((GENGAR, 1), (JELLYFISH, 0)):
            for coins in ("HH", "TT"):
                with self.subTest(card=attacker["card"], coins=coins):
                    st = board(attacker, "guard", coins)
                    before = full(st)
                    direct = apply_command(st, UseAttack(0, attack))
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(full(apply_kernel(st, UseAttack(0, attack), preflight=mode)), full(direct))
                    guarded = st.players[1].active
                    self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                    self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(EngineError) as raised:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(raised.exception.code, "UNRESOLVED_PREVENTED_EFFECT_COIN")
        self.assertEqual(full(state), before)

    def test_the_path_is_shared_code(self):
        self.assertIn('"light_pulse"', inspect.getsource(PR.void_coin_question))
        self.assertIn("allow_light_pulse", inspect.getsource(PR.Coin.run))
        self.assertNotIn("card_id", inspect.getsource(PR.Coin.light_pulse_whole_coin_path).split('"""')[-1])


if __name__ == "__main__":
    unittest.main()
