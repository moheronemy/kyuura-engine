"""行動生成（B）。U7 の ``inputs`` が返す段の契約から、完成した入力（``choices``）を組み立てる（docs/verification-ai-v0.md 3 章）。

読むのは API の契約に書かれた項目だけです（``count``・``range``・``options``・``distinct``・``depends_on_stage``/``options_by_choice``・
``upstream_stages``/``after``・``path_stages``/``options_by_path``・``options_from_stage``/``distinct_across_stages``・``total_units`` と選べるものの
``units``・``eligible``・``processability``）。カード名・カード ID・効果の型による判定は持たず、``kyuura_engine`` を import しません。

v0.174.0（R-5 の P6）: 段の ``cost_evaluation``（本人のうらのバトル場のポケモンのにげるのトラッシュの段。費用・個数を評価していない）は、形を確かめたうえで、選ぶ数の範囲・
重なりなし・選んだ順だけで選ぶ。費用・個数・足りるかを求めず、``total_units`` がないことを費用 0 と読まない。本人の観測の ``real``・カードの定義・内部の状態で補わない。
作った入力は契約の上で作れる入力で、合法・受理されるとは言わない（check は形の確かめ。受理はエンジンがおもてにしてから決める）。

- 知らない項目・知らない ``input`` は推測しない: ``ContractUnknown``
- 入力を作れない（選べるものが足りない・経路の鍵がない必須の段・数え上げの上限）: ``Unbuildable``（理由のコードつき）
- 選び方は方策に任せる（``policy.choose``）。均等の方策なら、各段で「前の段の選び方のもとで契約が許す選べるもの」を均等に選ぶ分布になる
- 範囲が上限（``VALUE_RANGE_LIMIT``）を超える ``choose_value`` の段は ``range_too_large``。ただし段の公開の項目 ``decision_kind`` が ``LARGE_RANGE_VALUES`` に
  ある場合は、範囲の中のその 1 つの値だけを選べるものにする（今は ``quiz_height_answer`` の 100 cm だけ。検証用の答えで、相手の非公開の情報を読まない）
"""

from __future__ import annotations

import itertools
from typing import Any

CHOOSE_OPTION = "choose_option"
CHOOSE_VALUE = "choose_value"
# 段の項目（legal_actions.py が作る形。v0.172.0。v0.174.0 で cost_evaluation）。ここにない項目は ContractUnknown
STAGE_KEYS = frozenset({
    "stage", "input", "role", "meaning", "count", "range", "options", "order", "order_preserved", "distinct", "decline", "note", "decision_kind", "name",
    "depends_on_stage", "options_by_choice", "upstream_stages", "path_stages", "options_by_path", "options_from_stage", "distinct_across_stages", "total_units",
    "bench", "remaining", "confused", "cost_evaluation",
})
# v0.174.0（R-5 の P6。docs/legal-actions-p6-face-down-retreat.md 2.2 節）: 段の cost_evaluation の、知っている形だけを受け付ける（ほかは ContractUnknown）
COST_EVALUATION_KEYS = frozenset({"status", "reason", "omitted"})
COST_NOT_EVALUATED = "not_evaluated"
COST_REASONS = frozenset({"face_down_reveal_not_evaluated"})
COST_OMITTED = ("total_units", "units")
RETREAT_KIND, RETREAT_DISCARD_ROLE = "retreat", "discard"  # API の候補の種類と段の役割（にげるのトラッシュの段）。カード・効果では見分けない
# 入力の組み立てに使う制約の項目（ほかの項目は表示用で、組み立てに使わない）
VALUE_RANGE_LIMIT = 10_000  # choose_value の範囲の大きさの上限（無制限に並べない）
# 範囲が上限を超える choose_value の段のうち、決定の種類（段の公開の項目 decision_kind）ごとに、検証用に送る 1 つの値。
# quiz_height_answer（［カツラのクイズ その1］で相手プレイヤーが答える高さ。範囲は 1 以上の整数 cm で上限がない）は 100 cm。
# 公開の段の範囲の中にある場合だけ使い、相手の伏せたカード・正解（非公開の情報）を読まない。ほかの決定の種類は今までどおり range_too_large
LARGE_RANGE_VALUES = {"quiz_height_answer": 100}
TOTAL_UNITS_COMBINATIONS_LIMIT = 4_096  # total_units の段で調べる組み合わせの数の上限（無制限に列挙しない）

