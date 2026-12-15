"""検証用 AI の試験の方策 rules-v12 のテスト（docs/energy-trans-turn-cap-rules-v12-v0.254.md）。

rules-v12 は rules-v11 に、同じ番の本人の［エナジートランス］の受理（持ち主をまたいで合計）が 6 回以上・本人の観測のバトル場のポケモンがねむりかマヒ・
候補の API が示した候補が［エナジートランス］と番を終えることだけ、の 3 つがそろったとき番を終える規則を加える。次を確かめる。

- 構築盤面（マヒのバトル場・控えのフシギバナ 2 匹・手札なし）で、6 回目の受理のあと番を終える。2 匹の受理を合わせて数える。rules-v11 は 6 回を超えて続ける。
  6 回目までの試みの列は rules-v11 と同じ
- 拒否・ほかの操作の受理は数えない。番が変われば 0 に戻す（方策の単体の試験）
- 対照: ほかの候補（トレーナーなど）があるとき・バトル場がねむりでもマヒでもないときは rules-v11 の選択。ワザの費用に向けた連続移動の盤面の試みの列は rules-v11 と同じ
"""

from __future__ import annotations

import dataclasses
import json
import unittest

from kyuura_engine import conventions as C
from tests.helpers import build_test_state
from tools.verification_ai import batch as B
from tools.verification_ai import runner as V
from tools.verification_ai.fixtures_observe import FixtureRunner
from tools.verification_ai.policies import (ENERGY_TRANS_CAP, ENERGY_TRANS_TURN_CAP, RULES12_DISTRIBUTION, RULES12_VERSION, SWAP_CAP,
                                            EnergyTransTurnCapRulePolicy, TurnRefusalMemoryRulePolicy)

VEN, IVY, BUL, G, F, PLUS = "PMCG1-011", "PMCG1-008", "PMCG1-001", "PMCG1-097", "PMCG1-102", "PMCG1-081"
ET = "エナジートランス"


def board_state(seat0, seat1):
    s = build_test_state([seat0, seat1], turn_number=7)
    return dataclasses.replace(s, conventions=C.registered_identity(C.parse_key("CS-KYUURA-PLAY-TR8@1")))


def side(active, bench=(), hand=()):
    return {"active": active, "bench": list(bench), "hand": list(hand), "deck": [F] * 10, "prizes": 6}


def venusaur(energy):
    return {"card": VEN, "evolved_from": [BUL, IVY], "energy": list(energy)}


OPPONENT = side({"card": BUL}, [{"card": BUL}])
# 監査の番 42・50 と同じ形: マヒのバトル場、控えのフシギバナ 2 匹、ほかの控え、手札なし（候補は［エナジートランス］と番を終えることだけ）
PARALYZED = (side({"card": BUL, "paralysis": 6, "energy": [G]}, [venusaur([G, G]), venusaur([G]), {"card": BUL, "energy": [G]}]), OPPONENT)
# 対照: バトル場はマヒでなく、ワザ（フシギダネのやどりぎのタネ・草草）の費用に向けて移せる
ATTACK = (side({"card": BUL}, [venusaur([G, G]), venusaur([G])]), OPPONENT)


def run_board(spec, version, seed=1, limits=None):
    cfg = V.Config(policy="rules", rules_version=version, policy_seed=seed, host_seed=seed, profile="deep",
                   limits=limits or V.Limits(operations=300, accepted=150, turns=2, seconds=60.0), run_id=f"t12-{version}-{seed}")
    return FixtureRunner(board_state(*spec), cfg, until=lambda r, e: r.game.state.current_player != 0).run()


def attempts(result, actor=0):
    return [e for e in result["trace"] if e.get("type") == "attempt" and e.get("actor") == actor]


def accepted(e):
    return (e.get("submit") or {}).get("outcome") == "accepted"


def is_et(e):
    return ((e.get("candidate") or {}).get("power") or {}).get("name_ja") == ET


def shape(e):
    return (e["candidate"].get("kind"), json.dumps(e.get("meaning"), sort_keys=True, ensure_ascii=False), (e.get("submit") or {}).get("outcome"))


