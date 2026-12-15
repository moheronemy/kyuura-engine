"""検証用 AI の試験の方策 rules-v11 のテスト（docs/vai-lb1-turn-memory-v0.250.md）。

rules-v11 は rules-v10 に、submit の拒否のうち公開の結果が未裁定・continuable で diagnostic_id が表のコード（UNRESOLVED_LEGEND_BODY_TRAINER_TARGET。LB1）のものを、
同じ主体・同じ番の (コード, 同じカード・同じ使い方, 保護対象のバトル場のポケモン) と守りの公開の値で記録し、盤面が変わっても同じ組に戻ったときは送る前に
作れる入力から除く規則を加える。構築盤面（エンジンの状態から始める ``FixtureRunner``）で次を確かめる。

- 拒否のあと、にげるエネルギー 0 の「にげる」で別の［でんせつのからだ］のポケモンへ入れかわり、また同じ保護対象へ戻ると、同じカードを送らない
  （同じ番の LB1 の拒否は (カード, 保護対象) ごとに 1 回まで）。rules-v10 は同じ盤面で送り直す。最初の抑止までの試みの列は rules-v10 と同じ
- 保護対象でないバトル場のポケモン（コラッタ）へ入れかわると、同じカードを送り、受理される（別の対象には使える）
- 同じカードの別の写しは同じ使い方として抑え、別のカード・別の対象の入力は残す（方策の単体の試験）
- 守りが無効になる（ベトベトンの［かがくへんかガス］が場に出る）と、同じ保護対象でも評価し直し、送って受理される
- 番が変わると記憶を消し、同じ保護対象へのカードを評価し直す（もう一度送って拒否される）
- 他の拒否コード（RB3）は記録せず、rules-v9・rules-v10 の同じ局面の記憶だけ。拒否のない局・RB3 の局の試みの列は rules-v10 と同じ
- 抑止の件数は実際の拒否の件数と分けて数える
"""

from __future__ import annotations

import dataclasses
import json
import unittest
from pathlib import Path

from kyuura_engine import conventions as C
from tests.helpers import build_test_state
from tests.test_verification_ai_rules_v9 import B1 as RB3_BOARD, B3 as RB3_ACCEPT_BOARD, run_board as run_rb3_board
from tools.verification_ai import batch as B
from tools.verification_ai import records as R
from tools.verification_ai import runner as V
from tools.verification_ai.fixtures_observe import FixtureRunner
from tools.verification_ai.policies import (RULES11_DISTRIBUTION, RULES11_VERSION, TURN_MEMORY_CODES, TURN_REFUSAL_MEMORY, BasicMovesProgressRulePolicy,
                                            TurnRefusalMemoryRulePolicy, protected_target, usage_key)

ENTEI, RAIKOU, RATTATA, GRIMER, MUK = "PF3-005", "PF3-004", "PMCG1-060", "PMCG3-003", "PMCG3-007"
SWITCH, PLUS, BUL, F = "PMCG1-073", "PMCG1-081", "PMCG1-001", "PMCG1-102"
LB1 = "UNRESOLVED_LEGEND_BODY_TRAINER_TARGET"


def board_state(seat0, seat1):
    s = build_test_state([seat0, seat1], turn_number=7)
    return dataclasses.replace(s, conventions=C.registered_identity(C.parse_key("CS-KYUURA-PLAY-TR8@1")))


def side(active, bench=(), hand=()):
    return {"active": active, "bench": list(bench), "hand": list(hand), "deck": [F] * 10, "prizes": 6}


OPPONENT = side({"card": BUL}, [{"card": BUL}])
RETURN = (side({"card": ENTEI}, [{"card": RAIKOU}], hand=[SWITCH, PLUS]), OPPONENT)  # にげる 0 の［でんせつのからだ］2 匹で行き来する
OTHER = (side({"card": ENTEI}, [{"card": RATTATA}], hand=[SWITCH, PLUS]), OPPONENT)  # にげる 0 で保護対象でないコラッタへ入れかわれる
GAS = (side({"card": ENTEI}, [{"card": GRIMER}], hand=[SWITCH, MUK]), OPPONENT)  # ベトベターをベトベトンに進化させると守りが消える
NEXT = (side({"card": ENTEI}, hand=[PLUS, PLUS]), OPPONENT)  # ベンチなし: 1 番目と次の自分の番で同じ保護対象


