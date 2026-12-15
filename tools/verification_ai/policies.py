"""戦略（C）。V0 は均等の選び方 1 つだけ（docs/verification-ai-v0.md 3 章）。

方策は、行動生成・ランナーが渡した選べるもの（JSON の値の並び）の中から 1 つの位置を選び、理由のコードを返すだけです。合法性を判定せず、
``kyuura_engine`` を import しません。``context`` は本人向けの JSON の値だけ（観測・API の応答）で、均等の方策は読みません（ルールの方策は V2）。

乱数は方策ごとの ``random.Random``（種は文字列。Python の文字列の種は実行ごとに同じ値になる）で、エンジンの乱数を使いません。
"""

from __future__ import annotations

import copy
import hashlib
import itertools
import json
import random
from collections import Counter
from typing import Any

POLICY_NAME = "uniform"
POLICY_VERSION = 1
# 分布の名前（仕様 3.1 節）。候補を均等に選び、各段で前の段の選び方のもとで契約が許す選べるものを均等に選ぶ。完成した入力の組の均等（uniform-tuple）・
# 全候補の操作の均等（uniform-action）ではない
DISTRIBUTION = "uniform-candidate+uniform-stage"
STAGE = DISTRIBUTION
# V1: 候補は均等に選び、その候補の中で、契約の上で作れる完成した入力の組（上限 4,096）を均等に選ぶ。全候補を通した操作の均等ではない。上限を超えた候補は STAGE に戻す
TUPLE = "uniform-candidate+uniform-tuple"
DISTRIBUTIONS = (STAGE, TUPLE)


class UniformPolicy:
    """渡された並びの位置を均等に選ぶ。``draws`` は乱数を使った回数（記録用）。"""

    name = POLICY_NAME
    version = POLICY_VERSION

    def __init__(self, seed: str, distribution: str = STAGE):
        if distribution not in DISTRIBUTIONS:
            raise ValueError(f"知らない分布 {distribution!r}")
        self.distribution = distribution  # 行動生成がどちらの組み立て方を使うか（選ぶ処理は同じ: 渡された並びの位置を均等に選ぶ）
        self.seed = seed
        self._rng = random.Random(seed)
        self.draws = 0

    def begin_episode(self) -> dict[str, Any]:
        """選択のエピソードの始め（V2）。均等の方策は乱数を使わない（V0・V1 の選び方を変えない）。"""
        return {"mode": "random"}

    def choose(self, purpose: str, items: list[Any], context: dict[str, Any]) -> tuple[int, str]:
        """``items`` の位置を 1 つ選ぶ（``items`` は空でない）。``purpose`` は場面の名前（記録用）。"""
        if not items:
            raise ValueError("選べるものがない場面で方策を呼んだ（行動生成の誤り）")
        self.draws += 1
        return self._rng.randrange(len(items)), f"uniform:{purpose}"


def player_seed(policy_seed: int, player: int) -> str:
    """プレイヤーごとの方策の種。"""
    return f"kyuura-vai-v0:player:{policy_seed}:{player}"


def host_seed(seed: int) -> str:
    """ホストの係（ジャンケンの勝者）の種。プレイヤーの方策とは別の乱数。"""
    return f"kyuura-vai-v0:host:{seed}"


# ---------------------------------------------------------------- V2: ルールの方策と混合の方策（docs/verification-ai-v2.md 2 章・3 章）
#
# どちらも候補の「種類」（API の応答の kind）だけで順位をつける。カード名・カード ID・効果の型・入力の中身は読まない。入力（段の選択）は uniform-stage のまま。
# 合法性は判定しない（範囲・入力の組み立て・check・submit はランナーと行動生成とエンジン）

RULES_NAME = "rules"
RULES_VERSION = 1
RULES_DISTRIBUTION = "rules-v1-candidate+uniform-stage"  # 候補は優先順位（同順位は均等）、入力は段ごとの均等（STAGE と同じ手順）
MIXED_NAME = "mixed"
MIXED_VERSION = 1
MIXED_DISTRIBUTION = "mixed(rules-v1|uniform-candidate)+uniform-stage"
# 番の操作の優先順位（小さいほど先）。表にない種類（準備・ホスト・決定の回答）だけの場面は優先順位を当てはめず、均等に選ぶ（理由 rule:fallback）
PRIORITY = {"play_basic": 1, "evolve": 2, "attach_energy": 3, "use_attack": 4,
            "play_trainer": 5, "use_power": 5, "use_stadium": 5, "retreat": 5, "remove_disguise": 5, "discard_from_play": 5, "reveal_face_down": 5,
            "check_face_up_deck": 5, "end_turn": 6}


# ---------------------------------------------------------------- V2 の補完: 同じ意味の操作と反復の抑制（docs/verification-ai-v2-repeat.md 2 章・3 章）

RULES2_DISTRIBUTION = "rules-v2-candidate+uniform-stage"
REPEAT_THRESHOLD = 2  # 同じ番・同じ主体で同じ鍵の操作が 2 回受理されたら、以後その番では抑える
DEMOTE_AFTER = 2  # 同じエピソードで同じ候補の入力を 2 回抑えたら、その候補を end_turn より後ろ（DEMOTED_RANK）へ下げる
DEMOTED_RANK = 7
EVAL_FIELDS = frozenset({"id", "after", "processability", "reasons", "eligible", "guarantees", "choices_format", "input_stages", "input_disclosure"})
ORDER_FREE = frozenset({"not_significant", "not_applicable"})


