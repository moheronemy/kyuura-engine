"""v0.218: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、ワザ全体のコインのあとに相手への効果の内容を選ぶワザ（ドーブルの［ペイント］の色・ひかるセレビィの
［ミラクルリーフ］の特殊状態）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.90・v0.83〜v0.217 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。選ぶものは相手に与える
効果の内容だけを決めるので、バリアーがその効果を防ぐなら選ぶ決定を出さない（仮の色・特殊状態を作らない）。（docs/barrier-chosen-effect-coin-v0.218.md。``Coin.barrier_whole_coin_path``・
``voided_before_choice``・``ChooseColor.marker_only``。カード文面に基づく実装解釈。当時の直接裁定は未確認）

- ［ミラクルリーフ］のコインの数は、守られている相手についている「エネルギー」の数（今までどおりエネルギーの個数。無色2個エネルギーは 2 個。数えることは効果ではない）
- ［バリアー］なしでは今までどおり: 「おもて」なら選ぶ決定を出し、選んだ色の色マーカー・選んだ特殊状態になる
- 範囲の外（HC3 のまま）: バリアーでない無効（［ニュートラルシールド］）と、この要素のコインで特殊状態を選ぶワザ（［デルタビーム］など。コインの前に止める）。
  v0.219（docs/barrier-element-coin-chosen-status-v0.219.md）から、この要素のコインの 3 つもバリアーの相手に投げる（tests/test_barrier_element_coin_chosen_status_v0_219.py）
"""
from __future__ import annotations

import pathlib
import re
import types
import unittest

from kyuura_engine import EndTurn, EngineError, IllegalActionError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.persistent import AttackBarrier
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, G, DCE = "PMCG1-102", "PMCG1-101", "PMCG1-097", "PMCG1-096"
MEWTWO, CHANSEY = "PMCG1-050", "PMCG1-068"
SMEARGLE, CELEBI = "PRN-029", "neo4-013"
DELTA_BEAM = "neo3-051"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
PAINT = {"card": SMEARGLE, "energy": [F]}
LEAF = {"card": CELEBI, "energy": [G, P]}
CHOICES = ("select_color", "select_special_condition")


def barrier_board(attacker, mewtwo_energy=(P, P, P)):
    """主体 1 のミュウツーがバリアーを使い（超エネルギーを 1 枚トラッシュ）、主体 0 の番。"""
    st = build_test_state([{"active": attacker, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": list(mewtwo_energy), "damage": 20}, "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    st = apply_command(st, UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def bare_barrier_board(attacker):
    """エネルギーのついていないミュウツーに、次の主体 0 の番にはたらくバリアーを直接置く（v0.107 のテストの with_barrier と同じ形）。"""
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": {"card": MEWTWO, "damage": 20}, "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    mon = st.players[1].active
    effect = AttackBarrier(mon.card, 1, 6, 7)
    mon.persistent_effects = (*mon.persistent_effects, effect)
    st.add_event("persistent_effect_added", player=1, pokemon=mon.card, pokemon_id=mon.pokemon_id, persistent_effect=effect.kind, source_card=effect.source_card,
                 source_player=effect.source_player, active_turn=effect.active_turn, effect=f"{MEWTWO}#1")
    return apply_command(st, EndTurn(1))


def plain_board(attacker, defender):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}]}],
                          current_player=1, turn_number=6)
    return apply_command(st, EndTurn(1))


def attack(state, index, sides, pick=None, apply=apply_command, **kw):
    """コインの結果を ``sides`` にしてワザを使い、選ぶ決定には ``pick``（なければ最初の選べるもの）で答える。(前の状態, あとの状態, 答えた決定の (種類, 前のコインの数))。"""
    st = with_coin_results(state, *sides) if sides else state
    new = apply(st, UseAttack(0, index), **kw)
    asked = []
    while new.decision is not None and new.decision.kind in CHOICES:
        asked.append((new.decision.kind, sum(1 for e in new.log[len(st.log):] if e["kind"] == "coin_flip")))
        value = pick if pick in new.decision.options else new.decision.options[0]
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (value,)), **kw)
    return st, new, asked


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def coins(before, after):
    return len(events(before, after, "coin_flip"))


def types_of(state):
    return sorted({color.value for color in E.type_readings(state, state.players[1].active)})


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def declares(state, command):
    try:
        apply_command(state, command)
        return "accepted"
    except (EngineError, IllegalActionError) as ex:
        return ex.code


