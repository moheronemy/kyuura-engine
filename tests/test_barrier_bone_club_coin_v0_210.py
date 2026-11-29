"""v0.210: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、ガラガラ（ES2-025）の［ほねこんぼう］（闘闘・50・「このワザは、このカードに「ほねカウンター」がのっている
時だけ、使える。それを1つとりのぞいてコインを投げ、「おもて」なら相手を「マヒ」状態にする。」）を使うとき、宣言を受け付け、登録の順（相手へのダメージ → ほねカウンターを 1 つ
取りのぞく → コイン 1 回 → 「おもて」ならマヒ）で処理する。ほねカウンターは、のっていることがワザを使うための条件（宣言の前に確かめる）で、取りのぞきはワザの効果の使用者側の
処理（コインにも相手への処理にも条件をつけない）なので、バリアーがあっても文面どおり行う。バリアーは相手へのダメージとマヒを防ぐ（v0.90〜v0.209 は HC3
``UNRESOLVED_PREVENTED_EFFECT_COIN``）。v0.204〜v0.209 と同じ、カード文面に基づく処理（docs/barrier-bone-club-coin-v0.210.md。当時の直接裁定は未確認）。

- 範囲: ``Status.barrier_effect_coin_path`` に、自分のマーカーを決まった数取りのぞく要素（``RemoveOwnMarkers``）も並んでよい。バリアーでない無効（ミュウの［ニュートラルシールド］）は HC3 のまま
- ほねカウンターがのっていなければ、今までどおり使えない（``MARKER_REQUIRED``）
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
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, FG, C = "PMCG1-101", "PMCG1-102", "PMCG1-096"
MEWTWO, MAROWAK, CUBONE, MEW_NS, SNORLAX = "PMCG1-050", "ES2-025", "PR1-034", "PR1-005", "ES1-034"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"


def marowak(bone=True):
    return {"card": MAROWAK, "energy": [FG, FG], "evolved_from": CUBONE, **({"markers": ["bone"]} if bone else {})}


def board(attacker, *, barrier=True, mewtwo_damage=20):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": mewtwo_damage}, "bench": [RATTATA]}],
                          current_player=1, turn_number=6)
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


def bones(pokemon):
    return sum(1 for marker in pokemon.markers if marker.kind == "bone")


def full(state):
    """マーカーを表せる、いちばん新しい直列化の形。"""
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class BarrierBoneClubTest(unittest.TestCase):
    def test_counter_removed_and_barrier_prevents_the_rest(self):
        for side in (H, T):
            with self.subTest(side=side):
                state = board(marowak())
                self.assertEqual(bones(state.players[0].active), 1)
                st, after = attack(state, 1, side)
                ev = events(st, after)
                expected = ["attack", "damage_prevented", "marker_removed", "coin_flip"] + (["effect_prevented"] if side is H else [])
                self.assertEqual([e["kind"] for e in ev][:len(expected)], expected)
                self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("attack", side.value)])
                self.assertEqual(bones(after.players[0].active), 0)
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.paralyzed), (20, False))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_counter_from_bone_search_by_play(self):
        st = build_test_state([{"active": marowak(bone=False), "bench": [RATTATA]}, {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20}, "bench": [RATTATA]}],
                              current_player=0, turn_number=5)
        st = apply_command(st, UseAttack(0, 0))  # ほねさがし
        self.assertEqual(bones(st.players[0].active), 1)
        st = apply_command(st, UseAttack(1, 1))  # バリアー
        while st.decision is not None and st.decision.player == 1:
            st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
        _, after = attack(st, 1, H)
        self.assertEqual((bones(after.players[0].active), after.players[1].active.conditions.paralyzed, after.current_player), (0, False, 1))

    def test_without_barrier_as_printed(self):
        for side, paralyzed in ((H, True), (T, False)):
            with self.subTest(side=side):
                st, after = attack(board(marowak(), barrier=False, mewtwo_damage=0), 1, side)
                self.assertEqual([e["amount"] for e in events(st, after) if e["kind"] == "damage"], [50])
                self.assertEqual((bones(after.players[0].active), after.players[1].active.conditions.paralyzed), (0, paralyzed))

    def test_without_a_counter_cannot_be_used(self):
        for barrier in (True, False):
            with self.subTest(barrier=barrier):
                state = board(marowak(bone=False), barrier=barrier, mewtwo_damage=0)
                before = full(state)
                with self.assertRaises(IllegalActionError) as caught:
                    attack(state, 1, H)
                self.assertEqual(caught.exception.code, "MARKER_REQUIRED")
                self.assertEqual(full(state), before)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for side in (H, T):
            state = board(marowak())
            _, direct = attack(state, 1, side)
            for mode in PREFLIGHT_MODES:
                with self.subTest(side=side, mode=mode):
                    self.assertEqual(full(attack(state, 1, side, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_and_rest_still_stops(self):
        """バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザの効果を受けない）は HC3 のまま。［ねころぶ］は前からの停止のまま。どちらも状態・乱数・ログを変えない。"""
        shield = apply_command(build_test_state([{"active": marowak(), "bench": [RATTATA]}, {"active": {"card": MEW_NS, "energy": [P]}, "bench": [RATTATA]}],
                                                current_player=1, turn_number=6), EndTurn(1))
        snorlax = board({"card": SNORLAX, "energy": [C, C, C, C]})
        for state, index, code in ((shield, 1, HC3), (snorlax, 0, "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE")):
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(code=code, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), UseAttack(0, index), preflight=mode)
                self.assertEqual(caught.exception.code, code)
            self.assertEqual(full(state), before)

    def test_affected_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            if any(isinstance(x, PR.RemoveOwnMarkers) for x in elements) and any(isinstance(x, PR.Status) and x.target == PR.OPP and x.local_coin is not None for x in elements):
                found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"DamageThenRemoveOwnMarkerParalyzeOnHeads": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, MAROWAK):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