def _canon(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _strip(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if k not in EVAL_FIELDS}


def candidate_identity(candidate: dict[str, Any]) -> str:
    """候補の中身から評価の値と番号を除いたもの（同じ状態の中で候補を見分ける。番号 c1… は使わない）。"""
    return _canon(_strip(candidate))


def action_key(actor, candidate: dict[str, Any], stages: list[dict[str, Any]], meaning: list[dict[str, Any]]) -> str:
    """同じ意味の操作の鍵: 主体・種類・候補の対象・入力の意味。評価の値と応答ごとの番号を除く。並びに意味のない段（not_significant・not_applicable）は
    段の中を正準な順に並べかえ、ほかの段は選んだ順のまま。"""
    orders = {s["stage"]: s.get("order") for s in stages}
    by_stage: dict[int, list] = {}
    for m in meaning:
        by_stage.setdefault(m["stage"], []).append({"value": m["value"]} if "value" in m else _strip(m["option"]))
    parts = []
    for number in sorted(by_stage):
        items = by_stage[number]
        if orders.get(number) in ORDER_FREE:
            items = sorted(items, key=_canon)
        parts.append({"stage": number, "items": items})
    return _canon({"actor": actor, "kind": candidate.get("kind"), "candidate": _strip(candidate), "input": parts})


def short_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def turn_of(view: dict[str, Any]) -> tuple:
    """本人の観測の（区間の番号, 番の番号）。公開の値だけ。"""
    return (view.get("status", {}).get("segment"), view.get("observation", {}).get("turn"))


class RepeatMemory:
    """同じ番の同じ鍵の受理の回数（番が変われば空にする）と、エピソードの中の抑えた回数・下げた候補。"""

    def __init__(self, threshold: int = REPEAT_THRESHOLD, demote_after: int = DEMOTE_AFTER):
        self.threshold, self.demote_after = threshold, demote_after
        self.turn = None
        self.counts: Counter = Counter()
        self.suppressed: Counter = Counter()
        self.demoted: set[str] = set()

    def _at(self, turn) -> None:
        if turn != self.turn:
            self.turn, self.counts = turn, Counter()

    def begin_episode(self) -> None:
        self.suppressed, self.demoted = Counter(), set()

    def accepted(self, turn, key: str) -> None:
        self._at(turn)
        self.counts[key] += 1

    def count(self, turn, key: str) -> int:
        self._at(turn)
        return self.counts[key]


class RulePolicy(UniformPolicy):
    """rules-v1（``version=1``）: 候補の選択だけに優先順位を使う。同じ順位の候補が 2 つ以上なら、方策の乱数（UniformPolicy と同じ種の導き方）で均等に選ぶ。

    rules-v2（``version=2``）: rules-v1 に反復の抑制を加える（``review``・``observe_accepted``。docs/verification-ai-v2-repeat.md 3 章）。候補を消さず、処理可能性を書き換えない。"""

    name = RULES_NAME

    def __init__(self, seed: str, distribution: str = STAGE, *, version: int = RULES_VERSION, threshold: int = REPEAT_THRESHOLD):
        super().__init__(seed, STAGE)
        if version not in (1, 2):
            raise ValueError("rules の版は 1 か 2")
        self.version = version
        self.distribution = RULES_DISTRIBUTION if version == 1 else RULES2_DISTRIBUTION
        self.memory = RepeatMemory(threshold) if version == 2 else None
        self.threshold = threshold if version == 2 else None

    def begin_episode(self) -> dict[str, Any]:
        if self.memory is not None:
            self.memory.begin_episode()
        return {"mode": "rule"}

    def observe_accepted(self, turn, key: str) -> None:
        """受理された操作（どの方式で選んだものも）を履歴に加える。rules-v1 は何もしない。"""
        if self.memory is not None:
            self.memory.accepted(turn, key)

    def review(self, candidate: dict[str, Any], key: str, turn) -> dict[str, Any]:
        """送る前の評価（戦略の選好）。``send`` が偽なら、ランナーはその入力を送らず選び直す。合法性・処理可能性の判定ではない。"""
        if self.memory is None:
            return {"send": True, "reason": "no_review"}
        return self._rule_review(candidate, key, turn)

    def _rule_review(self, candidate, key, turn) -> dict[str, Any]:
        n = self.memory.count(turn, key)
        out = {"accepted_this_turn": n, "threshold": self.memory.threshold}
        if n < self.memory.threshold:
            return {"send": True, "reason": "below_threshold", **out}
        if candidate.get("kind") == "end_turn" or candidate.get("kind") not in PRIORITY:
            return {"send": True, "reason": "not_suppressible", **out}
        cid = candidate_identity(candidate)
        if cid in self.memory.demoted:
            return {"send": True, "reason": "rule2:no_alternative", **out}  # 下げた候補しか残っていないので選ばれた: 対戦を止めない
        self.memory.suppressed[cid] += 1
        demoted = self.memory.suppressed[cid] >= self.memory.demote_after
        if demoted:
            self.memory.demoted.add(cid)
        return {"send": False, "reason": "repeat_suppressed" + (":candidate_demoted" if demoted else ""), **out}

    def choose(self, purpose: str, items: list[Any], context: dict[str, Any]) -> tuple[int, str]:
        if purpose != "candidate":
            return UniformPolicy.choose(self, purpose, items, context)  # 入力は uniform-stage
        return self._rule_candidate(items, context)

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        if not items:
            raise ValueError("選べるものがない場面で方策を呼んだ（行動生成の誤り）")
        ranks = [PRIORITY.get(c.get("kind")) if isinstance(c, dict) else None for c in items]
        prefix = "rule"
        if self.memory is not None:  # rules-v2: このエピソードで下げた候補は end_turn より後ろ
            prefix = "rule2"
            ranks = [DEMOTED_RANK if r is not None and candidate_identity(c) in self.memory.demoted else r for r, c in zip(ranks, items)]
        ranks, prefix, note = self._adjust_ranks(items, ranks, prefix)
        known = [r for r in ranks if r is not None]
        if not known:
            index, _ = UniformPolicy.choose(self, "candidate", items, context)
            return index, f"{prefix}:fallback:no_priority{note}"
        best = min(known)
        tag = "demoted:" if best == DEMOTED_RANK else ""
        pool = [i for i, r in enumerate(ranks) if r == best]
        if len(pool) == 1:
            return pool[0], f"{prefix}:{tag}priority{best}:{items[pool[0]]['kind']}{note}"
        self.draws += 1
        pick = pool[self._rng.randrange(len(pool))]
        return pick, f"{prefix}:{tag}priority{best}:{items[pick]['kind']}:tie{len(pool)}{note}"

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        """rules-v3（LoopRulePolicy）の差し込み口。rules-v1・rules-v2 は順位・理由のコードを変えない（同じ値を返す）。"""
        return ranks, prefix, ""


# ---------------------------------------------------------------- rules-v3（試験の方策）: 観測が戻った［ダメージスワップ］の周期の候補を、その番の残りで下げる
# （docs/tr8-damage-swap-loop-analysis.md 5 章の案 C・docs/tr8-damage-swap-loop-experiment.md）。rules-v2 の順位・同順位の選び方・入力単位の再送抑止はそのまま使う。
# 履歴は方策の中だけに持つ（ランナーが渡すのは、本人の入口の観測の応答・本人の受理の候補・受理の通し番号だけ）。合法性を判定しない

RULES3_VERSION = 3
RULES3_DISTRIBUTION = "rules-v3-candidate+uniform-stage"
LOOP_KIND = "use_power"
LOOP_POWER_NAMES = ("ダメージスワップ",)  # 検出の対象の特殊能力（候補の power.name_ja。公開の値）
VIEW_OUTSIDE_FIELDS = frozenset({"request_id", "operation_id"})  # 観測の内容の外の識別子（比べない）。今の view の応答には現れない
LOOP_DEMOTION = {"version": 1, "kind": LOOP_KIND, "powers": list(LOOP_POWER_NAMES), "key": "kind+holder(pokemon)",
                 "compare": "own view response (canonical JSON, outside identifiers removed)", "scope": "same actor, same turn, run of accepted target powers only",
                 "effect": f"rank {DEMOTED_RANK} (after end_turn) until the turn changes", "reset": "turn change"}


def loop_target(candidate: dict[str, Any]) -> bool:
    """周期の検出の対象（［ダメージスワップ］の宣言の候補）か。"""
    return (isinstance(candidate, dict) and candidate.get("kind") == LOOP_KIND
            and (candidate.get("power") or {}).get("name_ja") in LOOP_POWER_NAMES)


def loop_key(candidate: dict[str, Any]) -> str:
    """周期の候補を追う鍵: 操作の種類と能力の持ち主の参照（場のポケモンの番号）。候補の番号・場所（バトル場・ベンチ）・入力（移動元・移動先）を含めない。"""
    holder = candidate.get("pokemon") or {}
    ref = holder.get("pokemon") if holder.get("pokemon") is not None else {"card": holder.get("card")}
    return _canon({"kind": candidate.get("kind"), "holder": ref})


def view_signature(view: dict[str, Any]) -> str | None:
    """本人の観測の応答の比較の値（観測の外の識別子だけを除く。ダメージ・付いたカード・特殊状態・手札・決定などを省かない）。取れなければ None。"""
    if not isinstance(view, dict) or not view.get("ok") or not isinstance(view.get("observation"), dict):
        return None
    return _canon({k: v for k, v in view.items() if k not in VIEW_OUTSIDE_FIELDS})


class LoopRulePolicy(RulePolicy):
    """rules-v3: rules-v2 に、同じ番の［ダメージスワップ］だけが続いた受理の区間で本人の観測が以前の観測に戻ったとき、直近の一致から今回の受理までに
    使った［ダメージスワップ］の候補（``loop_key``）を、その番の残りで ``DEMOTED_RANK``（end_turn より後ろ）に置く規則を加える。

    - ランナーは本人の選択のエピソードの始めに ``observe_view``（本人の観測の応答と受理の通し番号）、本人の受理のあとに ``accepted_candidate`` を呼ぶ
    - 区間: 本人の受理が対象の特殊能力で、次の本人の観測までにほかの受理がない（通し番号が続く）あいだ。ほかの操作の受理・ほかの主体の受理で区間を切る
    - 拒否・入力を作れない・送信の抑止では観測を取らず、履歴を進めない（同じエピソードの選び直し）
    - 観測を取れない受理があった区間では下げない。番が変われば区間と下げた候補の両方を消す
    - 下げた候補しか残らなければ、rules-v2 と同じく順位 ``DEMOTED_RANK`` の中から選ぶ（入力単位の抑止は rules-v2 の評価のまま）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD):
        super().__init__(seed, STAGE, version=2, threshold=threshold)
        self.version = RULES3_VERSION
        self.distribution = RULES3_DISTRIBUTION
        self.loop_demotion = LOOP_DEMOTION
        self._turn = None
        self._run: dict[str, Any] | None = None
        self._pending: dict[str, Any] | None = None
        self._loop_demoted: set[str] = set()
        self._detection: dict[str, Any] | None = None
        self.loop_counts = Counter()

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        sig = view_signature(view)
        turn = turn_of(view) if sig is not None else self._turn  # 観測が取れなければ番を変えない（その区間を下げない区間にする）
        if turn != self._turn:
            if self._loop_demoted:
                self.loop_counts["turn_resets_with_demotion"] += 1
            self._turn, self._run, self._pending, self._loop_demoted = turn, None, None, set()
        pending, self._pending, self._detection = self._pending, None, None
        if pending is not None and pending["target"] and pending["position"] == position and self._run is not None:
            run = self._run
            run["keys"].append(pending["key"])
            if sig is None:
                run["valid"] = False
                self.loop_counts["runs_without_view"] += 1
            if run["valid"]:
                matched = [i for i, v in enumerate(run["views"]) if v == sig]
                if matched:
                    j = matched[-1]
                    keys = run["keys"][j:]
                    new = sorted(set(keys) - self._loop_demoted)
                    self._loop_demoted.update(keys)
                    self.loop_counts["detections"] += 1
                    self.loop_counts["demoted_keys"] += len(new)
                    self._detection = {"position": position, "turn": list(turn) if turn is not None else None, "returned_to": j,
                                       "run_accepts": len(run["keys"]), "cycle_length": len(keys), "view": short_key(sig),
                                       "newly_demoted": [short_key(k) for k in new], "demoted_this_turn": len(self._loop_demoted)}
            run["views"].append(sig)
        else:  # 区間の始め（番の始め・ほかの操作の受理・ほかの主体の受理・最初の観測）
            self._run = {"views": [sig], "keys": [], "valid": sig is not None}

    def accepted_candidate(self, candidate: dict[str, Any], position: int) -> None:
        target = loop_target(candidate)
        self._pending = {"position": position, "target": target, "key": loop_key(candidate) if target else None}

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        if self._detection is not None:
            info["loop_detection"] = dict(self._detection)
        if self._loop_demoted:
            info["loop_demoted"] = len(self._loop_demoted)
        return info

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        hit = [r is not None and loop_target(c) and loop_key(c) in self._loop_demoted for r, c in zip(ranks, items)]
        n = sum(hit)
        ranks = [DEMOTED_RANK if h else r for r, h in zip(ranks, hit)]
        if n:
            self.loop_counts["choices_with_loop_demoted"] += 1
        return ranks, "rule3", (f":loop_demoted{n}" if n else "")

    def loop_summary(self) -> dict[str, Any]:
        return {**LOOP_DEMOTION, "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v4（試験の方策）: 確認した［ダメージスワップ］の周期の移動だけを後回しにする
# （docs/tr8-damage-swap-transition-policy-design.md 3 章・4 章・docs/tr8-damage-swap-transition-policy-experiment.md）。rules-v2 の順位・同順位の選び方・
# 入力単位の再送抑止はそのまま。周期の検出は rules-v3 と同じ。下げるのは持ち主の候補の全体ではなく（操作前の本人の観測, 持ち主, 移動元, 移動先）の鍵。
# 1 番あたりの追加の上限・検出の回数による持ち主の全体の降格は入れない（設計の U1 を「追加の抑制なしで試す」と決めた）。合法性を判定しない

RULES4_VERSION = 4
RULES4_DISTRIBUTION = "rules-v4-candidate+uniform-stage"
DEFER_ALL = "transition_deferred_all"  # input_restriction の返り値: 新しい inputs の応答で外さない組が 0（その候補をこのエピソードで順位 7 にして選び直す）
TRANSITION_DEFERRAL = {"version": 1, "kind": LOOP_KIND, "powers": list(LOOP_POWER_NAMES),
                       "key": "(pre-move own view, holder kind+pokemon, source pokemon, target pokemon), directed",
                       "detection": "same as rules-v3 (same actor, same turn, run of accepted target powers, own view returns; latest match)",
                       "effect": "deferred pairs removed from the input choices at that view; candidate rank 7 (after end_turn) only when every buildable pair "
                                 "at the view is deferred; restriction lifted when only rank-7 candidates remain",
                       "scope": "deep processability only (supported, may_stop_later)", "extra_guard": None, "reset": "turn change"}


def move_of(meaning: list[dict[str, Any]]) -> tuple[int, int] | None:
    """受理した入力の意味の（移動元, 移動先）の場のポケモンの番号。2 段の選べるもので番号が整数でなければ None（記録しない）。"""
    if not isinstance(meaning, list) or len(meaning) != 2 or [m.get("stage") for m in meaning] != [1, 2]:
        return None
    refs = [(m.get("option") or {}).get("pokemon") for m in meaning]
    return (refs[0], refs[1]) if all(type(r) is int for r in refs) else None


def holder_of(candidate: dict[str, Any]) -> str | None:
    """持ち主の鍵（rules-v3 の ``loop_key`` と同じ値）。場のポケモンの番号がなければ None（記録しない・後回しにしない）。"""
    if type((candidate.get("pokemon") or {}).get("pokemon")) is not int:
        return None
    return loop_key(candidate)


class TransitionRulePolicy(RulePolicy):
    """rules-v4: rules-v2 に、rules-v3 と同じ検出で確認した周期の各移動を（操作前の本人の観測, 持ち主, 移動元, 移動先）で記録し、その観測でだけ後回しにする規則を加える。

    ランナーの差し込み口（この方策だけが持つ。rules-v2・rules-v3 の物にはない）:
    - ``observe_view(view, position)``: エピソードの始めの本人の観測（rules-v3 と同じ）
    - ``observe_inputs(candidate, stages, allowed)``: inputs の応答を受けたあと・組み立ての前。(今の観測, 持ち主) の組の写しを保存する
    - ``input_restriction(candidate, stages, allowed)``: 組み立ての直前。外す組の集合（なければ None）か ``DEFER_ALL``
    - ``accepted_input(candidate, meaning, position)``: 本人の受理のあと（rules-v3 の ``accepted_candidate`` の代わり）

    候補の順位: 今の観測 V・持ち主 h に鍵がなければ、また (V, h) の組の写しがなければ、順位は rules-v2 のまま。写しの組がすべて鍵にあれば順位 7。
    順位 7 の候補しか残らず、後回しで下げた候補を選んだときは、その試みの入力を制限しない（理由 :no_alternative）。"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD):
        super().__init__(seed, STAGE, version=2, threshold=threshold)
        self.version = RULES4_VERSION
        self.distribution = RULES4_DISTRIBUTION
        self.transition_deferral = TRANSITION_DEFERRAL
        self._turn = None
        self._sig: str | None = None
        self._run: dict[str, Any] | None = None
        self._pending: dict[str, Any] | None = None
        self._deferred: set[tuple] = set()  # (観測, 持ち主, 移動元, 移動先)
        self._pairs: dict[tuple, frozenset] = {}  # (観測, 持ち主) → 組み立てられる組
        self._episode_deferred: set[str] = set()  # このエピソードで新しい応答の組が 0 になった持ち主
        self._demoted_now: set[str] = set()  # 直近の候補の選択で後回しにより順位 7 にした持ち主
        self._lifted: str | None = None  # 直近の候補の選択で制限を外した持ち主（:no_alternative）
        self._detection: dict[str, Any] | None = None
        self.last_restriction: dict[str, Any] | None = None
        self.loop_counts = Counter()

    # -- 観測と検出（rules-v3 と同じ区間・同じ一致）
    def observe_view(self, view: dict[str, Any], position: int) -> None:
        sig = view_signature(view)
        turn = turn_of(view) if sig is not None else self._turn
        if turn != self._turn:
            if self._deferred:
                self.loop_counts["turn_resets_with_deferral"] += 1
            self._turn, self._run, self._pending, self._deferred, self._pairs = turn, None, None, set(), {}
        self._sig = sig
        pending, self._pending, self._detection = self._pending, None, None
        if pending is not None and pending["target"] and pending["position"] == position and self._run is not None:
            run = self._run
            run["moves"].append(pending["move"])
            if sig is None:
                run["valid"] = False
                self.loop_counts["runs_without_view"] += 1
            if run["valid"]:
                matched = [i for i, v in enumerate(run["views"]) if v == sig]
                if matched:
                    j = matched[-1]
                    new = []
                    for k in range(j, len(run["moves"])):
                        move = run["moves"][k]
                        if move is None:
                            self.loop_counts["keys_missing_ref"] += 1
                            continue
                        key = (run["views"][k], *move)
                        if key not in self._deferred:
                            self._deferred.add(key)
                            new.append(key)
                    self.loop_counts["detections"] += 1
                    self.loop_counts["deferred_keys"] += len(new)
                    self._detection = {"position": position, "turn": list(turn) if turn is not None else None, "returned_to": j,
                                       "run_accepts": len(run["moves"]), "cycle_length": len(run["moves"]) - j, "view": short_key(sig),
                                       "newly_deferred": [{"view": short_key(k[0]), "holder": short_key(k[1]), "move": [k[2], k[3]]} for k in new],
                                       "deferred_this_turn": len(self._deferred)}
            run["views"].append(sig)
        else:  # 区間の始め（番の始め・ほかの操作の受理・ほかの主体の受理・最初の観測）
            self._run = {"views": [sig], "moves": [], "valid": sig is not None}

    def accepted_input(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], position: int) -> None:
        target = loop_target(candidate)
        move = None
        if target:
            holder, pair = holder_of(candidate), move_of(meaning)
            move = (holder, *pair) if holder is not None and pair is not None else None
        self._pending = {"position": position, "target": target, "move": move}

    # -- 組の写しと入力の制限
    def _deferred_pairs(self, holder: str) -> frozenset:
        return frozenset((s, t) for v, h, s, t in self._deferred if v == self._sig and h == holder)

    def observe_inputs(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed) -> None:
        from .actions import DEEP_PROCESSABILITY, transition_pairs  # actions は kyuura_engine を import しない
        holder = holder_of(candidate) if loop_target(candidate) else None
        if holder is None or self._sig is None or frozenset(allowed) != DEEP_PROCESSABILITY:
            return
        pairs = transition_pairs(stages, allowed)
        if pairs is None:
            return
        old = self._pairs.get((self._sig, holder))
        if old is not None and old != pairs:
            self.loop_counts["pairs_cache_mismatch"] += 1
        self._pairs[(self._sig, holder)] = pairs

    def input_restriction(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed):
        from .actions import DEEP_PROCESSABILITY, transition_pairs
        self.last_restriction = None
        holder = holder_of(candidate) if loop_target(candidate) else None
        if holder is None or self._sig is None:
            return None
        deferred = self._deferred_pairs(holder)
        if not deferred:
            return None
        record = {"view": short_key(self._sig), "holder": short_key(holder), "deferred_at_view": sorted([list(p) for p in deferred])}
        self.last_restriction = record
        if self._lifted == holder:
            record["result"] = "lifted_no_alternative"
            self.loop_counts["restrictions_lifted"] += 1
            return None
        pairs = transition_pairs(stages, allowed) if frozenset(allowed) == DEEP_PROCESSABILITY else None
        if pairs is None:
            record["result"] = "restriction_unavailable"
            self.loop_counts["restriction_unavailable"] += 1
            return None
        excluded = deferred & pairs
        record.update({"pairs": len(pairs), "excluded": sorted([list(p) for p in excluded])})
        if not pairs - deferred:
            record["result"] = DEFER_ALL
            self._episode_deferred.add(holder)
            self.loop_counts["deferred_all_after_inputs"] += 1
            return DEFER_ALL
        if not excluded:
            record["result"] = "no_deferred_pair_buildable"
            return None
        record["result"] = "restricted"
        self.loop_counts["restricted_builds"] += 1
        return frozenset(excluded)

    # -- 候補の順位
    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        self._episode_deferred, self._lifted, self._demoted_now = set(), None, set()
        if self._detection is not None:
            info["loop_detection"] = dict(self._detection)
        if self._deferred:
            info["transition_deferred"] = len(self._deferred)
        return info

    def _all_deferred(self, holder: str) -> bool:
        if holder in self._episode_deferred:
            return True
        deferred = self._deferred_pairs(holder)
        pairs = self._pairs.get((self._sig, holder))
        return bool(deferred) and pairs is not None and pairs <= deferred

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        holders = [holder_of(c) if r is not None and loop_target(c) else None for r, c in zip(ranks, items)]
        hit = [h is not None and self._all_deferred(h) for h in holders]
        self._demoted_now = {h for h, x in zip(holders, hit) if x}
        ranks = [DEMOTED_RANK if x else r for r, x in zip(ranks, hit)]
        n = sum(hit)
        if n:
            self.loop_counts["choices_with_deferred_all"] += 1
        return ranks, "rule4", (f":deferred_all{n}" if n else "")

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        self._lifted = None
        index, reason = super()._rule_candidate(items, context)
        chosen = items[index]
        holder = holder_of(chosen) if isinstance(chosen, dict) and loop_target(chosen) else None
        if holder is not None and holder in self._demoted_now and ":demoted:" in reason:
            self._lifted = holder
            self.loop_counts["no_alternative"] += 1
            reason += ":no_alternative"
        return index, reason

    def loop_summary(self) -> dict[str, Any]:
        return {**TRANSITION_DEFERRAL, "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v5（試験の方策）: rules-v4 に、1 番の［ダメージスワップ］の受理の回数による順位の変更を加える
# （docs/tr8-rules-v4-9022-guard-analysis.md 6 章・docs/tr8-rules-v5-damage-swap-guard-experiment.md）。rules-v4 の周期の検出・入力の制限・後回し、rules-v2 の順位・
# 同順位の選び方・入力単位の再送抑止はそのまま。候補を消さず、合法性を判定しない（エンジンでの使用の禁止ではない。方策の順位だけ）

RULES5_VERSION = 5
RULES5_DISTRIBUTION = "rules-v5-candidate+uniform-stage"
SWAP_CAP = 6  # 同じ番に本人の［ダメージスワップ］が 6 回受理されたら、その番の残りで候補を順位 7（end_turn より後ろ）に置く
SWAP_CAP_RULE = {"version": 1, "kind": LOOP_KIND, "powers": list(LOOP_POWER_NAMES), "cap": SWAP_CAP,
                 "count": "own accepted target powers in the own (segment, turn), all holders summed; rejected / unbuildable / suppressed not counted; "
                          "other accepted operations do not reset",
                 "effect": f"after {SWAP_CAP} accepted, target power candidates rank {DEMOTED_RANK} (after end_turn) for the rest of the turn; "
                           "candidate kept (chosen only when nothing ranks higher; rules-v4 input restriction and rules-v2 repeat suppression unchanged)",
                 "base": "rules-v4", "reset": "turn change"}


class SwapCapRulePolicy(TransitionRulePolicy):
    """rules-v5: rules-v4 に、同じ番の本人の［ダメージスワップ］の受理の回数（持ち主をまたいで合計）が ``SWAP_CAP`` に達したら、その番の残りで
    対象の候補を ``DEMOTED_RANK``（end_turn より後ろ）に置く規則を加える。

    - 数えるのは本人の受理だけ（``accepted_input``）。拒否・入力を作れない・送信の抑止・後回しで組み立てなかった試みは数えない
    - ほかの操作の受理では消さない。番（本人の観測の（区間, 番））が変われば消す（rules-v4 の番の更新と同じ所）
    - 順位 7 の候補しか残らなければ rules-v2 と同じく順位 7 の中から選ぶ。そのときの入力の制限は rules-v4 のまま（回数では制限を外さない）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP):
        super().__init__(seed, STAGE, threshold=threshold)
        if type(cap) is not int or cap < 1:
            raise ValueError("cap は 1 以上の整数")
        self.version = RULES5_VERSION
        self.distribution = RULES5_DISTRIBUTION
        self.swap_cap = {**SWAP_CAP_RULE, "cap": cap}
        self.cap = cap
        self._swaps = 0  # この番の本人の対象の受理の回数
        self._swap_turn = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        if self._turn != self._swap_turn:
            if self._swaps >= self.cap:
                self.loop_counts["turn_resets_with_swap_cap"] += 1
            self._swap_turn, self._swaps = self._turn, 0

    def accepted_input(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], position: int) -> None:
        super().accepted_input(candidate, meaning, position)
        if loop_target(candidate):
            self._swaps += 1
            self.loop_counts["swaps_accepted"] += 1
            if self._swaps == self.cap:
                self.loop_counts["swap_cap_reached"] += 1

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        if self._swaps:
            info["swap_count"] = {"accepted_this_turn": self._swaps, "cap": self.cap, "capped": self._swaps >= self.cap}
        return info

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        ranks, _, note = super()._adjust_ranks(items, ranks, prefix)
        n = 0
        if self._swaps >= self.cap:
            hit = [r is not None and loop_target(c) for r, c in zip(ranks, items)]
            n = sum(hit)
            ranks = [DEMOTED_RANK if x else r for r, x in zip(ranks, hit)]
            if n:
                self.loop_counts["choices_with_swap_cap"] += 1
        return ranks, "rule5", note + (f":swap_cap{n}" if n else "")

    def loop_summary(self) -> dict[str, Any]:
        return {**TRANSITION_DEFERRAL, "swap_cap": self.swap_cap, "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v6（試験の方策）: rules-v5 に、確認した［エナジートランス］の往復の移動だけを後回しにする規則を加える
# （docs/tr8-energy-trans-loop-analysis.md 6 章の案 B・docs/tr8-energy-trans-loop-experiment.md）。rules-v5 の［ダメージスワップ］の周期の検出・後回し・6 回の
# 上限、rules-v2 の順位・同順位の選び方・入力単位の再送抑止はそのまま。［エナジートランス］には回数による順位の変更を入れない。候補を消さず、合法性を判定しない

RULES6_VERSION = 6
RULES6_DISTRIBUTION = "rules-v6-candidate+uniform-stage"
ENERGY_TRANS_NAMES = ("エナジートランス",)  # 後回しの対象の特殊能力（候補の power.name_ja。公開の値）
ENERGY_TRANS_DEFERRAL = {"version": 1, "kind": LOOP_KIND, "powers": list(ENERGY_TRANS_NAMES),
                         "key": "(pre-move own view, source pokemon, energy card, target pokemon), directed; holder excluded",
                         "detection": "same actor, same turn, run of accepted Energy Trans (any holder), own view returns; latest match",
                         "inputs": "3 stages source -> energy -> target (actions.transfer_moves); references are pokemon numbers and the energy card number",
                         "effect": "deferred moves removed from the input choices at that view; candidate rank 7 (after end_turn) only when every buildable move "
                                   "of the holder at the view is deferred; restriction lifted when only rank-7 candidates remain",
                         "count_demotion": None, "unknown_moves": "no restriction", "run_cut": "any other accepted operation (either actor)",
                         "keep": "deferred moves kept until the turn changes", "reset": "turn change"}


def et_target(candidate: dict[str, Any]) -> bool:
    """後回しの対象（［エナジートランス］の宣言の候補）か。"""
    return (isinstance(candidate, dict) and candidate.get("kind") == LOOP_KIND
            and (candidate.get("power") or {}).get("name_ja") in ENERGY_TRANS_NAMES)


def et_holder_of(candidate: dict[str, Any]) -> str | None:
    """持ち主の候補の見分け（順位・エピソードの記録だけに使う。後回しの鍵には入れない）。場のポケモンの番号がなければ None。"""
    holder = holder_of(candidate)
    return None if holder is None else "et:" + holder


def transfer_of(meaning: list[dict[str, Any]]) -> tuple[int, int, int] | None:
    """受理した入力の意味の（移動元の場のポケモンの番号, エネルギーのカードの番号, 移動先の番号）。3 段で参照が整数でなければ None（記録しない）。"""
    if not isinstance(meaning, list) or len(meaning) != 3 or [m.get("stage") for m in meaning] != [1, 2, 3]:
        return None
    o = [m.get("option") or {} for m in meaning]
    refs = (o[0].get("pokemon"), o[1].get("card"), o[2].get("pokemon"))
    return refs if all(type(r) is int for r in refs) else None


class EnergyTransRulePolicy(SwapCapRulePolicy):
    """rules-v6: rules-v5 に、同じ番の本人の［エナジートランス］の受理だけが続いた区間で本人の観測が以前の観測に戻ったとき、直近の一致から今回の受理までの
    各移動を（操作前の本人の観測, 移動元, エネルギーのカード, 移動先）で記録し、その観測でだけ入力から外す規則を加える（持ち主は鍵に入れない）。

    - 区間: 本人の受理が［エナジートランス］（持ち主を問わない）で、次の本人の観測までにほかの受理がない（通し番号が続く）あいだ。ほかの操作・ほかの主体の受理で切る
    - 拒否・入力を作れない・送信の抑止・後回しで組み立てなかった試みでは観測を取らず、履歴を進めない
    - 記録した移動は番の終わりまで保つ。番が変われば区間と記録の両方を消す
    - 入力の応答の組（``actions.transfer_moves``）が取れないとき・照合できないときは外さない（推測で除外しない）
    - 今の観測で持ち主の組み立てられる移動がすべて外れたら、その候補を順位 7 にする。順位 7 の候補しか残らなければ、その試みは制限を外す（rules-v2 の再送抑止のまま）
    - ［ダメージスワップ］の規則（rules-v4 の 2 段の鍵・rules-v5 の 6 回）はそのまま。［エナジートランス］には回数による順位の変更を入れない"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap)
        self.version = RULES6_VERSION
        self.distribution = RULES6_DISTRIBUTION
        self.energy_trans_deferral = ENERGY_TRANS_DEFERRAL
        self._et_turn = None
        self._et_run: dict[str, Any] | None = None
        self._et_pending: dict[str, Any] | None = None
        self._et_deferred: set[tuple] = set()  # (観測, 移動元, エネルギー, 移動先)
        self._et_moves: dict[tuple, frozenset] = {}  # (観測, 持ち主) → 組み立てられる移動
        self._et_episode_deferred: set[str] = set()
        self._et_demoted_now: set[str] = set()
        self._et_lifted: str | None = None
        self._et_detection: dict[str, Any] | None = None

    # -- 観測と検出（rules-v4 と同じ形。区間は［エナジートランス］の受理）
    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)  # rules-v4 の self._sig・self._turn を更新する
        sig = self._sig
        if self._turn != self._et_turn:
            if self._et_deferred:
                self.loop_counts["et_turn_resets_with_deferral"] += 1
            self._et_turn, self._et_run, self._et_pending, self._et_deferred, self._et_moves = self._turn, None, None, set(), {}
        pending, self._et_pending, self._et_detection = self._et_pending, None, None
        if pending is not None and pending["target"] and pending["position"] == position and self._et_run is not None:
            run = self._et_run
            run["moves"].append(pending["move"])
            if sig is None:
                run["valid"] = False
                self.loop_counts["et_runs_without_view"] += 1
            if run["valid"]:
                matched = [i for i, v in enumerate(run["views"]) if v == sig]
                if matched:
                    j = matched[-1]
                    new = []
                    for k in range(j, len(run["moves"])):
                        move = run["moves"][k]
                        if move is None:
                            self.loop_counts["et_keys_missing_ref"] += 1
                            continue
                        key = (run["views"][k], *move)
                        if key not in self._et_deferred:
                            self._et_deferred.add(key)
                            new.append(key)
                    self.loop_counts["et_detections"] += 1
                    self.loop_counts["et_deferred_keys"] += len(new)
                    self._et_detection = {"position": position, "turn": list(self._turn) if self._turn is not None else None, "returned_to": j,
                                          "run_accepts": len(run["moves"]), "cycle_length": len(run["moves"]) - j, "view": short_key(sig),
                                          "newly_deferred": [{"view": short_key(k[0]), "move": [k[1], k[2], k[3]]} for k in new],
                                          "deferred_this_turn": len(self._et_deferred)}
            run["views"].append(sig)
        else:  # 区間の始め（番の始め・ほかの操作の受理・ほかの主体の受理・最初の観測）
            self._et_run = {"views": [sig], "moves": [], "valid": sig is not None}

    def accepted_input(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], position: int) -> None:
        super().accepted_input(candidate, meaning, position)
        target = et_target(candidate)
        self._et_pending = {"position": position, "target": target, "move": transfer_of(meaning) if target else None}

    # -- 組の写しと入力の制限
    def _et_deferred_moves(self) -> frozenset:
        return frozenset((s, e, t) for v, s, e, t in self._et_deferred if v == self._sig)

    def observe_inputs(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed) -> None:
        if not et_target(candidate):
            return super().observe_inputs(candidate, stages, allowed)
        from .actions import DEEP_PROCESSABILITY, transfer_moves
        holder = et_holder_of(candidate)
        if holder is None or self._sig is None or frozenset(allowed) != DEEP_PROCESSABILITY:
            return None
        moves = transfer_moves(stages, allowed)
        if moves is None:
            return None
        old = self._et_moves.get((self._sig, holder))
        if old is not None and old != moves:
            self.loop_counts["et_moves_cache_mismatch"] += 1
        self._et_moves[(self._sig, holder)] = moves
        return None

    def input_restriction(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed):
        if not et_target(candidate):
            return super().input_restriction(candidate, stages, allowed)
        from .actions import DEEP_PROCESSABILITY, transfer_moves
        self.last_restriction = None
        holder = et_holder_of(candidate)
        if holder is None or self._sig is None:
            return None
        deferred = self._et_deferred_moves()
        if not deferred:
            return None
        record = {"rule": "energy_trans", "view": short_key(self._sig), "holder": short_key(holder), "deferred_at_view": sorted([list(m) for m in deferred])}
        self.last_restriction = record
        if self._et_lifted == holder:
            record["result"] = "lifted_no_alternative"
            self.loop_counts["et_restrictions_lifted"] += 1
            return None
        moves = transfer_moves(stages, allowed) if frozenset(allowed) == DEEP_PROCESSABILITY else None
        if moves is None:
            record["result"] = "restriction_unavailable"
            self.loop_counts["et_restriction_unavailable"] += 1
            return None
        excluded = deferred & moves
        record.update({"moves": len(moves), "excluded": sorted([list(m) for m in excluded])})
        if not moves - deferred:
            record["result"] = DEFER_ALL
            self._et_episode_deferred.add(holder)
            self.loop_counts["et_deferred_all_after_inputs"] += 1
            return DEFER_ALL
        if not excluded:
            record["result"] = "no_deferred_move_buildable"
            return None
        record["result"] = "restricted"
        self.loop_counts["et_restricted_builds"] += 1
        return frozenset(excluded)

    # -- 候補の順位
    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        self._et_episode_deferred, self._et_lifted, self._et_demoted_now = set(), None, set()
        if self._et_detection is not None:
            info["et_detection"] = dict(self._et_detection)
        if self._et_deferred:
            info["et_deferred"] = len(self._et_deferred)
        return info

    def _et_all_deferred(self, holder: str) -> bool:
        if holder in self._et_episode_deferred:
            return True
        deferred = self._et_deferred_moves()
        moves = self._et_moves.get((self._sig, holder))
        return bool(deferred) and moves is not None and moves <= deferred

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        ranks, _, note = super()._adjust_ranks(items, ranks, prefix)
        holders = [et_holder_of(c) if r is not None and et_target(c) else None for r, c in zip(ranks, items)]
        hit = [h is not None and self._et_all_deferred(h) for h in holders]
        self._et_demoted_now = {h for h, x in zip(holders, hit) if x}
        ranks = [DEMOTED_RANK if x else r for r, x in zip(ranks, hit)]
        n = sum(hit)
        if n:
            self.loop_counts["et_choices_with_deferred_all"] += 1
        return ranks, "rule6", note + (f":et_deferred_all{n}" if n else "")

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        self._et_lifted = None
        index, reason = super()._rule_candidate(items, context)
        chosen = items[index]
        holder = et_holder_of(chosen) if isinstance(chosen, dict) and et_target(chosen) else None
        if holder is not None and holder in self._et_demoted_now and ":demoted:" in reason:
            self._et_lifted = holder
            self.loop_counts["et_no_alternative"] += 1
            reason += ":et_no_alternative"
        return index, reason

    def loop_summary(self) -> dict[str, Any]:
        return {**TRANSITION_DEFERRAL, "swap_cap": self.swap_cap, "energy_trans_deferral": self.energy_trans_deferral,
                "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v7（試験の方策）: rules-v6 に、支払い条件が変わらない「にげる」を、その番の残りで後回しにする規則を加える
# （docs/tr8-retreat-input-build-analysis.md 6 章・docs/tr8-retreat-reselection-experiment.md）。rules-v6 の［エナジートランス］・rules-v5 の［ダメージスワップ］の規則、
# rules-v2 の順位・同順位の選び方・入力単位の再送抑止はそのまま。候補を消さず、合法性・支払いの可否を判定しない（組み立ての失敗を記憶して順位だけを変える）

RULES7_VERSION = 7
RULES7_DISTRIBUTION = "rules-v7-candidate+uniform-stage"
RETREAT_KIND = "retreat"
RETREAT_FAILURE = "total_units_unreachable"  # 記憶するのは、この理由の組み立ての失敗だけ（ほかの理由の失敗では順位を変えない）
RETREAT_DEFERRAL = {"version": 1, "kind": RETREAT_KIND, "failure": RETREAT_FAILURE,
                    "record": "own retreat build failed with total_units_unreachable in the own (segment, turn): (payment-condition view key, retreat candidate identity)",
                    "key": "own view response (outside identifiers removed) with only the energy / energy_units / energy_units_determined of the own bench Pokemon removed; "
                           "everything else kept: own active (pokemon, form, evolution stack, attached energy cards and units, trainers, markers, special conditions, "
                           "persistent effects, powers), own bench Pokemon (identity, form, powers, trainers, markers), hand, opponent side, stadium, field effects, turn",
                    "effect": f"retreat candidates whose (key, identity) was recorded rank {DEMOTED_RANK} (after end_turn); candidate kept; when only rank {DEMOTED_RANK} "
                              "remains it is chosen as in rules-v2 (:retreat_no_alternative)",
                    "not_applicable": "view unavailable, own active missing or its energy units not determined, or the failed inputs have no discard stage with "
                                      "total_units: not recorded (normal rank)",
                    "reenable": "key differs (active energy / units, active Pokemon, special conditions, markers, effects, stadium, opponent, bench identity, hand, ...)",
                    "keep": "bench-only energy moves keep the key", "reset": "turn change"}
BENCH_PAYMENT_OUTSIDE = ("energy", "energy_units", "energy_units_determined")  # 支払いに使えない、本人のベンチのポケモンのエネルギーだけを鍵から除く


def retreat_payment_key(view: dict[str, Any]) -> tuple[str | None, str | None]:
    """「にげる」の支払い条件の鍵（本人の観測の応答から。公開の値と本人に見える値だけ）。取れなければ (None, 理由)。

    除くのは本人のベンチのポケモンのエネルギー（``BENCH_PAYMENT_OUTSIDE``）だけ。バトル場の個体・ついているカードと単位・特殊状態・マーカー・持続効果・
    ベンチの個体と特殊能力・相手の場・スタジアム・場の効果は残すので、費用・交代先の適格性を変えうる変化はどれも鍵を変える（推測で同じとみなさない）。"""
    if not isinstance(view, dict) or not view.get("ok") or not isinstance(view.get("observation"), dict):
        return None, "view_unavailable"
    obs = view["observation"]
    me = obs.get("viewer", view.get("viewer"))
    players = obs.get("players")
    if me is None or not isinstance(players, list):
        return None, "own_player_unknown"
    own = [p for p in players if isinstance(p, dict) and p.get("player") == me]
    if len(own) != 1:
        return None, "own_player_unknown"
    active = own[0].get("active")
    if not isinstance(active, dict):
        return None, "own_active_missing"
    if active.get("energy_units_determined") is not True or not isinstance(active.get("energy_units"), list):
        return None, "active_energy_units_undetermined"
    bench = own[0].get("bench")
    if not isinstance(bench, list) or not all(isinstance(b, dict) for b in bench):
        return None, "own_bench_unknown"
    stripped = copy.deepcopy({k: v for k, v in view.items() if k not in VIEW_OUTSIDE_FIELDS})
    for p in stripped["observation"]["players"]:
        if isinstance(p, dict) and p.get("player") == me:
            p["bench"] = [{k: v for k, v in b.items() if k not in BENCH_PAYMENT_OUTSIDE} for b in p["bench"]]
    return _canon(stripped), None


def retreat_failure_inputs(stages: list[dict[str, Any]]) -> dict[str, Any] | None:
    """組み立てに失敗した「にげる」の inputs の要点（記録だけ。順位の判定には使わない）。トラッシュの段に total_units がなければ None。"""
    discard = [s for s in stages or [] if isinstance(s, dict) and s.get("role") == "discard" and isinstance(s.get("total_units"), dict)]
    if len(discard) != 1:
        return None
    d = discard[0]
    targets = [s for s in stages if isinstance(s, dict) and s.get("role") == "new_active"]
    return {"total_units": [d["total_units"].get("min"), d["total_units"].get("max")], "count": [(d.get("count") or {}).get("min"), (d.get("count") or {}).get("max")],
            "option_units": sorted(o.get("units") for o in d.get("options") or [] if isinstance(o, dict)),
            "new_active_options": len((targets[0].get("options") or [])) if len(targets) == 1 else None}


class RetreatDeferralRulePolicy(EnergyTransRulePolicy):
    """rules-v7: rules-v6 に、本人の「にげる」の入力の組み立てが ``total_units_unreachable`` で失敗したとき、その番の (支払い条件の鍵, 候補) を記録し、
    同じ鍵・同じ候補のあいだは「にげる」の候補を ``DEMOTED_RANK``（end_turn より後ろ）に置く規則を加える。

    - ランナーの差し込み口 ``retreat_build_failed(candidate, stages, reason, stage)``: 組み立ての失敗のあと（この方策だけが持つ）。記録したかどうかの値を返す
    - 鍵（``retreat_payment_key``）は本人のエピソードの始めの観測から作る。本人のベンチのポケモンのエネルギーだけを除くので、ベンチの間だけの移動では鍵が変わらない
    - 鍵が取れない・トラッシュの段の形が違う失敗は記録しない（適用外として数える）。ほかの理由の失敗・ほかの種類の候補では記録しない
    - 番（本人の観測の（区間, 番））が変われば記録を消す。順位 7 の候補しか残らなければ rules-v2 と同じく順位 7 の中から選ぶ（:retreat_no_alternative）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap)
        self.version = RULES7_VERSION
        self.distribution = RULES7_DISTRIBUTION
        self.retreat_deferral = RETREAT_DEFERRAL
        self._rt_turn = None
        self._rt_key: str | None = None
        self._rt_key_missing: str | None = None
        self._rt_deferred: dict[tuple, dict[str, Any]] = {}  # (鍵, 候補) → 記録
        self._rt_demoted_now = False
        self.last_retreat: dict[str, Any] | None = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        if self._turn != self._rt_turn:
            if self._rt_deferred:
                self.loop_counts["retreat_turn_resets_with_deferral"] += 1
            self._rt_turn, self._rt_deferred = self._turn, {}
        self._rt_key, self._rt_key_missing = retreat_payment_key(view)

    def retreat_build_failed(self, candidate: dict[str, Any], stages: list[dict[str, Any]], reason: str, stage) -> dict[str, Any] | None:
        self.last_retreat = None
        if not isinstance(candidate, dict) or candidate.get("kind") != RETREAT_KIND:
            return None
        if reason != RETREAT_FAILURE:
            self.loop_counts["retreat_failures_other_reason"] += 1
            self.last_retreat = {"result": "not_recorded:other_reason", "reason": reason}
            return self.last_retreat
        inputs = retreat_failure_inputs(stages)
        why = self._rt_key_missing if self._rt_key is None else (None if inputs is not None else "inputs_unrecognized")
        if why is not None:
            self.loop_counts[f"retreat_not_applicable:{why}"] += 1
            self.last_retreat = {"result": "not_applicable", "why": why}
            return self.last_retreat
        slot = (self._rt_key, candidate_identity(candidate))
        new = slot not in self._rt_deferred
        if new:
            self._rt_deferred[slot] = {"key": short_key(slot[0]), "candidate": short_key(slot[1]), "stage": stage, **inputs}
            self.loop_counts["retreat_failures_recorded"] += 1
        else:
            self.loop_counts["retreat_failures_same_key_again"] += 1  # 順位 7 しか残らず選ばれた・同じ鍵の別の候補の形など
        self.last_retreat = {"result": "recorded" if new else "already_recorded", **self._rt_deferred[slot], "deferred_this_turn": len(self._rt_deferred)}
        return self.last_retreat

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        self._rt_demoted_now = False
        if self._rt_deferred:
            info["retreat_deferred"] = {"recorded_this_turn": len(self._rt_deferred), "key_now": short_key(self._rt_key) if self._rt_key is not None else None,
                                        "key_now_missing": self._rt_key_missing,
                                        "same_key_recorded": any(k == self._rt_key for k, _c in self._rt_deferred)}
        return info

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        ranks, _, note = super()._adjust_ranks(items, ranks, prefix)
        hit = [r is not None and isinstance(c, dict) and c.get("kind") == RETREAT_KIND and self._rt_key is not None
               and (self._rt_key, candidate_identity(c)) in self._rt_deferred for r, c in zip(ranks, items)]
        n = sum(hit)
        self._rt_demoted_now = bool(n)
        ranks = [DEMOTED_RANK if x else r for r, x in zip(ranks, hit)]
        if n:
            self.loop_counts["retreat_choices_deferred"] += 1
        elif self._rt_deferred and any(isinstance(c, dict) and c.get("kind") == RETREAT_KIND for c in items):
            self.loop_counts["retreat_choices_reenabled" if self._rt_key is not None else "retreat_choices_key_unavailable"] += 1
        return ranks, "rule7", note + (f":retreat_deferred{n}" if n else "")

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        index, reason = super()._rule_candidate(items, context)
        chosen = items[index]
        if self._rt_demoted_now and isinstance(chosen, dict) and chosen.get("kind") == RETREAT_KIND and ":demoted:" in reason:
            self.loop_counts["retreat_no_alternative"] += 1
            reason += ":retreat_no_alternative"
        return index, reason

    def loop_summary(self) -> dict[str, Any]:
        return {**TRANSITION_DEFERRAL, "swap_cap": self.swap_cap, "energy_trans_deferral": self.energy_trans_deferral, "retreat_deferral": self.retreat_deferral,
                "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v8（試験の方策）: rules-v7 に、［エナジートランス］の入力で、バトル場のワザ・「にげる」の費用に近づく移動を優先する規則を加える
# （docs/tr8-energy-trans-progress-policy-design.md・docs/tr8-energy-trans-progress-policy-experiment.md）。変えるのは、既存の順位で［エナジートランス］を選んだあとの
# 入力の選び方だけ（候補の順位・rules-v7 の「にげる」の後回し・rules-v6 の往復の後回し・rules-v5 の［ダメージスワップ］の上限・同順位の抽選はそのまま）。
# 費用は静的に評価するだけで、操作できる・受理されるとは見なさない（次の候補・check・submit で確かめる）。評価できなければ rules-v7 と同じ選び方に戻す

RULES8_VERSION = 8
RULES8_DISTRIBUTION = "rules-v8-candidate+uniform-stage"
SLEEP_PARALYSIS = ("sleep", "paralysis")  # 観測の special_conditions の名前（ねむり・マヒ）。バトル場がこの状態なら、ワザ・「にげる」の目標を評価しない
PROGRESS_SEARCH_LIMIT = 4_096  # 不足の探索で調べる、足すカードの組（色ごとの枚数の組）の数の上限（超えたら評価しない）
ENERGY_TRANS_PROGRESS = {
    "version": 1, "kind": LOOP_KIND, "powers": list(ENERGY_TRANS_NAMES),
    "order": ["rules-v6 deferred moves removed first (existing restriction)",
              "tier 1: after the move an unmet goal (own active's printed attack or retreat) is met",
              "tier 2: the move reduces the deficit of a goal confirmed reachable",
              "tier 3: otherwise, or nothing evaluable: the rules-v7 choice"],
    "reachability": "from every buildable move of the inputs before the rules-v6 exclusion; the choice is made from the moves after it",
    "draw": "the existing stage-wise uniform choice restricted to the chosen tier (build_choices restriction = the moves outside it); no tuple draw; "
            "no new priority between attack and retreat",
    "d1_retreat": "retreat inputs fetched read-only for each retreat candidate presented in the same response when Energy Trans is chosen "
                  "(total_units with modifiers, per-card units); reused only for the same actor, position and candidate; not a retreat selection",
    "d2_attack": "printed cost from the fixed engine card registry, only for attacks of the own active's own printed card (route form, printed form, "
                 "no provider / payer / problem); copies, transformations and unseen modifiers or prohibitions are not evaluated",
    "d3_draw": "transfer_moves + build_choices restriction (stage-wise uniform)",
    "d4_keep_met": "within the chosen tier, moves that keep every currently payable goal payable are preferred; when none, the tier is kept",
    "d5_special": "attack goals only when every card on the active is a basic energy whose type matches the view's units; retreat goals use the per-card "
                  "units of the retreat inputs; a moved card that is not basic energy makes the inputs not evaluable",
    "payment": "attack: colour symbols one unit each (bipartite), colourless by the rest; colourless units never pay colour symbols (cards.can_pay_with_units). "
               "retreat: a subset of the active's cards whose unit sum is within total_units (cards not split; actions._choose_by_units)",
    "not_evaluated": "sleep / paralysis, energy units undetermined, view or inputs unavailable, retreat inputs withheld / refused / cost not evaluated, "
                     "search limit: tier 3 (rules-v7 choice)"}


def _own_player(view: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(view, dict) or not view.get("ok") or not isinstance(view.get("observation"), dict):
        return None
    obs = view["observation"]
    me = obs.get("viewer", view.get("viewer"))
    own = [p for p in obs.get("players") or [] if isinstance(p, dict) and p.get("player") == me]
    return own[0] if len(own) == 1 else None


def can_pay_units(cost: list[str], units: list) -> bool:
    """``kyuura_engine.cards.can_pay_with_units`` と同じ割り当て（道具はエンジンを import しないので同じ規則を持つ）。色の記号には、その色になれる 1 個を 1 つずつ
    割り当て、無色の記号は残りのどの 1 個でも払う。無色の 1 個は色の記号を払えない。"""
    units = [frozenset(u) for u in units]
    if len(units) < len(cost):
        return False
    colored = [c for c in cost if c != "colorless"]
    owner: dict[int, int] = {}

    def assign(symbol: int, seen: set[int]) -> bool:
        for j, kinds in enumerate(units):
            if colored[symbol] in kinds and j not in seen:
                seen.add(j)
                if j not in owner or assign(owner[j], seen):
                    owner[j] = symbol
                    return True
        return False
    return all(assign(i, set()) for i in range(len(colored)))


def retreat_payable(total: tuple[int, int], card_units: list[int]) -> bool:
    """「にげる」の支払いの組があるか: カードの部分集合で、単位の合計が total_units の範囲に入るもの（1 枚で 2 個のカードは分けない）。"""
    lo, hi = total
    sums = {0}
    for u in card_units:
        sums |= {s + u for s in sums}
    return any(lo <= s <= hi for s in sums)


class _Goal:
    """評価する目標（バトル場のワザ 1 つか、「にげる」の候補 1 つ）。``met(extra, removed)`` は、カード（番号 → 単位）を足し・外したあとに費用を満たすか。"""

    def __init__(self, kind: str, label: str, source: str, *, cost=None, units=None, card_units=None, total=None):
        self.kind, self.label, self.source = kind, label, source
        self.cost, self.units = cost, units  # ワザ: 費用の記号・バトル場のカードごとの単位 {番号: [[色]...]}
        self.card_units, self.total = card_units, total  # にげる: バトル場のカードごとの単位の数 {番号: 個}・total_units

    def met(self, extra: list[list[list[str]]], removed: frozenset = frozenset()) -> bool:
        if self.kind == "attack":
            units = [u for card, us in self.units.items() if card not in removed for u in us] + [u for us in extra for u in us]
            return can_pay_units(self.cost, units)
        cards = [n for card, n in self.card_units.items() if card not in removed] + [len(us) for us in extra]
        return retreat_payable(self.total, cards)


def _deficit(goal: _Goal, base_extra: list, movable: list[list[list[str]]]) -> int | None:
    """足りない最小のカード枚数（``movable`` はバトル場へ移せるカードの単位の並び）。足しても満たせなければ None。同じ単位のカードはまとめて数える。
    探索の組が上限を超えたら ``OverflowError``（評価しない）。"""
    groups = Counter(json.dumps(us, sort_keys=True) for us in movable)
    kinds = sorted(groups)
    total = 1
    for k in kinds:
        total *= groups[k] + 1
    if total > PROGRESS_SEARCH_LIMIT:
        raise OverflowError("progress_search_limit")
    best = None
    for counts in itertools.product(*[range(groups[k] + 1) for k in kinds]):
        n = sum(counts)
        if best is not None and n >= best:
            continue
        extra = list(base_extra) + [json.loads(k) for k, c in zip(kinds, counts) for _ in range(c)]
        if goal.met(extra):
            best = n
    return best


class EnergyTransProgressRulePolicy(RetreatDeferralRulePolicy):
    """rules-v8: rules-v7 に、既存の順位で［エナジートランス］を選んだあとの入力（移動元 → エネルギー → 移動先）を、バトル場のワザ・「にげる」の費用に近づく組から
    選ぶ規則を加える（docs/tr8-energy-trans-progress-policy-design.md の D1〜D5 を確定した形）。

    - ランナーの差し込み口（この方策だけが持つ）: ``wants_retreat_inputs(candidate)``（［エナジートランス］を選んだとき真）、
      ``progress_retreat_inputs(items)``（同じ応答の「にげる」の候補の inputs。読み取り専用で取得した値・同じ局面で取得済みの値）、``last_progress``（試みの記録）
    - 入力の制限（``input_restriction``）: rules-v6 の結果（外す組・DEFER_ALL・None）を先に求め、DEFER_ALL ならそのまま返す。残りの組を優先 1・2・3 に分け、
      組がある最上位の段（D4 で、払える費用を保つ組があればその組）だけを残す制限を返す。優先 3 で絞らないときは rules-v6 の結果をそのまま返す（rules-v7 と同じ）
    - 到達できるかは rules-v6 の除外の前の全組から判定し、選ぶのは除外のあとの組から。組を推測で外さない（評価できなければ絞らない）"""

    # rules-v10（試験）: 真なら、基本エネルギーカードでないカードの移動を採点の外にして、基本エネルギーカードの移動だけを評価する（``ENERGY_TRANS_BASIC_MOVES``）。
    # rules-v8・rules-v9 は偽（基本でないカードの移動が 1 つでもあれば、入力全体を評価しない）
    progress_basic_moves_only = False

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap)
        self.version = RULES8_VERSION
        self.distribution = RULES8_DISTRIBUTION
        self.energy_trans_progress = ENERGY_TRANS_PROGRESS
        self._cards = cards or {}
        self._view: dict[str, Any] | None = None
        self._retreat_items: list[dict[str, Any]] = []
        self.last_progress: dict[str, Any] | None = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        self._view = view

    def wants_retreat_inputs(self, candidate: dict[str, Any]) -> bool:
        return et_target(candidate)

    def progress_retreat_inputs(self, items: list[dict[str, Any]]) -> None:
        self._retreat_items = list(items)

    def input_restriction(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed):
        base = super().input_restriction(candidate, stages, allowed)
        self.last_progress = None
        if not et_target(candidate):
            return base
        items, self._retreat_items = self._retreat_items, []
        if base == DEFER_ALL:
            return base
        record, restriction = self._progress(stages, allowed, base if isinstance(base, frozenset) else frozenset(), items)
        self.last_progress = record
        self.loop_counts["progress_" + record["result"].split(":")[0]] += 1
        if record["result"].startswith("unevaluable"):
            self.loop_counts["progress_" + record["result"]] += 1
        return base if restriction is None else restriction

    # -- 目標の組み立て
    def _goals(self, active: dict[str, Any], items: list[dict[str, Any]], skipped: Counter) -> list[_Goal]:
        goals: list[_Goal] = []
        cards = self._cards
        attached = [e for e in active.get("energy") or [] if isinstance(e, dict)]
        basic = all((cards.get(e.get("card_id")) or {}).get("basic_energy") for e in attached)
        per_card = {e.get("card"): [[(cards.get(e.get("card_id")) or {}).get("provides")]] for e in attached} if basic else {}
        view_units = sorted(json.dumps(sorted(u)) for u in active.get("energy_units") or [])
        card_units = sorted(json.dumps(us[0]) for us in per_card.values())
        units_match = basic and view_units == card_units
        form = active.get("form") or {}
        for a in active.get("attacks") or []:
            if not isinstance(a, dict):
                continue
            why = None
            if a.get("route") != "form" or form.get("kind") != "printed" or a.get("card_id") != active.get("card_id"):
                why = "attack_not_own_printed"
            elif a.get("provider") is not None or a.get("payer") is not None or a.get("problem") is not None:
                why = "attack_provider_payer_or_problem"
            elif not basic:
                why = "attack_special_energy_on_active"
            elif not units_match:
                why = "attack_units_differ_from_cards"
            else:
                printed = ((cards.get(a.get("card_id")) or {}).get("attacks") or [])
                idx = a.get("attack_index")
                if type(idx) is not int or not 0 <= idx < len(printed):
                    why = "attack_not_in_registry"
            if why is not None:
                skipped[why] += 1
                continue
            goals.append(_Goal("attack", f"attack:{a.get('attack_index')}", "registry", cost=list(printed[idx]), units=per_card))
        for item in items:
            why = item.get("status")
            stages = item.get("stages")
            discard = [s for s in stages or [] if isinstance(s, dict) and s.get("role") == "discard"]
            if why == "ok":
                if len(discard) != 1 or "cost_evaluation" in discard[0] or not isinstance(discard[0].get("total_units"), dict):
                    why = "retreat_discard_unrecognized"
                else:
                    d = discard[0]
                    opts = [o for o in d.get("options") or [] if isinstance(o, dict)]
                    lo, hi = d["total_units"].get("min"), d["total_units"].get("max")
                    if any(type(o.get("units")) is not int or type(o.get("card")) is not int for o in opts) or type(lo) is not int or type(hi) is not int:
                        why = "retreat_units_unrecognized"
                    elif d.get("count") != {"min": 0, "max": len(opts)} and not (lo == 0 and hi == 0):
                        why = "retreat_count_shape"
            if why != "ok":
                skipped[f"retreat_{why}" if not str(why).startswith("retreat_") else why] += 1
                continue
            goals.append(_Goal("retreat", "retreat", item.get("source"), card_units={o["card"]: o["units"] for o in opts}, total=(lo, hi)))
        return goals

    def _progress(self, stages, allowed, excluded: frozenset, items) -> tuple[dict[str, Any], frozenset | None]:
        from .actions import DEEP_PROCESSABILITY, transfer_moves
        skipped: Counter = Counter()

        def out(result, **extra):
            return {"result": result, **extra, **({"skipped": dict(sorted(skipped.items()))} if skipped else {})}, None

        moves = transfer_moves(stages, allowed) if frozenset(allowed) == DEEP_PROCESSABILITY else None
        if moves is None:
            return out("unevaluable:inputs_shape")
        me = _own_player(self._view)
        active = (me or {}).get("active")
        if me is None:
            return out("unevaluable:view_unavailable")
        if not isinstance(active, dict) or type(active.get("pokemon_id")) is not int:
            return out("unevaluable:no_active")
        if active.get("energy_units_determined") is not True or not isinstance(active.get("energy_units"), list):
            return out("unevaluable:active_units_undetermined")
        if any(c in SLEEP_PARALYSIS for c in active.get("special_conditions") or []):
            return out("unevaluable:sleep_or_paralysis")
        aid = active["pokemon_id"]
        card_of = {o.get("card"): o.get("card_id") for o in (stages[1].get("options") or []) if isinstance(o, dict)}
        unit_of = {}
        special = set()  # rules-v10: 採点の外にした移動（基本エネルギーカードでないカード）
        for move in moves:
            _s, e, _t = move
            d = self._cards.get(card_of.get(e)) or {}
            if not d.get("basic_energy") or not d.get("provides"):
                if not self.progress_basic_moves_only:
                    return out("unevaluable:moved_card_not_basic")
                special.add(move)
                continue
            unit_of[e] = [[d["provides"]]]
        if special and len(special) == len(moves):
            return out("unevaluable:moved_card_not_basic")  # rules-v10: 基本エネルギーカードの移動がない
        goals = self._goals(active, items, skipped)
        if not goals:
            return out("unevaluable:no_evaluable_goal", moves=len(moves), excluded_v6=len(excluded & moves))
        movable = {e: unit_of[e] for s, e, t in moves if t == aid and s != aid and e in unit_of}  # 到達の判定は rules-v6 の除外の前の全組（rules-v10 は基本の移動だけ）
        try:
            met_now = [g.met([]) for g in goals]
            deficits = [0 if m else _deficit(g, [], list(movable.values())) for g, m in zip(goals, met_now)]
            choosable = sorted(moves - excluded)
            tiers, keeps = {}, {}
            for move in choosable:
                s, e, t = move
                if move in special:
                    tiers[move], keeps[move] = 3, None  # rules-v10: 採点しない（優先 1・2 にならない）
                elif t == aid and s != aid:
                    extra, rest = [unit_of[e]], [u for c, u in movable.items() if c != e]
                    if any(not m and g.met(extra) for g, m in zip(goals, met_now)):
                        tiers[move] = 1
                    elif any(not m and d is not None and (a := _deficit(g, extra, rest)) is not None and a < d
                             for g, m, d in zip(goals, met_now, deficits)):
                        tiers[move] = 2
                    else:
                        tiers[move] = 3
                    keeps[move] = all(g.met(extra) for g, m in zip(goals, met_now) if m)
                else:
                    tiers[move] = 3
                    removed = frozenset([e]) if s == aid else frozenset()
                    keeps[move] = all(g.met([], removed) for g, m in zip(goals, met_now) if m)
        except OverflowError:
            return out("unevaluable:search_limit", moves=len(moves))
        sizes = [sum(1 for m in choosable if tiers[m] == k) for k in (1, 2, 3)]
        tier = next(k for k in (1, 2, 3) if sizes[k - 1])
        chosen = [m for m in choosable if tiers[m] == tier]
        special_rec = {"special_moves": len(special), "special_choosable": sum(1 for m in choosable if m in special)} if special else {}
        if special and tier == 3:
            # rules-v10: 基本エネルギーカードの移動に有効な優先の組（優先 1・2）がない。特殊エネルギーを含めた従来の選び方に戻す（絞らない。D4 も当てない）
            goals_rec = [{"kind": g.kind, "label": g.label, "source": g.source, "met": m, "deficit": d} for g, m, d in zip(goals, met_now, deficits)]
            state = "reachable" if any(not m and d is not None for m, d in zip(met_now, deficits)) else "goal_met_only" if any(met_now) else "unreachable"
            return {"result": "tier3", "state": state, "moves": len(moves), "excluded_v6": len(excluded & moves), "choosable": len(choosable),
                    "tier_sizes": sizes, "chosen_set": len(choosable), "d4": None, "goals": goals_rec, "restricted": False, "fallback": "special_included",
                    **special_rec, **({"skipped": dict(sorted(skipped.items()))} if skipped else {})}, None
        d4 = None
        if any(met_now):
            kept = [m for m in chosen if keeps[m]]
            d4 = "kept" if kept and len(kept) < len(chosen) else "all_keep" if kept else "none_keep"
            if kept:
                chosen = kept
        goals_rec = [{"kind": g.kind, "label": g.label, "source": g.source, "met": m, "deficit": d} for g, m, d in zip(goals, met_now, deficits)]
        state = "reachable" if any(not m and d is not None for m, d in zip(met_now, deficits)) else "goal_met_only" if any(met_now) else "unreachable"
        record = {"result": f"tier{tier}", "state": state, "moves": len(moves), "excluded_v6": len(excluded & moves), "choosable": len(choosable),
                  "tier_sizes": sizes, "chosen_set": len(chosen), "d4": d4, "goals": goals_rec,
                  "set": sorted([list(m) for m in chosen]), **special_rec, **({"skipped": dict(sorted(skipped.items()))} if skipped else {})}
        if len(chosen) == len(choosable):
            record["restricted"] = False
            return record, None  # 絞らない: rules-v6 の結果のまま（rules-v7 と同じ選び方）
        record["restricted"] = True
        return record, frozenset(moves - frozenset(chosen))

    def loop_summary(self) -> dict[str, Any]:
        return {**TRANSITION_DEFERRAL, "swap_cap": self.swap_cap, "energy_trans_deferral": self.energy_trans_deferral, "retreat_deferral": self.retreat_deferral,
                "energy_trans_progress": self.energy_trans_progress, "counts": dict(sorted(self.loop_counts.items()))}


# ---------------------------------------------------------------- rules-v9（試験の方策）: rules-v8 に、同じ局面で未裁定として拒否された入力を避けて、別の入力・別の候補へ進む規則を加える
# （docs/tr8-rainbow-as-basic-energy-stop-analysis.md 7 章の案 C・8 章・docs/tr8-rules-v9-refused-input-experiment.md）。対象は、submit の拒否のうち、公開の結果の
# 分類が未裁定（RULING_UNRESOLVED）で continuable が真のものだけ。check の invalid・組み立ての失敗・続けられない拒否は対象にしない（今までどおり）。
# 記録は同じ主体・同じエピソード（同じ局面。受理で新しいエピソードになると消える）の (候補の中身, 入力の意味の署名) で、候補・選べるものの番号は使わない。
# 入力を選ぶのはランナー（runner._refused_filter）: 拒否済みの署名がある候補では、作れる入力をすべて列挙して拒否済みを除いた組から選ぶ（同じワザの別の入力を残す）。
# 作れる入力がすべて拒否済みと確かめた候補だけを、そのエピソードの残りで順位 8（end_turn・順位 7 より後ろ）にする。候補を消さず、ほかがなければ選ばれ、
# 入力を送らずに既存の上限（draws_per_position）で終わる。エンジンの拒否・judge の分類・停止方針は変えない

RULES9_VERSION = 9
RULES9_DISTRIBUTION = "rules-v9-candidate+uniform-stage"
RULING_UNRESOLVED = "unresolved_ruling"  # kyuura_engine.diagnostics.RULING_UNRESOLVED と同じ値（方策は kyuura_engine を import しない。テストで一致を確かめる）
REFUSED_ALL = "refused_inputs_all"  # 試みの build の値: 組み立ての前の列挙で、作れる入力がすべて同じ局面で拒否済み（組み立てず、送らない）
REFUSED_RANK = 8
REFUSED_INPUT_AVOIDANCE = {
    "version": 1,
    "target": "submit outcome rejected whose public result category is unresolved_ruling and continuable is true "
              "(check invalid, build failures and non-continuable rejections are not recorded)",
    "key": "same actor, same episode (position); (candidate identity without ids, canonical input meaning signature); option ids are not used",
    "inputs": "for a candidate with refused signatures, every buildable input is enumerated (actions.enumerate_inputs) and the choice is drawn uniformly "
              "from the unrefused ones (other inputs of the same attack stay selectable)",
    "candidate": f"rank {REFUSED_RANK} (after end_turn and rank 7) only when every buildable input of the fetched inputs is refused; candidate kept; "
                 "when only such candidates remain it is chosen, nothing is sent, and the existing draws_per_position limit applies",
    "not_evaluable": "enumeration limit or a restriction from rules-v4..v8 on the same inputs: the existing build (refused signatures still not resent)",
    "reset": "new episode (acceptance or a new decision)",
    "unchanged": "engine refusal, judge classification, stop policy, candidate ranks otherwise"}


class RefusedInputRulePolicy(EnergyTransProgressRulePolicy):
    """rules-v9: rules-v8 に、同じ局面で未裁定として拒否された入力を避ける規則を加える（``REFUSED_INPUT_AVOIDANCE``）。

    - ランナーの差し込み口（この方策だけが持つ）: ``input_refused(candidate, signature, result, signatures)``（拒否のあと。``signatures`` はその応答で作れる入力の
      署名の一覧、作れなければ None）、``refused_signatures(candidate)``（組み立ての前）、``mark_refused_all(candidate)``（組み立ての前の列挙で全部が拒否済み）
    - 候補の順位: 作れる入力がすべて拒否済みの候補を順位 ``REFUSED_RANK`` にする。ほかの順位・同順位の抽選・理由の接頭辞は rules-v8 のまま（当たったときだけ注記）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards)
        self.version = RULES9_VERSION
        self.distribution = RULES9_DISTRIBUTION
        self.refused_input_avoidance = REFUSED_INPUT_AVOIDANCE
        self._refused: dict[str, set[str]] = {}
        self._refused_all: set[str] = set()
        self._refused_demoted_now = False

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        if self._refused:
            info["refused_inputs_cleared"] = sum(len(s) for s in self._refused.values())
        self._refused, self._refused_all, self._refused_demoted_now = {}, set(), False
        return info

    def input_refused(self, candidate: dict[str, Any], signature: str, result: dict[str, Any] | None,
                      signatures: list[str] | None) -> dict[str, Any]:
        result = result if isinstance(result, dict) else {}
        category, continuable = result.get("category"), result.get("continuable")
        if category != RULING_UNRESOLVED or continuable is not True:
            self.loop_counts["refused_not_recorded"] += 1
            return {"result": "not_recorded", "category": category, "continuable": continuable}
        cid = candidate_identity(candidate)
        refused = self._refused.setdefault(cid, set())
        refused.add(signature)
        self.loop_counts["refused_recorded"] += 1
        record: dict[str, Any] = {"result": "recorded", "refused_for_candidate": len(refused)}
        if signatures is None:
            record["all_refused"] = None  # 作れる入力を列挙できない（上限など）: 候補は下げない
        else:
            remaining = [s for s in signatures if s not in refused]
            record.update({"buildable": len(signatures), "remaining": len(remaining), "all_refused": not remaining})
            if not remaining:
                self._refused_all.add(cid)
                self.loop_counts["refused_all_inputs"] += 1
        return record

    def refused_signatures(self, candidate: dict[str, Any]) -> frozenset:
        return frozenset(self._refused.get(candidate_identity(candidate), ()))

    def mark_refused_all(self, candidate: dict[str, Any]) -> None:
        self._refused_all.add(candidate_identity(candidate))
        self.loop_counts["refused_all_inputs_at_build"] += 1

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        ranks, prefix, note = super()._adjust_ranks(items, ranks, prefix)
        hit = [r is not None and isinstance(c, dict) and candidate_identity(c) in self._refused_all for r, c in zip(ranks, items)]
        n = sum(hit)
        self._refused_demoted_now = bool(n)
        if n:
            self.loop_counts["refused_choices_excluded"] += 1
        return [REFUSED_RANK if x else r for r, x in zip(ranks, hit)], prefix, note + (f":refused_excluded{n}" if n else "")

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        index, reason = super()._rule_candidate(items, context)
        chosen = items[index]
        if self._refused_demoted_now and isinstance(chosen, dict) and candidate_identity(chosen) in self._refused_all:
            self.loop_counts["refused_no_alternative"] += 1
            reason += ":refused_no_alternative"
        return index, reason

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "refused_input_avoidance": self.refused_input_avoidance}