# 深く進める範囲（プロファイル deep。仕様 4.5 節）の処理可能性。unverified は、ほかに進む道がない場面だけ許す（ランナーが決める）
DEEP_PROCESSABILITY = frozenset({"supported", "may_stop_later"})
FALLBACK_PROCESSABILITY = frozenset({"supported", "may_stop_later", "unverified"})


class ContractUnknown(Exception):
    """段の契約に知らない項目・値がある（API が変わった。推測で扱わない）。"""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class Unbuildable(Exception):
    """契約の制約を満たす入力を作れない。"""

    def __init__(self, reason: str, stage: int | None = None):
        super().__init__(f"{reason} (stage {stage})")
        self.reason = reason
        self.stage = stage


def option_allowed(option: dict[str, Any], allowed: frozenset[str]) -> bool:
    """選べるもの（または options_by_choice・options_by_path の参照）が範囲にあるか。``eligible`` が偽・処理可能性が範囲の外なら外す。"""
    if option.get("eligible") is False:
        return False
    proc = option.get("processability")
    return proc is None or proc in allowed


def cost_not_evaluated(stage: dict[str, Any]) -> bool:
    """段が「費用・個数を評価していない」と示すか（cost_evaluation がある。形は ``check_cost_contract`` が確かめる）。"""
    return "cost_evaluation" in stage


def check_cost_contract(stage: dict[str, Any], kind: str | None) -> None:
    """個数で数える段（total_units・units）と cost_evaluation の契約を確かめる（推測しない。合わなければ ContractUnknown）。

    - cost_evaluation がある段: 形が {"status": "not_evaluated", "reason": 知っている理由, "omitted": ["total_units", "units"]} ちょうどで、total_units も、どの選べるものの
      units もない（省いたと言う項目が残っていれば矛盾）。費用・個数を求めず、0 とも見なさない
    - cost_evaluation のない段で、選べるものに units があるのに total_units がない: 契約の外
    - にげる（候補の種類 ``retreat``）のトラッシュの段（role ``discard``）で、total_units も cost_evaluation もない: 契約の外（費用 0 と読まない）。候補の種類が分からない
      呼び出し（``kind`` が None）では、この 1 つだけは確かめられない"""
    number = stage.get("stage")
    options = stage.get("options") or []
    if "cost_evaluation" in stage:
        cost = stage["cost_evaluation"]
        if not isinstance(cost, dict) or set(cost) != COST_EVALUATION_KEYS:
            raise ContractUnknown(f"stage {number}: cost_evaluation {cost!r}")
        if cost["status"] != COST_NOT_EVALUATED:
            raise ContractUnknown(f"stage {number}: cost_evaluation.status {cost['status']!r}")
        if cost["reason"] not in COST_REASONS:
            raise ContractUnknown(f"stage {number}: cost_evaluation.reason {cost['reason']!r}")
        if not isinstance(cost["omitted"], list) or tuple(cost["omitted"]) != COST_OMITTED:
            raise ContractUnknown(f"stage {number}: cost_evaluation.omitted {cost['omitted']!r}")
        if "total_units" in stage or any("units" in o for o in options):
            raise ContractUnknown(f"stage {number}: cost_evaluation with total_units/units")
        if stage.get("input") != CHOOSE_OPTION:
            raise ContractUnknown(f"stage {number}: cost_evaluation on {stage.get('input')!r}")
        return
    if "total_units" not in stage and any("units" in o for o in options):
        raise ContractUnknown(f"stage {number}: units without total_units")
    if kind == RETREAT_KIND and stage.get("role") == RETREAT_DISCARD_ROLE and "total_units" not in stage:
        raise ContractUnknown(f"stage {number}: retreat discard without total_units or cost_evaluation")


def _check_stages(stages: list[dict[str, Any]], kind: str | None) -> None:
    for position, stage in enumerate(stages, 1):
        unknown = sorted(set(stage) - STAGE_KEYS)
        if unknown:
            raise ContractUnknown(f"stage {position}: unknown keys {unknown}")
        check_cost_contract(stage, kind)