def run_board(spec, version, seed=1, until=None, wrap=None, limits=None):
    cfg = V.Config(policy="rules", rules_version=version, policy_seed=seed, host_seed=seed, profile="deep",
                   limits=limits or V.Limits(operations=200, accepted=100, turns=2, seconds=60.0), run_id=f"t11-{version}-{seed}")
    runner = FixtureRunner(board_state(*spec), cfg, until=until or (lambda r, e: r.game.state.current_player != 0),
                           **({"wrap_endpoint": wrap} if wrap else {}))
    return runner.run()


def attempts(result, actor=0):
    return [e for e in result["trace"] if e.get("type") == "attempt" and e.get("actor") == actor]


def outcome(e):
    return (e.get("submit") or {}).get("outcome")


def cards_of(e):
    return [m["option"].get("card_id") for m in e.get("meaning") or [] if "option" in m and m["option"].get("card_id")]


def lb1(e):
    return outcome(e) == "rejected" and (e["submit"].get("result") or {}).get("diagnostic_id") == LB1


def counts(result, actor="0"):
    return result["policies"][actor]["loop"]["counts"]


def first_suppression(result):
    """rules-v11 の最初の抑止（turn_memory の suppressed）の試みの、全主体の試みの中の位置（なければ None）。"""
    all_attempts = [x for x in result["trace"] if x.get("type") == "attempt"]
    return next((i for i, x in enumerate(all_attempts) if (x.get("turn_memory") or {}).get("result") == "suppressed"), None)


class ReturnTest(unittest.TestCase):
    """拒否のあと「にげる」で別の保護対象へ入れかわり、同じ保護対象へ戻ると、同じカードを送らない。"""

    def test_one_refusal_per_card_and_target_in_v11(self):
        suppressed_seeds = 0
        for seed in (1, 2, 3, 4):
            v11 = run_board(RETURN, 11, seed)
            a = attempts(v11)
            refused = [e for e in a if outcome(e) == "rejected"]
            self.assertTrue(refused and all(lb1(e) for e in refused), seed)
            keys = [(tuple(cards_of(e)), tuple(map(tuple, e["turn_memory_refusal"]["protected"]))) for e in refused]
            self.assertEqual(len(keys), len(set(keys)), (seed, keys))  # 同じカード・同じ保護対象の拒否は 1 回まで
            self.assertTrue(all(e["turn_memory_refusal"]["result"] == "recorded" for e in refused), seed)
            builds = [e["turn_memory"] for e in a if e.get("turn_memory")]
            c = counts(v11)
            self.assertEqual(c.get("turn_memory_recorded", 0), len(refused), seed)  # 記録は実際の拒否だけ
            self.assertEqual(c.get("turn_memory_suppressed_inputs", 0), sum(b.get("suppressed", 0) for b in builds), seed)
            self.assertEqual(c.get("turn_memory_suppressed_builds", 0), sum(1 for b in builds if b.get("result") == "suppressed"), seed)
            self.assertEqual(c.get("turn_memory_candidate_excluded", 0), sum(1 for e in a if e["build"] == "refused_inputs_all" and (e.get("turn_memory") or {}).get("suppressed")), seed)
            suppressed_seeds += any(b.get("result") == "suppressed" for b in builds)
            self.assertEqual((v11["termination"]["class"], v11["anomalies"]), ("script_complete", []), seed)
            self.assertEqual(a[-1]["candidate"]["kind"], "end_turn", seed)
        self.assertEqual(suppressed_seeds, 4)

    def test_v10_resends_and_shares_the_prefix(self):
        for seed in (1, 2, 3, 4):
            v10, v11 = run_board(RETURN, 10, seed), run_board(RETURN, 11, seed)
            r10 = sum(1 for e in attempts(v10) if lb1(e))
            r11 = sum(1 for e in attempts(v11) if lb1(e))
            self.assertGreater(r10, r11, seed)
            self.assertTrue(all("turn_memory" not in e and "turn_memory_refusal" not in e for e in attempts(v10)), seed)  # rules-v10 の試みの行は今までの形
            k = first_suppression(v11)
            self.assertIsNotNone(k, seed)
            self.assertEqual(R.action_sequence(v10["trace"])[:k], R.action_sequence(v11["trace"])[:k], seed)  # 最初の抑止までの試みの列は rules-v10 と同じ


