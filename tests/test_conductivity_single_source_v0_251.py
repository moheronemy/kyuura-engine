"""v0.251（docs/conductivity-single-source-v0.251.md）: わるいデンリュウ（neo4-046）の［かんでん］で、はたらきうる個体が 2 匹以上でも 1 匹分だけはたらく（10 ダメージ）。

v0.86〜v0.250 は、はたらきうる個体が 2 匹以上なら手札からエネルギーをつける操作を CV1（``UNRESOLVED_CONDUCTIVITY_MULTIPLE_SOURCES``）で断った。v0.251 から、説明の
「自分の場のほかの「わるいデンリュウ」の「かんでん」がはたらいているとき…はたらかない」を重ねてはたらくことを防ぐ読みとし、発生源は場の並び（バトル場、次にベンチの順）で
最初のはたらきうる個体にする（プレイ用の実装解釈。``effects.CONDUCTIVITY_SOURCES_RULE``）。ねむり・マヒ・こんらん・力が消えている個体は数えない。

- はたらきうる個体が 0 匹（かがくへんかガス・全部がねむり）・1 匹・2 匹以上（バトル場とベンチ・ベンチ 2 匹・3 匹）
- 先頭の個体だけがはたらけない（ねむり・マヒ・こんらん・スタンウェーブで力が消えている）と、次の個体が発生源
- 10 ダメージできぜつする盤面のきぜつ・サイド・最後のサイドで勝つ
- 直接のコマンドと候補 API（つける操作の受理・発生源・ダメージ・きぜつ・サイド）が同じ状態・乱数・ログになる
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine.cards import load_card_pool
from kyuura_engine.engine import apply_command_with
from kyuura_engine.persistent import powers_stopped
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests import helpers as H
from tests.helpers import apply_kernel
from tests.test_entry_energy_evolution_reactions_v0_86 import CV1, ampharos, logged, mareep_line, uid
from tests.test_neo_trainer_components_v0_80 import mon, new_events
from tests.test_shining_gentle_v0_83 import board

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, L_E = H.WATER, H.LIGHTNING
MUK = {"card": H.MUK, "evolved_from": [H.GRIMER]}

# 名前: (プレイヤー 1 のバトル場, プレイヤー 1 のベンチ, プレイヤー 0 のベンチ, 発生源（プレイヤー 1 の場の並びの位置。None ははたらかない）)
CASES = {
    "zero_gas": (lambda: ampharos(), lambda: (ampharos(),), (H.RATTATA, MUK), None),
    "zero_asleep": (lambda: ampharos(sleep=True), lambda: (), (H.RATTATA,), None),
    "one_active": (lambda: ampharos(), lambda: (H.RATTATA,), (H.RATTATA,), 0),
    "one_bench": (lambda: mon(H.RATTATA), lambda: (ampharos(),), (H.RATTATA,), 1),
    "two_active_and_bench": (lambda: ampharos(), lambda: (ampharos(),), (H.RATTATA,), 0),
    "two_bench": (lambda: mon(H.RATTATA), lambda: (H.RATTATA, ampharos(), ampharos()), (H.RATTATA,), 2),
    "three": (lambda: ampharos(), lambda: (ampharos(), ampharos()), (H.RATTATA,), 0),
    "first_asleep": (lambda: ampharos(sleep=True), lambda: (ampharos(), ampharos()), (H.RATTATA,), 1),
    "first_paralyzed": (lambda: ampharos(paralysis=6), lambda: (ampharos(),), (H.RATTATA,), 1),
    "first_confused": (lambda: ampharos(confusion=True), lambda: (H.RATTATA, ampharos()), (H.RATTATA,), 2),
}


def case_board(name, *, target_damage=0):
    active, bench, own_bench, _ = CASES[name]
    return board(mon(H.HITMONCHAN, damage=target_damage), bench=own_bench, opponent=active(), opponent_bench=bench(), hand=(W,))


def source_of(state, name):
    index = CASES[name][3]
    return None if index is None else state.players[1].in_play()[index]


def play_direct(state, *, mode=None):
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, AttachEnergy(0, uid(state, W), state.players[0].active.card), **options)
    while state.decision is not None and state.result is None:
        d = state.decision
        state = apply_command_with(state, ResolveDecision(d.player, d.id, (d.options[0],)), **options)
    return state


def option_value(option):
    return option["card"] if "card" in option else option.get("pokemon", option.get("value"))


def play_candidates(state):
    host = L.ActionHost.from_state(state)
    s = host.session(0)
    r = s.candidates()
    c = next(x for x in r["candidates"] if x["kind"] == L.KIND_ATTACH_ENERGY)
    energy, target = s.inputs(r["game"], r["revision"], c["id"])["stages"]
    ids = [next(o["id"] for o in energy["options"] if o["card_id"] == W), next(o["id"] for o in target["options"] if o["zone"] == "active")]
    checked = s.check(r["game"], r["revision"], c["id"], ids)
    result = s.submit(r["game"], r["revision"], c["id"], ids)
    kinds = []
    while host.game.state.decision is not None and host.game.state.result is None:
        d = host.game.state.decision
        sd = host.session(d.player)
        r2 = sd.candidates()
        c2 = next(x for x in r2["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
        kinds.append(c2["kind"])
        options = sd.inputs(r2["game"], r2["revision"], c2["id"])["stages"][0]["options"]
        pick = next(o["id"] for o in options if option_value(o) == d.options[0])
        self_check = sd.check(r2["game"], r2["revision"], c2["id"], [pick])
        assert self_check["valid"], self_check
        assert sd.submit(r2["game"], r2["revision"], c2["id"], [pick]).outcome == "accepted"
    return host.game.state, checked, result, kinds


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class SourcesTest(unittest.TestCase):
    def test_damage_and_source_by_count(self):
        for name in CASES:
            with self.subTest(case=name):
                state = case_board(name)
                done = play_direct(state)
                events = new_events(state, done, "conductivity")
                source = source_of(state, name)
                self.assertEqual(done.players[0].active.damage, 0 if source is None else 10)  # 何匹でも重ねない
                self.assertEqual(len(events), 0 if source is None else 1)
                if source is not None:
                    self.assertEqual((events[0]["player"], events[0]["pokemon_id"], events[0]["amount"]), (1, source.pokemon_id, 10))
                self.assertEqual(done.energy_attachments_this_turn, 1)
                self.assertEqual(done.phase, Phase.MAIN)
                logged(self, done)

    def test_the_rule_is_recorded_and_cv1_is_not_raised(self):
        self.assertIn("1 匹分だけ", E.CONDUCTIVITY_SOURCES_RULE)
        self.assertIn("バトル場、次にベンチの順", E.CONDUCTIVITY_SOURCES_RULE)
        self.assertEqual(CV1, "UNRESOLVED_CONDUCTIVITY_MULTIPLE_SOURCES")  # 研究の問いの名前は残す（停止はしない）
        state = case_board("three")
        self.assertEqual(play_direct(state).players[0].active.damage, 10)

    def test_stop_ledger_counts_cv1_as_not_raised(self):
        ledger = json.loads((ROOT / "docs" / "stop-policy-classification.json").read_text(encoding="utf-8"))
        entry = next(e for e in ledger["entries"] if e["id"] == CV1)
        self.assertEqual((entry["entry_kind"], entry["status"]), ("research_stop_code", "historical"))
        self.assertEqual([s["mechanism"] for s in entry["current_stop"]], ["not_raised"])
        self.assertIn("v0.251", entry["status_basis"])
        self.assertTrue(entry["research"]["in_stop_table"])  # 研究の問いは残す

    def test_powers_stopped_first_is_skipped(self):
        """先頭（バトル場）のわるいデンリュウの力がスタンウェーブで消えていると、ベンチのわるいデンリュウが発生源。"""
        state = board(mareep_line(H.DARK_FLAAFFY, (L_E, L_E, L_E)), opponent=ampharos(), opponent_bench=(ampharos(),), hand=(W,), deck=[W] * 10)
        stunned = apply_kernel(state, UseAttack(0, 1))
        back = apply_kernel(stunned, EndTurn(1))
        self.assertEqual(back.current_player, 0)
        self.assertIsNotNone(powers_stopped(back, back.players[1].active))
        done = apply_kernel(back, AttachEnergy(0, uid(back, W), back.players[0].active.card))
        events = new_events(back, done, "conductivity")
        self.assertEqual([e["pokemon_id"] for e in events], [back.players[1].bench[0].pokemon_id])
        self.assertEqual(done.players[0].active.damage - back.players[0].active.damage, 10)
        logged(self, done)


class KnockoutTest(unittest.TestCase):
    def test_knockout_promote_and_prize(self):
        hp = load_card_pool().get(H.HITMONCHAN).hp
        state = case_board("two_active_and_bench", target_damage=hp - 10)
        done = play_direct(state)
        self.assertEqual(new_events(state, done, "knock_out")[0]["timing"], "energy")
        self.assertEqual([e["pokemon_id"] for e in new_events(state, done, "conductivity")], [state.players[1].active.pokemon_id])
        self.assertEqual(len(done.players[1].prizes), 5)  # わるいデンリュウの持ち主がサイドを 1 枚取る
        self.assertEqual(done.players[0].active.card, state.players[0].bench[0].card)  # ベンチのコラッタがバトル場に出る
        self.assertEqual((done.phase, done.current_player), (Phase.MAIN, 0))
        logged(self, done)

    def test_last_prize_ends_the_game(self):
        hp = load_card_pool().get(H.HITMONCHAN).hp
        _, bench, own_bench, _ = CASES["two_bench"]
        state = H.build_test_state([
            {"active": mon(H.HITMONCHAN, damage=hp - 10), "bench": list(own_bench), "hand": [W], "deck": [W] * 10, "prizes": 6},
            {"active": mon(H.RATTATA), "bench": list(bench()), "deck": [W] * 10, "prizes": 1},
        ], turn_number=7, current_player=0)
        done = play_direct(state)
        self.assertEqual([e["pokemon_id"] for e in new_events(state, done, "conductivity")], [state.players[1].in_play()[2].pokemon_id])  # ベンチの 2 匹目（最初のわるいデンリュウ）
        self.assertIsNotNone(done.result)
        self.assertEqual(done.result.winner, 1)
        logged(self, done)


class RoutesTest(unittest.TestCase):
    def test_candidate_api_agrees_with_direct_command(self):
        hp = load_card_pool().get(H.HITMONCHAN).hp
        for name in CASES:
            for damage in (0, hp - 10):
                with self.subTest(case=name, damage=damage):
                    state = case_board(name, target_damage=damage)
                    after, checked, result, kinds = play_candidates(case_board(name, target_damage=damage))
                    self.assertTrue(checked["valid"])
                    self.assertEqual(result.outcome, "accepted")
                    knocked = damage and source_of(state, name) is not None
                    self.assertEqual(bool(kinds), bool(knocked))
                    self.assertEqual(fingerprint(after), fingerprint(play_direct(state)))

    def test_preflight_modes_agree(self):
        from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
        for name in ("two_active_and_bench", "first_asleep", "zero_gas"):
            with self.subTest(case=name):
                direct = fingerprint(play_direct(case_board(name)))
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(fingerprint(play_direct(case_board(name), mode=mode)), direct, mode)


class DocumentTest(unittest.TestCase):
    def test_document_and_numbers(self):
        text = (ROOT / "docs" / "conductivity-single-source-v0.251.md").read_text(encoding="utf-8")
        raw = (ROOT / "docs" / "conductivity-single-source-v0.251.json").read_text(encoding="utf-8")
        for phrase in ("CONDUCTIVITY_SOURCES_RULE", "collect_attach", "RESOLVED_BY_PLAY_INTERPRETATION", "not_raised", "81b17b6", "2fb5a3b", "d97d6fc",
                       "vai-cv251-run", "107", "F94 対 R86", "G102 対 R86", "UNRESOLVED_STATED_CARDS_SHORT", "487 件"):
            self.assertIn(phrase, text)
        data = json.loads(raw)
        self.assertEqual(data["engine_version"], "0.251.0")
        self.assertEqual(data["total"], {"games": 2, "reached_first_cv1_scene": 2, "accepted_at_first_cv1_scene": 2, "cv1_rejections": {"audit": 107, "rerun": 0},
                                         "rerun_ended_by_game_over": 2})
        for g in data["games"]:
            self.assertTrue(g["plan_same_as_audit"])
            self.assertEqual(g["run_code"], [0])
            self.assertEqual(set(g["rerun"]["conductivity_amounts"]), {"10"})
            self.assertTrue(g["rerun"]["source_is_first_without_conditions"])
        for t in (text, raw):
            self.assertNotRegex(t, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
            self.assertNotIn("\r", t)
            self.assertNotIn("は変わらない", t)


if __name__ == "__main__":
    unittest.main()