class PaintTest(unittest.TestCase):
    def test_barrier_prevents_the_marker_without_the_color_choice(self):
        for side in (H, T):
            with self.subTest(side=side):
                st, after, asked = attack(barrier_board(PAINT), 0, (side,))
                self.assertEqual((coins(st, after), asked), (1, []))
                self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.MARKER_ELEMENT] if side is H else [])
                self.assertEqual(events(st, after, "attack_color_chosen"), [])
                mon = after.players[1].active
                self.assertEqual((mon.markers, types_of(after), mon.damage, after.decision, after.current_player), ((), ["psychic"], 20, None, 1))
                self.assertEqual(declares(after, UseAttack(1, 0)), "accepted")  # 相手の番に進む

    def test_barrier_keeps_the_marker_already_painted(self):
        st = build_test_state([{"active": PAINT, "bench": [RATTATA]},
                               {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20}, "bench": [{"card": RATTATA, "energy": [F]}]}], current_player=1, turn_number=6)
        _, painted, _ = attack(apply_command(st, EndTurn(1)), 0, (H,), pick=E.COLORS.index(E.EnergyType.GRASS))
        self.assertEqual(types_of(painted), ["grass"])
        guarded = apply_command(painted, UseAttack(1, 1))
        while guarded.decision is not None and guarded.decision.player == 1:
            guarded = apply_command(guarded, ResolveDecision(1, guarded.decision.id, (guarded.decision.options[0],)))
        before, after, asked = attack(guarded, 0, (H,), pick=E.COLORS.index(E.EnergyType.FIRE))
        self.assertEqual((asked, [e["element"] for e in events(before, after, "effect_prevented")]), ([], [E.MARKER_ELEMENT]))
        self.assertEqual(([(m.kind, m.color) for m in after.players[1].active.markers], types_of(after)), ([(E.MARKER_COLOR, E.EnergyType.GRASS)], ["grass"]))

    def test_without_barrier_the_chosen_color_is_painted(self):
        for value in E.NON_COLORLESS_CHOICES:
            with self.subTest(color=E.COLORS[value]):
                st, after, asked = attack(plain_board(PAINT, {"card": RATTATA, "energy": [F]}), 0, (H,), pick=value)
                self.assertEqual(asked, [("select_color", 1)])  # コインのあとに選ぶ
                self.assertEqual([e["color"] for e in events(st, after, "attack_color_chosen")], [E.COLORS[value].value])
                self.assertEqual(types_of(after), [E.COLORS[value].value])
                later = apply_command(apply_command(after, EndTurn(1)), EndTurn(0))
                self.assertEqual(types_of(later), [E.COLORS[value].value])  # 色マーカーは取りのぞくまで続く
        st, after, asked = attack(plain_board(PAINT, {"card": RATTATA, "energy": [F]}), 0, (T,))
        self.assertEqual((asked, after.players[1].active.markers, types_of(after)), ([], (), ["colorless"]))