class OtherTargetTest(unittest.TestCase):
    """保護対象でないバトル場のポケモンへ入れかわると、同じカードを送って受理される。"""

    def test_same_card_on_another_target(self):
        hits = 0
        for seed in range(1, 9):
            a = attempts(run_board(OTHER, 11, seed))
            refused = {cards_of(e)[0] for e in a if lb1(e)}
            later = [e for e in a if e["candidate"]["kind"] == "play_trainer" and outcome(e) == "accepted" and cards_of(e)[0] in refused]
            for e in later:
                self.assertEqual(e["turn_memory"]["result"], "no_match", seed)
                self.assertGreaterEqual(e["turn_memory"]["other_target"], 1, seed)
            hits += bool(later)
        self.assertGreater(hits, 0)


def hide_until_refusal(kinds, always_hidden=("retreat",)):
    """試験の中だけ: 主体 0 の候補の応答を、最初の拒否まで ``kinds`` に絞り（拒否より前に進化を選ばせない）、``always_hidden`` をずっと外す
    （にげるで保護対象が入れかわらない、同じ保護対象の評価し直しだけを見る）。"""
    seen = {"refused": False}

    def wrap(actor, endpoint):
        class Wrapped:
            def handle(self, req):
                out = endpoint.handle(req)
                if req.get("type") == "submit" and out.get("outcome") == "rejected":
                    seen["refused"] = True
                if actor == 0 and req.get("type") == "candidates" and out.get("ok"):
                    out["response"]["candidates"] = [c for c in out["response"]["candidates"]
                                                     if c["kind"] not in always_hidden and (seen["refused"] or c["kind"] in kinds)]
                return out
        return Wrapped()
    return wrap


class DefenseInvalidTest(unittest.TestCase):
    """守りが無効になる（かがくへんかガスが場に出る）と、同じ保護対象でも評価し直す。"""

    def test_reevaluated_after_toxic_gas(self):
        for seed in (1, 2, 3, 4):
            v11 = run_board(GAS, 11, seed, wrap=hide_until_refusal(("play_trainer", "end_turn")))
            a = attempts(v11)
            sent = [(e["candidate"]["kind"], cards_of(e)[:1], outcome(e)) for e in a if outcome(e)]
            self.assertEqual(sent[0], ("play_trainer", [SWITCH], "rejected"), seed)
            self.assertEqual(a[0]["turn_memory_refusal"]["protected"], [[0, a[0]["turn_memory_refusal"]["protected"][0][1]]], seed)
            evolved = next(i for i, x in enumerate(sent) if x[0] == "evolve")
            self.assertEqual(sent[evolved], ("evolve", [MUK], "accepted"), seed)
            switch = next(e for e in a if cards_of(e)[:1] == [SWITCH] and outcome(e) == "accepted")
            self.assertEqual((switch["turn_memory"]["result"], switch["turn_memory"]["context_changed"], switch["turn_memory"]["suppressed"]),
                             ("no_match", 1, 0), seed)
            self.assertEqual(sum(1 for e in a if lb1(e)), 1, seed)
            self.assertEqual(counts(v11).get("turn_memory_context_changed"), 1, seed)


class NextTurnTest(unittest.TestCase):
    """番が変わると記憶を消し、同じ保護対象へのカードを評価し直す。同じカードの別の写しは同じ番では送らない。"""

    def test_cleared_on_turn_change(self):
        for seed in (1, 2):
            result = run_board(NEXT, 11, seed, until=lambda r, e: r.game.state.turn_number >= 10,
                               limits=V.Limits(operations=200, accepted=100, turns=4, seconds=60.0))
            a = attempts(result)
            refused = [e for e in a if lb1(e)]
            turns = [tuple(e["turn"]) for e in refused]
            self.assertEqual(len(turns), 2, (seed, turns))  # 2 枚のプラスパワーは同じ番に 1 回だけ。次の自分の番にもう一度
            self.assertNotEqual(turns[0], turns[1], seed)
            self.assertTrue(all(e["turn_memory_refusal"]["result"] == "recorded" for e in refused), seed)
            c = counts(result)
            self.assertEqual(c.get("turn_memory_cleared"), 1, seed)
            self.assertGreaterEqual(c.get("turn_memory_suppressed_inputs", 0), 1, seed)  # 別の写しを抑えた
            v10 = attempts(run_board(NEXT, 10, seed, until=lambda r, e: r.game.state.turn_number >= 10,
                                     limits=V.Limits(operations=200, accepted=100, turns=4, seconds=60.0)))
            self.assertEqual(sum(1 for e in v10 if lb1(e)), 4, seed)  # rules-v10 は同じ番に 2 枚とも送る（同じ局面の記憶は手札のカードの番号で分かれる）


