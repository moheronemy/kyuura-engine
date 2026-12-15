"""検証用 AI の試験の方策 rules-v14 のテスト（docs/retreat-repeat-rules-v14-v0.254.md）。

rules-v14 は rules-v13 に、本人の番に、コスト 0・トラッシュなしで配置だけを変える「にげる」が受理され、受理のあとの本人の観測が配置を除いて
受理の前と同じだったら、その番の残りで、配置だけと確かめられる「にげる」の入力を番を終えるより後ろに回す規則を加える。構築盤面（``FixtureRunner``。
エンジンの状態から始める）と、方策の単体で次を確かめる。

- 2 匹の入れ替え・6 匹の回転: 「にげる」は番に 1 回だけ受理され、そのあと番を終える。rules-v13 は同じ番に何回も「にげる」を受理する
- 特殊状態（どく）・持続効果（ディフェンダーなどではなく、ダメージを受けない効果）が消える「にげる」は引き金にならず、従来の順位のまま
- トラッシュを伴う「にげる」（にげるエネルギー 1）: 試みの列は rules-v13 と同じ
- 同じ候補に複数の入力: 配置だけと確かめられる入力だけを除き、ほかの入力（ついているトレーナーのある控えへの入れ替え）は従来の順位で選べる
- 番が変われば引き金を消し、次の自分の番の最初の「にげる」は従来の順位
- 順位 7 しか残らないときは選ばれ、入力を制限しない
"""

from __future__ import annotations

import copy
import json
import unittest

from tests.test_verification_ai_rules_v13 import BOARD, F, G, BUL, attempts, board_state, outcome, shape, side
from tools.verification_ai import batch as B
from tools.verification_ai import runner as V
from tools.verification_ai.fixtures_observe import FixtureRunner
from tools.verification_ai.policies import (DEMOTED_RANK, RETREAT_REPEAT_DEFERRAL, RULES14_DISTRIBUTION, RULES14_VERSION, FailedInputRulePolicy,
                                            RetreatRepeatRulePolicy, candidate_identity, layout_signature, retreat_layout_only)

AIPOM, RAIKOU, ENTEI, SUICUNE = "neo1-067", "PF3-004", "PF3-005", "PF3-006"  # どれもにげるエネルギー 0（L117 のポケモン）
DEFENDER = "PMCG1-079"
OPPONENT = side({"card": BUL}, [{"card": BUL}])
SWAP2 = (side({"card": SUICUNE}, [{"card": RAIKOU}]), OPPONENT)  # 監査の最初の反復と同じ形（スイクン・ライコウ）
ENERGIZED_SWAP = (side({"card": SUICUNE, "energy": [F, G]}, [{"card": RAIKOU, "energy": [F]}]), OPPONENT)  # 費用 0 でエネルギーがついている（監査の終盤の形）
ROTATE6 = (side({"card": RAIKOU}, [{"card": ENTEI}, {"card": SUICUNE}, {"card": AIPOM}, {"card": AIPOM}, {"card": RAIKOU}]), OPPONENT)
POISONED = (side({"card": AIPOM, "poison": 10}, [{"card": RAIKOU}]), OPPONENT)
PROTECTED = (side({"card": AIPOM, "prevent_damage": 7}, [{"card": RAIKOU}]), OPPONENT)
MIXED = (side({"card": SUICUNE}, [{"card": RAIKOU}, {"card": AIPOM, "trainers": [(DEFENDER, 8)]}]), OPPONENT)


def run_board(spec, version, seed=1, turns=1, accepted=150):
    cfg = V.Config(policy="rules", rules_version=version, policy_seed=seed, host_seed=seed, profile="deep",
                   limits=V.Limits(operations=600, accepted=accepted, turns=turns + 1, seconds=120.0), run_id=f"t14-{version}-{seed}")
    start = board_state(*spec)
    stop_turn = start.turn_number + 2 * (turns - 1)
    return FixtureRunner(start, cfg, until=lambda r, e: r.game.state.turn_number > stop_turn or
                         (r.game.state.turn_number == stop_turn and r.game.state.current_player != 0)).run()


def accepted(result, kind="retreat", actor=0):
    return [e for e in attempts(result, actor) if e["candidate"]["kind"] == kind and outcome(e) == "accepted"]


def policy_counts(result, actor=0):
    return result["policies"][str(actor)]["loop_summary"]["counts"] if "policies" in result else None