def _kind_of(context: dict[str, Any]) -> str | None:
    return (context.get("candidate") or {}).get("kind")


def build_choices(stages: list[dict[str, Any]], policy, context: dict[str, Any], allowed: frozenset[str] = DEEP_PROCESSABILITY, *,
                  restriction: frozenset | None = None):
    """段の順に選び、(choices, picks, meaning) を返す。picks は段ごとの選択の記録（場面・選べる数・選んだ位置・理由）、meaning は入力の意味の表現
    （``meaning_of`` と同じ形。再現の比べに使う）。

    ``restriction``（TOOL_VERSION 15。rules-v4 だけが渡す）: 外す（移動元の場のポケモンの番号, 移動先の番号）の組の集合。``transition_pairs`` が組を返す段の形
    （2 段の移動元・移動先）でだけ使い、移動元の段では外さない移動先が 1 つ以上残る移動元だけ、移動先の段では選んだ移動元と組にして外さないものだけを選べるものにする。
    与えないとき（None）の動作は今までと同じ。

    TOOL_VERSION 17（rules-v6 だけが渡す）: 3 段の移動（移動元 → エネルギー → 移動先。``transfer_moves`` が組を返す段の形）では、``restriction`` は外す
    （移動元の場のポケモンの番号, エネルギーのカードの番号, 移動先の番号）の組の集合。各段では、外さない組が 1 つ以上残る選べるものだけにする。"""
    if restriction is not None and transition_pairs(stages, allowed) is None and transfer_moves(stages, allowed) is None:
        raise ContractUnknown("restriction given for stages without source/target pairs")
    choices: list[Any] = []
    picks: list[dict[str, Any]] = []
    meaning: list[dict[str, Any]] = []
    selected: dict[int, list[str]] = {}
    _check_stages(stages, _kind_of(context))
    for position, stage in enumerate(stages, 1):
        number = stage.get("stage")
        if number != position:
            raise ContractUnknown(f"stage number {number!r} at position {position}")
        kind = stage.get("input")
        if kind == CHOOSE_VALUE:
            value = _choose_value(stage, policy, context, picks)
            choices.append(value)
            meaning.append({"stage": number, "value": value})
            selected[number] = []
            continue
        if kind != CHOOSE_OPTION:
            raise ContractUnknown(f"stage {number}: unknown input {kind!r}")
        ids = _choose_options(stages, stage, selected, policy, context, picks, allowed, restriction)
        selected[number] = ids
        choices.extend(ids)
        source = stages[stage["options_from_stage"] - 1] if "options_from_stage" in stage else stage
        meaning.extend(meaning_of(number, source, ids))
    return choices, picks, meaning


def _count(stage: dict[str, Any]) -> tuple[int, int]:
    count = stage.get("count")
    if not isinstance(count, dict) or type(count.get("min")) is not int or type(count.get("max")) is not int:
        raise ContractUnknown(f"stage {stage.get('stage')}: count {count!r}")
    return count["min"], count["max"]


def _values(stage) -> list[int]:
    """choose_value の段で選べる値（範囲の中を並べる）。範囲が上限を超えれば、決定の種類が LARGE_RANGE_VALUES にあり、その値が範囲の中にある場合だけ、その 1 つ。"""
    lo, hi = stage["range"]["min"], stage["range"]["max"]
    if _count(stage) != (1, 1):
        raise ContractUnknown(f"stage {stage['stage']}: choose_value with count {stage['count']!r}")
    if hi < lo:
        raise Unbuildable("empty_range", stage["stage"])
    if hi - lo + 1 > VALUE_RANGE_LIMIT:
        fixed = LARGE_RANGE_VALUES.get(stage.get("decision_kind"))
        if fixed is None or not lo <= fixed <= hi:
            raise Unbuildable("range_too_large", stage["stage"])
        return [fixed]
    return list(range(lo, hi + 1))


def _choose_value(stage, policy, context, picks) -> int:
    values = _values(stage)
    index, reason = policy.choose("value", values, {**context, "stage": stage})
    picks.append({"stage": stage["stage"], "purpose": "value", "items": len(values), "index": index, "reason": reason})
    return values[index]