class OtherCodeTest(unittest.TestCase):
    """他の拒否コード（RB3）は記録せず、試みの列は rules-v10 と同じ。"""

    def test_rb3_not_recorded_and_same_sequence(self):
        for spec in (RB3_BOARD, RB3_ACCEPT_BOARD):
            for seed in (1, 2, 3):
                _r, v10 = run_rb3_board(spec, 10, seed)
                _r, v11 = run_rb3_board(spec, 11, seed)
                self.assertEqual(R.action_sequence(v10["trace"]), R.action_sequence(v11["trace"]), seed)
                refused = [e for e in attempts(v11) if outcome(e) == "rejected"]
                self.assertTrue(refused, seed)
                for e in refused:
                    self.assertEqual(e["turn_memory_refusal"], {"result": "not_recorded", "code": "UNRESOLVED_RAINBOW_AS_BASIC_ENERGY_CARD"})
                    self.assertIn("refused_input", e)  # rules-v9 の同じ局面の記憶はそのまま
                self.assertEqual(counts(v11).get("turn_memory_recorded", 0), 0)

    def test_no_refusal_board_same_as_v10(self):
        board = (side({"card": RATTATA}, [{"card": BUL}], hand=[PLUS]), OPPONENT)
        for seed in (1, 2, 3):
            self.assertEqual(R.action_sequence(run_board(board, 10, seed)["trace"]), R.action_sequence(run_board(board, 11, seed)["trace"]), seed)


def view(actives, others=(), trainer_effects=()):
    """方策の単体の試験の観測: actives は持ち主ごとの (pokemon_id, card_id, 特殊能力の名前の並び)。"""
    players = []
    for owner, (pid, card, powers) in enumerate(actives):
        bench = [{"pokemon_id": 50 + i, "card_id": c, "powers": [{"card_id": c, "power_index": 0, "name_ja": n}]} for i, (o, c, n) in enumerate(others) if o == owner]
        players.append({"active": {"pokemon_id": pid, "card_id": card, "form": {"card_id": card}, "special_conditions": [],
                                   "powers": [{"card": 900 + pid, "card_id": card, "power_index": 0, "name_ja": n} for n in powers]}, "bench": bench})
    return {"status": {"segment": 0}, "observation": {"turn": 7, "players": players, "trainer_effects": list(trainer_effects), "trainer_locks": [], "stadium": None}}


TRAINER = {"id": "c3", "kind": "play_trainer", "input_stages": [{"stage": 1, "input": "choose_option"}], "processability": "may_stop_later"}


def meaning(card, card_id, target=None):
    out = [{"stage": 1, "option": {"card": card, "card_id": card_id, "eligible": True}}]
    if target is not None:
        out.append({"stage": 2, "option": {"pokemon_id": target, "card": 70 + target, "card_id": ENTEI}})
    return out


def refused(policy, m, code=LB1, category="unresolved_ruling", continuable=True):
    return policy.turn_input_refused(TRAINER, m, {"diagnostic_id": code, "category": category, "continuable": continuable})