# ---------------------------------------------------------------- rules-v10（試験の方策）: rules-v9 に、［エナジートランス］の費用評価を、基本エネルギーカードの移動だけでも
# 行う規則を加える（docs/hydro-pump-rainbow-rules-v10-v0.200.md）。rules-v8・rules-v9 は、移動できるカードに基本エネルギーカードでないもの（レインボーエネルギーなど）が
# 1 枚でもあると入力全体を unevaluable:moved_card_not_basic にしていた（0.199.0 の拡大本監査の異色の 18 回すべて）。候補の順位・既定の方式・拒否の記憶の範囲は変えない

RULES10_VERSION = 10
RULES10_DISTRIBUTION = "rules-v10-candidate+uniform-stage"
ENERGY_TRANS_BASIC_MOVES = {
    "version": 1,
    "scored": "moves of basic Energy cards in the inputs after the existing rules-v6 restriction (same tiers 1 / 2, same D4, same stage-wise uniform draw)",
    "reachability": "from the basic-card moves of every buildable move before the rules-v6 exclusion",
    "not_scored": "moves of cards that are not basic Energy (Rainbow Energy and other special Energy): never tier 1 / 2",
    "fallback": "when no basic-card move is tier 1 or 2, no restriction (the previous choice, special Energy moves included); when every move is "
                "a non-basic card, unevaluable:moved_card_not_basic as before",
    "unchanged": "costs whose units or colours are not determined stay unevaluable (special energy on the active for attack goals, undetermined units); "
                 "basic-only inputs: the rules-v8 evaluation; candidate ranks, default modes, refused-input memory (rules-v9)"}


