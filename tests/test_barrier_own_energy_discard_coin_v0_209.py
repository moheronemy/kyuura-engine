"""v0.209: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、ひかるミュウ（PRN-044）の［ふしぎなほのお］（超炎・20・「自分についている「炎」エネルギーカードを1枚
トラッシュし、コインを投げる。「おもて」なら相手を「こんらん」状態に、「うら」なら相手を「ねむり」状態にする。(トラッシュできないとき、このワザは失敗する。)」）を使うとき、
宣言を受け付け、登録の順（自分の炎エネルギー 1 枚のトラッシュ → 相手へのダメージ → コイン 1 回 → 「おもて」ならこんらん・「うら」ならねむり）で処理する。トラッシュは相手への
処理を条件にしないので、バリアーがあっても文面どおり行い、バリアーは相手へのダメージと特殊状態を防ぐ（v0.31〜v0.208 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。
v0.204〜v0.208 と同じ、カード文面に基づく処理（docs/barrier-own-energy-discard-coin-v0.209.md。当時の直接裁定は未確認）。

- 範囲: ``Status.barrier_effect_coin_path`` に並んでよいのは、相手へのダメージ、条件のない決まった量の自分へのダメージ（v0.208）、条件のない決まった枚数の自分のエネルギーの
  トラッシュ（ワザの効果の時点・トラッシュできないときはワザが失敗）だけ
- 範囲の外（今までどおり止める）: 相手にダメージを与えたことを自分への効果の条件にするワザ（［ねころぶ］）、自分のマーカーを取りのぞくワザ（［ほねこんぼう］。HC3）、成否のコイン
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
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, R, G, C, FG = "PMCG1-101", "PMCG1-098", "PMCG1-097", "PMCG1-096", "PMCG1-102"
MEWTWO, MEW, NIDORINA, SNORLAX, MAROWAK = "PMCG1-050", "PRN-044", "PMCG6-012", "ES1-034", "ES2-025"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"


def board(attacker, *, barrier=True, mewtwo_damage=20):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": mewtwo_damage}, "bench": [RATTATA]}],
                          current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def use(state, index, *sides, apply=apply_command, **kw):
    """ワザを使い、トラッシュするカードの決定に最初の選択肢で答える（同じ適用の関数で）。"""
    st = with_coin_results(state, *sides)
    new = apply(st, UseAttack(0, index), **kw)
    while new.decision is not None and new.decision.player == 0 and new.decision.kind == "discard_energy":
        new = apply(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)), **kw)
    return st, new


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log]


class BarrierOwnEnergyDiscardCoinTest(unittest.TestCase):
    def test_discard_stays_and_barrier_prevents_the_rest(self):
        for energy in ([P, R], [P, R, R]):
            for side in (H, T):
                with self.subTest(fire=energy.count(R), side=side):
                    st, after = use(board({"card": MEW, "energy": energy}), 1, side)
                    ev = events(st, after)
                    self.assertEqual([e["kind"] for e in ev][:5], ["attack", "discard_energy", "damage_prevented", "coin_flip", "effect_prevented"])
                    self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("attack", side.value)])
                    mew = after.players[0].active
                    self.assertEqual(len(mew.energy), len(energy) - 1)  # 炎 1 枚をトラッシュした
                    self.assertEqual(sum(1 for uid in after.players[0].discard if after.card_def(uid).id == R), 1)
                    mewtwo = after.players[1].active
                    self.assertEqual((mewtwo.damage, mewtwo.conditions.confused, mewtwo.conditions.asleep), (20, False, False))
                    self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_as_printed(self):
        for side, condition in ((H, "confusion"), (T, "sleep")):
            with self.subTest(side=side):
                st, after = use(board({"card": MEW, "energy": [P, R]}, barrier=False, mewtwo_damage=0), 1, side)
                ev = events(st, after)
                self.assertEqual([e["kind"] for e in ev][:5], ["attack", "discard_energy", "damage", "coin_flip", "special_condition"])
                self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], [40])  # 超に弱い
                self.assertEqual([e["condition"] for e in ev if e["kind"] == "special_condition"], [condition])
                self.assertEqual(len(after.players[0].active.energy), 1)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for side in (H, T):
            state = board({"card": MEW, "energy": [P, R]})
            _, direct = use(state, 1, side)
            for mode in PREFLIGHT_MODES:
                with self.subTest(side=side, mode=mode):
                    self.assertEqual(full(use(state, 1, side, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_poison_tackle_accepted_and_rest_still_stops(self):
        st, after = use(board({"card": NIDORINA, "energy": [G, C], "evolved_from": "PMCG6-003"}), 0, H)  # v0.208
        self.assertEqual(after.players[0].active.damage, 20)
        snorlax = board({"card": SNORLAX, "energy": [C, C, C, C]})
        before = full(snorlax)
        with self.assertRaises(EngineError) as caught:
            use(snorlax, 0, H)
        self.assertEqual(caught.exception.code, "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE")
        self.assertEqual(full(snorlax), before)

    def test_bone_club_against_neutral_shield_still_stops_without_changing_the_state(self):
        # v0.210（docs/barrier-bone-club-coin-v0.210.md）: ほねこんぼうはバリアーの相手にも投げるようになった（tests/test_barrier_bone_club_coin_v0_210.py）。HC3 のまま残る、
        # バリアーでない無効（ミュウ（PR1-005）の［ニュートラルシールド］）の相手で、拒否が状態・乱数・ログを変えないことを確かめる
        state = apply_command(build_test_state([{"active": {"card": MAROWAK, "energy": [FG, FG], "evolved_from": "PR1-034", "markers": ["bone"]}, "bench": [RATTATA]},
                                                {"active": {"card": "PR1-005", "energy": [P]}, "bench": [RATTATA]}], current_player=1, turn_number=6), EndTurn(1))
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode), self.assertRaises(EngineError) as caught:
                apply_kernel(with_coin_results(state, H), UseAttack(0, 1), preflight=mode)
            self.assertEqual(caught.exception.code, HC3)
        self.assertEqual(full(state), before)

    def test_affected_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            if any(isinstance(x, PR.DiscardOwnEnergy) for x in elements) and any(isinstance(x, PR.Status) and x.target == PR.OPP and x.local_coin is not None for x in elements):
                found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"DiscardEnergyThenCoinConfuseElseSleep": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, MEW):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