def _allowed_ids(stages, stage, selected, allowed) -> list[str]:
    """契約が今の部分の入力に許す選べるもの（API の並びのまま）。"""
    number = stage["stage"]
    source = stage
    if "options_from_stage" in stage:
        source = stages[stage["options_from_stage"] - 1]
    options = source.get("options", [])
    by_id = {o["id"]: o for o in options}
    if "path_stages" in stage or "options_by_path" in stage:
        key = "/".join(selected.get(s, [""])[0] if len(selected.get(s, [])) == 1 else "" for s in stage["path_stages"])
        refs = stage["options_by_path"].get(key)
        if refs is None:
            return []  # この組では選べない（任意の段なら 0 個だけ）
        ids = [r["option"] for r in refs if option_allowed(r, allowed) and option_allowed(by_id[r["option"]], allowed)]
    elif "depends_on_stage" in stage:
        before = selected.get(stage["depends_on_stage"], [])
        if len(before) != 1:
            raise ContractUnknown(f"stage {number}: depends on stage {stage['depends_on_stage']} with {len(before)} choices")
        refs = stage.get("options_by_choice", {}).get(before[0], [])
        ids = [r["option"] for r in refs if option_allowed(r, allowed) and option_allowed(by_id[r["option"]], allowed)]
        if "upstream_stages" in stage:
            ids = [i for i in ids if by_id[i].get("after") == before[0]]
    else:
        ids = [o["id"] for o in options if option_allowed(o, allowed)]
    if stage.get("distinct_across_stages"):
        used = {i for s, chosen in selected.items() for i in chosen}
        ids = [i for i in ids if i not in used]
    return ids


def transition_pairs(stages: list[dict[str, Any]], allowed: frozenset[str] = DEEP_PROCESSABILITY) -> frozenset | None:
    """TOOL_VERSION 15（rules-v4）: 2 段の移動の入力（段 1 が移動元、段 2 が ``depends_on_stage: 1`` と ``options_by_choice`` で移動元ごとの移動先を持つ）の、
    組み立てられる（移動元の場のポケモンの番号, 移動先の番号）の組の集合。``build_choices`` と同じ ``_allowed_ids`` で選べるものを引く（段を独立に組み合わせない）。
    形が違う・選べるものが場のポケモンの番号を持たないなら None（制限しない）。"""
    if not isinstance(stages, list) or len(stages) != 2:
        return None
    first, second = stages
    if (first.get("stage"), second.get("stage"), first.get("input"), second.get("input")) != (1, 2, CHOOSE_OPTION, CHOOSE_OPTION):
        return None
    if second.get("depends_on_stage") != 1 or not isinstance(second.get("options_by_choice"), dict):
        return None
    if any(k in s for s in stages for k in ("options_from_stage", "path_stages", "options_by_path", "total_units")):
        return None
    if first.get("count") != {"min": 1, "max": 1} or second.get("count") != {"min": 1, "max": 1}:
        return None
    by1 = {o["id"]: o for o in first.get("options", [])}
    by2 = {o["id"]: o for o in second.get("options", [])}
    out = set()
    for sid in _allowed_ids(stages, first, {}, allowed):
        source = by1[sid].get("pokemon")
        if type(source) is not int:
            return None
        for tid in _allowed_ids(stages, second, {1: [sid]}, allowed):
            target = by2[tid].get("pokemon")
            if type(target) is not int:
                return None
            out.add((source, target))
    return frozenset(out)


TRANSFER_ROLES = ("source", "energy", "target")