class BasicMovesProgressRulePolicy(RefusedInputRulePolicy):
    """rules-v10: rules-v9 に ``ENERGY_TRANS_BASIC_MOVES`` を加える（``progress_basic_moves_only`` を真にするだけ。ほかの規則・順位は rules-v9 のまま）。"""

    progress_basic_moves_only = True

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards)
        self.version = RULES10_VERSION
        self.distribution = RULES10_DISTRIBUTION
        self.energy_trans_basic_moves = ENERGY_TRANS_BASIC_MOVES

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "energy_trans_basic_moves": self.energy_trans_basic_moves}


# ---------------------------------------------------------------- rules-v11（試験の方策）: rules-v10 に、同じ番のあいだ、守る特殊能力で未裁定として拒否された操作を、盤面が変わっても
# 同じカード・同じ使い方・同じ保護対象に戻ったときは送り直さない規則を加える（docs/vai-lb1-turn-memory-v0.250.md）。0.250.0 の全デッキ監査で、［でんせつのからだ］のバトル場の
# ポケモンへのトレーナー（ポケモンいれかえ・プラスパワー）が LB1 で拒否されたあと、にげるエネルギー 0 の「にげる」の受理で局面が変わるたびに rules-v9 の記憶が消え、
# 同じ番に最大 28 回送り直された（docs/all-decks-audit-v0.250.md 6 章）。記憶は rules-v9 と同じ拒否（公開の結果が未裁定・continuable）のうち、公開の結果の
# diagnostic_id が ``TURN_MEMORY_CODES`` の表にあるものだけ。保護対象は、本人の観測のバトル場のポケモンのうち、表の特殊能力の名前を ``powers`` に持つもの
# （持ち主, pokemon_id）。エンジンの拒否・LB1 の裁定・候補の API・judge・停止方針は変えない