class PolicyUnitTest(unittest.TestCase):
    LB_VIEW = view([(1, ENTEI, ["でんせつのからだ"]), (2, BUL, [])])

    def fresh(self, v=None):
        p = TurnRefusalMemoryRulePolicy("s")
        p.observe_view(v or self.LB_VIEW, 0)
        return p

    def test_same_card_other_copy_suppressed_other_inputs_kept(self):
        p = self.fresh()
        self.assertEqual(refused(p, meaning(10, SWITCH, target=1))["result"], "recorded")
        tuples = [(["o1"], meaning(11, SWITCH, target=1), "copy"), (["o2"], meaning(10, SWITCH, target=2), "other_target"),
                  (["o3"], meaning(12, PLUS, target=1), "other_card")]
        self.assertTrue(p.turn_memory_active(TRAINER))
        self.assertEqual(p.turn_memory_signatures(TRAINER, tuples, None), frozenset({"copy"}))
        self.assertEqual((p.last_turn_memory["buildable"], p.last_turn_memory["suppressed"], p.last_turn_memory["suppressed_cards"]), (3, 1, [SWITCH]))
        self.assertEqual(usage_key(TRAINER, meaning(10, SWITCH)), usage_key(TRAINER, meaning(11, SWITCH)))
        self.assertNotEqual(usage_key(TRAINER, meaning(10, SWITCH)), usage_key(TRAINER, meaning(10, PLUS)))
        self.assertFalse(p.turn_memory_active({"kind": "retreat"}))

    def test_target_and_context(self):
        p = self.fresh()
        refused(p, meaning(10, SWITCH))
        tuples = [(["o1"], meaning(10, SWITCH), "s")]
        p.observe_view(view([(3, RAIKOU, ["でんせつのからだ"]), (2, BUL, [])]), 1)  # 別の保護対象
        self.assertEqual((p.turn_memory_signatures(TRAINER, tuples, None), p.last_turn_memory["other_target"]), (frozenset(), 1))
        p.observe_view(view([(5, RATTATA, []), (2, BUL, [])]), 2)  # 保護対象なし
        self.assertEqual(p.turn_memory_signatures(TRAINER, tuples, None), frozenset())
        p.observe_view(self.LB_VIEW, 3)  # 同じ保護対象・同じ守りの値に戻る
        self.assertEqual(p.turn_memory_signatures(TRAINER, tuples, None), frozenset({"s"}))
        p.observe_view(view([(1, ENTEI, ["でんせつのからだ"]), (2, BUL, [])], others=[(1, MUK, "かがくへんかガス")]), 4)  # ほかのポケモンの特殊能力が変わった
        self.assertEqual((p.turn_memory_signatures(TRAINER, tuples, None), p.last_turn_memory["context_changed"]), (frozenset(), 1))
        p.observe_view(view([(1, ENTEI, ["でんせつのからだ"]), (2, BUL, [])], trainer_effects=[{"kind": "x", "player": 1}]), 5)  # トレーナーの効果が変わった
        self.assertEqual(p.turn_memory_signatures(TRAINER, tuples, None), frozenset())
        self.assertEqual(p.turn_memory_signatures(TRAINER, None, "TupleLimit"), frozenset())
        self.assertEqual(p.last_turn_memory["result"], "not_applied:TupleLimit")

    def test_not_recorded_cases_and_turn_reset(self):
        p = self.fresh()
        self.assertEqual(refused(p, meaning(10, SWITCH), code="UNRESOLVED_RAINBOW_AS_BASIC_ENERGY_CARD")["result"], "not_recorded")
        self.assertEqual(refused(p, meaning(10, SWITCH), continuable=False)["result"], "not_recorded")
        self.assertEqual(refused(p, meaning(10, SWITCH), category="engine_unsupported")["result"], "not_recorded")
        self.assertEqual(refused(p, [])["result"], "not_recorded:no_inputs")
        q = self.fresh(view([(5, RATTATA, []), (2, BUL, [])]))
        self.assertEqual(refused(q, meaning(10, SWITCH))["result"], "unidentified")  # 守る特殊能力のバトル場のポケモンがない
        self.assertFalse(q.turn_memory_active(TRAINER))
        refused(p, meaning(10, SWITCH))
        later = view([(1, ENTEI, ["でんせつのからだ"]), (2, BUL, [])])
        later["observation"]["turn"] = 9
        p.observe_view(later, 9)
        self.assertFalse(p.turn_memory_active(TRAINER))
        self.assertEqual(p.loop_counts["turn_memory_cleared"], 1)
        self.assertEqual(protected_target(self.LB_VIEW, "でんせつのからだ"), ((0, 1),))
        both = view([(1, ENTEI, ["でんせつのからだ"]), (4, RAIKOU, ["でんせつのからだ"])])
        self.assertEqual(protected_target(both, "でんせつのからだ"), ((0, 1), (1, 4)))