class RetreatRepeatGameTest(unittest.TestCase):
    def test_two_pokemon_swap_once_then_end_turn(self):
        for seed in (1, 2, 3, 4):
            with self.subTest(seed=seed):
                v13, v14 = run_board(SWAP2, 13, seed), run_board(SWAP2, 14, seed)
                self.assertGreaterEqual(len(accepted(v13)), 3)  # rules-v13: 番を終えるより前に「にげる」を何回も受理する
                self.assertEqual(len(accepted(v14)), 1)
                rows = attempts(v14)
                deferred = [e for e in rows if e.get("build") == "retreat_repeat_deferred_all"]
                self.assertEqual(len(deferred), 1)
                self.assertEqual(deferred[0]["retreat_repeat"]["result"], "deferred_all")
                self.assertEqual(deferred[0]["retreat_repeat"]["deferred"], deferred[0]["retreat_repeat"]["buildable"])
                after = rows[rows.index(deferred[0]) + 1]
                self.assertEqual((after["candidate"]["kind"], outcome(after)), ("end_turn", "accepted"))
                self.assertIn("priority6:end_turn", after["candidate_reason"])
                self.assertIn(":retreat_repeat_deferred1", after["candidate_reason"])
                # 最初の「にげる」までの試みの列は rules-v13 と同じ
                first = rows.index(accepted(v14)[0])
                self.assertEqual([shape(e) for e in rows[:first + 1]], [shape(e) for e in attempts(v13)[:first + 1]])

    def test_energy_attached_cost_zero(self):
        for seed in (1, 2):
            with self.subTest(seed=seed):
                v13, v14 = run_board(ENERGIZED_SWAP, 13, seed), run_board(ENERGIZED_SWAP, 14, seed)
                self.assertGreaterEqual(len(accepted(v13)), 3)
                self.assertEqual(len(accepted(v14)), 1)
                self.assertEqual(accepted(v14)[0]["meaning"][1:], [])  # トラッシュしない
                deferred = [e for e in attempts(v14) if e.get("build") == "retreat_repeat_deferred_all"]
                self.assertEqual(len(deferred), 1)

    def test_six_pokemon_rotation(self):
        for seed in (1, 2):
            with self.subTest(seed=seed):
                v13, v14 = run_board(ROTATE6, 13, seed), run_board(ROTATE6, 14, seed)
                self.assertGreaterEqual(len(accepted(v13)), 6)
                self.assertEqual(len(accepted(v14)), 1)
                deferred = [e for e in attempts(v14) if e.get("build") == "retreat_repeat_deferred_all"]
                self.assertEqual([e["retreat_repeat"]["buildable"] for e in deferred], [5])
                self.assertEqual(accepted(v14, "end_turn")[0]["candidate"]["kind"], "end_turn")

    def test_special_condition_cleared_is_not_a_trigger(self):
        v14 = run_board(POISONED, 14, 1)
        retreats = accepted(v14)
        self.assertEqual(len(retreats), 2)  # どくが消える 1 回目は引き金にならず、配置だけの 2 回目が引き金
        first, second = retreats
        self.assertNotIn("retreat_repeat", first)
        self.assertNotIn("retreat_repeat", second)
        self.assertEqual(second["episode"], first["episode"] + 1)
        deferred = [e for e in attempts(v14) if e.get("build") == "retreat_repeat_deferred_all"]
        self.assertEqual(len(deferred), 1)
        self.assertGreater(attempts(v14).index(deferred[0]), attempts(v14).index(second))

    def test_persistent_effect_cleared_is_not_a_trigger(self):
        v14 = run_board(PROTECTED, 14, 1)
        self.assertEqual(len(accepted(v14)), 2)
        self.assertEqual(len([e for e in attempts(v14) if e.get("build") == "retreat_repeat_deferred_all"]), 1)

    def test_discarding_retreat_keeps_rules_v13_sequence(self):
        for seed in (1, 2, 3, 4):
            with self.subTest(seed=seed):
                v13, v14 = run_board(BOARD, 13, seed), run_board(BOARD, 14, seed)
                self.assertEqual([shape(e) for e in attempts(v14)], [shape(e) for e in attempts(v13)])
                self.assertEqual([e["candidate_reason"] for e in attempts(v14)], [e["candidate_reason"] for e in attempts(v13)])
                self.assertFalse(any("retreat_repeat" in e for e in attempts(v14)))

    def test_only_layout_only_inputs_of_a_candidate_are_deferred(self):
        found = 0
        for seed in (1, 2, 3, 4, 5, 6):
            v14 = run_board(MIXED, 14, seed)
            for e in attempts(v14):
                record = e.get("retreat_repeat")
                if not record or record.get("result") != "deferred":
                    continue
                found += 1
                self.assertEqual((record["buildable"], record["deferred"], record["kept"]), (2, 1, 1))
                self.assertEqual(record["kept_reasons"], {"incoming_trainers": 1})
                self.assertIn(e["build"], ("ok", "suppressed_by_policy"))  # 残った入力は rules-v2 の反復の抑止をそのまま受ける
                target = [m["option"] for m in e["meaning"] if m["stage"] == 1][0]
                self.assertEqual(target["card_id"], AIPOM)  # ディフェンダーのついた控えへの入れ替えだけが残る
                self.assertIn("priority5:retreat", e["candidate_reason"])
        self.assertGreater(found, 0)

    def test_turn_change_resets(self):
        v14 = run_board(SWAP2, 14, 1, turns=2)
        retreats = accepted(v14)
        turns = sorted({tuple(e["turn"]) for e in retreats})
        self.assertEqual(len(turns), 2)  # 2 つの自分の番のそれぞれで最初の「にげる」は受理される
        for t in turns:
            self.assertEqual(len([e for e in retreats if tuple(e["turn"]) == t]), 1)
        armed = [e for e in v14["trace"] if e.get("type") == "episode" and e.get("actor") == 0 and "retreat_repeat_armed" in e]
        self.assertEqual(sorted({tuple(e["retreat_repeat_armed"]["turn"]) for e in armed}), turns)