RULES11_VERSION = 11
RULES11_DISTRIBUTION = "rules-v11-candidate+uniform-stage"
# 診断コード → 守る特殊能力の公開の名前（本人の観測の ``powers[].name_ja``）。方策の表で、エンジンの分岐ではない
TURN_MEMORY_CODES = {"UNRESOLVED_LEGEND_BODY_TRAINER_TARGET": "でんせつのからだ"}
TURN_REFUSAL_MEMORY = {
    "version": 1,
    "target": "submit outcome rejected whose public result category is unresolved_ruling, continuable is true and diagnostic_id is in the "
              "code table (UNRESOLVED_LEGEND_BODY_TRAINER_TARGET -> power でんせつのからだ); other codes keep the rules-v9 memory only",
    "key": "same actor, same turn; (code, usage, protected target). usage = candidate kind and candidate without ids + input meaning with the "
           "hand card uid replaced by its card_id (same card, other copies included; other inputs and Pokemon targets stay distinct). "
           "protected target = the active Pokemon (owner, pokemon_id) in the actor's public view whose powers list the code's power",
    "suppression": "before a candidate with inputs is built, every buildable input whose usage matches an entry with the same protected target "
                   "and the same public protection context is removed (rules-v9 filter); when all are removed the candidate goes to rank 8 "
                   "for the episode; nothing is sent",
    "reevaluation": "the entry does not apply when the protected target differs (another active, no protected active) or the public protection "
                    "context differs (protector card, form, powers and special conditions; powers of the other Pokemon in play; trainer "
                    "effects and locks; stadium)",
    "unidentified": "no active with the code's power in the public view: not recorded (rules-v9 same-position memory only)",
    "reset": "turn change (segment, turn of the actor's public view)",
    "counts": "suppressions (turn_memory_suppressed_inputs, turn_memory_suppressed_builds, turn_memory_candidate_excluded) are counted "
              "apart from real refusals (submit outcome rejected)",
    "unchanged": "engine refusal, LB1 ruling, candidate API, judge classification, stop policy, rules-v10 ranks and draws otherwise"}