def transfer_moves(stages: list[dict[str, Any]], allowed: frozenset[str] = DEEP_PROCESSABILITY) -> frozenset | None:
    """TOOL_VERSION 17（rules-v6）: 3 段の移動の入力（段 1 が移動元、段 2 が ``depends_on_stage: 1`` と ``options_by_choice`` で移動元ごとのエネルギー、
    段 3 が ``depends_on_stage: 2`` と ``options_by_choice`` でエネルギーごとの移動先。段の役割 source・energy・target）の、組み立てられる
    （移動元の場のポケモンの番号, エネルギーのカードの番号, 移動先の場のポケモンの番号）の組の集合。``build_choices`` と同じ ``_allowed_ids`` で、
    前の段の選び方ごとに選べるものを引く（段を独立に組み合わせない。候補・選べるものの番号 c…・o… は使わない）。
    形が違う・参照が整数でないなら None（制限しない）。"""
    if not isinstance(stages, list) or len(stages) != 3:
        return None
    if [s.get("stage") for s in stages] != [1, 2, 3] or any(s.get("input") != CHOOSE_OPTION for s in stages):
        return None
    if tuple(s.get("role") for s in stages) != TRANSFER_ROLES:
        return None
    first, second, third = stages
    if second.get("depends_on_stage") != 1 or third.get("depends_on_stage") != 2:
        return None
    if not isinstance(second.get("options_by_choice"), dict) or not isinstance(third.get("options_by_choice"), dict):
        return None
    if any(k in s for s in stages for k in ("options_from_stage", "path_stages", "options_by_path", "total_units", "distinct_across_stages")):
        return None
    if any(s.get("count") != {"min": 1, "max": 1} for s in stages):
        return None
    by1 = {o["id"]: o for o in first.get("options", [])}
    by2 = {o["id"]: o for o in second.get("options", [])}
    by3 = {o["id"]: o for o in third.get("options", [])}
    out = set()
    for sid in _allowed_ids(stages, first, {}, allowed):
        source = by1[sid].get("pokemon")
        if type(source) is not int:
            return None
        for eid in _allowed_ids(stages, second, {1: [sid]}, allowed):
            energy = by2[eid].get("card")
            if type(energy) is not int:
                return None
            for tid in _allowed_ids(stages, third, {1: [sid], 2: [eid]}, allowed):
                target = by3[tid].get("pokemon")
                if type(target) is not int:
                    return None
                out.add((source, energy, target))
    return frozenset(out)


def _restricted_ids(stages, stage, selected, allowed, ids, restriction) -> list[str]:
    """``build_choices`` の ``restriction``: 外す組だけを選べるものから除く（API の並びのまま）。"""
    if len(stages) == 3:  # rules-v6 の 3 段の移動（transfer_moves の形）
        return _restricted_ids3(stages, stage, selected, allowed, ids, restriction)
    by = {o["id"]: o for o in stage.get("options", [])}
    if stage["stage"] == 1:
        second = stages[1]
        by2 = {o["id"]: o for o in second.get("options", [])}
        return [i for i in ids
                if any((by[i].get("pokemon"), by2[t].get("pokemon")) not in restriction for t in _allowed_ids(stages, second, {1: [i]}, allowed))]
    source = {o["id"]: o for o in stages[0].get("options", [])}[selected[1][0]].get("pokemon")
    return [i for i in ids if (source, by[i].get("pokemon")) not in restriction]


def _restricted_ids3(stages, stage, selected, allowed, ids, restriction) -> list[str]:
    """3 段の移動の ``restriction``: 選べるもののうち、その先に外さない（移動元, エネルギー, 移動先）の組が 1 つ以上残るものだけ（API の並びのまま）。"""
    by1, by2, by3 = ({o["id"]: o for o in s.get("options", [])} for s in stages)
    number = stage["stage"]

    def keep_target(sid, eid, tid):
        return (by1[sid].get("pokemon"), by2[eid].get("card"), by3[tid].get("pokemon")) not in restriction

    def keep_energy(sid, eid):
        return any(keep_target(sid, eid, tid) for tid in _allowed_ids(stages, stages[2], {1: [sid], 2: [eid]}, allowed))

    if number == 1:
        return [i for i in ids if any(keep_energy(i, eid) for eid in _allowed_ids(stages, stages[1], {1: [i]}, allowed))]
    if number == 2:
        return [i for i in ids if keep_energy(selected[1][0], i)]
    return [i for i in ids if keep_target(selected[1][0], selected[2][0], i)]