def _view(active, bench, **field):
    def mon(pid, extra=None):
        return {"pokemon_id": pid, "card_id": AIPOM, "special_conditions": [], "persistent_effects": [], "markers": [], "trainers": [],
                "disguise": None, "damage": 0, **(extra or {})}
    obs = {"viewer": 0, "turn": 7, "players": [{"player": 0, "hand": {"count": 0}, "active": mon(1, active),
                                               "bench": [mon(i + 2, b) for i, b in enumerate(bench)]},
                                              {"player": 1, "active": mon(9), "bench": []}],
           "trainer_effects": [], "color_effects": [], "poison_mists": [], "replacement_poisons": [], "trainer_locks": [], **field}
    return {"ok": True, "viewer": 0, "status": {"segment": 0}, "observation": obs}


STAGES = [{"stage": 1, "role": "new_active", "options": []}, {"stage": 2, "role": "discard", "count": {"min": 0, "max": 0}, "total_units": {"min": 0, "max": 0}}]
COSTLY = [STAGES[0], {"stage": 2, "role": "discard", "count": {"min": 1, "max": 1}, "total_units": {"min": 1, "max": 1}}]
ENERGIZED = [STAGES[0], {"stage": 2, "role": "discard", "count": {"min": 0, "max": 1}, "total_units": {"min": 0, "max": 0}}]  # 費用 0 でエネルギーがついている


def to(pid):
    return [{"stage": 1, "option": {"pokemon": pid}}]


class LayoutOnlyTest(unittest.TestCase):
    def test_layout_only(self):
        self.assertEqual(retreat_layout_only(_view({}, [{}]), STAGES, to(2)), (True, "layout_only"))
        self.assertEqual(retreat_layout_only(_view({}, [{}]), ENERGIZED, to(2)), (True, "layout_only"))

    def test_not_confirmed(self):
        cases = [
            (_view({"special_conditions": ["poison"]}, [{}]), STAGES, to(2), "active_special_conditions"),
            (_view({"persistent_effects": [{"kind": "prevent_damage"}]}, [{}]), STAGES, to(2), "active_persistent_effects"),
            (_view({"markers": ["x"]}, [{}]), STAGES, to(2), "active_markers"),
            (_view({}, [{"trainers": [{"card_id": DEFENDER}]}]), STAGES, to(2), "incoming_trainers"),
            (_view({}, [{"persistent_effects": [{"kind": "x"}]}]), STAGES, to(2), "incoming_persistent_effects"),
            (_view({"disguise": {"card": 1}}, [{}]), STAGES, to(2), "active_disguise"),
            (_view({}, [{}], trainer_effects=[{"kind": "x"}]), STAGES, to(2), "field_trainer_effects"),
            (_view({}, [{}]), COSTLY, to(2), "retreat_cost"),
            (_view({}, [{}]), [STAGES[0], {"stage": 2, "role": "discard", "count": {"min": 0, "max": 0}}], to(2), "retreat_cost_unknown"),
            (_view({}, [{}]), STAGES, to(2) + [{"stage": 2, "option": {"card": 5}}], "discard"),
            (_view({}, [{}]), STAGES, to(7), "target_unknown"),
            (_view({}, [{}]), [STAGES[0], {"stage": 2, "role": "other"}], to(2), "stages_unrecognized"),
            ({"ok": False}, STAGES, to(2), "view_unavailable"),
        ]
        for view, stages, meaning, why in cases:
            with self.subTest(why=why):
                self.assertEqual(retreat_layout_only(view, stages, meaning), (False, why))

    def test_layout_signature_ignores_layout_only(self):
        before = _view({}, [{"damage": 10}])
        after = copy.deepcopy(before)
        me = after["observation"]["players"][0]
        me["active"], me["bench"] = me["bench"][0], [me["active"]]
        self.assertEqual(layout_signature(before), layout_signature(after))
        me["bench"][0]["damage"] = 20
        self.assertNotEqual(layout_signature(before), layout_signature(after))
        after2 = copy.deepcopy(before)
        after2["observation"]["players"][0]["hand"]["count"] = 1
        self.assertNotEqual(layout_signature(before), layout_signature(after2))
        self.assertIsNone(layout_signature({"ok": False}))