class CapTest(unittest.TestCase):
    """マヒのバトル場で候補が［エナジートランス］と番を終えることだけのとき、6 回目の受理のあと番を終える。"""

    def test_ends_turn_after_the_sixth_accept_shared_by_both_holders(self):
        holders_seen = set()
        for seed in (1, 2, 3, 4):
            v12 = run_board(PARALYZED, 12, seed)
            a = attempts(v12)
            ets = [e for e in a if is_et(e) and accepted(e)]
            self.assertEqual(len(ets), ENERGY_TRANS_CAP, seed)
            holders = {e["candidate"]["pokemon"]["pokemon"] for e in ets}
            holders_seen |= holders
            last = a[-1]
            self.assertEqual(last["candidate"]["kind"], "end_turn", seed)
            self.assertTrue(last["candidate_reason"].startswith(f"rule12:et_cap{ENERGY_TRANS_CAP}:end_turn"), (seed, last["candidate_reason"]))
            self.assertEqual(last["et_cap"]["result"], "applied", seed)
            self.assertTrue(accepted(last), seed)
            self.assertEqual((v12["termination"]["class"], v12["anomalies"]), ("script_complete", []), seed)
            c = v12["policies"]["0"]["loop"]["counts"]
            self.assertEqual((c.get("et_cap_accepted_counted"), c.get("et_cap_reached"), c.get("et_cap_check:applied")), (6, 1, 1), seed)
        self.assertEqual(len(holders_seen), 2)  # 2 匹のフシギバナの受理を合わせて数える

    def test_v11_continues_and_shares_the_prefix(self):
        for seed in (1, 2, 3, 4):
            v11, v12 = attempts(run_board(PARALYZED, 11, seed)), attempts(run_board(PARALYZED, 12, seed))
            self.assertGreater(sum(1 for e in v11 if is_et(e) and accepted(e)), ENERGY_TRANS_CAP, seed)
            self.assertTrue(all("et_cap" not in e for e in v11), seed)  # rules-v11 の試みの行は今までの形
            self.assertEqual([shape(e) for e in v12[:-1]], [shape(e) for e in v11[:len(v12) - 1]], seed)  # 番を終えるまでの列は同じ
            self.assertNotEqual(shape(v12[-1]), shape(v11[len(v12) - 1]), seed)  # 最初に分かれるのは 6 回目の受理の次の選択


def view(status=(), turn=7, segment=0):
    me = {"player": 0, "active": {"pokemon_id": 1, "card_id": BUL, "special_conditions": list(status)}, "bench": []}
    return {"ok": True, "type": "view", "viewer": 0, "status": {"segment": segment}, "observation": {"turn": turn, "viewer": 0, "players": [me, {"player": 1}]}}


ET_CAND = {"kind": "use_power", "power": {"name_ja": ET}, "pokemon": {"pokemon": 2}}
ET_CAND2 = {"kind": "use_power", "power": {"name_ja": ET}, "pokemon": {"pokemon": 3}}
END = {"kind": "end_turn"}
TRAINER = {"kind": "play_trainer", "card": {"card": 50, "card_id": PLUS}}
MOVE = [{"stage": 1, "option": {"pokemon": 2}}, {"stage": 2, "option": {"card": 41}}, {"stage": 3, "option": {"pokemon": 3}}]


def choose(p, items):
    return p.choose("candidate", items, {"candidates": {"candidates": items}})