def _usage_option(option: dict[str, Any]) -> dict[str, Any]:
    out = _strip(option)
    if "card_id" in out:
        out.pop("card", None)  # 手札のカードの番号を除く（同じカードの別の写しも同じ使い方）。場のポケモンの pokemon_id は残す
    return out


def usage_key(candidate: dict[str, Any], meaning: list[dict[str, Any]]) -> str:
    """rules-v11: 同じカード・同じ使い方の鍵（候補の種類と中身・入力の意味。カードの番号は card_id に置きかえる）。"""
    items = [{"stage": m.get("stage"), **({"value": m["value"]} if "value" in m else {"option": _usage_option(m.get("option") or {})})} for m in meaning]
    return _canon({"kind": candidate.get("kind"), "candidate": _strip(candidate), "input": items})


def protected_target(view: dict[str, Any] | None, power_name: str) -> tuple | None:
    """rules-v11: 本人の観測で、特殊能力 ``power_name`` を持つバトル場のポケモン（(持ち主, pokemon_id) の並び）。識別できなければ None。"""
    players = ((view or {}).get("observation") or {}).get("players")
    if not isinstance(players, list):
        return None
    found = []
    for owner, side in enumerate(players):
        active = side.get("active") if isinstance(side, dict) else None
        if isinstance(active, dict) and any(isinstance(p, dict) and p.get("name_ja") == power_name for p in active.get("powers") or []):
            if active.get("pokemon_id") is None:
                return None
            found.append((owner, active["pokemon_id"]))
    return tuple(found) or None


def protection_context(view: dict[str, Any] | None, protected: tuple) -> str:
    """rules-v11: 守りがはたらくかに関わりうる公開の値（保護対象のカード・姿・特殊能力・特殊状態、ほかの場のポケモンの特殊能力、トレーナーの効果と禁止、スタジアム）。
    場所の入れかわり（にげる）だけでは変わらない（ほかのポケモンの特殊能力は場所を問わない集まり）。"""
    obs = (view or {}).get("observation") or {}
    ids = set(protected)
    mine, others = [], []
    for owner, side in enumerate(obs.get("players") or []):
        side = side if isinstance(side, dict) else {}
        active = side.get("active")
        for pokemon in [active] + list(side.get("bench") or []):
            if not isinstance(pokemon, dict):
                continue
            powers = sorted(_canon(_strip(p)) for p in pokemon.get("powers") or [] if isinstance(p, dict))
            if pokemon is active and (owner, pokemon.get("pokemon_id")) in ids:
                mine.append([owner, pokemon.get("pokemon_id"), pokemon.get("card_id"), (pokemon.get("form") or {}).get("card_id"), powers,
                             sorted(_canon(c) for c in pokemon.get("special_conditions") or [])])
            else:
                others.extend([owner, p] for p in powers)
    return _canon({"protected": sorted(mine), "other_powers": sorted(others), "trainer_effects": sorted(_canon(e) for e in obs.get("trainer_effects") or []),
                   "trainer_locks": sorted(_canon(e) for e in obs.get("trainer_locks") or []), "stadium": _canon(obs.get("stadium"))})