class PolicyUnitTest(unittest.TestCase):
    RETREAT = {"id": "c2", "kind": "retreat"}
    END = {"id": "c9", "kind": "end_turn"}

    def armed_policy(self):
        p = RetreatRepeatRulePolicy("s")
        view = _view({}, [{}, {"trainers": [{"card_id": DEFENDER}]}])
        p.observe_view(view, 0)
        p.begin_episode()
        p.observe_inputs(self.RETREAT, STAGES, frozenset())
        p.accepted_input(self.RETREAT, to(2), 1)
        swapped = copy.deepcopy(view)
        me = swapped["observation"]["players"][0]
        me["active"], me["bench"][0] = me["bench"][0], me["active"]
        p.observe_view(swapped, 1)
        p.begin_episode()
        return p

    def test_identity(self):
        p = RetreatRepeatRulePolicy("s")
        self.assertEqual((p.version, p.distribution, p.name), (RULES14_VERSION, RULES14_DISTRIBUTION, "rules"))
        self.assertIsInstance(p, FailedInputRulePolicy)
        self.assertEqual(p.loop_summary()["retreat_repeat_deferral"], RETREAT_REPEAT_DEFERRAL)
        self.assertEqual(B.TOOL_VERSION, 25)
        self.assertEqual(B.MODES["rules-v14"], {"policy": "rules", "rules_version": 14, "repeat_threshold": 2})

    def test_armed_and_per_input(self):
        p = self.armed_policy()
        self.assertEqual(p.loop_counts["retreat_repeat_armed"], 1)
        tuples = [(["o1"], to(1), "sig-a"), (["o2"], to(3), "sig-b")]  # 1: 前のバトル場（配置だけ）、3: ディフェンダーのついた控え
        self.assertEqual(p.retreat_repeat_signatures(self.RETREAT, STAGES, tuples, None), frozenset({"sig-a"}))
        self.assertEqual(p.last_retreat_repeat["kept_reasons"], {"incoming_trainers": 1})
        self.assertEqual(p.retreat_repeat_signatures(self.RETREAT, STAGES, None, "tuple_limit"), frozenset())
        self.assertEqual(p.last_retreat_repeat["result"], "not_applied:tuple_limit")

    def test_not_armed_when_content_changed(self):
        p = RetreatRepeatRulePolicy("s")
        view = _view({}, [{}])
        p.observe_view(view, 0)
        p.begin_episode()
        p.observe_inputs(self.RETREAT, STAGES, frozenset())
        p.accepted_input(self.RETREAT, to(2), 1)
        changed = copy.deepcopy(view)
        changed["observation"]["players"][0]["hand"]["count"] = 3
        p.observe_view(changed, 1)
        self.assertEqual(p.loop_counts["retreat_repeat_unverified:content_changed"], 1)
        self.assertEqual(p.retreat_repeat_signatures(self.RETREAT, STAGES, [(["o1"], to(2), "s")], None), frozenset())
        self.assertIsNone(p.last_retreat_repeat)

    def test_rank_and_no_alternative(self):
        p = self.armed_policy()
        p.retreat_repeat_signatures(self.RETREAT, STAGES, [(["o1"], to(1), "sig-a")], None)
        p.mark_retreat_deferred_all(self.RETREAT)
        index, reason = p.choose("candidate", [self.RETREAT, self.END], {})
        self.assertEqual((index, reason.split(":")[1:3]), (1, ["priority6", "end_turn"]))
        index, reason = p.choose("candidate", [self.RETREAT], {})
        self.assertEqual(index, 0)
        self.assertIn(f"priority{DEMOTED_RANK}", reason)
        self.assertTrue(reason.endswith(":retreat_repeat_no_alternative"))
        self.assertEqual(p.retreat_repeat_signatures(self.RETREAT, STAGES, [(["o1"], to(1), "sig-a")], None), frozenset())
        self.assertEqual(p.last_retreat_repeat["result"], "lifted_no_alternative")

    def test_turn_change_resets(self):
        p = self.armed_policy()
        nxt = _view({}, [{}, {}])
        nxt["observation"]["turn"] = 9
        p.observe_view(nxt, 5)
        self.assertEqual(p.retreat_repeat_signatures(self.RETREAT, STAGES, [(["o1"], to(2), "s")], None), frozenset())
        self.assertEqual(p.loop_counts["retreat_repeat_turn_resets_armed"], 1)
        self.assertEqual(candidate_identity(self.RETREAT), candidate_identity(dict(self.RETREAT)))


if __name__ == "__main__":
    unittest.main()