def _choose_options(stages, stage, selected, policy, context, picks, allowed, restriction=None) -> list[str]:
    number = stage["stage"]
    lo, hi = _count(stage)
    ids = _allowed_ids(stages, stage, selected, allowed)
    if restriction is not None:
        ids = _restricted_ids(stages, stage, selected, allowed, ids, restriction)
    sub = {**context, "stage": stage}
    if "total_units" in stage:
        return _choose_by_units(stage, ids, lo, hi, policy, sub, picks)
    top = min(hi, len(ids))
    if top < lo:
        raise Unbuildable("not_enough_options", number)
    ks = list(range(lo, top + 1))
    k = ks[0]
    if len(ks) > 1:
        index, reason = policy.choose("count", ks, sub)
        picks.append({"stage": number, "purpose": "count", "items": len(ks), "index": index, "reason": reason})
        k = ks[index]
    return _ordered_pick(number, ids, k, policy, sub, picks)


def _ordered_pick(number, ids, k, policy, context, picks) -> list[str]:
    """重ならずに k 個を順に均等に選ぶ（選んだ順が送る並び）。"""
    remaining, out = list(ids), []
    for _ in range(k):
        index, reason = policy.choose("option", remaining, context)
        picks.append({"stage": number, "purpose": "option", "items": len(remaining), "index": index, "reason": reason})
        out.append(remaining.pop(index))
    return out


def _choose_by_units(stage, ids, lo, hi, policy, context, picks) -> list[str]:
    """total_units の段: 契約の units の合計が範囲に入る組だけから選ぶ（選ぶ数 k → 組 → 並び）。組の数え上げは上限つき。"""
    number = stage["stage"]
    units = {o["id"]: o.get("units") for o in stage.get("options", [])}
    if any(type(units.get(i)) is not int for i in ids):
        raise ContractUnknown(f"stage {number}: total_units without integer units")
    low, high = stage["total_units"]["min"], stage["total_units"]["max"]
    groups: dict[int, list[tuple[str, ...]]] = {}
    examined = 0
    for k in range(lo, min(hi, len(ids)) + 1):
        for combo in itertools.combinations(ids, k):
            examined += 1
            if examined > TOTAL_UNITS_COMBINATIONS_LIMIT:
                raise Unbuildable("combinations_limit", number)
            if low <= sum(units[i] for i in combo) <= high:
                groups.setdefault(k, []).append(combo)
    if not groups:
        raise Unbuildable("total_units_unreachable", number)
    ks = sorted(groups)
    k = ks[0]
    if len(ks) > 1:
        index, reason = policy.choose("count", ks, context)
        picks.append({"stage": number, "purpose": "count", "items": len(ks), "index": index, "reason": reason})
        k = ks[index]
    combos = groups[k]
    combo = combos[0]
    if len(combos) > 1:
        index, reason = policy.choose("units_set", combos, context)
        picks.append({"stage": number, "purpose": "units_set", "items": len(combos), "index": index, "reason": reason})
        combo = combos[index]
    return _ordered_pick(number, list(combo), k, policy, context, picks)


def meaning_of(number: int, source: dict[str, Any], ids: list[str]) -> list[dict[str, Any]]:
    """選んだ番号の意味の表現: 段の番号と、その選べるものの中身から応答ごとの番号（``id``・``after``）だけを除いたもの。

    カード・場のポケモン・ワザ・処理可能性などの中身はすべて残す（比べで差を隠さない）。番号は応答ごとの値なので、意味の比べには使わない。"""
    by_id = {o["id"]: o for o in source.get("options", [])}
    return [{"stage": number, "option": {k: v for k, v in by_id[i].items() if k not in ("id", "after")}} for i in ids]


# ---------------------------------------------------------------- V1: 候補の中の完成した入力の組の列挙（uniform-tuple。docs/verification-ai-v1.md 3.2 節）

TUPLE_LIMIT = 4_096  # 列挙する完成した入力の組の数の上限（超えたら段ごとの方式に戻す）
NODE_LIMIT = 65_536  # 列挙の途中で調べる部分の入力の数の上限（組が少なくても、途中の並びが多すぎる段で止まらないため）
ORDER_KEEP = frozenset({"significant", "unconfirmed"})  # 並びを別の入力として数える（並びが結果に入る・確かめていない）
ORDER_SET = frozenset({"not_significant", "not_applicable"})  # 並びを数えない（API の並びの 1 通りだけ）