class TurnRefusalMemoryRulePolicy(BasicMovesProgressRulePolicy):
    """rules-v11: rules-v10 に ``TURN_REFUSAL_MEMORY`` を加える。

    - ランナーの差し込み口（この方策だけが持つ）: ``turn_input_refused(candidate, meaning, result)``（拒否のあと。rules-v9 の ``input_refused`` のあと）、
      ``turn_memory_active(candidate)``・``turn_memory_signatures(candidate, tuples, why)``（組み立ての前。返した署名を rules-v9 の拒否済みの署名に足して除く）
    - 候補の順位・抽選は rules-v10 のまま（作れる入力がすべて除かれた候補は rules-v9 と同じ順位 8）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards)
        self.version = RULES11_VERSION
        self.distribution = RULES11_DISTRIBUTION
        self.turn_refusal_memory = TURN_REFUSAL_MEMORY
        self._tm_turn = None
        self._tm: dict[tuple, str] = {}  # (コード, 種類, 使い方, 保護対象) → 拒否のときの守りの公開の値
        self._tm_view: dict[str, Any] | None = None
        self._tm_hit_now = False
        self.last_turn_memory: dict[str, Any] | None = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        self._tm_view = view
        turn = turn_of(view) if isinstance(view, dict) else None
        if turn != self._tm_turn:
            if self._tm:
                self.loop_counts["turn_memory_cleared"] += len(self._tm)
            self._tm_turn, self._tm = turn, {}

    def turn_input_refused(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], result: dict[str, Any] | None) -> dict[str, Any]:
        result = result if isinstance(result, dict) else {}
        code = result.get("diagnostic_id")
        if result.get("category") != RULING_UNRESOLVED or result.get("continuable") is not True or code not in TURN_MEMORY_CODES:
            self.loop_counts["turn_memory_not_recorded"] += 1
            return {"result": "not_recorded", "code": code}
        if not meaning:
            self.loop_counts["turn_memory_not_recorded"] += 1
            return {"result": "not_recorded:no_inputs", "code": code}
        protected = protected_target(self._tm_view, TURN_MEMORY_CODES[code])
        if protected is None:
            self.loop_counts["turn_memory_unidentified"] += 1
            return {"result": "unidentified", "code": code}
        key = (code, candidate.get("kind"), usage_key(candidate, meaning), protected)
        self._tm[key] = protection_context(self._tm_view, protected)
        self.loop_counts["turn_memory_recorded"] += 1
        return {"result": "recorded", "code": code, "protected": [list(p) for p in protected], "entries": len(self._tm)}

    def turn_memory_active(self, candidate: dict[str, Any]) -> bool:
        self._tm_hit_now = False
        kind = candidate.get("kind")
        return any(k == kind for _code, k, _usage, _p in self._tm)

    def turn_memory_signatures(self, candidate: dict[str, Any], tuples, why: str | None) -> frozenset:
        record: dict[str, Any] = {"entries": len(self._tm)}
        self.last_turn_memory = record
        self._tm_hit_now = False
        if tuples is None:
            record["result"] = f"not_applied:{why}"
            self.loop_counts["turn_memory_not_applied"] += 1
            return frozenset()
        now: dict[str, tuple] = {}
        for code, _k, _usage, _p in self._tm:
            if code not in now:
                prot = protected_target(self._tm_view, TURN_MEMORY_CODES[code])
                now[code] = (prot, None if prot is None else protection_context(self._tm_view, prot))
        hits, other_target, changed, hit_cards = set(), 0, 0, []
        for _choices, meaning, signature in tuples:
            usage = usage_key(candidate, meaning)
            for (code, _k, u, prot), context in self._tm.items():
                if u != usage:
                    continue
                current, current_context = now[code]
                if current != prot:
                    other_target += 1
                elif current_context != context:
                    changed += 1
                else:
                    hits.add(signature)
                    hit_cards.extend(m["option"]["card_id"] for m in meaning  # 使うカード（場のポケモンの選べるものは除く）
                                     if isinstance(m.get("option"), dict) and m["option"].get("card_id") and "pokemon_id" not in m["option"])
                    break
        record.update({"buildable": len(tuples), "suppressed": len(hits), "other_target": other_target, "context_changed": changed,
                       "result": "suppressed" if hits else "no_match"})
        if hits:
            record["suppressed_cards"] = sorted(hit_cards)
        if hits:
            self._tm_hit_now = True
            self.loop_counts["turn_memory_suppressed_builds"] += 1
            self.loop_counts["turn_memory_suppressed_inputs"] += len(hits)
        if changed:
            self.loop_counts["turn_memory_context_changed"] += changed
        if other_target:
            self.loop_counts["turn_memory_other_target"] += other_target
        return frozenset(hits)

    def mark_refused_all(self, candidate: dict[str, Any]) -> None:
        super().mark_refused_all(candidate)
        if self._tm_hit_now:
            self.loop_counts["turn_memory_candidate_excluded"] += 1

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "turn_refusal_memory": self.turn_refusal_memory}


# ---------------------------------------------------------------- rules-v12（試験の方策）: rules-v11 に、目標のない［エナジートランス］の連続を、局面を限って番を終える規則を加える
# （docs/energy-trans-limit-analysis-v0.254.md 4 章の 2 案目・docs/energy-trans-turn-cap-rules-v12-v0.254.md）。0.250.0 の全デッキ監査で、バトル場のポケモンがマヒで、
# 候補が［エナジートランス］と番を終えることだけの番に、2 匹のフシギバナの［エナジートランス］が 493 回・354 回受理され、局の受理の上限 1,000 に達した。
# 回数の初期値 6 は rules-v5 の［ダメージスワップ］の上限（SWAP_CAP）に合わせた。3 つの条件がそろわない局面の選択は rules-v11 のまま。候補を消さず、合法性を判定しない

RULES12_VERSION = 12
RULES12_DISTRIBUTION = "rules-v12-candidate+uniform-stage"
ENERGY_TRANS_CAP = 6
ENERGY_TRANS_TURN_CAP = {
    "version": 1, "kind": LOOP_KIND, "powers": list(ENERGY_TRANS_NAMES), "cap": ENERGY_TRANS_CAP,
    "count": "own accepted Energy Trans in the own (segment, turn), all holders summed; rejected, unbuildable, suppressed and restricted-out attempts "
             "are not counted; other accepted operations do not reset",
    "conditions": ["accepted this turn >= cap",
                   "own active (actor's public view) is asleep or paralyzed (special_conditions sleep / paralysis)",
                   "every candidate presented by the candidate API is an Energy Trans declaration or end_turn, and end_turn is among the choosable ones"],
    "effect": "when all three hold, end_turn is chosen (no draw); otherwise the rules-v11 choice",
    "not_applicable": "view unavailable or no active: rules-v11 choice",
    "base": "rules-v11", "reset": "turn change",
    "unchanged": "default mode, engine, accepted limit per game, rules-v11 choice in every other situation"}


class EnergyTransTurnCapRulePolicy(TurnRefusalMemoryRulePolicy):
    """rules-v12: rules-v11 に ``ENERGY_TRANS_TURN_CAP`` を加える。

    - 数えるのは本人の［エナジートランス］の受理だけ（``accepted_input``。持ち主をまたいで合計）。番（本人の観測の（区間, 番））が変われば 0 に戻す
    - 3 つの条件（回数が ``cap`` 以上・本人の観測のバトル場のポケモンがねむりかマヒ・候補の API が示した候補が［エナジートランス］と番を終えることだけ）が
      そろったときだけ、番を終える候補を選ぶ（抽選しない）。ほかの局面は rules-v11 の選択"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None, et_cap: int = ENERGY_TRANS_CAP):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards)
        if type(et_cap) is not int or et_cap < 1:
            raise ValueError("et_cap は 1 以上の整数")
        self.version = RULES12_VERSION
        self.distribution = RULES12_DISTRIBUTION
        self.energy_trans_turn_cap = {**ENERGY_TRANS_TURN_CAP, "cap": et_cap}
        self.et_cap = et_cap
        self._et_count = 0
        self._et_count_turn = None
        self.last_et_cap: dict[str, Any] | None = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        if self._turn != self._et_count_turn:
            if self._et_count >= self.et_cap:
                self.loop_counts["et_cap_turn_resets_at_cap"] += 1
            self._et_count_turn, self._et_count = self._turn, 0

    def accepted_input(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], position: int) -> None:
        super().accepted_input(candidate, meaning, position)
        if et_target(candidate):
            self._et_count += 1
            self.loop_counts["et_cap_accepted_counted"] += 1
            if self._et_count == self.et_cap:
                self.loop_counts["et_cap_reached"] += 1

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        if self._et_count:
            info["et_count"] = {"accepted_this_turn": self._et_count, "cap": self.et_cap}
        return info

    def _et_cap_applies(self, items, context) -> tuple[int | None, str]:
        if self._et_count < self.et_cap:
            return None, "below_cap"
        me = _own_player(self._view)
        active = (me or {}).get("active")
        if not isinstance(active, dict):
            return None, "no_active_view"
        if not any(c in SLEEP_PARALYSIS for c in active.get("special_conditions") or []):
            return None, "active_not_asleep_or_paralyzed"
        presented = (((context or {}).get("candidates") or {}).get("candidates"))
        if not isinstance(presented, list) or not presented:
            return None, "candidates_unavailable"
        if not all(isinstance(c, dict) and (c.get("kind") == "end_turn" or et_target(c)) for c in presented):
            return None, "other_candidates"
        ends = [i for i, c in enumerate(items) if isinstance(c, dict) and c.get("kind") == "end_turn"]
        if not ends:
            return None, "end_turn_not_choosable"
        return ends[0], "applied"

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        index, why = self._et_cap_applies(items, context)
        self.last_et_cap = {"accepted_this_turn": self._et_count, "cap": self.et_cap, "result": why}
        if self._et_count >= self.et_cap:
            self.loop_counts[f"et_cap_check:{why}"] += 1
        if index is not None:
            return index, f"rule12:et_cap{self._et_count}:end_turn"
        return super()._rule_candidate(items, context)

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "energy_trans_turn_cap": self.energy_trans_turn_cap}


# ---------------------------------------------------------------- rules-v13（試験の方策）: rules-v12 に、同じ局面で続行可能な失敗をした（候補, 入力）を選び直さない規則を加える
# （docs/failed-input-reselection-rules-v13-v0.254.md）。0.254.0 の全デッキ監査で、番を終える候補があるのに、check で弾かれた「にげる」（CANDIDATE_NOT_EXECUTABLE。2 局）と
# submit で未対応として拒否された［オウムがえし］（UNSUPPORTED_MIRROR_MOVE_ATTACK。1 局）を、同じ局面で 64 回選び直して no_progress になった
# （docs/all-decks-audit-v0.254.md）。rules-v9 の記憶は未裁定の拒否だけで、check の invalid・submit の refused・未対応の拒否を数えなかった。
# 候補を消さず、合法性を判定しない。続行できない拒否・failed・状態の不整合は今までどおりその時点で止める

RULES13_VERSION = 13
RULES13_DISTRIBUTION = "rules-v13-candidate+uniform-stage"
FAILED_STAGES = ("check_invalid", "submit_refused", "submit_rejected")
FAILED_INPUT_RESELECTION = {
    "version": 1,
    "target": "continuable failures in the same position: check invalid (any refusal code), submit refused (any refusal code), submit rejected whose "
              "public result has continuable true (any category). Build failures keep the existing unbuildable exclusion",
    "key": "same actor, same episode (position); (candidate identity without ids, canonical input meaning signature) — the same signature as the "
           "runner's tried set",
    "inputs": "a candidate with failed signatures is built from the enumerated buildable inputs minus the failed ones (rules-v9 filter; other inputs "
              "of the same candidate stay selectable)",
    "candidate": "when every buildable input of a candidate has failed (a candidate without inputs: its one failure), the candidate is removed from "
                 "the choice for the episode and the rules-v12 choice is made among the others (same priorities; end_turn when only it remains)",
    "forced": "when every choosable candidate is exhausted (no end_turn or other alternative), the runner stops with no_progress, reason "
              "failed_alternatives_exhausted, and records the exhausted candidates; nothing is sent",
    "not_continuable": "submit rejected whose public result is not continuable: the runner stops at once (halted_known / halted_unclassified from the "
                       "host status, otherwise no_progress reason rejected_not_continuable)",
    "not_evaluable": "enumeration limit or a rules-v4..v8 input restriction: the existing build (failed signatures still not resent; draws limit applies)",
    "reset": "new episode (acceptance moves to the next position, or a new decision)",
    "base": "rules-v12",
    "unchanged": "engine refusal, judge classification, failed / state_integrity stops, rules-v12 choice before the first failure of a position"}


