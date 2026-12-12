"""v0.252（docs/stated-cards-short-w44-v0.252.md）: ナツメのバリヤード（PMCG6-046）の［てじな］で、手札をもどす段階を山札の中身によらずに受け付けて確定し、もどしたあとの山札を数える。

v0.151〜v0.251 は、手札をもどす答え（段階 1）のうち、持ち主の知識で山札の基本エネルギーカードが足りないかもしれない答えを、実際の山札が足りていても FC1
（``UNRESOLVED_STATED_CARDS_SHORT``）で拒否した。0.250.0 の全デッキの監査の 2 局（W44 の側）は、この拒否で止まった。v0.252 から:

- 足りる: 今までどおり段階 2 で選び出し、見せて手札に加え、山札を切る
- 1 枚以上あって足りない: 選び出す前に FC1 の途中停止（対戦の終端。別の答えを試せる状態にもどさない。山札の基本エネルギーカードの枚数は公開のログ・観測に書かない）
- 0 枚: 今までどおり選び出す内容の対象がない（選べるもののない決定のあと山札を切る）
- もどす前（候補・check・宣言の前の先読み）は、実際の山札の中身で結果を変えない。0 枚をもどす答え（GS1）・ほかのカードの FC1 は今までどおり
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.engine import apply_command_with
from kyuura_engine.observation import observe, visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.helpers import with_coin_results
from tests.log_audit import command_outcome, twin_command_problems
from tests.test_deck_content_prechecks_v0_147 import snapshot, swap_hidden
from tests.test_deck_search_decision_presence_v0_150 import P, attacker
from tests.test_deck_search_stop_oracles_v0_151 import FC1, TAILS, VIEWERS, belly_drum, trick

ROOT = pathlib.Path(__file__).resolve().parent.parent
GS1 = "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE"
G = H.GRASS
LUCKY = "PMCG6-075"  # _____のラッキー（［ラッキーたまご］）

# 名前: (山札, 手札, もどす枚数, もどしたあとの山札の基本エネルギーカード)。サイドは P 6 枚
CASES = {
    "enough": ([G, G] + [P] * 4, (P, P), 2, 2),
    "enough_with_returned_energy": ([G] + [P] * 5, (G, P), 2, 2),
    "one_short": ([G] + [P] * 5, (P, P), 2, 1),
    "one_short_of_three": ([G, G] + [P] * 4, (P, P, P), 3, 2),
    "zero": ([P] * 6, (P, P), 2, 0),
}


def case_state(name):
    deck, hand, _, _ = CASES[name]
    return apply_command(trick(deck, hand=hand), UseAttack(0, 0))


def returning(state, count):
    return ResolveDecision(0, state.decision.id, tuple(state.players[0].hand[:count]))


def play_direct(name, *, mode=None):
    options = {} if mode is None else {"preflight": mode}
    state = case_state(name)
    state = apply_command_with(state, returning(state, CASES[name][2]), **options)
    while state.decision is not None and state.phase is not Phase.HALTED:
        d = state.decision
        state = apply_command_with(state, ResolveDecision(d.player, d.id, tuple(d.options[:d.min_choices])), **options)
    return state


def play_candidates(name):
    state = case_state(name)
    count = CASES[name][2]
    host = L.ActionHost.from_state(state)
    chosen = list(state.players[0].hand[:count])
    while host.game.state.decision is not None and host.game.state.phase is not Phase.HALTED:
        d = host.game.state.decision
        s = host.session(d.player)
        r = s.candidates()
        c = next(x for x in r["candidates"] if x["kind"] == L.KIND_ANSWER_DECISION)
        stage = s.inputs(r["game"], r["revision"], c["id"])["stages"][0]
        wanted = chosen if d.kind == "hand_to_deck" else list(d.options[:d.min_choices])
        ids = [next(o["id"] for o in stage["options"] if o["card"] == uid) for uid in wanted]
        assert s.check(r["game"], r["revision"], c["id"], ids)["valid"]
        assert s.submit(r["game"], r["revision"], c["id"], ids).outcome == "accepted"
    return host


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


class OutcomeTest(unittest.TestCase):
    def test_enough_one_short_zero(self):
        for name, (_, hand, count, available) in CASES.items():
            with self.subTest(case=name):
                before = case_state(name)
                done = play_direct(name)
                log = kinds(before, done)
                self.assertEqual(log.count("hand_to_deck"), 1)  # もどすことは、どの場合も確定する
                if 0 < available < count:
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, FC1))
                    record = done.halt.interruption
                    self.assertEqual((record.required, record.available, record.element, record.player), (count, available, "reveal_basic_energy_from_deck", 0))
                    self.assertEqual(log[-2:], ["hand_to_deck", "halted"])  # 選び出す前・山札を切る前に止める
                    self.assertNotIn("shuffle", log)
                    self.assertEqual(len(done.players[0].hand), len(hand) - count)
                    self.assertEqual(done.current_player, 0)  # 番を進めない
                else:
                    self.assertNotEqual(done.phase, Phase.HALTED)
                    revealed = [e for e in done.log[len(before.log):] if e["kind"] == "reveal_from_deck"]
                    self.assertEqual(len(revealed), count if available else 0)
                    self.assertEqual("reveal_from_deck_none" in log, not available)
                    self.assertEqual(log.count("shuffle"), 1)
                    self.assertEqual(len(done.players[0].hand), len(hand) - count + (count if available else 0))
                    self.assertEqual(done.current_player, 1)  # ワザのあと番が進む


class RoutesTest(unittest.TestCase):
    def test_candidate_api_matches_direct(self):
        for name in CASES:
            with self.subTest(case=name):
                self.assertEqual(fingerprint(play_candidates(name).game.state), fingerprint(play_direct(name)))

    def test_preflight_modes_match_direct(self):
        for name in CASES:
            for mode in PREFLIGHT_MODES:
                with self.subTest(case=name, mode=mode):
                    self.assertEqual(fingerprint(play_direct(name, mode=mode)), fingerprint(play_direct(name)))


class BeforeReturnTest(unittest.TestCase):
    """もどす前（宣言・先読み・段階 1 の候補・入力・check）は、山札の基本エネルギーカードの枚数だけが違う双子（山札とうらのサイドを入れかえた）で同じ。"""

    def twins(self):
        s = trick([G, G] + [P] * 4, hand=(P, P, P))  # 山札の基本エネルギーカード 2 枚と、1 枚をうらのサイドに入れかえた 1 枚の双子
        return s, swap_hidden(s, G)

    def test_enough_and_short_twins(self):
        # 足りる（山札 1 枚・もどす 1 枚）と、もどす前の公開の情報が同じ 0 枚の双子も、宣言・先読みは同じ
        s = trick([G] + [P] * 5)
        self.assertEqual(twin_command_problems([s, swap_hidden(s, G)], [UseAttack(0, 0)], viewers=VIEWERS, owner_knowledge=True,
                                               until_public_difference=False), [])

    def test_declaration_and_preflight(self):
        s, one = self.twins()
        self.assertEqual(twin_command_problems([s, one], [UseAttack(0, 0)], viewers=VIEWERS, owner_knowledge=True, until_public_difference=False), [])
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                a, b = (apply_command_with(x, UseAttack(0, 0), preflight=mode) for x in (s, one))
                self.assertEqual(a.decision, b.decision)

    def test_candidates_inputs_and_check(self):
        s, one = self.twins()
        seen = []
        for x in (s, one):
            asked = apply_command(x, UseAttack(0, 0))
            host = L.ActionHost.from_state(asked)
            session = host.session(0)
            r = session.candidates()
            c = next(y for y in r["candidates"] if y["kind"] == L.KIND_ANSWER_DECISION)
            stage = session.inputs(r["game"], r["revision"], c["id"])["stages"][0]
            ids = [o["id"] for o in stage["options"]]
            checks = [session.check(r["game"], r["revision"], c["id"], ids[:n])["valid"] for n in (0, 1, 2, 3)]
            seen.append((json.dumps(r["candidates"], sort_keys=True, default=str), json.dumps(stage, sort_keys=True, default=str), checks))
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0][2], [True, True, True, True])  # 形の確かめ（0 枚の GS1 は送ったときに止める）


class AfterHaltTest(unittest.TestCase):
    def halted_pair(self):
        """どちらも足りない双子（もどす 3 枚。山札 2 枚と 1 枚）の、途中停止のあとの状態。"""
        s = trick([G, G] + [P] * 4, hand=(P, P, P))
        out = []
        for x in (s, swap_hidden(s, G)):
            asked = apply_command(x, UseAttack(0, 0))
            out.append(apply_command(asked, returning(asked, 3)))
        return out

    def test_no_count_or_deck_in_public_records(self):
        two, one = self.halted_pair()
        self.assertEqual((two.halt.interruption.available, one.halt.interruption.available), (2, 1))  # 内部の記録だけが枚数を持つ
        for viewer in (1, None):
            with self.subTest(viewer=viewer):
                self.assertEqual(observe(two, viewer), observe(one, viewer))  # 相手・観戦者の観測とログは同じ（枚数・山札の中身が出ない）
                self.assertEqual(visible_log(two, viewer), visible_log(one, viewer))
                self.assertIsNone(observe(two, viewer)["interruption"]["available"])
                last = visible_log(two, viewer)[-1]
                self.assertEqual((last["kind"], last["required"]), ("halted", 3))
                self.assertNotIn("available", last)
        self.assertEqual(two.halt.message, one.halt.message)  # 理由の文も同じ（枚数を書かない）

    def test_halt_is_terminal(self):
        two, _ = self.halted_pair()
        before = snapshot(two)
        for command in (ResolveDecision(0, 1, ()), ResolveDecision(0, 2, ()), EndTurn(0), EndTurn(1)):
            with self.subTest(command=command):
                self.assertEqual(command_outcome(two, command)[0][:2], ("UnsupportedError", FC1))
                self.assertEqual(snapshot(two), before)
        host = L.ActionHost.from_state(two)
        self.assertEqual([c for c in host.session(0).candidates()["candidates"]], [])
        self.assertEqual([c for c in host.session(1).candidates()["candidates"]], [])


class KeptTest(unittest.TestCase):
    def test_zero_answer_is_still_gs1(self):
        asked = case_state("one_short")
        before = snapshot(asked)
        self.assertEqual(command_outcome(asked, ResolveDecision(0, asked.decision.id, ()))[0][:2], ("UnsupportedError", GS1))
        self.assertEqual(snapshot(asked), before)

    def test_other_fc1_unchanged(self):
        self.assertEqual(command_outcome(belly_drum([G] * 7 + [P] * 3), UseAttack(0, 0))[0][:2], ("UnsupportedError", FC1))  # はらだいこ（宣言の前）
        from tests.test_deck_content_prechecks_v0_147 import state_of
        lucky = with_coin_results(state_of({"active": attacker(LUCKY, 0), "deck": [P] * 10, "prizes": [P] * 6, "hand": [P]}), TAILS)
        self.assertEqual(command_outcome(lucky, UseAttack(0, 0))[0][:2], ("UnsupportedError", FC1))  # ラッキーたまごの「うら」で手札 1 枚


class DocumentTest(unittest.TestCase):
    def test_document_and_numbers(self):
        text = (ROOT / "docs" / "stated-cards-short-w44-v0.252.md").read_text(encoding="utf-8")
        raw = (ROOT / "docs" / "stated-cards-short-w44-v0.252.json").read_text(encoding="utf-8")
        for phrase in ("ReturnHandThenRevealEnergy.resume", "reveal_basic_energy_from_deck", "HIDDEN_COUNT_ELEMENTS", "check_quantity", "cfec7b8", "cdaa9ef", "b8643d8",
                       "vai-fc1w44-run", "C72 対 W44", "C95 対 W44", "UQ-STATED-COUNT-SHORT", "468 件", "問題は 0", "GS1"):
            self.assertIn(phrase, text)
        data = json.loads(raw)
        self.assertEqual(data["engine_version"], "0.252.0")
        self.assertEqual(data["total"], {"games": 2, "reached_first_fc1_decision": 2, "accepted_at_first_fc1_decision": 2, "fc1_rejections": {"audit": 42, "rerun": 0},
                                         "rerun_halted_by_fc1": 0, "rerun_ended_by_game_over": 2})
        for g in data["games"]:
            first = g["first_rejection"]
            self.assertEqual((first["card"], first["attack"], first["decision_kind"]), ("PMCG6-046", "てじな", "hand_to_deck"))
            self.assertTrue(first["rejected_answer"]["actually_enough"])
            self.assertTrue(all(v["actually_enough"] == v["answers"] for v in first["answers_by_size"].values()))
            self.assertEqual((g["rerun"]["first_fc1_answer_outcome"], g["rerun"]["fc1_rejections"], g["rerun"]["end"]["termination"]), ("accepted", 0, "game_over"))
        self.assertEqual(data["distribution"]["check_distribution"], {"exit": 0, "required": 62, "problems": 0})
        for t in (text, raw):
            self.assertNotRegex(t, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
            self.assertNotIn("\r", t)
            self.assertNotIn("は変わらない", t)


if __name__ == "__main__":
    unittest.main()