class TupleLimit(Exception):
    """列挙の上限を超えた（``reason`` は ``tuple_limit``・``node_limit``）。"""

    def __init__(self, reason: str, count: int):
        super().__init__(f"{reason} ({count})")
        self.reason = reason
        self.count = count


def _sequences(stage, ids: list[str], order_keep: bool):
    """その段の、契約が許す選び方の並び（選ぶ数ごと。重なりなし）。並びを数えない段は API の並びの組だけ。total_units は units の合計で絞る。"""
    lo, hi = _count(stage)
    units = None
    if "total_units" in stage:
        units = {o["id"]: o.get("units") for o in stage.get("options", [])}
        if any(type(units.get(i)) is not int for i in ids):
            raise ContractUnknown(f"stage {stage['stage']}: total_units without integer units")
    for k in range(lo, min(hi, len(ids)) + 1):
        for combo in itertools.combinations(ids, k):
            if units is not None and not stage["total_units"]["min"] <= sum(units[i] for i in combo) <= stage["total_units"]["max"]:
                continue
            if order_keep and k > 1:
                yield from itertools.permutations(combo)
            else:
                yield combo


def enumerate_inputs(stages: list[dict[str, Any]], allowed: frozenset[str] = DEEP_PROCESSABILITY, *, limit: int = TUPLE_LIMIT,
                     node_limit: int = NODE_LIMIT, kind: str | None = None) -> list[tuple[list[Any], list[dict[str, Any]]]]:
    """候補の、契約の上で作れる完成した入力の組（choices, meaning）をすべて、段の順・API の並びの順に返す。

    作れる組であって、合法・受理される組ではない（組ごとに check・エンジンの試行をしない）。並びが significant・unconfirmed の段は並びの違いを別の組として数え、
    not_significant・not_applicable の段は API の並びの 1 通りだけを数える（``order`` がない 2 個以上の段は並びを数える。推測で並びを捨てない）。
    cost_evaluation の段（P6）は、選ぶ数の範囲と並びだけで数える（費用・個数で絞らない。``kind`` は候補の種類で、契約の確かめに使う）。"""
    _check_stages(stages, kind)
    for position, stage in enumerate(stages, 1):
        if stage.get("stage") != position:
            raise ContractUnknown(f"stage number {stage.get('stage')!r} at position {position}")
        if stage.get("input") not in (CHOOSE_OPTION, CHOOSE_VALUE):
            raise ContractUnknown(f"stage {position}: unknown input {stage.get('input')!r}")
        if "order" in stage and stage["order"] not in ORDER_KEEP | ORDER_SET:
            raise ContractUnknown(f"stage {position}: unknown order {stage['order']!r}")
    out: list[tuple[list[Any], list[dict[str, Any]]]] = []
    nodes = [0]

    def walk(k: int, selected: dict[int, list[str]], choices: list[Any], meaning: list[dict[str, Any]]) -> None:
        if k == len(stages):
            out.append((list(choices), list(meaning)))
            if len(out) > limit:
                raise TupleLimit("tuple_limit", len(out))
            return
        stage = stages[k]
        number = stage["stage"]
        if stage["input"] == CHOOSE_VALUE:
            empty = _count(stage) == (1, 1) and stage["range"]["max"] < stage["range"]["min"]  # 空の範囲は組なし（数え上げは今までどおり例外にしない）
            for value in ([] if empty else _values(stage)):
                nodes[0] += 1
                if nodes[0] > node_limit:
                    raise TupleLimit("node_limit", nodes[0])
                walk(k + 1, {**selected, number: []}, [*choices, value], [*meaning, {"stage": number, "value": value}])
            return
        ids = _allowed_ids(stages, stage, selected, allowed)
        keep = stage.get("order") in ORDER_KEEP or ("order" not in stage and _count(stage)[1] > 1)
        source = stages[stage["options_from_stage"] - 1] if "options_from_stage" in stage else stage
        for seq in _sequences(stage, ids, keep):
            nodes[0] += 1
            if nodes[0] > node_limit:
                raise TupleLimit("node_limit", nodes[0])
            walk(k + 1, {**selected, number: list(seq)}, [*choices, *seq], [*meaning, *meaning_of(number, source, list(seq))])

    walk(0, {}, [], [])
    return out