class MiracleLeafTest(unittest.TestCase):
    def test_barrier_counts_the_protected_energy_and_prevents_the_condition(self):
        # (バリアーの前のミュウツーのエネルギー, コインの結果)。バリアーで超エネルギーを 1 枚トラッシュする。P + 無色2個は 2 枚・3 個
        for energy, sides in (((P, P), (H,)), ((P, P), (T,)), ((P, P, P), (H, T)), ((P, P, P), (T, T)), ((P, P, DCE), (T, T, H)), ((P, P, DCE), (T, T, T))):
            with self.subTest(energy=energy, sides=sides):
                st, after, asked = attack(barrier_board(LEAF, energy), 1, sides)
                self.assertEqual((coins(st, after), asked), (len(sides), []))
                self.assertEqual(len(events(st, after, "damage_prevented")), 1)
                self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.CHOSEN_CONDITION_ELEMENT] if H in sides else [])
                mon = after.players[1].active
                self.assertEqual((sorted(mon.conditions.names()), mon.damage, after.decision, after.current_player), ([], 20, None, 1))
        st, after, asked = attack(bare_barrier_board(LEAF), 1, ())
        self.assertEqual((coins(st, after), asked, len(events(st, after, "damage_prevented")), events(st, after, "effect_prevented")), (0, [], 1, []))

    def test_without_barrier_the_chosen_condition_is_given(self):
        picks = sorted(E.CHOSEN_CONDITIONS.index(c) for c in E.MIRACLE_LEAF_CONDITIONS)
        for energy, sides in (((F,), (H,)), ((F, F), (T, H)), ((F, DCE), (T, T, H))):
            for value in picks:
                with self.subTest(energy=energy, condition=E.CHOSEN_CONDITIONS[value]):
                    st, after, asked = attack(plain_board(LEAF, {"card": CHANSEY, "energy": list(energy), "damage": 20}), 1, sides, pick=value)
                    self.assertEqual(asked, [("select_special_condition", len(sides))])  # すべてのコインのあとに 1 回だけ選ぶ
                    self.assertEqual([e["condition"] for e in events(st, after, "special_condition")], [E.CHOSEN_CONDITIONS[value]])
                    if E.CHOSEN_CONDITIONS[value] != E.SLEEP:  # ねむりは番の終わりのコインで回復することがある（与えたことは上のログで確かめる）
                        self.assertIn(E.CHOSEN_CONDITIONS[value], after.players[1].active.conditions.names())
        for energy, sides in (((F,), (T,)), ((F, DCE), (T, T, T))):
            st, after, asked = attack(plain_board(LEAF, {"card": CHANSEY, "energy": list(energy), "damage": 20}), 1, sides)
            self.assertEqual((coins(st, after), asked, sorted(after.players[1].active.conditions.names())), (len(sides), [], []))
        st, after, asked = attack(plain_board(LEAF, {"card": CHANSEY, "damage": 20}), 1, ())
        self.assertEqual((coins(st, after), asked, after.players[1].active.damage), (0, [], 30))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        cases = [(barrier_board(PAINT), 0, (H,), None), (barrier_board(PAINT), 0, (T,), None),
                 (plain_board(PAINT, {"card": RATTATA, "energy": [F]}), 0, (H,), E.COLORS.index(E.EnergyType.METAL)),
                 (barrier_board(LEAF, (P, P, DCE)), 1, (T, H, T), None), (barrier_board(LEAF, (P, P)), 1, (T,), None),
                 (plain_board(LEAF, {"card": CHANSEY, "energy": [F, DCE], "damage": 20}), 1, (T, H, H), E.CHOSEN_CONDITIONS.index(E.CONFUSION)),
                 (bare_barrier_board(LEAF), 1, (), None)]
        for state, index, sides, pick in cases:
            _, direct, asked = attack(state, index, sides, pick)
            for mode in PREFLIGHT_MODES:
                with self.subTest(index=index, sides=sides, pick=pick, mode=mode):
                    _, done, done_asked = attack(state, index, sides, pick, apply=apply_kernel, preflight=mode)
                    self.assertEqual((full(done), done_asked), (full(direct), asked))


class ScopeTest(unittest.TestCase):
    def test_other_voids_and_element_coin_choices_still_hc3_without_changing_the_state(self):
        # v0.219（docs/barrier-element-coin-chosen-status-v0.219.md）: デルタビームもバリアーの相手に投げるようになったので、拒否の例はニュートラルシールド（ゆうわくと、ミュウへのデルタビーム）
        mew = build_test_state([{"active": {"card": DELTA_BEAM, "energy": [F, F, F], "evolved_from": "PRN-023"}, "bench": [RATTATA]},
                                {"active": {"card": "PR1-005", "energy": [P]}, "bench": [RATTATA]}], current_player=1, turn_number=6)
        boards = [neutral_shield_hc3_board(0), (apply_command(mew, EndTurn(1)), UseAttack(0, 0))]
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H, H, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_only_marker_colors_skip_the_choice(self):
        """色を選ぶ要素のうち、選んだ色を読むのが相手の対戦ポケモンへの色マーカーだけなのは［ペイント］だけ（コアストリーム・レインボーウェーブはダメージの色の条件、
        ハイパーテクスチャーは選んだ個体へのマーカー）。選ぶ特殊状態をワザ全体のコインで決めるのは［ミラクルリーフ］だけ。"""
        marker_only, whole = {}, {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            run = types.SimpleNamespace(program=tuple(elements), redirect=None)
            for element in elements:
                if isinstance(element, PR.ChooseColor):
                    marker_only[type(effect).__name__] = element.marker_only(run)
                if isinstance(element, PR.Coin) and element.barrier_whole_coin_path(run) and any(isinstance(x, (PR.ChooseColor, PR.ChosenStatus)) for x in elements):
                    whole[type(effect).__name__] = whole.get(type(effect).__name__, 0) + 1
        self.assertEqual(marker_only, {"CoinPaintOpponent": True, "OwnBasicColorTypeSpreadDamage": False, "ChosenColorEnergySpreadDamage": False,
                                       "ChooseOpponentPokemonReplaceColorMarker": False})
        self.assertEqual(whole, {"CoinPaintOpponent": 1, "CoinsPerDefenderEnergyChosenStatus": 1})
        self.assertIn(E.CHOSEN_CONDITION_ELEMENT, E.ATTACK_ELEMENTS)

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, SMEARGLE, CELEBI):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