class PolicyUnitTest(unittest.TestCase):
    def policy(self, status=("paralysis",), accepts=6):
        p = EnergyTransTurnCapRulePolicy("s")
        p.observe_view(view(status), 0)
        p.begin_episode()
        for i in range(accepts):
            p.accepted_input(ET_CAND if i % 2 else ET_CAND2, MOVE, i + 1)
        return p

    def test_applies_with_sleep_and_paralysis(self):
        for status in (("paralysis",), ("sleep",)):
            p = self.policy(status)
            self.assertEqual(choose(p, [ET_CAND, END, ET_CAND2]), (1, "rule12:et_cap6:end_turn"), status)

    def test_below_cap_and_refusals_not_counted(self):
        p = self.policy(accepts=5)
        p.accepted_input(END, [], 6)  # ほかの操作の受理は数えない
        p.input_refused(ET_CAND, "sig", {"category": "unresolved_ruling", "continuable": True}, None)  # 拒否は数えない（accepted_input を呼ばない）
        index, reason = choose(p, [ET_CAND, END])
        self.assertFalse(reason.startswith("rule12"), reason)
        self.assertEqual(p.last_et_cap["result"], "below_cap")
        p.accepted_input(ET_CAND, MOVE, 7)
        self.assertEqual(choose(p, [ET_CAND, END])[1], "rule12:et_cap6:end_turn")

    def test_reset_on_turn_change(self):
        p = self.policy()
        p.observe_view(view(("paralysis",), turn=9), 8)
        self.assertEqual(p._et_count, 0)
        self.assertFalse(choose(p, [ET_CAND, END])[1].startswith("rule12"))
        self.assertEqual(p.last_et_cap["result"], "below_cap")

    def test_controls_use_the_rules_v11_choice(self):
        for status, items, why in (((), [ET_CAND, END], "active_not_asleep_or_paralyzed"),
                                   (("confusion",), [ET_CAND, END], "active_not_asleep_or_paralyzed"),
                                   (("paralysis",), [ET_CAND, TRAINER, END], "other_candidates"),
                                   (("paralysis",), [ET_CAND, ET_CAND2], "end_turn_not_choosable")):
            p, q = self.policy(status), TurnRefusalMemoryRulePolicy("s")
            q.observe_view(view(status), 0)
            q.begin_episode()
            for i in range(6):
                q.accepted_input(ET_CAND if i % 2 else ET_CAND2, MOVE, i + 1)
            self.assertEqual(choose(p, items), choose(q, items), (status, why))  # 同じ種の乱数で同じ選択
            self.assertEqual(p.last_et_cap["result"], why)

    def test_presented_candidates_outside_scope_count(self):
        p = self.policy()
        index, reason = p.choose("candidate", [ET_CAND, END], {"candidates": {"candidates": [ET_CAND, END, TRAINER]}})
        self.assertEqual(p.last_et_cap["result"], "other_candidates")
        self.assertFalse(reason.startswith("rule12"))


class ControlBoardTest(unittest.TestCase):
    """バトル場がマヒでない盤面（ワザの費用に向けた連続移動）は、rules-v11 と同じ試みの列。"""

    def test_attack_board_same_as_v11(self):
        tiers = 0
        for seed in (1, 2, 3, 4):
            v11, v12 = attempts(run_board(ATTACK, 11, seed)), attempts(run_board(ATTACK, 12, seed))
            self.assertEqual([shape(e) for e in v12], [shape(e) for e in v11], seed)
            self.assertFalse(any((e.get("et_cap") or {}).get("result") == "applied" for e in v12), seed)
            tiers += sum(1 for e in v12 if is_et(e) and str((e.get("energy_trans_progress") or {}).get("result")).startswith(("tier1", "tier2")))
        self.assertGreater(tiers, 0)  # ワザの費用に向けた移動の評価がはたらいた


class WiringTest(unittest.TestCase):
    def test_policy_identity(self):
        p = EnergyTransTurnCapRulePolicy("s")
        self.assertEqual((p.version, p.distribution, RULES12_VERSION), (12, RULES12_DISTRIBUTION, 12))
        self.assertEqual(p.energy_trans_turn_cap, ENERGY_TRANS_TURN_CAP)
        self.assertEqual(ENERGY_TRANS_CAP, SWAP_CAP)  # 初期値は［ダメージスワップ］の上限に合わせた
        self.assertIn("energy_trans_turn_cap", p.loop_summary())
        self.assertIn("turn_refusal_memory", p.loop_summary())  # rules-v11 の規則はそのまま
        self.assertFalse(hasattr(TurnRefusalMemoryRulePolicy("s"), "et_cap"))

    def test_mode_and_factory(self):
        self.assertEqual(B.MODES["rules-v12"], {"policy": "rules", "rules_version": 12, "repeat_threshold": 2})
        self.assertEqual(B.MODES["rules-v11"], {"policy": "rules", "rules_version": 11, "repeat_threshold": 2})
        self.assertEqual(B.TOOL_VERSION, 25)  # 25: rules-v14（旧の期待は 24）。 24: rules-v13（旧の期待は 23）
        config = V.Config(policy="rules", rules_version=12, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertIsInstance(V.make_policies(config)[0], EnergyTransTurnCapRulePolicy)
        config11 = V.Config(policy="rules", rules_version=11, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertNotIsInstance(V.make_policies(config11)[0], EnergyTransTurnCapRulePolicy)


if __name__ == "__main__":
    unittest.main()