class WiringTest(unittest.TestCase):
    def test_policy_identity(self):
        p = TurnRefusalMemoryRulePolicy("s")
        self.assertEqual((p.version, p.distribution, RULES11_VERSION), (11, RULES11_DISTRIBUTION, 11))
        self.assertIs(p.turn_refusal_memory, TURN_REFUSAL_MEMORY)
        self.assertEqual(TURN_MEMORY_CODES, {LB1: "でんせつのからだ"})
        self.assertTrue(TurnRefusalMemoryRulePolicy.progress_basic_moves_only)  # rules-v10 の規則はそのまま
        summary = p.loop_summary()
        for key in ("turn_refusal_memory", "energy_trans_basic_moves", "refused_input_avoidance"):
            self.assertIn(key, summary)
        self.assertFalse(hasattr(BasicMovesProgressRulePolicy("s"), "turn_input_refused"))

    def test_mode_and_factory(self):
        self.assertEqual(B.MODES["rules-v11"], {"policy": "rules", "rules_version": 11, "repeat_threshold": 2})
        self.assertEqual(B.MODES["rules-v10"], {"policy": "rules", "rules_version": 10, "repeat_threshold": 2})
        self.assertEqual(B.TOOL_VERSION, 25)  # 25: rules-v14（旧の期待は 24）。 24: rules-v13（旧の期待は 23）。 23: rules-v12（旧の期待は 22）
        config = V.Config(policy="rules", rules_version=11, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertIsInstance(V.make_policies(config)[0], TurnRefusalMemoryRulePolicy)
        config10 = V.Config(policy="rules", rules_version=10, repeat_threshold=2, policy_seed=1, host_seed=1, game_seed=1)
        self.assertNotIsInstance(V.make_policies(config10)[0], TurnRefusalMemoryRulePolicy)


class DocumentTest(unittest.TestCase):
    def test_document_and_numbers(self):
        docs = Path(__file__).resolve().parent.parent / "docs"
        text = (docs / "vai-lb1-turn-memory-v0.250.md").read_text(encoding="utf-8")
        raw = (docs / "vai-lb1-turn-memory-v0.250.json").read_text(encoding="utf-8")
        for phrase in ("TurnRefusalMemoryRulePolicy", "TURN_MEMORY_CODES", "usage_key", "protected_target", "protection_context", "context_changed",
                       "rules-v11", "TOOL_VERSION` 22", "281025d", "727b3e3", "vai-lb1v11-run", "1,683", "2,144"):
            self.assertIn(phrase, text)
        data = json.loads(raw)
        self.assertEqual((data["tool_version"], data["mode"]["rules_version"], data["total"]["games"]), (22, RULES11_VERSION, 3))  # rules-v11 の記録は TOOL_VERSION 22 の道具（v0.254 の rules-v12 で 23 になった）
        self.assertEqual(data["mode"]["name"], "rules-v11")
        self.assertEqual({k: v for k, v in data["mode"].items() if k != "name"}, B.MODES["rules-v11"])
        total = data["total"]
        self.assertEqual(total["whole_game_lb1_sent"], {"rules_v10": 991, "rules_v11": 418})
        self.assertEqual(total["same_target_resends_rules_v11"], total["same_target_resends_after_context_change_rules_v11"])
        for g in data["games"]:
            d = g["divergence"]
            self.assertEqual(g["same_board_prefix"]["rules_v10"]["lb1_sent"], g["same_board_prefix"]["rules_v11"]["lb1_sent"])
            self.assertTrue(d["rules_v10_at_divergence"]["lb1"])
            self.assertEqual(d["rules_v11_at_divergence"]["turn_memory"]["result"], "suppressed")
            self.assertEqual(g["whole_game"]["rules_v11"]["turn_memory"]["unidentified"], 0)
        self.assertEqual(sum(g["whole_game"]["rules_v10"]["lb1_sent"] for g in data["games"]), total["whole_game_lb1_sent"]["rules_v10"])
        for t in (text, raw):
            self.assertNotRegex(t, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
            self.assertNotIn("\r", t)
            self.assertNotIn("は変わらない", t)


if __name__ == "__main__":
    unittest.main()