class FailedInputRulePolicy(EnergyTransTurnCapRulePolicy):
    """rules-v13: rules-v12 に ``FAILED_INPUT_RESELECTION`` を加える。

    - ランナーの差し込み口（この方策だけが持つ）: ``input_failed(candidate, signature, stage, result, signatures)``（check の invalid・submit の refused・
      rejected のあと。``signatures`` はその応答で作れる入力の署名の一覧、作れなければ None）。``refused_signatures``（組み立ての前）は rules-v9 の拒否済みと
      失敗済みの和。``alternatives_exhausted``（候補の選択のあと）が真なら、ランナーは送らずに止める
    - 候補の選択: 作れる入力がすべて失敗済みの候補を除いて rules-v12 の選択をする（除いた残りがなければ、強制の場面として止める印を立てる）"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None, et_cap: int = ENERGY_TRANS_CAP):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards, et_cap=et_cap)
        self.version = RULES13_VERSION
        self.distribution = RULES13_DISTRIBUTION
        self.failed_input_reselection = FAILED_INPUT_RESELECTION
        self._failed: dict[str, set[str]] = {}
        self._exhausted: dict[str, str] = {}  # 候補の中身 → 最後の失敗の段
        self.alternatives_exhausted = False
        self.last_exhausted: list[str] = []

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        if self._failed:
            info["failed_inputs_cleared"] = sum(len(s) for s in self._failed.values())
        self._failed, self._exhausted = {}, {}
        self.alternatives_exhausted, self.last_exhausted = False, []
        return info

    def input_failed(self, candidate: dict[str, Any], signature: str, stage: str, result: dict[str, Any] | None,
                     signatures: list[str] | None) -> dict[str, Any]:
        if stage not in FAILED_STAGES:
            raise ValueError(f"知らない失敗の段 {stage!r}")
        result = result if isinstance(result, dict) else {}
        record: dict[str, Any] = {"stage": stage}
        if stage == "submit_rejected":
            record.update({"category": result.get("category"), "diagnostic_id": result.get("diagnostic_id"), "continuable": result.get("continuable")})
            if result.get("continuable") is not True:
                self.loop_counts["failed_not_continuable"] += 1
                record["result"] = "stop:not_continuable"
                return record
        else:
            record["code"] = result.get("code")
        cid = candidate_identity(candidate)
        failed = self._failed.setdefault(cid, set())
        failed.add(signature)
        self.loop_counts[f"failed_recorded:{stage}"] += 1
        record.update({"result": "recorded", "failed_for_candidate": len(failed)})
        if signatures is None:
            record["all_failed"] = None  # 作れる入力を列挙できない（上限など）: 候補は除かない
        else:
            remaining = [s for s in signatures if s not in failed]
            record.update({"buildable": len(signatures), "remaining": len(remaining), "all_failed": not remaining})
            if not remaining:
                self._exhausted[cid] = stage
                self.loop_counts["failed_all_inputs"] += 1
        return record

    def refused_signatures(self, candidate: dict[str, Any]) -> frozenset:
        return super().refused_signatures(candidate) | frozenset(self._failed.get(candidate_identity(candidate), ()))

    def mark_refused_all(self, candidate: dict[str, Any]) -> None:
        cid = candidate_identity(candidate)
        if cid in self._failed:  # 失敗済みの入力を除いた結果、作れる入力が残らなかった（rules-v9 の拒否済みとの和）
            self._exhausted.setdefault(cid, "at_build")
            self.loop_counts["failed_all_inputs_at_build"] += 1
        super().mark_refused_all(candidate)

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        self.alternatives_exhausted, self.last_exhausted = False, []
        out = [i for i, c in enumerate(items) if isinstance(c, dict) and candidate_identity(c) in self._exhausted]
        if not out:
            return super()._rule_candidate(items, context)
        keep = [i for i in range(len(items)) if i not in set(out)]
        self.last_exhausted = [items[i].get("kind") for i in out]
        if not keep:
            self.alternatives_exhausted = True
            self.loop_counts["failed_alternatives_exhausted"] += 1
            return out[0], f"rule13:failed_alternatives_exhausted{len(out)}"
        self.loop_counts["failed_choices_excluded"] += 1
        index, reason = super()._rule_candidate([items[i] for i in keep], context)
        return keep[index], f"{reason}:failed_excluded{len(out)}"

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "failed_input_reselection": self.failed_input_reselection}


# ---------------------------------------------------------------- rules-v14（試験の方策）: rules-v13 に、配置だけを変える「にげる」の同じ番の反復を後回しにする規則を加える
# （docs/accept-cap-l117-analysis-v0.254.md 6 章・docs/retreat-repeat-rules-v14-v0.254.md）。0.254.0 の全デッキ監査で、にげるエネルギー 0 のポケモンだけの L117 が、
# エネルギーを使わず配置だけを変える「にげる」を 1 つの番に十数〜三十数回選び、受理 1,000 回のうち 794 回・827 回を占めて局の受理の上限に達した。rules-v2 の反復の抑止は
# （新しいバトル場のポケモンのベンチの番号, ポケモン）の鍵で数えるので、配置が回るたびに別の鍵になり、反復を止めなかった。
# 候補を消さず、合法性を判定しない。エンジン・受理の上限・ほかの候補の順位は変えない

RULES14_VERSION = 14
RULES14_DISTRIBUTION = "rules-v14-candidate+uniform-stage"
RETREAT_RANK_FIELDS = ("special_conditions", "persistent_effects", "markers", "trainers")  # にげる前のバトル場・入れ替える控えのどちらかに 1 つでもあれば、配置だけとは確かめられない
RETREAT_FIELD_EFFECTS = ("trainer_effects", "color_effects", "poison_mists", "replacement_poisons", "trainer_locks")  # 場全体の効果。1 つでもあれば確かめられない
RETREAT_LAYOUT_ROLES = frozenset({"new_active", "discard"})
RETREAT_REPEAT_DEFERRAL = {
    "version": 1, "kind": RETREAT_KIND,
    "trigger": "an own retreat accepted in the own (segment, turn) whose input was layout-only (below) and whose next own view, with each player's "
               "active and bench replaced by the multiset of their Pokemon, equals the view before it (nothing but the layout changed)",
    "layout_only_input": "the discard stage (if any) has total_units max 0 (count may be above 0 when Energy is attached) and the input discards nothing; the outgoing active and "
                         "the incoming bench Pokemon (actor's public view) have no special_conditions, persistent_effects, markers or trainers and "
                         "no disguise; the observation has no trainer_effects, color_effects, poison_mists, replacement_poisons or trainer_locks; "
                         "the stages have no role other than new_active / discard",
    "effect": f"after the trigger, for the rest of the turn the layout-only inputs of retreat candidates are removed from the input choice (other "
              f"inputs of the same candidate stay selectable at the normal rank); when every buildable input that is not refused is layout-only, "
              f"the candidate ranks {DEMOTED_RANK} (after end_turn) for the episode; candidate kept; when it is chosen because only rank "
              f"{DEMOTED_RANK} remains, its inputs are not restricted (:retreat_repeat_no_alternative)",
    "not_applicable": "view unavailable, inputs not enumerable, or another rules-v4..v8 restriction on the same inputs: the rules-v13 choice; an input "
                      "that is not confirmed layout-only keeps the normal rank",
    "first": "the first layout-only retreat of a turn is chosen as in rules-v13",
    "reset": "turn change", "base": "rules-v13",
    "unchanged": "engine, legality, accepted limit per game, other candidates' ranks, rules-v2 repeat suppression"}


def layout_signature(view: dict[str, Any]) -> str | None:
    """配置を除いた本人の観測（両者の active・bench を、場のポケモンの中身の多重集合に置きかえる）。取れなければ None。"""
    if not isinstance(view, dict) or not view.get("ok") or not isinstance(view.get("observation"), dict):
        return None
    players = view["observation"].get("players")
    if not isinstance(players, list):
        return None
    out = copy.deepcopy({k: v for k, v in view.items() if k not in VIEW_OUTSIDE_FIELDS})
    for p in out["observation"]["players"]:
        if not isinstance(p, dict):
            return None
        in_play = ([p["active"]] if p.get("active") is not None else []) + list(p.get("bench") or [])
        p.pop("active", None)
        p.pop("bench", None)
        p["in_play"] = sorted(_canon(x) for x in in_play)
    return _canon(out)


def retreat_layout_only(view: dict[str, Any] | None, stages: list[dict[str, Any]] | None, meaning: list[dict[str, Any]]) -> tuple[bool, str]:
    """「にげる」の 1 つの入力が、コスト 0・トラッシュなしで配置だけを変えると、本人の観測と入力の段から確かめられるか（真, "layout_only"）。
    確かめられなければ（偽, 理由）。推測で配置だけとみなさない。"""
    me = _own_player(view) if isinstance(view, dict) else None
    if me is None:
        return False, "view_unavailable"
    if not isinstance(stages, list) or not stages:
        return False, "stages_unavailable"
    roles = {s.get("stage"): s.get("role") for s in stages if isinstance(s, dict)}
    if any(r not in RETREAT_LAYOUT_ROLES for r in roles.values()) or list(roles.values()).count("new_active") != 1:
        return False, "stages_unrecognized"
    for s in stages:
        if s.get("role") == "discard":  # 費用は total_units（エネルギーの個数）。count は枚数の範囲で、エネルギーがついていれば費用 0 でも 1 以上になる
            total = s.get("total_units")
            if not isinstance(total, dict) or "max" not in total:
                return False, "retreat_cost_unknown"
            if total["max"] != 0:
                return False, "retreat_cost"
    targets = []
    for m in meaning or []:
        role = roles.get(m.get("stage"))
        if role == "discard":
            return False, "discard"
        if role == "new_active":
            targets.append((m.get("option") or {}).get("pokemon"))
    if len(targets) != 1 or type(targets[0]) is not int:
        return False, "target_unknown"
    active = me.get("active")
    incoming = [b for b in me.get("bench") or [] if isinstance(b, dict) and b.get("pokemon_id") == targets[0]]
    if not isinstance(active, dict) or len(incoming) != 1:
        return False, "target_unknown"
    for where, p in (("active", active), ("incoming", incoming[0])):
        for f in RETREAT_RANK_FIELDS:
            if p.get(f):
                return False, f"{where}_{f}"
        if p.get("disguise") is not None:
            return False, f"{where}_disguise"
    obs = view.get("observation") or {}
    for f in RETREAT_FIELD_EFFECTS:
        if obs.get(f):
            return False, f"field_{f}"
    return True, "layout_only"


class RetreatRepeatRulePolicy(FailedInputRulePolicy):
    """rules-v14: rules-v13 に ``RETREAT_REPEAT_DEFERRAL`` を加える。

    - ランナーの差し込み口（この方策だけが持つ）: ``retreat_repeat_signatures(candidate, stages, tuples, why)``（「にげる」の組み立ての前。後回しにする入力の署名を返す）、
      ``mark_retreat_deferred_all(candidate)``（拒否済みでない作れる入力がすべて後回しのとき）、``last_retreat_repeat``（試みの記録）
    - 引き金: 本人の「にげる」の受理のうち、入力が配置だけと確かめられ、受理のあとの最初の本人の観測が、配置を除いて受理の前と同じもの（``layout_signature``）
    - 番（本人の観測の（区間, 番））が変われば引き金と記録を消す"""

    def __init__(self, seed: str, distribution: str = STAGE, *, threshold: int = REPEAT_THRESHOLD, cap: int = SWAP_CAP,
                 cards: dict[str, dict[str, Any]] | None = None, et_cap: int = ENERGY_TRANS_CAP):
        super().__init__(seed, STAGE, threshold=threshold, cap=cap, cards=cards, et_cap=et_cap)
        self.version = RULES14_VERSION
        self.distribution = RULES14_DISTRIBUTION
        self.retreat_repeat_deferral = RETREAT_REPEAT_DEFERRAL
        self._rr_turn = None
        self._rr_armed: dict[str, Any] | None = None  # 引き金になった受理（番の中だけ）
        self._rr_pending: dict[str, Any] | None = None  # 受理した「にげる」（次の本人の観測で確かめる）
        self._rr_stages: dict[str, list] = {}  # 候補の中身 → この局面の inputs の段
        self._rr_episode_deferred: set[str] = set()
        self._rr_demoted_now: set[str] = set()
        self._rr_lifted: str | None = None
        self.last_retreat_repeat: dict[str, Any] | None = None

    def observe_view(self, view: dict[str, Any], position: int) -> None:
        super().observe_view(view, position)
        if self._turn != self._rr_turn:
            if self._rr_armed is not None:
                self.loop_counts["retreat_repeat_turn_resets_armed"] += 1
            self._rr_turn, self._rr_armed, self._rr_pending = self._turn, None, None
        pending, self._rr_pending = self._rr_pending, None
        if pending is None or self._rr_armed is not None:
            return
        if pending["position"] != position:
            self.loop_counts["retreat_repeat_unverified:other_acceptance"] += 1
            return
        after = layout_signature(view)
        if after is None or pending["before"] is None:
            self.loop_counts["retreat_repeat_unverified:view_unavailable"] += 1
        elif after != pending["before"]:
            self.loop_counts["retreat_repeat_unverified:content_changed"] += 1
        else:
            self._rr_armed = {"position": position, "turn": list(self._turn) if self._turn is not None else None, "view": short_key(after)}
            self.loop_counts["retreat_repeat_armed"] += 1

    def observe_inputs(self, candidate: dict[str, Any], stages: list[dict[str, Any]], allowed) -> None:
        if isinstance(candidate, dict) and candidate.get("kind") == RETREAT_KIND:
            self._rr_stages[candidate_identity(candidate)] = stages
        return super().observe_inputs(candidate, stages, allowed)

    def accepted_input(self, candidate: dict[str, Any], meaning: list[dict[str, Any]], position: int) -> None:
        super().accepted_input(candidate, meaning, position)
        if not isinstance(candidate, dict) or candidate.get("kind") != RETREAT_KIND:
            return
        self.loop_counts["retreat_accepted"] += 1
        stages = self._rr_stages.get(candidate_identity(candidate))
        ok, why = retreat_layout_only(self._view, stages, meaning)
        if self._rr_armed is not None:
            self.loop_counts["retreat_accepted_after_armed:" + ("layout_only" if ok else "kept")] += 1
            return
        if not ok:
            self.loop_counts[f"retreat_repeat_not_trigger:{why}"] += 1
            return
        self._rr_pending = {"position": position, "before": layout_signature(self._view)}

    def begin_episode(self) -> dict[str, Any]:
        info = super().begin_episode()
        self._rr_stages, self._rr_episode_deferred, self._rr_demoted_now, self._rr_lifted = {}, set(), set(), None
        self.last_retreat_repeat = None
        if self._rr_armed is not None:
            info["retreat_repeat_armed"] = dict(self._rr_armed)
        return info

    def retreat_repeat_signatures(self, candidate: dict[str, Any], stages: list[dict[str, Any]], tuples, why: str | None) -> frozenset:
        self.last_retreat_repeat = None
        if self._rr_armed is None or not isinstance(candidate, dict) or candidate.get("kind") != RETREAT_KIND:
            return frozenset()
        record: dict[str, Any] = {"armed_at": self._rr_armed["position"]}
        self.last_retreat_repeat = record
        cid = candidate_identity(candidate)
        if self._rr_lifted == cid:
            record["result"] = "lifted_no_alternative"
            self.loop_counts["retreat_repeat_lifted"] += 1
            return frozenset()
        if tuples is None:
            record["result"] = f"not_applied:{why}"
            self.loop_counts["retreat_repeat_not_applied"] += 1
            return frozenset()
        deferred, kept = set(), Counter()
        for _choices, meaning, signature in tuples:
            ok, reason = retreat_layout_only(self._view, stages, meaning)
            if ok:
                deferred.add(signature)
            else:
                kept[reason] += 1
        record.update({"buildable": len(tuples), "deferred": len(deferred), "kept": len(tuples) - len(deferred),
                       "result": "deferred" if deferred else "none_layout_only"})
        if kept:
            record["kept_reasons"] = dict(sorted(kept.items()))
            for reason, n in kept.items():
                self.loop_counts[f"retreat_repeat_kept:{reason}"] += n
        if deferred:
            self.loop_counts["retreat_repeat_deferred_builds"] += 1
            self.loop_counts["retreat_repeat_deferred_inputs"] += len(deferred)
        return frozenset(deferred)

    def mark_retreat_deferred_all(self, candidate: dict[str, Any]) -> None:
        self._rr_episode_deferred.add(candidate_identity(candidate))
        self.loop_counts["retreat_repeat_deferred_all"] += 1
        if self.last_retreat_repeat is not None:
            self.last_retreat_repeat["result"] = "deferred_all"

    def _adjust_ranks(self, items, ranks, prefix) -> tuple[list, str, str]:
        ranks, prefix, note = super()._adjust_ranks(items, ranks, prefix)
        hit = [r is not None and isinstance(c, dict) and c.get("kind") == RETREAT_KIND and candidate_identity(c) in self._rr_episode_deferred
               for r, c in zip(ranks, items)]
        self._rr_demoted_now = {candidate_identity(c) for c, x in zip(items, hit) if x}
        n = sum(hit)
        if n:
            self.loop_counts["retreat_repeat_choices_deferred"] += 1
        return [DEMOTED_RANK if x and (r is None or r < DEMOTED_RANK) else r for r, x in zip(ranks, hit)], prefix, \
            note + (f":retreat_repeat_deferred{n}" if n else "")

    def _rule_candidate(self, items, context) -> tuple[int, str]:
        self._rr_lifted, self._rr_demoted_now = None, set()
        index, reason = super()._rule_candidate(items, context)
        chosen = items[index]
        if isinstance(chosen, dict) and chosen.get("kind") == RETREAT_KIND and candidate_identity(chosen) in self._rr_demoted_now and ":demoted:" in reason:
            self._rr_lifted = candidate_identity(chosen)
            self.loop_counts["retreat_repeat_no_alternative"] += 1
            reason += ":retreat_repeat_no_alternative"
        return index, reason

    def loop_summary(self) -> dict[str, Any]:
        return {**super().loop_summary(), "retreat_repeat_deferral": self.retreat_repeat_deferral}


def mix_seed(policy_seed: int, player: int) -> str:
    """混合の判定の乱数の種（候補・入力の選択の乱数と別。ゲームの乱数とも別）。"""
    return f"kyuura-vai-v2:mix:{policy_seed}:{player}"


class MixedPolicy(RulePolicy):
    """選択のエピソード（1 つの状態での 1 つの主体の行動の選択。受理・対戦の終わり・上限で区切る）ごとに、混合の乱数で 1 回だけ ``random() < epsilon`` を引き、
    真ならエピソードのあいだずっと均等（UniformPolicy と同じ選び方）、偽なら rules-v1。エピソードの途中（段の選択・入力を作れない・check の invalid・拒否のあとの
    選び直し）では引き直さない。候補・入力の選択の乱数は 1 本で、どちらの方式でも同じ乱数を続けて使う。"""

    name = MIXED_NAME
    version = MIXED_VERSION

    def __init__(self, seed: str, distribution: str = STAGE, *, epsilon: float, mix_seed_text: str, rule_version: int = RULES_VERSION,
                 threshold: int = REPEAT_THRESHOLD):
        super().__init__(seed, version=rule_version, threshold=threshold)
        if not 0.0 <= epsilon <= 1.0:
            raise ValueError("epsilon は 0〜1")
        self.version = MIXED_VERSION
        self.rules_version = rule_version  # ルールの側の版（V2 の補完。既定は 1 で V2 と同じ）
        self.distribution = MIXED_DISTRIBUTION if rule_version == 1 else f"mixed(rules-v{rule_version}|uniform-candidate)+uniform-stage"
        self.epsilon = epsilon
        self.mix_seed = mix_seed_text
        self._mix = random.Random(mix_seed_text)
        self.mode = None
        self.episodes = {"random": 0, "rule": 0}

    def begin_episode(self) -> dict[str, Any]:
        draw = self._mix.random()
        self.mode = "random" if draw < self.epsilon else "rule"
        self.episodes[self.mode] += 1
        if self.memory is not None:
            self.memory.begin_episode()
        return {"mode": self.mode, "draw": round(draw, 6), "epsilon": self.epsilon}

    def review(self, candidate: dict[str, Any], key: str, turn) -> dict[str, Any]:
        if self.mode == "random":
            return {"send": True, "reason": "random_side"}  # ランダムの側は抑えない（履歴は observe_accepted で更新する）
        return RulePolicy.review(self, candidate, key, turn)

    def choose(self, purpose: str, items: list[Any], context: dict[str, Any]) -> tuple[int, str]:
        if self.mode is None:
            raise RuntimeError("エピソードを始める前に選んだ（ランナーの誤り）")
        if self.mode == "random" or purpose != "candidate":
            return UniformPolicy.choose(self, purpose, items, context)
        return self._rule_candidate(items, context)


# ---------------------------------------------------------------- V3-2: boundary の選び方（docs/verification-ai-v3-2.md 4 章）

BOUNDARY_NAME = "boundary"
BOUNDARY_VERSION = 1
BOUNDARY_DISTRIBUTION = "boundary-class-uniform+uniform-stage"


class BoundaryPolicy(UniformPolicy):
    """候補の選択だけ: 渡された候補（ランナーの boundary の範囲。表示だけ・入力を返さない・実行できない区分は入っていない）の、候補の処理可能性の区分を列挙し、区分を均等に 1 つ、
    その区分の候補を均等に 1 つ選ぶ（区分・候補が 1 つなら乱数を使わない）。入力は uniform-stage。合法性を判定しない。候補の区分は候補の値（選べるもの・組の中でいちばん
    進めやすい区分）で、完成した入力の区分とは別（ランナーが記録する）。"""

    name = BOUNDARY_NAME
    version = BOUNDARY_VERSION

    def __init__(self, seed: str, distribution: str = STAGE):
        super().__init__(seed, STAGE)
        self.distribution = BOUNDARY_DISTRIBUTION

    def choose(self, purpose: str, items: list[Any], context: dict[str, Any]) -> tuple[int, str]:
        if purpose != "candidate":
            return UniformPolicy.choose(self, purpose, items, context)
        if not items:
            raise ValueError("選べるものがない場面で方策を呼んだ（行動生成の誤り）")
        classes = sorted({c.get("processability") for c in items}, key=lambda v: (v is None, str(v)))
        cls = classes[0]
        if len(classes) > 1:
            self.draws += 1
            cls = classes[self._rng.randrange(len(classes))]
        pool = [i for i, c in enumerate(items) if c.get("processability") == cls]
        pick = pool[0]
        if len(pool) > 1:
            self.draws += 1
            pick = pool[self._rng.randrange(len(pool))]
        return pick, f"boundary:class:{cls}:{len(classes)}classes:{len(pool)}in_class"