def build_choices_tuple(stages: list[dict[str, Any]], policy, context: dict[str, Any], allowed: frozenset[str] = DEEP_PROCESSABILITY, *,
                        limit: int = TUPLE_LIMIT, node_limit: int = NODE_LIMIT):
    """uniform-tuple: 候補の中の完成した入力の組を上限つきで列挙し、方策がその中から 1 つを選ぶ。(choices, picks, meaning, method) を返す。

    上限を超えたら、段ごとの方式（``build_choices``）に戻し、``method`` に戻した事実と理由を書く（列挙は方策の乱数を使わないので、戻しても乱数の使い方は
    段ごとの方式と同じ）。作れる組がなければ ``Unbuildable("no_constructible_tuple")``。"""
    try:
        tuples = enumerate_inputs(stages, allowed, limit=limit, node_limit=node_limit, kind=_kind_of(context))
    except TupleLimit as over:
        choices, picks, meaning = build_choices(stages, policy, context, allowed)
        return choices, picks, meaning, {"method": "stage_fallback", "reason": over.reason, "count_at_stop": over.count}
    if not tuples:
        raise Unbuildable("no_constructible_tuple")
    picks: list[dict[str, Any]] = []
    index = 0
    if len(tuples) > 1:
        index, reason = policy.choose("tuple", [m for _c, m in tuples], context)
        picks.append({"stage": None, "purpose": "tuple", "items": len(tuples), "index": index, "reason": reason})
    choices, meaning = tuples[index]
    return choices, picks, meaning, {"method": "tuple", "tuples": len(tuples)}


# ---------------------------------------------------------------- V3-2: 完成した入力の処理可能性（docs/verification-ai-v3-2.md 4 章）

PROCESSABILITY_RANK = ("supported", "may_stop_later", "unverified", "unresolved_ruling", "not_implemented", "technical_limit")


def input_processability(stages: list[dict[str, Any]], choices: list[Any]) -> dict[str, Any]:
    """完成した入力の、選んだものごとの処理可能性（依存する段は options_by_choice の参照、経路で引く段は options_by_path の参照、ほかは選べるもの）と、
    その中でいちばん進めにくい区分（``class``）。候補の処理可能性（選べるもの・組の中でいちばん進めやすい区分）とは別の値。"""
    items: list[dict[str, Any]] = []
    selected: dict[int, list[str]] = {}
    position = 0
    for stage in stages:
        number = stage["stage"]
        if stage.get("input") == CHOOSE_VALUE:
            items.append({"stage": number, "value": choices[position] if position < len(choices) else None, "processability": None})
            selected[number] = []
            position += 1
            continue
        source = stages[stage["options_from_stage"] - 1] if "options_from_stage" in stage else stage
        by_id = {o["id"]: o for o in source.get("options", [])}
        mine = []
        while position < len(choices) and choices[position] in by_id and (
                "options_from_stage" in stage or choices[position] in {o["id"] for o in stage.get("options", [])}):
            mine.append(choices[position])
            position += 1
            if len(mine) >= stage.get("count", {}).get("max", 1):
                break
        refs: dict[str, dict[str, Any]] = {}
        if "path_stages" in stage:
            key = "/".join(selected.get(s, [""])[0] if len(selected.get(s, [])) == 1 else "" for s in stage["path_stages"])
            refs = {r["option"]: r for r in stage.get("options_by_path", {}).get(key, [])}
        elif "depends_on_stage" in stage and len(selected.get(stage["depends_on_stage"], [])) == 1:
            refs = {r["option"]: r for r in stage.get("options_by_choice", {}).get(selected[stage["depends_on_stage"]][0], [])}
        for oid in mine:
            ref = refs.get(oid)
            proc = (ref or {}).get("processability") or by_id[oid].get("processability")
            items.append({"stage": number, "option": oid, "processability": proc, "from": "reference" if ref else "option"})
        selected[number] = mine
    known = [i["processability"] for i in items if i.get("processability") in PROCESSABILITY_RANK]
    return {"items": items, "class": max(known, key=PROCESSABILITY_RANK.index) if known else None}
