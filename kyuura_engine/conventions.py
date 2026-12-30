"""規約集合（v0.142。docs/ruleset-foundation-v0.142.md）: 未決の場面などの扱いを決める規約の集合を識別し、対戦に渡して状態に持つための基盤。

v0.142 の規約集合は、今の挙動をそのまま固定した集合だけでした（未決の場面は今までどおり止める）。

v0.143（docs/play-policy-s2a-v0.143.md）: 利用者が採用した S2a の続行規約 5 件と、それを含む開発用の部分的な集合 ``CS-KYUURA-PLAY-S2A@1`` を加えた。今の挙動の集合
（``CS-KYUURA-CURRENT@1``。省略したときの集合）は同じ ID・版・中身のまま。続行規約は、止める理由を作る分岐の手前の照会（``continuation_for``）で引き、当てたらログ
``convention_applied``（``record_application``）を書く。5 規約の場面のほかの未決の場面は、続行側の集合でも今までどおり止める（完成したプレイ用の集合ではない）。

次のものを分けます（docs/ruleset-foundation-v0.142.md 2 章）:

- エンジンの版（``kyuura_engine.__version__``）: 処理の実装。不具合の修正・最適化はここが変わる（規約集合の版は変えない）
- 書き出しの形式の版（``serialize.FORMAT_VERSIONS``）: ``state_to_dict`` の形
- 対戦の条件のルールの組（``rules.RuleSet``）: デッキ 60 枚・サイド 6 枚などの数値。規約集合とは別のもので、規約集合はルールの組の値を持たない（二重に持たない）
- 規約集合（``ConventionSet``）: 集合 ID・版・含む規約の ID と版・内容の照合値・区分（通常・開発用・旧状態用）
- 規約（``Convention``）: 規約 ID・版・層（利用者が承認した基礎の規約・承認されていない今の挙動の記録・続行規約）・承認の状態・意味の内容

照合値は内容を識別するための SHA-256 で、署名・認証ではありません（誰が作ったかは示さない）。辞書の順序・改行・実行環境・ファイルの絶対パスに依存しない正規化した JSON から作り、
意味の内容だけを入れます（根拠の文書の場所・行番号などの説明上の参照は入れない）。同じ ID・版の内容は変えない約束を、固定した照合値（``PINNED_*``）で機械的に確かめます。

カード id・モードの名前で分岐しません。``engine.py``・``resolution/`` はこのモジュールの入口（``resolve_for_new_game``・``require_state_conventions``・``stop_without_continuation``。v0.143 から
``continuation_for``・``record_application``）だけを呼びます。
"""

from __future__ import annotations

import dataclasses
import enum
import hashlib
import json
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from types import MappingProxyType
from typing import Any

from .errors import EngineError, UnsupportedError

# ---------------------------------------------------------------- 語彙

LAYER_BASELINE_USER = "baseline_user"  # 利用者が承認した指定（両モード共通の基礎集合。AGR-MODE-BASELINE-USER）
LAYER_CURRENT_BEHAVIOR = "current_behavior"  # 今の実装の挙動の記録（承認されていない仮定・簡略化を含む。採用の記録ではない）
LAYER_CONTINUATION = "continuation"  # 未決の場面を続ける規約（v0.142 は 0 件。v0.143 は S2a の 5 件。開発用の集合だけ）
LAYERS = (LAYER_BASELINE_USER, LAYER_CURRENT_BEHAVIOR, LAYER_CONTINUATION)

APPROVAL_USER_AGREED = "user_agreed"
APPROVAL_NOT_APPROVED = "not_approved"
APPROVALS = (APPROVAL_USER_AGREED, APPROVAL_NOT_APPROVED)

USAGE_STANDARD = "standard"  # 通常の対戦に使う集合
USAGE_DEVELOPMENT = "development"  # 規約がそろわない開発・検証用の集合（通常のプレイ用として完成扱いにしない）
USAGE_LEGACY = "legacy"  # 規約集合の記録がない旧状態の対応付け専用（新しい対戦には使わない）
USAGES = (USAGE_STANDARD, USAGE_DEVELOPMENT, USAGE_LEGACY)

# 集合の完全性の主張。この版の集合はどれも未決の場面で止まる（"halts_at_undecided"。v0.143 の続行側の集合も、5 規約の場面のほかでは止まる）。"play_complete"（止まらずに対戦を終えられる集合）を主張する集合は、完全性の判定が
# 未実装なので受け付けない（``completeness_problems`` が拡張点）
COMPLETENESS_HALTS = "halts_at_undecided"
COMPLETENESS_PLAY = "play_complete"
COMPLETENESS = (COMPLETENESS_HALTS, COMPLETENESS_PLAY)

INVALID_CONVENTION_SET_CODE = "INVALID_CONVENTION_SET"  # new_game に渡した規約集合の構成の誤り（対戦を始めない）
UNSUPPORTED_CONVENTION_SET_CODE = "UNSUPPORTED_CONVENTION_SET"  # 状態の規約集合を、この版が扱えない・登録の内容と合わない（推測で続けない）

# 照合値の領域の区切り（規約と集合の照合値が同じ JSON から同じ値にならないようにする）
_CONVENTION_DOMAIN = b"kyuura-convention/1\n"
_SET_DOMAIN = b"kyuura-convention-set/1\n"

# 意味の内容に入れない、登録の記録の項目（根拠の文書の場所・kyuura の記録の場所・画像の照合の記録。説明上の参照）
REFERENCE_FIELDS = frozenset({"source", "document", "kyuura_record", "print_check"})


class ConventionSetError(EngineError):
    """渡した規約集合の構成の誤り（未知・重複・競合・依存の不足・ID と版と内容の不一致・未実装・区分）。対戦を始めない。"""

    def __init__(self, problems: list[str]):
        super().__init__(INVALID_CONVENTION_SET_CODE, "; ".join(problems))
        self.problems = list(problems)


# ---------------------------------------------------------------- 正規化と照合値


def canonical(value: Any) -> Any:
    """照合値のための正規化。文字列は NFC・改行を LF に、並び（tuple・list）は list、辞書のキーは文字列だけ（順序は書き出しで並べる）、列挙は値、dataclass は項目の辞書。
    浮動小数点数・その他の型は受け付けない（実行環境で表し方が変わりうる）。"""
    if isinstance(value, bool) or value is None or isinstance(value, int):
        return value
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value.replace("\r\n", "\n").replace("\r", "\n"))
    if isinstance(value, enum.Enum):
        return canonical(value.value)
    if isinstance(value, (tuple, list)):
        return [canonical(v) for v in value]
    if isinstance(value, Mapping):
        if not all(isinstance(k, str) for k in value):
            raise TypeError("照合値の辞書のキーは文字列だけ")
        return {canonical(k): canonical(v) for k, v in value.items()}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return canonical({f.name: getattr(value, f.name) for f in dataclasses.fields(value)})
    raise TypeError(f"照合値に入れられない型 {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(canonical(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(domain: bytes, value: Any) -> str:
    return "sha256:" + hashlib.sha256(domain + canonical_bytes(value)).hexdigest()


# ---------------------------------------------------------------- 規約と集合


@dataclass(frozen=True)
class Convention:
    """規約 1 つの定義。意味の内容は ``content``（直接の値）か ``source``（エンジンの登録・同梱の記録から読む内容の名前。``CONTENT_SOURCES``）のどちらか。

    - ``requires``・``conflicts``: ほかの規約の (ID, 版)。``requires`` の不足・``conflicts`` の同居は構成の誤り
    - ``scenes``: 続行規約が当たる場面（停止の方針の台帳の場面 ID。``scene_index``）。基礎・今の挙動の記録は空
    - ``references``: 根拠の文書など（照合値に入れない）"""

    id: str
    version: int
    layer: str
    approval: str
    statement: str
    content: Mapping[str, Any] | None = None
    source: str | None = None
    requires: tuple[tuple[str, int], ...] = ()
    conflicts: tuple[tuple[str, int], ...] = ()
    scenes: tuple[str, ...] = ()
    references: tuple[str, ...] = ()


@dataclass(frozen=True)
class ConventionSet:
    """規約集合の定義。``members`` は含む規約の (ID, 版)（並びの順は意味を持たない。照合値は ID の順で作る）。``description`` は照合値に入れない説明。"""

    id: str
    version: int
    usage: str
    members: tuple[tuple[str, int], ...]
    completeness: str = COMPLETENESS_HALTS
    description: str = ""


@dataclass(frozen=True)
class ConventionSetIdentity:
    """状態に持つ規約集合の識別（変えられない値だけ。呼び出し元のオブジェクト・登録表を後から変えても、この値は変わらない）。``members`` は (規約 ID, 版, 照合値) を ID の順に。"""

    set_id: str
    version: int
    digest: str
    usage: str
    completeness: str
    members: tuple[tuple[str, int, str], ...]

    @property
    def key(self) -> tuple[str, int]:
        return self.set_id, self.version

    def record(self) -> dict[str, Any]:
        """書き出し・観測の形（全員に見える。秘密の情報は入らない）。"""
        return {"id": self.set_id, "version": self.version, "digest": self.digest, "usage": self.usage, "completeness": self.completeness,
                "members": [{"id": m, "version": v, "digest": d} for m, v, d in self.members]}


@dataclass(frozen=True)
class UnrecordedConventions:
    """規約集合の記録がない状態（v0.141 までの状態の写し。``GameState.__setstate__`` が、項目がないときだけ置く）。どの版で作った状態か・どの規約で処理したかを、この値から
    推測しない（``require_state_conventions`` が旧状態として扱える条件を確かめ、旧状態用の集合に対応付けるか拒否する）。"""


UNRECORDED = UnrecordedConventions()


# ---------------------------------------------------------------- 登録（この版の規約・集合）

CURRENT_SET_ID = "CS-KYUURA-CURRENT"
LEGACY_SET_ID = "CS-KYUURA-LEGACY-UNRECORDED"

# 利用者が承認した指定（基礎集合）。規約 ID は既存の利用者指定の ID をそのまま使う（新しい ID を作らない）。内容はエンジンの登録の記録から読む（``_user_registrations``）
USER_CONVENTION_IDS = (
    "USER-BIRTHDAY-COIN-ONLY", "USER-SPOKEN-CONDITION-IGNORED", "USER-QUIZ-HEIGHT-OFFICIAL-ZUKAN", "USER-SWAP-OWNERSHIP-RECEIVER",
    "USER-BILINGUAL-NAME-JAPANESE", "USER-MIND-GAMES-OPTIONAL-BEFORE-COST", "USER-MOUNTAIN-CRUSH-MILL-UP-TO-DECK", "USER-DESTRUCTIVE-FIRE-DECLARE-ORDER-UP-TO",
    "USER-SUDDEN-DEATH-OWNERSHIP-RESET", "USER-PRIZE-ORDER-ALWAYS-CHOSEN", "USER-PRIZE-ORDER-PER-PLAYER",
)
CURRENT_BEHAVIOR_ID = "CB-IMPLEMENTATION-ASSUMPTIONS"

_USER_STATEMENT = "利用者が承認した指定（対象・範囲は登録の記録のまま。ほかのカード・場面へ広げない）。公式の裁定・kyuura の研究上の解決ではない"
_CB_STATEMENT = ("この版のエンジンが実装している、利用者の承認のない実装上の仮定・正規化・簡略化・データの訂正の記録（実装上の仮定の一覧の項目）。今の挙動の記録で、承認・採用の記録"
                 "ではない（DEC-BASELINE-NONUSER・DEC-BASELINE-CENSUS・DEC-CARD-DATA-CORRECTIONS は未決のまま）")

CONVENTIONS: Mapping[tuple[str, int], Convention] = MappingProxyType({
    (c.id, c.version): c for c in (
        *(Convention(uid, 1, LAYER_BASELINE_USER, APPROVAL_USER_AGREED, _USER_STATEMENT, source="user_registrations",
                     references=("docs/stop-policy-classification.json conventions", "docs/ruleset-mode-design.md 4.2 節")) for uid in USER_CONVENTION_IDS),
        Convention(CURRENT_BEHAVIOR_ID, 1, LAYER_CURRENT_BEHAVIOR, APPROVAL_NOT_APPROVED, _CB_STATEMENT, source="current_behavior_records",
                   references=("docs/implementation-assumptions.json items", "kyuura_engine/data/convention_records.json")),
    )
})

_CURRENT_MEMBERS = tuple((uid, 1) for uid in USER_CONVENTION_IDS) + ((CURRENT_BEHAVIOR_ID, 1),)
SETS: Mapping[tuple[str, int], ConventionSet] = MappingProxyType({
    (s.id, s.version): s for s in (
        ConventionSet(CURRENT_SET_ID, 1, USAGE_STANDARD, _CURRENT_MEMBERS,
                      description="v0.142 の時点の今の挙動を固定した集合（利用者の指定 11 と、承認のない今の挙動の記録）。未決の場面では止める。プレイ用の続行規約はない"),
        ConventionSet(LEGACY_SET_ID, 1, USAGE_LEGACY, _CURRENT_MEMBERS,
                      description="規約集合の記録がない旧状態（v0.141 までの状態の写し）を、この版のエンジンの処理で扱うための固定の集合。過去の版の挙動を再現するとは主張しない"),
    )
})
DEFAULT_SET = (CURRENT_SET_ID, 1)

# ---------------------------------------------------------------- v0.143: S2a の続行規約（docs/play-policy-s2a-v0.143.md）
#
# 利用者の採用（2026-11-04「5規約をまとめて採用し、S2a-0〜4を一つの実装タスクとして進める案を採用します。」と、その指示の具体的な仕様）。公式の裁定・エラッタ・kyuura の研究上の
# 解決ではない（研究上の未解決は未解決のまま）。今の挙動の集合（CS-KYUURA-CURRENT@1）には入れず、開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1 だけに入れる。意味の内容
# （``content``）は場面ごとの処理の決め方で、照合値に入る。根拠の文書は ``references``（照合値に入れない）

S2A_SET_ID = "CS-KYUURA-PLAY-S2A"
S2A_ADOPTION = "利用者の採用（2026-11-04。S2a の 5 規約を一組として採用）。公式の裁定・エラッタ・kyuura の研究上の解決ではない"
S2A_REFERENCES = ("docs/play-policy-s2a-v0.143.md", "docs/play-policy-s2a-spec.md")

MULLIGAN_COUNT_ID = "PC-SETUP-MULLIGAN-COUNT"
PLAY_AS_POKEMON_ID = "PC-SETUP-PLAY-AS-POKEMON"
SIDE_ORDER_ID = "PC-CHECK-SIDE-ORDER"
COIN_COUNT_SHORT_ID = "PC-COIN-COUNT-SHORT"
KO_POINT_ID = "PC-CHECK-KO-POINT"

_S2A_CONVENTIONS = (
    Convention(MULLIGAN_COUNT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "準備の切り直しを回ごとに数え、片方のプレイヤーだけが切り直した回 1 回ごとに、もう一方のプレイヤーに補償 1 回（山札から 0〜2 枚を、補償を受けるプレイヤーが選ぶ）を与える。"
               "両方のプレイヤーが切り直した回は数えない。補償はサイドを置いたあと、ジャンケンの前",
               content={"adoption": S2A_ADOPTION,
                        "applies_when": "準備（最初の対戦・サドン・デスの延長戦の区間）の切り直しの回の並びに、両方の回と片方だけの回が両方ある",
                        "count": "片方だけの回の数（両方の回は数えない）", "per_compensation": "DrawMulliganCards 1 回（0〜rules.mulligan_draw_max_per_mulligan 枚。山札の枚数まで）",
                        "chooser": "補償を受けるプレイヤー", "timing": "サイドを置いたあと、ジャンケンの前（今の補償と同じ）",
                        "unchanged": ["両方の回しかない切り直し（どちらも引かない）", "片方だけの回しかない切り直し（今の補償）", "解決済みの初手・補償の処理"]},
               scenes=("UNRESOLVED_MULLIGAN_COMPENSATION#initial-setup", "UNRESOLVED_MULLIGAN_COMPENSATION#sudden-death-segment"), references=S2A_REFERENCES),
    Convention(PLAY_AS_POKEMON_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "準備の切り直しの判定と最初のポケモンの配置では、ポケモンとして場に出せるトレーナー（登録の型で識別する）を、たねポケモンカードとして数えない。ほかにたねポケモンカード・"
               "ベイビィポケモンカードがない手札は切り直す。最初のポケモンに選んだら、規約による不正な操作として拒否する",
               content={"adoption": S2A_ADOPTION,
                        "identification": "効果の登録の型 PlayAsPokemon（effects.play_as_pokemon_in_hand が見る、ポケモンとして場に出せるトレーナー）。カード ID では分けない",
                        "applies_when": ["準備（最初の対戦・延長戦の区間）で、たね・ベイビィのない手札に対象のカードがある", "準備の PlaceStartingPokemon で対象のカードを選んだ"],
                        "mulligan": "たね・ベイビィのない手札として、今の切り直しと同じく切り直す（回に数える）",
                        "placement": "IllegalActionError NOT_BASIC_POKEMON（入力の状態・乱数・ログを変えない。未解決の停止とは区別する）",
                        "unchanged": ["対戦が始まってからベンチに出す処理", "ベイビィの初手の規則（GR-2000-P308-BABY-SETUP）", "たね・ベイビィもある手札（切り直さない）"]},
               scenes=("UNRESOLVED_PLAY_AS_POKEMON_SETUP#initial-setup", "UNRESOLVED_PLAY_AS_POKEMON_SETUP#sudden-death-segment",
                       "UNRESOLVED_PLAY_AS_POKEMON_SETUP#setup-placement"), references=S2A_REFERENCES),
    Convention(SIDE_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックの同じ段階で両方のプレイヤーが同じ種類のコイン（ねむりのコイン・くろこげマーカーのコイン）を投げるときは、番を終えたプレイヤーの場から先に、次に相手の場の"
               "順に投げて処理する。それぞれの場はバトル場 → ベンチの並び。ねむりのコインは 1 枚ずつ結果を反映する。順番を選ぶ決定は出さない",
               content={"adoption": S2A_ADOPTION,
                        "applies_when": ["ポケモンチェックの 3 で、両方の対戦ポケモンがねむり", "ポケモンチェックの 1 で、両方のプレイヤーの場にくろこげマーカーののったポケモンがある"],
                        "order": "番を終えたプレイヤー（ポケモンチェックの直前の番のプレイヤー）→ 相手。それぞれの場はバトル場 → ベンチ",
                        "sleep_reflection": "1 枚（1 匹）ずつ結果を反映する。コインの枚数は投げる直前の場で決める",
                        "unchanged": ["ポケモンチェックの段階の順序", "片方だけが投げる場合", "きのみの順番（BY1）", "くろこげマーカーのコインの技術的上限",
                                      "両方のきぜつ", "一般の同時効果", "サイドを取る順番（採用済みの利用者の指定）"]},
               scenes=("UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER", "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER"), references=S2A_REFERENCES),
    Convention(COIN_COUNT_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "共通の数量処理のチェック地点で、コインの「おもて」の数で決まった枚数 H が、その時点の対象の枚数 N より多いときは、対象 N 枚をすべて処理する（min(H, N) 枚）。H は丸めずに"
               "ログに残し、コインを途中で打ち切らない。選ぶ人・対象の判定・防護と無効化は今の処理のまま",
               content={"adoption": S2A_ADOPTION,
                        "applies_when": "チェック地点（interruption.check_quantity）で H > N（N = 0 をふくむ）。ファイヤーのドライアップ（DU1）・怪電波マシーン（TW1）の要素だけ",
                        "process": "min(H, N) 枚", "coins": "H は実際のコインの結果のまま（ナツメのESPのやり直しは最後に確定した並び）",
                        "unchanged": ["使う前・宣言の前に決まる使用条件（TW2 など）", "選んだ対象で起こる別の未決事項", "途中停止した状態の再開",
                                      "ほかのカードへの不足の処理の一般化", "怪電波マシーンを使ったら番が終わる"]},
               scenes=("UNRESOLVED_DRY_UP_WATER_ENERGY_SHORT", "UNRESOLVED_THOUGHT_WAVE_MACHINE_ENERGY_SHORT"), references=S2A_REFERENCES),
    Convention(KO_POINT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックでは、1 の「指示されたこと」（くろこげマーカーのコイン・悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」のダメージを終えてから、"
               "1 回だけきぜつを判定する。1 のあとに HP 以上のダメージになったポケモンも、その判定まで場に残り、2 のどくのダメージを受ける",
               content={"adoption": S2A_ADOPTION,
                        "applies_when": "ポケモンチェックの 1 のあとに HP 以上のポケモンがいて、1 と 2 のあいだに判定する読み方と結果が変わる（PK1）",
                        "judgement": "2 のあとに 1 回（今の処理の順のまま）",
                        "unchanged": ["両方のきぜつ", "SC1", "AL1・AL3", "PO1〜PO3", "KA1・VS1・DE1", "BY1"]},
               scenes=("UNRESOLVED_POKEMON_CHECK_MID_KNOCKOUT",), references=S2A_REFERENCES),
)
S2A_MEMBERS = tuple((c.id, c.version) for c in _S2A_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _S2A_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (S2A_SET_ID, 1): ConventionSet(S2A_SET_ID, 1, USAGE_DEVELOPMENT, _CURRENT_MEMBERS + S2A_MEMBERS,
                                   description=("v0.143 の開発用の部分的な集合: 今の挙動の集合の規約 12 件と、S2a の続行規約 5 件。5 規約の場面だけを続け、ほかの未決の場面では今の停止"
                                                "コードで止める（すべての未決の場面で止まらない完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.145: ［ポイズンミスト］とどくの量の続行規約（docs/poison-mist-play-po-v0.145.md）
#
# 利用者の採用（2026-11-05「方針を採用します。」と、その指示の採用仕様。仕様案は docs/poison-mist-play-policy-spec.md）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （PO1〜PO3 は研究上の未解決のまま）。今の挙動の集合・S2a の集合には入れず、新しい開発用の部分的な集合 CS-KYUURA-PLAY-PO@1 だけに入れる

PO_SET_ID = "CS-KYUURA-PLAY-PO"
PO_ADOPTION = "利用者の採用（2026-11-05。PO1〜PO3 の続行規約 3 件を、仕様案の範囲で採用）。公式の裁定・エラッタ・kyuura の研究上の解決ではない"
PO_REFERENCES = ("docs/poison-mist-play-po-v0.145.md", "docs/poison-mist-play-policy-spec.md")

POISON_AMOUNT_ORDER_ID = "PC-POISON-AMOUNT-ORDER"
POISON_MIST_TARGETS_ID = "PC-POISON-MIST-TARGETS"
POISON_MIST_SOURCE_LEFT_ID = "PC-POISON-MIST-SOURCE-LEFT"

_PO_CONVENTIONS = (
    Convention(POISON_AMOUNT_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックの「どく」のダメージは、ポケモンチェックの時点で、どく状態の性質（特殊などくの決まった量、またはダメージカウンターの数にかける数）→ ［ポイズンミスト］"
               "（はたらけば量をその数にする）→ 鋼エネルギー（受けるダメージの「-10」。0 より小さくしない）の順に当てはめて決める",
               content={"adoption": PO_ADOPTION,
                        "applies_when": "どくの量を変える効果の当てはめる順番（effects._poison_orders の並べかえ）で量が変わる（PO1）",
                        "order": ["どく状態の性質（特殊などくの量・かける数）", "［ポイズンミスト］", "鋼エネルギー"],
                        "time": "ポケモンチェックの 2 の「どく」の時点（1 のあとの場）",
                        "floor": "鋼エネルギーの「-10」は 0 より小さくしない（energy_received_damage のまま）",
                        "unchanged": ["TP3（違うどく状態への上書き）", "キョウのどくの順番", "KA1（受けるダメージを変える特殊能力）", "PX1",
                                      "性質の 2 つ（特殊などくの量とかける数）のあいだの順番（今の写しでは同時に持たない）", "量が 1 つに決まる組の量・記録"]},
               scenes=("UNRESOLVED_POISON_CHANGE_ORDER",), references=PO_REFERENCES),
    Convention(POISON_MIST_TARGETS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ポイズンミスト］の効果は、ポケモンチェックの時点でどく状態のすべてのポケモン（お互いの場）が受ける「どく」のダメージに当てはまる。力を使った時点でどく状態だったかは問わない",
               content={"adoption": PO_ADOPTION,
                        "applies_when": "力を使う前からどく状態だったポケモン（PoisonMist.poisoned_before）に当てはめるかで量が変わる（PO2）",
                        "targets": "ポケモンチェックの時点でどく状態のポケモン（使ったあとにどく状態になった・回復した・またどく状態になったポケモンも、時点の状態で決める）",
                        "unchanged": ["どく状態になるか自体の未決の停止", "記録 poisoned_before（状態の形）", "量が 1 つに決まる組の量・記録", "2 つ以上の記録は足さない（v0.119 のまま）"]},
               scenes=("UNRESOLVED_POISON_MIST_EARLIER_POISON",), references=PO_REFERENCES),
    Convention(POISON_MIST_SOURCE_LEFT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ポイズンミスト］を使ったポケモン（記録の発生源の場の番号）が場をはなれたら、その発生源の記録の効果は終わる（そのあとのポケモンチェックで当てはめない）。発生源が場に"
               "いるまま特殊能力が消えた記録（#power-lost）は対象にしない",
               content={"adoption": PO_ADOPTION,
                        "applies_when": "中断のある記録の発生源の場の番号のポケモンが、ポケモンチェックの時点で場にいない（PO3 の #source-left）",
                        "left_play": "場の番号のポケモンが場にいない（きぜつ・手札・山札・トラッシュなど）。バトル場とベンチのあいだの移動・進化・退化・へんしんは場をはなれていない",
                        "per_source": "記録（発生源）ごとに判断し、場にいない発生源の記録だけを当てはめない。ほかの発生源の記録は消さない",
                        "state": "記録・中断の印は変えない（量の判断で使わないだけ。使ったプレイヤーの次の番の始めに今までどおり消える）",
                        "unchanged": ["#power-lost（かがくへんかガス・退化・へんしんなどで発生源が場にいるまま力が消えた記録。今の停止のまま）", "ほかの特殊能力・持続する効果の発生源",
                                      "効果の重複・加算・最大値（新しく決めない）", "量が 1 つに決まる組の量・記録"]},
               scenes=("UNRESOLVED_POISON_MIST_SOURCE#source-left",), references=PO_REFERENCES),
)
PO_MEMBERS = tuple((c.id, c.version) for c in _PO_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _PO_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (PO_SET_ID, 1): ConventionSet(PO_SET_ID, 1, USAGE_DEVELOPMENT, _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS,
                                  description=("v0.145 の開発用の部分的な集合: 今の挙動の集合の規約 12 件・S2a の続行規約 5 件と、［ポイズンミスト］とどくの量の続行規約 3 件。8 規約の場面"
                                               "だけを続け、ほかの未決の場面（#power-lost をふくむ）では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.186: 突風・ポケモンいれかえ・きずぐすりの続行規約（docs/play-convention-tr3-v0.186.md）
#
# 利用者の採用（2026-11-15。設計 docs/play-convention-three-trainers.md の推奨値）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない（GW5 など厳密側の
# 停止コードは active のまま）。今の挙動の集合・S2a・PO の集合には入れず、新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR3@1 だけに入れる。処理はどれも、受理の前の確かめ
# （``check_playable``。手札から使う・錯乱ジムでかわりに使う・サイキックコントロールで使う、の同じ関数）で、未裁定の停止の代わりに規約による不正な操作として拒否する

TR3_SET_ID = "CS-KYUURA-PLAY-TR3"
TR3_ADOPTION = ("利用者の採用（2026-11-15。3 条件とも使えない・カードを消費しない。通常の使用と代用の使用に同じ条件）。プレイ用の取り決めで、公式の裁定・エラッタ・"
                "kyuura の研究上の解決ではない")
TR3_REFERENCES = ("docs/play-convention-tr3-v0.186.md", "docs/play-convention-three-trainers.md")

GUST_WITHOUT_OPPONENT_BENCH_ID = "PC-GUST-WITHOUT-OPPONENT-BENCH"
SWITCH_WITHOUT_BENCH_ID = "PC-SWITCH-WITHOUT-BENCH"
POTION_WITHOUT_DAMAGE_ID = "PC-POTION-WITHOUT-DAMAGE"

_TR3_PATHS = "手札から使う（PlayTrainer）・錯乱ジムの「うら」でかわりに使う・サイキックコントロールで使う（同じ check_playable。使う人から見た条件）"
_TR3_UNCHANGED_COMMON = ["受理のあとに対象がいなくなった場合（v0.67 の ends_on_lost_target など。今の処理のまま）", "対象がいる場合の処理",
                         "ほかの未裁定（AL2・SG1・MH1・MH2・TK1・MG1 など。今の停止のまま）", "ほかのカード（同じ形の問いのほかのカード）", "厳密側・既存の集合の停止"]
_TR3_CONVENTIONS = (
    Convention(GUST_WITHOUT_OPPONENT_BENCH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "突風（登録の型 SwitchOpponentWithBench）は、使う人の相手のベンチが空なら使えない（規約による不正な操作として拒否する。カードは手札のまま・状態・乱数・ログを変えない）",
               content={"adoption": TR3_ADOPTION, "applies_when": "受理の前（check_playable）に、使う人の相手のベンチ（公開の値）が空",
                        "identification": "効果の登録の型 SwitchOpponentWithBench（再録の版をふくむ）。カード ID では分けない", "paths": _TR3_PATHS,
                        "rejection_code": "NO_OPPONENT_BENCH", "unchanged": _TR3_UNCHANGED_COMMON},
               scenes=("UNRESOLVED_GUST_WITHOUT_OPPONENT_BENCH",), references=TR3_REFERENCES),
    Convention(SWITCH_WITHOUT_BENCH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンいれかえ（登録の型 SwitchWithBench）は、使う人のベンチが空なら使えない（規約による不正な操作として拒否する。カードは手札のまま・状態・乱数・ログを変えない）",
               content={"adoption": TR3_ADOPTION, "applies_when": "受理の前（check_playable）に、使う人のベンチ（公開の値）が空",
                        "identification": "効果の登録の型 SwitchWithBench（再録の版をふくむ）。カード ID では分けない", "paths": _TR3_PATHS,
                        "rejection_code": "NO_BENCH", "unchanged": _TR3_UNCHANGED_COMMON},
               scenes=("UNRESOLVED_SWITCH_WITHOUT_BENCH",), references=TR3_REFERENCES),
    Convention(POTION_WITHOUT_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "きずぐすり（登録の型 RemoveDamageCounters）は、使う人の場（バトル場とベンチ）にダメージのあるポケモンがいなければ使えない（規約による不正な操作として拒否する。"
               "カードは手札のまま・状態・乱数・ログを変えない）",
               content={"adoption": TR3_ADOPTION, "applies_when": "受理の前（check_playable）に、使う人の場のどのポケモンもダメージ（公開の値）が 0",
                        "identification": "効果の登録の型 RemoveDamageCounters（再録の版をふくむ）。カード ID では分けない", "paths": _TR3_PATHS,
                        "rejection_code": "NO_DAMAGE_COUNTERS",
                        "unchanged": _TR3_UNCHANGED_COMMON + ["ダメージのないポケモンを選んだとき（UNRESOLVED_POTION_UNDAMAGED_TARGET。受理のあとの未裁定）"]},
               scenes=("UNRESOLVED_POTION_WITHOUT_DAMAGE",), references=TR3_REFERENCES),
)
TR3_MEMBERS = tuple((c.id, c.version) for c in _TR3_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR3_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR3_SET_ID, 1): ConventionSet(TR3_SET_ID, 1, USAGE_DEVELOPMENT, _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS,
                                   description=("v0.186 の開発用の部分的な集合: CS-KYUURA-PLAY-PO@1 の 20 規約と、突風・ポケモンいれかえ・きずぐすりの続行規約 3 件。11 規約の場面だけを"
                                                "続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.195: エネルギー回収の 0 枚の答えの続行規約（docs/play-convention-tr4-v0.195.md）
#
# 利用者の採用（2026-11-21。設計 docs/er9-energy-retrieval-zero-design.md の案 B）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない（ER9 の停止コードは
# 厳密側・既存の集合・初回の範囲の外の経路で active のまま）。今の挙動の集合・S2a・PO・TR3 の集合には入れず、新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR4@1 だけに入れる。
# 処理は受理のあとの答えの確かめ（``DiscardFromHandThenRetrieveEnergy.resume`` の空の答えの分岐）で、未裁定の停止の代わりに受理して使い終える（``convention_applied`` を書く）

TR4_SET_ID = "CS-KYUURA-PLAY-TR4"
TR4_ADOPTION = ("利用者の採用（2026-11-21。案 B: 0 枚を受理して、エネルギー回収の使用を終える。手札から通常に使ったエネルギー回収だけ・明示的に選んだ新しいプレイ用の集合だけで"
                "有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR4_REFERENCES = ("docs/play-convention-tr4-v0.195.md", "docs/er9-energy-retrieval-zero-design.md")

ENERGY_RETRIEVAL_ZERO_ID = "PC-ENERGY-RETRIEVAL-ZERO"

_TR4_CONVENTIONS = (
    Convention(ENERGY_RETRIEVAL_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "エネルギー回収（登録の型 DiscardFromHandThenRetrieveEnergy）の基本エネルギーカードの選択で、選べるカードがあっても 0 枚を選べる。0 枚を選んだら、手札に加えずに"
               "このカードを使い終える（使うためにトラッシュしたカードはもどさない。使用の取り消しではない）",
               content={"adoption": TR4_ADOPTION,
                        "applies_when": "回収の決定（retrieve_energy）の答えが空で、使用が手札からの通常の使用（受理のあとの答えの確かめ。状態の値で決める）",
                        "identification": ("効果の登録の型 DiscardFromHandThenRetrieveEnergy（再録の版をふくむ。カード ID では分けない）。超エネルギー回収（SuperEnergyRetrieval）は"
                                           "別の停止コード（UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE）なので当たらない"),
                        "path": ("手札からの通常の使用: 状態の使用中の記録（TrainerInUse）の user・via が None・外側の使用（trainer_stack）がない、かつ、このカードの最後の "
                                 "play_trainer（手札から。via・source_zone がない）のあとに、錯乱ジムのコイン（chaos_check）・かわりに使うかの答え（chaos_answered）・"
                                 "［ちえくらべ］の答え（trainer_reaction_answered）・スタジアムの追加の条件のトラッシュ（discard_from_hand の stadium_card）がない"),
                        "not_applied_paths": ["錯乱ジムのコインが「おもて」で持ち主が使う", "錯乱ジムの「うら」で相手がかわりに使う", "サイキックコントロールで相手のトラッシュから使う",
                                              "［ちえくらべ］を使うかを聞いたあとの使用（ER9 の停止のまま）"],
                        "on_zero": {"cost": "もどさない（トラッシュのまま）", "retrieve": "なし（手札に加えない）", "trainer": "持ち主のトラッシュ（discard_trainer）",
                                    "decision": "終わり", "next": "同じ番の MAIN"},
                        "record": ["player", "available"],
                        "unchanged": ["1 枚以上の答え", "選ぶ数の上限・選べるもの（費用にしたカードを除く）", "費用の決定", "使う前の確かめ（ER10・ポケモンタワー）",
                                      "超エネルギー回収（SR1・SR2）", "ワザの UNRESOLVED_RECOVER_ZERO_ENERGY", "ほかの「最大 N 枚」の場面", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE",), references=TR4_REFERENCES),
)
TR4_MEMBERS = tuple((c.id, c.version) for c in _TR4_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR4_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR4_SET_ID, 1): ConventionSet(TR4_SET_ID, 1, USAGE_DEVELOPMENT, _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS,
                                   description=("v0.195 の開発用の部分的な集合: CS-KYUURA-PLAY-TR3@1 の 23 規約と、エネルギー回収の 0 枚の答えの続行規約 1 件。12 規約の場面だけを"
                                                "続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.196: エナジーへんかんの 0 枚の答えの続行規約（docs/play-convention-tr6-v0.196.md）
#
# 利用者の採用（2026-11-21。設計 docs/h4-recover-zero-design.md の案 B）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない（H4 の停止コードは
# 厳密側・既存の集合・対象の外の経路で active のまま）。今の挙動の集合・S2a・PO・TR3・TR4 の集合には入れず、新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR6@1 だけに入れる
# （TR5 は ER10 の設計の案で使った名前なので使わない）。処理はワザの途中の回収の決定の再開（``resolution.programs.RecoverEnergy.resume`` の空の答えの分岐）で、未裁定の停止の
# 代わりに何も手札に加えずに次の要素へ進む（``convention_applied`` を書く）

TR6_SET_ID = "CS-KYUURA-PLAY-TR6"
TR6_ADOPTION = ("利用者の採用（2026-11-21。案 B: 0 枚を受理して、何も手札に加えずにワザの続き（自分へのダメージ）へ進む。ワザを使ったポケモン自身の印刷のエナジーへんかんと、"
                "ピッピ・ピクシーのゆびをふるで相手のポケモン自身のエナジーへんかんを使う経路だけ・明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、"
                "公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR6_REFERENCES = ("docs/play-convention-tr6-v0.196.md", "docs/h4-recover-zero-design.md")

ENERGY_CONVERSION_ZERO_ID = "PC-ENERGY-CONVERSION-ZERO"

_TR6_CONVENTIONS = (
    Convention(ENERGY_CONVERSION_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "エナジーへんかん（解決の基盤の要素 RecoverEnergy。自分のトラッシュのエネルギーカードを最大 2 枚手札に加える）の選択で、選べるカードがあっても 0 枚を選べる。"
               "0 枚を選んだら、何も手札に加えずにワザの続き（自分へのダメージ）を処理する",
               content={"adoption": TR6_ADOPTION,
                        "applies_when": "ワザの途中の回収の決定（recover_energy。最小 0）の答えが空で、ワザの経路が下の 2 つのどちらか（決定の再開の時点の状態の値で決める）",
                        "identification": ("解決の基盤の要素 RecoverEnergy（効果の登録の型 RecoverEnergyAndSelfDamage から作る。カード ID では分けない）。最小が 1 以上の回収の要素"
                                           "（RecoverEnergyByHeads・RecoverSpecialEnergy）は H4 を投げないので当たらない"),
                        "path": ("元のワザ: 宣言したワザと処理しているワザが同じで、ワザを使ったポケモンの印刷のカードがそのワザのカード。"
                                 "ゆびをふる: 宣言したワザの効果の登録の型が CopyOpponentAttackEffect（ピッピ・ピクシー）で、ワザを使ったポケモンの印刷のカードが宣言したワザのカード、"
                                 "処理しているワザ（copied）のカードが相手のバトル場のポケモンの印刷のカード"),
                        "not_applied_paths": ["メタモンの［へんしん］で持つワザ（ワザを使ったポケモンの印刷のカードがワザのカードでない）",
                                              "ゆびをふるのほかのワザのコピー（カスミのコダックのちょうのうりょく・思い出させるなど。効果の型が違う）",
                                              "ゆびをふるで、相手の［へんしん］などで持つワザを選んだとき（相手の印刷のカードがワザのカードでない）"],
                        "on_zero": {"cost": "変わらない（ワザの費用でエネルギーをトラッシュしない）", "recover": "なし（手札に加えない）",
                                    "next": "次の要素（自分への 10 ダメージ。きぜつの確かめと番の進行は今の処理）", "decision": "終わり"},
                        "record": ["player", "available"],
                        "unchanged": ["1 枚以上の答え", "選ぶ数の上限・選べるもの", "トラッシュにエネルギーカードがないとき（H5。決定なし）",
                                      "ポケモンタワー・［アレルギーほうし］（要素を処理しない）", "先読み（1 枚以上だけを試す）", "エネルギー回収（ER9・ER10）・超エネルギー回収（SR1・SR2）",
                                      "ほかの「最大 N 枚」の場面", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_RECOVER_ZERO_ENERGY",), references=TR6_REFERENCES),
)
TR6_MEMBERS = tuple((c.id, c.version) for c in _TR6_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR6_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR6_SET_ID, 1): ConventionSet(TR6_SET_ID, 1, USAGE_DEVELOPMENT, _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS,
                                   description=("v0.196 の開発用の部分的な集合: CS-KYUURA-PLAY-TR4@1 の 24 規約と、エナジーへんかんの 0 枚の答えの続行規約 1 件。13 規約の場面だけを"
                                                "続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.197: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約（docs/play-convention-tr7-v0.197.md）
#
# 利用者の採用（2026-11-22。設計 docs/t19b-evaded-effect-coin-design.md の案 B。族の案 PC-NULLIFIED-ELEMENT-COIN のうち、T19b の特殊状態の要素の経路だけ）。プレイ用の
# 取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない（T19b の停止コードは厳密側・既存の集合・対象の外の経路で active のまま）。今の挙動の集合・S2a・PO・TR3・
# TR4・TR6 の集合には入れず、新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR7@1 だけに入れる。処理は特殊状態の要素のワザのコインの前（``resolution.programs.Status.run``
# の T19b の分岐）で、未裁定の停止の代わりにワザを使った側がコインを 1 回投げ、結果を使わずに次へ進む（``convention_applied`` を書く）

TR7_SET_ID = "CS-KYUURA-PLAY-TR7"
TR7_ADOPTION = ("利用者の採用（2026-11-22。案 B: 「とうめい」の「おもて」でワザのダメージと特殊状態を受けないと決まったあとの、特殊状態にするかを決めるワザのコインを、"
                "ワザを使った側が説明どおり 1 回投げ、結果を使わずにワザの続きへ進む。効果の登録の型が ConfuseOnHeads・PoisonOnHeads・ParalyzeOnHeads の元のワザの、"
                "相手の対戦ポケモンへの特殊状態の要素だけ・明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR7_REFERENCES = ("docs/play-convention-tr7-v0.197.md", "docs/t19b-evaded-effect-coin-design.md")

T19B_NULLIFIED_STATUS_COIN_ID = "PC-T19B-NULLIFIED-STATUS-COIN"

_TR7_CONVENTIONS = (
    Convention(T19B_NULLIFIED_STATUS_COIN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手の対戦ポケモンが、そのワザのダメージの要素で「とうめい」の「おもて」になり、そのワザのダメージと効果を受けないと決まっているとき、そのポケモンを特殊状態に"
               "するかだけを決めるワザのコインを、ワザを使ったプレイヤーが説明どおり 1 回投げる。結果にかかわらず特殊状態にせず、ワザの続きを処理する",
               content={"adoption": TR7_ADOPTION,
                        "family": "PC-NULLIFIED-ELEMENT-COIN（族の案）のうち、T19b の特殊状態の要素の経路だけ",
                        "applies_when": ("特殊状態の要素（解決の基盤の要素 Status。相手の対戦ポケモン・この要素のコインが「おもて」で特殊状態・「うら」の効果なし）のコインの前で、"
                                         "対象がこのワザの「とうめい」で受けないと決まっていて（HP 以上ではない）、ワザの経路が元のワザのとき"),
                        "identification": ("効果の登録の型が ConfuseOnHeads・PoisonOnHeads・ParalyzeOnHeads（ダメージ → この要素のコイン → 特殊状態。カード ID では分けない）。"
                                           "元のワザ: 宣言したワザと処理しているワザが同じで、ワザを使ったポケモンの印刷のカードがそのワザのカード"),
                        "not_applied_paths": ["ほかの型の特殊状態の要素（「うら」の効果のある型・ダメージのない型・自分への特殊状態・ほかの要素と組む型）",
                                              "特殊状態の要素でない T19b の箇所（入れ替え・禁止・エネルギーやトレーナーのトラッシュ・ダメージの量・ワザ全体のコインなど）",
                                              "コピー・［へんしん］などで持つワザ（元のワザでない経路）",
                                              "UNRESOLVED_PREVENTED_COIN_DAMAGE・UNRESOLVED_PREVENTED_EFFECT_COIN・UNRESOLVED_DISCARD_PROTECTED_COIN・UNRESOLVED_KEEP_VOIDED_DISCARD_COIN"],
                        "on_apply": {"coin": "ワザを使ったプレイヤーが 1 枚（公開のコインのログ。source attack）", "result": "使わない（特殊状態にしない）",
                                     "log": "規約を当てた記録のあとにコイン。「おもて」なら受けない記録（attack_evaded）", "next": "ワザの続き（ワザのあとの処理・番の終わりは今の処理）"},
                        "record": ["player", "target_owner", "pokemon_id", "element"],
                        "unchanged": ["「とうめい」の「うら」（受ける。HP 以上ならワザのコインを投げない）", "「とうめい」がはたらかないとき・最終ダメージが 0 のとき",
                                      "候補・入力・確かめの契約", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_EVADED_EFFECT_COIN",), references=TR7_REFERENCES),
)
TR7_MEMBERS = tuple((c.id, c.version) for c in _TR7_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR7_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR7_SET_ID, 1): ConventionSet(TR7_SET_ID, 1, USAGE_DEVELOPMENT,
                                   _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS,
                                   description=("v0.197 の開発用の部分的な集合: CS-KYUURA-PLAY-TR6@1 の 25 規約と、「とうめい」で受けないと決まったあとの特殊状態のワザのコインの"
                                                "続行規約 1 件。14 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.198: ラッキースタジアムの別の個体の同じ番の使用の続行規約（docs/play-convention-tr8-v0.198.md）
#
# 利用者の指示（2026-11-23。設計 docs/rs1-lucky-stadium-replacement-design.md 12 章の規約を TR8 に実装する）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の
# 解決ではない（RS1 の停止コードは厳密側・既存の集合・事例 #other で active のまま）。今の挙動の集合・S2a・PO・TR3・TR4・TR6・TR7 の集合には入れず、新しい開発用の部分的な
# 集合 CS-KYUURA-PLAY-TR8@1 だけに入れる。処理は回数の確かめ（``effects._check_stadium_use_count``）の RS1 の分岐で、事例 #lucky-once-stated-replacement の未裁定の停止の
# 代わりに受け付け、受理の処理（``engine._use_stadium``）が ``convention_applied`` を書く

TR8_SET_ID = "CS-KYUURA-PLAY-TR8"
TR8_ADOPTION = ("利用者の指示（2026-11-23。設計 docs/rs1-lucky-stadium-replacement-design.md 12 章: 「自分の番ごとに1回」のラッキースタジアムをこの番に使ったあと、同じ番に"
                "同じ名前の別の個体へ入れかわったとき、その個体を 1 回使える。回数はプレイヤー・自分の番・カードの個体。効果の登録の型 CoinDrawStadium で once_stated の版"
                "だけ・明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR8_REFERENCES = ("docs/play-convention-tr8-v0.198.md", "docs/rs1-lucky-stadium-replacement-design.md")

LUCKY_STADIUM_REPLACEMENT_ID = "PC-LUCKY-STADIUM-REPLACEMENT"

_TR8_CONVENTIONS = (
    Convention(LUCKY_STADIUM_REPLACEMENT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分の番ごとに1回」と書かれたラッキースタジアムを、この番に使ったあと、同じ名前の別のカードに入れかわったとき、新しいカードの効果を 1 回使える。"
               "回数はプレイヤー・自分の番・カードの個体で数える",
               content={"adoption": TR8_ADOPTION,
                        "applies_when": ("回数の確かめの RS1 の分岐（このカードの記録がない・トレーナーの使用の禁止がない・この番にそのプレイヤーが同じ名前の別のカードを使った）で、"
                                         "場のカードと、その同じ名前の記録のすべてのカードの効果の登録の型が CoinDrawStadium で once_stated が真のとき"),
                        "identification": ("効果の登録の型 CoinDrawStadium・once_stated（カード ID では分けない）。記録のカードの版は CardInstance.card_id（対戦の中で変わらない。"
                                           "場所は読まない）"),
                        "not_applied_paths": ["同じ個体の 2 回目（STADIUM_ALREADY_USED）", "使った個体が同じ番に場にもどる（UNRESOLVED_STADIUM_REUSE_AFTER_RETURN）",
                                              "トレーナーの使用の禁止（UNRESOLVED_STADIUM_ACTIVATION_UNDER_TRAINER_BAN）", "PRN-027（LK1。once_stated が偽）",
                                              "PRN-027 を使った記録がある入れかえ（RS1 の事例 #other）", "セキチクシティジム（FG1）",
                                              "エネルギースタジアム・キョウの忍者ジム・いやしの野原・ラジオとうの RS1（事例 #other）"],
                        "on_apply": {"log": "stadium_used のあと・コインの前に規約を当てた記録", "coin": "使ったプレイヤーが 1 枚（今のラッキースタジアムの処理）",
                                     "heads": "1 枚引く（山札 0 なら引かない・負けにしない）", "record": "(使ったプレイヤー, 新しい個体) を記録に足す"},
                        "record": ["player", "card", "used_cards"],
                        "unchanged": ["番の最初の使用", "名前の違うスタジアムの記録を数えないこと", "候補・入力・確かめの契約", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT#lucky-once-stated-replacement",), references=TR8_REFERENCES),
)
TR8_MEMBERS = tuple((c.id, c.version) for c in _TR8_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR8_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR8_SET_ID, 1): ConventionSet(TR8_SET_ID, 1, USAGE_DEVELOPMENT,
                                   _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS,
                                   description=("v0.198 の開発用の部分的な集合: CS-KYUURA-PLAY-TR7@1 の 26 規約と、ラッキースタジアムの別の個体の同じ番の使用の続行規約 1 件。"
                                                "15 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# ---------------------------------------------------------------- v0.256: 山札の上から決まった枚数をトラッシュする効果で山札が足りないときの続行規約（docs/play-convention-tr9-v0.256.md）
#
# 利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2「あるだけ処理する」のうち D11（HC6）。D9（FC1）は次の版）。プレイ用の取り決めで、公式の裁定・
# エラッタ・kyuura の研究上の解決ではない（HC6 の停止コードは厳密側・既存の集合で active のまま）。今の挙動の集合・S2a・PO・TR3・TR4・TR6・TR7・TR8 の集合には入れず、新しい
# 開発用の部分的な集合 CS-KYUURA-PLAY-TR9@1 だけに入れる。処理は HC6 を投げる 7 か所（``effects.deck_short_continuation``・``effects.apply_deck_short``）で、使う前・答えの
# ときの未裁定の停止の代わりに受け付け、トラッシュする直前に ``convention_applied`` を書いて、山札にあるだけをトラッシュする

TR9_SET_ID = "CS-KYUURA-PLAY-TR9"
TR9_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2 の D11: 山札の上から決まった枚数をトラッシュする効果で、山札の枚数が"
                "足りないときは、あるだけトラッシュして、そのあとの処理を行う。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の"
                "研究上の解決ではない")
TR9_REFERENCES = ("docs/play-convention-tr9-v0.256.md", "docs/play-stop-decision-sheet-v0.254.md")

DISCARD_DECK_SHORT_ID = "PC-DISCARD-DECK-SHORT"

_TR9_CONVENTIONS = (
    Convention(DISCARD_DECK_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "山札の上から決まった枚数のカードをトラッシュする効果で、その山札の枚数が足りないとき、山札にあるだけ（0 枚をふくむ）をトラッシュして、そのあとの処理を行う",
               content={"adoption": TR9_ADOPTION,
                        "applies_when": ("HC6 の停止コードを投げる箇所（トレーナー・特殊能力・ワザの要素）で、トラッシュする山札の枚数（公開）が、説明の決まった枚数・コインの"
                                         "「おもて」の数・はがしてすてた枚数より少ないとき"),
                        "identification": "停止コード UNRESOLVED_DISCARD_DECK_SHORT の場面（効果の登録の型・要素の共通の処理。カード ID では分けない）",
                        "on_apply": {"log": "トラッシュする直前に規約を当てた記録（必要な数・山札の枚数・処理した数）", "discard": "山札の上から、あるだけ（山札の枚数）をトラッシュする",
                                     "after": "トラッシュしたカードを読む処理（手札に加える・つける・ダメージを数える）は、実際にトラッシュしたカードだけで行う",
                                     "deck_zero": "0 枚をトラッシュする（カードを引くことではないので、負けにしない）"},
                        "record": ["player", "target_owner", "source", "required", "available", "processed"],
                        "unchanged": ["山札の枚数が足りる使用", "「好きなだけはがしてすてる」の 0 枚の答え（HC5）", "山札の上から見る・引く・加える効果の不足（別の停止コード）",
                                      "トラッシュするかもしれないカードの問い（ミラクルエネルギー・色が決まらないポケモン）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_DISCARD_DECK_SHORT",), references=TR9_REFERENCES),
)
TR9_MEMBERS = tuple((c.id, c.version) for c in _TR9_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR9_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR9_SET_ID, 1): ConventionSet(TR9_SET_ID, 1, USAGE_DEVELOPMENT,
                                   _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS,
                                   description=("v0.256 の開発用の部分的な集合: CS-KYUURA-PLAY-TR8@1 の 27 規約と、山札の上から決まった枚数をトラッシュする効果で山札が足りないときの"
                                                "続行規約 1 件。16 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.257（docs/play-convention-tr10-v0.257.md）: 説明が決まった数のカード・ポケモンを選ばせるとき、選べるものがその数より少ない場面（FC1。事例 #public-counts・
# #deck-contents）の続行規約。利用者の決定（2026-12-16。決定用の一覧の G2 の D9。0 のときのトレーナーは使えない）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （FC1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR10@1 だけに入れる。処理は FC1 を投げる箇所
# （``effects.stated_short_continuation``・``effects.stated_count``・``effects.stated_none_rejection``）

TR10_SET_ID = "CS-KYUURA-PLAY-TR10"
TR10_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2 の D9: 決まった数に足りないときは、あるだけ処理する。選べるものが 0 の"
                 "トレーナーは、採用済みの「対象がなければ使えない」と同じ形で使えない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・"
                 "kyuura の研究上の解決ではない")
TR10_REFERENCES = ("docs/play-convention-tr10-v0.257.md", "docs/play-stop-decision-sheet-v0.254.md")

STATED_CARDS_SHORT_ID = "PC-STATED-CARDS-SHORT"

_TR10_CONVENTIONS = (
    Convention(STATED_CARDS_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "説明が決まった数のカード・ポケモンを選ばせるとき、選べるものがその数より少なければ、あるだけを選んで、そのあとの処理を行う。選べるものが 0 のトレーナーは使えない",
               content={"adoption": TR10_ADOPTION,
                        "applies_when": ("FC1 の停止コードを投げる箇所（トレーナー・ワザの要素）で、選べるカード・ポケモンの数が、説明の決まった数・コインの「おもて」の数・"
                                         "もどした枚数より少ないとき"),
                        "identification": ("停止コード UNRESOLVED_STATED_CARDS_SHORT の事例（数が公開の領域で決まる #public-counts、山札の中身で決まる #deck-contents）。"
                                           "効果の登録の型・要素の共通の処理で、カード ID では分けない"),
                        "on_apply": {"log": "あるだけを処理する前に規約を当てた記録（必要な数・選べる数・処理する数）",
                                     "choose": "選べるものが 1 つ以上なら、あるだけ（選べる数）をちょうど選ぶ。そのあとの処理（山札を切る・引く・手札にもどすなど）は説明のとおり行う",
                                     "trainer_none": ("選べるものが 0 で、それが使う前に公開の情報で分かるトレーナーは使えない（規約による不正な操作。カードは手札のまま。記録を"
                                                      "書かない）"),
                                     "attack_none": "ワザの効果で選べるものが 0 なら、その内容を処理しない（ワザのほかの内容は処理する）",
                                     "deck_none": "山札から選び出す効果で選べるカードが 0 なら、選ばずに、そのあとの山札を切る処理を行う",
                                     "secret": "山札の中身で決まる場面は、使う前に断らない（断ると中身が分かるため）。選べる数は、相手に見せるカードの数として公開になる"},
                        "record": ["player", "target_owner", "source", "required", "available", "processed"],
                        "unchanged": ["数が足りる使用", "「最大 N」を選ぶ効果の 0 の答え（GS1・UPZ1）", "山札の上からトラッシュする効果の不足（HC6。PC-DISCARD-DECK-SHORT）",
                                      "選べるカードごとの別の問い（［KEEP］・タケシの保護・レインボーエネルギーなど）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_STATED_CARDS_SHORT#public-counts", "UNRESOLVED_STATED_CARDS_SHORT#deck-contents"), references=TR10_REFERENCES),
)
TR10_MEMBERS = tuple((c.id, c.version) for c in _TR10_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR10_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR10_SET_ID, 1): ConventionSet(TR10_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS,
                                    description=("v0.257 の開発用の部分的な集合: CS-KYUURA-PLAY-TR9@1 の 28 規約と、決まった数に選べるものが足りないときの続行規約 1 件。"
                                                 "17 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

TR11_SET_ID = "CS-KYUURA-PLAY-TR11"
TR11_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1: 「最大 N」「好きなだけ」は、選べるものがあっても 0 を選べる。"
                 "範囲は族 PF-UP-TO-ZERO の全部。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR11_REFERENCES = ("docs/play-convention-tr11-v0.258.md", "docs/play-stop-decision-sheet-v0.254.md")

UP_TO_ZERO_CHOICE_ID = "PC-UP-TO-ZERO-CHOICE"
UP_TO_ZERO_CHOICE_SCENES = (
    "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE", "UNRESOLVED_DISCARD_ANY_NUMBER_ZERO", "UNRESOLVED_ATTACH_FROM_DISCARD_ZERO", "UNRESOLVED_DISCARD_UP_TO_ZERO",
    "UNRESOLVED_HEAL_UP_TO_ZERO", "UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE", "UNRESOLVED_POKEDEX_UP_TO_ZERO", "UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE",
    "UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE", "UNRESOLVED_TRAINER_UP_TO_ZERO_CHOICE",
)

_TR11_CONVENTIONS = (
    Convention(UP_TO_ZERO_CHOICE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "説明の「最大 N」「好きなだけ」（「のぞむなら」「てよい」がない）で、選べるものがあっても 0 を選べる。選んだ数（0）だけ処理して、そのあとの処理に進む",
               content={"adoption": TR11_ADOPTION,
                        "applies_when": "「最大 N」「好きなだけ」の決定に 0（0 枚・0 匹・0 個・0 個の組）を答えたとき（トレーナー・ワザの要素）",
                        "identification": ("停止コード（GS1・HC5・HC7・RKB1・HZ1・NG1・PD2・RT1・SR2・UPZ1 の 10 個）。効果の登録の型・要素の共通の処理で、カード ID では分けない。"
                                           "超エネルギー回収は、エネルギー回収の規約と同じく、手札からの通常の使用だけ"),
                        "on_apply": {"log": "0 の答えを受け付けたときに規約を当てた記録（決めたプレイヤー・選べたものの数）",
                                     "choose": "0 を選んだら、選ぶ内容は何も処理しない（トラッシュしない・つけない・もどさない・とりのぞかない・ダメージを与えない）",
                                     "after": "説明のそのあとの処理（山札を切る・コイン・次のプレイヤーの番・ワザのほかの内容）は行う。0 に数をかける内容（引く枚数など）は 0",
                                     "trainer_none": ("選べるものが 0 で、それが使う前に公開の情報で分かるトレーナー（夜の廃品回収・好きなだけトラッシュして引くカード・"
                                                      "ロケット団のワナ）は使えない（規約による不正な操作。カードは手札のまま。記録を書かない）")},
                        "record": ["player", "available"],
                        "unchanged": ["1 以上を選ぶ答え", "エネルギー回収（ER9。PC-ENERGY-RETRIEVAL-ZERO）・エナジーへんかん（H4。PC-RECOVER-ZERO-ENERGY）の採用済みの規約とその経路",
                                      "特殊能力の 0 枚（PW3）", "選べるものがないトレーナーの別の停止コード（UPZ2・SR1・ER10 など）", "選ぶと止めるほかの選択（別の問い）",
                                      "厳密側・既存の集合の停止"]},
               scenes=UP_TO_ZERO_CHOICE_SCENES, references=TR11_REFERENCES),
)
TR11_MEMBERS = tuple((c.id, c.version) for c in _TR11_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR11_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR11_SET_ID, 1): ConventionSet(TR11_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS,
                                    description=("v0.258 の開発用の部分的な集合: CS-KYUURA-PLAY-TR10@1 の 29 規約と、「最大 N」「好きなだけ」で 0 を選べる続行規約 1 件。"
                                                 "18 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.259（docs/play-convention-tr12-v0.259.md）: 特殊能力の説明の「最大 N 枚」「1 枚選び出し」などで、選ぶカードが 0 枚になる場面（PW3）の続行規約。利用者の決定
# （2026-12-16。決定用の一覧の G1 の D6: 場所で分ける）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（PW3 の停止コードは厳密側・既存の集合で active のまま）。
# 新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR12@1 だけに入れる。処理は PW3 を投げる箇所（``effects.power_zero_unusable``・``power_zero_accepted``・
# ``power_deck_search_problem``・``power_search_none`` と、場に出たときの特殊能力の ``entry_blocked``）

TR12_SET_ID = "CS-KYUURA-PLAY-TR12"
TR12_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1 の D6: 場所で分ける。選べるものがあるのに 0 枚を選ぶなら受け付ける。"
                 "山札など見えない場所に選べるカードがないなら、使えて、何も選ばずに終える（山札は切る）。公開の情報で対象がないなら使えない。明示的に選んだ新しいプレイ用の"
                 "集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR12_REFERENCES = ("docs/play-convention-tr12-v0.259.md", "docs/play-stop-decision-sheet-v0.254.md")

POWER_ZERO_CARDS_ID = "PC-POWER-ZERO-CARDS"

_TR12_CONVENTIONS = (
    Convention(POWER_ZERO_CARDS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "特殊能力で選ぶカードが 0 枚になるとき: 選べるものがあるのに 0 枚を選ぶなら受け付ける。山札に選べるカードがないなら、使えて、選ばずに山札を切って終える。"
               "公開の情報で選ぶもの・見るものがないなら使えない",
               content={"adoption": TR12_ADOPTION,
                        "applies_when": "PW3 の停止コードを投げる箇所（宣言して使う特殊能力・場に出たときに使える特殊能力）",
                        "identification": "停止コード UNRESOLVED_POWER_ZERO_CARDS。効果の登録の型の処理で、カード ID では分けない",
                        "on_apply": {"log": "0 枚の答えを受け付けたとき・山札に選べるカードがなかったときに規約を当てた記録（使ったプレイヤー・場のポケモンの番号。選べたものの数は公開の決定だけ）",
                                     "zero_chosen": ("「最大 N 枚」の決定で、選べるものがあるのに 0 枚を選んだら受け付ける。何も動かさずに使ったことにする（自分の番ごとの回数に数える）。"
                                                     "山札を見たなら山札を切る"),
                                     "deck_none": ("自分の山札から選び出す特殊能力は、山札が 1 枚以上なら、選べるカードがあると確かめられなくても使える（使う前に断らない）。"
                                                   "さがして選べるカードがなければ、選べるもののない決定に答えて、選ばずに山札を切って終える。コインを投げる特殊能力は、説明のとおり"
                                                   "コインのあとにさがす"),
                                     "public_none": ("選ぶもの・見るものがないことが公開の情報（場・トラッシュ・山札やサイドの枚数・ベンチの空き）で分かるときは使えない。宣言して使う"
                                                     "特殊能力は規約による不正な操作（回数に数えない。記録を書かない）、場に出たときに使える特殊能力は使う機会を出さない"),
                                     "own_hand_none": "自分の手札から選ぶ特殊能力（ばける）で選べるカードがないときも使えない（手札は使うプレイヤーが見ている。拒否は相手に見えない）"},
                        "record": ["player", "pokemon_id", "available"],
                        "unchanged": ["1 枚以上を選ぶ答え", "山札に選べるカードがあるときの「1 枚選び出し」（かならず 1 枚選ぶ）", "トレーナー・ワザの 0 の答え（PC-UP-TO-ZERO-CHOICE）",
                                      "特殊能力のほかの停止コード（VN1・OB1・HC10・RB1・GG1 など）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_POWER_ZERO_CARDS",), references=TR12_REFERENCES),
)
TR12_MEMBERS = tuple((c.id, c.version) for c in _TR12_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR12_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR12_SET_ID, 1): ConventionSet(TR12_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS,
                                    description=("v0.259 の開発用の部分的な集合: CS-KYUURA-PLAY-TR11@1 の 30 規約と、特殊能力で選ぶカードが 0 枚になるときの続行規約 1 件。"
                                                 "19 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.260（docs/play-convention-tr13-v0.260.md）: ［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンを、トレーナーの対象にする場面（LB1）の続行規約。
# 利用者の決定（2026-12-16。決定用の一覧の D1: 選べて使える。そのポケモンへの効果だけが起こらない）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（LB1 の停止コードは
# 厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR13@1 だけに入れる。処理は ``engine._trainer_step``・``engine._resume_trainer``・
# ``decisions.push_trainer_decision``（照会は ``effects.legend_body_no_effect_lookup``）

TR13_SET_ID = "CS-KYUURA-PLAY-TR13"
TR13_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D1 の案 A: 対象に選べて、トレーナーは使ったことになる。そのポケモンへの効果だけが"
                 "起こらない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR13_REFERENCES = ("docs/play-convention-tr13-v0.260.md", "docs/play-stop-decision-sheet-v0.254.md")

LEGEND_BODY_TRAINER_TARGET_ID = "PC-LEGEND-BODY-TRAINER-TARGET"

_TR13_CONVENTIONS = (
    Convention(LEGEND_BODY_TRAINER_TARGET_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンを対象にするトレーナーは、選べて使える。トレーナーは使ったことになり、そのポケモンへの"
               "効果だけが起こらない",
               content={"adoption": TR13_ADOPTION,
                        "applies_when": ("LB1 の停止コードで止める箇所のうち、効果の登録が、対象のポケモン 1 匹（入れ替えは対戦ポケモンと控えの 1 組）への 1 つの効果だけの型"
                                         "（同じ処理の段にコイン・使うための条件の支払い・ほかのポケモンへの効果がない）のトレーナー"),
                        "identification": "停止コード UNRESOLVED_LEGEND_BODY_TRAINER_TARGET と、効果の登録の型の印（legend_body_no_effect）。カード ID では分けない",
                        "on_apply": {"log": "効果を与えなかったときに規約を当てた記録（使ったプレイヤー・効果を受けないポケモンの場の番号・トレーナーのカード）と、効果を受けなかった記録",
                                     "chosen": "決定で、効果を受けないポケモンを選べる。選んだら、そのポケモンへの効果を与えずに使い終える",
                                     "affected": ("処理の段が効果を受けないポケモンを変えるなら（入れ替える・つける・特殊状態を回復する）、その段を行わずに使い終える。"
                                                  "入れ替えは対戦ポケモンと控えの両方に起こらない"),
                                     "card": "トレーナーは使ったことになり、持ち主のトラッシュに置く。つけて使うトレーナーも、つけずにトラッシュする"},
                        "record": ["player", "pokemon_id", "card"],
                        "unchanged": ["効果を受けないポケモンを対象にしないときの処理", "印のないトレーナー（コイン・支払い・複数のポケモンへの効果がある型）の LB1 の停止",
                                      "一部だけが止まるトレーナー（全員の回復・お互いの入れ替えなど。v0.117 から効果を受けないポケモンを除いて続ける）",
                                      "まきちらせ!ベトベトガスとの組み合わせ（LB2）", "使うための条件の確かめ（控えがいない・回復するダメージがないなど）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_LEGEND_BODY_TRAINER_TARGET",), references=TR13_REFERENCES),
)
TR13_MEMBERS = tuple((c.id, c.version) for c in _TR13_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR13_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR13_SET_ID, 1): ConventionSet(TR13_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS,
                                    description=("v0.260 の開発用の部分的な集合: CS-KYUURA-PLAY-TR12@1 の 31 規約と、［でんせつのからだ］のポケモンを対象にするトレーナーの続行規約 1 件。"
                                                 "20 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.261（docs/play-convention-tr14-v0.261.md）: ワザの効果でバトル場のポケモンを山札・手札にもどし、同じワザで HP 以上になったポケモンがいる場面（RD9）の続行規約。
# 利用者の決定（2026-12-16。決定用の一覧の D2: きぜつの処理を先に行い、対戦が続くなら次の番のプレイヤーから空いたバトル場に出す）で、公式の裁定・エラッタ・kyuura の研究上の解決
# ではない（RD9 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR14@1 だけに入れる。処理は
# ``resolution.programs.leave_knockout_lookup``・``leave_knockout_record``（もどす要素）と、ワザのあとの既存の処理（``resolution.flow``）

TR14_SET_ID = "CS-KYUURA-PLAY-TR14"
TR14_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D2 の案 A: きぜつの処理（サイドを取る・勝ち負けの判定）を先に行う。対戦が続くなら、"
                 "次の番のプレイヤーから、空いたバトル場にポケモンを出す。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の"
                 "研究上の解決ではない")
TR14_REFERENCES = ("docs/play-convention-tr14-v0.261.md", "docs/play-stop-decision-sheet-v0.254.md")

LEAVE_KNOCKOUT_ORDER_ID = "PC-LEAVE-KNOCKOUT-ORDER"

_TR14_CONVENTIONS = (
    Convention(LEAVE_KNOCKOUT_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果でバトル場のポケモンを山札・手札にもどし、同じワザで HP 以上になったポケモンがいるとき、きぜつの処理（サイド・勝ち負け）を先に行い、対戦が続くなら、"
               "次の番のプレイヤーから空いたバトル場にポケモンを出す",
               content={"adoption": TR14_ADOPTION,
                        "applies_when": ("RD9 の停止コードで止める箇所のうち、ワザの効果が、ワザを使ったポケモンか相手の対戦ポケモン（バトル場のポケモン）を山札・手札にもどす要素。"
                                         "ワザの途中でかわりの対戦ポケモンを出す要素のあるワザと、控えポケモンを山札にもどす要素は入らない"),
                        "identification": "停止コード UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT と、ワザの要素の型。カード ID では分けない",
                        "on_apply": {"log": "もどす直前に規約を当てた記録（ワザを使ったプレイヤー・ワザ・もどすポケモンの持ち主と場の番号・同じワザで HP 以上のポケモンの場の番号）",
                                     "effect": "ワザの効果は説明のとおりに処理する（もどす。山札にもどすなら山札を切る）",
                                     "knockout": "ワザのあとのきぜつの判定・きぜつの処理・サイド・勝ち負けの判定（p.311 の表）を、空いたバトル場に出す前に行う",
                                     "promote": "対戦が続くなら、バトル場が空いたプレイヤーが、次の番のプレイヤーから順に、控えからバトル場に出す"},
                        "record": ["player", "source", "target_owner", "pokemon_id", "pokemon_ids"],
                        "unchanged": ["同じワザで HP 以上になったポケモンがいないときの処理", "もどすかを決めるコイン・受けるかの判定・「バトル場をはなれられない」効果",
                                      "ダメージを与えなかったときの停止（Z23）", "きぜつの判定ではたらく効果どうしの停止", "ワザの途中でかわりの対戦ポケモンを出すワザ・控えポケモンを"
                                      "山札にもどすワザの RD9 の停止", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT",), references=TR14_REFERENCES),
)
TR14_MEMBERS = tuple((c.id, c.version) for c in _TR14_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR14_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR14_SET_ID, 1): ConventionSet(TR14_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS,
                                    description=("v0.261 の開発用の部分的な集合: CS-KYUURA-PLAY-TR13@1 の 32 規約と、ワザの効果でバトル場のポケモンをもどすときのきぜつの順番の続行規約 1 件。"
                                                 "21 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.262（docs/play-convention-tr15-v0.262.md）: 必要なエネルギーに無色がまざるワザの「多い「水」エネルギー」の数え方（HC4）の続行規約。利用者の決定（2026-12-16。決定用の一覧の
# D4: 無色のぶんを「水」以外から先に払ったものとして、残った「水」を数える）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（HC4 の停止コードは厳密側・既存の集合で
# active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR15@1 だけに入れる。処理は ``resolution.programs.ExtraEnergyMixed.value``

TR15_SET_ID = "CS-KYUURA-PLAY-TR15"
TR15_ADOPTION = ("利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D4 の案 A: 無色のぶんを「水」以外のエネルギーから先に払ったものとして、残った"
                 "「水」エネルギーを数える。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR15_REFERENCES = ("docs/play-convention-tr15-v0.262.md", "docs/play-stop-decision-sheet-v0.254.md")

EXTRA_ENERGY_COLORLESS_ID = "PC-EXTRA-ENERGY-COLORLESS"

_TR15_CONVENTIONS = (
    Convention(EXTRA_ENERGY_COLORLESS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "必要なエネルギーに無色がまざるワザの「ワザに必要なエネルギーよりも多くついている」その色のエネルギーの数は、無色のぶんをほかの色のエネルギーから先に払ったものとして、"
               "残ったその色のエネルギーを数える",
               content={"adoption": TR15_ADOPTION,
                        "applies_when": "HC4 の停止コードで止める箇所（多いエネルギーの数が、無色のぶんの払い方の読み方で変わるとき）",
                        "identification": "停止コード UNRESOLVED_EXTRA_ENERGY_COLORLESS。カード ID では分けない",
                        "on_apply": {"log": "ダメージの計算のときに規約を当てた記録（ワザを使ったプレイヤー・ワザ・ワザを使ったポケモンの場の番号・数えた多いエネルギーの数）",
                                     "count": ("その色のエネルギーの数から、ワザに必要なその色の記号の数と、無色のぶんのうちほかのエネルギーで払えない数を引く。0 より小さければ 0、"
                                               "説明の上限より大きければ上限")},
                        "record": ["player", "source", "pokemon_id", "amount"],
                        "unchanged": ["読み方で数が変わらないときの処理", "ワザを使えるかの確かめ（エネルギーが足りるか）", "レインボーエネルギー・変身中のエネルギーの問い（RB1・TE1）",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_EXTRA_ENERGY_COLORLESS",), references=TR15_REFERENCES),
)
TR15_MEMBERS = tuple((c.id, c.version) for c in _TR15_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR15_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR15_SET_ID, 1): ConventionSet(TR15_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS,
                                    description=("v0.262 の開発用の部分的な集合: CS-KYUURA-PLAY-TR14@1 の 33 規約と、無色がまざるワザの多いエネルギーの数え方の続行規約 1 件。"
                                                 "22 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.263（docs/play-convention-tr16-v0.263.md）: こんらんしたワザで自分が受ける 20 ダメージを「ワザによるダメージ」として扱う（A11）続行規約。利用者の決定（2026-12-17。決定用の
# 一覧の D3 の案 A: プラスパワー・ディフェンダーを当てはめる。同じ問いで止めていたほかの効果にも広げる）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（A11 の停止コードは
# 厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR16@1 だけに入れる。処理は ``procedures.confusion_damage_ruling``

TR16_SET_ID = "CS-KYUURA-PLAY-TR16"
TR16_ADOPTION = ("利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D3 の案 A: こんらんの 20 ダメージにプラスパワー・ディフェンダーを当てはめる。"
                 "同じ日に、同じ問いで止めていたほかの効果にも広げると決めた。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・"
                 "kyuura の研究上の解決ではない")
TR16_REFERENCES = ("docs/play-convention-tr16-v0.263.md", "docs/play-stop-decision-sheet-v0.254.md")

CONFUSION_DAMAGE_AS_ATTACK_ID = "PC-CONFUSION-DAMAGE-AS-ATTACK"

_TR16_CONVENTIONS = (
    Convention(CONFUSION_DAMAGE_AS_ATTACK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "こんらんしたワザでワザを使ったポケモン自身が受ける 20 ダメージは「ワザによるダメージ」（そのポケモンが自分に与えるワザのダメージ）として、ダメージを変える効果を"
               "当てはめて計算する",
               content={"adoption": TR16_ADOPTION,
                        "applies_when": "A11 の停止コードで止める箇所（こんらんの 20 ダメージが「ワザによるダメージ」かで結果が変わりうる効果があるとき）",
                        "identification": "停止コード UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS。カード ID では分けない",
                        "on_apply": {"log": "こんらんのダメージの記録のあとに規約を当てた記録（ワザを使ったプレイヤー・ワザ・ワザを使ったポケモンの場の番号・与えたダメージ）",
                                     "calculation": ("基本の 20 から、ワザのダメージの計算の順番（p.321）で、ついているトレーナー・特殊エネルギー、受けている「使うワザによるダメージを"
                                                     "減らす」効果・「ワザによるダメージを受けるとき増やす」効果、場の常にはたらく特殊能力、スタジアム、のろいマーカーの「×4」を"
                                                     "当てはめる。弱点・抵抗力は今までと同じ（自分のタイプと自分の弱点・抵抗力）"),
                                     "knockout_survival": "「ワザによるダメージで残りHPがなくなっても「きぜつ」しない」効果を持つポケモンは、このダメージでも「きぜつ」しない"},
                        "record": ["player", "source", "pokemon_id", "amount"],
                        "unchanged": ["A11 で止めていなかった場面の 20 ダメージ", "ワザの名前で決まる効果（こんらんの 20 は、もとのワザの内容に関わらない）",
                                      "計算の順番・使うかの決定が要る場面（今までどおり止める）", "色の読み方で結果が変わる場面の問い", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",), references=TR16_REFERENCES),
)
TR16_MEMBERS = tuple((c.id, c.version) for c in _TR16_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR16_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR16_SET_ID, 1): ConventionSet(TR16_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS,
                                    description=("v0.263 の開発用の部分的な集合: CS-KYUURA-PLAY-TR15@1 の 34 規約と、こんらんの 20 ダメージをワザによるダメージとして扱う続行規約 1 件。"
                                                 "23 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.264（docs/play-convention-tr17-v0.264.md）: ポリゴンの「ハイパーテクスチャー」で、色マーカーののっていないポケモンを選んだとき（HX1）の続行規約。利用者の決定（2026-12-17。
# 決定用の一覧の D7 の案 A: 何もしない）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（HX1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の
# 部分的な集合 CS-KYUURA-PLAY-TR17@1 だけに入れる。処理は ``resolution.programs.RemoveChosenMarker``

TR17_SET_ID = "CS-KYUURA-PLAY-TR17"
TR17_ADOPTION = ("利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D7 の案 A: 色マーカーがのっていなければ何もしない。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR17_REFERENCES = ("docs/play-convention-tr17-v0.264.md", "docs/play-stop-decision-sheet-v0.254.md")

HYPER_TEXTURE_UNMARKED_ID = "PC-HYPER-TEXTURE-UNMARKED"

_TR17_CONVENTIONS = (
    Convention(HYPER_TEXTURE_UNMARKED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「そのポケモンに「色マーカー」がのっているなら、それをとりのぞき、好きな色を選んでから、色マーカーを1つのせる」ワザで、色マーカーののっていないポケモンを"
               "選んだときは、何もしない（色を選ばず、色マーカーをのせない）",
               content={"adoption": TR17_ADOPTION,
                        "applies_when": "HX1 の停止コードで止める箇所（選んだポケモンに色マーカーがのっていないとき。選べるどのポケモンにものっていないときをふくむ）",
                        "identification": "停止コード UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・選んだポケモンの持ち主と場の番号）",
                                     "choice": "色マーカーののっていないポケモンも、止めずに選べる（ポケモンを選ぶ決定は今までどおり出す）",
                                     "effect": ("選んだポケモンに色マーカーがのっていなければ、取りのぞかず、色を選ぶ決定を出さず、色マーカーをのせない。そのポケモンの"
                                                "「ワザをうけない」状態・「とうめい」も評価しない（受ける効果がない）")},
                        "record": ["player", "source", "target_owner", "pokemon_id"],
                        "unchanged": ["色マーカーののっているポケモンを選んだときの処理", "ワザを使うための条件・エネルギー", "ほかのマーカー・カウンターの効果",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET",), references=TR17_REFERENCES),
)
TR17_MEMBERS = tuple((c.id, c.version) for c in _TR17_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR17_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR17_SET_ID, 1): ConventionSet(TR17_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS,
                                    description=("v0.264 の開発用の部分的な集合: CS-KYUURA-PLAY-TR16@1 の 35 規約と、色マーカーののっていないポケモンを選んだ"
                                                 "「ハイパーテクスチャー」の続行規約 1 件。24 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.265（docs/play-convention-tr18-v0.265.md）: ルージュラの「ヨガのポーズ」の「相手のポケモンにのっているダメージカウンター」（CD4）の続行規約。利用者の決定（2026-12-17。
# 決定用の一覧の D10 の案 A: 相手の対戦ポケモンのダメージカウンターだけを数える）で、公式の裁定・エラッタ・kyuura の研究上の解決ではない（CD4 の停止コードは厳密側・既存の
# 集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR18@1 だけに入れる。処理は ``resolution.programs.PlusDefenderCounters``

TR18_SET_ID = "CS-KYUURA-PLAY-TR18"
TR18_ADOPTION = ("利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D10 の案 A: 相手の対戦ポケモンのダメージカウンターだけを数える。明示的に"
                 "選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR18_REFERENCES = ("docs/play-convention-tr18-v0.265.md", "docs/play-stop-decision-sheet-v0.254.md")

OPPONENT_POKEMON_COUNTERS_ACTIVE_ID = "PC-OPPONENT-POKEMON-COUNTERS-ACTIVE"

_TR18_CONVENTIONS = (
    Convention(OPPONENT_POKEMON_COUNTERS_ACTIVE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「相手のポケモンにのっているダメージカウンター×N のダメージを追加する」ワザの追加ダメージは、相手の対戦ポケモンにのっているダメージカウンターだけで数える"
               "（相手の控えポケモンにのっているダメージカウンターは数えない）",
               content={"adoption": TR18_ADOPTION,
                        "applies_when": "CD4 の停止コードで止める箇所（相手の控えポケモンにダメージカウンターがのっていて、読み方で基本となるダメージが変わるとき）",
                        "identification": "停止コード UNRESOLVED_OPPONENT_POKEMON_COUNTERS。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・相手の対戦ポケモンの場の番号・数えたダメージカウンターの数）",
                                     "value": ("基本となるダメージは、ダメージの目安の数字 + 相手の対戦ポケモンにのっているダメージカウンターの数 × N（相手の控えポケモンに"
                                               "ダメージカウンターがのっていないときと同じ式）")},
                        "record": ["player", "source", "pokemon_id", "amount"],
                        "unchanged": ["相手の控えポケモンにダメージカウンターがのっていないときの計算", "弱点・抵抗力などダメージの計算のほかの段階",
                                      "ワザを使うための条件・エネルギー", "「相手にのっている」と書くワザ（CD4 に当たらない）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_OPPONENT_POKEMON_COUNTERS",), references=TR18_REFERENCES),
)
TR18_MEMBERS = tuple((c.id, c.version) for c in _TR18_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR18_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR18_SET_ID, 1): ConventionSet(TR18_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS
                                    + TR18_MEMBERS,
                                    description=("v0.265 の開発用の部分的な集合: CS-KYUURA-PLAY-TR17@1 の 36 規約と、「相手のポケモンにのっているダメージカウンター」を"
                                                 "相手の対戦ポケモンだけで数える続行規約 1 件。25 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.266（docs/play-convention-tr19-v0.266.md）: ピジョンの「オウムがえし」で出すワザに必要なエネルギー（MM2）の続行規約。利用者の決定（2026-12-17。決定用の一覧の D13 の
# 案 A: 写すワザのエネルギー・条件は求めない）のうち、エネルギーの部分。公式の裁定・エラッタ・kyuura の研究上の解決ではない（MM2 の停止コードは厳密側・既存の集合で active の
# まま）。説明が書く条件をみたさないときは、みたさない条件のあとの処理が決まっていないので、この規約に入れず、今までどおり止める。新しい開発用の部分的な集合
# CS-KYUURA-PLAY-TR19@1 だけに入れる。処理は ``resolution.programs.RepeatReceivedAttack``

TR19_SET_ID = "CS-KYUURA-PLAY-TR19"
TR19_ADOPTION = ("利用者の決定（2026-12-17。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D13 の案 A: 写すワザのエネルギー・条件は求めない。この規約はそのうち"
                 "エネルギーの部分。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR19_REFERENCES = ("docs/play-convention-tr19-v0.266.md", "docs/play-stop-decision-sheet-v0.254.md")

MIRROR_MOVE_ENERGY_NOT_REQUIRED_ID = "PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED"

_TR19_CONVENTIONS = (
    Convention(MIRROR_MOVE_ENERGY_NOT_REQUIRED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「前の相手の番で受けた「ワザ」と同じ「ワザ」をだす」ワザは、出すワザに必要なエネルギーがこのカードについていなくても、出せる"
               "（必要なのは、宣言したワザそのものに必要なエネルギーだけ）",
               content={"adoption": TR19_ADOPTION,
                        "applies_when": ("MM2 の停止コードで止める箇所のうち、出すワザに必要なエネルギーを、このカードについているエネルギーで払えないとき。出すワザの説明が書く"
                                         "条件をみたさないときには当てない（今までどおり止める）"),
                        "identification": "停止コード UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ・ワザを使ったポケモンの場の番号）",
                                     "effect": "止めずに、受けたワザの要素の並びに切りかえて処理する（払えるときと同じ処理。エネルギーはトラッシュしない）"},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["出すワザに必要なエネルギーを払えるときの処理", "出すワザの説明が書く条件をみたさないときの停止（MM2）", "受けたワザが決まらないときの停止（MM1）",
                                      "出すワザがエンジンの未対応のときの停止", "宣言したワザそのものに必要なエネルギー", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS",), references=TR19_REFERENCES),
)
TR19_MEMBERS = tuple((c.id, c.version) for c in _TR19_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR19_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR19_SET_ID, 1): ConventionSet(TR19_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS
                                    + TR18_MEMBERS + TR19_MEMBERS,
                                    description=("v0.266 の開発用の部分的な集合: CS-KYUURA-PLAY-TR18@1 の 37 規約と、「オウムがえし」で出すワザに必要なエネルギーを"
                                                 "求めない続行規約 1 件。26 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.267（docs/play-convention-tr20-v0.267.md）: 説明が弱点・抵抗力について書いていない控えへのダメージ（JS1）の続行規約。利用者の決定（2026-12-18。決定用の一覧
# docs/play-stop-decision-sheet-v0.266.md の E1 の案 A: 弱点・抵抗力を計算しない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない（JS1 の停止コードは厳密側・
# 既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR20@1 だけに入れる。処理は ``resolution.programs`` の ``BenchDamage``・
# ``ChosenBenchDamage``・``TargetDamage``（``bench_wr_unstated_applied``）

TR20_SET_ID = "CS-KYUURA-PLAY-TR20"
TR20_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E1 の案 A: 説明に「「弱点・抵抗力」に関係なく」のない控えへのダメージに、"
                 "弱点・抵抗力を計算しない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR20_REFERENCES = ("docs/play-convention-tr20-v0.267.md", "docs/play-stop-decision-sheet-v0.266.md")

BENCH_DAMAGE_WR_NOT_APPLIED_ID = "PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED"

_TR20_CONVENTIONS = (
    Convention(BENCH_DAMAGE_WR_NOT_APPLIED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "説明が弱点・抵抗力について書いていないワザの控えポケモンへのダメージには、弱点・抵抗力を計算しない（「「弱点・抵抗力」に関係なく」と書くワザと同じ計算）",
               content={"adoption": TR20_ADOPTION,
                        "applies_when": ("JS1 の停止コードで止める箇所（説明が弱点・抵抗力について書いていない控えへのダメージで、受ける控えのポケモンについて、計算するか"
                                         "どうかで最終ダメージが変わるとき）。控えの全員が受ける要素・選んだ控えが受ける要素のどちらも"),
                        "identification": "停止コード UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・計算するかどうかで受けるダメージが変わる控えのポケモンの場の番号）",
                                     "effect": "止めずに、弱点・抵抗力を計算しないでダメージを与える。選ぶ要素では、どの控えも選べる（選ぶと止める控えをなくす）"},
                        "record": ["player", "source", "pokemon_ids"],
                        "unchanged": ["計算するかどうかで最終ダメージが変わらないときの処理（今までも「関係なく」と同じ計算）", "バトル場のポケモンへのダメージの弱点・抵抗力",
                                      "説明が弱点・抵抗力について書いているワザ", "ダメージのほかの読み方の停止（色の読み方・同じ力が 2 匹以上・除く範囲など）",
                                      "ワザでないダメージ（特殊能力・トレーナー）の弱点・抵抗力の停止", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE",), references=TR20_REFERENCES),
)
TR20_MEMBERS = tuple((c.id, c.version) for c in _TR20_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR20_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR20_SET_ID, 1): ConventionSet(TR20_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS
                                    + TR18_MEMBERS + TR19_MEMBERS + TR20_MEMBERS,
                                    description=("v0.267 の開発用の部分的な集合: CS-KYUURA-PLAY-TR19@1 の 38 規約と、説明が弱点・抵抗力について書いていない控えへの"
                                                 "ダメージに弱点・抵抗力を計算しない続行規約 1 件。27 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.268（docs/play-convention-tr21-v0.268.md）: 効果を受けない相手の対戦ポケモンへの、効果だけを決めるこの要素のコイン（HC3）の続行規約。利用者の決定（2026-12-18。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （HC3 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR21@1 だけに入れる。処理は ``resolution.programs`` の
# ``prevented_effect_coin``（この要素のコインの前の確かめ）

TR21_SET_ID = "CS-KYUURA-PLAY-TR21"
TR21_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になる効果だけを決めるコインは、説明どおり投げ、"
                 "結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR21_REFERENCES = ("docs/play-convention-tr21-v0.268.md", "docs/play-stop-decision-sheet-v0.266.md")

PREVENTED_EFFECT_ELEMENT_COIN_ID = "PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED"

_TR21_CONVENTIONS = (
    Convention(PREVENTED_EFFECT_ELEMENT_COIN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果を受けない相手の対戦ポケモンへの効果だけを決める、その要素のコインは、説明どおり投げる。結果は使わない（効果は無効のまま）",
               content={"adoption": TR21_ADOPTION,
                        "applies_when": ("相手の対戦ポケモンへの効果（特殊状態・入れ替え・ワザやにげるの禁止・ダメージカウンターをのせる効果など）だけを決める、その要素の"
                                         "コイン 1 枚の前で、相手の対戦ポケモンが、ワザの効果の要素を無効にする状態のとき（HC3 の停止コードで止める箇所のうち、この要素の"
                                         "コインの前の確かめ）"),
                        "identification": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、この要素のコインの前の確かめ。カード ID では分けない",
                        "not_applied_paths": ["ワザ全体のコインが、相手の対戦ポケモンへのダメージと効果を決める箇所（ワザ全体のコインの前の確かめ）",
                                              "2 匹以上のポケモンへの効果を決めるコイン・エネルギーカードやトレーナーのトラッシュを決めるコイン・コインを投げるプレイヤーが決まらない箇所",
                                              "UNRESOLVED_PREVENTED_COIN_DAMAGE・UNRESOLVED_EVADED_EFFECT_COIN・UNRESOLVED_DISCARD_PROTECTED_COIN・UNRESOLVED_KEEP_VOIDED_DISCARD_COIN"],
                        "on_apply": {"coin": "ワザを使ったプレイヤーが、説明どおり 1 枚（公開のコインのログ。source attack）",
                                     "result": "使わない（「おもて」でも、効果を無効にする状態が効果を無効にする。場は変わらない）",
                                     "log": "規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・受ける側のプレイヤー・相手の対戦ポケモンの場の番号）のあとにコイン"},
                        "record": ["player", "source", "target_owner", "pokemon_id"],
                        "unchanged": ["効果を無効にする状態でない相手への処理", "今までも止めずに投げていた経路（バリアー・［ひかりのはどう］の経路）",
                                      "「とうめい」で受けないと決まったあとのコイン（T19b）", "ダメージの量だけを決めるコイン（v0.4b）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_PREVENTED_EFFECT_COIN",), references=TR21_REFERENCES),
)
TR21_MEMBERS = tuple((c.id, c.version) for c in _TR21_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR21_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR21_SET_ID, 1): ConventionSet(TR21_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS
                                    + TR18_MEMBERS + TR19_MEMBERS + TR20_MEMBERS + TR21_MEMBERS,
                                    description=("v0.268 の開発用の部分的な集合: CS-KYUURA-PLAY-TR20@1 の 39 規約と、効果を受けない相手の対戦ポケモンへの効果だけを決める"
                                                 "この要素のコインを説明どおり投げる続行規約 1 件。28 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.269（docs/play-convention-tr22-v0.269.md）: ダメージを受けないポケモンへの、ダメージの量だけを決めるコイン（v0.4b）の続行規約。利用者の決定（2026-12-18。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （v0.4b の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR22@1 だけに入れる。処理は ``resolution.programs`` の
# ``prevented_coin_damage_stop``（ワザ全体のコインなどの前の確かめ ``void_coin_question`` と、ダメージの要素のコインの前の確かめ ``Damage.run``）

TR22_SET_ID = "CS-KYUURA-PLAY-TR22"
TR22_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になるダメージの量だけを決めるコインは、説明どおり投げ、"
                 "結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR22_REFERENCES = ("docs/play-convention-tr22-v0.269.md", "docs/play-stop-decision-sheet-v0.266.md")

PREVENTED_COIN_DAMAGE_FLIPPED_ID = "PC-PREVENTED-COIN-DAMAGE-FLIPPED"

_TR22_CONVENTIONS = (
    Convention(PREVENTED_COIN_DAMAGE_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ダメージを受けないポケモンへのダメージの量だけを決めるコインは、説明どおり投げる。結果は使わない（ダメージは無効のまま）",
               content={"adoption": TR22_ADOPTION,
                        "applies_when": ("ワザのダメージの量だけを決めるコインの前で、そのダメージを受けるポケモンが、どれもダメージの要素を無効にする状態のとき"
                                         "（v0.4b の停止コードで止める箇所のうち、ワザ全体のコイン・ワザの失敗のコイン・選ぶ個体へのダメージのコインの前の確かめと、"
                                         "ダメージの要素のコインの前の確かめ）"),
                        "identification": "停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE の、上の 2 つの確かめ。カード ID では分けない",
                        "not_applied_paths": ["控えポケモンを選ぶダメージ・控えへ続けて投げるコイン・配るダメージ・場のポケモンへのダメージ・控えもふくめて選ぶ個体へのダメージなど、ほかの要素が持つコインの前の確かめ",
                                              "ワザといっしょに使う特殊能力のコイン",
                                              "UNRESOLVED_PREVENTED_EFFECT_COIN・UNRESOLVED_EVADED_EFFECT_COIN・UNRESOLVED_DISCARD_PROTECTED_COIN・UNRESOLVED_KEEP_VOIDED_DISCARD_COIN"],
                        "on_apply": {"coin": "説明どおりのプレイヤーが、説明どおりの枚数（公開のコインのログ。source attack）",
                                     "result": "使わない（ダメージを無効にする状態が、コインで決まったダメージを無効にする。場は変わらない）",
                                     "log": "規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・ダメージを受けないポケモンの場の番号）のあとにコイン"},
                        "record": ["player", "source", "pokemon_ids"],
                        "unchanged": ["ダメージを無効にする状態でないポケモンへの処理", "今までも止めずに投げていた経路（v0.201・v0.202・v0.205 などの経路）",
                                      "「とうめい」で受けないと決まったあとのコイン（T19b）", "効果を決めるコイン（HC3）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_PREVENTED_COIN_DAMAGE",), references=TR22_REFERENCES),
)
TR22_MEMBERS = tuple((c.id, c.version) for c in _TR22_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR22_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR22_SET_ID, 1): ConventionSet(TR22_SET_ID, 1, USAGE_DEVELOPMENT,
                                    _CURRENT_MEMBERS + S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS
                                    + TR10_MEMBERS + TR11_MEMBERS + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS
                                    + TR18_MEMBERS + TR19_MEMBERS + TR20_MEMBERS + TR21_MEMBERS + TR22_MEMBERS,
                                    description=("v0.269 の開発用の部分的な集合: CS-KYUURA-PLAY-TR21@1 の 40 規約と、ダメージを受けないポケモンへのダメージの量だけを決める"
                                                 "コインを説明どおり投げる続行規約 1 件。29 規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.270（docs/play-convention-tr23-v0.270.md）: 「とうめい」で受けないと決まったあとの、効果を決めるコイン（T19b）の続行規約。利用者の決定（2026-12-18。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: コインは説明どおり投げ、結果は使わない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （T19b の停止コードは厳密側・既存の集合で active のまま）。1 つの場面に 2 つの規約は置けない（``validate``）ので、新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR23@1 では、
# v0.197 の規約 PC-T19B-NULLIFIED-STATUS-COIN@1（特殊状態の要素のコインの経路）を、その経路と新しい 2 つの経路を持つこの規約に入れかえる（v0.197 の経路の処理と記録の項目は
# 同じ）。新しい経路は、内容の paths に書いた経路だけ（``continuation_for_path``）。処理は ``resolution.programs`` の ``evaded_effect_coin_stop``

TR23_SET_ID = "CS-KYUURA-PLAY-TR23"
TR23_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になる効果を決めるコインは、説明どおり投げ、"
                 "結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。特殊状態の要素のコインの経路は、2026-11-22 の利用者の採用（v0.197）と同じ。"
                 "プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR23_REFERENCES = ("docs/play-convention-tr23-v0.270.md", "docs/play-stop-decision-sheet-v0.266.md", "docs/play-convention-tr7-v0.197.md")

EVADED_EFFECT_COIN_FLIPPED_ID = "PC-EVADED-EFFECT-COIN-FLIPPED"

_TR23_CONVENTIONS = (
    Convention(EVADED_EFFECT_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、効果を決めるコインは、説明どおり投げる。結果は使わない（効果は無効のまま）",
               content={"adoption": TR23_ADOPTION,
                        "applies_when": ("相手の対戦ポケモンが、そのワザのダメージの要素で「とうめい」の「おもて」になり、そのワザのダメージと効果を受けないと決まっていて、"
                                         "次の 3 つの経路のどれかのコインの前のとき"),
                        "status_element_coin": ("PC-T19B-NULLIFIED-STATUS-COIN@1 と同じ経路・同じ処理（特殊状態の要素 Status のこの要素のコイン。効果の登録の型が ConfuseOnHeads・"
                                                "PoisonOnHeads・ParalyzeOnHeads の元のワザ）"),
                        "paths": ["retreat_lock_element_coin", "whole_attack_status_coin"],
                        "path_meanings": {"retreat_lock_element_coin": "次の相手の番の「にげる」の禁止だけを決める、その要素のコイン 1 枚",
                                          "whole_attack_status_coin": "相手の対戦ポケモンを特殊状態にする要素 1 つだけを決める、ワザ全体のコイン（枚数は説明どおり）"},
                        "identification": "停止コード UNRESOLVED_EVADED_EFFECT_COIN の、上の経路の確かめ。カード ID では分けない",
                        "not_applied_paths": ["入れ替え・ワザやエネルギーをつける禁止・エネルギーやトレーナーのトラッシュ・ダメージの量などを決めるコイン",
                                              "ワザ全体のコインが、特殊状態の要素 1 つのほかの要素も決める箇所",
                                              "UNRESOLVED_PREVENTED_COIN_DAMAGE・UNRESOLVED_PREVENTED_EFFECT_COIN・UNRESOLVED_DISCARD_PROTECTED_COIN・UNRESOLVED_KEEP_VOIDED_DISCARD_COIN"],
                        "on_apply": {"coin": "ワザを使ったプレイヤーが、説明どおりの枚数（公開のコインのログ。source attack）",
                                     "result": "使わない（受けないと決まっているので、効果を与える面でも、受けるかの評価が効果を無効にする。場は変わらない）",
                                     "log": "規約を当てた記録（ワザを使ったプレイヤー・受ける側のプレイヤー・相手の対戦ポケモンの場の番号・無効になる効果の要素）のあとにコイン"},
                        "record": ["player", "target_owner", "pokemon_id", "element"],
                        "unchanged": ["「とうめい」の「うら」（受ける）", "「とうめい」がはたらかないとき", "厳密側・既存の集合の停止"]},
               conflicts=((T19B_NULLIFIED_STATUS_COIN_ID, 1),),
               scenes=("UNRESOLVED_EVADED_EFFECT_COIN",), references=TR23_REFERENCES),
)
TR23_MEMBERS = tuple((c.id, c.version) for c in _TR23_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR23_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR23_SET_ID, 1): ConventionSet(TR23_SET_ID, 1, USAGE_DEVELOPMENT,
                                    tuple(member for member in SETS[(TR22_SET_ID, 1)].members if member != (T19B_NULLIFIED_STATUS_COIN_ID, 1)) + TR23_MEMBERS,
                                    description=("v0.270 の開発用の部分的な集合: CS-KYUURA-PLAY-TR22@1 の 41 規約のうち、PC-T19B-NULLIFIED-STATUS-COIN@1 を、その経路と新しい 2 つの"
                                                 "経路を持つ PC-EVADED-EFFECT-COIN-FLIPPED@1 に入れかえた 41 規約。続ける場面の数は TR22 と同じで、ほかの未決の場面では今の"
                                                 "停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.271（docs/play-convention-tr24-v0.271.md）: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザ（PG1）の続行規約。利用者の決定（2026-12-18。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E9 の案 A: 弱点・抵抗力がなければ何もしない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （PG1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR24@1 だけに入れる。処理は ``resolution.programs`` の
# ``absent_weakness_resistance_stop``（``OpponentWeaknessColor``・``SelfResistanceColor``）

TR24_SET_ID = "CS-KYUURA-PLAY-TR24"
TR24_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E9 の案 A: 弱点・抵抗力がなければ何もしない。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR24_REFERENCES = ("docs/play-convention-tr24-v0.271.md", "docs/play-stop-decision-sheet-v0.266.md")

ABSENT_WEAKNESS_RESISTANCE_UNCHANGED_ID = "PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED"

_TR24_CONVENTIONS = (
    Convention(ABSENT_WEAKNESS_RESISTANCE_UNCHANGED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "弱点（抵抗力）を好きな色に「かえる」ワザで、そのポケモンに弱点（抵抗力）がないときは、何もしない（色を選ばず、弱点・抵抗力を持たせない）",
               content={"adoption": TR24_ADOPTION,
                        "applies_when": ("PG1 の停止コードで止める箇所（相手の対戦ポケモンの弱点をかえる要素で、効果を受けると決まったそのポケモンに今有効な弱点がないとき。"
                                         "ワザを使ったポケモン自身の抵抗力をかえる要素で、そのポケモンに今有効な抵抗力がないとき）"),
                        "identification": "停止コード UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・そのポケモンの持ち主と場の番号・かえるもの element: weakness か resistance）",
                                     "choice": "色を選ぶ決定を出さない（「変えてよい」ワザで、色を選ぶと止めていた決定もふくむ）",
                                     "effect": "弱点・抵抗力の色をかえる持続する効果を与えない。弱点・抵抗力を新しく持たせない。ワザのほかの要素は説明どおり続ける",
                                     "order": ("相手の対戦ポケモンの弱点は、今までの停止と同じ位置（「ワザをうけない」状態・「とうめい」の評価のあと。受けないと決まったら、"
                                               "今までどおり規約を当てない）")},
                        "record": ["player", "source", "target_owner", "pokemon_id", "element"],
                        "unchanged": ["弱点（抵抗力）のあるポケモンの弱点（抵抗力）をかえる処理", "「相手に弱点があれば」と書くワザ（今までも何もしない）",
                                      "ワザを使うための条件・エネルギー", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE",), references=TR24_REFERENCES),
)
TR24_MEMBERS = tuple((c.id, c.version) for c in _TR24_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR24_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR24_SET_ID, 1): ConventionSet(TR24_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR23_SET_ID, 1)].members + TR24_MEMBERS,
                                    description=("v0.271 の開発用の部分的な集合: CS-KYUURA-PLAY-TR23@1 の 41 規約と、弱点（抵抗力）のないポケモンの弱点（抵抗力）を"
                                                 "「かえる」ワザで何もしない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.272（docs/play-convention-tr25-v0.272.md）: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く同じ力が 2 匹以上ではたらきうるとき（DF1）の
# 続行規約。利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E6 の案 A: 1 つだけはたらく）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （DF1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR25@1 だけに入れる。当てるのは ［わるいはどう］ の箇所
# （``resolution.kernel`` の ``dark_pulse_modifier``）だけで、［DARK df］・［NORMAL df］ のダメージの計算の箇所は、この規約の集合でも今までどおり止まる

TR25_SET_ID = "CS-KYUURA-PLAY-TR25"
TR25_ADOPTION = ("利用者の決定（2026-12-18。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E6 の案 A: 1 つだけはたらく（効果は 1 匹ぶん）。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR25_REFERENCES = ("docs/play-convention-tr25-v0.272.md", "docs/play-stop-decision-sheet-v0.266.md")

SELF_EXCLUDING_POWER_ONE_WORKS_ID = "PC-SELF-EXCLUDING-POWER-ONE-WORKS"

_TR25_CONVENTIONS = (
    Convention(SELF_EXCLUDING_POWER_ONE_WORKS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く同じ力が、自分の場の 2 匹以上ではたらきうるとき、1 つだけはたらく（効果は 1 匹ぶん）",
               content={"adoption": TR25_ADOPTION,
                        "applies_when": ("DF1 の停止コードで止める箇所のうち、［わるいはどう］の箇所（自分の場の「わるい」ポケモンのワザのダメージで、今はたらきうる"
                                         "［わるいはどう］が 2 匹以上。候補の追加の量が同じ）"),
                        "identification": "停止コード UNRESOLVED_SELF_EXCLUDING_POWER_COPIES。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・候補のポケモンの場の番号 pokemon_ids・コインの記録に書いた持ち主 pokemon_id）"),
                                     "effect": "コインは 1 匹ぶんだけ投げる（1 枚目が「おもて」なら 2 枚目）。追加は 1 匹ぶん（0・10・20）",
                                     "which": ("どれがはたらくかは決めない。候補のどれがはたらいても、コインを投げるプレイヤー・枚数・追加の量は同じ。コインの記録に書く持ち主は、"
                                               "記録のための代表（候補の最初）"),
                                     "order": "今までの停止と同じ位置。［わるいはどう］のほかの停止（DP1）の確かめのあと・コインの前に記録する"},
                        "record": ["player", "source", "pokemon_ids", "pokemon_id"],
                        "unchanged": ["候補が 1 匹のときの処理", "候補の追加の量が同じでないとき（止める）",
                                      "［DARK df］・［NORMAL df］ のダメージの計算の箇所（どれがはたらくかで受けるダメージ・要る決定が変わるときに止める 3 か所）",
                                      "［わるいはどう］のほかの停止（DP1）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_SELF_EXCLUDING_POWER_COPIES",), references=TR25_REFERENCES),
)
TR25_MEMBERS = tuple((c.id, c.version) for c in _TR25_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR25_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR25_SET_ID, 1): ConventionSet(TR25_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR24_SET_ID, 1)].members + TR25_MEMBERS,
                                    description=("v0.272 の開発用の部分的な集合: CS-KYUURA-PLAY-TR24@1 の 42 規約と、同じ力（［わるいはどう］）が 2 匹以上ではたらきうるときに"
                                                 "1 つだけはたらく続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.273（docs/play-convention-tr26-v0.273.md）: ワザの処理が終わって変身がもどり（姿が変わり）、HP がのっているダメージ以下になるポケモンのきぜつを判定する時点（TK1）の
# 続行規約。利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E4 の案 A: その処理のきぜつといっしょに判定する）。公式の裁定・エラッタ・kyuura の
# 研究上の解決ではない（TK1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR26@1 だけに入れる。当てるのは、ワザの要素のあと・
# きぜつの判定の前の解除（``resolution.flow`` の ``_finish_attack`` → ``effects.release_frozen_forms``）で、HP がのっているダメージ以下になる向きだけ。ほかの TK1 の箇所は、
# この規約の集合でも今までどおり止まる

TR26_SET_ID = "CS-KYUURA-PLAY-TR26"
TR26_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E4 の案 A: その処理のきぜつといっしょに判定する。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR26_REFERENCES = ("docs/play-convention-tr26-v0.273.md", "docs/play-stop-decision-sheet-v0.266.md")

TRANSFORM_REVERT_KNOCKOUT_TOGETHER_ID = "PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER"

_TR26_CONVENTIONS = (
    Convention(TRANSFORM_REVERT_KNOCKOUT_TOGETHER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの処理が終わって変身の状態が変わり、HP がのっているダメージ以下になったポケモンのきぜつは、そのワザのきぜつといっしょに判定する",
               content={"adoption": TR26_ADOPTION,
                        "applies_when": ("TK1 の停止コードで止める箇所のうち、ワザの要素のあと・きぜつの判定の前に、固定した変身の状態を解除する箇所で、解除して姿が変わった"
                                         "ポケモンの HP が、のっているダメージ以下になる"),
                        "identification": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・もどったポケモンの場の番号 pokemon_id・その持ち主 target_owner）",
                                     "effect": ("止めずに進む。もどったポケモンは、すぐあとのそのワザのきぜつの判定で、そのワザのほかのきぜつといっしょに判定する"
                                                "（同じワザでほかにもきぜつがあれば、同時のきぜつとして扱う）"),
                                     "order": "今までの停止と同じ位置（固定した変身の状態の解除のあと・きぜつの判定の窓の前）に記録する"},
                        "record": ["player", "source", "pokemon_id", "target_owner"],
                        "unchanged": ["解除して HP がのっているダメージ以下でなくなる向き（止める）",
                                      "宣言する特殊能力・トレーナーカード・スタジアムの処理の終わりの解除（止める）",
                                      "きぜつの処理などで変身の姿が変わって最大HPが下がる場面の確かめ（止める）",
                                      "ポケモンチェックの中の TK1（止める）", "きぜつの判定の窓のほかの問い", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING",), references=TR26_REFERENCES),
)
TR26_MEMBERS = tuple((c.id, c.version) for c in _TR26_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR26_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR26_SET_ID, 1): ConventionSet(TR26_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR25_SET_ID, 1)].members + TR26_MEMBERS,
                                    description=("v0.273 の開発用の部分的な集合: CS-KYUURA-PLAY-TR25@1 の 43 規約と、ワザの処理が終わって変身がもどったポケモンのきぜつを"
                                                 "そのワザのきぜつといっしょに判定する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.274（docs/play-convention-tr27-v0.274.md）: 説明が「ダメージを与えた後、…」の効果で、そのダメージの要素がダメージを与えなかったとき（Z23）の続行規約。利用者の決定
# （2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E3 の案 A: あとの効果は与える）。公式の裁定・エラッタ・kyuura の研究上の解決ではない（Z23 の停止コードは
# 厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR27@1 だけに入れる。当てるのは、ワザの効果の要素の 4 か所（``resolution.programs`` の
# ``effect_after_no_damage``）。受けるポケモンがうらのカードで、おもてにしてトラッシュした（対象がいない。Z23-d）ときは、この規約の集合でも今までどおり止まる

TR27_SET_ID = "CS-KYUURA-PLAY-TR27"
TR27_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E3 の案 A: ダメージを与えなくても、あとの効果は与える。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR27_REFERENCES = ("docs/play-convention-tr27-v0.274.md", "docs/play-stop-decision-sheet-v0.266.md")

EFFECT_AFTER_NO_DAMAGE_APPLIES_ID = "PC-EFFECT-AFTER-NO-DAMAGE-APPLIES"

_TR27_CONVENTIONS = (
    Convention(EFFECT_AFTER_NO_DAMAGE_APPLIES_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "説明が「ダメージを与えた後、…」の効果は、そのダメージの要素がダメージを与えなかったときも与える（「後」は順番として読む）",
               content={"adoption": TR27_ADOPTION,
                        "applies_when": ("Z23 の停止コードで止める箇所（説明が「ダメージを与えた後、…」のワザの効果の要素）で、そのダメージの要素がダメージを与えなかった"
                                         "（「ダメージを受けない」状態で無効・「とうめい」や受けるときのコインで受けなかった・最終ダメージが 0）"),
                        "identification": "停止コード UNRESOLVED_EFFECT_AFTER_NO_DAMAGE。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・ダメージを受けなかったポケモンの場の番号 pokemon_id・その持ち主 target_owner・"
                                             "あとの効果の種類 element）"),
                                     "effect": ("止めずに、あとの効果の要素を今までどおり続ける。その要素のほかの確かめ（対象がいない・効果を受けない・その要素のコイン・"
                                                "「バトル場をはなれられない」など）は変えない"),
                                     "order": "今までの停止と同じ位置（あとの効果の要素の初め）に記録する"},
                        "record": ["player", "source", "pokemon_id", "target_owner", "element"],
                        "unchanged": ["受けるポケモンがうらのカードで、おもてにしてトラッシュし、対象がいないとき（Z23-d。止める）",
                                      "「ダメージを与えたら」「その場合」など、ほかの書き方の効果", "あとの効果の要素のほかの問い", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_EFFECT_AFTER_NO_DAMAGE",), references=TR27_REFERENCES),
)
TR27_MEMBERS = tuple((c.id, c.version) for c in _TR27_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR27_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR27_SET_ID, 1): ConventionSet(TR27_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR26_SET_ID, 1)].members + TR27_MEMBERS,
                                    description=("v0.274 の開発用の部分的な集合: CS-KYUURA-PLAY-TR26@1 の 44 規約と、「ダメージを与えた後、…」の効果を、ダメージを"
                                                 "与えなかったときも与える続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.275（docs/play-convention-tr28-v0.275.md）: ［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき（TE1）の続行規約。
# 利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E5 の案 A: 数える・トラッシュするときも、どの色としても扱う。範囲は監査の対局で止まった
# 箇所だけ）。公式の裁定・エラッタ・kyuura の研究上の解決ではない（TE1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR28@1
# だけに入れる。当てるのは、ワザの要素の 2 か所（``resolution.programs`` の ``ExtraEnergy``・``DiscardOwnEnergy``。``transform_any_color``）。ほかの TE1 の箇所・特殊エネルギーが
# ついているとき（TE2）・［すごいへんしん］（SV5）は、この規約の集合でも今までどおり止まる

TR28_SET_ID = "CS-KYUURA-PLAY-TR28"
TR28_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E5 の案 A: 数える・トラッシュするときも、どの色としても扱う。範囲は監査の"
                 "対局で止まった箇所だけ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR28_REFERENCES = ("docs/play-convention-tr28-v0.275.md", "docs/play-stop-decision-sheet-v0.272.md")

TRANSFORM_ENERGY_ANY_COLOR_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR"

_TR28_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・トラッシュするときも、どの色としても扱う",
               content={"adoption": TR28_ADOPTION,
                        "applies_when": ("TE1 の停止コードで止める箇所のうち、「このワザに必要なエネルギーよりも多い「○」エネルギー」で追加のダメージを数える要素と、ワザを使った"
                                         "ポケモンについている「○」エネルギーカードをトラッシュする要素で、ついているカードがすべて基本エネルギーカードで、「○」が色の範囲の"
                                         "どの読み方（8 色・6 色）にも入っているとき"),
                        "identification": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・数える・選ぶポケモンの場の番号 pokemon_id・その持ち主 target_owner・"
                                             "要素の種類 element・聞いた色 energy_type）。同じワザの同じ要素は 1 回"),
                                     "effect": ("止めずに、ついているエネルギーカードをすべてその色として数える・選べるものにする。その箇所のほかの確かめ（色を変える効果・"
                                                "［おいしげる］など）は変えない"),
                                     "order": "今までの停止と同じ位置（その要素が数える・選べるものを求めるとき）に記録する"},
                        "record": ["player", "source", "pokemon_id", "target_owner", "element", "energy_type"],
                        "unchanged": ["TE1 のほかの箇所（監査の対局で止まっていない要素）", "特殊エネルギーがついているとき（TE2 と同じ問い。止める）",
                                      "［すごいへんしん］（SV5。止める）", "色の範囲の読み方で変わる色（TC1。止める）", "ワザに必要なエネルギーの支払い",
                                      "レインボーエネルギーの RB1", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_TRANSFORM_ENERGY_COUNT",), references=TR28_REFERENCES),
)
TR28_MEMBERS = tuple((c.id, c.version) for c in _TR28_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR28_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR28_SET_ID, 1): ConventionSet(TR28_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR27_SET_ID, 1)].members + TR28_MEMBERS,
                                    description=("v0.275 の開発用の部分的な集合: CS-KYUURA-PLAY-TR27@1 の 45 規約と、［へんしん］のメタモンについている基本エネルギーカードを、"
                                                 "数える・トラッシュするときもどの色としても扱う続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.276（docs/play-convention-tr29-v0.276.md）: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき（DR13）の続行規約。
# 利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E7 の案 A: コインは投げ、結果は使わない）。公式の裁定・エラッタ・kyuura の研究上の
# 解決ではない（DR13 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR29@1 だけに入れる。当てるのは
# ``resolution.kernel.drain_energy_from_damage_source`` の 1 か所。DR8（ダメージを与えたポケモンがすでに HP 以上）・［KEEP］もはたらく場面は、この規約の集合でも今までどおり止まる

TR29_SET_ID = "CS-KYUURA-PLAY-TR29"
TR29_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E7 の案 A: コインは投げ、結果は使わない。明示的に選んだ新しいプレイ用の"
                 "集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR29_REFERENCES = ("docs/play-convention-tr29-v0.276.md", "docs/play-stop-decision-sheet-v0.272.md")

ENERGY_DRAIN_NO_ENERGY_COIN_ID = "PC-ENERGY-DRAIN-NO-ENERGY-COIN"

_TR29_CONVENTIONS = (
    Convention(ENERGY_DRAIN_NO_ENERGY_COIN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき、持ち主はコインを説明どおり 1 回投げる。結果にかかわらず何もトラッシュしない",
               content={"adoption": TR29_ADOPTION,
                        "applies_when": ("DR13 の停止コードで止める箇所（相手のワザのダメージを受けたときに、ダメージを与えたポケモンのエネルギーカードをトラッシュする特殊能力の"
                                         "コインの前）で、ダメージを与えたポケモンにエネルギーカードが 1 枚もついていないとき"),
                        "identification": "停止コード UNRESOLVED_ENERGY_DRAIN_NO_ENERGY。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（特殊能力の持ち主・特殊能力・その特殊能力を持つポケモンの場の番号 pokemon_id・ダメージを与えたポケモンの持ち主 "
                                             "target_owner・ダメージを与えたポケモンの場の番号 target）"),
                                     "effect": ("止めずに、持ち主がコインを 1 回投げ、今までと同じ判定の記録（energy_drain_check）を書く。「おもて」でも決定を出さず、"
                                                "何もトラッシュしない"),
                                     "order": "今までの停止と同じ位置（コインの前）に記録し、すぐあとにコインを投げる"},
                        "record": ["player", "source", "pokemon_id", "target_owner", "target"],
                        "unchanged": ["ダメージを与えたポケモンがすでに HP 以上のとき（DR8。止める）", "ダメージを与えたポケモンに［KEEP］がはたらくとき（KP2 と重なる。止める）",
                                      "エネルギーカードがついているときの処理", "ほかの「ダメージを受けたとき」の効果と重なるとき（DR18。止める）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_ENERGY_DRAIN_NO_ENERGY",), references=TR29_REFERENCES),
)
TR29_MEMBERS = tuple((c.id, c.version) for c in _TR29_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR29_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR29_SET_ID, 1): ConventionSet(TR29_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR28_SET_ID, 1)].members + TR29_MEMBERS,
                                    description=("v0.276 の開発用の部分的な集合: CS-KYUURA-PLAY-TR28@1 の 46 規約と、［だつりょくえき］で相手にエネルギーカードがついていないときに"
                                                 "コインを投げて結果を使わない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.277（docs/play-convention-tr30-v0.277.md）: 「じごくのほのお」でトラッシュする悪エネルギーの「+10」（DK1）の続行規約。
# 利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E8 の案 A: トラッシュする悪エネルギーの「+10」も、このワザのダメージに当てはめる）。公式の裁定・
# エラッタ・kyuura の研究上の解決ではない（DK1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR30@1 だけに入れる。当てるのは
# ``resolution.programs.DiscardTypeCardForBonus`` の 1 か所。ワザが使われた時の特殊状態で決める特殊能力が場にある場面は、この規約の集合でも今までどおり止まる

TR30_SET_ID = "CS-KYUURA-PLAY-TR30"
TR30_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E8 の案 A: トラッシュする悪エネルギーの「+10」を当てはめる。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR30_REFERENCES = ("docs/play-convention-tr30-v0.277.md", "docs/play-stop-decision-sheet-v0.272.md")

DISCARDED_ENERGY_BONUS_APPLIES_ID = "PC-DISCARDED-ENERGY-BONUS-APPLIES"

_TR30_CONVENTIONS = (
    Convention(DISCARDED_ENERGY_BONUS_APPLIES_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果でトラッシュする悪エネルギーの「+10」は、そのワザの相手の対戦ポケモンへのダメージに当てはめる（説明どおりトラッシュはする）",
               content={"adoption": TR30_ADOPTION,
                        "applies_when": ("DK1 の停止コードで止める箇所（ワザの効果で自分についているエネルギーカードをトラッシュして追加のダメージを与える要素の、トラッシュの前）で、"
                                         "トラッシュするカードが、ついたままなら相手の対戦ポケモンへのこのワザのダメージに加算の変更効果を加えるとき"),
                        "identification": "停止コード UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・ワザを使ったポケモンの場の番号 pokemon_id・ダメージを受ける相手の対戦ポケモンの場の番号 "
                                             "target・トラッシュするカード card・加える数 amount）"),
                                     "effect": ("止めずに、トラッシュする前に計算した変更効果（悪エネルギーの「+10」。p.321 の 5 段階）を控え、説明どおりカードをトラッシュする。"
                                                "そのワザの相手の対戦ポケモンへのダメージの計算で、控えた変更効果を同じ段階に加える"),
                                     "order": "今までの停止と同じ位置（トラッシュの前）に記録し、すぐあとにトラッシュする"},
                        "record": ["player", "source", "pokemon_id", "target", "card", "amount"],
                        "unchanged": ["ワザが使われた時の特殊状態で決める特殊能力が場にあるとき（CP1 の比べと重なる。止める）", "加算でない変更効果のとき（止める）",
                                      "悪エネルギーカードがついていないとき（追加の効果だけがなくなる）", "相手の対戦ポケモンへのダメージの要素が無効のとき（今までどおりトラッシュだけ）",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS",), references=TR30_REFERENCES),
)
TR30_MEMBERS = tuple((c.id, c.version) for c in _TR30_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR30_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR30_SET_ID, 1): ConventionSet(TR30_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR29_SET_ID, 1)].members + TR30_MEMBERS,
                                    description=("v0.277 の開発用の部分的な集合: CS-KYUURA-PLAY-TR29@1 の 47 規約と、ワザの効果でトラッシュする悪エネルギーの「+10」をそのワザの"
                                                 "ダメージに当てはめる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.278（docs/play-convention-tr31-v0.278.md）: オニスズメの「オウムがえし」（「前の相手の番に、このカードが受けたダメージと効果を【相手】に与える。「オウムがえし」の効果は
# 1回で消える。」）の続行規約 2 件（OM1・OM2）。利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E10 の案 A: 受けたものを 1 度だけ与え、与えた効果は
# ふつうに続く。F6 の案 A: 相手のワザで受けたダメージ・効果だけを与える）。公式の裁定・エラッタ・kyuura の研究上の解決ではない（OM1・OM2 の停止コードは厳密側・既存の集合で active の
# まま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR31@1 だけに入れる。当てるのは ``resolution.programs.ReflectCheck`` の 2 か所。OM1 は、受けた続く効果がねむり・こんらんの
# どちらか 1 つだけの場面に当てる（どく・持続する効果・2 つ以上の特殊状態は、この規約の集合でも今までどおり止まる）

TR31_SET_ID = "CS-KYUURA-PLAY-TR31"
TR31_ADOPTION = ("利用者の決定（2026-12-19。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E10 の案 A: 受けたものを 1 度だけ与え、与えた効果はふつうに続く。F6 の案 A: 相手の"
                 "ワザで受けたダメージ・効果だけを与える。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR31_REFERENCES = ("docs/play-convention-tr31-v0.278.md", "docs/play-stop-decision-sheet-v0.272.md")

MIRROR_MOVE_REFLECT_ONCE_ID = "PC-MIRROR-MOVE-REFLECT-ONCE"
MIRROR_MOVE_ATTACK_ONLY_ID = "PC-MIRROR-MOVE-ATTACK-ONLY"

_TR31_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "受けたダメージと効果を与えるワザは、受けた続く効果（ねむり・こんらん）を 1 度だけ与え、与えた効果はふつうに続く",
               content={"adoption": TR31_ADOPTION,
                        "applies_when": ("OM1 の停止コードで止める箇所（前の相手の番に受けたダメージと効果を相手に与えるワザの、与えるものを確かめる要素）で、受けた続く効果が"
                                         "ねむり・こんらんのどちらか 1 つだけ（マヒもいっしょに受けていない）のとき"),
                        "identification": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・ワザを使ったポケモンの場の番号 pokemon_id・与える特殊状態 element）",
                                     "effect": ("止めずに、受けたダメージのあと、受けた特殊状態を相手の対戦ポケモンに 1 度だけ与える（与え方はほかの特殊状態を与えるワザと同じ）。"
                                                "与えた特殊状態は、ふつうの特殊状態と同じに続く（「1回で消える」で消さない）"),
                                     "order": "今までの停止と同じ位置（与えるものを確かめる要素。ダメージの前）に記録する"},
                        "record": ["player", "source", "pokemon_id", "element"],
                        "unchanged": ["どくを受けていたとき（どくの量が受けた記録にない。止める）", "持続する効果を受けていたとき（与える処理がない。止める）",
                                      "ねむり・こんらん・マヒのうち 2 つ以上を受けていたとき（与える順番が要る。止める）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT",), references=TR31_REFERENCES),
    Convention(MIRROR_MOVE_ATTACK_ONLY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "受けたダメージと効果を与えるワザは、相手のワザで受けたダメージ・効果だけを与える（ワザ以外で受けたものは与えない）",
               content={"adoption": TR31_ADOPTION,
                        "applies_when": ("OM2 の停止コードで止める箇所（前の相手の番に受けたダメージと効果を相手に与えるワザの、与えるものを確かめる要素）で、ワザを使ったポケモンが"
                                         "前の相手の番に、ワザ以外（トレーナー・特殊能力など）でダメージ・効果を受けていたとき"),
                        "identification": "停止コード UNRESOLVED_MIRROR_MOVE_NON_ATTACK。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・ワザ・ワザを使ったポケモンの場の番号 pokemon_id）",
                                     "effect": ("止めずに、相手のワザで受けた記録だけを読んで続ける（ワザ以外で受けたダメージ・効果は与えない。相手のワザを受けていなければ、"
                                                "与えるものはない）"),
                                     "order": "今までの停止と同じ位置（与えるものを確かめる要素の最初）に記録する"},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["相手のワザで受けたものの扱い（OM1・エンジンの未対応の効果は今までどおり）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_MIRROR_MOVE_NON_ATTACK",), references=TR31_REFERENCES),
)
TR31_MEMBERS = tuple((c.id, c.version) for c in _TR31_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR31_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR31_SET_ID, 1): ConventionSet(TR31_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR30_SET_ID, 1)].members + TR31_MEMBERS,
                                    description=("v0.278 の開発用の部分的な集合: CS-KYUURA-PLAY-TR30@1 の 48 規約と、受けたダメージと効果を与えるワザの続行規約 2 件"
                                                 "（受けたねむり・こんらんを 1 度だけ与える・相手のワザで受けたものだけを与える）。続行規約の場面だけを続け、ほかの未決の場面では"
                                                 "今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.281（docs/play-convention-tr32-v0.281.md）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたとき（DP1 のうち、ダメージを受けない場面）の続行規約。
# 利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F1: コインは投げ、結果は使わない）。公式の裁定・エラッタ・kyuura の研究上の解決ではない
# （DP1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR32@1 だけに入れる。当てるのは ``resolution.kernel.dark_pulse_voided`` の
# 1 か所（経路 ``voided_damage_element``）。DP1 のほかの場面（同じワザの 2 つめのダメージ・自分の場へのダメージ・2 段階までに 0 以下・受けるときのコインで受けないことに
# なりうる・6 段階の足し算でない効果・ワザの枠でないダメージ）は、この規約の集合でも今までどおり止まる

TR32_SET_ID = "CS-KYUURA-PLAY-TR32"
TR32_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F1: 相手がダメージを受けない場面でも、コインは投げ、結果は使わない。"
                 "明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR32_REFERENCES = ("docs/play-convention-tr32-v0.281.md", "docs/play-stop-decision-sheet-v0.280.md")

DARK_PULSE_VOIDED_COIN_FLIPPED_ID = "PC-DARK-PULSE-VOIDED-COIN-FLIPPED"

_TR32_CONVENTIONS = (
    Convention(DARK_PULSE_VOIDED_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのダメージを与えるときにコインを投げてダメージを追加する力は、そのダメージの要素が無効になったときも、コインを説明どおり投げる。結果は使わない",
               content={"adoption": TR32_ADOPTION,
                        "applies_when": ("DP1 の停止コードで止める箇所のうち、ワザの枠の、相手のポケモンへのダメージの要素を無効にした（受けるポケモンがそのダメージを受けない）あとで、"
                                         "このワザでまだこの力のコインを投げていないとき"),
                        "identification": "停止コード UNRESOLVED_DARK_PULSE_TIMING の経路 voided_damage_element。カード ID では分けない",
                        "paths": ["voided_damage_element"],
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・力の持ち主のポケモンの場の番号 pokemon_id・ダメージを受けなかったポケモンの持ち主 "
                                             "target_owner・場の番号 target）"),
                                     "effect": ("止めずに、ワザを使ったプレイヤーがコインを説明どおり投げ（1 枚目が「おもて」なら 2 枚目）、今までと同じ結果の記録（dark_pulse）を"
                                                "書く。追加するダメージがないので、結果は使わない。結果はこのワザの終わりまで持ち、投げ直さない"),
                                     "order": "今までの停止と同じ位置（ダメージを無効にした記録のあと）に記録し、すぐあとにコインを投げる"},
                        "record": ["player", "source", "pokemon_id", "target_owner", "target"],
                        "unchanged": ["同じワザの 2 つめのダメージ（結果を共有するかは決めていない。止める）", "自分・自分の場へのダメージ（止める）",
                                      "2 段階までに 0 以下のダメージ（止める）", "受けるときのコイン・置きかえで受けないことになりうるダメージ（止める）",
                                      "6 段階の足し算でない効果との順番（止める）", "ワザの枠でないダメージ（止める）",
                                      "同じ力を持つポケモンが 2 匹以上で、1 つだけはたらく規約がない・追加の量が違うとき（止める）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_DARK_PULSE_TIMING",), references=TR32_REFERENCES),
)
TR32_MEMBERS = tuple((c.id, c.version) for c in _TR32_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR32_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR32_SET_ID, 1): ConventionSet(TR32_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR31_SET_ID, 1)].members + TR32_MEMBERS,
                                    description=("v0.281 の開発用の部分的な集合: CS-KYUURA-PLAY-TR31@1 の 50 規約と、［わるいはどう］がはたらきうるワザのダメージの要素を"
                                                 "無効にしたときにコインを投げて結果を使わない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.282（docs/play-convention-tr33-v0.282.md）: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を、写したポケモンが持つ（2026-12-20 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の G1）。プレイ用の取り決めで、公式の裁定ではない（エンジンの未対応の停止コードは厳密側・既存の集合で active のまま）。
# 新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR33@1 だけに入れる。当てるのは ``resolution.programs.SelfAttackLock`` の写すときの確かめ（経路 copied_self_attack_lock）
TR33_SET_ID = "CS-KYUURA-PLAY-TR33"
TR33_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の G1: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」の効果は"
                 "写したポケモンが持ち、次の自分の番、そのワザを写して使うこともできない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・"
                 "kyuura の研究上の解決ではない")
TR33_REFERENCES = ("docs/play-convention-tr33-v0.282.md", "docs/play-stop-decision-sheet-v0.280.md")

COPIED_SELF_ATTACK_LOCK_ID = "PC-COPIED-SELF-ATTACK-LOCK-HELD"

_TR33_CONVENTIONS = (
    Convention(COPIED_SELF_ATTACK_LOCK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               ("ほかのワザを自分のワザとして使うワザで、「次の自分の番、このカードは「（このワザ）」を使えない」と書くワザを使ったら、その効果は使ったポケモンが持つ。"
                "その番、そのポケモンは、そのワザを写して使うこともできない"),
               content={"adoption": TR33_ADOPTION,
                        "applies_when": ("相手のワザ・受けたワザ・前の番に使われたワザを自分のワザとして使う要素で、写すワザが「次の自分の番、このカードは「（このワザ）」を使えない」"
                                         "（使えなくなるのがそのワザ自身）の効果を持つとき"),
                        "identification": ("停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の経路 copied_self_attack_lock（宣言したワザの写す要素の問い）。"
                                           "カード ID では分けない"),
                        "paths": ["copied_self_attack_lock"],
                        "on_apply": {"log": "規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ source・使ったポケモンの場の番号 pokemon_id・写したワザ copied）",
                                     "effect": ("止めずに、写したワザを選べるようにし、その効果（コインがあれば説明どおり）を、写したワザを印刷したカードの id とワザの位置で、"
                                                "使ったポケモンに与える。その効果がはたらく番、そのポケモンは同じワザ（同じカードの同じ位置）を写して使えない（選べない）"),
                                     "order": "写したワザのこの要素の処理（コイン・効果）の前に記録する"},
                        "record": ["player", "source", "pokemon_id", "copied"],
                        "unchanged": ["使えなくなるワザが別のワザ（ワンリキーの「きあいいっぱつ」）の場面（止める）",
                                      "写すワザのほかの要素が未対応の場面（止める）",
                                      "使えない番に、写せるワザがほかにない場面（今までの HC9 などの停止）",
                                      "「オウムがえし」で、使えない番に同じワザを受けていた場面（説明が書く条件をみたさない。今までの停止）",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK"), references=TR33_REFERENCES),
)
TR33_MEMBERS = tuple((c.id, c.version) for c in _TR33_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR33_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR33_SET_ID, 1): ConventionSet(TR33_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR32_SET_ID, 1)].members + TR33_MEMBERS,
                                    description=("v0.282 の開発用の部分的な集合: CS-KYUURA-PLAY-TR32@1 の 51 規約と、写したワザの「次の自分の番、このカードは「（このワザ）」を"
                                                 "使えない」を写したポケモンが持つ続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める"
                                                 "（完成したプレイ用の集合ではない）")),
})

# v0.283（docs/play-convention-tr34-v0.283.md）: 1 つのワザで 2 匹以上の「とうめい」を持つポケモンがダメージ・効果を受けるとき（T27）のコインの順番を、バトル場 → ベンチの
# 並びの順にする（2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 のうち T27）。プレイ用の取り決めで、公式の裁定ではない
# （T27 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR34@1 だけに入れる。当てるのは ``resolution.kernel._evasion_order_continue`` の 1 か所
TR34_SET_ID = "CS-KYUURA-PLAY-TR34"
TR34_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち T27: ［とうめい］のコインは、バトル場 → ベンチの並びの順に投げる。"
                 "明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR34_REFERENCES = ("docs/play-convention-tr34-v0.283.md", "docs/play-stop-decision-sheet-v0.280.md")

TRANSPARENCY_COIN_BOARD_ORDER_ID = "PC-TRANSPARENCY-COIN-BOARD-ORDER"

_TR34_CONVENTIONS = (
    Convention(TRANSPARENCY_COIN_BOARD_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザで 2 匹以上の「とうめい」を持つポケモンがダメージ・効果を受けるとき、コインは、そのポケモンの持ち主の場のバトル場 → ベンチの並びの順に投げる",
               content={"adoption": TR34_ADOPTION,
                        "applies_when": ("T27 の停止コードで止める箇所（このワザで、ほかのポケモンの「とうめい」のコインをすでに投げたあとに、別のポケモンの「とうめい」を評価するとき）で、"
                                         "コインを投げたポケモンがどれも同じ持ち主の場にいて、評価するポケモンより前に並んでいる（処理の順が並びの順と同じ）とき"),
                        "identification": "停止コード UNRESOLVED_TRANSPARENCY_COIN_ORDER。カード ID では分けない",
                        "on_apply": {"log": ("規約を当てた記録（ワザを使ったプレイヤー・ワザ・受けるポケモンの持ち主 target_owner・場の番号 target・このワザで先にコインを投げた"
                                             "ポケモンの場の番号 pokemon_ids）"),
                                     "effect": "止めずに、受けるポケモンの持ち主がこのポケモンの「とうめい」のコインを投げる（今までの 1 匹目と同じ処理）",
                                     "order": "このポケモンのコインの前に記録する"},
                        "record": ["player", "source", "target_owner", "target", "pokemon_ids"],
                        "unchanged": ["処理の順が並びの順と違う（ベンチのあとにバトル場・ベンチの後ろから前・場をはなれた・場所が変わった）場面（止める）",
                                      "持ち主の違うポケモンの「とうめい」が 1 つのワザではたらく場面（止める）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_TRANSPARENCY_COIN_ORDER",), references=TR34_REFERENCES),
)
TR34_MEMBERS = tuple((c.id, c.version) for c in _TR34_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR34_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR34_SET_ID, 1): ConventionSet(TR34_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR33_SET_ID, 1)].members + TR34_MEMBERS,
                                    description=("v0.283 の開発用の部分的な集合: CS-KYUURA-PLAY-TR33@1 の 52 規約と、2 匹以上の「とうめい」のコインをバトル場 → ベンチの並びの"
                                                 "順に投げる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.284（docs/play-convention-tr35-v0.284.md）: 同じきぜつの処理で、きぜつしたときに使える特殊能力（ふしちょう）の候補が 2 つ以上あるとき（P32）、持ち主のプレイヤーが順番を
# 選ぶ（2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 のうち P32）。プレイ用の取り決めで、公式の裁定ではない（P32 の停止コードは厳密側・
# 既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR35@1 だけに入れる。当てるのは ``resolution.kernel.post_knockout_order_lookup`` を引く箇所
TR35_SET_ID = "CS-KYUURA-PLAY-TR35"
TR35_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち P32: きぜつしたときの力は、持ち主のプレイヤーが順番を選ぶ。"
                 "明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR35_REFERENCES = ("docs/play-convention-tr35-v0.284.md", "docs/play-stop-decision-sheet-v0.280.md")

POST_KNOCKOUT_POWERS_OWNER_ORDER_ID = "PC-POST-KNOCKOUT-POWERS-OWNER-ORDER"

_TR35_CONVENTIONS = (
    Convention(POST_KNOCKOUT_POWERS_OWNER_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "同じきぜつの処理で、きぜつしたときに使える特殊能力の候補が 2 つ以上あるとき、持ち主のプレイヤーが、使う順番を選ぶ",
               content={"adoption": TR35_ADOPTION,
                        "applies_when": "P32 の停止コードで止める箇所（きぜつの処理の窓で、きぜつしたときに使える特殊能力の候補が 2 つ以上）で、候補がどれも同じ持ち主のとき",
                        "identification": "停止コード UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（持ち主 player・候補のカード cards）",
                                     "effect": ("サイド・勝ち負けのあと、持ち主が、残りの候補のカードから次に使うものを 1 枚選ぶ（決定 post_knockout_power。0〜1 枚。選んだカードの特殊能力を"
                                                "使い、残りでまた選ぶ。選ばなければ残りのどれも使わない。残りが 1 枚なら今までの決定）"),
                                     "order": "最初の決定の前に 1 回だけ記録する"},
                        "record": ["player", "cards"],
                        "unchanged": ["持ち主の違う候補が 2 つ以上ある場面（止める）", "候補が 1 つの場面（今までの決定）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER",), references=TR35_REFERENCES),
)
TR35_MEMBERS = tuple((c.id, c.version) for c in _TR35_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR35_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR35_SET_ID, 1): ConventionSet(TR35_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR34_SET_ID, 1)].members + TR35_MEMBERS,
                                    description=("v0.284 の開発用の部分的な集合: CS-KYUURA-PLAY-TR34@1 の 53 規約と、きぜつしたときに使える特殊能力の候補が 2 つ以上あるとき、"
                                                 "持ち主が順番を選ぶ続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.285（docs/play-convention-tr36-v0.285.md）: 1 つのワザのダメージの要素のあとの窓で、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき（C34・C35）、持ち主のプレイヤーが
# 順番を選ぶ（2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 のうち C34・C35）。プレイ用の取り決めで、公式の裁定ではない（C34・C35 の
# 停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR36@1 だけに入れる。当てるのは ``resolution.kernel.deferred_order_lookup`` を引く箇所
TR36_SET_ID = "CS-KYUURA-PLAY-TR36"
TR36_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち C34・C35: 「ダメージを受けたとき」の力は、持ち主のプレイヤーが"
                 "順番を選ぶ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR36_REFERENCES = ("docs/play-convention-tr36-v0.285.md", "docs/play-stop-decision-sheet-v0.280.md")

DAMAGE_TRIGGERS_OWNER_ORDER_ID = "PC-DAMAGE-TRIGGERS-OWNER-ORDER"

_TR36_CONVENTIONS = (
    Convention(DAMAGE_TRIGGERS_OWNER_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザのダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、処理する順番を選ぶ",
               content={"adoption": TR36_ADOPTION,
                        "applies_when": ("C34・C35 の停止コードで止める箇所のうち、ワザの枠のダメージの要素のあとの窓で、まだ送る効果を処理していない枠に、2 つ以上の送る効果があり、"
                                         "どれも同じ持ち主で、効果を持つポケモンが重ならないとき"),
                        "identification": "停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS。カード ID では分けない",
                        "on_apply": {"log": "規約を当てた記録（持ち主 player・ワザ source・効果を持つポケモンの場の番号 pokemon_ids）",
                                     "effect": ("持ち主が、まだ処理していない効果を持つポケモンから次に処理するものを 1 匹選ぶ（決定 deferred_order。ちょうど 1 つ）。選んだ効果を処理し、"
                                                "残りが 2 つ以上ならまた選ぶ。残りが 1 つならそれを処理する。効果が決定を出すなら、その答えのあとに続ける"),
                                     "order": "窓を開いたときに 1 回だけ、最初の決定の前に記録する"},
                        "record": ["player", "source", "pokemon_ids"],
                        "unchanged": ["持ち主の違う効果が同じ窓にある場面（止める）", "1 匹のポケモンに 2 つ以上の効果がある場面（止める）",
                                      "同じワザで、前の窓ですでに送る効果を処理したあとの窓の場面（止める）",
                                      "返すダメージ・特殊能力のダメージの枠の中の場面（止める）",
                                      "ワザの実装が処理の途中で開く窓（resolution.contract の finish_damage_elements）の場面（止める）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS",), references=TR36_REFERENCES),
)
TR36_MEMBERS = tuple((c.id, c.version) for c in _TR36_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR36_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR36_SET_ID, 1): ConventionSet(TR36_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR35_SET_ID, 1)].members + TR36_MEMBERS,
                                    description=("v0.285 の開発用の部分的な集合: CS-KYUURA-PLAY-TR35@1 の 54 規約と、1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、"
                                                 "持ち主が順番を選ぶ続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.286（docs/play-convention-tr37-v0.286.md）: ［へんしょく］で変えた色（VS1）は、場をはなれる・進化する・もう一度変えるまで続く（使った番のあと・ベンチにもどったあと・
# 力が消えているあいだも。2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F3）。プレイ用の取り決めで、公式の裁定ではない（VS1 の停止コードは
# 厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR37@1 だけに入れる。当てるのは ``effects.type_shift_determined``（色の読み方）
TR37_SET_ID = "CS-KYUURA-PLAY-TR37"
TR37_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F3: ［へんしょく］で変えた色は、場をはなれる・進化する・もう一度変えるまで続く"
                 "（ベンチにもどったあと・力が消えているあいだも）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR37_REFERENCES = ("docs/play-convention-tr37-v0.286.md", "docs/play-stop-decision-sheet-v0.280.md")

SHIFT_COLOR_KEEPS_ID = "PC-SHIFT-COLOR-KEEPS"

_TR37_CONVENTIONS = (
    Convention(SHIFT_COLOR_KEEPS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしょく］で変えた色は、場をはなれる・進化する・もう一度変えるまで続く（使った番のあと・ベンチにもどったあと・この力が消えているあいだも）",
               content={"adoption": TR37_ADOPTION,
                        "applies_when": ("VS1 の停止コードで止める色の読み方（effects.type_readings）で、変えた色の記録（type_shift）があり、いちばん上のカードが使ったときと同じで、"
                                         "使った番のあと・ベンチにもどったあと・この力が消えている（ねむり・マヒ・こんらん・かがくへんかガス）とき"),
                        "identification": "停止コード UNRESOLVED_SHIFT_COLOR_DURATION。カード ID では分けない",
                        "on_apply": {"log": ("書かない（色を読むたびに当てるので、記録を書く時点がない。変えた色はログ type_shift と場のポケモンの type_shift で追える。"
                                             "観測の type_shift の determined が真になる）"),
                                     "effect": "変えた色を、このポケモンの今の色（1 つの読み方）として扱う"},
                        "record": [],
                        "unchanged": ["いちばん上のカードが使ったときと違う（「ばける」でのせたカードなど）場面（止める）",
                                      "［せんすい］の色・色マーカーといっしょの場面（CE1・CE2・CM1。止める）", "進化・場をはなれる・もう一度変えるときの記録の扱い",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_SHIFT_COLOR_DURATION",), references=TR37_REFERENCES),
)
TR37_MEMBERS = tuple((c.id, c.version) for c in _TR37_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR37_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR37_SET_ID, 1): ConventionSet(TR37_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR36_SET_ID, 1)].members + TR37_MEMBERS,
                                    description=("v0.286 の開発用の部分的な集合: CS-KYUURA-PLAY-TR36@1 の 55 規約と、［へんしょく］で変えた色が、場をはなれる・進化する・もう一度変えるまで"
                                                 "続く続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.287（docs/play-convention-tr38-v0.287.md）: 「いしなだれ」（SLD1）は、相手の対戦ポケモンも選べる。選んだら、目安のダメージと別の 10 ダメージとして受ける（2026-12-21 の
# 利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F4）。プレイ用の取り決めで、公式の裁定ではない（SLD1 の停止コードは厳密側・既存の集合で active のまま）。
# 新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR38@1 だけに入れる。当てるのは ``resolution.programs.AlsoTargetDamage``
TR38_SET_ID = "CS-KYUURA-PLAY-TR38"
TR38_ADOPTION = ("利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F4 の案 A: 「いしなだれ」は、相手の対戦ポケモンも選べる。別の 10 ダメージとして受ける。"
                 "明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR38_REFERENCES = ("docs/play-convention-tr38-v0.287.md", "docs/play-stop-decision-sheet-v0.280.md")

CHOSEN_ACTIVE_EXTRA_DAMAGE_ID = "PC-CHOSEN-ACTIVE-EXTRA-DAMAGE"

_TR38_CONVENTIONS = (
    Convention(CHOSEN_ACTIVE_EXTRA_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「相手のポケモンを1匹選び、そのポケモンにも、…ダメージ」（「いしなだれ」）は、相手の対戦ポケモンも選べる。選んだら、目安のダメージと別のダメージとして受ける",
               content={"adoption": TR38_ADOPTION,
                        "applies_when": "SLD1 の停止コードで止める、選ぶ要素の確かめ（AlsoTargetDamage.choice_problem）で、相手の対戦ポケモンを選べるかを決めるとき",
                        "identification": "停止コード UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE。カード ID では分けない",
                        "on_apply": {"log": "相手の対戦ポケモンを選んだときだけ、そのダメージの前に convention_applied を 1 回（全員に公開）",
                                     "effect": ("相手の対戦ポケモンを選べる（控えがいなくても）。選んだら、目安のダメージのあとに、別のダメージとして与える（対戦ポケモンへのダメージの経路。"
                                                "弱点・抵抗力に関係なく。受ける側の効果は、別のダメージとしてもう一度はたらく）")},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["控えを選んだときのダメージ", "選んだ対戦ポケモンへのダメージの、ほかの理由の停止（コインの問いなど）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE",), references=TR38_REFERENCES),
)
TR38_MEMBERS = tuple((c.id, c.version) for c in _TR38_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR38_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR38_SET_ID, 1): ConventionSet(TR38_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR37_SET_ID, 1)].members + TR38_MEMBERS,
                                    description=("v0.287 の開発用の部分的な集合: CS-KYUURA-PLAY-TR37@1 の 56 規約と、「いしなだれ」で相手の対戦ポケモンも選べ、別のダメージとして受ける"
                                                 "続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.289（docs/play-convention-tr39-v0.289.md）: こんらん状態のポケモンが、ワザを失敗させる効果（p.309 の手順 4）のコインでワザを失敗したら、こんらんのコイン（手順 5）は
# 投げない（AC6。2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F5）。プレイ用の取り決めで、公式の裁定ではない（AC6 の停止コードは厳密側・
# 既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR39@1 だけに入れる。当てるのは ``resolution.flow._attack_check_failed``
TR39_SET_ID = "CS-KYUURA-PLAY-TR39"
TR39_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F5 の案 A: 手順 4 でワザが失敗したら、こんらんのコインは投げない。"
                 "明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR39_REFERENCES = ("docs/play-convention-tr39-v0.289.md", "docs/play-stop-decision-sheet-v0.280.md")

ATTACK_CHECK_FAILED_NO_CONFUSION_COIN_ID = "PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN"

_TR39_CONVENTIONS = (
    Convention(ATTACK_CHECK_FAILED_NO_CONFUSION_COIN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "こんらん状態のポケモンが、ワザを失敗させる効果（p.309 の手順 4）のコインでワザを失敗したら、こんらんのコイン（手順 5）は投げない",
               content={"adoption": TR39_ADOPTION,
                        "applies_when": "AC6 の停止コードで止める、手順 4 のコインの前（flow._attack_check_failed）で、ワザを使うポケモンがこんらん状態のとき",
                        "identification": "停止コード UNRESOLVED_ATTACK_CHECK_CONFUSION。カード ID では分けない",
                        "on_apply": {"log": "手順 4 のコインが「うら」でワザが失敗したときだけ、attack_failed のあとに convention_applied を 1 回（全員に公開）",
                                     "effect": ("止めずに手順 4 のコインを投げる。「うら」ならワザは失敗し、こんらんのコインは投げない（自分へのダメージもない。ワザは使ったことになり、番は終わる）。"
                                                "「おもて」なら今までどおり手順 5（こんらんのコイン）に進む")},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["2 つ以上の手順 4 の効果（AC13。止める）", "［はんこう］の手順 4（v0.60。こんらんで止めない今の処理）",
                                      "ベイビィポケモンのルールのコインとこんらん（今の処理）", "手順 4 の効果のないこんらんのコイン", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_ATTACK_CHECK_CONFUSION",), references=TR39_REFERENCES),
)
TR39_MEMBERS = tuple((c.id, c.version) for c in _TR39_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR39_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR39_SET_ID, 1): ConventionSet(TR39_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR38_SET_ID, 1)].members + TR39_MEMBERS,
                                    description=("v0.289 の開発用の部分的な集合: CS-KYUURA-PLAY-TR38@1 の 57 規約と、こんらん状態のポケモンが手順 4 でワザを失敗したら、こんらんのコインは"
                                                 "投げない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.290（docs/play-convention-tr40-v0.290.md）: ワザを失敗させうるコイン（こんらん・相手のバトル場のベイビィポケモンのルール・p.309 の手順 4）のあるポケモンが、時点の決まらない
# 「はがしてすてる」・「はがして手札にもどす」ワザを使うとき、はがすのをワザの効果として扱う（コインのあと。コインでワザが失敗したら、はがさない。HC1。2026-12-20 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F7）。プレイ用の取り決めで、公式の裁定ではない（HC1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の
# 部分的な集合 CS-KYUURA-PLAY-TR40@1 だけに入れる。当てるのは ``resolution.programs.discard_timing_check`` と ``resolution.flow._removal_not_done``
TR40_SET_ID = "CS-KYUURA-PLAY-TR40"
TR40_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F7 の案 A: はがすのはワザの効果で、どのコインでもワザが失敗したら、トラッシュしない・"
                 "手札にもどさない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR40_REFERENCES = ("docs/play-convention-tr40-v0.290.md", "docs/play-stop-decision-sheet-v0.280.md")

ENERGY_REMOVAL_AS_ATTACK_EFFECT_ID = "PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT"

_TR40_CONVENTIONS = (
    Convention(ENERGY_REMOVAL_AS_ATTACK_EFFECT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザを失敗させうるコインのあるポケモンが使う、時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザは、はがすのをワザの効果として扱い、コインでワザが失敗したら"
               "はがさない",
               content={"adoption": TR40_ADOPTION,
                        "applies_when": ("HC1 の停止コードで止める、ワザの宣言のあと・コインの前（programs.discard_timing_check）で、時点の決まらない（TIMING_UNRESOLVED）はがす要素を持つ"
                                         "ワザを使うポケモンに、こんらん・相手のバトル場のベイビィポケモンのルール・p.309 の手順 4（すなかけなどの効果・［はんこう］）のコインがあるとき"),
                        "identification": "停止コード UNRESOLVED_DISCARD_ENERGY_TIMING と、要素の時点 TIMING_UNRESOLVED。カード ID では分けない",
                        "on_apply": {"log": ("コインでワザが失敗したとき（attack_failed の reason baby_rule・attack_check・power、こんらんの「うら」のダメージのあと）だけ、"
                                             "convention_applied を 1 回（全員に公開）"),
                                     "effect": ("止めずにコインを投げる。ワザが失敗したら、はがす要素を処理しない（トラッシュしない・手札にもどさない）。失敗しなければ、はがす要素は"
                                                "ほかの要素と同じくワザの効果として処理する（規約の記録はない）")},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["相手のワザとして使うときのはがす要素の不足（copy_problem の HC1 の読み）", "時点の決まっている（TIMING_EFFECT）はがす要素",
                                      "ワザを失敗させうるコインのないとき（今までどおり止めない）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_DISCARD_ENERGY_TIMING",), references=TR40_REFERENCES),
)
TR40_MEMBERS = tuple((c.id, c.version) for c in _TR40_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR40_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR40_SET_ID, 1): ConventionSet(TR40_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR39_SET_ID, 1)].members + TR40_MEMBERS,
                                    description=("v0.290 の開発用の部分的な集合: CS-KYUURA-PLAY-TR39@1 の 58 規約と、時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザで、"
                                                 "はがすのをワザの効果として扱う続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.291（docs/play-convention-tr41-v0.291.md）: キョウ秘伝,変わり身の術の「相手がワザを使う時」の入れ替えと、ワザの要素より先に投げるコイン（ベイビィポケモンのルール・p.309 の
# 手順 4・5・クチバシティジム）では、入れ替えが先で、コインはそのあと（NT1。2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F8）。プレイ用の
# 取り決めで、公式の裁定ではない（NT1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR41@1 だけに入れる。当てるのは
# ``resolution.flow._attack_body`` と ``resolution.flow._after_declaration``
TR41_SET_ID = "CS-KYUURA-PLAY-TR41"
TR41_ADOPTION = ("利用者の決定（2026-12-20。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F8 の案 A: 入れ替えが先。コインはそのあと。明示的に選んだ新しいプレイ用の"
                 "集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR41_REFERENCES = ("docs/play-convention-tr41-v0.291.md", "docs/play-stop-decision-sheet-v0.280.md")

NINJA_TRICK_BEFORE_ATTACK_COINS_ID = "PC-NINJA-TRICK-BEFORE-ATTACK-COINS"

_TR41_CONVENTIONS = (
    Convention(NINJA_TRICK_BEFORE_ATTACK_COINS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "キョウ秘伝,変わり身の術の「相手がワザを使う時」の入れ替えは、ワザの要素より先に投げるコイン（ベイビィポケモンのルール・p.309 の手順 4・5・クチバシティジム）より先に"
               "聞き、コインはそのあとに投げる",
               content={"adoption": TR41_ADOPTION,
                        "applies_when": ("NT1 の停止コードで止める、ワザの宣言のあと（flow._attack_body）で、ワザを受ける側のバトル場のポケモンに使える変わり身の術があり、ワザの要素より"
                                         "先に投げるコイン・［XXXXX］のコイン・入れ替えでバトル場に出うるベイビィポケモンのどれかがあるとき"),
                        "identification": "停止コード UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER。カード ID では分けない",
                        "on_apply": {"log": "ワザの宣言のあと、入れ替えの決定の前に convention_applied を 1 回（全員に公開）",
                                     "effect": ("止めずに、変わり身の術の持ち主に入れ替えるかを聞く（決定 NINJA_TRICK。続きの情報の before_coins）。答えのあと、入れ替えたあとの相手の"
                                                "バトル場で、ベイビィポケモンのルールのコイン・手順 4・5・クチバシティジムのコインを投げ、ワザの要素を処理する（入れ替えは聞き直さない）。"
                                                "ワザがコインで失敗しても、入れ替えは取り消さない")},
                        "record": ["player", "source", "pokemon_id"],
                        "unchanged": ["［XXXXX］のコインとワザの要素より先に投げるコインの順番（XP1。止める）", "コインのないときの入れ替え（ワザの要素の前。今の処理）",
                                      "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER",), references=TR41_REFERENCES),
)
TR41_MEMBERS = tuple((c.id, c.version) for c in _TR41_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR41_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR41_SET_ID, 1): ConventionSet(TR41_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR40_SET_ID, 1)].members + TR41_MEMBERS,
                                    description=("v0.291 の開発用の部分的な集合: CS-KYUURA-PLAY-TR40@1 の 59 規約と、変わり身の術の入れ替えを、ワザの要素より先に投げるコインの前に聞く"
                                                 "続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.292（docs/play-convention-tr42-v0.292.md）: キョウ秘伝,変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどす効果では、変わり身の術も
# いっしょにもどす（「バトル場をはなれた時、このカードをトラッシュする」ははたらかせない。NT2。2026-12-21 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の
# F9）。プレイ用の取り決めで、公式の裁定ではない（NT2 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR42@1 だけに入れる。
# 当てるのは ``zones._ninja_trick_guard``・``zones._ninja_trick_record``・``resolution.programs.ninja_trick_leave_question``・セキチクシティジムの選べるもの
TR42_SET_ID = "CS-KYUURA-PLAY-TR42"
TR42_ADOPTION = ("利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F9 の案 A: 変わり身の術も、ポケモンといっしょにもどす。明示的に選んだ新しい"
                 "プレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR42_REFERENCES = ("docs/play-convention-tr42-v0.292.md", "docs/play-stop-decision-sheet-v0.280.md")

NINJA_TRICK_RETURNS_WITH_POKEMON_ID = "PC-NINJA-TRICK-RETURNS-WITH-POKEMON"

_TR42_CONVENTIONS = (
    Convention(NINJA_TRICK_RETURNS_WITH_POKEMON_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "キョウ秘伝,変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどす効果では、変わり身の術も、ほかのついているカードと同じく"
               "いっしょにもどす（「バトル場をはなれた時、このカードをトラッシュする」ははたらかせない）",
               content={"adoption": TR42_ADOPTION,
                        "applies_when": ("NT2 の停止コードで止める、変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどすとき（ワザ・特殊能力・トレーナー・"
                                         "スタジアムの効果。zones.return_in_play_to_deck・return_in_play_to_hand）"),
                        "identification": "停止コード UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON。カード ID では分けない",
                        "on_apply": {"log": "もどすログ（return_in_play_to_deck・return_in_play_to_hand）の直前に convention_applied を 1 回（全員に公開）",
                                     "effect": ("止めずに、変わり身の術を、ポケモン・ほかのついているカードといっしょに、ポケモンの持ち主の山札・手札にもどす（ログの trainers に入る）。"
                                                "変わり身の術をトラッシュしない（discard_attached_trainer のログはない）。セキチクシティジムでは、変わり身の術がついたポケモンも選べる")},
                        "record": ["player", "pokemon_id", "cards"],
                        "unchanged": ["バトル場からベンチにもどる（にげる・入れ替え）ときのトラッシュ（今の処理）", "きぜつのときのトラッシュ（今の処理）",
                                      "「バトル場をはなれられない」の停止（AL2）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON",), references=TR42_REFERENCES),
)
TR42_MEMBERS = tuple((c.id, c.version) for c in _TR42_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR42_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR42_SET_ID, 1): ConventionSet(TR42_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR41_SET_ID, 1)].members + TR42_MEMBERS,
                                    description=("v0.292 の開発用の部分的な集合: CS-KYUURA-PLAY-TR41@1 の 60 規約と、変わり身の術がついたポケモンを山札・手札にもどすとき、変わり身の術も"
                                                 "いっしょにもどす続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.293（docs/play-convention-tr43-v0.293.md）: フラッシュでおもてにした山札のカードを、いちばん上として見えないまま手札へ移す処理（上から 2 枚以上をまとめて引く・取る、山札の途中から
# 取る）では、移すおもてのカードを相手にも見えるものとして進める（FU3。2026-12-21 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F11）。プレイ用の取り決めで、
# 公式の裁定ではない（FU3 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR43@1 だけに入れる。
# 当てるのは ``faceup.require_draw_through_face_up``・``faceup.command_problem``（決定への答えの HALTED・クイズの使う前の確かめもこれを使う）・``faceup.settle``（記録と公開のログ）
TR43_SET_ID = "CS-KYUURA-PLAY-TR43"
TR43_ADOPTION = ("利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F11 の案 A: 山札から移すおもてのカードは、相手にも見えるものとして進める。明示的に"
                 "選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR43_REFERENCES = ("docs/play-convention-tr43-v0.293.md", "docs/play-stop-decision-sheet-v0.280.md")

FACE_UP_TAKE_SHOWN_ID = "PC-FACE-UP-DECK-TAKE-SHOWN"

_TR43_CONVENTIONS = (
    Convention(FACE_UP_TAKE_SHOWN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "フラッシュでおもてにした山札のカードを、いちばん上として見えないまま手札へ移す処理（上から 2 枚以上をまとめて引く・取る、山札の途中から取る）では、移すおもての"
               "カードは相手にも見えるものとして進める",
               content={"adoption": TR43_ADOPTION,
                        "applies_when": ("FU3 の停止コードで止める、いちばん上より下のおもてのカードを、見せずに手札へ移すとき（引く前の確かめ faceup.require_draw_through_face_up、"
                                         "コマンドのあとの確かめ faceup.command_problem。決定への答えのどれでも当たるときの HALTED、クイズ・カードめくりゲームの使う前の確かめをふくむ）"),
                        "identification": "停止コード UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE の 3 つの事例（draw・decision-halt・quiz-precheck）。カード ID では分けない",
                        "on_apply": {"log": ("コマンドの終わりに、持ち主・事例ごとに convention_applied を 1 回（全員に公開。事例は、上のカードもすべて同じコマンドで山札をはなれたなら draw、"
                                             "上のカードが山札に残るなら decision-halt）、すぐあとに face_up_deck_taken（全員に公開。持ち主・移したカードの uid・カードの id）"),
                                     "effect": ("止めずに、カードを手札へ移す。移したおもてのカードは、相手・観戦者にも見えたものとしてログに書く。いちばん上だったカード・見せてから"
                                                "手札に加えたカード・公開の場所へ移したカードは、今までどおり（記録を書かない）")},
                        "record": ["player", "cards"],
                        "unchanged": ["おもてのカードを確かめる要求の停止（FU2）", "上に置く（FU4）・見てもどす（FU5）・サイドなどへ移す（FU6）の停止", "フラッシュの枚数の停止（FU1）",
                                      "エンジンの未対応の経路（UNSUPPORTED_FACE_UP_DECK_PATH）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#draw", "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#decision-halt", "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#quiz-precheck"),
               references=TR43_REFERENCES),
)
TR43_MEMBERS = tuple((c.id, c.version) for c in _TR43_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR43_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR43_SET_ID, 1): ConventionSet(TR43_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR42_SET_ID, 1)].members + TR43_MEMBERS,
                                    description=("v0.293 の開発用の部分的な集合: CS-KYUURA-PLAY-TR42@1 の 61 規約と、フラッシュでおもてにした山札のカードを見えないまま手札へ移すとき、"
                                                 "相手にも見えるものとして進める続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.294（docs/play-convention-tr44-v0.294.md）: きあいのハチマキのコインは、相手のワザのダメージで残りHPがなくなった時点で投げる（v0.203 の読み方を、同じワザのあとの処理の全体に
# 広げる。FB1。2026-12-21 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 のうち、きあいのハチマキの部分）。プレイ用の取り決めで、公式の裁定ではない
# （FB1 の停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR44@1 だけに入れる。当てるのは ``resolution.kernel.focus_band_timing`` の 3 つの経路
TR44_SET_ID = "CS-KYUURA-PLAY-TR44"
TR44_ADOPTION = ("利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1: ［ときわたり］・きあいのハチマキのコインは、残りHPがなくなった時点で"
                 "投げる。この集合はきあいのハチマキの部分。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR44_REFERENCES = ("docs/play-convention-tr44-v0.294.md", "docs/play-stop-decision-sheet-v0.280.md", "docs/focus-band-paralysis-coin-v0.203.md")

FOCUS_BAND_AT_HP_ZERO_ID = "PC-FOCUS-BAND-COIN-AT-HP-ZERO"

_TR44_CONVENTIONS = (
    Convention(FOCUS_BAND_AT_HP_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "きあいのハチマキの「相手のワザによるダメージで、…残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる。「おもて」なら残りHP 10 で、同じワザの"
               "あとの処理を受ける。「うら」なら HP 以上のままで、あとの効果は与えない",
               content={"adoption": TR44_ADOPTION,
                        "applies_when": ("FB1 の停止コードで止める箇所のうち、HP を変える前に止める 3 つの経路（HP 以上になったポケモンが同じワザの要素の対象になる・さらにダメージを受ける・"
                                         "ダメージを与えたポケモンとして効果を受ける）"),
                        "identification": "停止コード UNRESOLVED_FOCUS_BAND_TIMING の経路 attack_element_target・later_damage・damage_source_effect。カード ID では分けない",
                        "paths": ["attack_element_target", "later_damage", "damage_source_effect"],
                        "on_apply": {"log": "規約を当てた記録（ハチマキのポケモンの持ち主・場の番号）。すぐあとにハチマキのコイン（v0.203 と同じ focus_band のログ）",
                                     "effect": ("止めずに、その時点できあいのハチマキのコインを投げる（v0.203 の kernel.focus_band_now と同じ処理）。「おもて」なら残りHP 10 にして"
                                                "ハチマキをトラッシュし、同じワザのあとの処理（要素・ダメージ・効果）を受ける。「うら」なら HP 以上のままで、あとの効果は与えない"
                                                "（処理の対象がなくなった扱い）。このワザのきぜつの判定の窓では投げ直さない"),
                                     "order": "コインは、同じワザのあとの処理がこのポケモンに当たる直前（今までの停止の位置）に投げる"},
                        "record": ["player", "pokemon_id"],
                        "unchanged": ["HP 以上になったあとのダメージカウンター（のせたあとに確かめるので止める）", "［ときわたり］（TW1・TW2）・こらえる・こうてつか（KS1）",
                                      "v0.203 のマヒのコインの場面（どの集合でも同じ）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_FOCUS_BAND_TIMING",), references=TR44_REFERENCES),
)
TR44_MEMBERS = tuple((c.id, c.version) for c in _TR44_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR44_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR44_SET_ID, 1): ConventionSet(TR44_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR43_SET_ID, 1)].members + TR44_MEMBERS,
                                    description=("v0.294 の開発用の部分的な集合: CS-KYUURA-PLAY-TR43@1 の 62 規約と、きあいのハチマキのコインを残りHPがなくなった時点で投げる続行規約 1 件。"
                                                 "続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.295（docs/play-convention-tr45-v0.295.md）: ［ときわたり］のコインは、相手のワザのダメージで残りHPがなくなった時点で投げる（TW1。2026-12-21 の利用者の決定。決定用の一覧
# docs/play-stop-decision-sheet-v0.280.md の F2 のうち、［ときわたり］の部分）。プレイ用の取り決めで、公式の裁定ではない（TW1 の停止コードは厳密側・既存の集合で active のまま）。
# 新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR45@1 だけに入れる。当てるのは ``resolution.kernel.time_travel_timing`` のワザの要素の対象の経路
TR45_SET_ID = "CS-KYUURA-PLAY-TR45"
TR45_ADOPTION = ("利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1: ［ときわたり］・きあいのハチマキのコインは、残りHPがなくなった時点で"
                 "投げる。この集合は［ときわたり］の部分。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない")
TR45_REFERENCES = ("docs/play-convention-tr45-v0.295.md", "docs/play-stop-decision-sheet-v0.280.md", "docs/retreat-return-active-powers-v0.117.md")

TIME_TRAVEL_AT_HP_ZERO_ID = "PC-TIME-TRAVEL-COIN-AT-HP-ZERO"

_TR45_CONVENTIONS = (
    Convention(TIME_TRAVEL_AT_HP_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ときわたり］の「相手のワザのダメージで残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる。「おもて」ならその時点で山札にもどり、同じワザの"
               "あとの効果は（対象がいないので）与えない。「うら」なら HP 以上のままで、あとの効果は与えない",
               content={"adoption": TR45_ADOPTION,
                        "applies_when": "TW1 の停止コードで止める箇所のうち、HP 以上になったポケモンが同じワザの要素の対象になる経路",
                        "identification": "停止コード UNRESOLVED_TIME_TRAVEL_TIMING の経路 attack_element_target。カード ID では分けない",
                        "paths": ["attack_element_target"],
                        "on_apply": {"log": "規約を当てた記録（［ときわたり］のポケモンの持ち主・場の番号）。すぐあとに［ときわたり］のコイン（v0.117 と同じ time_travel のログ）",
                                     "effect": ("止めずに、きぜつの判定の窓と同じ確かめ（TW2・持ち主の番・［ずらかる］は止める）のあと、その時点で［ときわたり］のコインを投げる"
                                                "（v0.117 と同じ処理）。「おもて」なら山札にもどして山札を切り、このワザの残りの要素の対象はいない。「うら」なら HP 以上のままで、"
                                                "その要素は与えない（処理の対象がなくなった扱い）。この番のきぜつの判定の窓では投げ直さない"),
                                     "order": "コインは、同じワザのあとの要素がこのポケモンに当たる直前（今までの停止の位置）に投げる"},
                        "record": ["player", "pokemon_id"],
                        "unchanged": ["さらにダメージを受ける・ダメージを与えたポケモンとして効果を受ける・ダメージカウンター・トレーナーのどく・［にげこむ］の経路（止める）",
                                      "持ち主の番の返す効果のダメージ・［ずらかる］（TW1）・ほかのきぜつの判定の効果と重なる場面（TW2）", "厳密側・既存の集合の停止"]},
               scenes=("UNRESOLVED_TIME_TRAVEL_TIMING",), references=TR45_REFERENCES),
)
TR45_MEMBERS = tuple((c.id, c.version) for c in _TR45_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR45_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR45_SET_ID, 1): ConventionSet(TR45_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR44_SET_ID, 1)].members + TR45_MEMBERS,
                                    description=("v0.295 の開発用の部分的な集合: CS-KYUURA-PLAY-TR44@1 の 63 規約と、［ときわたり］のコインを残りHPがなくなった時点で投げる続行規約 1 件。"
                                                 "続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）")),
})

# v0.323（docs/play-convention-tr46-v0.323.md）: 写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつは、相手のきぜつと同時に判定する。きぜつのあとの交代で出して変身したポケモンのきぜつは、出したすぐあとに判定する（TK1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR46@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.273 の PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1（ワザの処理の終わりの解除の箇所）を、その箇所と新しい 2 つの経路を持つこの規約に入れかえる
TR46_SET_ID = "CS-KYUURA-PLAY-TR46"
TR46_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H1 の案 A: 写したワザで相手をきぜつさせて姿がもどったメタモンのきぜつは、相手のきぜつと同時に判定する。交代で出したメタモンのきぜつは、バトル場に出たすぐあとに、別のきぜつとして判定する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR46_REFERENCES = ('docs/play-convention-tr46-v0.323.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/play-convention-tr26-v0.273.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORM_CHANGE_KNOCKOUT_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT"

_TR46_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンのきぜつは、ワザの処理の終わりなら、そのワザのきぜつといっしょに判定する。変身のもとがそのワザできぜつしたためなら、そのきぜつと同時に「きぜつ」する。きぜつのあとの交代でバトル場に出て変身したためなら、出たすぐあとに、別の「きぜつ」として判定する",
               content={'adoption': TR46_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、ワザの処理の終わりの解除（v0.273 と同じ）と、paths の 2 つの経路。どれも、HP がのっているダメージ以下になる向きだけ',
                        'attack_end_release': 'PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1 と同じ箇所・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['source_knocked_out', 'promoted'],
                        'path_meanings': {'source_knocked_out': 'ワザのあとのきぜつの処理で、変身のもとのポケモンが場をはなれるため、姿がもどる（変わる）', 'promoted': 'きぜつのあとの交代（ベンチからバトル場に出す決定）で出したポケモンが、変身の姿になる'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'source_knocked_out': 'そのワザのきぜつの処理に、姿がもどったポケモンを加える（同時のきぜつ。サイドを取る順番・勝ち負けは、今までの同時のきぜつの処理）',
                                     'promoted': '出したすぐあと（［まきびし］などの反応のあと）に、そのポケモンだけを「きぜつ」させる（サイド・勝ち負け・交代は、今までのきぜつの処理。ログの timing は transform）',
                                     'log': '規約を当てた記録のあとに「きぜつ」'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['HP がのっているダメージ以下でなくなる向き',
                                      '相手が交代で出したポケモンのために、自分の変身の姿が変わる場面',
                                      '両方のプレイヤーの交代が残っているあいだに出したポケモン',
                                      '特殊能力・トレーナー・スタジアムの処理の終わり、ポケモンチェック、入れ替えの先読み',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER", 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR46_REFERENCES),
)
TR46_MEMBERS = tuple((c.id, c.version) for c in _TR46_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR46_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR46_SET_ID, 1): ConventionSet(TR46_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR45_SET_ID, 1)].members if m != ("PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER", 1)) + TR46_MEMBERS,
                                    description="v0.323 の開発用の部分的な集合: CS-KYUURA-PLAY-TR45@1 の 64 規約のうち、PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT@1 に入れかえた 64 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.324（docs/play-convention-tr47-v0.324.md）: 「やみのはどう」・「モクモク」の効果の間に場に出た・進化したポケモンの特殊能力も止まる（DW1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR47@1 だけに入れる。
TR47_SET_ID = "CS-KYUURA-PLAY-TR47"
TR47_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H6 の案 A: あとから場に出た・進化したポケモンの特殊能力も止まる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR47_REFERENCES = ('docs/play-convention-tr47-v0.324.md', 'docs/play-stop-decision-sheet-v0.322.md', 'docs/power-suppression-lasting-locks-v0.92.md')

FIELD_SUPPRESSION_NEW_POKEMON_ID = "PC-FIELD-SUPPRESSION-NEW-POKEMON"

_TR47_CONVENTIONS = (
    Convention(FIELD_SUPPRESSION_NEW_POKEMON_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「おたがいの場にいるすべてのポケモンは、特殊能力を使うことができず、その力も消える」という、期間のあるワザの効果（やみのはどう・モクモク）は、その期間に場に出た・進化したポケモンにも当たる",
               content={'adoption': TR47_ADOPTION,
                        'applies_when': 'DW1 の停止コードで止める場面のうち、効果の間に、特殊能力を持つポケモンを場に出す・特殊能力を持つカードに進化させる経路',
                        'paths': ['enter', 'evolve'],
                        'path_meanings': {'enter': '手札・山札・トラッシュなどから、特殊能力を持つポケモンを場に出す', 'evolve': '特殊能力を持つカードに進化させる（手札・山札から重ねる）'},
                        'identification': '停止コード UNRESOLVED_DARK_WAVE_NEW_POKEMON の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、場に出す・進化させる。そのポケモンの特殊能力は、効果が終わるまで使えず、力も消えている（場に出たときに使う特殊能力の機会もない）。効果が終われば、もどる',
                                     'log': '規約を当てた記録（カードの持ち主・カード・経路）のあとに、場に出す・進化のログ'},
                        'record': ['player', 'card', 'element'],
                        'unchanged': ['退化して特殊能力を持つカードがいちばん上になる場面', 'まきちらせ!ベトベトガス（GG1）・ふしぎなガス（MG1）', '相手のワザの効果を受けないポケモン（DW2）・このワザできぜつするポケモン（DW3）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_DARK_WAVE_NEW_POKEMON',), references=TR47_REFERENCES),
)
TR47_MEMBERS = tuple((c.id, c.version) for c in _TR47_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR47_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR47_SET_ID, 1): ConventionSet(TR47_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR46_SET_ID, 1)].members + TR47_MEMBERS,
                                    description="v0.324 の開発用の部分的な集合: CS-KYUURA-PLAY-TR46@1 の 64 規約と、場の特殊能力を止めるワザの効果の間に場に出た・進化したポケモンの特殊能力も止まる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.326（docs/play-convention-tr48-v0.326.md）: 相手のワザの途中で残りHPが「10」になったら、［ずらかる］はその時点ではたらく（SC1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR48@1 だけに入れる。
TR48_SET_ID = "CS-KYUURA-PLAY-TR48"
TR48_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H7 の案 A: 残りHPが「10」になった時点（ダメージのすぐあと）ではたらく。相手がいなくなった処理は行わず、自分への処理は行う。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR48_REFERENCES = ('docs/play-convention-tr48-v0.326.md', 'docs/play-stop-decision-sheet-v0.322.md', 'docs/reactive-powers-trainer-damage-v0.61.md')

SCRAM_AT_REMAINING_HP_ID = "PC-SCRAM-AT-REMAINING-HP"

_TR48_CONVENTIONS = (
    Convention(SCRAM_AT_REMAINING_HP_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ずらかる］の「残りHPが「10」になった時、必ずはたらく」は、相手のワザの途中なら、そのダメージの処理のすぐあとにはたらく。ワザの残りの処理のうち、山札にもどったポケモンへのものは、対象がいないので行わない。ワザを使ったポケモンへのものは行う",
               content={'adoption': TR48_ADOPTION,
                        'applies_when': 'SC1 の停止コードで止める場面のうち、相手のワザのダメージの処理のあとに、そのポケモン 1 匹の残りHPがちょうど「10」で力がはたらいていて、ワザの残りの要素がある経路',
                        'identification': '停止コード UNRESOLVED_SCRAM_TIMING の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、その時点で山札にもどす（v0.61 と同じ処理）。残りの要素では、そのポケモンは対象がいない扱い（効果を与えず、それを決めるコインも投げない。新しく出るポケモンにも当てない）',
                                     'log': '規約を当てた記録（もどるポケモンの持ち主・場の番号・ワザ）のあとに、［ずらかる］のログ'},
                        'record': ['player', 'pokemon_id', 'source'],
                        'unchanged': ['残りHPが「10」を通りすぎて変わる場面',
                                      '2 匹以上が同時にもどる場面',
                                      'ワザを使ったポケモン自身がもどり、ワザの残りの要素がある場面',
                                      'ポケモンチェック・［おとしあな］など、ワザの外の場面',
                                      '力がもどった場面（SC2）・バトル場をはなれられない場面（AL3）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SCRAM_TIMING#command',), references=TR48_REFERENCES),
)
TR48_MEMBERS = tuple((c.id, c.version) for c in _TR48_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR48_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR48_SET_ID, 1): ConventionSet(TR48_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR47_SET_ID, 1)].members + TR48_MEMBERS,
                                    description="v0.326 の開発用の部分的な集合: CS-KYUURA-PLAY-TR47@1 の 65 規約と、［ずらかる］を、相手のワザの途中で残りHPが「10」になった時点ではたらかせる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.328（docs/play-convention-tr49-v0.328.md）: ダメージを受けないポケモンを選んだときも、そのダメージを決めるコインは説明どおり投げる（v0.4b。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR49@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.269 の PC-PREVENTED-COIN-DAMAGE-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR49_SET_ID = "CS-KYUURA-PLAY-TR49"
TR49_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H2 の案 A: 控えを選び、コインを投げる。結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR49_REFERENCES = ('docs/play-convention-tr49-v0.328.md', 'docs/play-stop-decision-sheet-v0.322.md', 'docs/play-convention-tr22-v0.269.md')

NULLIFIED_DAMAGE_COIN_FLIPPED_ID = "PC-NULLIFIED-DAMAGE-COIN-FLIPPED"

_TR49_CONVENTIONS = (
    Convention(NULLIFIED_DAMAGE_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ダメージを受けないポケモンへのダメージの量だけを決めるコインは、説明どおり投げる。先に選んだ 1 匹へのダメージだけを決めるコインも同じ。結果は使わない（ダメージは無効のまま）",
               content={'adoption': TR49_ADOPTION,
                        'applies_when': 'v0.4b の停止コードで止める箇所のうち、v0.269 の 2 つの確かめ（ワザ全体のコインなどの前・ダメージの要素のコインの前）と、paths の経路',
                        'earlier_sites': 'PC-PREVENTED-COIN-DAMAGE-FLIPPED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['chosen_target'],
                        'path_meanings': {'chosen_target': 'ワザを使ったプレイヤーなどが先に選んだ 1 匹が、ダメージの要素を無効にする状態で、そのあとのコインが、その 1 匹へのダメージだけを決める'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'choice': 'ダメージを受けないポケモンも選べる',
                                     'coin': '説明どおりのプレイヤーが、説明どおりの枚数',
                                     'result': '使わない（ダメージを無効にする状態が、コインで決まったダメージを無効にする）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・処理しているワザ・ダメージを受けないポケモンの場の番号）のあとにコイン'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['コインを投げてから選ぶワザで、選べるどのポケモンもダメージを受けない場面',
                                      '控えへ続けて投げるコイン・配るダメージ・場のポケモンへのダメージ・ワザといっしょに使う特殊能力のコイン',
                                      '「とうめい」で受けないと決まったあとのコイン（T19b）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-PREVENTED-COIN-DAMAGE-FLIPPED", 1),),
               scenes=('UNRESOLVED_PREVENTED_COIN_DAMAGE',), references=TR49_REFERENCES),
)
TR49_MEMBERS = tuple((c.id, c.version) for c in _TR49_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR49_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR49_SET_ID, 1): ConventionSet(TR49_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR48_SET_ID, 1)].members if m != ("PC-PREVENTED-COIN-DAMAGE-FLIPPED", 1)) + TR49_MEMBERS,
                                    description="v0.328 の開発用の部分的な集合: CS-KYUURA-PLAY-TR48@1 の 66 規約のうち、PC-PREVENTED-COIN-DAMAGE-FLIPPED@1 を、その箇所と新しい経路を持つ PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 に入れかえた 66 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.329（docs/play-convention-tr50-v0.329.md）: ワザを使うときにコインを投げる効果を 2 つ以上受けていたら、効果ごとに 1 枚ずつ、受けた順に投げる（AC13。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR50@1 だけに入れる。
TR50_SET_ID = "CS-KYUURA-PLAY-TR50"
TR50_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H8 の案 A: 効果ごとに 1 枚ずつ、受けた順に投げる。1 枚でも「うら」ならワザは失敗し、残りのコインは投げない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR50_REFERENCES = ('docs/play-convention-tr50-v0.329.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/sand-attack-retreat-lock-v0.36.md',
 'docs/conditional-damage-energy-v0.45.md',
 'docs/play-convention-tr39-v0.289.md')

ATTACK_CHECKS_ONE_COIN_EACH_ID = "PC-ATTACK-CHECKS-ONE-COIN-EACH"

_TR50_CONVENTIONS = (
    Convention(ATTACK_CHECKS_ONE_COIN_EACH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「ワザを使うときにコインを投げ、「うら」ならワザは失敗する」という効果（p.309 の手順 4）を、ワザで 2 つ以上受けているポケモンは、効果ごとに 1 枚ずつ、受けた順に投げる。どれかが「うら」なら、そこでワザは失敗し、残りの効果のコインは投げない。すべて「おもて」なら次の手順に進む",
               content={'adoption': TR50_ADOPTION,
                        'applies_when': 'AC13 の停止コードで止める場面のうち、受けている効果が、どれもワザで受けた手順 4 の効果のとき',
                        'identification': '停止コード UNRESOLVED_MULTIPLE_ATTACK_CHECKS の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使うプレイヤーが、効果ごとに 1 枚（1 つのときと同じコイン・同じログ）',
                                     'order': '受けた順',
                                     'failure': '最初の「うら」でワザは失敗する。残りの効果のコインは投げず、「1回できえる」と書く効果も、コインを投げていなければ消えない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・ポケモンの場の番号・効果の数）を、最初のコインの前に 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'available'],
                        'unchanged': ['相手の特殊能力の［はんこう］と重なる場面', '効果が 1 つの場面', 'こんらんのコインとの関係（AC6 の規約のとおり）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_MULTIPLE_ATTACK_CHECKS',), references=TR50_REFERENCES),
)
TR50_MEMBERS = tuple((c.id, c.version) for c in _TR50_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR50_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR50_SET_ID, 1): ConventionSet(TR50_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR49_SET_ID, 1)].members + TR50_MEMBERS,
                                    description="v0.329 の開発用の部分的な集合: CS-KYUURA-PLAY-TR49@1 の 66 規約と、ワザを使うときのコインを、受けた効果ごとに 1 枚ずつ投げる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.330（docs/play-convention-tr51-v0.330.md）: ［へんしん］のメタモンのエネルギーは、必要なエネルギーに無色がまじるワザの「多いエネルギー」でも、どの色としても数える（TE1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR51@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.275 の PC-TRANSFORM-ENERGY-ANY-COLOR@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR51_SET_ID = "CS-KYUURA-PLAY-TR51"
TR51_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H3 の案 A: この要素にも広げる（ついているエネルギーを、どの色としても数える）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR51_REFERENCES = ('docs/play-convention-tr51-v0.330.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/play-convention-tr28-v0.275.md',
 'docs/play-convention-tr15-v0.262.md')

TRANSFORM_ENERGY_ANY_COLOR_EXTENDED_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED"

_TR51_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_EXTENDED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・トラッシュするときも、どの色としても扱う。必要なエネルギーに無色がまじるワザの、多い「○」エネルギーの数も同じ",
               content={'adoption': TR51_ADOPTION,
                        'applies_when': 'TE1 の停止コードで止める箇所のうち、v0.275 の 2 つの要素と、paths の経路。どれも、ついているカードがすべて基本エネルギーカードで、「○」が色の範囲のどの読み方（8 色・6 色）にも入っているとき',
                        'earlier_sites': 'PC-TRANSFORM-ENERGY-ANY-COLOR@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage_mixed'],
                        'path_meanings': {'extra_energy_damage_mixed': '必要なエネルギーに無色がまじるワザで、「必要なエネルギーよりも多い「○」エネルギー」を数えて追加のダメージを決める要素'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT。カード ID では分けない',
                        'on_apply': {'effect': 'ついているエネルギーをすべて「○」として数える。無色のぶんは、今までの数え方（読み方で変わるなら HC4 と、その規約）のまま',
                                     'log': 'v0.275 と同じ項目（element は extra_energy_damage_mixed）。同じワザの同じ要素は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['TE1 のほかの箇所（ついている「○」エネルギーの数ぶんコインを投げるなど）', '特殊エネルギーがついているとき（TE2）', '［すごいへんしん］（SV5）', '色の範囲の読み方で変わる色（TC1）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-ENERGY-ANY-COLOR", 1),),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT',), references=TR51_REFERENCES),
)
TR51_MEMBERS = tuple((c.id, c.version) for c in _TR51_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR51_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR51_SET_ID, 1): ConventionSet(TR51_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR50_SET_ID, 1)].members if m != ("PC-TRANSFORM-ENERGY-ANY-COLOR", 1)) + TR51_MEMBERS,
                                    description="v0.330 の開発用の部分的な集合: CS-KYUURA-PLAY-TR50@1 の 67 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 に入れかえた 67 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.331（docs/play-convention-tr52-v0.331.md）: オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・ワザを使うときのコインの効果も、1 度だけ与える（OM1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR52@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.278 の PC-MIRROR-MOVE-REFLECT-ONCE@1（ねむり・こんらん）を、その場面と新しい 3 つの経路を持つこの規約に入れかえる
TR52_SET_ID = "CS-KYUURA-PLAY-TR52"
TR52_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H4 の案 A: 3 つとも、受けたものを 1 度だけ与える。与えた効果は、もとの効果と同じ長さだけ続く。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR52_REFERENCES = ('docs/play-convention-tr52-v0.331.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/play-convention-tr31-v0.278.md',
 'docs/history-attacks-v0.62.md')

MIRROR_MOVE_REFLECT_ONCE_EXTENDED_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED"

_TR52_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_EXTENDED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けたねむり・こんらん・どく・「にげる」の禁止・ワザを使うときのコインの効果のうち、受けた 1 つを、1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く",
               content={'adoption': TR52_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、前の相手の番に相手のワザで受けた続く効果が、ねむり・こんらん（v0.278 と同じ）か、paths のどれか 1 つだけのとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check'],
                        'path_meanings': {'poison': 'どく（どくのダメージの量は、受けたワザの説明どおり）',
                                          'retreat_lock': '次の相手の番の「にげる」の禁止',
                                          'attack_check': 'ワザを使うときにコインを投げ、「うら」ならワザは失敗する効果（「1回できえる」・「それ以後」は、受けたワザの説明どおり）'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、受けた効果を 1 度だけ与える（もとのワザのコインは投げない）。はたらく番は、「オウムがえし」を使った番から数える',
                                     'log': 'v0.278 と同じ項目（element は与える効果の種類）のあとに、与えるものの記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面', 'ほかの続く効果（ワザの禁止・ダメージを減らす・弱点や抵抗力を変える・特殊能力を止める など）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-MIRROR-MOVE-REFLECT-ONCE", 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR52_REFERENCES),
)
TR52_MEMBERS = tuple((c.id, c.version) for c in _TR52_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR52_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR52_SET_ID, 1): ConventionSet(TR52_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR51_SET_ID, 1)].members if m != ("PC-MIRROR-MOVE-REFLECT-ONCE", 1)) + TR52_MEMBERS,
                                    description="v0.331 の開発用の部分的な集合: CS-KYUURA-PLAY-TR51@1 の 67 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 に入れかえた 67 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.332（docs/play-convention-tr53-v0.332.md）: 「きぜつ」しない効果（こらえる・こうてつか）は、残りHPがなくなった時点で残りHPを「10」にする（KS1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H9）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR53@1 だけに入れる。
TR53_SET_ID = "CS-KYUURA-PLAY-TR53"
TR53_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H9 の案 A: 残りHPがなくなった時点で「10」にする。ワザの残りの効果は、残りHP「10」のポケモンが受ける。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR53_REFERENCES = ('docs/play-convention-tr53-v0.332.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/endure-armor-up-v0.110.md',
 'docs/play-convention-tr44-v0.294.md')

KO_SURVIVAL_AT_HP_ZERO_ID = "PC-KO-SURVIVAL-AT-HP-ZERO"

_TR53_CONVENTIONS = (
    Convention(KO_SURVIVAL_AT_HP_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「ワザによるダメージで残りHPがなくなっても「きぜつ」しない。その場合、残りHPは「10」になる」という効果は、残りHPがなくなった時点ではたらく。同じワザのダメージ以外の効果は、残りHPが「10」のポケモンが受ける",
               content={'adoption': TR53_ADOPTION,
                        'applies_when': 'KS1 の停止コードで止める場面のうち、このワザのダメージで残りHPがなくなったポケモンが、同じワザの要素の対象になる経路',
                        'paths': ['attack_element_target'],
                        'path_meanings': {'attack_element_target': 'HP 以上になったあとに、同じワザの要素（特殊状態・続く効果・入れ替えなど）の対象になる'},
                        'identification': '停止コード UNRESOLVED_KO_SURVIVAL_TIMING の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '要素がそのポケモンに当たる直前に、残りHPを「10」にする（v0.110 と同じ処理）。そのあと、要素は残りHP「10」のポケモンに当たる',
                                     'log': '規約を当てた記録（ポケモンの持ち主・場の番号）のすぐあとに knockout_survived'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['残りHPがなくなったあとに、範囲の違うダメージ・ダメージカウンター・トレーナーのどくを受ける場面、［にげこむ］',
                                      '同じきぜつの判定ではたらくほかの効果と重なる場面（KS2・TW2）・［ずらかる］',
                                      '残りの要素がそのポケモンに当たらないワザ（今までどおり、ワザのあとのきぜつの判定で「10」にする）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_KO_SURVIVAL_TIMING',), references=TR53_REFERENCES),
)
TR53_MEMBERS = tuple((c.id, c.version) for c in _TR53_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR53_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR53_SET_ID, 1): ConventionSet(TR53_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR52_SET_ID, 1)].members + TR53_MEMBERS,
                                    description="v0.332 の開発用の部分的な集合: CS-KYUURA-PLAY-TR52@1 の 67 規約と、「きぜつ」しない効果を、残りHPがなくなった時点ではたらかせる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.333（docs/play-convention-tr54-v0.333.md）: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーカードとして数える・選べる（RB1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H10）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR54@1 だけに入れる。
TR54_SET_ID = "CS-KYUURA-PLAY-TR54"
TR54_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H10 の案 A: 「雷」エネルギーカードとして数える・選べる（範囲は、ワザを使うポケモンについているカードを数える・選ぶワザ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR54_REFERENCES = ('docs/play-convention-tr54-v0.333.md', 'docs/play-stop-decision-sheet-v0.322.md', 'docs/hydro-pump-rainbow-rules-v10-v0.200.md')

RAINBOW_AS_TYPED_OWN_CARD_ID = "PC-RAINBOW-AS-TYPED-OWN-CARD"

_TR54_CONVENTIONS = (
    Convention(RAINBOW_AS_TYPED_OWN_CARD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの説明が、ワザを使うポケモンについている「○」エネルギーカードを数える・選ぶ（トラッシュする・つけかえるなど）とき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカードとして数える・選べる",
               content={'adoption': TR54_ADOPTION,
                        'applies_when': 'RB1 の停止コードで止める箇所のうち、ワザの要素が、ワザを使ったポケモンについている「○」エネルギーカードを数える・選ぶ経路',
                        'paths': ['own_attached_cards'],
                        'path_meanings': {'own_attached_cards': 'ワザを使ったポケモンについている「○」エネルギーカードの、トラッシュ・控えへのつけかえ・枚数ぶんのコインやダメージ'},
                        'identification': '停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '「○」の色を出せるレインボーエネルギーを、そのワザのあいだ、「○」の基本エネルギーカードと同じに数える・選べるものに入れる（1 枚は 1 枚）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・ポケモンの場の番号・色）。同じワザの同じ色は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'energy_type'],
                        'unchanged': ['説明が「○」エネルギー（カードと書かない）の数を数えるワザ（［ハイドロポンプ］は v0.200 のまま）',
                                      '相手のポケモン・控えのポケモンについているカードを数える・選ぶワザ',
                                      '2 つの色のカードを 1 枚ずつ選ぶワザ・「悪」エネルギーカードを選ぶワザ',
                                      '特殊能力・トレーナー・スタジアム',
                                      'ミラクルエネルギー（MEC1）・［エネエネ］（BZ2）・色を変える効果',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_RAINBOW_ENERGY_TYPE',), references=TR54_REFERENCES),
)
TR54_MEMBERS = tuple((c.id, c.version) for c in _TR54_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR54_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR54_SET_ID, 1): ConventionSet(TR54_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR53_SET_ID, 1)].members + TR54_MEMBERS,
                                    description="v0.333 の開発用の部分的な集合: CS-KYUURA-PLAY-TR53@1 の 68 規約と、ワザを使うポケモンについているレインボーエネルギーを「○」エネルギーカードとして数える・選べる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.334（docs/play-convention-tr55-v0.334.md）: ［とうめい］で受けないと決まったあとの、「おもて」と「うら」で別の特殊状態にするコインも、説明どおり投げる（T19b。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR55@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.270 の PC-EVADED-EFFECT-COIN-FLIPPED@1 を、その経路と新しい経路を持つこの規約に入れかえる
TR55_SET_ID = "CS-KYUURA-PLAY-TR55"
TR55_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H5 の案 A: ［とうめい］が「おもて」になっても、ワザのコインを投げる。結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR55_REFERENCES = ('docs/play-convention-tr55-v0.334.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/play-convention-tr23-v0.270.md',
 'docs/play-convention-tr7-v0.197.md')

EVADED_EFFECT_COIN_FLIPPED_EXTENDED_ID = "PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED"

_TR55_CONVENTIONS = (
    Convention(EVADED_EFFECT_COIN_FLIPPED_EXTENDED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、効果を決めるコインは、説明どおり投げる。「おもて」と「うら」で別の特殊状態にするコインも同じ。結果は使わない（効果は無効のまま）",
               content={'adoption': TR55_ADOPTION,
                        'applies_when': '相手の対戦ポケモンが、そのワザのダメージの要素で「とうめい」の「おもて」になり、そのワザのダメージと効果を受けないと決まっていて、特殊状態の要素のコイン（v0.197）か、paths の経路のコインの前のとき',
                        'status_element_coin': 'PC-T19B-NULLIFIED-STATUS-COIN@1・PC-EVADED-EFFECT-COIN-FLIPPED@1 と同じ経路・同じ処理',
                        'paths': ['either_side_status_coin', 'retreat_lock_element_coin', 'whole_attack_status_coin'],
                        'path_meanings': {'either_side_status_coin': '「おもて」なら 1 つの特殊状態、「うら」なら別の特殊状態にする、その要素のコイン 1 枚',
                                          'retreat_lock_element_coin': 'v0.270 と同じ',
                                          'whole_attack_status_coin': 'v0.270 と同じ'},
                        'identification': '停止コード UNRESOLVED_EVADED_EFFECT_COIN の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明どおりの枚数',
                                     'result': '使わない（受けないと決まっているので、どちらの面でも効果は無効）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・受ける側のプレイヤー・相手の対戦ポケモンの場の番号・「おもて」の効果の要素）のあとにコイン'},
                        'record': ['player', 'target_owner', 'pokemon_id', 'element'],
                        'unchanged': ['入れ替え・ワザやエネルギーをつける禁止・エネルギーやトレーナーのトラッシュ・ダメージの量などを決めるコイン', '「とうめい」の「うら」（受ける）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-EVADED-EFFECT-COIN-FLIPPED", 1),),
               scenes=('UNRESOLVED_EVADED_EFFECT_COIN',), references=TR55_REFERENCES),
)
TR55_MEMBERS = tuple((c.id, c.version) for c in _TR55_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR55_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR55_SET_ID, 1): ConventionSet(TR55_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR54_SET_ID, 1)].members if m != ("PC-EVADED-EFFECT-COIN-FLIPPED", 1)) + TR55_MEMBERS,
                                    description="v0.334 の開発用の部分的な集合: CS-KYUURA-PLAY-TR54@1 の 69 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED@1 を、その箇所と新しい経路を持つ PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 に入れかえた 69 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.335（docs/play-convention-tr56-v0.335.md）: 「みらいよち」で山札が 3 枚より少なければ、あるだけ見て並べかえる（LT1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H11）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR56@1 だけに入れる。
TR56_SET_ID = "CS-KYUURA-PLAY-TR56"
TR56_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H11 の案 A: あるだけ見て、並べかえる。0 枚なら何もしない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR56_REFERENCES = ('docs/play-convention-tr56-v0.335.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/private-looks-deck-movement-v0.95.md',
 'docs/play-convention-tr10-v0.257.md')

ARRANGE_DECK_TOP_SHORT_ID = "PC-ARRANGE-DECK-TOP-SHORT"

_TR56_CONVENTIONS = (
    Convention(ARRANGE_DECK_TOP_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分または相手の山札の上から3枚のカードを見る。その後、その3枚を好きな順番に入れ替えて、もとの山札の上にもどす」というワザで、選んだ山札が 3 枚より少なければ、あるだけ見て並べかえる。0 枚なら何もしない",
               content={'adoption': TR56_ADOPTION,
                        'applies_when': 'LT1 の停止コードで止める場面のうち、見る山札の持ち主を選び、ちょうどの枚数を見て並べかえるワザで、選んだ山札がその枚数より少ないとき',
                        'paths': ['arrange_deck_top'],
                        'path_meanings': {'arrange_deck_top': '自分か相手の山札の上からちょうどの枚数を見て、並べかえてもどす'},
                        'identification': '停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'choice': '足りない山札（0 枚もふくむ）も選べる',
                                     'effect': 'あるだけ見る。2 枚なら並べかえる決定を出し、1 枚ならそのままもどす。0 枚なら見ない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・山札の持ち主・必要な数・ある数・処理した数）のあとに、見たログ'},
                        'record': ['player', 'source', 'target_owner', 'required', 'available', 'processed'],
                        'unchanged': ['「山札の上からカードを3枚見る」ほかのワザ（LT1。ひかるミュウ・やさしいゴルダックなど）', 'トレーナー・スタジアムの同じ形の問い', 'おもてのカードがある山札（FU5）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_ATTACK_DECK_TOP_SHORT',), references=TR56_REFERENCES),
)
TR56_MEMBERS = tuple((c.id, c.version) for c in _TR56_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR56_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR56_SET_ID, 1): ConventionSet(TR56_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR55_SET_ID, 1)].members + TR56_MEMBERS,
                                    description="v0.335 の開発用の部分的な集合: CS-KYUURA-PLAY-TR55@1 の 69 規約と、「みらいよち」で山札が足りないときに、あるだけ見て並べかえる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.336（docs/play-convention-tr57-v0.336.md）: バトル場をはなれられないポケモンをもどす・入れ替えるかを決めるワザのコインは、説明どおり投げる。はなれない（AL2。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H12）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR57@1 だけに入れる。
TR57_SET_ID = "CS-KYUURA-PLAY-TR57"
TR57_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H12 の案 A: コインは投げる。「おもて」でも、山札にもどらない。ダメージは与える（ワザのコインだけ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR57_REFERENCES = ('docs/play-convention-tr57-v0.336.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/active-leave-locks-v0.93.md',
 'docs/play-convention-tr21-v0.268.md')

LEAVE_LOCKED_COIN_FLIPPED_ID = "PC-LEAVE-LOCKED-COIN-FLIPPED"

_TR57_CONVENTIONS = (
    Convention(LEAVE_LOCKED_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「バトル場をはなれられない」効果を受けているポケモンを、山札や手札にもどす・控えと入れ替えるかだけを決める、ワザのコインは、説明どおり投げる。はなれさせる面でも、はなれない。ワザのほかの部分は行う",
               content={'adoption': TR57_ADOPTION,
                        'applies_when': 'AL2 の停止コードで止める場面のうち、ワザの要素の、はなれさせる部分だけを決めるその要素のコインの前のとき',
                        'paths': ['element_coin'],
                        'path_meanings': {'element_coin': 'ワザを使ったポケモン自身か、相手の対戦ポケモンを、もどす・入れ替える要素の、その要素のコイン 1 枚'},
                        'identification': '停止コード UNRESOLVED_LEAVE_LOCK_NO_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが 1 枚',
                                     'result': 'はなれさせる面なら、はなれられないことのログ（leave_prevented）。どちらの面でも、もどらない・入れ替わらない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・はなれられないポケモンの持ち主・場の番号）のあとにコイン'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['ワザ全体のコインが、はなれさせる部分だけを決める場面', 'トレーナー・特殊能力・スタジアムを使えるか、対象に選べるか、［はしりさる］のコイン（AL2 のほかの問い）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LEAVE_LOCK_NO_EFFECT',), references=TR57_REFERENCES),
)
TR57_MEMBERS = tuple((c.id, c.version) for c in _TR57_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR57_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR57_SET_ID, 1): ConventionSet(TR57_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR56_SET_ID, 1)].members + TR57_MEMBERS,
                                    description="v0.336 の開発用の部分的な集合: CS-KYUURA-PLAY-TR56@1 の 70 規約と、バトル場をはなれられないポケモンについての、ワザのコインを投げる続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.337（docs/play-convention-tr58-v0.337.md）: きあいのハチマキのコインを先に投げ、「うら」で「きぜつ」するときだけ学習装置を使える（G40・G16。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H13）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR58@1 だけに入れる。
TR58_SET_ID = "CS-KYUURA-PLAY-TR58"
TR58_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H13 の案 A: 先に、きあいのハチマキのコインを投げる。「うら」で「きぜつ」するときだけ、学習装置を使える。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR58_REFERENCES = ('docs/play-convention-tr58-v0.337.md',
 'docs/play-stop-decision-sheet-v0.322.md',
 'docs/pokemon-tools-stadiums-v0.81.md',
 'docs/play-convention-tr44-v0.294.md',
 'docs/multi-exp-all-v0.248.md')

FOCUS_BAND_BEFORE_EXP_ALL_ID = "PC-FOCUS-BAND-BEFORE-EXP-ALL"

_TR58_CONVENTIONS = (
    Convention(FOCUS_BAND_BEFORE_EXP_ALL_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "きあいのハチマキのついた対戦ポケモンが、相手のワザのダメージで残りHPをなくし、同じ持ち主の学習装置もはたらきうるとき、先にきあいのハチマキのコインを投げる。「おもて」なら「きぜつ」しないので学習装置は使えない。「うら」で「きぜつ」するとき、学習装置を使うかを聞く",
               content={'adoption': TR58_ADOPTION,
                        'applies_when': 'G40・G16 の停止コードで止める場面のうち、きぜつの判定の候補が、同じ対戦ポケモンのきあいのハチマキ 1 つと、そのポケモンの「きぜつ」の学習装置だけのとき',
                        'paths': ['focus_band_then_exp_all'],
                        'path_meanings': {'focus_band_then_exp_all': 'きあいのハチマキのコイン → 「うら」なら学習装置の決定'},
                        'identification': '停止コード UNRESOLVED_KO_PREVENTION_ORDER の、上の候補の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '今までのきあいのハチマキの処理のあと、「うら」なら今までの学習装置の処理（2 つ以上なら、順番は持ち主が選ぶ）', 'log': '規約を当てた記録（ポケモンの持ち主・場の番号）のすぐあとに、きあいのハチマキのコイン'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['こんじょう・［ファイナルビーム］・2 つ以上のきあいのハチマキが並ぶ場面', 'みちづれと重なる場面', '同時のきぜつ（C18 など）とこの 2 つの効果が重なる場面', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_KO_PREVENTION_ORDER',), references=TR58_REFERENCES),
)
TR58_MEMBERS = tuple((c.id, c.version) for c in _TR58_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR58_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR58_SET_ID, 1): ConventionSet(TR58_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR57_SET_ID, 1)].members + TR58_MEMBERS,
                                    description="v0.337 の開発用の部分的な集合: CS-KYUURA-PLAY-TR57@1 の 71 規約と、きあいのハチマキを学習装置より先に処理する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.338（docs/play-convention-tr59-v0.338.md）: 「ダメージシフト」で相手が効果を受けないとき、自分の側のダメージカウンターはとりのぞき、相手にはのせない（CX1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H14）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR59@1 だけに入れる。
TR59_SET_ID = "CS-KYUURA-PLAY-TR59"
TR59_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H14 の案 A: 自分の側のダメージカウンターはとりのぞく。相手にはのせない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR59_REFERENCES = ('docs/play-convention-tr59-v0.338.md', 'docs/play-stop-decision-sheet-v0.322.md', 'docs/heal-counter-status-v0.41.md')

COUNTER_SHIFT_OWN_SIDE_ONLY_ID = "PC-COUNTER-SHIFT-OWN-SIDE-ONLY"

_TR59_CONVENTIONS = (
    Convention(COUNTER_SHIFT_OWN_SIDE_ONLY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分と自分の控えポケモン全員から、ダメージカウンターを1つずつとりのぞき、とりのぞいたダメージカウンターをすべて、相手にのせる」というワザで、相手がその効果を受けないとき、自分の側からはとりのぞき、相手にはのせない",
               content={'adoption': TR59_ADOPTION,
                        'applies_when': 'CX1 の停止コードで止める場面のうち、自分の側から 1 つずつとりのぞいて相手にのせるワザで、相手の対戦ポケモンがのせる効果を受けない（「ワザをうけない」状態など・「とうめい」の「おもて」）とき',
                        'paths': ['shift_to_opponent'],
                        'path_meanings': {'shift_to_opponent': '自分と控え全員から 1 つずつとりのぞき、相手の対戦ポケモンにのせる'},
                        'identification': '停止コード UNRESOLVED_COUNTER_TRANSFER_PROTECTED の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '自分の側の処理（とりのぞく）は今までどおり行い、相手にはのせない。とりのぞいたダメージカウンターはなくなる', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・相手のポケモンの持ち主・場の番号）と、受けなかったログ'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['自分と相手のダメージカウンターを取り替えるワザ（「チェンジダメージ」）・自分のダメージカウンターをすべて相手にのせかえるワザ', '自分の側にダメージカウンターがない場面', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_COUNTER_TRANSFER_PROTECTED',), references=TR59_REFERENCES),
)
TR59_MEMBERS = tuple((c.id, c.version) for c in _TR59_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR59_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR59_SET_ID, 1): ConventionSet(TR59_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR58_SET_ID, 1)].members + TR59_MEMBERS,
                                    description="v0.338 の開発用の部分的な集合: CS-KYUURA-PLAY-TR58@1 の 72 規約と、「ダメージシフト」で相手が効果を受けないとき、自分の側だけを処理する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.351（docs/play-convention-tr60-v0.351.md）: ポケモンチェックで、悪エネルギーのダメージもふくめて両方のプレイヤーのポケモンがきぜつするとき、どくまで終えてから、同時のきぜつとして判定する（ポケモンチェックの両方のきぜつ。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR60@1 だけに入れる。
TR60_SET_ID = "CS-KYUURA-PLAY-TR60"
TR60_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J7 の案 A: 悪エネルギーと「どく」のダメージをすべて終えてから 1 回だけ判定し、同時のきぜつとして扱う。サイドを取る順番と、バトル場に出す順番は v0.253 と同じ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR60_REFERENCES = ('docs/play-convention-tr60-v0.351.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/pokemon-check-double-knockout-v0.253.md',
 'docs/play-policy-s2a-v0.143.md',
 'docs/darkness-metal-energy-v0.78.md')

CHECK_DOUBLE_KNOCKOUT_AT_END_ID = "PC-CHECK-DOUBLE-KNOCKOUT-AT-END"

_TR60_CONVENTIONS = (
    Convention(CHECK_DOUBLE_KNOCKOUT_AT_END_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックの悪エネルギーの効果と「どく」のダメージで、両方のプレイヤーのポケモンがきぜつするとき、「どく」のダメージまで終えてから 1 回だけ判定し、同時の「きぜつ」として扱う。サイドを先に取るプレイヤーは番を終えたプレイヤーが選び、バトル場には次の番のプレイヤーから出す",
               content={'adoption': TR60_ADOPTION,
                        'applies_when': 'ポケモンチェックの両方のきぜつの停止コードで止める場面のうち、1 の「指示されたこと」が悪エネルギーの効果だけで（くろこげマーカーのダメージ・きのみがない）、1 と 2 のあとに両方のプレイヤーの場に HP 以上のダメージのポケモンがいるとき',
                        'paths': ['darkness_and_poison'],
                        'path_meanings': {'darkness_and_poison': '1 の「指示されたこと」が悪エネルギーの効果だけのポケモンチェック'},
                        'identification': '停止コード UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、悪エネルギーの効果 → 「どく」のダメージ → きぜつの判定に進む。きぜつの処理は、「どく」だけで両方がきぜつする場合（v0.253）と同じ', 'log': '規約を当てた記録（きぜつするポケモンの場の番号）を、ダメージの前に書く'},
                        'record': ['pokemon_ids'],
                        'unchanged': ['くろこげマーカーのダメージ・きのみがあるポケモンチェック', 'きぜつの処理の窓で答えの決まらない問い（ふしちょう）に当たる場面', '「どく」だけで両方がきぜつする場面（v0.253 のまま。記録なし）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT',), references=TR60_REFERENCES),
)
TR60_MEMBERS = tuple((c.id, c.version) for c in _TR60_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR60_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR60_SET_ID, 1): ConventionSet(TR60_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR59_SET_ID, 1)].members + TR60_MEMBERS,
                                    description="v0.351 の開発用の部分的な集合: CS-KYUURA-PLAY-TR59@1 の 73 規約と、ポケモンチェックの悪エネルギーのダメージをふくむ両方のきぜつを、どくまで終えてから同時のきぜつとして判定する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.352（docs/play-convention-tr61-v0.352.md）: トレーナー・特殊能力の処理のあとや、ポケモンチェックで、変身の姿が変わって HP がのっているダメージ以下になったポケモンを、すぐあと（ポケモンチェックでは変身のもとと同時）に「きぜつ」させる（TK1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR61@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.323 の PC-TRANSFORM-CHANGE-KNOCKOUT@1 を、その箇所・経路と新しい 3 つの経路を持つこの規約に入れかえる
TR61_SET_ID = "CS-KYUURA-PLAY-TR61"
TR61_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J1 の案 A: トレーナー・特殊能力で姿が変わったときは、その処理のすぐあとに判定する。ポケモンチェックで変身のもとがきぜつしたときは、そのきぜつと同時に判定する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR61_REFERENCES = ('docs/play-convention-tr61-v0.352.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr46-v0.323.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORM_CHANGE_KNOCKOUT_EXTENDED_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED"

_TR61_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_EXTENDED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンの「きぜつ」は、トレーナーカード・宣言する特殊能力の処理のためなら、その処理のすぐあとに判定する。ポケモンチェックで変身のもとが「きぜつ」したためなら、その「きぜつ」と同時に「きぜつ」する。ワザの処理の終わり・ワザによる変身のもとの「きぜつ」・「きぜつ」のあとの交代は、PC-TRANSFORM-CHANGE-KNOCKOUT@1 と同じ",
               content={'adoption': TR61_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、PC-TRANSFORM-CHANGE-KNOCKOUT@1 と同じ箇所・経路と、paths のほかの 3 つの経路。どれも、HP がのっているダメージ以下になる向きだけ',
                        'attack_end_release': 'PC-TRANSFORM-CHANGE-KNOCKOUT@1 と同じ箇所・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['source_knocked_out', 'promoted', 'trainer_end', 'power_end', 'check_source_knocked_out'],
                        'path_meanings': {'source_knocked_out': 'v0.323 と同じ',
                                          'promoted': 'v0.323 と同じ',
                                          'trainer_end': 'トレーナーカードの効果が終わって、固定した変身の状態を解除する（番を終えるトレーナーを除く）',
                                          'power_end': '宣言する特殊能力の処理が終わって、固定した変身の状態を解除する',
                                          'check_source_knocked_out': 'ポケモンチェックのきぜつの処理で、変身のもとのポケモンが場をはなれるため、姿がもどる（変わる）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'trainer_end': '使い終わったトレーナーカードをトラッシュしたあとのきぜつの処理で「きぜつ」させる（ログの timing は trainer）',
                                     'power_end': '特殊能力の処理のあとのきぜつの処理で「きぜつ」させる（ログの timing は power）',
                                     'check_source_knocked_out': 'ポケモンチェックのきぜつの処理に加える（同時のきぜつ。サイドを取る順番・バトル場に出す順番は v0.253 と同じ）',
                                     'log': '規約を当てた記録のあとに「きぜつ」'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['HP がのっているダメージ以下でなくなる向き',
                                      'スタジアムの処理の終わり・番を終えるトレーナー・「にげる」で姿が変わる場面',
                                      '相手が交代で出したポケモンのために、自分の変身の姿が変わる場面',
                                      '両方のプレイヤーの交代が残っているあいだに出したポケモン',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-CHANGE-KNOCKOUT", 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR61_REFERENCES),
)
TR61_MEMBERS = tuple((c.id, c.version) for c in _TR61_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR61_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR61_SET_ID, 1): ConventionSet(TR61_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR60_SET_ID, 1)].members if m != ("PC-TRANSFORM-CHANGE-KNOCKOUT", 1)) + TR61_MEMBERS,
                                    description="v0.352 の開発用の部分的な集合: CS-KYUURA-PLAY-TR60@1 の 74 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 に入れかえた 74 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.353（docs/play-convention-tr62-v0.353.md）: 「おいうち」を受けたポケモンが「にげる」とき、入れ替えのあと、ベンチで受けるダメージにする（RR1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J13）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR62@1 だけに入れる。
TR62_SET_ID = "CS-KYUURA-PLAY-TR62"
TR62_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J13 の案 A: 入れ替えのあと、ベンチで受ける（10 ダメージ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR62_REFERENCES = ('docs/play-convention-tr62-v0.353.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/retreat-return-active-powers-v0.117.md',
 'docs/reactive-powers-trainer-damage-v0.61.md')

PURSUIT_AFTER_SWITCH_ID = "PC-PURSUIT-AFTER-SWITCH"

_TR62_CONVENTIONS = (
    Convention(PURSUIT_AFTER_SWITCH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「次の相手の番、このワザを受けた相手が「にげる」とき、「弱点・抵抗力」に関係なく、10ダメージ」という効果のダメージは、入れ替えのあと、ベンチにもどったポケモンが受けるダメージとして計算する",
               content={'adoption': TR62_ADOPTION,
                        'applies_when': 'RR1 の停止コードで止める場面のうち、「おいうち」のダメージが、入れ替えの前（バトル場）と後（ベンチ）で違うとき。にげるポケモンがこんらん状態の場面は入らない',
                        'paths': ['pursuit_after_switch'],
                        'path_meanings': {'pursuit_after_switch': 'こんらん状態でないポケモンの「にげる」での、「おいうち」のダメージ'},
                        'identification': '停止コード UNRESOLVED_RETREAT_REACTION_TIMING の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに「にげる」を続け、入れ替えのあとの反応で、ベンチにもどったポケモンにダメージを与える（場所で変わらないときと同じ処理）',
                                     'log': '規約を当てた記録（にげたプレイヤー・効果を与えたワザ・ポケモンの場の番号・受けるダメージ）を、入れ替えのあと、反応の前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'amount'],
                        'unchanged': ['こんらん状態のポケモンの「にげる」（［CHASE］・「おいうち」）', '［おとしあな］の時点（SH1）', '「にげる」の中で扱えない、ダメージを受けたときの効果（エンジンの未対応）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_RETREAT_REACTION_TIMING',), references=TR62_REFERENCES),
)
TR62_MEMBERS = tuple((c.id, c.version) for c in _TR62_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR62_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR62_SET_ID, 1): ConventionSet(TR62_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR61_SET_ID, 1)].members + TR62_MEMBERS,
                                    description="v0.353 の開発用の部分的な集合: CS-KYUURA-PLAY-TR61@1 の 74 規約と、「おいうち」のダメージを、入れ替えのあとにベンチで受ける続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.354（docs/play-convention-tr63-v0.354.md）: 残りHPが「10」のまま力がもどった［ずらかる］は、はたらかない（SC2。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J14）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR63@1 だけに入れる。
TR63_SET_ID = "CS-KYUURA-PLAY-TR63"
TR63_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J14 の案 A: ねむりなどがさめて力がもどっても、はたらかない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR63_REFERENCES = ('docs/play-convention-tr63-v0.354.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/reactive-powers-trainer-damage-v0.61.md',
 'docs/sc2-integrity-fix-v0.144.md',
 'docs/play-convention-tr48-v0.326.md')

SCRAM_NOT_ON_POWER_RETURN_ID = "PC-SCRAM-NOT-ON-POWER-RETURN"

_TR63_CONVENTIONS = (
    Convention(SCRAM_NOT_ON_POWER_RETURN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ずらかる］の「残りHPが「10」になった時、必ずはたらく」は、残りHPが「10」になった時点だけを指す。その時に特殊状態などで力が消えていたら、残りHPが「10」のまま力がもどっても、はたらかない。残りHPが変わってからもう一度「10」になれば、はたらく",
               content={'adoption': TR63_ADOPTION,
                        'applies_when': 'SC2 の停止コードで止める場面（残りHPが「10」で力が消えていた［ずらかる］のポケモンが、同じ残りHPのまま、特殊状態の回復・かがくへんかガスの発生源がいなくなるなどで力を取りもどすとき）',
                        'identification': '停止コード UNRESOLVED_SCRAM_POWER_RESTORED。カード ID では分けない',
                        'on_apply': {'effect': '止めずに処理を続け、［ずらかる］をはたらかせない。そのあと残りHPが変わらないあいだ、力がはたらいていない扱いのまま', 'log': '規約を当てた記録（持ち主・ポケモンの場の番号・のっているダメージ）を、力がもどったコマンドの終わりに書く'},
                        'record': ['player', 'pokemon_id', 'amount'],
                        'unchanged': ['残りHPが「10」になった時に力がはたらいている場面（はたらく）', 'ワザの処理の途中の時点（SC1）', '「バトル場をはなれられない」効果を受けているとき（AL3）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SCRAM_POWER_RESTORED',), references=TR63_REFERENCES),
)
TR63_MEMBERS = tuple((c.id, c.version) for c in _TR63_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR63_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR63_SET_ID, 1): ConventionSet(TR63_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR62_SET_ID, 1)].members + TR63_MEMBERS,
                                    description="v0.354 の開発用の部分的な集合: CS-KYUURA-PLAY-TR62@1 の 75 規約と、残りHPが「10」のまま力がもどった［ずらかる］を、はたらかせない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.355（docs/play-convention-tr64-v0.355.md）: ［きせきのかぜ］がはたらいているあいだは、ミラクルエネルギーのトラッシュする効果も消え、場に残る（MEW1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J15）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR64@1 だけに入れる。
TR64_SET_ID = "CS-KYUURA-PLAY-TR64"
TR64_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J15 の案 A: トラッシュする効果も消えるので、場に残る。風が止んだあとも、過ぎた番の終わりのトラッシュは、あとから起こらない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR64_REFERENCES = ('docs/play-convention-tr64-v0.355.md', 'docs/play-stop-decision-sheet-v0.349.md', 'docs/entry-powers-energy-lifecycle-v0.85.md')

MIRACLE_ENERGY_KEPT_UNDER_WIND_ID = "PC-MIRACLE-ENERGY-KEPT-UNDER-WIND"

_TR64_CONVENTIONS = (
    Convention(MIRACLE_ENERGY_KEPT_UNDER_WIND_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［きせきのかぜ］の「持っている効果は、すべて消える」は、ミラクルエネルギーの「つけた番の終わりにトラッシュする」「つけているポケモンが「ひかるポケモン」または「やさしいポケモン」でないとき、トラッシュする」にも当たる。つけた番の終わりに効果が消えていたら場に残り、［きせきのかぜ］が止んだあとの番の終わりにもトラッシュしない。つけているポケモンによるトラッシュは、［きせきのかぜ］が止めば、またはたらく",
               content={'adoption': TR64_ADOPTION,
                        'applies_when': 'MEW1 の停止コードで止める場面（［きせきのかぜ］がはたらいているあいだに、ミラクルエネルギーをつける・つけているポケモンが「ひかる」「やさしい」でなくなる・つけた番が終わるとき）',
                        'identification': '停止コード UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND。カード ID では分けない',
                        'on_apply': {'attach': '止めずにつける（つけられるのは「ひかるポケモン」「やさしいポケモン」だけ）',
                                     'holder': '止めずに続ける。［きせきのかぜ］が止んだ操作の終わりに、つけているポケモンが「ひかる」「やさしい」でなければトラッシュする',
                                     'turn_end': 'トラッシュせずに場に残す。残したカードは、つけ直さないかぎり、あとの番の終わりにもトラッシュしない',
                                     'log': '規約を当てた記録（番のプレイヤー・残したカード）を、番の終わりの処理の中に書く。つけるとき・つけているポケモンが変わるときは書かない'},
                        'record': ['player', 'cards'],
                        'unchanged': ['［きせきのかぜ］がはたらいていないあいだのトラッシュ', 'ミラクルエネルギーを「○」エネルギー（カード）として数える・選ぶ問い（MEC1）', '［エネエネ］・エナジーバーンとの重なり（WD1・WD2）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND',), references=TR64_REFERENCES),
)
TR64_MEMBERS = tuple((c.id, c.version) for c in _TR64_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR64_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR64_SET_ID, 1): ConventionSet(TR64_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR63_SET_ID, 1)].members + TR64_MEMBERS,
                                    description="v0.355 の開発用の部分的な集合: CS-KYUURA-PLAY-TR63@1 の 76 規約と、［きせきのかぜ］のあいだ、ミラクルエネルギーをトラッシュしない続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.356（docs/play-convention-tr65-v0.356.md）: 「かみなりショック」で、ひらいしんマーカーのある相手の対戦ポケモンは、10 ダメージと 20 ダメージを、別々のダメージとして受ける（HR1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR65@1 だけに入れる。
TR65_SET_ID = "CS-KYUURA-PLAY-TR65"
TR65_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J8 の案 A: 10 と 20 を、別々のダメージとして計算する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR65_REFERENCES = ('docs/play-convention-tr65-v0.356.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/marker-check-field-reset-v0.91.md',
 'docs/play-convention-tr38-v0.287.md')

MARKED_DEFENDER_DAMAGES_SEPARATE_ID = "PC-MARKED-DEFENDER-DAMAGES-SEPARATE"

_TR65_CONVENTIONS = (
    Convention(MARKED_DEFENDER_DAMAGES_SEPARATE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの目安のダメージと、「「ひらいしんマーカー」をのせているすべてのポケモンに、それぞれ20ダメージ」の両方を、相手の対戦ポケモンが受けるとき、2 つを別々のダメージとして計算する。ダメージを増やす・減らす効果も、「ダメージを受けたとき」の効果も、ダメージごとに当てはめる",
               content={'adoption': TR65_ADOPTION,
                        'applies_when': 'HR1 の停止コードで止める場面（ひらいしんマーカーのある相手の対戦ポケモンが、別々に計算するか、合わせて計算するかで、受けるダメージか、ダメージを受けたときの効果が変わるとき）',
                        'identification': '停止コード UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、目安のダメージ → それぞれのダメージの順に、別々のダメージの要素として処理する（どちらの読み方でも同じときと同じ処理）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・相手の対戦ポケモンの場の番号）を、ダメージの前に書く'},
                        'record': ['player', 'source', 'pokemon_id'],
                        'unchanged': ['2 つの読み方で結果が変わらない場面（記録なし）', 'ほかのワザの、目安のほかのダメージ（SLD1・NE3 など）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS',), references=TR65_REFERENCES),
)
TR65_MEMBERS = tuple((c.id, c.version) for c in _TR65_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR65_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR65_SET_ID, 1): ConventionSet(TR65_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR64_SET_ID, 1)].members + TR65_MEMBERS,
                                    description="v0.356 の開発用の部分的な集合: CS-KYUURA-PLAY-TR64@1 の 77 規約と、「かみなりショック」の 2 つのダメージを、別々に計算する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.357（docs/play-convention-tr66-v0.357.md）: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーの数にも入れる（RB1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR66@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.333 の PC-RAINBOW-AS-TYPED-OWN-CARD@1 を、その経路と新しい経路を持つこの規約に入れかえる
TR66_SET_ID = "CS-KYUURA-PLAY-TR66"
TR66_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J3 の案 A: 「水」エネルギー 1 個として数える（範囲は、ワザを使うポケモンについているエネルギーを数えるワザ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR66_REFERENCES = ('docs/play-convention-tr66-v0.357.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr54-v0.333.md',
 'docs/hydro-pump-rainbow-rules-v10-v0.200.md')

RAINBOW_AS_TYPED_OWN_ENERGY_ID = "PC-RAINBOW-AS-TYPED-OWN-ENERGY"

_TR66_CONVENTIONS = (
    Convention(RAINBOW_AS_TYPED_OWN_ENERGY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの説明が、ワザを使うポケモンについている「○」エネルギーの数を数えるとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギー 1 個として数える。「○」エネルギーカードを数える・選ぶワザは、PC-RAINBOW-AS-TYPED-OWN-CARD@1 と同じ",
               content={'adoption': TR66_ADOPTION,
                        'applies_when': 'RB1 の停止コードで止める箇所のうち、PC-RAINBOW-AS-TYPED-OWN-CARD@1 と同じ経路と、ワザの要素が、ワザを使ったポケモンについている「○」エネルギーの数を数える経路',
                        'paths': ['own_attached_cards', 'own_attached_units'],
                        'path_meanings': {'own_attached_cards': 'v0.333 と同じ', 'own_attached_units': 'ワザを使ったポケモンについている「○」エネルギーの数ぶんの、コイン・ダメージ・配る単位と、必要なエネルギーより多い「○」エネルギーの数'},
                        'identification': '停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '「○」の色を出せるレインボーエネルギーを、そのワザのあいだ、「○」エネルギー 1 個として数える', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・ポケモンの場の番号・色）。同じワザの同じ色は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'energy_type'],
                        'unchanged': ['数えなくても結果が変わらない場面（上限まで数えている。記録なし）',
                                      '相手のポケモン・控えのポケモンについているエネルギーを数えるワザ',
                                      '2 つの色のカードを 1 枚ずつ選ぶワザ・「悪」エネルギーカードを選ぶワザ',
                                      '特殊能力・トレーナー・スタジアム',
                                      'ミラクルエネルギー（MEC1）・［エネエネ］（BZ2）・色を変える効果',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-RAINBOW-AS-TYPED-OWN-CARD", 1),),
               scenes=('UNRESOLVED_RAINBOW_ENERGY_TYPE',), references=TR66_REFERENCES),
)
TR66_MEMBERS = tuple((c.id, c.version) for c in _TR66_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR66_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR66_SET_ID, 1): ConventionSet(TR66_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR65_SET_ID, 1)].members if m != ("PC-RAINBOW-AS-TYPED-OWN-CARD", 1)) + TR66_MEMBERS,
                                    description="v0.357 の開発用の部分的な集合: CS-KYUURA-PLAY-TR65@1 の 78 規約のうち、PC-RAINBOW-AS-TYPED-OWN-CARD@1 を、その箇所と新しい経路を持つ PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 に入れかえた 78 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.358（docs/play-convention-tr67-v0.358.md）: ［とうめい］で受けないと決まったあとの、2 つの特殊状態や、ダメージの決まった「どく」を決めるコインも、説明どおり投げる（T19b。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR67@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.334 の PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 を、その経路と新しい 2 つの経路を持つこの規約に入れかえる
TR67_SET_ID = "CS-KYUURA-PLAY-TR67"
TR67_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J2 の案 A: 説明どおりの枚数を投げる。結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR67_REFERENCES = ('docs/play-convention-tr67-v0.358.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr55-v0.334.md',
 'docs/play-convention-tr23-v0.270.md')

EVADED_EFFECT_COIN_FLIPPED_STATUSES_ID = "PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES"

_TR67_CONVENTIONS = (
    Convention(EVADED_EFFECT_COIN_FLIPPED_STATUSES_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、特殊状態を決めるコインは、説明どおりの枚数を投げる。2 つ以上の特殊状態を決めるコインも、受けるダメージの決まった「どく」を決めるコインも同じ。結果は使わない（効果は無効のまま）。ほかは PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 と同じ",
               content={'adoption': TR67_ADOPTION,
                        'applies_when': '相手の対戦ポケモンが、そのワザのダメージの要素で「とうめい」の「おもて」になり、そのワザのダメージと効果を受けないと決まっていて、PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 と同じコインか、paths '
                                        'の経路のコインの前のとき',
                        'status_element_coin': 'PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 と同じ経路・同じ処理',
                        'paths': ['either_side_status_coin',
                                  'retreat_lock_element_coin',
                                  'whole_attack_status_coin',
                                  'whole_attack_statuses_coin',
                                  'special_poison_element_coin'],
                        'path_meanings': {'either_side_status_coin': 'v0.334 と同じ',
                                          'retreat_lock_element_coin': 'v0.270 と同じ',
                                          'whole_attack_status_coin': 'v0.270 と同じ',
                                          'whole_attack_statuses_coin': '相手の対戦ポケモンを 2 つ以上の特殊状態にすることだけを決める、ワザ全体のコイン（枚数は説明どおり）',
                                          'special_poison_element_coin': 'ポケモンチェックで受けるダメージの決まった「どく」状態にすることだけを決める、その要素のコイン 1 枚'},
                        'identification': '停止コード UNRESOLVED_EVADED_EFFECT_COIN の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明どおりの枚数',
                                     'result': '使わない（受けないと決まっているので、どの面でも効果は無効）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・受ける側のプレイヤー・相手の対戦ポケモンの場の番号・はじめの効果の要素）のあとにコイン'},
                        'record': ['player', 'target_owner', 'pokemon_id', 'element'],
                        'unchanged': ['入れ替え・ワザやエネルギーをつける禁止・エネルギーやトレーナーのトラッシュ・ダメージの量などを決めるコイン', '「とうめい」の「うら」（受ける）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", 1),),
               scenes=('UNRESOLVED_EVADED_EFFECT_COIN',), references=TR67_REFERENCES),
)
TR67_MEMBERS = tuple((c.id, c.version) for c in _TR67_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR67_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR67_SET_ID, 1): ConventionSet(TR67_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR66_SET_ID, 1)].members if m != ("PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", 1)) + TR67_MEMBERS,
                                    description="v0.358 の開発用の部分的な集合: CS-KYUURA-PLAY-TR66@1 の 78 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 を、その箇所と新しい経路を持つ PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 に入れかえた 78 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.359（docs/play-convention-tr68-v0.359.md）: ［だつりょくえき］は、ダメージを与えたポケモンの残りHPがなくなっていても、説明どおりコインを投げ、「おもて」ならエネルギーカードをトラッシュする（DR8。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J9）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR68@1 だけに入れる。
TR68_SET_ID = "CS-KYUURA-PLAY-TR68"
TR68_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J9 の案 A: 説明どおりコインを投げる。「おもて」なら、エネルギーカードを 1 枚トラッシュする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR68_REFERENCES = ('docs/play-convention-tr68-v0.359.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/final-pmcg-cards-v0.68.md',
 'docs/play-convention-tr29-v0.276.md')

ENERGY_DRAIN_KNOCKED_OUT_SOURCE_ID = "PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE"

_TR68_CONVENTIONS = (
    Convention(ENERGY_DRAIN_KNOCKED_OUT_SOURCE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［だつりょくえき］で、ダメージを与えたポケモンが、同じワザの処理ですでに HP 以上のダメージを受けていても、きぜつの処理の前なので、説明どおりコインを投げ、「おもて」なら、そのポケモンについているエネルギーカードを 1 枚選んでトラッシュする",
               content={'adoption': TR68_ADOPTION,
                        'applies_when': 'DR8 の停止コードで止める場面（［だつりょくえき］を処理する時点で、ダメージを与えたポケモンが HP 以上のダメージを受けているとき）',
                        'identification': '停止コード UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、残りHPのあるポケモンのときと同じ処理をする（コイン →「おもて」なら、持ち主が 1 枚選んでトラッシュ）',
                                     'log': '規約を当てた記録（［だつりょくえき］の持ち主・特殊能力・そのポケモンの場の番号・ダメージを与えたポケモンの場の番号）のあとにコイン'},
                        'record': ['player', 'source', 'pokemon_id', 'target'],
                        'unchanged': ['エネルギーカードのついていない場面（DR13。PC-ENERGY-DRAIN-NO-ENERGY-COIN@1 のまま）',
                                      '［KEEP］がはたらく場面（KP2）',
                                      'ほかの「ダメージを受けたとき」の効果と重なる場面の順番（DR18）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT',), references=TR68_REFERENCES),
)
TR68_MEMBERS = tuple((c.id, c.version) for c in _TR68_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR68_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR68_SET_ID, 1): ConventionSet(TR68_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR67_SET_ID, 1)].members + TR68_MEMBERS,
                                    description="v0.359 の開発用の部分的な集合: CS-KYUURA-PLAY-TR67@1 の 78 規約と、残りHPのないポケモンへの［だつりょくえき］も、説明どおり処理する続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.360（docs/play-convention-tr69-v0.360.md）: 相手のワザを自分のワザとして使い、「はがして手札にもどす」エネルギーカードがついていなければ、ワザは失敗する（HC9。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J10）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR69@1 だけに入れる。
TR69_SET_ID = "CS-KYUURA-PLAY-TR69"
TR69_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J10 の選び直した案: 「ゆびをふる」は使えるが、もどすカードがないので、ワザは失敗する。ダメージは与えない（範囲は、条件を書かない写すワザと、「手札にもどす」ワザ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR69_REFERENCES = ('docs/play-convention-tr69-v0.360.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr40-v0.290.md',
 'docs/power-decisions-v0.42.md')

COPIED_RETURN_WITHOUT_CARD_FAILS_ID = "PC-COPIED-RETURN-WITHOUT-CARD-FAILS"

_TR69_CONVENTIONS = (
    Convention(COPIED_RETURN_WITHOUT_CARD_FAILS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「相手の対戦ポケモンの「ワザ」の中から1つを選び、それを自分の「ワザ」としてつかう」のように、ほかに必要な条件を書かないワザで、「自分についている「○」エネルギーカードを1枚選び、はがして手札にもどす」ワザを選んだとき、もどすカードがついていなければ、ワザは失敗する。ダメージなど、ワザのほかの部分も行わない",
               content={'adoption': TR69_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、ほかに必要な条件を書かない、相手のワザを自分のワザとして使うワザで、写すワザの「はがして手札にもどす」エネルギーカードがついていないとき',
                        'paths': ['return_to_hand_without_card'],
                        'path_meanings': {'return_to_hand_without_card': '写したワザの、自分のエネルギーカードを手札にもどす処理で、選べるカードがない'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'choice': 'そのワザを選べる', 'effect': '写したあと、ワザを失敗にする（番は終わる）', 'log': '規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ・写したワザ・ポケモンの場の番号）を、写した記録のあと、失敗の前に書く'},
                        'record': ['player', 'source', 'copied', 'pokemon_id'],
                        'unchanged': ['「ほかに必要な条件（エネルギーカードをはがしてすてるなど）がたりないときには使えない」と書くワザ（選べない）',
                                      '「はがしてすてる」ワザ（HC9）',
                                      '「オウムがえし」（MM2）・自分の進化前のワザ（PE2）',
                                      '写すワザをさらに写す場面など、HC9 のほかの場面',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR69_REFERENCES),
)
TR69_MEMBERS = tuple((c.id, c.version) for c in _TR69_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR69_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR69_SET_ID, 1): ConventionSet(TR69_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR68_SET_ID, 1)].members + TR69_MEMBERS,
                                    description="v0.360 の開発用の部分的な集合: CS-KYUURA-PLAY-TR68@1 の 79 規約と、写したワザで手札にもどすエネルギーカードがなければ、ワザを失敗にする続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.361（docs/play-convention-tr70-v0.361.md）: 「みずかき」で山札が 3 枚より少ないプレイヤーは、あるだけ見る（LT1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR70@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.335 の PC-ARRANGE-DECK-TOP-SHORT@1 を、その経路と新しい経路を持つこの規約に入れかえる
TR70_SET_ID = "CS-KYUURA-PLAY-TR70"
TR70_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J4 の案 A: あるだけ見る。0 枚のプレイヤーは何もしない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR70_REFERENCES = ('docs/play-convention-tr70-v0.361.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr56-v0.335.md',
 'docs/play-convention-tr10-v0.257.md')

ATTACK_DECK_TOP_SHORT_ID = "PC-ATTACK-DECK-TOP-SHORT"

_TR70_CONVENTIONS = (
    Convention(ATTACK_DECK_TOP_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「おたがいのプレイヤーは、それぞれ、自分の山札の上からカードを3枚見る。その後、それぞれ、見た中にある「基本エネルギーカード」を好きなだけ選び出し、…」というワザで、山札が 3 枚より少ないプレイヤーは、あるだけ見て、そのあとの処理を行う。0 枚のプレイヤーは何もしない。「みらいよち」は、PC-ARRANGE-DECK-TOP-SHORT@1 と同じ",
               content={'adoption': TR70_ADOPTION,
                        'applies_when': 'LT1 の停止コードで止める場面のうち、PC-ARRANGE-DECK-TOP-SHORT@1 と同じ経路と、おたがいのプレイヤーが、それぞれ自分の山札の上からちょうどの枚数を見て選ぶワザで、山札がその枚数より少ないとき',
                        'paths': ['arrange_deck_top', 'each_player_take_looked'],
                        'path_meanings': {'arrange_deck_top': 'v0.335 と同じ', 'each_player_take_looked': 'おたがいのプレイヤーが、それぞれ自分の山札の上からちょうどの枚数を見て、その中から選んで手札に加える'},
                        'identification': '停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '山札が足りないプレイヤーは、あるだけ見て、その中の基本エネルギーカードを好きなだけ選び、山札を切る。0 枚なら見ず、選ぶ決定を出さず、山札を切らない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・山札の持ち主・必要な数・ある数・処理した数）を、そのプレイヤーが見る前に書く'},
                        'record': ['player', 'source', 'target_owner', 'required', 'available', 'processed'],
                        'unchanged': ['山札から 1 枚を手札に加える「フラッシュサーチ」（LT1。ひかるミュウ）', 'トレーナー・スタジアムの同じ形の問い', 'おもてのカードがある山札（FU5）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-ARRANGE-DECK-TOP-SHORT", 1),),
               scenes=('UNRESOLVED_ATTACK_DECK_TOP_SHORT',), references=TR70_REFERENCES),
)
TR70_MEMBERS = tuple((c.id, c.version) for c in _TR70_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR70_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR70_SET_ID, 1): ConventionSet(TR70_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR69_SET_ID, 1)].members if m != ("PC-ARRANGE-DECK-TOP-SHORT", 1)) + TR70_MEMBERS,
                                    description="v0.361 の開発用の部分的な集合: CS-KYUURA-PLAY-TR69@1 の 80 規約のうち、PC-ARRANGE-DECK-TOP-SHORT@1 を、その箇所と新しい経路を持つ PC-ATTACK-DECK-TOP-SHORT@1 に入れかえた 80 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.362（docs/play-convention-tr71-v0.362.md）: ［とうめい］のポケモンが、ワザの効果で［とうめい］のポケモンと入れ替わるとき、［とうめい］のコインは、ワザの処理で受ける順に投げる（T27。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR71@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.283 の PC-TRANSPARENCY-COIN-BOARD-ORDER@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR71_SET_ID = "CS-KYUURA-PLAY-TR71"
TR71_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J5 の案 A: ワザの処理で受ける順に投げる（先に入れ替え、次に「どく」）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR71_REFERENCES = ('docs/play-convention-tr71-v0.362.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr34-v0.283.md',
 'docs/count-condition-switch-return-v0.40.md')

TRANSPARENCY_COIN_RECEIVING_ORDER_ID = "PC-TRANSPARENCY-COIN-RECEIVING-ORDER"

_TR71_CONVENTIONS = (
    Convention(TRANSPARENCY_COIN_RECEIVING_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザで、「とうめい」を持つ対戦ポケモンが入れ替えの効果を受け、「その後」、入れ替わった「とうめい」を持つポケモンが別の効果を受けるとき、「とうめい」のコインは、受ける順（入れ替え、次にその後の効果）に投げる。ほかの場面は、PC-TRANSPARENCY-COIN-BOARD-ORDER@1 と同じ（バトル場 → ベンチの並びの順）",
               content={'adoption': TR71_ADOPTION,
                        'applies_when': 'T27 の停止コードで止める箇所で、PC-TRANSPARENCY-COIN-BOARD-ORDER@1 と同じときと、評価するポケモンが、同じワザの効果で、先にコインを投げたただ 1 匹のポケモンと入れ替わって対戦ポケモンになったとき',
                        'board_order': 'PC-TRANSPARENCY-COIN-BOARD-ORDER@1 と同じ箇所・同じ処理',
                        'paths': ['switched_in'],
                        'path_meanings': {'switched_in': '先に「とうめい」のコインを投げた対戦ポケモンと、同じワザの効果で入れ替わって対戦ポケモンになったポケモン'},
                        'identification': '停止コード UNRESOLVED_TRANSPARENCY_COIN_ORDER の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・受けるポケモンの持ち主・場の番号・先にコインを投げたポケモンの場の番号）',
                                     'effect': '止めずに、受けるポケモンの持ち主が、このポケモンの「とうめい」のコインを投げる',
                                     'order': 'このポケモンのコインの前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'target', 'pokemon_ids'],
                        'unchanged': ['入れ替えによらず、処理の順が並びの順と違う場面', '持ち主の違うポケモンの「とうめい」が 1 つのワザではたらく場面', '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSPARENCY-COIN-BOARD-ORDER", 1),),
               scenes=('UNRESOLVED_TRANSPARENCY_COIN_ORDER',), references=TR71_REFERENCES),
)
TR71_MEMBERS = tuple((c.id, c.version) for c in _TR71_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR71_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR71_SET_ID, 1): ConventionSet(TR71_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR70_SET_ID, 1)].members if m != ("PC-TRANSPARENCY-COIN-BOARD-ORDER", 1)) + TR71_MEMBERS,
                                    description="v0.362 の開発用の部分的な集合: CS-KYUURA-PLAY-TR70@1 の 80 規約のうち、PC-TRANSPARENCY-COIN-BOARD-ORDER@1 を、その箇所と新しい経路を持つ PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1 に入れかえた 80 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.363（docs/play-convention-tr72-v0.363.md）: まきちらせ!ベトベトガスは、使った時に場にいたポケモンの特殊能力だけを止める。あとから進化した・場に出たポケモンの特殊能力は止まらない（GG1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J11）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR72@1 だけに入れる。
TR72_SET_ID = "CS-KYUURA-PLAY-TR72"
TR72_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J11 の案 B（書き落としていた記録を加えて聞き直した）: 使った時に場にいたポケモンだけが止まる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR72_REFERENCES = ('docs/play-convention-tr72-v0.363.md', 'docs/play-stop-decision-sheet-v0.349.md', 'docs/energy-control-power-suppression-v0.59.md')

GOOP_GAS_IN_PLAY_AT_USE_ID = "PC-GOOP-GAS-IN-PLAY-AT-USE"

_TR72_CONVENTIONS = (
    Convention(GOOP_GAS_IN_PLAY_AT_USE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "まきちらせ!ベトベトガスの「次の相手の番が終わるまで、おたがいの場のすべてのポケモンは特殊能力を使うことができず、その力も消える。」は、使った時に場にいたポケモンだけに当たる。そのあとに場に出た・進化したポケモンの特殊能力は、使うことができ、はたらく",
               content={'adoption': TR72_ADOPTION,
                        'applies_when': 'GG1 の停止コードで止める場面のうち、まきちらせ!ベトベトガスの効果の間に、特殊能力を持つポケモンを場に出す・特殊能力を持つカードに進化させるとき',
                        'paths': ['enter', 'evolve'],
                        'path_meanings': {'enter': '手札・山札・トラッシュから場に出す', 'evolve': '進化カードを重ねて進化させる'},
                        'identification': '停止コード UNRESOLVED_GOOP_GAS_NEW_POKEMON の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに場に出す・進化させる。いちばん上がそのカードであるあいだ、その前に使われたまきちらせ!ベトベトガスは、そのポケモンの特殊能力を止めない。そのあとにもう 1 枚使われたら、そのカードの効果で止まる',
                                     'suppressors': '止まっているポケモンの［かがくへんかガス］は、あとから出たポケモンの特殊能力も消さない（その力も消えているため）',
                                     'log': '規約を当てた記録（カードの持ち主・カード・経路）を、場に出す・進化させる直前に書く'},
                        'record': ['player', 'card', 'element'],
                        'unchanged': ['退化させる場面（GG1）', 'ふしぎなガス（MG1）・やみのはどう・モクモク（DW1 の規約のまま。あとから出たポケモンも止まる）', '使った時に場にいたポケモン（止まる）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_GOOP_GAS_NEW_POKEMON',), references=TR72_REFERENCES),
)
TR72_MEMBERS = tuple((c.id, c.version) for c in _TR72_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR72_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR72_SET_ID, 1): ConventionSet(TR72_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR71_SET_ID, 1)].members + TR72_MEMBERS,
                                    description="v0.363 の開発用の部分的な集合: CS-KYUURA-PLAY-TR71@1 の 80 規約と、まきちらせ!ベトベトガスで止まるのを、使った時に場にいたポケモンの特殊能力だけにする続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.364（docs/play-convention-tr73-v0.364.md）: ピジョンの「オウムがえし」は、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、そのワザを出せる（MM2。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR73@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.266 の PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR73_SET_ID = "CS-KYUURA-PLAY-TR73"
TR73_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J6 の案 A: 条件を求めず、ワザを出す（範囲は、「…の時だけ、使える」の条件だけのワザ）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR73_REFERENCES = ('docs/play-convention-tr73-v0.364.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr19-v0.266.md',
 'docs/play-stop-decision-sheet-v0.254.md')

MIRROR_MOVE_REQUIREMENTS_NOT_REQUIRED_ID = "PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED"

_TR73_CONVENTIONS = (
    Convention(MIRROR_MOVE_REQUIREMENTS_NOT_REQUIRED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「前の相手の番で受けた「ワザ」と同じ「ワザ」をだす」ワザは、出すワザに必要なエネルギーがこのカードについていなくても、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、出せる（必要なのは、宣言したワザそのものに必要なエネルギーだけ）",
               content={'adoption': TR73_ADOPTION,
                        'applies_when': 'MM2 の停止コードで止める箇所のうち、PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1 と同じとき（出すワザに必要なエネルギーを払えない）と、出すワザの説明の、みたさないものが「…の時だけ、使える」の条件だけのとき',
                        'energy': 'PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1 と同じ箇所・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['usage_condition'],
                        'path_meanings': {'usage_condition': '出すワザの説明が、使うための条件（前の番に使ったワザ・のっているダメージカウンターの数）だけを書き、それをみたしていない'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、受けたワザの要素の並びに切りかえて処理する（条件をみたすときと同じ処理）', 'log': '規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ・ポケモンの場の番号・経路）を、受けたワザに切りかえる記録の前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['条件が処理もかねるワザ（はがしてすてるカードがない・相手に控えがいない・ベンチに空きがないなど）', '受けたワザが決まらないとき（MM1）・出すワザがエンジンの未対応のとき', '宣言したワザそのものに必要なエネルギー', '厳密側・既存の集合の停止']},
               conflicts=(("PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED", 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS',), references=TR73_REFERENCES),
)
TR73_MEMBERS = tuple((c.id, c.version) for c in _TR73_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR73_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR73_SET_ID, 1): ConventionSet(TR73_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR72_SET_ID, 1)].members if m != ("PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED", 1)) + TR73_MEMBERS,
                                    description="v0.364 の開発用の部分的な集合: CS-KYUURA-PLAY-TR72@1 の 81 規約のうち、PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1 に入れかえた 81 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.365（docs/play-convention-tr74-v0.365.md）: ［へんしん］のメタモンは、タケシのキュウコンの姿になっても、写した［ばける］を使えない（TF1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J12）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR74@1 だけに入れる。
TR74_SET_ID = "CS-KYUURA-PLAY-TR74"
TR74_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J12 の案 A: メタモンはタケシのキュウコンの姿になるが、写した［ばける］は使えない（範囲は、進化カードがのっていないタケシのキュウコン）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR74_REFERENCES = ('docs/play-convention-tr74-v0.365.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/virtual-attacks-transformation-v0.49.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_SHAPESHIFT_NOT_USABLE_ID = "PC-COPIED-SHAPESHIFT-NOT-USABLE"

_TR74_CONVENTIONS = (
    Convention(COPIED_SHAPESHIFT_NOT_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンの相手の対戦ポケモンが、進化カードののっていない「ばける」を持つカードのとき、メタモンはその姿になる。［へんしん］の「このカードに進化カードをつけることはできない」により、写した「ばける」は使えない",
               content={'adoption': TR74_ADOPTION,
                        'applies_when': 'TF1 の停止コードで止める場面のうち、［へんしん］のメタモンの相手の対戦ポケモンのいちばん上のカードが「ばける」を持ち、進化カードがのっていないとき',
                        'paths': ['copied_shapeshift'],
                        'path_meanings': {'copied_shapeshift': '［へんしん］で写した特殊能力が「ばける」'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、その姿になる。写した「ばける」の使用の宣言は、使えない操作として受け付けない', 'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号）を、その姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['進化カードののっているタケシのキュウコン（TF2）', '特殊能力を消す力・きせきのかぜを写す場面、ベイビィの姿と［いあつ］の循環、変身のもとがこの番に使った力（TF1）', '［すごいへんしん］（SV3・SV4）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_TRANSFORM_COPIED_POWER',), references=TR74_REFERENCES),
)
TR74_MEMBERS = tuple((c.id, c.version) for c in _TR74_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR74_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR74_SET_ID, 1): ConventionSet(TR74_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR73_SET_ID, 1)].members + TR74_MEMBERS,
                                    description="v0.365 の開発用の部分的な集合: CS-KYUURA-PLAY-TR73@1 の 81 規約と、［へんしん］のメタモンが、［ばける］を持つカードの姿になるのを止めず、写した［ばける］は使えないとする続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.366（docs/play-convention-tr75-v0.366.md）: ［おとしあな］のダメージは、入れ替えのあとにベンチで受けるので、控えのタケシのサイドンの［ベンチガード］を使える（SH1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J16）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR75@1 だけに入れる。
TR75_SET_ID = "CS-KYUURA-PLAY-TR75"
TR75_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J16 の案 A: 使える（入れ替えのあと、ベンチで受ける）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR75_REFERENCES = ('docs/play-convention-tr75-v0.366.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/reactive-powers-trainer-damage-v0.61.md',
 'docs/reactive-decisions-v0.65.md')

SINKHOLE_BENCH_GUARD_AFTER_SWITCH_ID = "PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH"

_TR75_CONVENTIONS = (
    Convention(SINKHOLE_BENCH_GUARD_AFTER_SWITCH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "わるいダグトリオの［おとしあな］のダメージは、入れ替えのあと、ベンチにもどったポケモンが受ける。自分の控えポケモンが受けるダメージなので、控えのタケシのサイドンの［ベンチガード］を使うかを、にげたプレイヤーが決める",
               content={'adoption': TR75_ADOPTION,
                        'applies_when': 'SH1 の停止コードで止める場面のうち、にげるポケモンがこんらん状態でなく、受けるダメージが入れ替えの前と後で同じで、にげたプレイヤーの控えに使える［ベンチガード］があるとき',
                        'paths': ['bench_guard_after_switch'],
                        'path_meanings': {'bench_guard_after_switch': 'こんらん状態でないポケモンの「にげる」での、［おとしあな］のダメージの［ベンチガード］'},
                        'identification': '停止コード UNRESOLVED_SINKHOLE_TIMING の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'コインが「うら」なら、ダメージをのせる前に、使うサイドンを 0 匹から選ぶ決定（bench_guard）を出す。選んだ 1 匹につき 10 を、かわりに受ける',
                                     'log': '規約を当てた記録（にげたプレイヤー・特殊能力・にげたポケモンの場の番号・使えるサイドンの場の番号）を、判定のあと、決定の前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'pokemon_ids'],
                        'unchanged': ['こんらん状態のポケモンの「にげる」', '受けるダメージが入れ替えの前と後で違う場面', 'ほかの、ワザでないダメージの［ベンチガード］（エンジンの未対応）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SINKHOLE_TIMING',), references=TR75_REFERENCES),
)
TR75_MEMBERS = tuple((c.id, c.version) for c in _TR75_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR75_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR75_SET_ID, 1): ConventionSet(TR75_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR74_SET_ID, 1)].members + TR75_MEMBERS,
                                    description="v0.366 の開発用の部分的な集合: CS-KYUURA-PLAY-TR74@1 の 82 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.367（docs/play-convention-tr76-v0.367.md）: オニスズメの「オウムがえし」で、受けた「いやなおと」の「+20」の効果も、1 度だけ与える（OM1。2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J17）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR76@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.331 の PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR76_SET_ID = "CS-KYUURA-PLAY-TR76"
TR76_ADOPTION = "利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J17 の案 A: 1 度だけ与える。与えた「+20」は、もとの説明と同じ長さだけ続く。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR76_REFERENCES = ('docs/play-convention-tr76-v0.367.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr52-v0.331.md',
 'docs/history-attacks-v0.62.md')

MIRROR_MOVE_REFLECT_ONCE_DAMAGE_TAKEN_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN"

_TR76_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_DAMAGE_TAKEN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けた続く効果が、ねむり・こんらん・どく・「にげる」の禁止・ワザを使うときのコインの効果・受けるワザのダメージが増える効果のどれか 1 つだけのとき、それを 1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く",
               content={'adoption': TR76_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、前の相手の番に相手のワザで受けた続く効果が、ねむり・こんらんか、paths のどれか 1 つだけのとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check', 'damage_taken'],
                        'path_meanings': {'poison': 'どく（v0.331 と同じ）',
                                          'retreat_lock': '次の相手の番の「にげる」の禁止（v0.331 と同じ）',
                                          'attack_check': 'ワザを使うときのコインの効果（v0.331 と同じ）',
                                          'damage_taken': 'ワザによって受けるダメージが増える効果（量と長さは、受けたワザの説明どおり）'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、受けた効果を 1 度だけ与える。はたらく番は、「オウムがえし」を使った番から数える', 'log': 'v0.331 と同じ項目（element は与える効果の種類）のあとに、与えるものの記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面', 'ほかの続く効果（ワザの禁止・ダメージを減らす・弱点や抵抗力を変える・特殊能力を止める など）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR76_REFERENCES),
)
TR76_MEMBERS = tuple((c.id, c.version) for c in _TR76_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR76_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR76_SET_ID, 1): ConventionSet(TR76_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR75_SET_ID, 1)].members if m != ("PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", 1)) + TR76_MEMBERS,
                                    description="v0.367 の開発用の部分的な集合: CS-KYUURA-PLAY-TR75@1 の 83 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 に入れかえた 83 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.368（docs/play-convention-tr77-v0.368.md）: コクーンの「どくをだす」などの返すダメージで、2 つ以上の「ダメージを受けたとき」の効果がはたらくときも、持ち主が順番を選ぶ（C34・C35。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J18）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR77@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.285 の PC-DAMAGE-TRIGGERS-OWNER-ORDER@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR77_SET_ID = "CS-KYUURA-PLAY-TR77"
TR77_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J18 の案 A: 返すダメージの場面でも、持ち主が順番を選ぶ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR77_REFERENCES = ('docs/play-convention-tr77-v0.368.md',
 'docs/play-stop-decision-sheet-v0.349.md',
 'docs/play-convention-tr36-v0.285.md',
 'docs/damage-reactions-poison-sleep-v0.119.md')

DAMAGE_TRIGGERS_OWNER_ORDER_RETURNED_ID = "PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED"

_TR77_CONVENTIONS = (
    Convention(DAMAGE_TRIGGERS_OWNER_ORDER_RETURNED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザのダメージ、または返すダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、処理する順番を選ぶ",
               content={'adoption': TR77_ADOPTION,
                        'applies_when': 'C34・C35 の停止コードで止める箇所で、PC-DAMAGE-TRIGGERS-OWNER-ORDER@1 と同じときと、返すダメージの枠の窓に、同じ持ち主の 2 つ以上の送る効果があり、効果を持つポケモンが重ならないとき',
                        'earlier_sites': 'PC-DAMAGE-TRIGGERS-OWNER-ORDER@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['returned_damage'],
                        'path_meanings': {'returned_damage': '前の番のワザの効果で返すダメージ（「どくをだす」など）の要素のあとの窓'},
                        'identification': '停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.285 と同じ項目（返すダメージの窓では、source は返す効果を与えたワザ）',
                                     'effect': 'v0.285 と同じ決定（deferred_order）で、持ち主が次に処理する効果を持つポケモンを 1 匹ずつ選ぶ。返すダメージの窓の効果をすべて処理してから、もとのワザの残りの効果にもどる',
                                     'order': '窓を開いたときに 1 回だけ、最初の決定の前に記録する'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['持ち主の違う効果が同じ窓にある場面（止める）', '1 匹のポケモンに 2 つ以上の効果がある場面（止める）', '同じワザで、前の窓ですでに送る効果を処理したあとの窓の場面（止める）',
                                      'ワザの実装が処理の途中で開く窓の場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-DAMAGE-TRIGGERS-OWNER-ORDER", 1),),
               scenes=('UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS',), references=TR77_REFERENCES),
)
TR77_MEMBERS = tuple((c.id, c.version) for c in _TR77_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR77_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR77_SET_ID, 1): ConventionSet(TR77_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR76_SET_ID, 1)].members if m != ("PC-DAMAGE-TRIGGERS-OWNER-ORDER", 1)) + TR77_MEMBERS,
                                    description="v0.368 の開発用の部分的な集合: CS-KYUURA-PLAY-TR76@1 の 83 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER@1 を、その箇所と新しい経路を持つ PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 に入れかえた 83 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.372（docs/play-convention-tr78-v0.372.md）: ［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュなどを決めるコインも、説明どおり投げる（T19b。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（T19b））。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR78@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.358 の PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR78_SET_ID = "CS-KYUURA-PLAY-TR78"
TR78_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（T19b） の案 A: コインは説明どおり投げ、結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR78_REFERENCES = ('docs/play-convention-tr78-v0.372.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/play-convention-tr67-v0.358.md',
 'docs/transparency-v0.9.md')

EVADED_EFFECT_COIN_FLIPPED_CARDS_ID = "PC-EVADED-EFFECT-COIN-FLIPPED-CARDS"

_TR78_CONVENTIONS = (
    Convention(EVADED_EFFECT_COIN_FLIPPED_CARDS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのダメージの要素の「とうめい」で相手の対戦ポケモンがそのワザを受けないと決まったあと、その相手のエネルギーカードのトラッシュ・ついているカードを手札にもどす効果・自分のカウンターをとりのぞいたあとの特殊状態だけを決めるコインも、説明どおり投げ、結果は使わない。ほかの場面は、PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 と同じ",
               content={'adoption': TR78_ADOPTION,
                        'applies_when': 'T19b の停止コードで止める箇所のうち、コインが決める処理が paths のどれかのとき',
                        'earlier_sites': 'PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['either_side_status_coin',
                                  'retreat_lock_element_coin',
                                  'whole_attack_status_coin',
                                  'whole_attack_statuses_coin',
                                  'special_poison_element_coin',
                                  'energy_discard_element_coin',
                                  'attached_cards_element_coin',
                                  'own_counter_status_coin'],
                        'path_meanings': {'energy_discard_element_coin': '相手の対戦ポケモンのエネルギーカードのトラッシュだけを決めるコイン（「ようかい」など）',
                                          'attached_cards_element_coin': '相手についているカードを手札にもどすことだけを決めるコイン（「ツイスター」）',
                                          'own_counter_status_coin': '自分のカウンターをとりのぞいたあとに、特殊状態だけを決めるコイン（「ほねこんぼう」）'},
                        'identification': '停止コード UNRESOLVED_EVADED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.358 と同じ項目（element は、受けないと決まった効果の種類）', 'effect': 'コインを説明どおり投げる。「おもて」でも、相手は効果を受けない', 'order': 'コインの前に記録する'},
                        'record': ['player', 'target_owner', 'pokemon_id', 'element'],
                        'unchanged': ['選ぶ個体へのエネルギーのトラッシュ・ワザの禁止・入れ替えなどを決めるコイン（止める）', 'ダメージや効果を受けない状態の相手へのコイン（v0.4b・HC3 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES", 1),),
               scenes=('UNRESOLVED_EVADED_EFFECT_COIN',), references=TR78_REFERENCES),
)
TR78_MEMBERS = tuple((c.id, c.version) for c in _TR78_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR78_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR78_SET_ID, 1): ConventionSet(TR78_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR77_SET_ID, 1)].members if m != ("PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES", 1)) + TR78_MEMBERS,
                                    description="v0.372 の開発用の部分的な集合: CS-KYUURA-PLAY-TR77@1 の 83 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 を、その箇所と新しい経路を持つ PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 に入れかえた 83 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.373（docs/play-convention-tr79-v0.373.md）: ダメージを受けないポケモンへの、［XXXXX］のコインと、「ほのおのかぜ」のコインも、説明どおり投げる（v0.4b。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（v0.4b））。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR79@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.328 の PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR79_SET_ID = "CS-KYUURA-PLAY-TR79"
TR79_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（v0.4b） の案 A: コインは説明どおり投げ、結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR79_REFERENCES = ('docs/play-convention-tr79-v0.373.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/play-convention-tr49-v0.328.md',
 'docs/unbounded-coins-heal-allocation-v0.118.md')

NULLIFIED_DAMAGE_COIN_FLIPPED_POWERS_ID = "PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS"

_TR79_CONVENTIONS = (
    Convention(NULLIFIED_DAMAGE_COIN_FLIPPED_POWERS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ダメージを受けないポケモンへのダメージだけを決めるコインは、ワザといっしょに使う特殊能力の「うら」が出るまでのコインと、ダメージのあとに選んだ控えへのコインも、説明どおり投げ、結果は使わない。ほかの場面は、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 と同じ",
               content={'adoption': TR79_ADOPTION,
                        'applies_when': 'v0.4b の停止コードで止める箇所のうち、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 と同じときと、コインが paths の新しい経路のとき',
                        'earlier_sites': 'PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['chosen_target', 'chosen_bench_coins', 'group_power_coins'],
                        'path_meanings': {'chosen_target': '先に選んだ 1 匹へのダメージだけを決めるコイン（v0.328 と同じ）',
                                          'chosen_bench_coins': '相手へのダメージのあとに選んだ控え 1 匹へのダメージだけを決めるコイン（「ほのおのかぜ」）',
                                          'group_power_coins': 'ワザといっしょに使う特殊能力（［XXXXX］）の、ダメージの追加を決めるコイン'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.328 と同じ項目', 'effect': 'コインを説明どおり投げる。ダメージは無効のまま', 'order': 'コインの前に記録する'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['控えへ続けて投げるコイン・配るダメージのコイン（止める）', '「とうめい」で受けないと決まったあとのコイン（T19b の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-NULLIFIED-DAMAGE-COIN-FLIPPED", 1),),
               scenes=('UNRESOLVED_PREVENTED_COIN_DAMAGE',), references=TR79_REFERENCES),
)
TR79_MEMBERS = tuple((c.id, c.version) for c in _TR79_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR79_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR79_SET_ID, 1): ConventionSet(TR79_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR78_SET_ID, 1)].members if m != ("PC-NULLIFIED-DAMAGE-COIN-FLIPPED", 1)) + TR79_MEMBERS,
                                    description="v0.373 の開発用の部分的な集合: CS-KYUURA-PLAY-TR78@1 の 83 規約のうち、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 を、その箇所と新しい経路を持つ PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1 に入れかえた 83 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.374（docs/play-convention-tr80-v0.374.md）: ［KEEP］でなくなる、エネルギーカードのトラッシュだけを決めるコインも、説明どおり投げる（KP2。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR80@1 だけに入れる
TR80_SET_ID = "CS-KYUURA-PLAY-TR80"
TR80_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K2 の案 A: コインは説明どおり投げ、結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR80_REFERENCES = ('docs/play-convention-tr80-v0.374.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/counter-keep-energy-protection-v0.101.md',
 'docs/play-convention-tr21-v0.268.md')

KEEP_VOIDED_DISCARD_COIN_FLIPPED_ID = "PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED"

_TR80_CONVENTIONS = (
    Convention(KEEP_VOIDED_DISCARD_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのコインが、相手のポケモンのエネルギーカードをトラッシュする効果だけを決め、その効果が［KEEP］でどれもなくなるときも、コインを説明どおり投げ、結果は使わない",
               content={'adoption': TR80_ADOPTION,
                        'applies_when': 'KP2 の停止コードで止める箇所のうち、ワザの、相手のポケモンのエネルギーカードを 1 枚トラッシュする要素のコインで、対象のポケモンのどれも［KEEP］で効果がなくなるとき',
                        'identification': '停止コード UNRESOLVED_KEEP_VOIDED_DISCARD_COIN の、上の箇所。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・対象の持ち主・対象のポケモンの場の番号）', 'effect': 'コインを説明どおり投げる。「おもて」なら、効果がなくなった記録を書き、トラッシュしない', 'order': 'コインの前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_ids'],
                        'unchanged': ['選んだポケモンへのトラッシュを決めるコイン（止める）', '［だつりょくえき］のコイン（止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_KEEP_VOIDED_DISCARD_COIN',), references=TR80_REFERENCES),
)
TR80_MEMBERS = tuple((c.id, c.version) for c in _TR80_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR80_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR80_SET_ID, 1): ConventionSet(TR80_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR79_SET_ID, 1)].members + TR80_MEMBERS,
                                    description="v0.374 の開発用の部分的な集合: CS-KYUURA-PLAY-TR79@1 の 83 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.375（docs/play-convention-tr81-v0.375.md）: ［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるコインも、説明どおり投げる（AP1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR81@1 だけに入れる
TR81_SET_ID = "CS-KYUURA-PLAY-TR81"
TR81_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K3 の案 A: コインは説明どおり投げ、結果は使わない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR81_REFERENCES = ('docs/play-convention-tr81-v0.375.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/damage-reactions-poison-sleep-v0.119.md',
 'docs/play-convention-tr21-v0.268.md')

DISCARD_PROTECTED_COIN_FLIPPED_ID = "PC-DISCARD-PROTECTED-COIN-FLIPPED"

_TR81_CONVENTIONS = (
    Convention(DISCARD_PROTECTED_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのコインが、トラッシュにあるカードを動かす効果だけを決め、そのカードが［アレルギーほうし］で効果を受けないときも、コインを説明どおり投げ、結果は使わない",
               content={'adoption': TR81_ADOPTION,
                        'applies_when': 'AP1 の停止コードで止める箇所のうち、コインが決める要素が、どれもトラッシュのカードを動かすことだけのとき',
                        'identification': '停止コード UNRESOLVED_DISCARD_PROTECTED_COIN の、上の箇所。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・［アレルギーほうし］を持つポケモンの場の番号）', 'effect': 'コインを説明どおり投げる。「おもて」でも、トラッシュのカードは動かない', 'order': 'コインの前に記録する'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['コインが、ほかの移動の効果もいっしょに決める場面（止める）', '宣言する特殊能力（AP2。止める）', 'ポケモンタワーで効果が消える場面（今までどおり投げない）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_DISCARD_PROTECTED_COIN',), references=TR81_REFERENCES),
)
TR81_MEMBERS = tuple((c.id, c.version) for c in _TR81_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR81_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR81_SET_ID, 1): ConventionSet(TR81_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR80_SET_ID, 1)].members + TR81_MEMBERS,
                                    description="v0.375 の開発用の部分的な集合: CS-KYUURA-PLAY-TR80@1 の 84 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.376（docs/play-convention-tr82-v0.376.md）: 「ゆびをふる」で、ベンチに空きがないときの「いっしょにあそぼ」を写すと、写せて、ワザは失敗する（HC9。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K10）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR82@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.360 の PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR82_SET_ID = "CS-KYUURA-PLAY-TR82"
TR82_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K10 の案 A: 写せる。ベンチに空きがないので、ワザは失敗する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR82_REFERENCES = ('docs/play-convention-tr82-v0.376.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/play-convention-tr69-v0.360.md',
 'docs/baby-rules-evolution-v0.114.md')

COPIED_ATTACK_FAILS_BY_ITS_TEXT_ID = "PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT"

_TR82_CONVENTIONS = (
    Convention(COPIED_ATTACK_FAILS_BY_ITS_TEXT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「ほかに必要な条件がたりないときには使えない」と書く写すワザで、「自分のベンチに空きがないとき、このワザは失敗する」と書くワザを、ベンチに空きがないときも写せる。写したワザは、説明どおり失敗する。ほかの場面は、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 と同じ",
               content={'adoption': TR82_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 と同じときと、写すワザが「自分のベンチに空きがないとき、このワザは失敗する」と書いていて、ベンチに空きがないとき',
                        'earlier_sites': 'PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['return_to_hand_without_card', 'bench_full'],
                        'path_meanings': {'return_to_hand_without_card': '写したワザの、自分のエネルギーカードを手札にもどす処理で、選べるカードがない（v0.360 と同じ）', 'bench_full': '写したワザの、ベンチに出す処理で、ベンチに空きがない（説明が失敗と書く）'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.360 と同じ項目', 'choice': 'そのワザを選べる', 'effect': '写したあと、ワザを失敗にする（番は終わる）'},
                        'record': ['player', 'source', 'copied', 'pokemon_id'],
                        'unchanged': ['「使えない」と書く条件がたりないワザ（選べない）', '「はがしてすてる」ワザ・写すワザをさらに写す場面など、HC9 のほかの場面（止める）', '自分の進化前のワザ（PE2）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-RETURN-WITHOUT-CARD-FAILS", 1),),
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR82_REFERENCES),
)
TR82_MEMBERS = tuple((c.id, c.version) for c in _TR82_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR82_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR82_SET_ID, 1): ConventionSet(TR82_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR81_SET_ID, 1)].members if m != ("PC-COPIED-RETURN-WITHOUT-CARD-FAILS", 1)) + TR82_MEMBERS,
                                    description="v0.376 の開発用の部分的な集合: CS-KYUURA-PLAY-TR81@1 の 85 規約のうち、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 を、その箇所と新しい経路を持つ PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 に入れかえた 85 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.377（docs/play-convention-tr83-v0.377.md）: 「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなればきぜつする（AL1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR83@1 だけに入れる
TR83_SET_ID = "CS-KYUURA-PLAY-TR83"
TR83_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K6 の案 A: きぜつして、トラッシュに置く。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR83_REFERENCES = ('docs/play-convention-tr83-v0.377.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/active-leave-locks-v0.93.md')

LEAVE_LOCKED_POKEMON_KNOCKED_OUT_ID = "PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT"

_TR83_CONVENTIONS = (
    Convention(LEAVE_LOCKED_POKEMON_KNOCKED_OUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "きぜつの例外を書いていない「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなれば、「きぜつ」してトラッシュに置く",
               content={'adoption': TR83_ADOPTION,
                        'applies_when': 'AL1 の停止コードで止める場面（きぜつの例外を書いていない「バトル場をはなれられない」効果を受けたバトル場のポケモンの、きぜつの処理）',
                        'identification': '停止コード UNRESOLVED_LEAVE_LOCK_KNOCKOUT。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（持ち主・きぜつするポケモンの場の番号）', 'effect': 'ほかのポケモンと同じ、きぜつの処理をする（トラッシュ・サイド・交代）', 'order': 'そのポケモンのきぜつの処理のすぐ前に記録する'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['きぜつの例外を書いている効果（今までどおり、きぜつする）', 'きぜつのほかで、バトル場をはなれること（今までどおり、はなれられない）', '［ずらかる］と重なる場面（AL3。止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LEAVE_LOCK_KNOCKOUT',), references=TR83_REFERENCES),
)
TR83_MEMBERS = tuple((c.id, c.version) for c in _TR83_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR83_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR83_SET_ID, 1): ConventionSet(TR83_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR82_SET_ID, 1)].members + TR83_MEMBERS,
                                    description="v0.377 の開発用の部分的な集合: CS-KYUURA-PLAY-TR82@1 の 85 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.378（docs/play-convention-tr84-v0.378.md）: ワザを使うときのコインを、［XXXXX］のコインより先に投げ、ワザが失敗したら［XXXXX］のコインは投げない（XP1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR84@1 だけに入れる
TR84_SET_ID = "CS-KYUURA-PLAY-TR84"
TR84_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K8 の案 A: ワザを使うときのコイン（こんらん・「えんまく」・ベイビィポケモンのルール・クチバシティジム）が先。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR84_REFERENCES = ('docs/play-convention-tr84-v0.378.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/unbounded-coins-heal-allocation-v0.118.md',
 'docs/play-convention-tr39-v0.289.md')

ATTACK_FAILURE_COINS_BEFORE_POWER_COINS_ID = "PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS"

_TR84_CONVENTIONS = (
    Convention(ATTACK_FAILURE_COINS_BEFORE_POWER_COINS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザを使うときのコイン（こんらん・ワザを失敗させる効果・ベイビィポケモンのルール・クチバシティジム）を先に投げる。ワザが失敗したら、［XXXXX］のコインは投げない",
               content={'adoption': TR84_ADOPTION,
                        'applies_when': 'XP1 の停止コードで止める場面（コインでダメージの追加を決める、ワザといっしょに使う特殊能力を使い、ワザを使うときのコインもあるとき）',
                        'identification': '停止コード UNRESOLVED_GROUP_POWER_COIN_ORDER。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使うプレイヤー・ワザ・ワザを使うポケモンの場の番号・特殊能力を持つポケモンの場の番号）', 'effect': 'ワザを使うときのコインを先に投げる。ワザが失敗したら、特殊能力のコインを投げない', 'order': 'ワザと特殊能力の宣言のあと、どのコインよりも前に記録する'},
                        'record': ['player', 'source', 'pokemon_id', 'pokemon_ids'],
                        'unchanged': ['ワザを使うときのコインがない場面（今までどおり）', '特殊能力を使わない、同じワザ（今までどおり）', 'コインを投げない、ワザといっしょに使う特殊能力（今までどおり）', '変わり身の術との順番（NT1。既存の規約）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_GROUP_POWER_COIN_ORDER',), references=TR84_REFERENCES),
)
TR84_MEMBERS = tuple((c.id, c.version) for c in _TR84_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR84_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR84_SET_ID, 1): ConventionSet(TR84_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR83_SET_ID, 1)].members + TR84_MEMBERS,
                                    description="v0.378 の開発用の部分的な集合: CS-KYUURA-PLAY-TR83@1 の 86 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.379（docs/play-convention-tr85-v0.379.md）: 先攻の最初の番の「スケッチ」は、使うことはできるが失敗する（SK1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K9）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR85@1 だけに入れる
TR85_SET_ID = "CS-KYUURA-PLAY-TR85"
TR85_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K9 の案 A: 失敗する（番は終わる）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR85_REFERENCES = ('docs/play-convention-tr85-v0.379.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/sketch-perish-song-history-v0.100.md')

SKETCH_FAILS_ON_FIRST_TURN_ID = "PC-SKETCH-FAILS-ON-FIRST-TURN"

_TR85_CONVENTIONS = (
    Convention(SKETCH_FAILS_ON_FIRST_TURN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "先攻の最初の番に「スケッチ」を使うと、前の相手の番がないので、ワザは失敗する",
               content={'adoption': TR85_ADOPTION,
                        'applies_when': 'SK1 の停止コードで止める場面のうち、前の相手の番がないとき（先攻の最初の番）',
                        'paths': ['first_turn'],
                        'identification': '停止コード UNRESOLVED_SKETCH_PRESENCE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使うプレイヤー・ワザ・ワザを使うポケモンの場の番号・経路）', 'effect': 'ワザは失敗する。使ったことになり、番は終わる', 'order': 'ワザの失敗のすぐ前に記録する'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['前の相手の番の途中に場に出た・出し直した・うらのカードがあった場面（SK1。止める）', '今の番に場に出た場面（今までどおり、失敗する）', 'まねたワザを「スケッチ」で使う場面（SK2。止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SKETCH_PRESENCE',), references=TR85_REFERENCES),
)
TR85_MEMBERS = tuple((c.id, c.version) for c in _TR85_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR85_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR85_SET_ID, 1): ConventionSet(TR85_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR84_SET_ID, 1)].members + TR85_MEMBERS,
                                    description="v0.379 の開発用の部分的な集合: CS-KYUURA-PLAY-TR84@1 の 87 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.380（docs/play-convention-tr86-v0.380.md）: 「やみのはどう」を受けない相手のポケモンの特殊能力は、止まらない（DW2。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR86@1 だけに入れる
TR86_SET_ID = "CS-KYUURA-PLAY-TR86"
TR86_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K7 の案 A: 受けないポケモンの特殊能力は止まらず、ほかのポケモンの特殊能力は止まる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR86_REFERENCES = ('docs/play-convention-tr86-v0.380.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/power-suppression-lasting-locks-v0.92.md',
 'docs/play-convention-tr47-v0.324.md')

FIELD_SUPPRESSION_SPARES_PROTECTED_ID = "PC-FIELD-SUPPRESSION-SPARES-PROTECTED"

_TR86_CONVENTIONS = (
    Convention(FIELD_SUPPRESSION_SPARES_PROTECTED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「やみのはどう」を使ったとき、相手のワザの効果を受けないポケモンの特殊能力は止まらない。ほかのポケモンの特殊能力は止まる",
               content={'adoption': TR86_ADOPTION,
                        'applies_when': 'DW2 の停止コードで止める場面のうち、相手のポケモンが、ワザの効果を受けないと決まっているとき',
                        'identification': '停止コード UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使うプレイヤー・ワザ・相手のプレイヤー・効果を受けないポケモンの場の番号とカード）', 'effect': '記録のポケモンの特殊能力は、この効果で止まらない。ほかのポケモンの特殊能力は止まる', 'order': '効果を与える記録のすぐ前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_ids', 'cards'],
                        'unchanged': ['受けるかをコインで決める［とうめい］のポケモンがいる場面（DW2。止める）', 'あとから場に出た・進化したポケモン（DW1。既存の規約で、止まる）', 'このワザできぜつするポケモン（DW3。止める）', 'ふしぎなガス（別の停止コード）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON',), references=TR86_REFERENCES),
)
TR86_MEMBERS = tuple((c.id, c.version) for c in _TR86_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR86_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR86_SET_ID, 1): ConventionSet(TR86_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR85_SET_ID, 1)].members + TR86_MEMBERS,
                                    description="v0.380 の開発用の部分的な集合: CS-KYUURA-PLAY-TR85@1 の 88 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.381（docs/play-convention-tr87-v0.381.md）: 写したワザの「次の自分の番の、別のワザのダメージを変える」効果は、写したポケモンが持つ（HC9。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K15）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR87@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.282 の PC-COPIED-SELF-ATTACK-LOCK-HELD@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR87_SET_ID = "CS-KYUURA-PLAY-TR87"
TR87_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K15 の案 A: 使える。次の自分の番に、また同じカードのワザを写して使ったら、ダメージが変わる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR87_REFERENCES = ('docs/play-convention-tr87-v0.381.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/play-convention-tr33-v0.282.md',
 'docs/copied-lasting-effects-v0.279.md')

COPIED_NEXT_TURN_EFFECTS_HELD_ID = "PC-COPIED-NEXT-TURN-EFFECTS-HELD"

_TR87_CONVENTIONS = (
    Convention(COPIED_NEXT_TURN_EFFECTS_HELD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ほかのワザを自分のワザとして使うワザで、「次の自分の番、このカードが使う（別のワザ）のダメージは…」と書くワザを使ったら、その効果は使ったポケモンが持つ。次の自分の番に、そのポケモンが同じカードのその別のワザを写して使ったら、ダメージが変わる。ほかの場面は、PC-COPIED-SELF-ATTACK-LOCK-HELD@1 と同じ",
               content={'adoption': TR87_ADOPTION,
                        'applies_when': '相手のワザ・受けたワザ・前の番に使われたワザを自分のワザとして使う要素で、写すワザの効果が paths のどれかのとき',
                        'earlier_sites': 'PC-COPIED-SELF-ATTACK-LOCK-HELD@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_self_attack_lock', 'copied_next_turn_damage'],
                        'path_meanings': {'copied_next_turn_damage': '写したワザの、次の自分の番に同じカードの別のワザのダメージを変える効果（「たかくとぶ」・「つるぎのまい」・「きあいだめ」など）'},
                        'identification': '停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.282 と同じ項目（ワザを使ったプレイヤー・宣言したワザ・使ったポケモンの場の番号・写したワザ）', 'effect': '写したワザを印刷したカードの id とワザの位置で、効果を使ったポケモンに与える', 'order': '効果を与える記録のすぐ前に記録する'},
                        'record': ['player', 'source', 'pokemon_id', 'copied'],
                        'unchanged': ['ワンリキーの「きあいいっぱつ」・「ロックオン」・場に出てから1回しか使えないワザ（止める）', '写したポケモンが、同じ名前の自分のワザを使ったとき（変わらない）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-SELF-ATTACK-LOCK-HELD", 1),),
               scenes=('UNSUPPORTED_COPIED_ATTACK', 'UNSUPPORTED_MIRROR_MOVE_ATTACK'), references=TR87_REFERENCES),
)
TR87_MEMBERS = tuple((c.id, c.version) for c in _TR87_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR87_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR87_SET_ID, 1): ConventionSet(TR87_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR86_SET_ID, 1)].members if m != ("PC-COPIED-SELF-ATTACK-LOCK-HELD", 1)) + TR87_MEMBERS,
                                    description="v0.381 の開発用の部分的な集合: CS-KYUURA-PLAY-TR86@1 の 89 規約のうち、PC-COPIED-SELF-ATTACK-LOCK-HELD@1 を、その箇所と新しい経路を持つ PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 に入れかえた 89 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.382（docs/play-convention-tr88-v0.382.md）: はんげきのツメのダメージカウンターによるきぜつを、ワザによるきぜつと同時のきぜつとして処理する（C18。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR88@1 だけに入れる
TR88_SET_ID = "CS-KYUURA-PLAY-TR88"
TR88_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K4 の案 A: 同時のきぜつとして処理し、勝ち負けの表で決める。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR88_REFERENCES = ('docs/play-convention-tr88-v0.382.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/pokemon-tools-stadiums-v0.81.md',
 'docs/both-win-v0.245.md')

COUNTER_CLAW_SIMULTANEOUS_KNOCKOUT_ID = "PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT"

_TR88_CONVENTIONS = (
    Convention(COUNTER_CLAW_SIMULTANEOUS_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのダメージできぜつするポケモンのはんげきのツメで、ワザを使ったポケモンもきぜつするとき、2 つを同時のきぜつとして処理し、勝ち負けを p.311 の表で決める",
               content={'adoption': TR88_ADOPTION,
                        'applies_when': 'C18 の停止コードで止める場面のうち、はんげきのツメのダメージカウンターでワザを使ったプレイヤーの対戦ポケモンもきぜつし、どちらを先に処理するかで勝ち負けが変わるとき',
                        'identification': '停止コード UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（はんげきのツメの持ち主・ワザ・つけているポケモンの場の番号・ダメージカウンターをのせるポケモンの持ち主と場の番号）',
                                     'effect': 'ダメージカウンターをのせ、ワザのあとのきぜつの判定で、2 匹をまとめてきぜつさせる。サイドを取る順番・勝ち負けは、今までの同時のきぜつと同じ',
                                     'order': 'コインの「おもて」のあと、ダメージカウンターをのせるすぐ前に記録する'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'target'],
                        'unchanged': ['同じきぜつの判定ではたらくほかの効果（こんじょう・きあいのハチマキなど）がある場面（C18。止める）', '勝ち負けが変わらない場面（今までどおり、同じ順番で処理する）', '特殊能力の「はんげき」（v0.243〜v0.245 の処理のまま）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT',), references=TR88_REFERENCES),
)
TR88_MEMBERS = tuple((c.id, c.version) for c in _TR88_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR88_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR88_SET_ID, 1): ConventionSet(TR88_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR87_SET_ID, 1)].members + TR88_MEMBERS,
                                    description="v0.382 の開発用の部分的な集合: CS-KYUURA-PLAY-TR87@1 の 89 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.383（docs/play-convention-tr89-v0.383.md）: ［こんじょう］を、残りHPがなくなった時点で使い、「おもて」なら同じワザの残りの効果を受ける（G37。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR89@1 だけに入れる
TR89_SET_ID = "CS-KYUURA-PLAY-TR89"
TR89_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K5 の案 A: 残りHPがなくなった時点で使うかを決める。「おもて」なら残りHP「10」になり、そのあとの効果も受ける。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR89_REFERENCES = ('docs/play-convention-tr89-v0.383.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/guts-v0.11.md',
 'docs/play-convention-tr44-v0.294.md',
 'docs/play-convention-tr53-v0.332.md')

GUTS_AT_HP_ZERO_ID = "PC-GUTS-AT-HP-ZERO"

_TR89_CONVENTIONS = (
    Convention(GUTS_AT_HP_ZERO_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手のワザのダメージで残りHPがなくなったポケモンが、同じワザの効果の対象になるとき、［こんじょう］を使うかをその直前に決める。「おもて」なら残りHPが「10」になり、そのあとの効果も受ける",
               content={'adoption': TR89_ADOPTION,
                        'applies_when': 'G37 の停止コードで止める場面のうち、ワザの効果の要素が、残りHPがなくなった［こんじょう］を使えるポケモンに当たるとき',
                        'paths': ['attack_element_target'],
                        'identification': '停止コード UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ポケモンの持ち主・場の番号・ワザ）',
                                     'effect': '持ち主が［こんじょう］を使うかを決める。「おもて」なら残りHPが「10」になり、その効果から順に受ける。使わない・「うら」なら、そのあとの効果を受けず、ワザのあとにきぜつする。同じワザのきぜつの判定では、もう一度使えない',
                                     'order': '効果の要素の前。答えのすぐあとに記録し、宣言・コイン・結果が続く'},
                        'record': ['player', 'pokemon_id', 'source'],
                        'unchanged': ['ダメージだけのワザの［こんじょう］（今までどおり、ワザのあとに使う）', 'きあいのハチマキ・学習装置・みちづれなど、同じきぜつの判定のほかの効果と重なる場面（止める）', 'トレーナーの「キョウ」のどくの場面（G37。止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT',), references=TR89_REFERENCES),
)
TR89_MEMBERS = tuple((c.id, c.version) for c in _TR89_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR89_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR89_SET_ID, 1): ConventionSet(TR89_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR88_SET_ID, 1)].members + TR89_MEMBERS,
                                    description="v0.383 の開発用の部分的な集合: CS-KYUURA-PLAY-TR88@1 の 90 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.384（docs/play-convention-tr90-v0.384.md）: 「オウムがえし」は、ほかのワザを使うワザを受けたとき、実際に処理したワザを出す（MM1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K12）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR90@1 だけに入れる
TR90_SET_ID = "CS-KYUURA-PLAY-TR90"
TR90_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K12 の案 A: 実際に処理したワザ（「みずでっぽう」）を出す。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR90_REFERENCES = ('docs/play-convention-tr90-v0.384.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/history-attacks-v0.62.md',
 'docs/play-convention-tr19-v0.266.md')

MIRROR_MOVE_USES_PROCESSED_ATTACK_ID = "PC-MIRROR-MOVE-USES-PROCESSED-ATTACK"

_TR90_CONVENTIONS = (
    Convention(MIRROR_MOVE_USES_PROCESSED_ATTACK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ほかのワザを自分のワザとして使うワザを受けたポケモンが、次の自分の番に「オウムがえし」を使うと、宣言したワザではなく、実際に処理したワザを出す",
               content={'adoption': TR90_ADOPTION,
                        'applies_when': 'MM1 の停止コードで止める場面のうち、受けたワザの宣言したワザと処理したワザが違うとき',
                        'paths': ['copied_attack'],
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使うプレイヤー・宣言したワザ・ワザを使うポケモンの場の番号・出すワザ）', 'effect': '受けた記録の、処理したワザを出す', 'order': 'ワザを出す記録（copy_attack）の前に記録する'},
                        'record': ['player', 'source', 'pokemon_id', 'copied'],
                        'unchanged': ['ダメージだけを受けなかったワザ（MM1。止める）', '出すワザの条件・必要なエネルギーの扱い（MM2。既存の規約のとおり）', '「スケッチ」が写すワザ（SK2。止める）', 'オニスズメなどの、受けたダメージと効果を与える「オウムがえし」', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK',), references=TR90_REFERENCES),
)
TR90_MEMBERS = tuple((c.id, c.version) for c in _TR90_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR90_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR90_SET_ID, 1): ConventionSet(TR90_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR89_SET_ID, 1)].members + TR90_MEMBERS,
                                    description="v0.384 の開発用の部分的な集合: CS-KYUURA-PLAY-TR89@1 の 91 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.385（docs/play-convention-tr91-v0.385.md）: 「スケッチ」で写した「オウムがえし」を、ドーブルのワザとして説明どおり使う（HC9。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K11）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR91@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.376 の PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR91_SET_ID = "CS-KYUURA-PLAY-TR91"
TR91_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K11 の案 A: 「オウムがえし」を、ドーブルのワザとして説明どおり使う。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR91_REFERENCES = ('docs/play-convention-tr91-v0.385.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/play-convention-tr82-v0.376.md',
 'docs/sketch-perish-song-history-v0.100.md')

COPIED_ATTACK_FOLLOWS_ITS_TEXT_ID = "PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT"

_TR91_CONVENTIONS = (
    Convention(COPIED_ATTACK_FOLLOWS_ITS_TEXT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「スケッチ」で「オウムがえし」を使うと、使ったポケモンが前の相手の番に受けたワザと同じワザを出す。受けたワザがなければ、何も起こらない。ほかの場面は、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 と同じ",
               content={'adoption': TR91_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 と同じときと、「スケッチ」で写すワザが「前の相手の番で受けた「ワザ」と同じ「ワザ」をだす」ワザのとき',
                        'earlier_sites': 'PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['return_to_hand_without_card', 'bench_full', 'sketch_mirror_move'],
                        'path_meanings': {'sketch_mirror_move': '「スケッチ」で写すワザが、受けたワザと同じワザを出すワザ（「オウムがえし」）'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.376 と同じ項目（ワザを使ったプレイヤー・宣言したワザ・写したワザ・ポケモンの場の番号）', 'effect': '写したワザを説明どおり処理する。出すのは、「スケッチ」を使ったポケモンが受けたワザ', 'order': '「スケッチ」では、写す記録（copy_attack）のすぐ前に記録する'},
                        'record': ['player', 'source', 'copied', 'pokemon_id'],
                        'unchanged': ['「スケッチ」で写した「オウムがえし」で出すワザが、ほかのワザを使うワザで受けたもの（MM1。止める）', '「ゆびをふる」などで「オウムがえし」を選ぶ場面・「はがしてすてる」ワザなど、HC9 のほかの場面（止める）', 'まねたワザを「スケッチ」で使う場面（SK2。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT", 1),),
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR91_REFERENCES),
)
TR91_MEMBERS = tuple((c.id, c.version) for c in _TR91_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR91_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR91_SET_ID, 1): ConventionSet(TR91_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR90_SET_ID, 1)].members if m != ("PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT", 1)) + TR91_MEMBERS,
                                    description="v0.385 の開発用の部分的な集合: CS-KYUURA-PLAY-TR90@1 の 92 規約のうち、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 を、その箇所と新しい経路を持つ PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 に入れかえた 92 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.386（docs/play-convention-tr92-v0.386.md）: おもてのカードがある山札の上に置くカードは、うらにする（FU4。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K14）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR92@1 だけに入れる
TR92_SET_ID = "CS-KYUURA-PLAY-TR92"
TR92_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K14 の案 A: のせるカードはうらにして置き、下のおもてのカードはおもてのままにする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR92_REFERENCES = ('docs/play-convention-tr92-v0.386.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/flash-faceup-deck-v0.126.md',
 'docs/play-convention-tr43-v0.293.md')

CARD_PLACED_FACE_DOWN_ON_FACE_UP_DECK_ID = "PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK"

_TR92_CONVENTIONS = (
    Convention(CARD_PLACED_FACE_DOWN_ON_FACE_UP_DECK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「フラッシュ」でおもてにしたカードがある山札の上に別のカードを置くとき、置くカードはうらにする。下のおもてのカードはおもてのままで、上のカードがなくなれば、また見える",
               content={'adoption': TR92_ADOPTION,
                        'applies_when': 'FU4 の停止コードで止める場面（おもてのカードがある山札の上に、別のカードを置くとき）',
                        'identification': '停止コード UNRESOLVED_FACE_UP_DECK_PLACE_TOP。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（山札の持ち主・おもてのカードの枚数）', 'effect': '置いたカードはうらになる。いちばん上のおもてのカードは見えなくなる。うらのカードが山札をはなれれば、下のおもてのカードがまた見える', 'order': 'カードを置くすぐ前に記録する'},
                        'record': ['player', 'available'],
                        'unchanged': ['見てもどす・並べ替える（FU5）、サイドなどへ移す（FU6）、下のおもてのカードを確かめる（FU2）場面（止める）', '上から 2 枚以上をまとめて引くとき（FU3。既存の規約のとおり、見えなかったおもてのカードを公開する）', 'おもてのカードがない山札（今までどおり）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_FACE_UP_DECK_PLACE_TOP',), references=TR92_REFERENCES),
)
TR92_MEMBERS = tuple((c.id, c.version) for c in _TR92_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR92_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR92_SET_ID, 1): ConventionSet(TR92_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR91_SET_ID, 1)].members + TR92_MEMBERS,
                                    description="v0.386 の開発用の部分的な集合: CS-KYUURA-PLAY-TR91@1 の 92 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.387（docs/play-convention-tr93-v0.387.md）: ［すごいへんしん］のメタモンは、［へんしん］のメタモンの姿になっても、写した［へんしん］を使えない（SV3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K13）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR93@1 だけに入れる
TR93_SET_ID = "CS-KYUURA-PLAY-TR93"
TR93_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K13 の案 A: 選んだメタモンと同じカードとしてあつかう。ただし、写した［へんしん］は使えない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR93_REFERENCES = ('docs/play-convention-tr93-v0.387.md',
 'docs/play-stop-decision-sheet-v0.370.md',
 'docs/super-transform-dark-pulse-v0.124.md',
 'docs/play-convention-tr74-v0.365.md')

COPIED_TRANSFORM_NOT_USABLE_ID = "PC-COPIED-TRANSFORM-NOT-USABLE"

_TR93_CONVENTIONS = (
    Convention(COPIED_TRANSFORM_NOT_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で［へんしん］を持つメタモンを選ぶと、そのメタモンと同じカードとしてあつかう。写した［へんしん］は使えず、続けて相手の対戦ポケモンの姿にはならない",
               content={'adoption': TR93_ADOPTION,
                        'applies_when': 'SV3 の停止コードで止める場面のうち、［すごいへんしん］で選んだポケモンが［へんしん］を持つとき',
                        'paths': ['copied_transform'],
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（持ち主・姿が変わったポケモンの場の番号・変身のもとの場の番号）', 'effect': '選んだメタモンの姿（名前・HP・タイプ・弱点・にげるエネルギー）になる。写した［へんしん］は、はたらかない', 'order': 'その姿になった操作の終わりに記録する。同じ組が続くあいだは、もう一度書かない'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['［すごいへんしん］を持つメタモンを選ぶ場面・回数に限りのある力を写す場面（SV3。止める）', 'すでに変身しているポケモン・自分自身を選ぶ場面（SV1。止める）', '選んだメタモンの姿があとで変わる場面（SV2。止める）', '化石のメタモンどうし（今までどおり）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER',), references=TR93_REFERENCES),
)
TR93_MEMBERS = tuple((c.id, c.version) for c in _TR93_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR93_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR93_SET_ID, 1): ConventionSet(TR93_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR92_SET_ID, 1)].members + TR93_MEMBERS,
                                    description="v0.387 の開発用の部分的な集合: CS-KYUURA-PLAY-TR92@1 の 93 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.390（docs/play-convention-tr94-v0.390.md）: ［とうめい］で受けないと決まったあとの、相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げる（T19b。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR94@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.372 の PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR94_SET_ID = "CS-KYUURA-PLAY-TR94"
TR94_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L1 の案 A: コインは説明どおり投げ、結果は使わない。相手の対戦ポケモンへの効果を決めるほかのコインも同じ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR94_REFERENCES = ('docs/play-convention-tr94-v0.390.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/play-convention-tr78-v0.372.md',
 'docs/transparency-v0.9.md')

EVADED_EFFECT_COIN_FLIPPED_OPPONENT_ID = "PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT"

_TR94_CONVENTIONS = (
    Convention(EVADED_EFFECT_COIN_FLIPPED_OPPONENT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのダメージの要素の「とうめい」で相手の対戦ポケモンがそのワザを受けないと決まったあと、その相手への効果だけを決めるコインは、効果の種類やワザのほかの処理（自分へのダメージなど）によらず、説明どおり投げ、結果は使わない。今までの場面は、PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 と同じ",
               content={'adoption': TR94_ADOPTION,
                        'applies_when': 'T19b の停止コードで止める箇所のうち、コインが決めるのが相手の対戦ポケモンへのダメージ・効果だけのとき',
                        'earlier_sites': 'PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['either_side_status_coin',
                                  'retreat_lock_element_coin',
                                  'whole_attack_status_coin',
                                  'whole_attack_statuses_coin',
                                  'special_poison_element_coin',
                                  'energy_discard_element_coin',
                                  'attached_cards_element_coin',
                                  'own_counter_status_coin',
                                  'opponent_effect_coin',
                                  'whole_attack_effect_coin'],
                        'path_meanings': {'opponent_effect_coin': '相手の対戦ポケモンへの効果だけを決める、要素のコイン（特殊状態・ワザやエネルギーの禁止・ワザを使うときのコイン・入れ替え・マーカーなど。「どくばりタックル」「スミをかける」など）',
                                          'whole_attack_effect_coin': '相手の対戦ポケモンへのダメージ・効果だけを決める、ワザ全体のコイン'},
                        'identification': '停止コード UNRESOLVED_EVADED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.372 と同じ項目（element は、受けないと決まった効果の種類）', 'effect': 'コインを説明どおり投げる。「おもて」でも、相手は効果を受けない。選ぶ決定は出さない', 'order': 'コインの前に記録する'},
                        'record': ['player', 'target_owner', 'pokemon_id', 'element'],
                        'unchanged': ['自分への処理（「どくばりタックル」の自分への 20 ダメージなど。今までどおり）', '相手の控えポケモンへの効果を決めるコイン', '「ダメージを受けない」「ワザをうけない」状態の相手へのコイン（別の問い）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-EVADED-EFFECT-COIN-FLIPPED-CARDS", 1),),
               scenes=('UNRESOLVED_EVADED_EFFECT_COIN',), references=TR94_REFERENCES),
)
TR94_MEMBERS = tuple((c.id, c.version) for c in _TR94_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR94_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR94_SET_ID, 1): ConventionSet(TR94_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR93_SET_ID, 1)].members if m != ("PC-EVADED-EFFECT-COIN-FLIPPED-CARDS", 1)) + TR94_MEMBERS,
                                    description="v0.390 の開発用の部分的な集合: CS-KYUURA-PLAY-TR93@1 の 94 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 を、その箇所と新しい経路を持つ PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1 に入れかえた 94 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.391（docs/play-convention-tr95-v0.391.md）: ピクシーの「ゆびをふる」は、相手のどのワザも必要な条件がたりなければ使えない（HC9。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR95@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.385 の PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR95_SET_ID = "CS-KYUURA-PLAY-TR95"
TR95_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L4 の案 A: 必要な条件がたりないので、「ゆびをふる」を使えない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR95_REFERENCES = ('docs/play-convention-tr95-v0.391.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/held-cards-v0.31.md',
 'docs/play-convention-tr91-v0.385.md')

COPIED_ATTACK_FOLLOWS_BOTH_TEXTS_ID = "PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS"

_TR95_CONVENTIONS = (
    Convention(COPIED_ATTACK_FOLLOWS_BOTH_TEXTS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "説明が「ほかに必要な条件…がたりないときには使えない」と書くワザで、相手のワザの条件（決まった枚数のエネルギーカードをトラッシュするなど）がたりないなら、そのワザを選べない。どのワザもたりないなら使えない。ほかの場面は、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 と同じ",
               content={'adoption': TR95_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 と同じときと、説明が「ほかに必要な条件…がたりないときには使えない」と書くワザで、相手の対戦ポケモンのワザの条件がたりないとき',
                        'earlier_sites': 'PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['return_to_hand_without_card', 'bench_full', 'sketch_mirror_move', 'requirements_lacking'],
                        'path_meanings': {'requirements_lacking': '説明が「ほかに必要な条件…がたりないときには使えない」と書くワザで、相手のワザの条件（決まった枚数のエネルギーカードのトラッシュなど）がたりない（ピクシーの「ゆびをふる」）'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.385 と同じ項目。requirements_lacking では、選べなくなったワザごとに記録する（どのワザも条件がたりず宣言できないときは、状態が変わらないので記録しない）',
                                     'effect': '条件がたりないワザは選べない。どのワザもたりなければ、宣言を受け付けない（COPIED_ATTACK_CONDITIONS）。番は終わらない',
                                     'order': '宣言の前に確かめる'},
                        'record': ['player', 'source', 'copied', 'pokemon_id'],
                        'unchanged': ['条件がたりるワザ・条件が決まらないワザが 1 つでもある場面（今までどおり）', '条件を書かないワザ（ピッピの「ゆびをふる」・「ちょうのうりょく」など。今までどおり）', '「ゆびをふる」などで「オウムがえし」を選ぶ場面など、HC9 のほかの場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT", 1),),
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR95_REFERENCES),
)
TR95_MEMBERS = tuple((c.id, c.version) for c in _TR95_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR95_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR95_SET_ID, 1): ConventionSet(TR95_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR94_SET_ID, 1)].members if m != ("PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT", 1)) + TR95_MEMBERS,
                                    description="v0.391 の開発用の部分的な集合: CS-KYUURA-PLAY-TR94@1 の 94 規約のうち、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 を、その箇所と新しい経路を持つ PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 に入れかえた 94 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.392（docs/play-convention-tr96-v0.392.md）: 「どく」のポケモンが、ダメージの違う「どく」を受けたら、新しく受けた「どく」に置きかわる（TP3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR96@1 だけに入れる
TR96_SET_ID = "CS-KYUURA-PLAY-TR96"
TR96_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L7 の案 A: 新しく受けた「どく」に置きかわる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR96_REFERENCES = ('docs/play-convention-tr96-v0.392.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/barrier-resume-coin-bonus-v0.34.md',
 'docs/special-conditions-v0.3a.md')

NEW_POISON_REPLACES_ID = "PC-NEW-POISON-REPLACES"

_TR96_CONVENTIONS = (
    Convention(NEW_POISON_REPLACES_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「どく」状態のポケモンが、ポケモンチェックで受けるダメージの違う「どく」状態にするワザの効果を受けたら、新しく受けた「どく」に置きかわる",
               content={'adoption': TR96_ADOPTION,
                        'applies_when': 'TP3 の停止コードで止める場面（「どく」状態の相手の対戦ポケモンが、ワザの効果で、ダメージの違う特殊な「どく」状態になるとき）',
                        'identification': '停止コード UNRESOLVED_SPECIAL_POISON_OVERWRITE の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・受けたポケモンの持ち主と場の番号・ポケモンチェックで受けるダメージ）', 'effect': '「どく」状態の性質を、新しく受けたものに置きかえる。二重にはならない', 'order': '「どく」状態にするすぐ前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id', 'amount'],
                        'unchanged': ['ダメージの違う「どく」のポケモンが、ふつうの「どく」を受ける場面（p.322 で決まっている。今までどおり）', '同じダメージの「どく」を受ける場面（今までどおり）', '「キョウ」の効果の「どく」と、同じワザの「どく」の順番（KG1。止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SPECIAL_POISON_OVERWRITE',), references=TR96_REFERENCES),
)
TR96_MEMBERS = tuple((c.id, c.version) for c in _TR96_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR96_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR96_SET_ID, 1): ConventionSet(TR96_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR95_SET_ID, 1)].members + TR96_MEMBERS,
                                    description="v0.392 の開発用の部分的な集合: CS-KYUURA-PLAY-TR95@1 の 94 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.393（docs/play-convention-tr97-v0.393.md）: ［へんしん］のメタモンは、「炎」「雷」などのエネルギーカードをトラッシュするワザで、どの色のカードでも選べる（TE1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR97@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.330 の PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR97_SET_ID = "CS-KYUURA-PLAY-TR97"
TR97_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L2 の案 A: どの色のカードでも、「炎」「雷」エネルギーカードとして選べる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR97_REFERENCES = ('docs/play-convention-tr97-v0.393.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/play-convention-tr51-v0.330.md',
 'docs/energy-discard-return-v0.82.md')

TRANSFORM_ENERGY_ANY_COLOR_DISCARDS_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS"

_TR97_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_DISCARDS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、「○」エネルギーカードを色ごとに 1 枚ずつトラッシュするワザと、のぞむなら決まった枚数までトラッシュして追加のダメージを決めるワザでも、どの色としても選べる。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 と同じ",
               content={'adoption': TR97_ADOPTION,
                        'applies_when': 'TE1 の停止コードで止める箇所のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 と同じ箇所と、paths の新しい経路。どれも、ついているカードがすべて基本エネルギーカードで、「○」が色の範囲のどの読み方（8 色・6 色）にも入っているとき',
                        'earlier_sites': 'PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage_mixed', 'discard_each_type', 'optional_discard_bonus'],
                        'path_meanings': {'discard_each_type': '決まった色のエネルギーカードを 1 枚ずつトラッシュする要素（「しゃくねつのほのお」「エレメンタルブラスト」）',
                                          'optional_discard_bonus': 'のぞむなら「○」エネルギーカードを決まった枚数までトラッシュし、その数で追加のダメージを決める要素（「かえんじごく」「ファイヤーバーン」）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているエネルギーカードをすべて「○」エネルギーカードとして選べる。1 枚を 2 つの色には数えない', 'log': 'v0.275 と同じ項目（element は経路の名前）。同じワザの同じ要素・同じ色は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['TE1 のほかの箇所（ついている「○」エネルギーの数ぶんコインを投げる・すべてトラッシュするなど。止める）', '特殊エネルギーがついているとき（TE2。止める）', '［すごいへんしん］（SV5。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", 1),),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT',), references=TR97_REFERENCES),
)
TR97_MEMBERS = tuple((c.id, c.version) for c in _TR97_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR97_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR97_SET_ID, 1): ConventionSet(TR97_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR96_SET_ID, 1)].members if m != ("PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", 1)) + TR97_MEMBERS,
                                    description="v0.393 の開発用の部分的な集合: CS-KYUURA-PLAY-TR96@1 の 95 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 に入れかえた 95 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.394（docs/play-convention-tr98-v0.394.md）: 1 つのワザで 2 匹の［ずらかる］が同時にはたらくなら、2 匹とも山札にもどしてから、まとめて 1 回切る（SC1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR98@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.326 の PC-SCRAM-AT-REMAINING-HP@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR98_SET_ID = "CS-KYUURA-PLAY-TR98"
TR98_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L3 の案 A: ワザのダメージをすべて与えたあと、2 匹とも山札にもどし、まとめて 1 回切る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR98_REFERENCES = ('docs/play-convention-tr98-v0.394.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/play-convention-tr48-v0.326.md',
 'docs/reactive-powers-trainer-damage-v0.61.md')

SCRAM_TOGETHER_ID = "PC-SCRAM-TOGETHER"

_TR98_CONVENTIONS = (
    Convention(SCRAM_TOGETHER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザのダメージで、［ずらかる］を持つ 2 匹以上のポケモンの残りHPが同時に「10」になったら、ダメージをすべて与えたあとに、すべて山札にもどし、持ち主ごとに山札を 1 回切る。1 匹のときは、PC-SCRAM-AT-REMAINING-HP@1 と同じ",
               content={'adoption': TR98_ADOPTION,
                        'applies_when': 'SC1 の停止コードで止める場面のうち、PC-SCRAM-AT-REMAINING-HP@1 と同じときと、1 つのワザのダメージの処理のあとに、2 匹以上の残りHPがちょうど「10」で力がはたらいているとき（ワザの残りの要素があるのは、どれもワザを使ったプレイヤーの相手のポケモンのときだけ）',
                        'earlier_sites': 'PC-SCRAM-AT-REMAINING-HP@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['together'],
                        'path_meanings': {'together': '1 つのワザのダメージで、2 匹以上が同時にもどる'},
                        'identification': '停止コード UNRESOLVED_SCRAM_TIMING の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '場の順（プレイヤー → バトル場 → ベンチの並び）にすべて山札にもどし、そのあと、持ち主ごとに山札を 1 回切る。残りの要素では、もどったポケモンは対象がいない扱い', 'log': 'もどるポケモンごとに、規約を当てた記録（持ち主・場の番号・ワザ）のあとに、［ずらかる］のログ。山札を切るログは持ち主ごとに 1 つ'},
                        'record': ['player', 'pokemon_id', 'source'],
                        'unchanged': ['残りHPが「10」を通りすぎて変わる場面', 'ワザを使ったポケモンの側もいっしょにもどり、ワザの残りの要素がある場面', 'ポケモンチェック・［おとしあな］など、ワザの外の場面', '力がもどった場面（SC2）・バトル場をはなれられない場面（AL3）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-SCRAM-AT-REMAINING-HP", 1),),
               scenes=('UNRESOLVED_SCRAM_TIMING#command',), references=TR98_REFERENCES),
)
TR98_MEMBERS = tuple((c.id, c.version) for c in _TR98_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR98_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR98_SET_ID, 1): ConventionSet(TR98_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR97_SET_ID, 1)].members if m != ("PC-SCRAM-AT-REMAINING-HP", 1)) + TR98_MEMBERS,
                                    description="v0.394 の開発用の部分的な集合: CS-KYUURA-PLAY-TR97@1 の 95 規約のうち、PC-SCRAM-AT-REMAINING-HP@1 を、その箇所と新しい経路を持つ PC-SCRAM-TOGETHER@1 に入れかえた 95 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.395（docs/play-convention-tr99-v0.395.md）: ［すごいへんしん］のメタモンは、もう 1 匹の［すごいへんしん］のメタモンも選べる。力は 1 つだけ持つ（SV3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR99@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.387 の PC-COPIED-TRANSFORM-NOT-USABLE@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR99_SET_ID = "CS-KYUURA-PLAY-TR99"
TR99_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L5 の案 A: 選べる。［すごいへんしん］は 1 つだけ持ち、次に使えるのは次の自分の番。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR99_REFERENCES = ('docs/play-convention-tr99-v0.395.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/play-convention-tr93-v0.387.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_TRANSFORM_POWERS_NOT_USABLE_ID = "PC-COPIED-TRANSFORM-POWERS-NOT-USABLE"

_TR99_CONVENTIONS = (
    Convention(COPIED_TRANSFORM_POWERS_NOT_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で、変身していないもう 1 匹の［すごいへんしん］のメタモンを選ぶと、そのメタモンと同じカードとしてあつかう。［すごいへんしん］は自分の 1 つだけを持ち、次の自分の番から使える。［へんしん］のメタモンを選ぶ場面は、PC-COPIED-TRANSFORM-NOT-USABLE@1 と同じ",
               content={'adoption': TR99_ADOPTION,
                        'applies_when': 'SV3 の停止コードで止める場面のうち、［すごいへんしん］で選んだポケモンが、［へんしん］か［すごいへんしん］を持つとき',
                        'earlier_sites': 'PC-COPIED-TRANSFORM-NOT-USABLE@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_transform', 'copied_super_transform'],
                        'path_meanings': {'copied_super_transform': '選んだポケモンが、変身していない［すごいへんしん］のメタモン'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.387 と同じ項目（持ち主・姿が変わったポケモンの場の番号・変身のもとの場の番号）', 'effect': '選んだメタモンと同じカードとしてあつかう。写した［すごいへんしん］は持たない。変身のもとが場をはなれると、もどる', 'order': 'その姿になった操作の終わりに記録する。同じ組が続くあいだは、もう一度書かない'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['回数に限りのあるほかの力を写す場面（SV3。止める）', 'すでに変身しているポケモン・自分自身を選ぶ場面（SV1。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-TRANSFORM-NOT-USABLE", 1),),
               scenes=('UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER',), references=TR99_REFERENCES),
)
TR99_MEMBERS = tuple((c.id, c.version) for c in _TR99_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR99_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR99_SET_ID, 1): ConventionSet(TR99_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR98_SET_ID, 1)].members if m != ("PC-COPIED-TRANSFORM-NOT-USABLE", 1)) + TR99_MEMBERS,
                                    description="v0.395 の開発用の部分的な集合: CS-KYUURA-PLAY-TR98@1 の 95 規約のうち、PC-COPIED-TRANSFORM-NOT-USABLE@1 を、その箇所と新しい経路を持つ PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 に入れかえた 95 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.396（docs/play-convention-tr100-v0.396.md）: ［すごいへんしん］で選んだポケモンがあとで進化したら、メタモンも進化したあとの姿になる（SV2。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR100@1 だけに入れる
TR100_SET_ID = "CS-KYUURA-PLAY-TR100"
TR100_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L6 の案 A: メタモンも、進化したあとの姿と同じカードになる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR100_REFERENCES = ('docs/play-convention-tr100-v0.396.md',
 'docs/play-stop-decision-sheet-v0.389.md',
 'docs/super-transform-dark-pulse-v0.124.md')

SUPER_TRANSFORM_FOLLOWS_EVOLUTION_ID = "PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION"

_TR100_CONVENTIONS = (
    Convention(SUPER_TRANSFORM_FOLLOWS_EVOLUTION_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で選んだポケモン（変身のもと）が場で進化したら、メタモンも、進化したあとのいちばん上のカードと同じカードとしてあつかう",
               content={'adoption': TR100_ADOPTION,
                        'applies_when': 'SV2 の停止コードで止める場面のうち、変身のもとが、選んだときのカードの上に進化カードを重ねて進化したとき',
                        'paths': ['source_evolved'],
                        'path_meanings': {'source_evolved': '変身のもとが進化した（選んだときのカードは、進化の重なりの中に残っている）'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号・新しく写すカード）',
                                     'effect': '同じカードとしてあつかうカードを、進化したあとのいちばん上のカードに変える。メタモンにのっているダメージカウンター・ついているカードは変わらない。進化ではないので、特殊状態や続いている効果は消えない',
                                     'order': '進化させた操作や、ワザなどの処理が終わったところで変える（処理の途中は前の姿のまま）'},
                        'record': ['player', 'pokemon_id', 'target', 'card'],
                        'unchanged': ['変身のもとが退化した・「ばける」「へんしん」「すごいへんしん」で姿が変わった・［エネエネ］でエネルギーになった場面（SV2。止める）',
                                      '進化したあとのカードの特殊能力を写せるかをエンジンが確かめていない場面（UNSUPPORTED_TRANSFORM_COPIED_POWER など。止める）',
                                      '変身のもとが場をはなれた場面（メタモンにもどる。今までどおり）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE',), references=TR100_REFERENCES),
)
TR100_MEMBERS = tuple((c.id, c.version) for c in _TR100_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR100_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR100_SET_ID, 1): ConventionSet(TR100_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR99_SET_ID, 1)].members + TR100_MEMBERS,
                                    description="v0.396 の開発用の部分的な集合: CS-KYUURA-PLAY-TR99@1 の 95 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.402（docs/play-convention-tr101-v0.402.md）: 「にげる」で変身の姿が変わって HP がのっているダメージ以下になったポケモンを、「にげる」のすぐあとに「きぜつ」させる（TK1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR101@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.352 の PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR101_SET_ID = "CS-KYUURA-PLAY-TR101"
TR101_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M1 の案 A: 「にげる」のすぐあとに、きぜつさせる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR101_REFERENCES = ('docs/play-convention-tr101-v0.402.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/play-convention-tr61-v0.352.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORM_CHANGE_KNOCKOUT_RETREAT_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT"

_TR101_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_RETREAT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンの「きぜつ」は、「にげる」の入れ替えのためなら、「にげる」のすぐあとに判定する。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 と同じ",
               content={'adoption': TR101_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 と同じ箇所・経路と、「にげる」の入れ替え（経路 retreat）。どれも、HP がのっているダメージ以下になる向きだけ',
                        'earlier_sites': 'PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['source_knocked_out', 'promoted', 'trainer_end', 'power_end', 'check_source_knocked_out', 'retreat'],
                        'path_meanings': {'retreat': '「にげる」の入れ替えで、ベンチにもどったメタモンの姿がもどる、または相手の対戦ポケモンが入れかわったメタモンの姿が変わる'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'retreat': '入れ替えのあと、「にげる」のあとのきぜつの処理で「きぜつ」させる（ログの timing は retreat）。2 匹なら同時のきぜつ。番は続く', 'log': '規約を当てた記録のあとに「きぜつ」'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['HP がのっているダメージ以下でなくなる向き',
                                      'こんらんのコインが「うら」で失敗した「にげる」（姿は変わらない）',
                                      '相手の［おとしあな］・［CHASE］・おいうちがはたらく「にげる」と、出たポケモンが［まきびし］できぜつする「にげる」（止める）',
                                      'スタジアムの処理の終わり・番を終えるトレーナーで姿が変わる場面',
                                      '変身ではない理由で最大HP が下がる場面（MH1。別の問い）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR101_REFERENCES),
)
TR101_MEMBERS = tuple((c.id, c.version) for c in _TR101_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR101_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR101_SET_ID, 1): ConventionSet(TR101_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR100_SET_ID, 1)].members if m != ("PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", 1)) + TR101_MEMBERS,
                                    description="v0.402 の開発用の部分的な集合: CS-KYUURA-PLAY-TR100@1 の 96 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 に入れかえた 96 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.403（docs/play-convention-tr102-v0.403.md）: ［へんしん］のメタモンは、相手の対戦ポケモンが［すごいへんしん］のメタモンでも同じ姿になる。写した［すごいへんしん］は使えない（TF1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR102@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.365 の PC-COPIED-SHAPESHIFT-NOT-USABLE@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR102_SET_ID = "CS-KYUURA-PLAY-TR102"
TR102_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M7 の案 A: ［へんしん］のメタモンは、［すごいへんしん］のメタモンの姿になる。写した［すごいへんしん］は使えない。相手がほかのポケモンに変身したら、その姿になる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR102_REFERENCES = ('docs/play-convention-tr102-v0.403.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/play-convention-tr74-v0.365.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_POWERS_NOT_USABLE_BY_TRANSFORM_ID = "PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM"

_TR102_CONVENTIONS = (
    Convention(COPIED_POWERS_NOT_USABLE_BY_TRANSFORM_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンの相手の対戦ポケモンが［すごいへんしん］のメタモンのとき、その今の姿（変身していなければ［すごいへんしん］のメタモン、変身していれば変身した姿）と同じカードとしてあつかう。写した［すごいへんしん］は使えない。「ばける」を持つカードの場面は、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 と同じ",
               content={'adoption': TR102_ADOPTION,
                        'applies_when': 'TF1 の停止コードで止める場面のうち、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 と同じ場面と、［へんしん］のメタモンの相手の対戦ポケモンが［すごいへんしん］を持つカードのとき',
                        'earlier_sites': 'PC-COPIED-SHAPESHIFT-NOT-USABLE@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_shapeshift', 'copied_super_transform_power'],
                        'path_meanings': {'copied_super_transform_power': '［へんしん］で写した特殊能力が［すごいへんしん］'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、相手の対戦ポケモンの今の姿になる。写した［すごいへんしん］は持たないものとしてあつかう', 'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号）を、［すごいへんしん］を持つカードの姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['［すごいへんしん］で、すでに変身しているポケモン（向かい合う［へんしん］のメタモンをふくむ）を選ぶ場面（SV1。止める）', '特殊能力を消す力・きせきのかぜを写す場面、ベイビィの姿と［いあつ］の循環、変身のもとがこの番に使った力（TF1。止める）', '進化カードののっているタケシのキュウコン（TF2）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-SHAPESHIFT-NOT-USABLE", 1),),
               scenes=('UNRESOLVED_TRANSFORM_COPIED_POWER',), references=TR102_REFERENCES),
)
TR102_MEMBERS = tuple((c.id, c.version) for c in _TR102_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR102_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR102_SET_ID, 1): ConventionSet(TR102_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR101_SET_ID, 1)].members if m != ("PC-COPIED-SHAPESHIFT-NOT-USABLE", 1)) + TR102_MEMBERS,
                                    description="v0.403 の開発用の部分的な集合: CS-KYUURA-PLAY-TR101@1 の 96 規約のうち、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 を、その箇所と新しい経路を持つ PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 に入れかえた 96 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.404（docs/play-convention-tr103-v0.404.md）: ［へんしん］のメタモンは、「たねポケモン」としてあつかう進化カードの姿になり、種類も「たねポケモン」としてあつかう（TF3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR103@1 だけに入れる
TR103_SET_ID = "CS-KYUURA-PLAY-TR103"
TR103_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M6 の案 A: メタモンは、その進化カードの姿（HP・ワザ・特殊能力）になる。種類は「たねポケモン」としてあつかう。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR103_REFERENCES = ('docs/play-convention-tr103-v0.404.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/fossil-basic-virtual-attacks-v0.120.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORM_COPIES_BASIC_ENTRY_ID = "PC-TRANSFORM-COPIES-BASIC-ENTRY"

_TR103_CONVENTIONS = (
    Convention(TRANSFORM_COPIES_BASIC_ENTRY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンの相手の対戦ポケモンが、進化元を重ねずに出して「たねポケモン」としてあつかう進化カードのとき、メタモンはそのカードと同じカードとしてあつかう。種類は、変身のもとと同じ「たねポケモン」としてあつかう",
               content={'adoption': TR103_ADOPTION,
                        'applies_when': 'TF3 の停止コードで止める場面（［へんしん］のメタモンの相手の対戦ポケモンが、［なかまのふっかつ］・［かせきのふっかつ］・たまごの化石で出した進化カードで、その上に進化していないとき）',
                        'paths': ['revived_basic'],
                        'path_meanings': {'revived_basic': '変身のもとが、場で「たねポケモン」としてあつかう進化カード'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVIVED_BASIC の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、その姿になる。「進化ポケモン」を条件にする効果には当たらない', 'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号）を、その姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['変身のもとがさらに進化したあと（ふつうの進化ポケモンの姿。今までどおり）', '退化してその進化カードがまたいちばん上になる場面（FE1。止める）', '［すごいへんしん］で、その進化カードを選ぶ場面（今までどおり）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_TRANSFORM_REVIVED_BASIC',), references=TR103_REFERENCES),
)
TR103_MEMBERS = tuple((c.id, c.version) for c in _TR103_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR103_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR103_SET_ID, 1): ConventionSet(TR103_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR102_SET_ID, 1)].members + TR103_MEMBERS,
                                    description="v0.404 の開発用の部分的な集合: CS-KYUURA-PLAY-TR102@1 の 96 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.405（docs/play-convention-tr104-v0.405.md）: ワザの効果を受けない相手に「ペイント」を使うとき、コインは説明どおり投げ、結果は使わない（HC3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR104@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.268 の PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR104_SET_ID = "CS-KYUURA-PLAY-TR104"
TR104_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M3 の案 A: コインは投げ、結果は使わない。「おもて」でも色は選ばず、色マーカーものせない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR104_REFERENCES = ('docs/play-convention-tr104-v0.405.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/play-convention-tr21-v0.268.md',
 'docs/barrier-chosen-effect-coin-v0.218.md')

PREVENTED_EFFECT_MARKER_COIN_FLIPPED_ID = "PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED"

_TR104_CONVENTIONS = (
    Convention(PREVENTED_EFFECT_MARKER_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果を受けない相手の対戦ポケモンにのせるマーカーだけを決めるコインは、説明どおり投げる。結果は使わない（「おもて」でも、色を選ばず、マーカーをのせない）。効果だけを決めるその要素のコインは、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 と同じ",
               content={'adoption': TR104_ADOPTION,
                        'applies_when': 'HC3 の停止コードで止める箇所のうち、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 と同じ箇所と、ワザ全体のコイン 1 枚が、相手の対戦ポケモンにのせるマーカーだけを決めるとき',
                        'earlier_sites': 'PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 と同じ箇所・同じ処理・同じ記録の項目（paths に書かない）',
                        'paths': ['whole_attack_marker_coin'],
                        'path_meanings': {'whole_attack_marker_coin': '相手の対戦ポケモンにのせるマーカーだけを決める、ワザ全体のコイン（「ペイント」）'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明どおり 1 枚', 'result': '使わない。「おもて」なら、色を選ぶ前に、相手が効果を受けないことを確かめる（選ぶ決定は出さない）', 'log': 'v0.268 と同じ項目。コインの前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['バリアーの相手への「ペイント」（v0.218 から止めずに投げている。規約の記録はない）', 'ワザ全体のコインが、ほかの効果やダメージを決める箇所', '2 匹以上のポケモンへの効果・エネルギーカードやトレーナーのトラッシュを決めるコイン（止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED", 1),),
               scenes=('UNRESOLVED_PREVENTED_EFFECT_COIN',), references=TR104_REFERENCES),
)
TR104_MEMBERS = tuple((c.id, c.version) for c in _TR104_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR104_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR104_SET_ID, 1): ConventionSet(TR104_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR103_SET_ID, 1)].members if m != ("PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED", 1)) + TR104_MEMBERS,
                                    description="v0.405 の開発用の部分的な集合: CS-KYUURA-PLAY-TR103@1 の 97 規約のうち、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 を、その箇所と新しい経路を持つ PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 に入れかえた 97 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.406（docs/play-convention-tr105-v0.406.md）: ［へんしん］のメタモンは、「○」エネルギーの数ぶんコインを投げるワザでも、どの色のエネルギーも数える（TE1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR105@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.393 の PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR105_SET_ID = "CS-KYUURA-PLAY-TR105"
TR105_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M4 の案 A: どの色のエネルギーも「水」として数え、その数だけコインを投げる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR105_REFERENCES = ('docs/play-convention-tr105-v0.406.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/play-convention-tr97-v0.393.md',
 'docs/virtual-attacks-transformation-v0.49.md')

TRANSFORM_ENERGY_ANY_COLOR_COINS_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR-COINS"

_TR105_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_COINS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、自分についている「○」エネルギーの数ぶんコインを投げるワザでも、どの色としても数える。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 と同じ",
               content={'adoption': TR105_ADOPTION,
                        'applies_when': 'TE1 の停止コードで止める箇所のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 と同じ箇所と、自分についている「○」エネルギーの数ぶんコインを投げる要素。どれも、ついているカードがすべて基本エネルギーカードで、「○」が色の範囲のどの読み方（8 色・6 色）にも入っているとき',
                        'earlier_sites': 'PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage_mixed', 'discard_each_type', 'optional_discard_bonus', 'own_energy_coins'],
                        'path_meanings': {'own_energy_coins': '自分についている「○」エネルギーの数ぶんコインを投げる要素（「とげとげMAX」「ウォーターパンチ」「ねらいだま」「しょくしゅをつかう」）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているエネルギーをすべて「○」エネルギーとして数え、その数だけコインを投げる', 'log': 'v0.275 と同じ項目（element は経路の名前）。同じワザの同じ要素・同じ色は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['TE1 のほかの箇所（「○」エネルギーカードの枚数ぶんコインを投げる・すべてトラッシュする・相手のワザがトラッシュするなど。止める）', '特殊エネルギーがついているとき（TE2。止める）', '［すごいへんしん］（SV5。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", 1),),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT',), references=TR105_REFERENCES),
)
TR105_MEMBERS = tuple((c.id, c.version) for c in _TR105_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR105_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR105_SET_ID, 1): ConventionSet(TR105_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR104_SET_ID, 1)].members if m != ("PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", 1)) + TR105_MEMBERS,
                                    description="v0.406 の開発用の部分的な集合: CS-KYUURA-PLAY-TR104@1 の 97 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 に入れかえた 97 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.407（docs/play-convention-tr106-v0.407.md）: スタジアムが入れかわって最大HP がのっているダメージ以下に下がったポケモンを、スタジアムを出したすぐあとに「きぜつ」させる（MH1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR106@1 だけに入れる
TR106_SET_ID = "CS-KYUURA-PLAY-TR106"
TR106_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M2 の案 A: スタジアムを出したすぐあとに、きぜつさせる。両方のプレイヤーのポケモンが下がったら、同時のきぜつとする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR106_REFERENCES = ('docs/play-convention-tr106-v0.407.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/effective-pokemon-properties-v0.48.md')

STADIUM_REPLACED_KNOCKOUT_ID = "PC-STADIUM-REPLACED-KNOCKOUT"

_TR106_CONVENTIONS = (
    Convention(STADIUM_REPLACED_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "手札から出した「スタジアムカード」と入れかわって古いスタジアムの効果がなくなり、最大HP がのっているダメージ以下に下がったポケモンは、スタジアムを出したすぐあとに「きぜつ」する。2 匹以上なら同時に「きぜつ」する",
               content={'adoption': TR106_ADOPTION,
                        'applies_when': 'MH1 の停止コードで止める場面のうち、手札からスタジアムカードを使って古いスタジアム（場のポケモンの最大HP を大きくするもの）が入れかわり、最大HP がのっているダメージ以下に下がるとき。新しいスタジアムが場に出た時の決定を出さないときだけ',
                        'paths': ['stadium_replaced'],
                        'path_meanings': {'stadium_replaced': '手札から別のスタジアムを出して、古いスタジアムの効果がなくなる'},
                        'identification': '停止コード UNRESOLVED_MAX_HP_DROP の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '古いスタジアムをトラッシュしたすぐあとに、下がったポケモンをすべて同時に「きぜつ」させる（ログの timing は trainer）。サイドを取り、必要ならバトル場に出し、番は続く',
                                     'log': '下がったポケモンごとに、規約を当てた記録（スタジアムを出したプレイヤー・ポケモンの場の番号・その持ち主・トラッシュした古いスタジアムのカード）のあとに「きぜつ」'},
                        'record': ['player', 'pokemon_id', 'target_owner', 'card'],
                        'unchanged': ['［ガスのからだ］・「きょだいか」で最大HP が下がる場面（MH1。止める）', '特殊能力・ワザ・トレーナーの効果でスタジアムがなくなる・入れかわる場面（今までどおり）', '進化で HP が下がる場面（H1。別の問い）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_MAX_HP_DROP',), references=TR106_REFERENCES),
)
TR106_MEMBERS = tuple((c.id, c.version) for c in _TR106_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR106_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR106_SET_ID, 1): ConventionSet(TR106_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR105_SET_ID, 1)].members + TR106_MEMBERS,
                                    description="v0.407 の開発用の部分的な集合: CS-KYUURA-PLAY-TR105@1 の 97 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.408（docs/play-convention-tr107-v0.408.md）: 相手の「ドライアップ」は、［へんしん］のメタモンについているどの色のエネルギーカードも「水」としてトラッシュさせる（TE1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR107@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.406 の PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR107_SET_ID = "CS-KYUURA-PLAY-TR107"
TR107_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M5 の案 A: どの色のカードも「水」エネルギーカードとしてトラッシュさせる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR107_REFERENCES = ('docs/play-convention-tr107-v0.408.md',
 'docs/play-stop-decision-sheet-v0.401.md',
 'docs/play-convention-tr105-v0.406.md',
 'docs/deferred-shortage-user-promos-v0.127.md')

TRANSFORM_ENERGY_ANY_COLOR_OPPONENT_DISCARD_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD"

_TR107_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_OPPONENT_DISCARD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、相手のワザがコインの「おもて」の数ぶんの「○」エネルギーカードをトラッシュさせるときも、どの色のカードとしてもあつかう。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 と同じ",
               content={'adoption': TR107_ADOPTION,
                        'applies_when': 'TE1 の停止コードで止める箇所のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 と同じ箇所と、相手のワザが、選んだポケモンから「おもて」の数ぶんの「○」エネルギーカードをトラッシュさせる要素。どれも、ついているカードがすべて基本エネルギーカードで、「○」が色の範囲のどの読み方（8 色・6 '
                                        '色）にも入っているとき',
                        'earlier_sites': 'PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage_mixed', 'discard_each_type', 'optional_discard_bonus', 'own_energy_coins', 'opponent_discard_until_tails'],
                        'path_meanings': {'opponent_discard_until_tails': '「うら」が出るまでのコインの「おもて」の数ぶんの「○」エネルギーカードを、相手のポケモンからトラッシュさせる要素（「ドライアップ」）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているカードをすべて「○」エネルギーカードとして数え、選べる。足りなければ、今までの規約（PC-COIN-COUNT-SHORT@1）のとおり、あるだけトラッシュする',
                                     'log': 'v0.275 と同じ項目（element は経路の名前。target_owner はメタモンの持ち主）。メタモンを選んだあと、コインの前に 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['ベンチのメタモン（［へんしん］がはたらかないので、カードのもとの色で見る）', 'TE1 のほかの箇所（「○」エネルギーカードの枚数ぶんコインを投げる・すべてトラッシュするなど。止める）', '特殊エネルギーがついているとき（TE2。止める）', '［すごいへんしん］（SV5。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-TRANSFORM-ENERGY-ANY-COLOR-COINS", 1),),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT',), references=TR107_REFERENCES),
)
TR107_MEMBERS = tuple((c.id, c.version) for c in _TR107_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR107_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR107_SET_ID, 1): ConventionSet(TR107_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR106_SET_ID, 1)].members if m != ("PC-TRANSFORM-ENERGY-ANY-COLOR-COINS", 1)) + TR107_MEMBERS,
                                    description="v0.408 の開発用の部分的な集合: CS-KYUURA-PLAY-TR106@1 の 98 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1 に入れかえた 98 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.413（docs/play-convention-tr108-v0.413.md）: 「場に出てから、1回しか使えない」ワザを写せる。写したポケモンも、場に出てから 1 回だけ使える（VA1。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR108@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.381 の PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR108_SET_ID = "CS-KYUURA-PLAY-TR108"
TR108_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N1 の案 A: 使える。「このカード」は写したポケモンのこととして読み、写したポケモンも、場に出てから 1 回だけ使える。もとのポケモンが使った回数は関係しない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR108_REFERENCES = ('docs/play-convention-tr108-v0.413.md',
 'docs/play-stop-decision-sheet-v0.410.md',
 'docs/play-convention-tr87-v0.381.md',
 'docs/search-evolution-once-attacks-v0.44.md')

COPIED_EFFECTS_AND_ONCE_ATTACKS_HELD_ID = "PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD"

_TR108_CONVENTIONS = (
    Convention(COPIED_EFFECTS_AND_ONCE_ATTACKS_HELD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「このワザは、このカードが場に出てから、1回しか使えない」と書くワザを、ほかのポケモンが自分のワザとして使ってよい。使ったポケモンは、場に出てから、同じ版のカードのそのワザを 1 回だけ使える。もとのポケモンが使った回数は関係しない。ほかの場面は、PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 と同じ",
               content={'adoption': TR108_ADOPTION,
                        'applies_when': 'ほかのワザを自分のワザとして使う要素で、写すワザが 1 回しか使えないワザのとき。姿を写した・［サイコリンク］・進化前のワザを使う特殊能力やトレーナーなどで、ほかのカードのそのワザを使うとき',
                        'earlier_sites': 'PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['copied_self_attack_lock', 'copied_next_turn_damage', 'copied_once_attack'],
                        'path_meanings': {'copied_once_attack': '写したワザが、場に出てから 1 回しか使えないワザ（「ネギでたたく」「ひっさつばり」「りゅうのきおく」）'},
                        'identification': '停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK・UNRESOLVED_VIRTUAL_ONCE_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': '規約を当てた記録（ワザを使ったプレイヤー・宣言したワザ・使ったポケモンの場の番号・写したワザ・経路）を、写した記録か宣言の記録のすぐあとに書く。この記録が、そのポケモンの使った 1 回',
                                     'effect': '説明どおりに処理する。同じポケモンがもう一度同じワザを選ぶ・宣言することはできない。コインの「うら」やこんらんの失敗でも、使ったことになる'},
                        'record': ['player', 'source', 'pokemon_id', 'copied', 'element'],
                        'unchanged': ['自分のカードのワザとして使うとき（今までどおり、場のポケモンの記録で数える）', '写せるワザが、もう使ったワザだけのとき（止める）', 'ワンリキーの「きあいいっぱつ」・「ロックオン」（止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-NEXT-TURN-EFFECTS-HELD", 1),),
               scenes=('UNSUPPORTED_COPIED_ATTACK', 'UNSUPPORTED_MIRROR_MOVE_ATTACK', 'UNRESOLVED_VIRTUAL_ONCE_ATTACK'), references=TR108_REFERENCES),
)
TR108_MEMBERS = tuple((c.id, c.version) for c in _TR108_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR108_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR108_SET_ID, 1): ConventionSet(TR108_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR107_SET_ID, 1)].members if m != ("PC-COPIED-NEXT-TURN-EFFECTS-HELD", 1)) + TR108_MEMBERS,
                                    description="v0.413 の開発用の部分的な集合: CS-KYUURA-PLAY-TR107@1 の 98 規約のうち、PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 を、その箇所と新しい経路を持つ PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 に入れかえた 98 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.414（docs/play-convention-tr109-v0.414.md）: ［すごいへんしん］のメタモンのエネルギーカードは、数える・トラッシュするときも、どの色としてもあつかう（SV5。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR109@1 だけに入れる
TR109_SET_ID = "CS-KYUURA-PLAY-TR109"
TR109_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N3 の案 A: ［へんしん］のメタモンと同じに、数えるときも選ぶときも、どの色としてもあつかう。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR109_REFERENCES = ('docs/play-convention-tr109-v0.414.md',
 'docs/play-stop-decision-sheet-v0.410.md',
 'docs/play-convention-tr107-v0.408.md',
 'docs/super-transform-dark-pulse-v0.124.md')

SUPER_TRANSFORM_ENERGY_ANY_COLOR_ID = "PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR"

_TR109_CONVENTIONS = (
    Convention(SUPER_TRANSFORM_ENERGY_ANY_COLOR_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で変身しているメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・トラッシュするときも、どの色のカードとしてもあつかう。［へんしん］のメタモンの規約（PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1）と同じ箇所に当てる",
               content={'adoption': TR109_ADOPTION,
                        'applies_when': 'SV5 の停止コードで止める箇所のうち、paths の要素で、ついているカードがすべて基本エネルギーカードのとき。「○」は草・炎・水・雷・超・闘・悪・鋼のどれでもよい',
                        'paths': ['extra_energy_damage', 'discard_own_energy', 'extra_energy_damage_mixed', 'discard_each_type', 'optional_discard_bonus', 'own_energy_coins', 'opponent_discard_until_tails'],
                        'path_meanings': {'extra_energy_damage': 'ワザに必要なエネルギーより多い「○」エネルギーの数でダメージを追加する要素',
                                          'discard_own_energy': 'ワザを使ったポケモンの「○」エネルギーカードをトラッシュする要素',
                                          'extra_energy_damage_mixed': '多いエネルギーを数えるワザで、必要なエネルギーに無色がまじるもの',
                                          'discard_each_type': '色ごとに 1 枚ずつトラッシュする要素',
                                          'optional_discard_bonus': 'のぞむなら決まった枚数までトラッシュし、その数でダメージを追加する要素',
                                          'own_energy_coins': '「○」エネルギーの数ぶんコインを投げる要素',
                                          'opponent_discard_until_tails': '相手のワザが、「おもて」の数ぶんの「○」エネルギーカードをトラッシュさせる要素'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているカードをすべて「○」エネルギー（カード）として数え、選べる', 'log': 'TE1 の規約と同じ項目（ワザを使ったプレイヤー・ワザ・メタモンの場の番号と持ち主・要素・色）'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['［へんしん］のメタモン（TE1 の規約のまま）', '特殊エネルギーがついているとき（SV5。止める）', 'paths にない要素（SV5。止める）', 'ワザに必要なエネルギーの支払い', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS',), references=TR109_REFERENCES),
)
TR109_MEMBERS = tuple((c.id, c.version) for c in _TR109_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR109_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR109_SET_ID, 1): ConventionSet(TR109_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR108_SET_ID, 1)].members + TR109_MEMBERS,
                                    description="v0.414 の開発用の部分的な集合: CS-KYUURA-PLAY-TR108@1 の 98 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.415（docs/play-convention-tr110-v0.415.md）: ［すごいへんしん］で、タケシのキュウコンを選べる。写した［ばける］は使えない（SV3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR110@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.395 の PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR110_SET_ID = "CS-KYUURA-PLAY-TR110"
TR110_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N2 の案 A: 選べる。タケシのキュウコンの姿になる。写した［ばける］は使えない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR110_REFERENCES = ('docs/play-convention-tr110-v0.415.md',
 'docs/play-stop-decision-sheet-v0.410.md',
 'docs/play-convention-tr99-v0.395.md',
 'docs/play-convention-tr74-v0.365.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_CHANGING_POWERS_NOT_USABLE_ID = "PC-COPIED-CHANGING-POWERS-NOT-USABLE"

_TR110_CONVENTIONS = (
    Convention(COPIED_CHANGING_POWERS_NOT_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で、［ばける］を持つ、ばけていないポケモンを選ぶと、そのポケモンと同じカードとしてあつかう。写した［ばける］は使えない。ほかの場面は、PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 と同じ",
               content={'adoption': TR110_ADOPTION,
                        'applies_when': 'SV3 の停止コードで止める場面のうち、［すごいへんしん］で選んだポケモンが、［へんしん］・［すごいへんしん］・［ばける］のどれかを持つとき',
                        'earlier_sites': 'PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_transform', 'copied_super_transform', 'copied_super_shapeshift'],
                        'path_meanings': {'copied_super_shapeshift': '選んだポケモンが、進化カードがのっていない［ばける］のポケモン'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.387 と同じ項目（持ち主・姿が変わったポケモンの場の番号・変身のもとの場の番号）', 'effect': '選んだポケモンの姿（HP・ワザ・タイプ）になる。写した［ばける］を使おうとすると、使えない操作として受け付けない', 'order': 'その姿になった操作の終わりに記録する。同じ組が続くあいだは、もう一度書かない'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['ばけているポケモンを選ぶ場面（SV1。止める）', '変身のあとで、変身のもとが［ばける］を使う場面（SV2。止める）', '回数に限りのあるほかの力を写す場面（SV3。止める）', '厳密側・既存の集合の停止']},
               conflicts=(("PC-COPIED-TRANSFORM-POWERS-NOT-USABLE", 1),),
               scenes=('UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER',), references=TR110_REFERENCES),
)
TR110_MEMBERS = tuple((c.id, c.version) for c in _TR110_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR110_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR110_SET_ID, 1): ConventionSet(TR110_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR109_SET_ID, 1)].members if m != ("PC-COPIED-TRANSFORM-POWERS-NOT-USABLE", 1)) + TR110_MEMBERS,
                                    description="v0.415 の開発用の部分的な集合: CS-KYUURA-PLAY-TR109@1 の 99 規約のうち、PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 を、その箇所と新しい経路を持つ PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.416（docs/play-convention-tr111-v0.416.md）: ［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら、「たねポケモン」だけとしてあつかう（TF3。2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR111@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.404 の PC-TRANSFORM-COPIES-BASIC-ENTRY@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR111_SET_ID = "CS-KYUURA-PLAY-TR111"
TR111_ADOPTION = "利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N4 の案 A: ［へんしん］とそろえて、「たねポケモン」だけとしてあつかう。「進化ポケモン」を条件にする効果には当たらない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR111_REFERENCES = ('docs/play-convention-tr111-v0.416.md',
 'docs/play-stop-decision-sheet-v0.410.md',
 'docs/play-convention-tr103-v0.404.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORMS_COPY_BASIC_ENTRY_ID = "PC-TRANSFORMS-COPY-BASIC-ENTRY"

_TR111_CONVENTIONS = (
    Convention(TRANSFORMS_COPY_BASIC_ENTRY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で、進化元を重ねずに出して「たねポケモン」としてあつかう進化カードを選んだメタモンは、種類も「たねポケモン」としてだけあつかう。［へんしん］の場面は、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 と同じ",
               content={'adoption': TR111_ADOPTION,
                        'applies_when': '［へんしん］は、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 と同じ場面。［すごいへんしん］は、変身のもとが、場で「たねポケモン」としてあつかう進化カードで、その上に進化していないとき（止まらない場面。種類だけが変わる）',
                        'earlier_sites': 'PC-TRANSFORM-COPIES-BASIC-ENTRY@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['revived_basic', 'super_revived_basic'],
                        'path_meanings': {'super_revived_basic': '［すごいへんしん］の変身のもとが、場で「たねポケモン」としてあつかう進化カード'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVIVED_BASIC の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '変身しているあいだ、「進化ポケモン」としてはあつかわない', 'log': 'v0.404 と同じ項目（メタモンの持ち主・場の番号・変身のもとの場の番号）を、その姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['変身のもとがさらに進化したあと（進化ポケモンとしてもあつかう）', '退化してその進化カードがまたいちばん上になる場面（FE1。止める）', '厳密側・既存の集合の動作']},
               conflicts=(("PC-TRANSFORM-COPIES-BASIC-ENTRY", 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVIVED_BASIC',), references=TR111_REFERENCES),
)
TR111_MEMBERS = tuple((c.id, c.version) for c in _TR111_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR111_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR111_SET_ID, 1): ConventionSet(TR111_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR110_SET_ID, 1)].members if m != ("PC-TRANSFORM-COPIES-BASIC-ENTRY", 1)) + TR111_MEMBERS,
                                    description="v0.416 の開発用の部分的な集合: CS-KYUURA-PLAY-TR110@1 の 99 規約のうち、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 を、その箇所と新しい経路を持つ PC-TRANSFORMS-COPY-BASIC-ENTRY@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.418（docs/play-convention-tr112-v0.418.md）: バトル場をはなれて「きょだいか」の効果が消え、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる（MH1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR112@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.407 の PC-STADIUM-REPLACED-KNOCKOUT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR112_SET_ID = "CS-KYUURA-PLAY-TR112"
TR112_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O1 の案 A: はなれられる。控えにもどったすぐあとに、きぜつさせる。相手はサイドを 1 枚取る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR112_REFERENCES = ('docs/play-convention-tr112-v0.418.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/play-convention-tr106-v0.407.md',
 'docs/effective-pokemon-properties-v0.48.md')

LEFT_ACTIVE_MAX_HP_KNOCKOUT_ID = "PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT"

_TR112_CONVENTIONS = (
    Convention(LEFT_ACTIVE_MAX_HP_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "バトル場をはなれて最大HP を決まった数にする効果が消え、最大HP がのっているダメージ以下に下がったポケモンは、控えにもどったすぐあと（入れ替えた「にげる」・トレーナー・特殊能力の処理の終わり）に「きぜつ」する。スタジアムが入れかわる場面は、PC-STADIUM-REPLACED-KNOCKOUT@1 と同じ",
               content={'adoption': TR112_ADOPTION,
                        'applies_when': 'MH1 の停止コードで止める場面のうち、PC-STADIUM-REPLACED-KNOCKOUT@1 と同じ場面と、「にげる」・トレーナー・宣言する特殊能力の入れ替えで、最大HP を決まった数にする効果（「きょだいか」）を受けた対戦ポケモンが控えにもどって下がるとき',
                        'earlier_sites': 'PC-STADIUM-REPLACED-KNOCKOUT@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['stadium_replaced', 'left_active'],
                        'path_meanings': {'left_active': 'バトル場をはなれて、最大HP を決まった数にする効果が消える'},
                        'identification': '停止コード UNRESOLVED_MAX_HP_DROP の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '入れ替えた操作の処理が終わったところで「きぜつ」させる（ログの timing は、「にげる」なら retreat、トレーナーなら trainer、特殊能力なら power）。相手がサイドを取り、番は続く', 'log': '控えにもどったときに、規約を当てた記録（番のプレイヤー・ポケモンの場の番号・その持ち主・経路）'},
                        'record': ['player', 'pokemon_id', 'target_owner', 'card', 'element'],
                        'unchanged': ['［ガスのからだ］で最大HP が下がる場面（MH1。止める）',
                                      '相手の［おとしあな］・［CHASE］・おいうちがはたらく「にげる」と、出たポケモンが［まきびし］できぜつする「にげる」（止める）',
                                      '［いなびかり］・［つるでひっぱる］の入れ替え（止める）',
                                      'ワザの効果で控えにもどる場面（前から、ワザのあとのきぜつの判定で処理する）',
                                      '進化で HP が下がる場面（H1。別の問い）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(("PC-STADIUM-REPLACED-KNOCKOUT", 1),),
               scenes=('UNRESOLVED_MAX_HP_DROP',), references=TR112_REFERENCES),
)
TR112_MEMBERS = tuple((c.id, c.version) for c in _TR112_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR112_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR112_SET_ID, 1): ConventionSet(TR112_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR111_SET_ID, 1)].members if m != ("PC-STADIUM-REPLACED-KNOCKOUT", 1)) + TR112_MEMBERS,
                                    description="v0.418 の開発用の部分的な集合: CS-KYUURA-PLAY-TR111@1 の 99 規約のうち、PC-STADIUM-REPLACED-KNOCKOUT@1 を、その箇所と新しい経路を持つ PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.419（docs/play-convention-tr113-v0.419.md）: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］は、はたらかない（AL3。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR113@1 だけに入れる
TR113_SET_ID = "CS-KYUURA-PLAY-TR113"
TR113_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O2 の案 A: ［ずらかる］ははたらかず、バトル場に残る。「はなれられない」効果がなくなったあとにも、はたらかない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR113_REFERENCES = ('docs/play-convention-tr113-v0.419.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/active-leave-locks-v0.93.md',
 'docs/play-convention-tr57-v0.336.md',
 'docs/play-convention-tr63-v0.354.md')

SCRAM_NOT_WHILE_LEAVE_LOCKED_ID = "PC-SCRAM-NOT-WHILE-LEAVE-LOCKED"

_TR113_CONVENTIONS = (
    Convention(SCRAM_NOT_WHILE_LEAVE_LOCKED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になったポケモンの［ずらかる］は、はたらかない。残りHPが変わらないあいだ、効果がなくなったあとにもはたらかない。残りHPが変わってからもう一度「10」になれば、その時の条件で決まる",
               content={'adoption': TR113_ADOPTION,
                        'applies_when': 'AL3 の停止コードで止める場面（「バトル場をはなれられない」効果を受けたバトル場のポケモンの残りHPが「10」になり、［ずらかる］の力がはたらいているとき）',
                        'identification': '停止コード UNRESOLVED_LEAVE_LOCK_SCRAM。カード ID では分けない',
                        'on_apply': {'effect': '止めずに処理を続け、［ずらかる］をはたらかせない。そのあと残りHPが変わらないあいだ、力がはたらいていない扱いのまま', 'log': '規約を当てた記録（持ち主・ポケモンの場の番号・のっているダメージ）を、［ずらかる］を確かめる時点に書く'},
                        'record': ['player', 'pokemon_id', 'amount'],
                        'unchanged': ['「はなれられない」効果を受けていないとき（はたらく）', 'はなれられないポケモンが、1 つの処理のまとまりの中で残りHP「10」を通って変わる場面（SC1。止める）', 'はなれられないポケモンのきぜつ（AL1。別の規約）・入れ替えのトレーナーを使えるか（AL2）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LEAVE_LOCK_SCRAM',), references=TR113_REFERENCES),
)
TR113_MEMBERS = tuple((c.id, c.version) for c in _TR113_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR113_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR113_SET_ID, 1): ConventionSet(TR113_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR112_SET_ID, 1)].members + TR113_MEMBERS,
                                    description="v0.419 の開発用の部分的な集合: CS-KYUURA-PLAY-TR112@1 の 99 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.420（docs/play-convention-tr114-v0.420.md）: 変身しているメタモンの「デンキとばし」は、どの色の基本エネルギーカードも「雷」として、控えにつけかえられる（TE1・SV5。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR114@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.408・v0.414 の PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1 と PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR114_SET_ID = "CS-KYUURA-PLAY-TR114"
TR114_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O3 の案 A: どの色の基本エネルギーカードも「雷」として選び、控えにつけられる。［すごいへんしん］のメタモンも同じ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR114_REFERENCES = ('docs/play-convention-tr114-v0.420.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/play-convention-tr107-v0.408.md',
 'docs/play-convention-tr109-v0.414.md',
 'docs/status-coins-effect-reuse-v0.72.md')

TRANSFORMED_ENERGY_ANY_COLOR_MOVED_ID = "PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED"

_TR114_CONVENTIONS = (
    Convention(TRANSFORMED_ENERGY_ANY_COLOR_MOVED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "変身しているメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギーカードを 1 枚選んではがし、控えにつけるときも、どの色のカードとしてもあつかう。ほかの場面は、［へんしん］なら PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1、［すごいへんしん］なら PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 と同じ",
               content={'adoption': TR114_ADOPTION,
                        'applies_when': 'TE1・SV5 の停止コードで止める箇所のうち、入れかえた 2 つの規約と同じ箇所と、ワザを使ったポケモンの「○」エネルギーカードを 1 枚選んではがし、控えにつける要素。どれも、ついているカードがすべて基本エネルギーカードで、「○」が、その変身の色の範囲に入っているとき',
                        'earlier_sites': 'PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1・PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage',
                                  'discard_own_energy',
                                  'extra_energy_damage_mixed',
                                  'discard_each_type',
                                  'optional_discard_bonus',
                                  'own_energy_coins',
                                  'opponent_discard_until_tails',
                                  'move_one_energy'],
                        'path_meanings': {'move_one_energy': 'ワザを使ったポケモンの「○」エネルギーカードを 1 枚選んではがし、控えにつける要素（「デンキとばし」）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT・UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているカードをすべて「○」エネルギーカードとして選べる。控えにつけたカードは、もとの色のカード。控えがいなければ、選んだカードをトラッシュする', 'log': '入れかえた規約と同じ項目（element は経路の名前）を、カードを選ぶ前に 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['特殊エネルギーがついているとき（TE2・SV5。止める）', 'paths にない要素（止める）', '［へんしん］の「悪」「鋼」（TC1。止める）', '聞かれた色のカードだけがついているとき（止まらない）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD', 1), ('PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR', 1)),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT', 'UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS'), references=TR114_REFERENCES),
)
TR114_MEMBERS = tuple((c.id, c.version) for c in _TR114_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR114_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR114_SET_ID, 1): ConventionSet(TR114_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR113_SET_ID, 1)].members if m not in (('PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD', 1), ('PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR', 1))) + TR114_MEMBERS,
                                    description="v0.420 の開発用の部分的な集合: CS-KYUURA-PLAY-TR113@1 の 100 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1 と PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 を、その箇所と新しい経路を持つ PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.421（docs/play-convention-tr115-v0.421.md）: オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果も、1 度だけ与える（OM1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR115@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.367 の PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR115_SET_ID = "CS-KYUURA-PLAY-TR115"
TR115_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O4 の案 A: ダメージといっしょに、その効果も 1 度だけ与える。相手は、次の相手の番が終わるまで、バトル場をはなれられない。コインは投げない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR115_REFERENCES = ('docs/play-convention-tr115-v0.421.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/play-convention-tr76-v0.367.md',
 'docs/active-leave-locks-v0.93.md')

MIRROR_MOVE_REFLECT_ONCE_LEAVE_LOCK_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK"

_TR115_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_LEAVE_LOCK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けた続く効果が「バトル場をはなれられない」効果 1 つだけのときも、それを 1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く。効果を決めるコインは投げない。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 と同じ",
               content={'adoption': TR115_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 と同じ場面と、受けた続く効果が「バトル場をはなれられない」効果 1 つだけで、その長さが番だけで決まるとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check', 'damage_taken', 'leave_lock'],
                        'path_meanings': {'leave_lock': '「バトル場をはなれられない」効果（長さと、きぜつの例外は、受けたワザの説明どおり）'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、受けた効果を 1 度だけ与える。はたらく番は、「オウムがえし」を使った番から数える', 'log': 'v0.367 と同じ項目（element は与える効果の種類）のあとに、与えるものの記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面（「どくしばり」など。止める）', '「このカードがバトル場にいるかぎり」と書く効果（「くいつく」。止める）', 'ほかの続く効果（止める）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN', 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR115_REFERENCES),
)
TR115_MEMBERS = tuple((c.id, c.version) for c in _TR115_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR115_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR115_SET_ID, 1): ConventionSet(TR115_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR114_SET_ID, 1)].members if m not in (('PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN', 1),)) + TR115_MEMBERS,
                                    description="v0.421 の開発用の部分的な集合: CS-KYUURA-PLAY-TR114@1 の 99 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.422（docs/play-convention-tr116-v0.422.md）: 「チェンジダメージ」で相手が効果を受けないときは、取り替えず、どちらのダメージカウンターも変えない（CX1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR116@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.338 の PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR116_SET_ID = "CS-KYUURA-PLAY-TR116"
TR116_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O5 の案 A: 取り替えない。どちらのダメージカウンターも変わらない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR116_REFERENCES = ('docs/play-convention-tr116-v0.422.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/play-convention-tr59-v0.338.md',
 'docs/heal-counter-status-v0.41.md')

COUNTER_SWAP_NOT_DONE_ID = "PC-COUNTER-SWAP-NOT-DONE"

_TR116_CONVENTIONS = (
    Convention(COUNTER_SWAP_NOT_DONE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分にのっているダメージカウンターすべてと、相手にのっているダメージカウンターすべてを、取り替える」というワザで、相手がその効果を受けないとき、取り替えず、どちらのダメージカウンターも変えない。自分の側からとりのぞいて相手にのせるワザは、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 と同じ",
               content={'adoption': TR116_ADOPTION,
                        'applies_when': 'CX1 の停止コードで止める場面のうち、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 と同じ場面と、自分と相手のダメージカウンターをすべて取り替えるワザで、相手の対戦ポケモンが効果を受けない（「ワザをうけない」状態など・「とうめい」の「おもて」）とき',
                        'earlier_sites': 'PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['shift_to_opponent', 'swap_with_opponent'],
                        'path_meanings': {'swap_with_opponent': '自分と相手の対戦ポケモンのダメージカウンターを、すべて取り替える'},
                        'identification': '停止コード UNRESOLVED_COUNTER_TRANSFER_PROTECTED の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'どちらのダメージカウンターも変えない。ワザは使ったことになり、番は終わる', 'log': '受けなかったログのあとに、規約を当てた記録（ワザを使ったプレイヤー・ワザ・相手のポケモンの持ち主・場の番号・経路）'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id', 'element'],
                        'unchanged': ['ダメージカウンターの数が同じとき（止まらない）', 'コインが「うら」のとき（止まらない）', '自分のダメージカウンターをすべて相手にのせかえるワザ（CX1。止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COUNTER-SHIFT-OWN-SIDE-ONLY', 1),),
               scenes=('UNRESOLVED_COUNTER_TRANSFER_PROTECTED',), references=TR116_REFERENCES),
)
TR116_MEMBERS = tuple((c.id, c.version) for c in _TR116_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR116_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR116_SET_ID, 1): ConventionSet(TR116_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR115_SET_ID, 1)].members if m not in (('PC-COUNTER-SHIFT-OWN-SIDE-ONLY', 1),)) + TR116_MEMBERS,
                                    description="v0.422 の開発用の部分的な集合: CS-KYUURA-PLAY-TR115@1 の 99 規約のうち、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 を、その箇所と新しい経路を持つ PC-COUNTER-SWAP-NOT-DONE@1 に入れかえた 99 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.423（docs/play-convention-tr117-v0.423.md）: ブラッキーの「だましうち」は、だれの効果も計算せず、書いてあるとおり 30 ダメージを与える（FA1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR117@1 だけに入れる
TR117_SET_ID = "CS-KYUURA-PLAY-TR117"
TR117_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O6 の案 A: 30 ダメージ。「その他の効果」には、自分についているカードの効果も入る。ふやす効果も、減らす効果も計算しない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR117_REFERENCES = ('docs/play-convention-tr117-v0.423.md',
 'docs/play-stop-decision-sheet-v0.417.md',
 'docs/selected-target-damage-v0.89.md')

FEINT_ATTACK_NO_EFFECTS_ID = "PC-FEINT-ATTACK-NO-EFFECTS"

_TR117_CONVENTIONS = (
    Convention(FEINT_ATTACK_NO_EFFECTS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの説明が、だれの効果かを限らずに「「弱点・抵抗力・特殊能力・その他の効果」に関係なく」と書くダメージは、だれの効果も計算しない。ふやす効果・減らす効果・ダメージを受けなくする効果のどれも当てはめず、書いてある数のダメージを与える",
               content={'adoption': TR117_ADOPTION,
                        'applies_when': 'FA1 の停止コードで止める場面のうち、ワザの説明が、だれの効果かを限らずに「「弱点・抵抗力・特殊能力・その他の効果」に関係なく」と書くダメージで、除く効果の範囲の読み方によって、受けるダメージが変わるとき',
                        'paths': ['all_effects_ignored'],
                        'path_meanings': {'all_effects_ignored': 'ワザを使う側・受ける側・場のどの効果も計算しない'},
                        'identification': '停止コード UNRESOLVED_IGNORED_EFFECTS_SCOPE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '書いてある数のダメージを与える。ダメージをふやす・減らす効果、ダメージを受けなくする効果、ダメージに足すためのコインのどれも当てはめない', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・受けるポケモンの場の番号とその持ち主）のあとに、ダメージ'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner'],
                        'unchanged': ['読み方によって受けるダメージが変わらない場面（今までどおりの処理。記録もない）',
                                      '控えへのダメージで、ほかの控えの［ベンチガード］がはたらきうる場面（FA1。止める）',
                                      'くろこげマーカーのダメージと［ベンチガード］（FA1。止める）',
                                      '「相手の持っている」と限るワザ（「スピードスター」。SS1）',
                                      'ダメージを受けたあとの効果（「はんげき」・こんじょうなど）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_IGNORED_EFFECTS_SCOPE',), references=TR117_REFERENCES),
)
TR117_MEMBERS = tuple((c.id, c.version) for c in _TR117_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR117_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR117_SET_ID, 1): ConventionSet(TR117_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR116_SET_ID, 1)].members + TR117_MEMBERS,
                                    description="v0.423 の開発用の部分的な集合: CS-KYUURA-PLAY-TR116@1 の 99 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.427（docs/play-convention-tr118-v0.427.md）: ベイビィポケモンのルールのコインを先に投げ、「うら」なら、こんらんなどのコインは投げない（BQ1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR118@1 だけに入れる
TR118_SET_ID = "CS-KYUURA-PLAY-TR118"
TR118_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P1 の案 A: ベイビィポケモンのコインを先に投げる。「うら」ならワザは失敗し、こんらんのコインは投げない。「おもて」なら、こんらんのコインを投げる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR118_REFERENCES = ('docs/play-convention-tr118-v0.427.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/baby-rules-evolution-v0.114.md',
 'docs/play-convention-tr39-v0.289.md',
 'docs/play-convention-tr50-v0.329.md')

BABY_RULE_COIN_FIRST_ID = "PC-BABY-RULE-COIN-FIRST"

_TR118_CONVENTIONS = (
    Convention(BABY_RULE_COIN_FIRST_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手のバトル場のベイビィポケモンのルールのコインは、ワザを失敗させる効果のコイン（p.309 の手順 4）とこんらんのコイン（手順 5）より先に投げる。「うら」ならワザは失敗し、手順 4・5 のコインは投げない。「おもて」なら手順 4・5 に進む",
               content={'adoption': TR118_ADOPTION,
                        'applies_when': 'BQ1 の停止コードで止める場面のうち、ワザを使うポケモンがこんらん状態か、ワザで受けた、ワザを失敗させる効果を受けていて、［はんこう］もクチバシティジムのコインもないとき',
                        'identification': '停止コード UNRESOLVED_BABY_RULE_COIN_ORDER。カード ID では分けない',
                        'on_apply': {'effect': 'ベイビィポケモンのルールのコイン → 手順 4 のコイン → 手順 5 のコインの順に投げる。「うら」（失敗）が出たところで、残りのコインは投げない', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・ベイビィポケモンの場の番号）を、ルールのコインの前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'target'],
                        'unchanged': ['［はんこう］がはたらくポケモン（BQ1。止める）', 'クチバシティジムのコインを投げるワザ（VM1。止める）', '手順 4 と手順 5 の関係・手順 4 の効果が 2 つ以上ある場面（別の規約のとおり）', 'こんらんも手順 4 の効果もない場面', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_BABY_RULE_COIN_ORDER',), references=TR118_REFERENCES),
)
TR118_MEMBERS = tuple((c.id, c.version) for c in _TR118_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR118_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR118_SET_ID, 1): ConventionSet(TR118_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR117_SET_ID, 1)].members + TR118_MEMBERS,
                                    description="v0.427 の開発用の部分的な集合: CS-KYUURA-PLAY-TR117@1 の 100 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.428（docs/play-convention-tr119-v0.428.md）: ［へんしん］のメタモンは、わるいオーダイルの姿にもなる。写した［いあつ］も、書いてあるとおりはたらく（TF1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR119@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.403 の PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR119_SET_ID = "CS-KYUURA-PLAY-TR119"
TR119_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P2 の案 A: 進化できる。メタモンの［いあつ］もはたらき、メタモンから見た相手の場のベイビィポケモンが、ワザと特殊能力を使えなくなる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR119_REFERENCES = ('docs/play-convention-tr119-v0.428.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/play-convention-tr102-v0.403.md',
 'docs/damage-reactions-poison-sleep-v0.119.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_POWERS_SCARE_WORKS_ID = "PC-COPIED-POWERS-SCARE-WORKS"

_TR119_CONVENTIONS = (
    Convention(COPIED_POWERS_SCARE_WORKS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンの相手の対戦ポケモンが［いあつ］を持つカードのとき、そのカードと同じカードとしてあつかい、写した［いあつ］も、書いてあるとおりはたらく。ほかの場面は、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 と同じ",
               content={'adoption': TR119_ADOPTION,
                        'applies_when': 'TF1 の停止コードで止める場面のうち、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 と同じ場面と、［へんしん］のメタモンの相手の対戦ポケモンが［いあつ］を持つカードのとき',
                        'earlier_sites': 'PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_shapeshift', 'copied_super_transform_power', 'copied_scare'],
                        'path_meanings': {'copied_scare': '［へんしん］で写した特殊能力が、相手の場のベイビィポケモンの力を止める［いあつ］'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、相手の対戦ポケモンの姿になる。メタモンがバトル場にいて変身しているあいだ、メタモンの持ち主の相手の場のベイビィポケモンは、ワザ・特殊能力を使えず、それらの効果も消える',
                                     'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号）を、その姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['ベイビィポケモンの姿のメタモンに、相手の［いあつ］が当たる場面（循環。TF1。止める）', '［きせきのかぜ］を写す場面・変身のもとがこの番に使った力（TF1。止める）', '［すごいへんしん］で［いあつ］を写す場面（SV4。止める）', '「モクモク」との循環（IA1。止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM', 1),),
               scenes=('UNRESOLVED_TRANSFORM_COPIED_POWER',), references=TR119_REFERENCES),
)
TR119_MEMBERS = tuple((c.id, c.version) for c in _TR119_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR119_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR119_SET_ID, 1): ConventionSet(TR119_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR118_SET_ID, 1)].members if m not in (('PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM', 1),)) + TR119_MEMBERS,
                                    description="v0.428 の開発用の部分的な集合: CS-KYUURA-PLAY-TR118@1 の 101 規約のうち、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 を、その箇所と新しい経路を持つ PC-COPIED-POWERS-SCARE-WORKS@1 に入れかえた 101 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.429（docs/play-convention-tr120-v0.429.md）: 相手のポケモンについているレインボーエネルギーも、ワザの説明の「○」エネルギーカードとして数え、選べる（RB1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR120@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.357 の PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR120_SET_ID = "CS-KYUURA-PLAY-TR120"
TR120_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P3 の案 A: レインボーエネルギーも「水」エネルギーカードとして数え、選べる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR120_REFERENCES = ('docs/play-convention-tr120-v0.429.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/play-convention-tr66-v0.357.md',
 'docs/play-convention-tr54-v0.333.md',
 'docs/deferred-shortage-user-promos-v0.127.md')

RAINBOW_AS_TYPED_OPPONENT_CARD_ID = "PC-RAINBOW-AS-TYPED-OPPONENT-CARD"

_TR120_CONVENTIONS = (
    Convention(RAINBOW_AS_TYPED_OPPONENT_CARD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの説明が、相手のポケモンについている「○」エネルギーカードを数える・選ぶとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカード 1 枚として数え、選べる。ワザを使うポケモンについているものは、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 と同じ",
               content={'adoption': TR120_ADOPTION,
                        'applies_when': 'RB1 の停止コードで止める箇所のうち、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 と同じ経路と、ワザの要素が、ワザを使ったプレイヤーの相手のポケモンについている「○」エネルギーカードを数える・選ぶ経路',
                        'earlier_sites': 'PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['own_attached_cards', 'own_attached_units', 'opponent_attached_cards'],
                        'path_meanings': {'opponent_attached_cards': '相手のポケモンについている「○」エネルギーカードの枚数を数える・トラッシュするカードを選ぶ（「ドライアップ」「サイコクラッシュ」）'},
                        'identification': '停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '「○」の色を出せるレインボーエネルギーを、そのワザのあいだ、「○」エネルギーカード 1 枚として数え、選べる', 'log': '前の規約と同じ項目（pokemon_id は、レインボーエネルギーがついているポケモン）。数える・コインを投げる前に、同じワザの同じポケモン・同じ色は 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'energy_type'],
                        'unchanged': ['相手のポケモンについている「○」エネルギーの数（カードと書かない）を数えるワザ（RB1。止める）', '2 つの色のカードを 1 枚ずつ選ぶワザ・「悪」エネルギーカードを選ぶワザ', '特殊能力・トレーナー・スタジアム', 'ミラクルエネルギー（MEC1）・［エネエネ］（BZ2）・色を変える効果', '厳密側・既存の集合の停止']},
               conflicts=(('PC-RAINBOW-AS-TYPED-OWN-ENERGY', 1),),
               scenes=('UNRESOLVED_RAINBOW_ENERGY_TYPE',), references=TR120_REFERENCES),
)
TR120_MEMBERS = tuple((c.id, c.version) for c in _TR120_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR120_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR120_SET_ID, 1): ConventionSet(TR120_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR119_SET_ID, 1)].members if m not in (('PC-RAINBOW-AS-TYPED-OWN-ENERGY', 1),)) + TR120_MEMBERS,
                                    description="v0.429 の開発用の部分的な集合: CS-KYUURA-PLAY-TR119@1 の 101 規約のうち、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 を、その箇所と新しい経路を持つ PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 に入れかえた 101 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.430（docs/play-convention-tr121-v0.430.md）: 「バトル場は穴だらけ!」のダメージにも、受けるダメージを減らす効果を当てはめる（TD1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR121@1 だけに入れる
TR121_SET_ID = "CS-KYUURA-PLAY-TR121"
TR121_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P5 の案 A: 当てはめる。「ふくらむ」のプクリンが受けるダメージは 0 になる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR121_REFERENCES = ('docs/play-convention-tr121-v0.430.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/reactive-powers-trainer-damage-v0.61.md')

TRAINER_DAMAGE_REDUCED_ID = "PC-TRAINER-DAMAGE-REDUCED"

_TR121_CONVENTIONS = (
    Convention(TRAINER_DAMAGE_REDUCED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "トレーナーカードのダメージを受けるポケモンが、受けるダメージを減らす効果を持っていて、その説明が「ワザによるダメージ」に限っていないなら、そのダメージにも当てはめる",
               content={'adoption': TR121_ADOPTION,
                        'applies_when': 'TD1 の停止コードで止める場面（トレーナーカードのダメージを受けるポケモンに、受けるダメージの量を変える効果がある）のうち、ふやす効果がなく、当てはめる順番で量が変わらないとき',
                        'identification': '停止コード UNRESOLVED_TRAINER_DAMAGE_REDUCTION。カード ID では分けない（説明が「ワザによる」ダメージに限るかは、効果を与えたワザの説明で見る）',
                        'on_apply': {'effect': '受けるダメージを減らす効果（「-10」・「半分」・「40」より小さければ 0 など）を当てはめた量のダメージを与える。0 なら、ダメージを受けない。説明が「ワザによる」ダメージに限る効果は当てはめない',
                                     'log': '規約を当てた記録（使ったプレイヤー・トレーナーカード・受けるポケモンの持ち主・場の番号・当てはめたあとの量）のあとに、トレーナーのダメージ'},
                        'record': ['player', 'card', 'target_owner', 'pokemon_id', 'amount'],
                        'unchanged': ['受けるダメージをふやす効果（「もろばバサミ」の 2 倍。TD1。止める）', '「ダメージを受けない」状態（前から受けない）', 'レインボーエネルギーの 10 ダメージ（RB4）・スタジアムのダメージ（EX1）・ポケモンチェックの「どく」（KA1）・特殊能力のダメージ（止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_TRAINER_DAMAGE_REDUCTION',), references=TR121_REFERENCES),
)
TR121_MEMBERS = tuple((c.id, c.version) for c in _TR121_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR121_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR121_SET_ID, 1): ConventionSet(TR121_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR120_SET_ID, 1)].members + TR121_MEMBERS,
                                    description="v0.430 の開発用の部分的な集合: CS-KYUURA-PLAY-TR120@1 の 101 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.431（docs/play-convention-tr122-v0.431.md）: ワザの途中で決定を待つときも、［ショックボム］などで両方がきぜつするなら、同時のきぜつとして処理する（C18。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR122@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.382 の PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR122_SET_ID = "CS-KYUURA-PLAY-TR122"
TR122_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P6 の案 A: 同時のきぜつとして処理する。おたがいがサイドを取り、勝ち負けは p.311 の表で決める。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR122_REFERENCES = ('docs/play-convention-tr122-v0.431.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/play-convention-tr88-v0.382.md',
 'docs/both-win-v0.245.md')

POWER_DAMAGE_SIMULTANEOUS_KNOCKOUT_ID = "PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT"

_TR122_CONVENTIONS = (
    Convention(POWER_DAMAGE_SIMULTANEOUS_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザのダメージと、それを受けてはたらいた特殊能力のダメージで、両方のポケモンの残りHPがなくなり、ワザの残りの処理が決定を待つときも、ワザのあとに、同時のきぜつとして処理し、勝ち負けを p.311 の表で決める。はんげきのツメの場面は、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 と同じ",
               content={'adoption': TR122_ADOPTION,
                        'applies_when': 'C18 の停止コードで止める場面のうち、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 と同じ場面と、ワザのダメージと特殊能力のダメージで 2 匹以上の残りHPがなくなったあと、同じワザの残りの処理が決定を待つとき',
                        'earlier_sites': 'PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['decision_after_power_damage'],
                        'path_meanings': {'decision_after_power_damage': 'ワザの途中の決定の前に、ワザのダメージと特殊能力のダメージで、両方の残りHPがなくなっている'},
                        'identification': '停止コード UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT。カード ID では分けない',
                        'on_apply': {'effect': '決定を続け、ワザのあとのきぜつの判定で、まとめてきぜつさせる。サイドを取る順番・勝ち負けは、今までの同時のきぜつと同じ', 'log': '規約を当てた記録（特殊能力の持ち主・ワザ・特殊能力を持つポケモンの場の番号・ワザを使ったポケモンの持ち主と場の番号・経路）を、決定の前に 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'target', 'element'],
                        'unchanged': ['同じきぜつの判定ではたらくほかの効果（こんじょう・きあいのハチマキなど）がある場面（C18。止める）', '決定を待たないワザ（前から、同時のきぜつとして処理する）', 'ワザの返す効果のダメージ（W24・S37。止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT', 1),),
               scenes=('UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT',), references=TR122_REFERENCES),
)
TR122_MEMBERS = tuple((c.id, c.version) for c in _TR122_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR122_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR122_SET_ID, 1): ConventionSet(TR122_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR121_SET_ID, 1)].members if m not in (('PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT', 1),)) + TR122_MEMBERS,
                                    description="v0.431 の開発用の部分的な集合: CS-KYUURA-PLAY-TR121@1 の 102 規約のうち、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 を、その箇所と新しい経路を持つ PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1 に入れかえた 102 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.432（docs/play-convention-tr123-v0.432.md）: ワザの効果を受けない相手に「ロックオン」を使っても、自分への効果ははたらく（LO1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR123@1 だけに入れる
TR123_SET_ID = "CS-KYUURA-PLAY-TR123"
TR123_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P4 の案 A: 使える。効果ははたらく。「このワザを受けた相手」は、そのとき相手のバトル場にいたポケモンのことと読む。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR123_REFERENCES = ('docs/play-convention-tr123-v0.432.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/hand-bench-attack-conditions-v0.121.md')

LOCK_ON_PROTECTED_TARGET_ID = "PC-LOCK-ON-PROTECTED-TARGET"

_TR123_CONVENTIONS = (
    Convention(LOCK_ON_PROTECTED_TARGET_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「ロックオン」の、次の自分の番に「でんじほう」が失敗しない効果は、ワザを使ったポケモン自身への効果なので、相手がワザの効果を受けないときも与える。「このワザを受けた相手」は、そのとき相手のバトル場にいたポケモンとする",
               content={'adoption': TR123_ADOPTION,
                        'applies_when': 'LO1 の停止コードで止める場面（相手の対戦ポケモンが「ワザをうけない」状態など・「とうめい」を持つとき）',
                        'identification': '停止コード UNRESOLVED_LOCK_ON_PROTECTED_TARGET。カード ID では分けない',
                        'on_apply': {'effect': 'ワザを使ったポケモンに効果を与える。相手への効果ではないので、「とうめい」のコインは投げない。効果が消える条件（相手がバトル場をはなれる）は、相手がワザを受けるときと同じ',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・相手の対戦ポケモンの持ち主と場の番号）のあとに、効果を与えた記録'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'target'],
                        'unchanged': ['次の番の「でんじほう」を、相手が受けるか（今までどおり、そのときの状態で決まる）', '「ロックオン」を写したワザ（エンジンの未対応）', '相手がワザの効果を受けるとき', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LOCK_ON_PROTECTED_TARGET',), references=TR123_REFERENCES),
)
TR123_MEMBERS = tuple((c.id, c.version) for c in _TR123_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR123_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR123_SET_ID, 1): ConventionSet(TR123_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR122_SET_ID, 1)].members + TR123_MEMBERS,
                                    description="v0.432 の開発用の部分的な集合: CS-KYUURA-PLAY-TR122@1 の 102 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.433（docs/play-convention-tr124-v0.433.md）: オニスズメの「オウムがえし」で、受けた「くいつく」の効果も、1 度だけ与える（OM1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR124@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.421 の PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR124_SET_ID = "CS-KYUURA-PLAY-TR124"
TR124_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P7 の案 A: 効果も与える。「このカード」は、オニスズメのことと読む。相手は、次の相手の番、オニスズメがバトル場にいるかぎり、バトル場をはなれられない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR124_REFERENCES = ('docs/play-convention-tr124-v0.433.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/play-convention-tr115-v0.421.md',
 'docs/active-leave-locks-v0.93.md')

MIRROR_MOVE_REFLECT_ONCE_SOURCE_LOCK_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK"

_TR124_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_SOURCE_LOCK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、受けた続く効果が、「このカードがバトル場にいるかぎり」と書く「バトル場をはなれられない」効果 1 つだけのときも、それを 1 度だけ与える。「このカード」は、「オウムがえし」を使ったポケモンとする。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 と同じ",
               content={'adoption': TR124_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 と同じ場面と、受けた続く効果が、「このカードがバトル場にいるかぎり」と書く「バトル場をはなれられない」効果 1 つだけのとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check', 'damage_taken', 'leave_lock', 'leave_lock_source_active'],
                        'path_meanings': {'leave_lock_source_active': '「このカードがバトル場にいるかぎり」と書く「バトル場をはなれられない」効果（「このカード」は、「オウムがえし」を使ったポケモン）'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、受けた効果を 1 度だけ与える。はたらく番は、「オウムがえし」を使った番から数え、そのポケモンがバトル場にいるかぎりはたらく', 'log': 'v0.421 と同じ項目（element は leave_lock）のあとに、与えるものの記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面（「どくしばり」など。止める）', 'ほかの続く効果（止める）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK', 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR124_REFERENCES),
)
TR124_MEMBERS = tuple((c.id, c.version) for c in _TR124_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR124_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR124_SET_ID, 1): ConventionSet(TR124_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR123_SET_ID, 1)].members if m not in (('PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK', 1),)) + TR124_MEMBERS,
                                    description="v0.433 の開発用の部分的な集合: CS-KYUURA-PLAY-TR123@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.434（docs/play-convention-tr125-v0.434.md）: ［いなびかり］・［つるでひっぱる］で控えにもどって最大HP が下がったポケモンを、同じ時点の反応がすべて終わってから「きぜつ」させる（MH1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR125@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.418 の PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR125_SET_ID = "CS-KYUURA-PLAY-TR125"
TR125_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P8 の案 A: 入れ替える。同じ時点に起こるほかの反応（控えから出たポケモンへの［まきびし］など）がすべて終わってから、きぜつさせる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR125_REFERENCES = ('docs/play-convention-tr125-v0.434.md',
 'docs/play-stop-decision-sheet-v0.426.md',
 'docs/play-convention-tr112-v0.418.md',
 'docs/entry-energy-evolution-reactions-v0.86.md')

REACTION_SWITCH_MAX_HP_KNOCKOUT_ID = "PC-REACTION-SWITCH-MAX-HP-KNOCKOUT"

_TR125_CONVENTIONS = (
    Convention(REACTION_SWITCH_MAX_HP_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ほかの反応と同じ時点に起こる特殊能力（［いなびかり］・［つるでひっぱる］）で控えにもどり、最大HP を決まった数にする効果が消えて、最大HP がのっているダメージ以下に下がったポケモンは、同じ時点に起こる反応がすべて終わってから「きぜつ」する。ほかの場面は、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 と同じ",
               content={'adoption': TR125_ADOPTION,
                        'applies_when': 'MH1 の停止コードで止める場面のうち、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 と同じ場面と、エネルギーをつけたこと・「にげる」への反応の特殊能力の入れ替えで、最大HP を決まった数にする効果（「きょだいか」）を受けた対戦ポケモンが控えにもどって下がるとき',
                        'earlier_sites': 'PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['stadium_replaced', 'left_active', 'left_active_reaction'],
                        'path_meanings': {'left_active_reaction': 'ほかの反応と同じ時点に起こる特殊能力の入れ替えでバトル場をはなれて、最大HP を決まった数にする効果が消える'},
                        'identification': '停止コード UNRESOLVED_MAX_HP_DROP の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '同じ時点の反応がすべて終わったところで「きぜつ」させる（ログの timing は、エネルギーをつけたことへの反応なら energy、「にげる」への反応なら retreat）。相手がサイドを取り、番は続く', 'log': '控えにもどったときに、規約を当てた記録（番のプレイヤー・ポケモンの場の番号・その持ち主・経路）'},
                        'record': ['player', 'pokemon_id', 'target_owner', 'card', 'element'],
                        'unchanged': ['［ガスのからだ］で最大HP が下がる場面（MH1。止める）',
                                      '相手の［おとしあな］・［CHASE］・おいうちがはたらく「にげる」と、出たポケモンが［まきびし］できぜつする「にげる」（［つるでひっぱる］の「にげる」も。止める）',
                                      'ワザの効果で控えにもどる場面（前から、ワザのあとのきぜつの判定で処理する）',
                                      '進化で HP が下がる場面（H1。別の問い）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(('PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT', 1),),
               scenes=('UNRESOLVED_MAX_HP_DROP',), references=TR125_REFERENCES),
)
TR125_MEMBERS = tuple((c.id, c.version) for c in _TR125_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR125_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR125_SET_ID, 1): ConventionSet(TR125_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR124_SET_ID, 1)].members if m not in (('PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT', 1),)) + TR125_MEMBERS,
                                    description="v0.434 の開発用の部分的な集合: CS-KYUURA-PLAY-TR124@1 の 103 規約のうち、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 を、その箇所と新しい経路を持つ PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.438（docs/play-convention-tr126-v0.438.md）: ワザの効果を受けない相手に「しんけいどく」を使うとき、コインは説明どおり投げ、結果は使わない（HC3。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR126@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.405 の PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR126_SET_ID = "CS-KYUURA-PLAY-TR126"
TR126_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q7 の案 A: 使える。コインは投げる。「おもて」でも、相手は「どく」にも「マヒ」にもならない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR126_REFERENCES = ('docs/play-convention-tr126-v0.438.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/play-convention-tr104-v0.405.md',
 'docs/play-convention-tr21-v0.268.md',
 'docs/retreat-return-active-powers-v0.117.md')

PREVENTED_EFFECT_STATUS_COIN_FLIPPED_ID = "PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED"

_TR126_CONVENTIONS = (
    Convention(PREVENTED_EFFECT_STATUS_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体のコイン 1 枚も、説明どおり投げる。結果は使わない（特殊状態にならない）。ほかの箇所は、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 と同じ",
               content={'adoption': TR126_ADOPTION,
                        'applies_when': 'HC3 の停止コードで止める箇所のうち、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 と同じ箇所と、ワザ全体のコイン 1 枚が、相手の対戦ポケモンの特殊状態だけを決めるとき',
                        'earlier_sites': 'PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['whole_attack_marker_coin', 'whole_attack_protected_status_coin'],
                        'path_meanings': {'whole_attack_protected_status_coin': '相手の対戦ポケモンの特殊状態だけを決める、ワザ全体のコイン 1 枚（「しんけいどく」）'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明どおり 1 枚', 'result': '使わない。「おもて」でも、効果を無効にする状態が、どの特殊状態も無効にする', 'log': 'v0.405 と同じ項目。コインの前に記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['バリアーの相手（今までも止めずに投げている。規約の記録はない）', 'ワザ全体のコインが、ダメージの量・ワザの失敗・ほかの効果も決める箇所（止める）', '2 匹以上のポケモンへの効果・エネルギーカードやトレーナーのトラッシュを決めるコイン（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED', 1),),
               scenes=('UNRESOLVED_PREVENTED_EFFECT_COIN',), references=TR126_REFERENCES),
)
TR126_MEMBERS = tuple((c.id, c.version) for c in _TR126_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR126_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR126_SET_ID, 1): ConventionSet(TR126_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR125_SET_ID, 1)].members if m not in (('PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED', 1),)) + TR126_MEMBERS,
                                    description="v0.438 の開発用の部分的な集合: CS-KYUURA-PLAY-TR125@1 の 103 規約のうち、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 を、その箇所と新しい経路を持つ PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.439（docs/play-convention-tr127-v0.439.md）: 山札が 3 枚より少ないときの「フラッシュサーチ」は、あるだけ見て、1 枚を手札に加える（LT1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR127@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.361 の PC-ATTACK-DECK-TOP-SHORT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR127_SET_ID = "CS-KYUURA-PLAY-TR127"
TR127_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q8 の案 A: 使える。あるだけ見て、その中から 1 枚を手札に加える。残りがあれば、山札を切る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR127_REFERENCES = ('docs/play-convention-tr127-v0.439.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/play-convention-tr70-v0.361.md',
 'docs/shining-gentle-pokemon-v0.83.md')

FLASH_SEARCH_DECK_SHORT_ID = "PC-FLASH-SEARCH-DECK-SHORT"

_TR127_CONVENTIONS = (
    Convention(FLASH_SEARCH_DECK_SHORT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分の山札の上からカードを3枚見る。その中から好きなカードを1枚選び出し、自分の手札に加える。その後、その山札をよく切る。」というワザで、山札が 3 枚より少なければ、あるだけ見て、その中から 1 枚を手札に加え、山札を切る。0 枚なら何もしない。「みらいよち」「みずかき」は、PC-ATTACK-DECK-TOP-SHORT@1 と同じ",
               content={'adoption': TR127_ADOPTION,
                        'applies_when': 'LT1 の停止コードで止める場面のうち、PC-ATTACK-DECK-TOP-SHORT@1 と同じ経路と、自分の山札の上からちょうどの枚数を見て 1 枚を手札に加えるワザで、山札がその枚数より少ないとき',
                        'paths': ['arrange_deck_top', 'each_player_take_looked', 'own_take_one_looked'],
                        'path_meanings': {'arrange_deck_top': 'v0.335 と同じ', 'each_player_take_looked': 'v0.361 と同じ', 'own_take_one_looked': 'ワザを使ったプレイヤーが、自分の山札の上からちょうどの枚数を見て、その中から 1 枚を選んで手札に加える'},
                        'identification': '停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'あるだけ見て、1 枚を選んで手札に加え、山札を切る。0 枚なら見ず、選ぶ決定を出さず、山札を切らない', 'log': 'v0.361 と同じ項目を、見る前に書く'},
                        'record': ['player', 'source', 'target_owner', 'required', 'available', 'processed'],
                        'unchanged': ['トレーナー・スタジアムの同じ形の問い', 'おもてのカードがある山札（FU5）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-ATTACK-DECK-TOP-SHORT', 1),),
               scenes=('UNRESOLVED_ATTACK_DECK_TOP_SHORT',), references=TR127_REFERENCES),
)
TR127_MEMBERS = tuple((c.id, c.version) for c in _TR127_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR127_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR127_SET_ID, 1): ConventionSet(TR127_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR126_SET_ID, 1)].members if m not in (('PC-ATTACK-DECK-TOP-SHORT', 1),)) + TR127_MEMBERS,
                                    description="v0.439 の開発用の部分的な集合: CS-KYUURA-PLAY-TR126@1 の 103 規約のうち、PC-ATTACK-DECK-TOP-SHORT@1 を、その箇所と新しい経路を持つ PC-FLASH-SEARCH-DECK-SHORT@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.440（docs/play-convention-tr128-v0.440.md）: オニスズメの「オウムがえし」で、受けた「なきごえ」の「-10」の効果も、1 度だけ与える（OM1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR128@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.433 の PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR128_SET_ID = "CS-KYUURA-PLAY-TR128"
TR128_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q2 の案 A: 効果を与える。「このカード」は、オニスズメのことと読む。相手が、次の相手の番にオニスズメに与えるダメージは「-10」される。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR128_REFERENCES = ('docs/play-convention-tr128-v0.440.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/play-convention-tr124-v0.433.md',
 'docs/persistent-attack-modifiers-v0.76.md')

MIRROR_MOVE_REFLECT_ONCE_GROWL_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-GROWL"

_TR128_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_GROWL_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、受けた続く効果が、「次の相手の番でこのカードにダメージを与える時、そのダメージが「-10」される」効果 1 つだけのときも、それを 1 度だけ与える。「このカード」は、「オウムがえし」を使ったポケモンとする。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 と同じ",
               content={'adoption': TR128_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 と同じ場面と、受けた続く効果が、次の相手の番の終わりまで「このカード」に与えるダメージがへる効果 1 つだけのとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check', 'damage_taken', 'leave_lock', 'leave_lock_source_active', 'reduced_damage'],
                        'path_meanings': {'reduced_damage': '次の相手の番に「このカード」に与えるダメージがへる効果（「なきごえ」。「このカード」は、「オウムがえし」を使ったポケモン）'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、受けた効果を 1 度だけ与える。へる量は同じ。はたらく番は、「オウムがえし」を使った番から数える', 'log': 'v0.433 と同じ項目（element は reduced_damage）のあとに、与えるものの記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面（止める）', '期限の書き方が違う「なきつく」の効果（止める）', 'ほかの続く効果（止める）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK', 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR128_REFERENCES),
)
TR128_MEMBERS = tuple((c.id, c.version) for c in _TR128_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR128_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR128_SET_ID, 1): ConventionSet(TR128_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR127_SET_ID, 1)].members if m not in (('PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK', 1),)) + TR128_MEMBERS,
                                    description="v0.440 の開発用の部分的な集合: CS-KYUURA-PLAY-TR127@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.441（docs/play-convention-tr129-v0.441.md）: 「きあいいっぱつ」を写せる。次の自分の番に写す「どつく」が、2 倍になるか、使えなくなる（HC9。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR129@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.413 の PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR129_SET_ID = "CS-KYUURA-PLAY-TR129"
TR129_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q4 の案 A: 使える。「この「ワンリキー」」は、写したポケモンのことと読む。次の自分の番にまた同じカードの「どつく」を写すと、「おもて」ならダメージが 2 倍になり、「うら」なら選べない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR129_REFERENCES = ('docs/play-convention-tr129-v0.441.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/play-convention-tr108-v0.413.md',
 'docs/play-convention-tr87-v0.381.md',
 'docs/play-convention-tr33-v0.282.md')

COPIED_EFFECTS_ON_OTHER_ATTACKS_HELD_ID = "PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD"

_TR129_CONVENTIONS = (
    Convention(COPIED_EFFECTS_ON_OTHER_ATTACKS_HELD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ほかのポケモンが自分のワザとして使ったワザの「「うら」なら、次の自分の番、この「○」は「（別のワザ）」を使えない」も、写したポケモンが持つ。次の自分の番、写したポケモンは、同じカードのそのワザを写して使えない。「おもて」の、別のワザのダメージが 2 倍になる効果は、今までと同じ。ほかの場面は、PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 と同じ",
               content={'adoption': TR129_ADOPTION,
                        'applies_when': 'PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 と同じ場面と、ほかのワザを自分のワザとして使う要素で、写すワザが、次の自分の番に同じカードの別のワザを使えなくする効果を持つとき',
                        'earlier_sites': 'PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_self_attack_lock', 'copied_next_turn_damage', 'copied_once_attack', 'copied_other_attack_lock'],
                        'path_meanings': {'copied_other_attack_lock': '写したワザの「次の自分の番、この「○」は「（別のワザ）」を使えない」（「きあいいっぱつ」の「うら」）'},
                        'identification': '停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK・UNRESOLVED_VIRTUAL_ONCE_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.381 と同じ項目（element を書かない）を、コインのあと・効果の前に書く', 'effect': 'コインの面にしたがって、ダメージが変わる効果か、使えなくなる効果のどちらか 1 つを、写したポケモンが持つ'},
                        'record': ['player', 'source', 'pokemon_id', 'copied', 'element'],
                        'unchanged': ['「ロックオン」を写す場面（止める）', '写せるワザが、もう使った・使えないワザだけのとき（今までどおり）', '自分のカードのワザとして使うとき', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD', 1),),
               scenes=('UNSUPPORTED_COPIED_ATTACK', 'UNSUPPORTED_MIRROR_MOVE_ATTACK', 'UNRESOLVED_VIRTUAL_ONCE_ATTACK'), references=TR129_REFERENCES),
)
TR129_MEMBERS = tuple((c.id, c.version) for c in _TR129_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR129_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR129_SET_ID, 1): ConventionSet(TR129_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR128_SET_ID, 1)].members if m not in (('PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD', 1),)) + TR129_MEMBERS,
                                    description="v0.441 の開発用の部分的な集合: CS-KYUURA-PLAY-TR128@1 の 103 規約のうち、PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 を、その箇所と新しい経路を持つ PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1 に入れかえた 103 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.442（docs/play-convention-tr130-v0.442.md）: 「ぱっときえる」を使ったポケモンについているトレーナーカードは、トラッシュする（VH1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR130@1 だけに入れる
TR130_SET_ID = "CS-KYUURA-PLAY-TR130"
TR130_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q5 の案 A: ゴースとエネルギーカードは手札にもどす。ほかについているカードは、持ち主がトラッシュする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR130_REFERENCES = ('docs/play-convention-tr130-v0.442.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/retreat-return-active-powers-v0.117.md')

VANISH_OTHER_ATTACHED_DISCARDED_ID = "PC-VANISH-OTHER-ATTACHED-DISCARDED"

_TR130_CONVENTIONS = (
    Convention(VANISH_OTHER_ATTACHED_DISCARDED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分と、自分についているすべてのエネルギーカードを、持ち主の手札にもどす。」というワザで、ワザを使ったポケモンにトレーナーカードがついていれば、そのトレーナーカードは持ち主のトラッシュに置く。ポケモンとエネルギーカードは、説明どおり手札にもどす",
               content={'adoption': TR130_ADOPTION,
                        'applies_when': 'VH1 の停止コードで止める場面のうち、ワザを使ったポケモンについている、エネルギーカードでないカードが、どれもトレーナーカードのとき',
                        'identification': '停止コード UNRESOLVED_VANISH_OTHER_ATTACHED。カード ID では分けない',
                        'on_apply': {'effect': 'ポケモンを手札にもどすすぐ前に、ついているトレーナーカードをすべてトラッシュする。もどさないとき（きぜつする・はなれられない）は、トラッシュもしない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・トラッシュする数）のあとに、1 枚ごとのトラッシュの記録、ポケモンを手札にもどした記録'},
                        'record': ['player', 'source', 'pokemon_id', 'processed'],
                        'unchanged': ['［エネエネ］でエネルギーとしてついているカード（場ではエネルギーカードとしてあつかい、今までどおり手札にもどす）', 'ついているカードをすべてもどす効果', 'ポケモン回収で、ついているトレーナーカードがあるとき（SU1。止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_VANISH_OTHER_ATTACHED',), references=TR130_REFERENCES),
)
TR130_MEMBERS = tuple((c.id, c.version) for c in _TR130_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR130_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR130_SET_ID, 1): ConventionSet(TR130_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR129_SET_ID, 1)].members + TR130_MEMBERS,
                                    description="v0.442 の開発用の部分的な集合: CS-KYUURA-PLAY-TR129@1 の 103 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.443（docs/play-convention-tr131-v0.443.md）: クチバシティジムのコインは、ワザを失敗させるコインのあとに投げる。ワザが失敗したら投げない（VM1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR131@1 だけに入れる
TR131_SET_ID = "CS-KYUURA-PLAY-TR131"
TR131_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q6 の案 A: 手順 4・5 のコインを先に投げる。どれかでワザが失敗したら、クチバシティジムのコインは投げない（10 ダメージもない）。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR131_REFERENCES = ('docs/play-convention-tr131-v0.443.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/stadiums-v0.57.md',
 'docs/play-convention-tr118-v0.427.md',
 'docs/play-convention-tr39-v0.289.md')

VERMILION_GYM_COIN_AFTER_FAILURE_COINS_ID = "PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS"

_TR131_CONVENTIONS = (
    Convention(VERMILION_GYM_COIN_AFTER_FAILURE_COINS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "クチバシティジムのコインは、ベイビィポケモンのルールのコイン・ワザを失敗させる効果のコイン（p.309 の手順 4）・こんらんのコイン（手順 5）のあとに投げる。どれかでワザが失敗したら、クチバシティジムのコインは投げず、「+10」も自分への 10 ダメージもない",
               content={'adoption': TR131_ADOPTION,
                        'applies_when': 'VM1 の停止コードで止める場面のうち、相手のバトル場にベイビィポケモンがいるか、ワザを使うポケモンが、ワザを失敗させる効果を受けているかこんらん状態で、［はんこう］も、ワザの説明による失敗もないとき',
                        'identification': '停止コード UNRESOLVED_VERMILION_GYM_ATTACK_ORDER。カード ID では分けない',
                        'on_apply': {'effect': 'ベイビィポケモンのルールのコイン → 手順 4 のコイン → 手順 5 のコイン → クチバシティジムのコインの順。「うら」（失敗）が出たところで、残りのコインは投げない', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・スタジアムのカード）を、最初のコインの前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'card'],
                        'unchanged': ['［はんこう］がはたらくポケモン（止める）', 'ワザの説明が失敗を決めるワザ（「「うら」なら、このワザは失敗する」など。止める）', '［XXXXX］のコインとの順番（XP1。止める）', '失敗しうるコインがほかにない場面', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_VERMILION_GYM_ATTACK_ORDER',), references=TR131_REFERENCES),
)
TR131_MEMBERS = tuple((c.id, c.version) for c in _TR131_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR131_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR131_SET_ID, 1): ConventionSet(TR131_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR130_SET_ID, 1)].members + TR131_MEMBERS,
                                    description="v0.443 の開発用の部分的な集合: CS-KYUURA-PLAY-TR130@1 の 104 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.444（docs/play-convention-tr132-v0.444.md）: オニスズメの「オウムがえし」で、受けた回復も、同じ数だけ相手に与える（UQ-COPIED-ATTACK。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR132@1 だけに入れる
TR132_SET_ID = "CS-KYUURA-PLAY-TR132"
TR132_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q3 の案 A: 受けたのと同じ数のダメージカウンターを、相手からとりのぞく（足りなければ、あるだけ）。そのあと、相手を「ねむり」にする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR132_REFERENCES = ('docs/play-convention-tr132-v0.444.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/history-attacks-v0.62.md',
 'docs/healing-pokemon-v0.104.md',
 'docs/play-convention-tr31-v0.278.md')

MIRROR_MOVE_REFLECT_HEAL_ID = "PC-MIRROR-MOVE-REFLECT-HEAL"

_TR132_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_HEAL_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、前の相手の番に相手のワザでとりのぞかれたダメージカウンターと同じ数を、相手の対戦ポケモンからとりのぞく（足りなければ、あるだけ）。いっしょに受けたダメージは先に、特殊状態はあとに与える",
               content={'adoption': TR132_ADOPTION,
                        'applies_when': 'UNSUPPORTED_MIRROR_MOVE_EFFECT の停止コードで止める場面のうち、受けたもののなかで与え方のない効果が、ダメージカウンターをとりのぞく効果だけで、とりのぞかれた数がログに残っているとき',
                        'identification': '停止コード UNSUPPORTED_MIRROR_MOVE_EFFECT。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えたあと、とりのぞかれた数と同じ数を、相手の対戦ポケモンからとりのぞく。そのあと、いっしょに受けた特殊状態などを、今までの規約のとおりに与える', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・種類 heal・とりのぞく数）を、与えるものの記録の前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'element', 'processed'],
                        'unchanged': ['入れ替え・エネルギー・ダメージカウンターをのせる効果など、与え方のないほかの効果もいっしょに受けた場面（止める）', 'いっしょに受けた続く効果を与える規約（OM1）がない・当たらない場面（OM1 で止める）', 'ワザ以外で受けた回復（OM2 の規約のとおり、与えない）', '厳密側・既存の集合の停止']},
               scenes=('UNSUPPORTED_MIRROR_MOVE_EFFECT',), references=TR132_REFERENCES),
)
TR132_MEMBERS = tuple((c.id, c.version) for c in _TR132_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR132_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR132_SET_ID, 1): ConventionSet(TR132_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR131_SET_ID, 1)].members + TR132_MEMBERS,
                                    description="v0.444 の開発用の部分的な集合: CS-KYUURA-PLAY-TR131@1 の 105 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.445（docs/play-convention-tr133-v0.445.md）: オニスズメの「オウムがえし」で、受けた「選んだワザを使えない」効果を、相手のワザを新しく 1 つ選んで与える（OM1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR133@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.440 の PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR133_SET_ID = "CS-KYUURA-PLAY-TR133"
TR133_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q1 の案 A: 「オウムがえし」を使うプレイヤーが、相手のワザを新しく 1 つ選ぶ。相手は、次の相手の番、そのワザを使えない。コインは投げない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR133_REFERENCES = ('docs/play-convention-tr133-v0.445.md',
 'docs/play-stop-decision-sheet-v0.437.md',
 'docs/play-convention-tr128-v0.440.md',
 'docs/play-convention-tr124-v0.433.md',
 'docs/retreat-return-active-powers-v0.117.md')

MIRROR_MOVE_REFLECT_ONCE_ATTACK_LOCK_ID = "PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK"

_TR133_CONVENTIONS = (
    Convention(MIRROR_MOVE_REFLECT_ONCE_ATTACK_LOCK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "オニスズメの「オウムがえし」は、受けた続く効果が、「相手のワザを1つ選ぶ。次の相手の番、そのワザを使えない」効果 1 つだけのときも、それを 1 度だけ与える。使えなくなるワザは、「オウムがえし」を使うプレイヤーが、相手の対戦ポケモンのワザから新しく 1 つ選ぶ。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 と同じ",
               content={'adoption': TR133_ADOPTION,
                        'applies_when': 'OM1 の停止コードで止める場面のうち、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 と同じ場面と、受けた続く効果が、選んだワザを次の相手の番に使えなくする効果 1 つだけのとき',
                        'earlier_sites': 'PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['poison', 'retreat_lock', 'attack_check', 'damage_taken', 'leave_lock', 'leave_lock_source_active', 'reduced_damage', 'attack_lock'],
                        'path_meanings': {'attack_lock': '選んだワザを次の相手の番に使えなくする効果（「いかく」「かなしばり」「ドわすれ」）。使えなくなるワザは選び直す'},
                        'identification': '停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '受けたダメージを与えてから、使ったプレイヤーが相手の対戦ポケモンのワザを 1 つ選ぶ。はたらく番は、「オウムがえし」を使った番から数える。もとのワザのコイン・「たねポケモン」の条件は、もう一度は確かめない',
                                     'log': 'v0.440 と同じ項目（element は attack_lock）のあとに、与えるものの記録・選ぶ決定・効果の記録'},
                        'record': ['player', 'source', 'pokemon_id', 'element'],
                        'unchanged': ['続く効果を 2 つ以上受けた・マヒもいっしょに受けた場面（止める）', '「なきつく」など、ほかの続く効果（止める）', 'ワザ以外で受けたもの（OM2 の規約のとおり）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-MIRROR-MOVE-REFLECT-ONCE-GROWL', 1),),
               scenes=('UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT',), references=TR133_REFERENCES),
)
TR133_MEMBERS = tuple((c.id, c.version) for c in _TR133_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR133_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR133_SET_ID, 1): ConventionSet(TR133_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR132_SET_ID, 1)].members if m not in (('PC-MIRROR-MOVE-REFLECT-ONCE-GROWL', 1),)) + TR133_MEMBERS,
                                    description="v0.445 の開発用の部分的な集合: CS-KYUURA-PLAY-TR132@1 の 106 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 を、その箇所と新しい経路を持つ PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1 に入れかえた 106 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.451（docs/play-convention-tr134-v0.451.md）: ワザの効果を受けない相手に「げんかくおんぱ」を使うとき、コインは 2 枚とも投げ、結果は使わない（HC3。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR134@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.438 の PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR134_SET_ID = "CS-KYUURA-PLAY-TR134"
TR134_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R2 の案 A: 使える。コインは 2 枚とも投げる。「おもて」が出ても、ミュウはダメージも「こんらん」も受けない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR134_REFERENCES = ('docs/play-convention-tr134-v0.451.md',
 'docs/play-stop-decision-sheet-v0.450.md',
 'docs/play-convention-tr126-v0.438.md',
 'docs/play-convention-tr21-v0.268.md')

PREVENTED_EFFECT_STATUS_COINS_FLIPPED_ID = "PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED"

_TR134_CONVENTIONS = (
    Convention(PREVENTED_EFFECT_STATUS_COINS_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体の 2 枚以上のコインも、説明どおり投げる。結果は使わない（特殊状態にならない）。ほかの箇所は、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 と同じ",
               content={'adoption': TR134_ADOPTION,
                        'applies_when': 'HC3 の停止コードで止める箇所のうち、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 と同じ箇所と、ワザ全体の 2 枚以上のコインが、相手の対戦ポケモンの特殊状態だけを決めるとき',
                        'earlier_sites': 'PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['whole_attack_marker_coin', 'whole_attack_protected_status_coin', 'whole_attack_protected_status_coins'],
                        'path_meanings': {'whole_attack_protected_status_coins': '相手の対戦ポケモンの特殊状態だけを決める、ワザ全体の 2 枚以上のコイン（「げんかくおんぱ」）'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明の枚数', 'result': '使わない。どの面の数でも、効果を無効にする状態が、特殊状態を無効にする', 'log': 'v0.438 と同じ項目。コインの前に 1 回だけ記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['バリアーの相手（今までも止めずに投げている箇所。規約の記録はない）', 'ワザ全体のコインが、ダメージの量・ワザの失敗・ほかの効果も決める箇所（止める）', '2 匹以上のポケモンへの効果・エネルギーカードやトレーナーのトラッシュを決めるコイン（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED', 1),),
               scenes=('UNRESOLVED_PREVENTED_EFFECT_COIN',), references=TR134_REFERENCES),
)
TR134_MEMBERS = tuple((c.id, c.version) for c in _TR134_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR134_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR134_SET_ID, 1): ConventionSet(TR134_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR133_SET_ID, 1)].members if m not in (('PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED', 1),)) + TR134_MEMBERS,
                                    description="v0.451 の開発用の部分的な集合: CS-KYUURA-PLAY-TR133@1 の 106 規約のうち、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 を、その箇所と新しい経路を持つ PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 に入れかえた 106 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.452（docs/play-convention-tr135-v0.452.md）: ベイビィポケモンに「いかく」を使うとき、ベイビィポケモンは「たねポケモン」に入らない（NB1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR135@1 だけに入れる
TR135_SET_ID = "CS-KYUURA-PLAY-TR135"
TR135_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R1 の案 A: ベイビィポケモンは「たねポケモン」に入らない。「いかく」は使えるが、効果はなく、番が終わる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR135_REFERENCES = ('docs/play-convention-tr135-v0.452.md',
 'docs/play-stop-decision-sheet-v0.450.md',
 'docs/baby-rules-evolution-v0.114.md',
 'docs/retreat-return-active-powers-v0.117.md')

NEO_TEXT_BABY_NOT_BASIC_ATTACK_LOCK_ID = "PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK"

_TR135_CONVENTIONS = (
    Convention(NEO_TEXT_BABY_NOT_BASIC_ATTACK_LOCK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ネオのカードの説明の「相手が「たねポケモン」なら、相手のワザを1つ選ぶ」で、場のベイビィポケモンは「たねポケモン」に当たらない。ワザは使えるが、効果を与えない",
               content={'adoption': TR135_ADOPTION,
                        'applies_when': 'ネオのカードの、相手が「たねポケモン」なら相手のワザを 1 つ使えなくするワザ（「いかく」）を処理するとき、相手の対戦ポケモンが場のベイビィポケモン（ベイビィから進化していない）のとき',
                        'paths': ['attack_lock_if_basic'],
                        'path_meanings': {'attack_lock_if_basic': '相手が「たねポケモン」なら、相手のワザを 1 つ選んで、次の相手の番に使えなくするワザ'},
                        'identification': '停止コード UNRESOLVED_NEO_TEXT_BASIC_BABY の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'baby': '「たねポケモン」に当たらない', 'attack': '使える。ワザを選ばず、効果を与えない。番は終わる', 'log': 'ワザを使ったプレイヤー・ワザ・相手のプレイヤー・相手の対戦ポケモンの場の番号'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['ベイビィポケモンのルールのコイン（今までどおり、ワザの処理の前に投げる）',
                                      'ベイビィから進化したたねポケモン（進化ポケモン。今までも当たらない）',
                                      '「すごいつりざお」・ポケモン育て屋夫婦・ネオの印刷のマスターボールなど、同じ論点のほかの場面（止める）',
                                      'ネオより前のカードの説明（ベイビィポケモンをふくむ）',
                                      '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_NEO_TEXT_BASIC_BABY',), references=TR135_REFERENCES),
)
TR135_MEMBERS = tuple((c.id, c.version) for c in _TR135_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR135_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR135_SET_ID, 1): ConventionSet(TR135_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR134_SET_ID, 1)].members + TR135_MEMBERS,
                                    description="v0.452 の開発用の部分的な集合: CS-KYUURA-PLAY-TR134@1 の 106 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.453（docs/play-convention-tr136-v0.453.md）: ワザで HP がのっているダメージ以下になった変身のポケモンは、ワザの終わりにもとの姿にもどっても、もどる前の姿の HP で「きぜつ」させる（TK1。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR136@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.402 の PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR136_SET_ID = "CS-KYUURA-PLAY-TR136"
TR136_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R4 の案 A: きぜつする。ワザのダメージによるきぜつは、もどる前の姿の HP で判定する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR136_REFERENCES = ('docs/play-convention-tr136-v0.453.md',
 'docs/play-stop-decision-sheet-v0.450.md',
 'docs/play-convention-tr101-v0.402.md',
 'docs/play-convention-tr26-v0.273.md',
 'docs/super-transform-dark-pulse-v0.124.md')

TRANSFORM_CHANGE_KNOCKOUT_ATTACK_END_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END"

_TR136_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_ATTACK_END_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "変身しているポケモンが、ワザのために HP がのっているダメージ以下になり、ワザの終わりに姿がもどって（変わって）以下でなくなるとき、もどる前の姿の HP で判定し、そのワザの「きぜつ」として処理する。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 と同じ",
               content={'adoption': TR136_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 と同じ箇所・経路と、ワザの終わりの解除で、HP がのっているダメージ以下でなくなる向き（経路 attack_end_knocked_out）',
                        'earlier_sites': 'PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['source_knocked_out', 'promoted', 'trainer_end', 'power_end', 'check_source_knocked_out', 'retreat', 'attack_end_knocked_out'],
                        'path_meanings': {'attack_end_knocked_out': 'ワザの要素のあと・きぜつの判定の前の解除で、姿がもどって（変わって）HP がのっているダメージより大きくなるポケモン'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'attack_end_knocked_out': '解除の前の姿の HP で「きぜつ」とし、そのワザのほかの「きぜつ」と同時に処理する。サイド・勝ち負け・交代は今までどおり', 'log': '規約を当てた記録（ワザ source・経路 element つき）のあとに「きぜつ」'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['ワザの終わりに、HP がのっているダメージ以下になる向き（v0.273 の箇所。今までどおり、いっしょに判定する）',
                                      'きぜつするポケモンに、こんじょう・きあいのハチマキ・学習装置など、きぜつの判定の効果がかかわる場面（止める）',
                                      '特殊能力・トレーナー・スタジアム・「にげる」・ポケモンチェックで、HP がのっているダメージ以下でなくなる向き',
                                      '厳密側・既存の集合の停止']},
               conflicts=(('PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT', 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR136_REFERENCES),
)
TR136_MEMBERS = tuple((c.id, c.version) for c in _TR136_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR136_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR136_SET_ID, 1): ConventionSet(TR136_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR135_SET_ID, 1)].members if m not in (('PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT', 1),)) + TR136_MEMBERS,
                                    description="v0.453 の開発用の部分的な集合: CS-KYUURA-PLAY-TR135@1 の 107 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 に入れかえた 107 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.454（docs/play-convention-tr137-v0.454.md）: 「ちょうのうりょく」で相手の「ちょうのうりょく」を選んだら、もう一度コインを 3 枚投げる（HC9。2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR137@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.391 の PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR137_SET_ID = "CS-KYUURA-PLAY-TR137"
TR137_ADOPTION = "利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R3 の案 A: 選べる。「ちょうのうりょく」を自分のワザとして使い、もう一度コインを 3 枚投げて、その結果を処理する。また「おもて」が 3 枚なら、同じことをくり返す。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR137_REFERENCES = ('docs/play-convention-tr137-v0.454.md',
 'docs/play-stop-decision-sheet-v0.450.md',
 'docs/play-convention-tr95-v0.391.md',
 'docs/play-convention-tr91-v0.385.md',
 'docs/held-cards-v0.31.md')

COPIED_ATTACK_REPEATS_COPYING_ID = "PC-COPIED-ATTACK-REPEATS-COPYING"

_TR137_CONVENTIONS = (
    Convention(COPIED_ATTACK_REPEATS_COPYING_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "コインの「おもて」の数で相手のワザを写すワザが、同じ形のワザを選んだら、自分のワザとして説明どおりもう一度処理する。くり返しに回数の上限はない。ほかの場面は、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 と同じ",
               content={'adoption': TR137_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 と同じときと、コインの「おもて」の数で相手のワザを写すワザ（「ちょうのうりょく」）で、相手の同じ形のワザを選ぶとき',
                        'earlier_sites': 'PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['return_to_hand_without_card', 'bench_full', 'sketch_mirror_move', 'requirements_lacking', 'same_copying_attack'],
                        'path_meanings': {'same_copying_attack': '「ちょうのうりょく」で「おもて」が 3 枚になり、相手の「ちょうのうりょく」を選ぶ'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '選んだ「ちょうのうりょく」を、使っているポケモンのワザとして始めから処理する（コイン 3 枚・その結果）。また「おもて」が 3 枚なら、もう一度選ぶ', 'log': 'v0.391 と同じ項目。選ぶたびに、写した記録（copy_attack）のすぐあとに記録する'},
                        'record': ['player', 'source', 'copied', 'pokemon_id'],
                        'unchanged': ['「ちょうのうりょく」で、相手の「ゆびをふる」「オウムがえし」「スケッチ」などを選ぶ場面（止める）', '「ゆびをふる」で、相手の「ゆびをふる」「ちょうのうりょく」を選ぶ場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS', 1),),
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR137_REFERENCES),
)
TR137_MEMBERS = tuple((c.id, c.version) for c in _TR137_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR137_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR137_SET_ID, 1): ConventionSet(TR137_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR136_SET_ID, 1)].members if m not in (('PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS', 1),)) + TR137_MEMBERS,
                                    description="v0.454 の開発用の部分的な集合: CS-KYUURA-PLAY-TR136@1 の 107 規約のうち、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 を、その箇所と新しい経路を持つ PC-COPIED-ATTACK-REPEATS-COPYING@1 に入れかえた 107 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.461（docs/play-convention-tr138-v0.461.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げ、結果は使わない（HC3。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR138@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.451 の PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR138_SET_ID = "CS-KYUURA-PLAY-TR138"
TR138_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S1 の案 A: 使える。コインは説明どおり投げ、結果は使わない。カードや控えを選ぶこともしない。コインが相手の対戦ポケモンへの効果だけを決める、同じ形のワザにもまとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR138_REFERENCES = ('docs/play-convention-tr138-v0.461.md',
 'docs/play-stop-decision-sheet-v0.460.md',
 'docs/play-convention-tr134-v0.451.md',
 'docs/play-convention-tr94-v0.390.md',
 'docs/play-convention-tr21-v0.268.md')

PREVENTED_EFFECT_COIN_FLIPPED_OPPONENT_ID = "PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT"

_TR138_CONVENTIONS = (
    Convention(PREVENTED_EFFECT_COIN_FLIPPED_OPPONENT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、効果の種類によらず、説明どおり投げる。結果は使わない（カードや控えも選ばない）。ほかの箇所は、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 と同じ",
               content={'adoption': TR138_ADOPTION,
                        'applies_when': 'HC3 の停止コードで止める箇所のうち、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 と同じ箇所と、ワザ全体のコインか、エネルギーカードのトラッシュの要素のコインが、相手の対戦ポケモンへの効果だけを決めるとき',
                        'earlier_sites': 'PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['whole_attack_marker_coin', 'whole_attack_protected_status_coin', 'whole_attack_protected_status_coins', 'whole_attack_protected_effect_coin', 'energy_discard_protected_coin'],
                        'path_meanings': {'whole_attack_protected_effect_coin': '相手の対戦ポケモンへの効果だけを決める、ワザ全体のコイン（「エナジーサイクル」「とりかこむ」など）',
                                          'energy_discard_protected_coin': '相手の対戦ポケモンのエネルギーカードのトラッシュだけを決める、要素のコイン（「はかいのいちげき」など）'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明の枚数', 'result': '使わない。どの面でも、効果を無効にする状態が、その効果を無効にする。カードや控えを選ぶ決定は出さない', 'log': 'v0.451 と同じ項目。コインの前に 1 回だけ記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['バリアーと［ひかりのはどう］の相手（今までも止めずに投げている箇所。規約の記録はない）', 'コインが、ダメージの量・ワザの失敗・控えや自分への効果もいっしょに決める箇所（止める）', '選んだポケモンへの効果を決めるコイン（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED', 1),),
               scenes=('UNRESOLVED_PREVENTED_EFFECT_COIN',), references=TR138_REFERENCES),
)
TR138_MEMBERS = tuple((c.id, c.version) for c in _TR138_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR138_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR138_SET_ID, 1): ConventionSet(TR138_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR137_SET_ID, 1)].members if m not in (('PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED', 1),)) + TR138_MEMBERS,
                                    description="v0.461 の開発用の部分的な集合: CS-KYUURA-PLAY-TR137@1 の 107 規約のうち、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 を、その箇所と新しい経路を持つ PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 に入れかえた 107 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.462（docs/play-convention-tr139-v0.462.md）: こんらんのコインで「にげる」が失敗しても、「ふうせんのみ」をトラッシュする（BB1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR139@1 だけに入れる
TR139_SET_ID = "CS-KYUURA-PLAY-TR139"
TR139_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S2 の案 A: 失敗しても、トラッシュする。エネルギーは要らない。そのポケモンは、その番はもう「にげる」を宣言できない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR139_REFERENCES = ('docs/play-convention-tr139-v0.462.md',
 'docs/play-stop-decision-sheet-v0.460.md',
 'docs/pokemon-tools-stadiums-v0.81.md',
 'docs/retreat-confusion-v0.3c.md')

BALLOON_BERRY_DISCARDED_ON_FAILED_RETREAT_ID = "PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT"

_TR139_CONVENTIONS = (
    Convention(BALLOON_BERRY_DISCARDED_ON_FAILED_RETREAT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ふうせんのみの「「にげる」とき、このカードをトラッシュする」は、こんらんのコインの「うら」で「にげる」が失敗したときにも当てはまる。失敗したら、入れ替えずに、ふうせんのみをトラッシュする",
               content={'adoption': TR139_ADOPTION,
                        'applies_when': 'BB1 の停止コードで止める、ふうせんのみをつけた、こんらん状態のポケモンの「にげる」',
                        'identification': '停止コード UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT。カード ID では分けない',
                        'on_apply': {'heads': '入れ替えたあと、ふうせんのみをトラッシュする（こんらん状態でないときと同じ）', 'tails': '入れ替えずに、ふうせんのみをトラッシュする。そのポケモンは、その番はもう「にげる」を宣言できない（公式ルール p.311）', 'log': '規約を当てた記録を、こんらんのコインの前に 1 回'},
                        'record': ['player', 'pokemon_id', 'card'],
                        'unchanged': ['必要なエネルギーの数の読み方が決まらない場面（CP2。止める）', '失敗した「にげる」に、［おとしあな］・「おいうち」・［CHASE］が当たるか（SH1・RR1。止める）', 'こんらん状態でないポケモンの「にげる」', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT',), references=TR139_REFERENCES),
)
TR139_MEMBERS = tuple((c.id, c.version) for c in _TR139_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR139_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR139_SET_ID, 1): ConventionSet(TR139_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR138_SET_ID, 1)].members + TR139_MEMBERS,
                                    description="v0.462 の開発用の部分的な集合: CS-KYUURA-PLAY-TR138@1 の 107 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.466（docs/play-convention-tr140-v0.466.md）: ［カブトアーマー］を、「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる（KA1・RB4・EX1・DE1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR140@1 だけに入れる
TR140_SET_ID = "CS-KYUURA-PLAY-TR140"
TR140_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U1 の案 A: 当てはめる。20 は 10 に、ふつうの「どく」の 10 は 0 になる。レインボーエネルギーをつけたときの 10 ダメージ・「ロケット団の爆発ジム」のダメージ・悪エネルギーがポケモンチェックで与えるダメージにも、まとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR140_REFERENCES = ('docs/play-convention-tr140-v0.466.md',
 'docs/play-stop-decision-sheet-v0.465.md',
 'docs/play-convention-tr121-v0.430.md',
 'docs/fossil-hidden-info-v0.47.md',
 'docs/stadium-reuse-special-energy-v0.58.md',
 'docs/darkness-metal-energy-v0.78.md')

RECEIVED_DAMAGE_POWERS_APPLY_TO_CHECK_AND_CARD_DAMAGE_ID = "PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE"

_TR140_CONVENTIONS = (
    Convention(RECEIVED_DAMAGE_POWERS_APPLY_TO_CHECK_AND_CARD_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "受けるダメージ全体を書き、ワザに限っていない常にはたらく特殊能力（［カブトアーマー］など）は、ポケモンチェックの「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる",
               content={'adoption': TR140_ADOPTION,
                        'applies_when': 'KA1・RB4・EX1・DE1 の停止コードで止める場面のうち、当てはめる順番（鋼エネルギーの前後）で最終の量が変わらないとき',
                        'identification': '停止コード 4 つ。カード ID では分けない',
                        'on_apply': {'effect': 'その特殊能力を当てはめた量のダメージを受ける。0 なら、ダメージを受けない。「どく」状態は変わらない',
                                     'metal': '鋼エネルギーの「-10」は、今までどおり当てはめる',
                                     'log': '規約を当てた記録（受けるポケモンの持ち主・場の番号・受けるダメージ）のあとに、そのダメージ。ダメージの記録に、当てはめる前の量と当てはめた特殊能力を書く'},
                        'record': ['player', 'pokemon_id', 'amount'],
                        'unchanged': ['当てはめる順番で量が変わる場面（止める）', '「ふくらむ」などの、次の相手の番だけの効果（ポケモンチェックではたらかない）', 'こんらんのダメージ', 'ダメージカウンターをのせる効果', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER', 'UNRESOLVED_RAINBOW_DAMAGE_RECEIVED_POWER', 'UNRESOLVED_MINEFIELD_DAMAGE_RECEIVED_POWER', 'UNRESOLVED_DARKNESS_DAMAGE_RECEIVED_POWER'), references=TR140_REFERENCES),
)
TR140_MEMBERS = tuple((c.id, c.version) for c in _TR140_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR140_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR140_SET_ID, 1): ConventionSet(TR140_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR139_SET_ID, 1)].members + TR140_MEMBERS,
                                    description="v0.466 の開発用の部分的な集合: CS-KYUURA-PLAY-TR139@1 の 108 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.467（docs/play-convention-tr141-v0.467.md）: ［とうめい］のポケモンがいるときも、1 匹に 1 枚ずつのワザのコインを、先にすべて投げる（TS1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR141@1 だけに入れる
TR141_SET_ID = "CS-KYUURA-PLAY-TR141"
TR141_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U2 の案 A: ワザのコインを先に全員ぶん投げる。そのあと、「おもて」のポケモンに順にダメージを与える。［とうめい］のコインは、ゴーストがダメージを受ける時に投げる。同じ形の 4 つのワザにまとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR141_REFERENCES = ('docs/play-convention-tr141-v0.467.md',
 'docs/play-stop-decision-sheet-v0.465.md',
 'docs/coins-defense-rebellion-v0.60.md',
 'docs/spread-damage-allocation-v0.115.md')

ALL_ATTACK_COINS_BEFORE_DAMAGE_ID = "PC-ALL-ATTACK-COINS-BEFORE-DAMAGE"

_TR141_CONVENTIONS = (
    Convention(ALL_ATTACK_COINS_BEFORE_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモン 1 匹に 1 枚ずつコインを投げるワザは、［とうめい］のポケモンがいるときも、ワザのコインを先にすべて投げ、そのあと「おもて」のポケモンに順にダメージを与える。［とうめい］のコインは、そのポケモンがダメージを受ける時に投げる",
               content={'adoption': TR141_ADOPTION,
                        'applies_when': 'TS1 の停止コードで止める場面（1 匹に 1 枚ずつコインを投げるワザの対象に、［とうめい］がはたらいているポケモンがいて、そのあとに並ぶ対象がいる）',
                        'identification': '停止コード UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER。カード ID では分けない',
                        'on_apply': {'order': 'ワザのコイン（並びの順に全員ぶん）→「おもて」のポケモンに、並びの順でダメージ。［とうめい］のポケモンは、ダメージを受ける時にコインを投げる', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・あとに対象が並ぶ［とうめい］のポケモン）を、ワザのコインの前に 1 回'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['［とうめい］のポケモンがいない・並びの最後にだけいる場面（今までも同じ順）', '2 匹以上の［とうめい］のコインの順番（T27。続行規約のない場面は止める）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER',), references=TR141_REFERENCES),
)
TR141_MEMBERS = tuple((c.id, c.version) for c in _TR141_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR141_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR141_SET_ID, 1): ConventionSet(TR141_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR140_SET_ID, 1)].members + TR141_MEMBERS,
                                    description="v0.467 の開発用の部分的な集合: CS-KYUURA-PLAY-TR140@1 の 109 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.468（docs/play-convention-tr142-v0.468.md）: 相手の「サイコクラッシュ」などは、［へんしん］のメタモンについているどの色のエネルギーカードも、その色として数える（TE1・SV5。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR142@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.420 の PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR142_SET_ID = "CS-KYUURA-PLAY-TR142"
TR142_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U3 の案 A: バトル場の［へんしん］のメタモンについているカードは、どれも「超」として数える。相手のワザがメタモンのエネルギーの色を見る、「ろうでん」と「コアストリーム」にもまとめて当てる。「コアストリーム」は、どの色を選んでもメタモンに当たる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR142_REFERENCES = ('docs/play-convention-tr142-v0.468.md',
 'docs/play-stop-decision-sheet-v0.465.md',
 'docs/play-convention-tr114-v0.420.md',
 'docs/play-convention-tr107-v0.408.md',
 'docs/field-energy-card-counts-v0.111.md',
 'docs/type-energy-colors-v0.88.md',
 'docs/selected-target-damage-v0.89.md')

TRANSFORM_ENERGY_ANY_COLOR_OPPONENT_COUNTS_ID = "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS"

_TR142_CONVENTIONS = (
    Convention(TRANSFORM_ENERGY_ANY_COLOR_OPPONENT_COUNTS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンについている基本エネルギーカードは、相手のワザが「○」エネルギーカードの枚数・「○」エネルギーの数を数えるときと、選んだ色のエネルギーがついているかを見るときも、どの色としてもあつかう。ほかの場面は、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 と同じ",
               content={'adoption': TR142_ADOPTION,
                        'applies_when': 'TE1・SV5 の停止コードで止める箇所のうち、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 '
                                        'と同じ箇所と、［へんしん］のメタモン（TE1）について、相手のワザが「○」エネルギーカードの枚数・「○」エネルギーの数を数える要素、選んだ色のエネルギーがついているかを見る要素。どれも、ついているカードがすべて基本エネルギーカードのとき',
                        'earlier_sites': 'PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['extra_energy_damage',
                                  'discard_own_energy',
                                  'extra_energy_damage_mixed',
                                  'discard_each_type',
                                  'optional_discard_bonus',
                                  'own_energy_coins',
                                  'opponent_discard_until_tails',
                                  'move_one_energy',
                                  'opponent_energy_cards',
                                  'opponent_energy_units',
                                  'opponent_energy_presence'],
                        'path_meanings': {'opponent_energy_cards': '相手の場のポケモンについている「○」エネルギーカードの枚数を数える要素（「サイコクラッシュ」）',
                                          'opponent_energy_units': '選んだ相手のポケモンについている「○」エネルギーの数を数える要素（「ろうでん」）',
                                          'opponent_energy_presence': '選んだ色のエネルギーがついている相手のポケモンを対象にする要素（「コアストリーム」）。どの色を選んでも当てはまる（「悪」「鋼」も）'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT・UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ついているカードを、どれも「○」エネルギーカード・「○」エネルギーとして数える。選んだ色のエネルギーがついているものとする', 'log': '入れかえた規約と同じ項目（element は経路の名前。target_owner はメタモンの持ち主）を、ダメージの前に、同じワザで 1 回'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element', 'energy_type'],
                        'unchanged': ['ベンチのメタモン（［へんしん］がはたらかないので、カードのもとの色で見る）', '特殊エネルギーがついているとき（止める）', '［すごいへんしん］のメタモンを相手のワザが数える 3 つの経路（SV5。止める）', '聞かれた色のカードだけがついているとき（止まらない）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED', 1),),
               scenes=('UNRESOLVED_TRANSFORM_ENERGY_COUNT', 'UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS'), references=TR142_REFERENCES),
)
TR142_MEMBERS = tuple((c.id, c.version) for c in _TR142_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR142_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR142_SET_ID, 1): ConventionSet(TR142_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR141_SET_ID, 1)].members if m not in (('PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED', 1),)) + TR142_MEMBERS,
                                    description="v0.468 の開発用の部分的な集合: CS-KYUURA-PLAY-TR141@1 の 110 規約のうち、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1 に入れかえた 110 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.471（docs/play-convention-tr143-v0.471.md）: アンノーンの［DARK df］などが 2 匹以上ではたらきうるとき、1 つだけはたらく（DF1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR143@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.272 の PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR143_SET_ID = "CS-KYUURA-PLAY-TR143"
TR143_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V2 の案 A: 1 つだけはたらく。ダメージは「-30」。同じ書き方の、アンノーン[N] の［NORMAL df］とアンノーンM の［METAL df］にもまとめて当てる。どちらのアンノーンがはたらいても結果が同じときだけ当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR143_REFERENCES = ('docs/play-convention-tr143-v0.471.md',
 'docs/play-stop-decision-sheet-v0.470.md',
 'docs/play-convention-tr25-v0.272.md',
 'docs/unown-research-idfnj-v0.97.md')

SELF_EXCLUDING_DAMAGE_POWERS_ONE_WORKS_ID = "PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS"

_TR143_CONVENTIONS = (
    Convention(SELF_EXCLUDING_DAMAGE_POWERS_ONE_WORKS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く、受けるダメージをへらす同じ力が、自分の場の 2 匹以上ではたらきうるとき、1 つだけはたらく。［わるいはどう］の場面は、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 と同じ",
               content={'adoption': TR143_ADOPTION,
                        'applies_when': 'DF1 の停止コードで止める箇所のうち、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 と同じ箇所と、受けるワザのダメージの計算（［DARK df］・［NORMAL df］・［METAL df］）で、候補のどれがはたらいても、受けるダメージと要る決定が同じとき',
                        'earlier_sites': 'PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 と同じ箇所・同じ処理・同じ記録の項目（element・target を書かない）',
                        'paths': ['dark_pulse', 'damage_modifier'],
                        'path_meanings': {'dark_pulse': '［わるいはどう］の追加のコイン', 'damage_modifier': '受けるワザのダメージをへらす力（［DARK df］など）'},
                        'identification': '停止コード UNRESOLVED_SELF_EXCLUDING_POWER_COPIES の、上の箇所の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '1 匹ぶんの「-30」を当てはめる。段階は今までと同じ（受けるポケモン自身の力なら 8、ほかなら 6）',
                                     'which': 'どれがはたらくかは決めない。ダメージの記録に書く持ち主は、記録のための代表（候補の最初）',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・候補の場の番号・代表・受けるポケモン・経路）を、ダメージの記録の直前に書く'},
                        'record': ['player', 'source', 'pokemon_ids', 'pokemon_id', 'target', 'element'],
                        'unchanged': ['候補が 1 匹のときの処理', '候補のどれがはたらくかで、受けるダメージか要る決定が変わるとき（止める）', 'ワザでない特殊能力のダメージに当てはめるか（DF2。止める）', '除く効果の範囲の問い（FA1・SS1）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-SELF-EXCLUDING-POWER-ONE-WORKS', 1),),
               scenes=('UNRESOLVED_SELF_EXCLUDING_POWER_COPIES',), references=TR143_REFERENCES),
)
TR143_MEMBERS = tuple((c.id, c.version) for c in _TR143_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR143_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR143_SET_ID, 1): ConventionSet(TR143_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR142_SET_ID, 1)].members if m not in (('PC-SELF-EXCLUDING-POWER-ONE-WORKS', 1),)) + TR143_MEMBERS,
                                    description="v0.471 の開発用の部分的な集合: CS-KYUURA-PLAY-TR142@1 の 110 規約のうち、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 を、その箇所と新しい経路を持つ PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1 に入れかえた 110 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.472（docs/play-convention-tr144-v0.472.md）: ［ガスのからだ］の最大 HP が下がってダメージ以下になったポケモンは、カードを使い終わったすぐあとにきぜつする（MH1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR144@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.434 の PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR144_SET_ID = "CS-KYUURA-PLAY-TR144"
TR144_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V3 の案 A: カードを使い終わったすぐあとに、きぜつさせる。相手がサイドを 1 枚取り、番は続く。同じように止まる、ほかのカードと「にげる」にもまとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR144_REFERENCES = ('docs/play-convention-tr144-v0.472.md',
 'docs/play-stop-decision-sheet-v0.470.md',
 'docs/play-convention-tr125-v0.434.md',
 'docs/play-convention-tr112-v0.418.md',
 'docs/play-convention-tr106-v0.407.md',
 'docs/effective-pokemon-properties-v0.48.md')

HP_POWER_WEAKENED_KNOCKOUT_ID = "PC-HP-POWER-WEAKENED-KNOCKOUT"

_TR144_CONVENTIONS = (
    Convention(HP_POWER_WEAKENED_KNOCKOUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "最大HPを大きくする特殊能力（［ガスのからだ］）の大きくする数が、トレーナーの処理か「にげる」のエネルギーの支払いでへり、最大HP がのっているダメージ以下に下がったポケモンは、そのトレーナーを使い終わったすぐあと・「にげる」のすぐあとに「きぜつ」する。ほかの場面は、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 と同じ",
               content={'adoption': TR144_ADOPTION,
                        'applies_when': 'MH1 の停止コードで止める場面のうち、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 と同じ場面と、最大HPを大きくする特殊能力の大きくする数が、トレーナーの処理・「にげる」のエネルギーの支払いでへって下がるとき',
                        'earlier_sites': 'PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['stadium_replaced', 'left_active', 'left_active_reaction', 'hp_power_trainer', 'hp_power_retreat'],
                        'path_meanings': {'hp_power_trainer': 'トレーナーの処理で、エネルギーカードがへる・特殊能力が消える', 'hp_power_retreat': '「にげる」のエネルギーの支払いで、エネルギーカードがへる'},
                        'identification': '停止コード UNRESOLVED_MAX_HP_DROP の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'トレーナーを使い終わったところ・「にげる」の入れ替えのあとで、そのときのダメージが最大HP 以上なら「きぜつ」させる（ログの timing は trainer・retreat）。2 匹以上なら同時。相手がサイドを取り、番は続く',
                                     'log': '下がったときに、規約を当てた記録（使ったプレイヤー・ポケモンの場の番号・その持ち主・経路）'},
                        'record': ['player', 'pokemon_id', 'target_owner', 'card', 'element'],
                        'unchanged': ['こんらん状態のポケモンの「にげる」（失敗しうる。止める）',
                                      '「にげる」に、相手の［おとしあな］・［CHASE］・おいうちが重なる・出たポケモンが［まきびし］できぜつする場面（止める）',
                                      '特殊能力・進化・スタジアムで［ガスのからだ］の最大HP が下がる場面（かがくへんかガスのポケモンが場に出るなど。止める）',
                                      'ワザの効果で下がる場面（前から、ワザのあとのきぜつの判定で処理する）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(('PC-REACTION-SWITCH-MAX-HP-KNOCKOUT', 1),),
               scenes=('UNRESOLVED_MAX_HP_DROP',), references=TR144_REFERENCES),
)
TR144_MEMBERS = tuple((c.id, c.version) for c in _TR144_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR144_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR144_SET_ID, 1): ConventionSet(TR144_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR143_SET_ID, 1)].members if m not in (('PC-REACTION-SWITCH-MAX-HP-KNOCKOUT', 1),)) + TR144_MEMBERS,
                                    description="v0.472 の開発用の部分的な集合: CS-KYUURA-PLAY-TR143@1 の 110 規約のうち、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 を、その箇所と新しい経路を持つ PC-HP-POWER-WEAKENED-KNOCKOUT@1 に入れかえた 110 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.473（docs/play-convention-tr145-v0.473.md）: ワザで手札からベンチに出したポケモンにも、「ロケット団の爆発ジム」のコインを投げる（HB1。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR145@1 だけに入れる
TR145_SET_ID = "CS-KYUURA-PLAY-TR145"
TR145_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V1 の案 A: コインを投げる。1 匹出すごとに、そのポケモンの持ち主が投げ、「うら」ならすぐに 20 ダメージ。そのあと、次のポケモンを出す。わるいヘルガーの「ぶきみなとおぼえ」にもまとめて当て、入れ替える前にコインを投げる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR145_REFERENCES = ('docs/play-convention-tr145-v0.473.md',
 'docs/play-stop-decision-sheet-v0.470.md',
 'docs/hand-bench-attack-conditions-v0.121.md',
 'docs/stadiums-v0.57.md')

MINEFIELD_ON_ATTACK_HAND_BENCH_ID = "PC-MINEFIELD-ON-ATTACK-HAND-BENCH"

_TR145_CONVENTIONS = (
    Convention(MINEFIELD_ON_ATTACK_HAND_BENCH_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果で、手札の「たねポケモン」「ベイビィポケモン」をベンチに出すときも、「ロケット団の爆発ジム」が場にあれば、1 匹出すごとに、そのポケモンの持ち主がコインを投げ、「うら」ならすぐに 20 ダメージ",
               content={'adoption': TR145_ADOPTION,
                        'applies_when': 'HB1 の停止コードで止める場面のうち、「ロケット団の爆発ジム」だけがかかわるとき（［ヒートプレート］・特殊能力を止める効果・使える［ベンチガード］がない）',
                        'identification': '停止コード UNRESOLVED_ATTACK_HAND_BENCH_REACTION。カード ID では分けない',
                        'on_apply': {'order': '1 匹出す → 持ち主がコインを投げる →「うら」なら 20 ダメージ → 次のポケモンを出す。「ぶきみなとおぼえ」は、そのあとに入れ替える', 'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・出したポケモンの持ち主・場の番号・スタジアムのカード）を、コインの前に、1 匹ごとに書く'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id', 'card'],
                        'unchanged': ['［ヒートプレート］・特殊能力を止める効果がある場面（止める）', '控えに使える［ベンチガード］がある場面（止める）', '場に出た時の特殊能力を持つカードを選ぶ場面（止める）', '手札からふつうに出す・「エリカの香水」で出させる場面（今まで通り）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_ATTACK_HAND_BENCH_REACTION',), references=TR145_REFERENCES),
)
TR145_MEMBERS = tuple((c.id, c.version) for c in _TR145_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR145_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR145_SET_ID, 1): ConventionSet(TR145_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR144_SET_ID, 1)].members + TR145_MEMBERS,
                                    description="v0.473 の開発用の部分的な集合: CS-KYUURA-PLAY-TR144@1 の 110 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.477（docs/play-convention-tr146-v0.477.md）: ダメージも効果も受けない相手への、「からではさむ」などのコインを、説明どおり投げる（HC3。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR146@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.461 の PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR146_SET_ID = "CS-KYUURA-PLAY-TR146"
TR146_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y2 の案 A: 使える。コインは説明どおり投げる。守られた相手は、ダメージも効果も受けない。「うら」なら失敗するワザは、「うら」なら失敗する。同じ形の 9 つのワザにまとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR146_REFERENCES = ('docs/play-convention-tr146-v0.477.md',
 'docs/play-stop-decision-sheet-v0.476.md',
 'docs/play-convention-tr138-v0.461.md',
 'docs/barrier-failure-coin-v0.214.md',
 'docs/barrier-remaining-hc3-v0.211.md')

PREVENTED_DAMAGE_AND_EFFECT_COIN_FLIPPED_ID = "PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED"

_TR146_CONVENTIONS = (
    Convention(PREVENTED_DAMAGE_AND_EFFECT_COIN_FLIPPED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ダメージも効果も受けない相手の対戦ポケモンへの、ダメージと効果（またはそのワザの成否）だけを決めるコインは、説明どおり投げる。相手はダメージも効果も受けない。ほかの箇所は、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 と同じ",
               content={'adoption': TR146_ADOPTION,
                        'applies_when': 'HC3 の停止コードで止める箇所のうち、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 と同じ箇所と、ワザ全体のコインが、相手の対戦ポケモンへのダメージと効果だけか、それだけのワザの成否を決め、そのダメージも効果も無効なとき',
                        'earlier_sites': 'PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 と同じ箇所・同じ処理・同じ記録の項目',
                        'paths': ['whole_attack_marker_coin',
                                  'whole_attack_protected_status_coin',
                                  'whole_attack_protected_status_coins',
                                  'whole_attack_protected_effect_coin',
                                  'whole_attack_protected_damage_and_effect_coin',
                                  'energy_discard_protected_coin'],
                        'path_meanings': {'whole_attack_protected_damage_and_effect_coin': '相手の対戦ポケモンへのダメージと効果、またはそのワザの成否を決める、ワザ全体のコイン（「からではさむ」「じごくがため」など）'},
                        'identification': '停止コード UNRESOLVED_PREVENTED_EFFECT_COIN の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'coin': 'ワザを使ったプレイヤーが、説明の枚数', 'result': '成否のコインの「うら」ならワザは失敗する。ほかは、相手がダメージも効果も受けない', 'log': 'v0.461 と同じ項目。コインの前に 1 回だけ記録する'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id'],
                        'unchanged': ['バリアーと［ひかりのはどう］の相手（今までも止めずに投げている箇所。規約の記録はない）', 'コインが、控えや自分への処理もいっしょに決める箇所（止める）', '選んだポケモンへの効果を決めるコイン（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT', 1),),
               scenes=('UNRESOLVED_PREVENTED_EFFECT_COIN',), references=TR146_REFERENCES),
)
TR146_MEMBERS = tuple((c.id, c.version) for c in _TR146_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR146_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR146_SET_ID, 1): ConventionSet(TR146_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR145_SET_ID, 1)].members if m not in (('PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT', 1),)) + TR146_MEMBERS,
                                    description="v0.477 の開発用の部分的な集合: CS-KYUURA-PLAY-TR145@1 の 111 規約のうち、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 を、その箇所と新しい経路を持つ PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1 に入れかえた 111 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.478（docs/play-convention-tr147-v0.478.md）: きあいのハチマキをつけた 2 匹以上が残りHPをなくしたとき、バトル場 → ベンチの順に 1 匹ずつコインを投げる（G40・G16。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR147@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.337 の PC-FOCUS-BAND-BEFORE-EXP-ALL@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR147_SET_ID = "CS-KYUURA-PLAY-TR147"
TR147_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y1 の案 A: ハチマキの持ち主が、バトル場 → ベンチの並びの順に、1 匹につき 1 枚ずつコインを投げる。「おもて」のポケモンだけが残りHP「10」で残る。全員ぶん投げたあと、「うら」のポケモンが同時にきぜつする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR147_REFERENCES = ('docs/play-convention-tr147-v0.478.md',
 'docs/play-stop-decision-sheet-v0.476.md',
 'docs/play-convention-tr58-v0.337.md',
 'docs/play-convention-tr34-v0.283.md',
 'docs/pokemon-tools-stadiums-v0.81.md')

FOCUS_BANDS_IN_BOARD_ORDER_ID = "PC-FOCUS-BANDS-IN-BOARD-ORDER"

_TR147_CONVENTIONS = (
    Convention(FOCUS_BANDS_IN_BOARD_ORDER_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザで、きあいのハチマキをつけた 2 匹以上のポケモンが残りHPをなくしたとき、持ち主が、バトル場 → ベンチの並びの順に、1 匹につき 1 枚ずつコインを投げる。「うら」のポケモンは、全員ぶん投げたあとに同時にきぜつする。きあいのハチマキ 1 つと学習装置の場面は、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 と同じ",
               content={'adoption': TR147_ADOPTION,
                        'applies_when': 'G40・G16 の停止コードで止める場面のうち、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 と同じ場面と、きぜつの判定の候補が、同じ持ち主の 2 匹以上のきあいのハチマキ（と、その持ち主の対戦ポケモンの「きぜつ」の学習装置）だけのとき',
                        'earlier_sites': 'PC-FOCUS-BAND-BEFORE-EXP-ALL@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['focus_band_then_exp_all', 'focus_bands_in_order'],
                        'path_meanings': {'focus_band_then_exp_all': 'きあいのハチマキのコイン → 「うら」なら学習装置の決定', 'focus_bands_in_order': '2 つ以上のきあいのハチマキのコインを、並びの順に投げる'},
                        'identification': '停止コード UNRESOLVED_KO_PREVENTION_ORDER の、上の候補の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '今までのきあいのハチマキの処理を、並びの順に 1 匹ずつ。対戦ポケモンが「きぜつ」するなら、全員ぶんのあとに今までの学習装置の処理', 'log': '規約を当てた記録（ポケモンの持ち主・場の番号・経路）を、それぞれのコインの直前に書く'},
                        'record': ['player', 'pokemon_id', 'element'],
                        'unchanged': ['こんじょう・［ファイナルビーム］が並ぶ場面（止める）', '控えのきあいのハチマキ 1 つと、対戦ポケモンの「きぜつ」の学習装置が並ぶ場面（止める）', 'みちづれと重なる場面・同時のきぜつ（C18 など）と重なる場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-FOCUS-BAND-BEFORE-EXP-ALL', 1),),
               scenes=('UNRESOLVED_KO_PREVENTION_ORDER',), references=TR147_REFERENCES),
)
TR147_MEMBERS = tuple((c.id, c.version) for c in _TR147_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR147_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR147_SET_ID, 1): ConventionSet(TR147_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR146_SET_ID, 1)].members if m not in (('PC-FOCUS-BAND-BEFORE-EXP-ALL', 1),)) + TR147_MEMBERS,
                                    description="v0.478 の開発用の部分的な集合: CS-KYUURA-PLAY-TR146@1 の 111 規約のうち、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 を、その箇所と新しい経路を持つ PC-FOCUS-BANDS-IN-BOARD-ORDER@1 に入れかえた 111 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.479（docs/play-convention-tr148-v0.479.md）: 「サイコデュープ」などで「ゆびをふる」を選んだら、自分のワザとして使い、相手のワザを 1 つ選ぶ（HC9。2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR148@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.454 の PC-COPIED-ATTACK-REPEATS-COPYING@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR148_SET_ID = "CS-KYUURA-PLAY-TR148"
TR148_ADOPTION = "利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y3 の案 A: 選べる。「ゆびをふる」をミュウのワザとして説明どおり使い、相手の対戦ポケモンのワザを 1 つ選ぶ。写すワザで「ゆびをふる」（ピクシー・ピッピ・トゲピー）・「おおきくゆびをふる」・「ちょうのうりょく」を選ぶ場面に、まとめて当てる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR148_REFERENCES = ('docs/play-convention-tr148-v0.479.md',
 'docs/play-stop-decision-sheet-v0.476.md',
 'docs/play-convention-tr137-v0.454.md',
 'docs/play-convention-tr95-v0.391.md',
 'docs/fossil-basic-virtual-attacks-v0.120.md')

COPIED_ATTACK_CHOOSES_COPYING_ID = "PC-COPIED-ATTACK-CHOOSES-COPYING"

_TR148_CONVENTIONS = (
    Convention(COPIED_ATTACK_CHOOSES_COPYING_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "相手のワザを選んで写すワザで、「ゆびをふる」「おおきくゆびをふる」「ちょうのうりょく」を選んだら、自分のワザとして説明どおり使い、そのワザの範囲から相手のワザを選ぶ。2 段めまで。ほかの場面は、PC-COPIED-ATTACK-REPEATS-COPYING@1 と同じ",
               content={'adoption': TR148_ADOPTION,
                        'applies_when': 'HC9 の停止コードで止める場面のうち、PC-COPIED-ATTACK-REPEATS-COPYING@1 と同じときと、相手のワザを選んで写すワザで、必要なエネルギーを問わない、相手のワザを選んで写すワザを選ぶとき（2 段めに、止めずに選べるワザがあるとき）',
                        'earlier_sites': 'PC-COPIED-ATTACK-REPEATS-COPYING@1 と同じ場面・同じ処理・同じ記録の項目（element を書かない）',
                        'paths': ['return_to_hand_without_card', 'bench_full', 'sketch_mirror_move', 'requirements_lacking', 'same_copying_attack', 'copying_attack_chosen'],
                        'path_meanings': {'copying_attack_chosen': '「サイコデュープ」「ゆびをふる」などで、相手の「ゆびをふる」「おおきくゆびをふる」「ちょうのうりょく」を選ぶ'},
                        'identification': '停止コード UNRESOLVED_COPIED_ATTACK の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '選んだワザを、使っているポケモンのワザとして始めから処理する（コインがあれば投げ、説明の範囲から相手のワザを選ぶ）', 'log': 'v0.454 と同じ項目と経路の名前。写した記録（copy_attack）のあとに記録する'},
                        'record': ['player', 'source', 'copied', 'pokemon_id', 'element'],
                        'unchanged': ['写したワザで、さらに写すワザを選ぶ場面（選ぶと止める。「ちょうのうりょく」どうしのくり返しは今までどおり）',
                                      '「サイコデュープ」「スケッチ」「オウムがえし」「りゅうのいでんし」を選ぶ場面（止める）',
                                      '「スケッチ」「オウムがえし」で、写すワザを出す場面（止める）',
                                      '2 段めに選べるワザが、どれも使えないか決まらない場面（止める）',
                                      '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-ATTACK-REPEATS-COPYING', 1),),
               scenes=('UNRESOLVED_COPIED_ATTACK',), references=TR148_REFERENCES),
)
TR148_MEMBERS = tuple((c.id, c.version) for c in _TR148_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR148_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR148_SET_ID, 1): ConventionSet(TR148_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR147_SET_ID, 1)].members if m not in (('PC-COPIED-ATTACK-REPEATS-COPYING', 1),)) + TR148_MEMBERS,
                                    description="v0.479 の開発用の部分的な集合: CS-KYUURA-PLAY-TR147@1 の 111 規約のうち、PC-COPIED-ATTACK-REPEATS-COPYING@1 を、その箇所と新しい経路を持つ PC-COPIED-ATTACK-CHOOSES-COPYING@1 に入れかえた 111 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.483（docs/play-convention-tr149-v0.483.md）: 「まきちらせ!ベトベトガス」を使った時、バトル場で［でんせつのからだ］がはたらいているポケモンの特殊能力は止まらない（LB2。2026-12-26 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.482.md の AA1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR149@1 だけに入れる
TR149_SET_ID = "CS-KYUURA-PLAY-TR149"
TR149_ADOPTION = "利用者の決定（2026-12-26。決定用の一覧 docs/play-stop-decision-sheet-v0.482.md の AA1 の案 A: 使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンは、効果を受けない。その力は止まらない。ほかのすべてのポケモンの特殊能力は止まる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR149_REFERENCES = ('docs/play-convention-tr149-v0.483.md',
 'docs/play-stop-decision-sheet-v0.482.md',
 'docs/play-convention-tr13-v0.260.md',
 'docs/play-convention-tr72-v0.363.md',
 'docs/play-convention-tr86-v0.380.md',
 'docs/retreat-return-active-powers-v0.117.md')

LEGEND_BODY_KEPT_UNDER_GOOP_GAS_ID = "PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS"

_TR149_CONVENTIONS = (
    Convention(LEGEND_BODY_KEPT_UNDER_GOOP_GAS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "まきちらせ!ベトベトガスを使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンは、その効果を受けず、特殊能力は止まらない。その時に場にいたほかのポケモンの特殊能力は止まる。控えで効果を受けた［でんせつのからだ］のポケモンは、効果のあいだにバトル場に出ても、力は止まったまま",
               content={'adoption': TR149_ADOPTION,
                        'applies_when': 'LB2 の停止コードで止める場面: まきちらせ!ベトベトガスの効果がはたらいていて、［でんせつのからだ］を持つポケモンがバトル場にいるとき',
                        'paths': ['spared', 'stopped'],
                        'path_meanings': {'spared': '使った時に、バトル場で［でんせつのからだ］がはたらいているので、特殊能力が止まらない', 'stopped': '使った時に効果を受けたので、バトル場にいても、力は止まったまま'},
                        'identification': '停止コード UNRESOLVED_LEGEND_BODY_GOOP_GAS と、常にはたらく特殊能力の型。カード ID では分けない',
                        'on_apply': {'effect': '使った時に 1 回だけ決める。spared のポケモンを、止める範囲から除く。ほかは今までの処理',
                                     'log': '規約を当てた記録（ポケモンの持ち主・場の番号・いちばん上のカード・経路）。spared は効果を与える記録のすぐあと、stopped はそのポケモンがバトル場にいるコマンドの終わりに、効果 1 つにつき 1 回'},
                        'record': ['player', 'pokemon_id', 'card', 'element'],
                        'unchanged': ['使ったあとに場に出た・進化したポケモン（PC-GOOP-GAS-IN-PLAY-AT-USE@1 のまま。止まらない）', '効果を与えたあとの、［でんせつのからだ］の処理（はたらいていれば、トレーナーの効果を受けず、ついているトレーナーをトラッシュする）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_LEGEND_BODY_GOOP_GAS',), references=TR149_REFERENCES),
)
TR149_MEMBERS = tuple((c.id, c.version) for c in _TR149_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR149_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR149_SET_ID, 1): ConventionSet(TR149_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR148_SET_ID, 1)].members + TR149_MEMBERS,
                                    description="v0.483 の開発用の部分的な集合: CS-KYUURA-PLAY-TR148@1 の 111 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.516（docs/play-convention-tr150-v0.516.md）: ワザの効果で変わる「受けるダメージ」を、特殊能力のダメージにも当てはめる（DB1・IF1・GN1・TD1。2026-12-27 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.515.md の AB1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR150@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.430 の PC-TRAINER-DAMAGE-REDUCED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR150_SET_ID = "CS-KYUURA-PLAY-TR150"
TR150_ADOPTION = "利用者の決定（2026-12-27。決定用の一覧 docs/play-stop-decision-sheet-v0.515.md の AB1 の案 A: 説明がワザに限っていない「受けるダメージ」の効果は、特殊能力のダメージにもすべて当てはめる。今まで止めずに当てはめていなかった「ちいさくなる」「リフレクター」「かたくなる」なども当てはめる。「もろばバサミ」のあとの「バトル場は穴だらけ!」も 2 倍にする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR150_REFERENCES = ('docs/play-convention-tr150-v0.516.md',
 'docs/play-stop-decision-sheet-v0.515.md',
 'docs/play-convention-tr121-v0.430.md',
 'docs/play-convention-tr140-v0.466.md',
 'docs/search-energy-pokemon-v0.75.md',
 'docs/hand-bench-attack-conditions-v0.121.md',
 'docs/wigglytuff-helping-hand-v0.125.md')

RECEIVED_DAMAGE_EFFECTS_APPLY_TO_POWER_DAMAGE_ID = "PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE"

_TR150_CONVENTIONS = (
    Convention(RECEIVED_DAMAGE_EFFECTS_APPLY_TO_POWER_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザで与えた、受けるダメージを変える持続する効果は、説明がワザに限っていなければ、特殊能力のダメージにも当てはめる。トレーナーカードのダメージは、PC-TRAINER-DAMAGE-REDUCED@1 と同じに減らし、2 倍にする効果も当てはめる",
               content={'adoption': TR150_ADOPTION,
                        'applies_when': '特殊能力のダメージを受けるポケモンか、与えるポケモンに、受けるダメージを変える、ワザで与えた持続する効果がはたらいていて、当てはめると量が変わるとき（DB1・IF1・GN1 の停止コードで止める場面と、止めずに当てはめていなかった場面）。トレーナーのダメージは PC-TRAINER-DAMAGE-REDUCED@1 と同じときと、2 '
                                        '倍にする効果があるとき（TD1）',
                        'earlier_sites': 'TD1 の減らす効果は、PC-TRAINER-DAMAGE-REDUCED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['doubled', 'reduced', 'growled'],
                        'scene_meanings': {'UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE': '2 倍になる効果（もろばバサミ）',
                                           'UNRESOLVED_INFLATE_NON_ATTACK_DAMAGE': '減らす・半分にする・決まった数以下なら 0 にする効果（ふくらむ・ちいさくなる・リフレクター・かたくなるなど）',
                                           'UNRESOLVED_GROWL_NON_ATTACK_DAMAGE': 'ダメージを与えるポケモンが受けている「なきごえ」',
                                           'UNRESOLVED_TRAINER_DAMAGE_REDUCTION': 'トレーナーカードのダメージ'},
                        'identification': '停止コードと、持続する効果の型。ワザに限るかは、効果を与えたワザの説明の文面で見分ける。カード ID では分けない',
                        'on_apply': {'effect': '特殊能力のダメージの量に、受けるポケモンの特殊能力・ワザの効果・鋼エネルギー（NIP1X-010）を当てはめる', 'log': '規約を当てた記録を、ダメージの記録のすぐ前に、場面ごとに 1 回書く。ダメージの記録には、当てはめる前の量と、当てはめた効果を書く'},
                        'record': ['player', 'source', 'card', 'target_owner', 'pokemon_id', 'amount'],
                        'unchanged': ['「ダメージを受けない」状態・受けるダメージが 0 になる効果（からにこもるなど。特殊能力のダメージには関係しない）',
                                      '説明がワザに限る効果（バリアアタック・はがねのつばさなど）',
                                      '当てはめる順番（鋼エネルギーもふくむ）で量が変わる場面（MT1・TD1 で止める）',
                                      'アンノーン[N]の［NORMAL df］（DF2 で止める）',
                                      '厳密側・既存の集合の停止と処理']},
               conflicts=(('PC-TRAINER-DAMAGE-REDUCED', 1),),
               scenes=('UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE', 'UNRESOLVED_INFLATE_NON_ATTACK_DAMAGE', 'UNRESOLVED_GROWL_NON_ATTACK_DAMAGE', 'UNRESOLVED_TRAINER_DAMAGE_REDUCTION'), references=TR150_REFERENCES),
)
TR150_MEMBERS = tuple((c.id, c.version) for c in _TR150_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR150_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR150_SET_ID, 1): ConventionSet(TR150_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR149_SET_ID, 1)].members if m not in (('PC-TRAINER-DAMAGE-REDUCED', 1),)) + TR150_MEMBERS,
                                    description="v0.516 の開発用の部分的な集合: CS-KYUURA-PLAY-TR149@1 の 112 規約のうち、PC-TRAINER-DAMAGE-REDUCED@1 を、その箇所と新しい経路を持つ PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1 に入れかえた 112 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.536（docs/play-convention-tr151-v0.536.md）: ポケモンチェックの途中で HP に届いたポケモンを、「どく」まで終えてから 1 回だけ判定する（BY1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.536.md の AC1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR151@1 だけに入れる
TR151_SET_ID = "CS-KYUURA-PLAY-TR151"
TR151_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.536.md の AC1 の案 A: 1 と 2（「どく」）を終えてから、まとめて 1 回だけ判定する。途中で HP に届いたポケモンも、きのみで回復すれば場に残る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR151_REFERENCES = ('docs/play-convention-tr151-v0.536.md',
 'docs/play-stop-decision-sheet-v0.536.md',
 'docs/pokemon-check-order-v0.535.md',
 'docs/play-policy-s2a-spec.md',
 'docs/play-convention-tr60-v0.351.md',
 'docs/pokemon-tools-stadiums-v0.81.md')

CHECK_BERRY_AFTER_REACHING_HP_ID = "PC-CHECK-BERRY-AFTER-REACHING-HP"

_TR151_CONVENTIONS = (
    Convention(CHECK_BERRY_AFTER_REACHING_HP_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックでは、1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」を終えてから、1 回だけきぜつを判定する。1 の途中で HP 以上になったポケモンも場に残り、きのみがはたらく",
               content={'adoption': TR151_ADOPTION,
                        'applies_when': '決まった順番（番を終えたプレイヤーが決める。p.323）で 1 を処理すると、途中で HP 以上のダメージになり、そのあとのきのみで HP より小さくなるポケモンがいるとき（BY1 で止める場面）',
                        'earlier_sites': 'PC-CHECK-KO-POINT@1（1 のあとに HP 以上のポケモン）と同じ読み方。こちらは 1 の途中だけ',
                        'identification': '停止コードと、処理の途中のダメージ・最大HP。カード ID では分けない',
                        'on_apply': {'effect': '途中ではきぜつさせずに、残りの「指示されたこと」と「どく」を処理してから判定する', 'log': '規約を当てた記録を、悪エネルギー・くろこげマーカーのダメージの前に 1 回書く'},
                        'record': ['pokemon_ids'],
                        'unchanged': ['順番を決めるプレイヤー（番を終えたプレイヤー）', 'きのみがはたらく条件', '1 と 2 のあとに HP 以上のポケモンのきぜつ', 'きのみどうしの順番で結果が変わる場面（エンジンの未対応で止める）', '厳密側・既存の集合の停止と処理']},
               scenes=('UNRESOLVED_POKEMON_CHECK_BERRY_ORDER',), references=TR151_REFERENCES),
)
TR151_MEMBERS = tuple((c.id, c.version) for c in _TR151_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR151_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR151_SET_ID, 1): ConventionSet(TR151_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR150_SET_ID, 1)].members + TR151_MEMBERS,
                                    description="v0.536 の開発用の部分的な集合: CS-KYUURA-PLAY-TR150@1 の 112 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# 登録した続行規約の場面のうち、エンジンが止めなくなったもの（停止の方針の台帳の今の場面にない）。登録した規約の内容（照合値）は変えないので、場面はそのまま残り、当たることはない
NOT_RAISED_SCENES: Mapping[str, str] = MappingProxyType({
    "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER": "v0.538: 番を終えたプレイヤーに聞く（公式ルール 2000.02.14版 p.323。docs/char-coin-order-v0.538.md）",
})
# v0.542（docs/play-convention-tr152-v0.542.md）: きのみやくろこげマーカーがあるポケモンチェックでも、両方のきぜつを、すべて終えてから同時に判定する（ポケモンチェックの両方のきぜつ。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR152@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.351 の PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR152_SET_ID = "CS-KYUURA-PLAY-TR152"
TR152_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD1 の案 A: きのみ・マーカーがあっても、1 と 2 をすべて終えてから 1 回だけ判定し、同時のきぜつにする。サイドを取る順番と、バトル場に出す順番は J7 と同じ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR152_REFERENCES = ('docs/play-convention-tr152-v0.542.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr60-v0.351.md',
 'docs/pokemon-check-double-knockout-v0.253.md',
 'docs/pokemon-check-order-v0.535.md',
 'docs/char-coin-order-v0.538.md',
 'docs/play-convention-tr151-v0.536.md')

CHECK_DOUBLE_KNOCKOUT_AFTER_ALL_ID = "PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL"

_TR152_CONVENTIONS = (
    Convention(CHECK_DOUBLE_KNOCKOUT_AFTER_ALL_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックの 1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」で、両方のプレイヤーのポケモンがきぜつするとき、2 まで終えてから 1 回だけ判定し、同時の「きぜつ」として扱う。サイドを先に取るプレイヤーは番を終えたプレイヤーが選び、バトル場には次の番のプレイヤーから出す",
               content={'adoption': TR152_ADOPTION,
                        'applies_when': 'ポケモンチェックの両方のきぜつの停止コードで止める場面のうち、1 と 2 のあとに両方のプレイヤーの場に HP 以上のダメージのポケモンがいるとき',
                        'paths': ['darkness_and_poison', 'berry_in_play', 'char_damage'],
                        'path_meanings': {'darkness_and_poison': '1 の「指示されたこと」が悪エネルギーの効果だけ（v0.351 と同じ）', 'berry_in_play': '場にポケモンチェックのきのみがある（くろこげマーカーのダメージはない）', 'char_damage': 'くろこげマーカーのダメージがある'},
                        'identification': '停止コード UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、1 の「指示されたこと」→「どく」のダメージ → きぜつの判定に進む。きぜつの処理は、「どく」だけで両方がきぜつする場合（v0.253）と同じ', 'log': '規約を当てた記録（きぜつするポケモンの場の番号）を、ダメージの前に書く'},
                        'record': ['pokemon_ids'],
                        'unchanged': ['1 の「指示されたこと」の順番を決めるプレイヤー（番を終えたプレイヤー）', 'きぜつの処理の窓で答えの決まらない問い（ふしちょう）に当たる場面', '1 が何もない、「どく」だけの両方のきぜつ（v0.253 のまま。記録なし）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-CHECK-DOUBLE-KNOCKOUT-AT-END', 1),),
               scenes=('UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT',), references=TR152_REFERENCES),
)
TR152_MEMBERS = tuple((c.id, c.version) for c in _TR152_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR152_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR152_SET_ID, 1): ConventionSet(TR152_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR151_SET_ID, 1)].members if m not in (('PC-CHECK-DOUBLE-KNOCKOUT-AT-END', 1),)) + TR152_MEMBERS,
                                    description="v0.542 の開発用の部分的な集合: CS-KYUURA-PLAY-TR151@1 の 113 規約のうち、PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1 を、その箇所と新しい経路を持つ PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1 に入れかえた 113 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.543（docs/play-convention-tr153-v0.543.md）: 相手がバトル場に出したポケモンで姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる（TK1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR153@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.453 の PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR153_SET_ID = "CS-KYUURA-PLAY-TR153"
TR153_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD7 の案 A: 相手がバトル場に出したすぐあとに、メタモンをきぜつさせる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR153_REFERENCES = ('docs/play-convention-tr153-v0.543.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr136-v0.453.md',
 'docs/play-convention-tr46-v0.323.md',
 'docs/promote-dead-end-halt-v0.537.md')

TRANSFORM_CHANGE_KNOCKOUT_FACING_PROMOTED_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED"

_TR153_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_FACING_PROMOTED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "きぜつなどのあとの交代で、相手がバトル場に出したポケモンの姿になり、HP がのっているダメージ以下になった変身のポケモンを、出したすぐあとに「きぜつ」させる。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 と同じ",
               content={'adoption': TR153_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 と同じ箇所・経路と、きぜつなどのあとの交代で出たポケモンと向かい合う変身のポケモンの姿が変わる箇所（経路 facing_promoted）',
                        'earlier_sites': 'PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['source_knocked_out', 'promoted', 'trainer_end', 'power_end', 'check_source_knocked_out', 'retreat', 'attack_end_knocked_out', 'facing_promoted'],
                        'path_meanings': {'facing_promoted': 'きぜつなどのあとの交代で、相手がバトル場に出したポケモンの姿になる'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'facing_promoted': '出したポケモンへの反応（［まきびし］など）のあとに、変身のポケモンだけを「きぜつ」させる（ほかのきぜつと同時にしない）。サイド・勝ち負け・交代は今までどおり', 'log': '規約を当てた記録（経路 element つき）のすぐあとに「きぜつ」（timing transform）'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 の場面と、そこで止めたままにした場面', '出したポケモンが［まきびし］などできぜつする場面', '厳密側・既存の集合の停止']},
               conflicts=(('PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END', 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR153_REFERENCES),
)
TR153_MEMBERS = tuple((c.id, c.version) for c in _TR153_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR153_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR153_SET_ID, 1): ConventionSet(TR153_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR152_SET_ID, 1)].members if m not in (('PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END', 1),)) + TR153_MEMBERS,
                                    description="v0.543 の開発用の部分的な集合: CS-KYUURA-PLAY-TR152@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 に入れかえた 113 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.544（docs/play-convention-tr154-v0.544.md）: 「ねむり・マヒ」から回復して姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる（TK1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR154@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.543 の PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR154_SET_ID = "CS-KYUURA-PLAY-TR154"
TR154_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD3 の案 A: 回復して姿が変わったすぐあとに、きぜつさせる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR154_REFERENCES = ('docs/play-convention-tr154-v0.544.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr153-v0.543.md',
 'docs/play-convention-tr61-v0.352.md',
 'docs/pokemon-check-v0.3b.md')

TRANSFORM_CHANGE_KNOCKOUT_RECOVERED_ID = "PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED"

_TR154_CONVENTIONS = (
    Convention(TRANSFORM_CHANGE_KNOCKOUT_RECOVERED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックで「ねむり・マヒ」から回復して相手の対戦ポケモンの姿になり、HP がのっているダメージ以下になった変身のポケモンを、回復のすぐあとに「きぜつ」させてから、次の番を始める。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 と同じ",
               content={'adoption': TR154_ADOPTION,
                        'applies_when': 'TK1 の停止コードで止める箇所のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 と同じ箇所・経路と、ポケモンチェックの 3・4 で回復したポケモンの変身の姿が変わる箇所（経路 recovered）',
                        'earlier_sites': 'PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['source_knocked_out', 'promoted', 'trainer_end', 'power_end', 'check_source_knocked_out', 'retreat', 'attack_end_knocked_out', 'facing_promoted', 'recovered'],
                        'path_meanings': {'recovered': 'ポケモンチェックの 3（ねむり）・4（マヒ）で回復して、相手の対戦ポケモンの姿になる'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'recovered': '3・4 が終わったところで「きぜつ」させ、サイド・勝ち負け・交代のあとに次の番を始める（3・4 はくり返さない）', 'log': '規約を当てた記録（経路 element つき）のすぐあとに「きぜつ」（timing transform）'},
                        'record': ['player', 'source', 'pokemon_id', 'target_owner', 'element'],
                        'unchanged': ['PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 の場面と、そこで止めたままにした場面', '回復したほかのポケモンの特殊能力（かがくへんかガスなど）のために姿が変わる場面', '変身ではない理由で最大HP が下がる場面（MH1）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED', 1),),
               scenes=('UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING',), references=TR154_REFERENCES),
)
TR154_MEMBERS = tuple((c.id, c.version) for c in _TR154_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR154_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR154_SET_ID, 1): ConventionSet(TR154_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR153_SET_ID, 1)].members if m not in (('PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED', 1),)) + TR154_MEMBERS,
                                    description="v0.544 の開発用の部分的な集合: CS-KYUURA-PLAY-TR153@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 を、その箇所と新しい経路を持つ PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1 に入れかえた 113 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.545（docs/play-convention-tr155-v0.545.md）: ポケモンチェックの途中で残りHPが「10」になったら、その時点で［ずらかる］をはたらかせる（SC1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR155@1 だけに入れる
TR155_SET_ID = "CS-KYUURA-PLAY-TR155"
TR155_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD4 の案 A: 「10」になった時点ではたらく。残りの悪エネルギー・きのみ・「どく」は、オコリザルがいないので処理しない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR155_REFERENCES = ('docs/play-convention-tr155-v0.545.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr48-v0.326.md',
 'docs/reactive-powers-trainer-damage-v0.61.md',
 'docs/pokemon-check-order-v0.535.md')

SCRAM_DURING_POKEMON_CHECK_ID = "PC-SCRAM-DURING-POKEMON-CHECK"

_TR155_CONVENTIONS = (
    Convention(SCRAM_DURING_POKEMON_CHECK_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポケモンチェックの 1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」を 1 つ処理するごとに、残りHPが「10」になった［ずらかる］をその時点ではたらかせる。もどったポケモンには、残りの処理をしない",
               content={'adoption': TR155_ADOPTION,
                        'applies_when': 'ポケモンチェックの 1・2 の 1 つの処理で、力がはたらいている［ずらかる］のポケモンの残りHPがちょうど「10」になったとき（「10」を通りすぎるために SC1 で止める場面と、最後に「10」になる場面）',
                        'earlier_sites': 'PC-SCRAM-AT-REMAINING-HP@1（ワザの途中）と同じ読み方。こちらはポケモンチェックだけ',
                        'identification': '停止コード UNRESOLVED_SCRAM_TIMING の事例 pokemon-check と、処理ごとの残りHP。カード ID では分けない',
                        'on_apply': {'effect': 'その処理のすぐあとに山札にもどし、山札を切る。もどったポケモンの、残りの悪エネルギー・くろこげマーカーのダメージ・きのみ・「どく」は処理しない', 'log': '規約を当てた記録（持ち主・場の番号）のすぐあとに、［ずらかる］のログ'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['1 つの処理で 2 匹以上が同時に「10」になる場面', '力がもどった場面（SC2）・バトル場をはなれられない場面（AL3）', '1 つのワザの途中で「10」を通りすぎる場面', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SCRAM_TIMING#pokemon-check',), references=TR155_REFERENCES),
)
TR155_MEMBERS = tuple((c.id, c.version) for c in _TR155_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR155_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR155_SET_ID, 1): ConventionSet(TR155_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR154_SET_ID, 1)].members + TR155_MEMBERS,
                                    description="v0.545 の開発用の部分的な集合: CS-KYUURA-PLAY-TR154@1 の 113 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.546（docs/play-convention-tr156-v0.546.md）: ［ポイズンミスト］を使ったポケモンの力が消えたら、その効果も終わる（PO3。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR156@1 だけに入れる
TR156_SET_ID = "CS-KYUURA-PLAY-TR156"
TR156_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD6 の案 A: 効果も終わる。「どく」のダメージは 10。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR156_REFERENCES = ('docs/play-convention-tr156-v0.546.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/poison-mist-play-po-v0.145.md',
 'docs/damage-reactions-poison-sleep-v0.119.md')

POISON_MIST_POWER_LOST_ID = "PC-POISON-MIST-POWER-LOST"

_TR156_CONVENTIONS = (
    Convention(POISON_MIST_POWER_LOST_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［ポイズンミスト］を使ったポケモン（記録の発生源の場の番号）が場にいるまま、その特殊能力が消えたら、その発生源の記録の効果は終わる（そのあとのポケモンチェックで当てはめない）",
               content={'adoption': TR156_ADOPTION,
                        'applies_when': '中断のある記録の発生源の場の番号のポケモンが、ポケモンチェックの時点で場にいる（PO3 の #power-lost）。効果が続くかで「どく」の量が変わるときだけ',
                        'earlier_sites': 'PC-POISON-MIST-SOURCE-LEFT@1（発生源が場をはなれた記録）と同じ処理。こちらは場にいる発生源だけ',
                        'identification': '停止コード UNRESOLVED_POISON_MIST_SOURCE の事例 power-lost と、記録の中断の印。カード ID では分けない',
                        'per_source': '記録（発生源）ごとに判断する。ほかの発生源の記録は消さない',
                        'on_apply': {'effect': '力の消えた記録を当てはめずに、「どく」の量を求める', 'log': '規約を当てた記録（受けるポケモン・量・当てはめなかった記録の発生源）を、「どく」のダメージの直前に書く'},
                        'record': ['pokemon_id', 'amount', 'ended_mists'],
                        'unchanged': ['記録・中断の印（使ったプレイヤーの次の番の始めに、今までどおり消える）', '発生源が場をはなれた記録（v0.145）', 'ほかの特殊能力・持続する効果', '量が 1 つに決まる場面の量・記録', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_POISON_MIST_SOURCE#power-lost',), references=TR156_REFERENCES),
)
TR156_MEMBERS = tuple((c.id, c.version) for c in _TR156_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR156_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR156_SET_ID, 1): ConventionSet(TR156_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR155_SET_ID, 1)].members + TR156_MEMBERS,
                                    description="v0.546 の開発用の部分的な集合: CS-KYUURA-PLAY-TR155@1 の 114 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.547（docs/play-convention-tr157-v0.547.md）: ［へんしん］のメタモンは、やさしいカイリューの姿にもなり、写した［きせきのかぜ］も書いてあるとおりはたらく（TF1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR157@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.428 の PC-COPIED-POWERS-SCARE-WORKS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR157_SET_ID = "CS-KYUURA-PLAY-TR157"
TR157_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD8 の案 A: 書いてあるとおりはたらく。カイリューの［きせきのかぜ］も同時にはたらいているので、2 つあっても効果は 1 つのときと同じになる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR157_REFERENCES = ('docs/play-convention-tr157-v0.547.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr119-v0.428.md',
 'docs/light-powers-evolution-v0.84.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_POWERS_WIND_WORKS_ID = "PC-COPIED-POWERS-WIND-WORKS"

_TR157_CONVENTIONS = (
    Convention(COPIED_POWERS_WIND_WORKS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンの相手の対戦ポケモンが［きせきのかぜ］を持つカードのとき、そのカードと同じカードとしてあつかい、写した［きせきのかぜ］も、書いてあるとおりはたらく。ほかの場面は、PC-COPIED-POWERS-SCARE-WORKS@1 と同じ",
               content={'adoption': TR157_ADOPTION,
                        'applies_when': 'TF1 の停止コードで止める場面のうち、PC-COPIED-POWERS-SCARE-WORKS@1 と同じ場面と、［へんしん］のメタモンの相手の対戦ポケモンが［きせきのかぜ］を持つカードのとき',
                        'earlier_sites': 'PC-COPIED-POWERS-SCARE-WORKS@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['copied_shapeshift', 'copied_super_transform_power', 'copied_scare', 'copied_miraculous_wind'],
                        'path_meanings': {'copied_miraculous_wind': '［へんしん］で写した特殊能力が、場の特殊エネルギーカードの効果を消す［きせきのかぜ］'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、相手の対戦ポケモンの姿になる。メタモンがバトル場にいて変身しているあいだ、おたがいの場の特殊エネルギーカードは「無色」1 個ぶんになり、効果が消える', 'log': '規約を当てた記録（メタモンの持ち主・場の番号・変身のもとの場の番号）を、その姿になった操作の終わりに書く（同じ組で続くあいだは書かない）'},
                        'record': ['player', 'pokemon_id', 'target'],
                        'unchanged': ['ベイビィポケモンの姿のメタモンに、相手の［いあつ］が当たる場面（循環。TF1。止める）', '変身のもとがこの番に使った力（TF1。止める）', '［すごいへんしん］で［きせきのかぜ］を写す場面（SV4。止める）', '［エネエネ］・エナジーバーンと［きせきのかぜ］が重なる場面（WD1・WD2。止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-POWERS-SCARE-WORKS', 1),),
               scenes=('UNRESOLVED_TRANSFORM_COPIED_POWER',), references=TR157_REFERENCES),
)
TR157_MEMBERS = tuple((c.id, c.version) for c in _TR157_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR157_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR157_SET_ID, 1): ConventionSet(TR157_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR156_SET_ID, 1)].members if m not in (('PC-COPIED-POWERS-SCARE-WORKS', 1),)) + TR157_MEMBERS,
                                    description="v0.547 の開発用の部分的な集合: CS-KYUURA-PLAY-TR156@1 の 115 規約のうち、PC-COPIED-POWERS-SCARE-WORKS@1 を、その箇所と新しい経路を持つ PC-COPIED-POWERS-WIND-WORKS@1 に入れかえた 115 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.548（docs/play-convention-tr158-v0.548.md）: うらのカードについた悪エネルギーは、ポケモンチェックでおもてにしてから処理する（FD1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR158@1 だけに入れる
TR158_SET_ID = "CS-KYUURA-PLAY-TR158"
TR158_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD2 の案 A: おもてにしてから、そのカードで判断する。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR158_REFERENCES = ('docs/play-convention-tr158-v0.548.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/secret-plan-preflight-v0.67.md',
 'docs/face-down-pokemon-check-v0.533.md',
 'docs/darkness-metal-energy-v0.78.md')

FACE_DOWN_DARKNESS_REVEALED_ID = "PC-FACE-DOWN-DARKNESS-REVEALED"

_TR158_CONVENTIONS = (
    Convention(FACE_DOWN_DARKNESS_REVEALED_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "マチスの秘策でうらにしてベンチに出したカードに、ポケモンチェックのたびの効果のある悪エネルギーがついているとき、ポケモンチェックの始めにそのカードをおもてにし（「たねポケモン」でなければ、ついているカードごとトラッシュする）、おもてのカードで「悪」「わるい」ポケモンかを判断する",
               content={'adoption': TR158_ADOPTION,
                        'applies_when': 'ポケモンチェックの 1 の始めに、場のうらのカードに、ポケモンチェックのたびの効果のある悪エネルギーがついているとき（FD1 で止める場面のうち、悪エネルギーの「悪」または「わるい」ポケモンかの確かめだけ）',
                        'paths': ['darkness_energy_check'],
                        'path_meanings': {'darkness_energy_check': 'うらのカードに、ポケモンチェックのたびの効果のある悪エネルギーがついている'},
                        'identification': '停止コード UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'コイン・ダメージ・順番の決定より前に、番を終えたプレイヤーの場から順におもてにする。そのあとは、おもてのポケモンと同じ', 'log': '規約を当てた記録（持ち主・場の番号）のすぐあとに、おもてにしたログ'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['うらのカードの名前・HP・タイプなどを読むほかの場面（FD1。止める）', '悪エネルギーのついていないうらのカード（うらのまま）', '［きせきのかぜ］などで悪エネルギーの効果が消えている場面（うらのまま）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY',), references=TR158_REFERENCES),
)
TR158_MEMBERS = tuple((c.id, c.version) for c in _TR158_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR158_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR158_SET_ID, 1): ConventionSet(TR158_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR157_SET_ID, 1)].members + TR158_MEMBERS,
                                    description="v0.548 の開発用の部分的な集合: CS-KYUURA-PLAY-TR157@1 の 115 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.549（docs/play-convention-tr159-v0.549.md）: 「ぶきみなとおぼえ」で手札から出させられたアンノーンの、場に出した時の特殊能力を、持ち主が使える（HB1。2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR159@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.473 の PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR159_SET_ID = "CS-KYUURA-PLAY-TR159"
TR159_ADOPTION = "利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD5 の案 A: 出したすぐあと、入れ替える前に、そのポケモンの持ち主が使うかを決める。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR159_REFERENCES = ('docs/play-convention-tr159-v0.549.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr145-v0.473.md',
 'docs/hand-bench-attack-conditions-v0.121.md',
 'docs/unown-family-powers-v0.96.md')

ATTACK_HAND_BENCH_REACTIONS_ID = "PC-ATTACK-HAND-BENCH-REACTIONS"

_TR159_CONVENTIONS = (
    Convention(ATTACK_HAND_BENCH_REACTIONS_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザの効果で相手の手札からベンチに出したポケモンが「手札から場に出したとき」に使える特殊能力を持つなら、出したすぐあと、対戦ポケモンと入れ替える前に、そのポケモンの持ち主が使うかを決める。ほかの場面は、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 と同じ",
               content={'adoption': TR159_ADOPTION,
                        'applies_when': 'HB1 の停止コードで止める場面のうち、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 と同じ場面（経路 minefield）と、相手の手札から 1 枚を選んで出し、対戦ポケモンと入れ替えるワザで、場に出た時の特殊能力を持つカードを選ぶとき（経路 entry_power）',
                        'earlier_sites': 'PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['minefield', 'entry_power'],
                        'path_meanings': {'minefield': 'ロケット団の爆発ジムのコイン（v0.473 と同じ）', 'entry_power': '出したポケモンの、手札から場に出した時に使える特殊能力'},
                        'identification': '停止コード UNRESOLVED_ATTACK_HAND_BENCH_REACTION の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'entry_power': 'ワザの処理を止めて、持ち主に使うかを聞く。使ったら、その処理（きぜつ・交代をふくむ）を終えてから、ワザの入れ替えに進む', 'log': '規約を当てた記録（経路 element つき）を、出した記録のすぐあとに書く'},
                        'record': ['player', 'source', 'target_owner', 'pokemon_id', 'card', 'element'],
                        'unchanged': ['2 匹以上を同時に出せるワザ（ちょうはつ）で、場に出た時の特殊能力を持つカードを選ぶ場面', '使うと番が終わる特殊能力（［おたけび］）', '爆発ジムのコインと、場に出た時の特殊能力が重なる場面', '［ヒートプレート］・特殊能力を止める効果がある場面', '変身しているポケモンが場にいる場面', '厳密側・既存の集合の停止']},
               conflicts=(('PC-MINEFIELD-ON-ATTACK-HAND-BENCH', 1),),
               scenes=('UNRESOLVED_ATTACK_HAND_BENCH_REACTION',), references=TR159_REFERENCES),
)
TR159_MEMBERS = tuple((c.id, c.version) for c in _TR159_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR159_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR159_SET_ID, 1): ConventionSet(TR159_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR158_SET_ID, 1)].members if m not in (('PC-MINEFIELD-ON-ATTACK-HAND-BENCH', 1),)) + TR159_MEMBERS,
                                    description="v0.549 の開発用の部分的な集合: CS-KYUURA-PLAY-TR158@1 の 116 規約のうち、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 を、その箇所と新しい経路を持つ PC-ATTACK-HAND-BENCH-REACTIONS@1 に入れかえた 116 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.556（docs/play-convention-tr160-v0.556.md）: ［へんしん］のメタモンは、「きぜつ」したとき、写した「ふしちょう」を使える（TF1。2026-12-29 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD9）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR160@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.547 の PC-COPIED-POWERS-WIND-WORKS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR160_SET_ID = "CS-KYUURA-PLAY-TR160"
TR160_ADOPTION = "利用者の決定（2026-12-29。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD9 の案 A: 使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR160_REFERENCES = ('docs/play-convention-tr160-v0.556.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/post-knockout-powers-v0.12.md',
 'docs/play-convention-tr157-v0.547.md',
 'docs/play-convention-tr35-v0.284.md',
 'docs/super-transform-dark-pulse-v0.124.md')

COPIED_POWERS_REBIRTH_USABLE_ID = "PC-COPIED-POWERS-REBIRTH-USABLE"

_TR160_CONVENTIONS = (
    Convention(COPIED_POWERS_REBIRTH_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［へんしん］のメタモンが、「きぜつ」したときに使える特殊能力（「ふしちょう」）を持つカードの姿で「きぜつ」したとき、その特殊能力を使える。使えるかは、「きぜつ」するときの姿と状態で決める。使うと、このメタモンのカードをトラッシュから手札に加える。ほかの場面は、PC-COPIED-POWERS-WIND-WORKS@1 と同じ",
               content={'adoption': TR160_ADOPTION,
                        'applies_when': 'TF1 の停止コードで止める場面のうち、PC-COPIED-POWERS-WIND-WORKS@1 と同じ場面と、［へんしん］で写した「きぜつ」したときに使える特殊能力を、「きぜつ」するときに使える状態だったとき',
                        'earlier_sites': 'PC-COPIED-POWERS-WIND-WORKS@1 と同じ場面・同じ処理・同じ記録の項目（player・pokemon_id・target）',
                        'paths': ['copied_shapeshift', 'copied_super_transform_power', 'copied_scare', 'copied_miraculous_wind', 'copied_rebirth'],
                        'path_meanings': {'copied_rebirth': '［へんしん］で写した特殊能力が、「きぜつ」したときに使える「ふしちょう」'},
                        'identification': '停止コード UNRESOLVED_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'copied_rebirth': '「ふしちょう」を印刷したポケモンと同じ順番（サイド → 勝ち負け → 使うかの決定 → バトル場に出す）で、持ち主に聞く。もどすのは、メタモンのカード 1 枚だけ',
                                     'log': '規約を当てた記録（持ち主・メタモンのカード・経路 element）を、使うかの決定の直前に書く。対戦が終わるなど、決定を出さないときは書かない'},
                        'record': ['player', 'pokemon_id', 'target', 'card', 'element'],
                        'unchanged': ['［すごいへんしん］で写した「ふしちょう」（SV3。止める）', '持ち主の違う 2 匹が、「ふしちょう」を使えるまま同時に「きぜつ」する場面（P32。止める）', '「ねむり・マヒ・こんらん」で「きぜつ」する場面（変身が終わっているので、決定を出さない）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-POWERS-WIND-WORKS', 1),),
               scenes=('UNRESOLVED_TRANSFORM_COPIED_POWER',), references=TR160_REFERENCES),
)
TR160_MEMBERS = tuple((c.id, c.version) for c in _TR160_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR160_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR160_SET_ID, 1): ConventionSet(TR160_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR159_SET_ID, 1)].members if m not in (('PC-COPIED-POWERS-WIND-WORKS', 1),)) + TR160_MEMBERS,
                                    description="v0.556 の開発用の部分的な集合: CS-KYUURA-PLAY-TR159@1 の 116 規約のうち、PC-COPIED-POWERS-WIND-WORKS@1 を、その箇所と新しい経路を持つ PC-COPIED-POWERS-REBIRTH-USABLE@1 に入れかえた 116 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.557（docs/play-convention-tr161-v0.557.md）: ［すごいへんしん］のメタモンも、「きぜつ」したとき、写した「ふしちょう」を使える（SV3。2026-12-29 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD10）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR161@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.415 の PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR161_SET_ID = "CS-KYUURA-PLAY-TR161"
TR161_ADOPTION = "利用者の決定（2026-12-29。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD10 の案 A: 使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR161_REFERENCES = ('docs/play-convention-tr161-v0.557.md',
 'docs/play-stop-decision-sheet-v0.541.md',
 'docs/play-convention-tr160-v0.556.md',
 'docs/play-convention-tr110-v0.415.md',
 'docs/post-knockout-powers-v0.12.md',
 'docs/super-transform-dark-pulse-v0.124.md')

SUPER_COPIED_REBIRTH_USABLE_ID = "PC-SUPER-COPIED-REBIRTH-USABLE"

_TR161_CONVENTIONS = (
    Convention(SUPER_COPIED_REBIRTH_USABLE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］のメタモンが、「きぜつ」したときに使える特殊能力（「ふしちょう」）を持つカードの姿で「きぜつ」したとき、その特殊能力を使える。使えるかは、「きぜつ」するときの姿と状態で決める。使うと、このメタモンのカードをトラッシュから手札に加える。ほかの場面は、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 と同じ",
               content={'adoption': TR161_ADOPTION,
                        'applies_when': 'SV3 の停止コードで止める場面のうち、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 と同じ場面と、［すごいへんしん］で写した「きぜつ」したときに使える特殊能力を、「きぜつ」するときに使える状態だったとき',
                        'earlier_sites': 'PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 と同じ場面・同じ処理・同じ記録の項目（player・pokemon_id・target）',
                        'paths': ['copied_transform', 'copied_super_transform', 'copied_super_shapeshift', 'copied_super_rebirth'],
                        'path_meanings': {'copied_super_rebirth': '［すごいへんしん］で写した特殊能力が、「きぜつ」したときに使える「ふしちょう」'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'copied_super_rebirth': '「ふしちょう」を印刷したポケモンと同じ順番（サイド → 勝ち負け → 使うかの決定 → バトル場に出す）で、持ち主に聞く。もどすのは、メタモンのカード 1 枚だけ',
                                     'log': '規約を当てた記録（持ち主・メタモンのカード・経路 element）を、使うかの決定の直前に書く。対戦が終わるなど、決定を出さないときは書かない'},
                        'record': ['player', 'pokemon_id', 'target', 'card', 'element'],
                        'unchanged': ['持ち主の違う 2 匹が、「ふしちょう」を使えるまま同時に「きぜつ」する場面（P32。止める）', '「ねむり・マヒ・こんらん」で「きぜつ」する場面（変身が終わっているので、決定を出さない）', '回数に限りのあるほかの力を写す場面（SV3。止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-COPIED-CHANGING-POWERS-NOT-USABLE', 1),),
               scenes=('UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER',), references=TR161_REFERENCES),
)
TR161_MEMBERS = tuple((c.id, c.version) for c in _TR161_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR161_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR161_SET_ID, 1): ConventionSet(TR161_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR160_SET_ID, 1)].members if m not in (('PC-COPIED-CHANGING-POWERS-NOT-USABLE', 1),)) + TR161_MEMBERS,
                                    description="v0.557 の開発用の部分的な集合: CS-KYUURA-PLAY-TR160@1 の 116 規約のうち、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 を、その箇所と新しい経路を持つ PC-SUPER-COPIED-REBIRTH-USABLE@1 に入れかえた 116 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.564（docs/play-convention-tr162-v0.564.md）: 錯乱ジムなどを通して使ったエネルギー回収・超エネルギー回収でも、0 枚を選べる（ER9・SR2。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE3）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR162@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.195・v0.258 の PC-ENERGY-RETRIEVAL-ZERO@1 と PC-UP-TO-ZERO-CHOICE@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR162_SET_ID = "CS-KYUURA-PLAY-TR162"
TR162_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE3 の案 A: どの使い方でも、0 枚を選べる。使うためにトラッシュしたカードはもどさない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR162_REFERENCES = ('docs/play-convention-tr162-v0.564.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr4-v0.195.md',
 'docs/play-convention-tr11-v0.258.md',
 'docs/energy-retrieval-v0.23.md')

UP_TO_ZERO_CHOICE_ANY_USE_ID = "PC-UP-TO-ZERO-CHOICE-ANY-USE"

_TR162_CONVENTIONS = (
    Convention(UP_TO_ZERO_CHOICE_ANY_USE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "エネルギー回収・超エネルギー回収の基本エネルギーカードの選択で、選べるカードがあっても 0 枚を選べる。手札からふつうに使ったときも、錯乱ジム・［ちえくらべ］・ナツメのサイキックコントロールを通して使ったときも同じ。0 枚を選んだら、手札に加えずに使い終える（使うためにトラッシュしたカードはもどさない）。ほかの「最大 N」「好きなだけ」の場面は、PC-UP-TO-ZERO-CHOICE@1 と同じ",
               content={'adoption': TR162_ADOPTION,
                        'applies_when': 'PC-ENERGY-RETRIEVAL-ZERO@1・PC-UP-TO-ZERO-CHOICE@1 と同じ場面と、エネルギー回収・超エネルギー回収を、手札からの通常の使用のほかの経路で使い、回収の決定に 0 枚を答えたとき',
                        'earlier_sites': 'PC-ENERGY-RETRIEVAL-ZERO@1・PC-UP-TO-ZERO-CHOICE@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['retrieval_any_use'],
                        'path_meanings': {'retrieval_any_use': 'エネルギー回収・超エネルギー回収を、錯乱ジムのコインが「おもて」で持ち主が使う・「うら」で相手がかわりに使う・［ちえくらべ］を使うかを聞いたあとに使う・サイキックコントロールで相手のトラッシュから使う'},
                        'identification': '停止コード（ER9 と、GS1・HC5・HC7・RKB1・HZ1・NG1・PD2・RT1・SR2・UPZ1 の 11 個）。効果の登録の型・要素の共通の処理で、カード ID では分けない',
                        'on_apply': {'effect': '手札に加えずに使い終える。このカードは持ち主のトラッシュに置く', 'log': '0 の答えを受け付けたときに規約を当てた記録（決めたプレイヤー・選べたものの数）'},
                        'record': ['player', 'available'],
                        'unchanged': ['1 枚以上の答え', '使う前の確かめ（ER10・SR1・ポケモンタワー）', '特殊能力の 0 枚（PW3）・エナジーへんかん（H4）', '錯乱ジム・［ちえくらべ］・サイキックコントロールの処理と、その別の停止', '厳密側・既存の集合の停止']},
               conflicts=(('PC-ENERGY-RETRIEVAL-ZERO', 1), ('PC-UP-TO-ZERO-CHOICE', 1)),
               scenes=('UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE', 'UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE', 'UNRESOLVED_DISCARD_ANY_NUMBER_ZERO', 'UNRESOLVED_ATTACH_FROM_DISCARD_ZERO', 'UNRESOLVED_DISCARD_UP_TO_ZERO', 'UNRESOLVED_HEAL_UP_TO_ZERO', 'UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE', 'UNRESOLVED_POKEDEX_UP_TO_ZERO', 'UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE', 'UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE', 'UNRESOLVED_TRAINER_UP_TO_ZERO_CHOICE'), references=TR162_REFERENCES),
)
TR162_MEMBERS = tuple((c.id, c.version) for c in _TR162_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR162_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR162_SET_ID, 1): ConventionSet(TR162_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR161_SET_ID, 1)].members if m not in (('PC-ENERGY-RETRIEVAL-ZERO', 1), ('PC-UP-TO-ZERO-CHOICE', 1))) + TR162_MEMBERS,
                                    description="v0.564 の開発用の部分的な集合: CS-KYUURA-PLAY-TR161@1 の 116 規約のうち、PC-ENERGY-RETRIEVAL-ZERO@1 と PC-UP-TO-ZERO-CHOICE@1 を、その箇所と新しい経路を持つ PC-UP-TO-ZERO-CHOICE-ANY-USE@1 に入れかえた 115 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.565（docs/play-convention-tr163-v0.565.md）: ［でんせつのからだ］のポケモンに、お上品攻撃やマチスなど、残りのトレーナーも使える（LB1。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE1）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR163@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.260 の PC-LEGEND-BODY-TRAINER-TARGET@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR163_SET_ID = "CS-KYUURA-PLAY-TR163"
TR163_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE1 の案 A: 選べて使える。トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR163_REFERENCES = ('docs/play-convention-tr163-v0.565.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr13-v0.260.md',
 'docs/retreat-return-active-powers-v0.117.md',
 'docs/exp-all-legend-body-v0.250.md',
 'docs/legend-body-only-targets-v0.493.md')

LEGEND_BODY_TRAINER_TARGET_ALL_ID = "PC-LEGEND-BODY-TRAINER-TARGET-ALL"

_TR163_CONVENTIONS = (
    Convention(LEGEND_BODY_TRAINER_TARGET_ALL_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンに関わるトレーナーは、選べて使える。トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。コインは投げ、ほかのポケモンの分はふつうに処理する",
               content={'adoption': TR163_ADOPTION,
                        'applies_when': 'LB1 の停止コードで止める箇所のうち、PC-LEGEND-BODY-TRAINER-TARGET@1 と同じトレーナーと、効果の登録に下の経路の印があるトレーナー',
                        'earlier_sites': 'PC-LEGEND-BODY-TRAINER-TARGET@1 と同じトレーナー・同じ処理・同じ記録の項目',
                        'paths': ['attached', 'special_condition', 'active_to_bench', 'energy_paid', 'coin_first', 'several_chosen'],
                        'path_meanings': {'attached': 'ポケモンにつけて使う（お上品攻撃・ポケモンのどうぐ・エフェクトガード・ピントレンズなど）',
                                          'special_condition': '自分の対戦ポケモンを特殊状態にする（イマクニ？・おどれ！neo★イマクニ？）',
                                          'active_to_bench': '自分のバトル場のポケモンをベンチにもどし、手札のポケモンを出す（マチス）',
                                          'energy_paid': '選んだポケモンのエネルギーカードをはがしてすて、回復する（いいきずぐすり）',
                                          'coin_first': 'コインを投げてから、ポケモンを選ぶ（スーパーポケモン回収）',
                                          'several_chosen': '2 匹以上のポケモンか、そのカードを選べる（エネルギーサーキュレート・ポケモン育て屋夫婦）'},
                        'identification': '停止コード UNRESOLVED_LEGEND_BODY_TRAINER_TARGET と、効果の登録の型の印（legend_body_no_effect・legend_body_path）。カード ID では分けない',
                        'on_apply': {'effect': {'attached': 'つけずにトラッシュする',
                                                'special_condition': '特殊状態にならない',
                                                'active_to_bench': 'ベンチにもどさない。手札のポケモンも出さない',
                                                'energy_paid': 'エネルギーカードをはがさず、回復もしない',
                                                'coin_first': 'コインは投げる。手札にもどさない',
                                                'several_chosen': 'エネルギーカードを手札にもどさない・コインは投げるが、そのポケモンから進化するカードは選び出さない。ほかのポケモンの分は処理する'},
                                     'log': '効果を与えなかったときに規約を当てた記録（使ったプレイヤー・効果を受けないポケモンの場の番号・トレーナーのカード）と、効果を受けなかった記録',
                                     'card': 'トレーナーは使ったことになり、持ち主のトラッシュに置く'},
                        'record': ['player', 'pokemon_id', 'card'],
                        'unchanged': ['効果を受けないポケモンを対象にしないときの処理', '印のないトレーナーの LB1 の停止', '一部だけが止まるトレーナー（全員の回復・お互いの入れ替えなど）', 'まきちらせ!ベトベトガスとの組み合わせ（LB2）', '使うための条件の確かめ（ベンチに空きがない・エネルギーカードがないなど）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-LEGEND-BODY-TRAINER-TARGET', 1),),
               scenes=('UNRESOLVED_LEGEND_BODY_TRAINER_TARGET',), references=TR163_REFERENCES),
)
TR163_MEMBERS = tuple((c.id, c.version) for c in _TR163_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR163_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR163_SET_ID, 1): ConventionSet(TR163_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR162_SET_ID, 1)].members if m not in (('PC-LEGEND-BODY-TRAINER-TARGET', 1),)) + TR163_MEMBERS,
                                    description="v0.565 の開発用の部分的な集合: CS-KYUURA-PLAY-TR162@1 の 115 規約のうち、PC-LEGEND-BODY-TRAINER-TARGET@1 を、その箇所と新しい経路を持つ PC-LEGEND-BODY-TRAINER-TARGET-ALL@1 に入れかえた 115 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.566（docs/play-convention-tr164-v0.566.md）: おもてのカードがある山札を見てもどすとき、おもて・うらを変えない（FU5。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE2）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR164@1 だけに入れる
TR164_SET_ID = "CS-KYUURA-PLAY-TR164"
TR164_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE2 の案 A: おもてのカードはおもてのまま、うらのカードはうらのままもどす。並べ替えても、それぞれの向きは変えない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR164_REFERENCES = ('docs/play-convention-tr164-v0.566.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/flash-faceup-deck-v0.126.md',
 'docs/play-convention-tr92-v0.386.md',
 'docs/play-convention-tr43-v0.293.md',
 'docs/foresight-face-up-deck-v0.505.md')

FACE_UP_DECK_LOOK_KEEPS_FACING_ID = "PC-FACE-UP-DECK-LOOK-KEEPS-FACING"

_TR164_CONVENTIONS = (
    Convention(FACE_UP_DECK_LOOK_KEEPS_FACING_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「フラッシュ」でおもてにしたカードがある山札の上を見て、山札にもどす・並べ替えるとき、おもてのカードはおもてのまま、うらのカードはうらのままもどす。並べ替えても、それぞれのカードの向きは変えない",
               content={'adoption': TR164_ADOPTION,
                        'applies_when': 'FU5 の停止コードで止める場面（おもてのカードがある山札の上のカードを見て、順番を変えずにもどす・並べ替えてもどすとき）',
                        'identification': '停止コード UNRESOLVED_FACE_UP_DECK_LOOK_RETURN。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、見る・並べ替える。向きはカードごとに変えない。うらのカードが、おもてのカードのあいだや上に来ることがある。いちばん上がうらなら、下のおもてのカードは見えない。上のカードがなくなれば、また見える',
                                     'log': '規約を当てた記録（見るプレイヤー・山札の持ち主）を、見るログのすぐ前に書く（いちばん上を見て、トレーナーカードでないのでもどすワザは、もどしたログのすぐ前）',
                                     'observation': '相手が並べ替えたおもてのカードの位置は、持ち主の観測でも示さない（枚数といちばん上は、今までどおり全員に見える）'},
                        'record': ['player', 'target_owner'],
                        'unchanged': ['フラッシュの並べ替え・もう一度のフラッシュ', '下のおもてのカードを確かめる要求（FU2。止める）・サイドなどへ移す（FU6。止める）', '山札を切るとき（切る前にすべてうらにもどす）', 'おもてのカードがない山札', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_FACE_UP_DECK_LOOK_RETURN',), references=TR164_REFERENCES),
)
TR164_MEMBERS = tuple((c.id, c.version) for c in _TR164_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR164_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR164_SET_ID, 1): ConventionSet(TR164_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR163_SET_ID, 1)].members + TR164_MEMBERS,
                                    description="v0.566 の開発用の部分的な集合: CS-KYUURA-PLAY-TR163@1 の 115 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.567（docs/play-convention-tr165-v0.567.md）: 「たたきつけろ!挑戦状」で、おもてになっている山札のカードも選べる（FU6。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE8）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR165@1 だけに入れる
TR165_SET_ID = "CS-KYUURA-PLAY-TR165"
TR165_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE8 の案 A: 選んだカードは、うらにして置く。お互いが出し終わったら、おもてにする。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR165_REFERENCES = ('docs/play-convention-tr165-v0.567.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/flash-faceup-deck-v0.126.md',
 'docs/play-convention-tr164-v0.566.md',
 'docs/hidden-card-trainers-v0.63.md')

FACE_UP_DECK_CARD_BENCHED_FACE_DOWN_ID = "PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN"

_TR165_CONVENTIONS = (
    Convention(FACE_UP_DECK_CARD_BENCHED_FACE_DOWN_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「フラッシュ」でおもてにした山札のカードを、「たたきつけろ!挑戦状」で選び出したら、お互いが出し終わるまで、うらにして置く。どのカードを選んだかは、相手に見せない",
               content={'adoption': TR165_ADOPTION,
                        'applies_when': 'FU6 の停止コードで止める場面のうち、山札のおもてのカードを、うらにしてベンチに出すカードの置き場所へ移したとき',
                        'paths': ['face_down_bench'],
                        'path_meanings': {'face_down_bench': '説明が「(お互いが出し終わるまで、ポケモンはうらにしておく)」と書く、山札から選んだポケモン'},
                        'identification': '停止コード UNRESOLVED_FACE_UP_DECK_MOVE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': '止めずに、うらにして置く。カードが山札をはなれるので、残ったおもてのカードの枚数と、いちばん上のカードは、今までどおり全員に見える', 'log': '規約を当てた記録（選んだプレイヤー）を、コマンドの終わりに書く。カードは書かない'},
                        'record': ['player'],
                        'unchanged': ['サイド・山札の別の位置へ移す場面（FU6。止める）', 'おもてのカードを選ばないとき・お互いの分が同じ操作の中で終わるとき（今までどおり。記録なし）', 'そのあとの、ポケモンをおもてにして山札を切る処理', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_FACE_UP_DECK_MOVE',), references=TR165_REFERENCES),
)
TR165_MEMBERS = tuple((c.id, c.version) for c in _TR165_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR165_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR165_SET_ID, 1): ConventionSet(TR165_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR164_SET_ID, 1)].members + TR165_MEMBERS,
                                    description="v0.567 の開発用の部分的な集合: CS-KYUURA-PLAY-TR164@1 の 116 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.568（docs/play-convention-tr166-v0.568.md）: 自分の場のレインボーエネルギーを、控えのカードを選ぶワザや特殊能力でも「○」エネルギーカードとして数え、選べる（RB1。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE4）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR166@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.429 の PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR166_SET_ID = "CS-KYUURA-PLAY-TR166"
TR166_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE4 の案 A: 自分の場についているレインボーエネルギーは、「○」エネルギーカードとして数え、選べる。［いなびかり］は、手札のカードの種類を見るので、はたらかない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR166_REFERENCES = ('docs/play-convention-tr166-v0.568.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr120-v0.429.md',
 'docs/play-convention-tr66-v0.357.md',
 'docs/play-convention-tr54-v0.333.md',
 'docs/off-field-rainbow-v0.255.md')

RAINBOW_AS_TYPED_OWN_FIELD_ID = "PC-RAINBOW-AS-TYPED-OWN-FIELD"

_TR166_CONVENTIONS = (
    Convention(RAINBOW_AS_TYPED_OWN_FIELD_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ワザ・特殊能力の説明が、自分の場のポケモンについている「○」エネルギーカードを数える・選ぶとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカード 1 枚として数え、選べる。「手札から「○」エネルギーカードをつけたとき」にはたらく特殊能力は、レインボーエネルギーをつけてもはたらかない。ほかの場面は、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 と同じ",
               content={'adoption': TR166_ADOPTION,
                        'applies_when': 'RB1 の停止コードで止める箇所のうち、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 と同じ経路と、下の経路',
                        'earlier_sites': 'PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 と同じ箇所・同じ処理・同じ記録の項目（player・source・pokemon_id・energy_type）',
                        'paths': ['own_attached_cards', 'own_attached_units', 'opponent_attached_cards', 'own_bench_cards', 'power_field_cards', 'max_hp_cards', 'attach_from_hand'],
                        'path_meanings': {'own_bench_cards': 'ワザが、自分の控えポケモンについている「○」エネルギーカードも選ぶ（「ファイヤーバーン」「ファイヤーラッシュ」）',
                                          'power_field_cards': '特殊能力が、自分の場のポケモンについている「○」エネルギーカードを選んでつけかえる（［ファイヤーレイズ］［ようぶんきゅうしゅう］など）',
                                          'max_hp_cards': 'ついている「○」エネルギーカードの数で、最大HPが決まる（［ガスのからだ］）',
                                          'attach_from_hand': '手札から「○」エネルギーカードをつけたときにはたらく特殊能力（［いなびかり］。はたらかない）'},
                        'identification': '停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': {'own_bench_cards': '控えのレインボーエネルギーも選べる',
                                                'power_field_cards': '選べる。つけかえても、レインボーエネルギーの 10 ダメージは受けない',
                                                'max_hp_cards': '1 枚として数える',
                                                'attach_from_hand': 'はたらかない。レインボーエネルギーの 10 ダメージは受ける'},
                                     'log': 'ワザは前の規約と同じ。ほかは経路 element を加え、つけかえる直前・最大HPに数え始めたコマンドの終わり（ポケモン 1 匹に 1 回）・つけたときに書く'},
                        'record': ['player', 'source', 'pokemon_id', 'energy_type', 'element'],
                        'unchanged': ['相手のポケモンについている「○」エネルギーの数（カードと書かない）を数えるワザ（RB1。止める）',
                                      '［ほのおでかいふく］・［ファイナルビーム］・［ハイドロポンプ］など、ほかの特殊能力（RB1。止める）',
                                      '2 つの色のカードを 1 枚ずつ選ぶワザ・「悪」エネルギーカードを選ぶワザ',
                                      'トレーナー・スタジアム',
                                      '「基本エネルギーカード」として選ぶ場面（RB3）',
                                      'ミラクルエネルギー（MEC1）・［エネエネ］（BZ2）・色を変える効果',
                                      '厳密側・既存の集合の停止']},
               conflicts=(('PC-RAINBOW-AS-TYPED-OPPONENT-CARD', 1),),
               scenes=('UNRESOLVED_RAINBOW_ENERGY_TYPE',), references=TR166_REFERENCES),
)
TR166_MEMBERS = tuple((c.id, c.version) for c in _TR166_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR166_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR166_SET_ID, 1): ConventionSet(TR166_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR165_SET_ID, 1)].members if m not in (('PC-RAINBOW-AS-TYPED-OPPONENT-CARD', 1),)) + TR166_MEMBERS,
                                    description="v0.568 の開発用の部分的な集合: CS-KYUURA-PLAY-TR165@1 の 117 規約のうち、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 を、その箇所と新しい経路を持つ PC-RAINBOW-AS-TYPED-OWN-FIELD@1 に入れかえた 117 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.569（docs/play-convention-tr167-v0.569.md）: 失敗することがあるワザ「かまいたち」でも、クチバシティジムのコインを投げられる（VM1。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE7）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR167@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.443 の PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR167_SET_ID = "CS-KYUURA-PLAY-TR167"
TR167_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE7 の案 A: ジムのコインを先に、「かまいたち」のコインをあとに投げる。ワザが失敗したら、「+10」も自分への 10 ダメージもない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR167_REFERENCES = ('docs/play-convention-tr167-v0.569.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr131-v0.443.md',
 'docs/stadiums-v0.57.md')

VERMILION_GYM_COIN_BEFORE_ATTACK_TEXT_ID = "PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT"

_TR167_CONVENTIONS = (
    Convention(VERMILION_GYM_COIN_BEFORE_ATTACK_TEXT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "クチバシティジムのコインは、ベイビィポケモンのルールのコイン・ワザを失敗させる効果のコイン（p.309 の手順 4）・こんらんのコイン（手順 5）のあと、ワザの説明の処理の前に投げる。前のコインでワザが失敗したら、投げない。ワザの説明でワザが失敗したら、「+10」も自分への 10 ダメージもない",
               content={'adoption': TR167_ADOPTION,
                        'applies_when': 'VM1 の停止コードで止める場面のうち、PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 と同じ場面と、ワザの説明が失敗を決めるワザを使うとき（［はんこう］がないとき）',
                        'earlier_sites': 'PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['attack_text_failure'],
                        'path_meanings': {'attack_text_failure': 'ワザの説明が、コインの「うら」などでワザが失敗すると書くワザ（「かまいたち」）'},
                        'identification': '停止コード UNRESOLVED_VERMILION_GYM_ATTACK_ORDER の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'ベイビィポケモンのルールのコイン → 手順 4 のコイン → 手順 5 のコイン → クチバシティジムのコイン → ワザの説明の処理（「かまいたち」のコイン）の順。失敗したところで、残りの処理はない',
                                     'log': '規約を当てた記録（ワザを使ったプレイヤー・ワザ・使ったポケモンの場の番号・スタジアムのカード）を、最初のコインの前に書く'},
                        'record': ['player', 'source', 'pokemon_id', 'card'],
                        'unchanged': ['［はんこう］がはたらくポケモン（止める）', '［XXXXX］のコインとの順番（XP1。別の規約）', '失敗しうるコイン・説明がほかにない場面', 'ジムのコインを投げないとき', '厳密側・既存の集合の停止']},
               conflicts=(('PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS', 1),),
               scenes=('UNRESOLVED_VERMILION_GYM_ATTACK_ORDER',), references=TR167_REFERENCES),
)
TR167_MEMBERS = tuple((c.id, c.version) for c in _TR167_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR167_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR167_SET_ID, 1): ConventionSet(TR167_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR166_SET_ID, 1)].members if m not in (('PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS', 1),)) + TR167_MEMBERS,
                                    description="v0.569 の開発用の部分的な集合: CS-KYUURA-PLAY-TR166@1 の 117 規約のうち、PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 を、その箇所と新しい経路を持つ PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1 に入れかえた 117 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.570（docs/play-convention-tr168-v0.570.md）: 1 匹のポケモンに「ダメージを受けたとき」の効果が 2 つあるときも、持ち主が順番を選ぶ（C34・C35。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE5）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR168@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.368 の PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR168_SET_ID = "CS-KYUURA-PLAY-TR168"
TR168_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE5 の案 A: 持ち主が順番を選ぶ。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR168_REFERENCES = ('docs/play-convention-tr168-v0.570.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr77-v0.368.md',
 'docs/play-convention-tr36-v0.285.md',
 'docs/pokemon-tools-stadiums-v0.81.md')

DAMAGE_TRIGGERS_OWNER_ORDER_ONE_POKEMON_ID = "PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON"

_TR168_CONVENTIONS = (
    Convention(DAMAGE_TRIGGERS_OWNER_ORDER_ONE_POKEMON_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "1 つのワザのダメージ、または返すダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、処理する順番を選ぶ。1 匹のポケモンに違う効果が 2 つ以上あるときも同じ。先に処理した効果で、ポケモンが場をはなれたら、そのポケモンの残りの効果ははたらかない",
               content={'adoption': TR168_ADOPTION,
                        'applies_when': 'C34・C35 の停止コードで止める箇所で、PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 と同じときと、同じ持ち主の 2 つ以上の送る効果のうち、1 匹のポケモンに違う効果が 2 つ以上あるとき',
                        'earlier_sites': 'PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['returned_damage', 'same_pokemon_effects'],
                        'path_meanings': {'returned_damage': '前の番のワザの効果で返すダメージ（「どくをだす」など）の要素のあとの窓', 'same_pokemon_effects': '1 匹のポケモンに、違う効果が 2 つ以上ある（特殊能力と「はんげきのツメ」など）'},
                        'identification': '停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.285 と同じ項目。効果を持つポケモンの番号は、効果の数だけ並べる（1 匹に 2 つあれば 2 回）',
                                     'effect': 'ポケモンが 2 匹以上なら、v0.285 と同じ決定（deferred_order）で、持ち主がポケモンを選ぶ。選んだポケモンに違う効果が 2 つ以上残っていれば、持ち主が、次に処理する効果を 1 つ選ぶ（決定 deferred_effect）',
                                     'left': '先に処理した効果で、ポケモンが場をはなれたら（［はしりさる］）、そのポケモンの残りの効果ははたらかない（コインも投げない）'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['持ち主の違う効果が同じ窓にある場面（止める）', '1 匹のポケモンの同じ効果が、2 つのダメージで 2 回はたらく場面（止める）', '同じワザで、前の窓ですでに送る効果を処理したあとの窓の場面（止める）', 'ワザの実装が処理の途中で開く窓の場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED', 1),),
               scenes=('UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS',), references=TR168_REFERENCES),
)
TR168_MEMBERS = tuple((c.id, c.version) for c in _TR168_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR168_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR168_SET_ID, 1): ConventionSet(TR168_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR167_SET_ID, 1)].members if m not in (('PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED', 1),)) + TR168_MEMBERS,
                                    description="v0.570 の開発用の部分的な集合: CS-KYUURA-PLAY-TR167@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 を、その箇所と新しい経路を持つ PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 に入れかえた 117 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.571（docs/play-convention-tr169-v0.571.md）: 1 つのワザで 2 回ダメージを受けたら、「ダメージを受けたとき」の効果は受けるたびにはたらく（C35・S7。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE6）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR169@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.570 の PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR169_SET_ID = "CS-KYUURA-PLAY-TR169"
TR169_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE6 の案 A: 受けるたびに 1 回ずつはたらく。「カウンター」「こうらがえし」は、そのとき受けたダメージで決める。「はんげきのツメ」は、トラッシュしたら終わる。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR169_REFERENCES = ('docs/play-convention-tr169-v0.571.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/play-convention-tr168-v0.570.md',
 'docs/play-convention-tr77-v0.368.md',
 'docs/play-convention-tr65-v0.356.md',
 'docs/play-convention-tr38-v0.287.md')

DAMAGE_TRIGGERS_EACH_DAMAGE_ID = "PC-DAMAGE-TRIGGERS-EACH-DAMAGE"

_TR169_CONVENTIONS = (
    Convention(DAMAGE_TRIGGERS_EACH_DAMAGE_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "同じポケモンが 1 つのワザの 2 つのダメージを受け、「ダメージを受けたとき」の効果を持つとき、その効果は、受けるたびに 1 回ずつ、受けた順にはたらく。受けたダメージで決まる効果は、そのとき受けたダメージで決める。先の 1 回で効果がなくなったら（「はんげきのツメ」をトラッシュした）、残りははたらかない。ほかの場面は、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 と同じ",
               content={'adoption': TR169_ADOPTION,
                        'applies_when': 'C34・C35 の停止コードで止める箇所で、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 と同じときと、同じ持ち主の送る効果のうち、1 匹のポケモンの同じ効果が 2 つ以上あるとき',
                        'earlier_sites': 'PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 と同じ場面・同じ処理・同じ記録の項目',
                        'paths': ['returned_damage', 'same_pokemon_effects', 'each_damage'],
                        'path_meanings': {'each_damage': '1 匹のポケモンの同じ効果が、1 つのワザの別々のダメージで 2 回以上はたらく'},
                        'identification': '停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の、上の箇所と経路の確かめ。カード ID では分けない',
                        'on_apply': {'log': 'v0.570 と同じ項目。効果を持つポケモンの番号は、はたらく回数だけ並べる', 'effect': '同じ効果は、受けた順に 1 回ずつ処理する（順番の決定はない）。違う効果もあれば、v0.570 と同じ決定で、次に処理する効果を選ぶ'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['「かみなりのやじり」などの、2 つのダメージを別々に受ける規約（HR1。今までどおり）', '持ち主の違う効果が同じ窓にある場面（止める）', '同じワザで、前の窓ですでに送る効果を処理したあとの窓の場面（止める）', 'ワザの実装が処理の途中で開く窓の場面（止める）', '厳密側・既存の集合の停止']},
               conflicts=(('PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON', 1),),
               scenes=('UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS',), references=TR169_REFERENCES),
)
TR169_MEMBERS = tuple((c.id, c.version) for c in _TR169_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR169_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR169_SET_ID, 1): ConventionSet(TR169_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR168_SET_ID, 1)].members if m not in (('PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON', 1),)) + TR169_MEMBERS,
                                    description="v0.571 の開発用の部分的な集合: CS-KYUURA-PLAY-TR168@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 を、その箇所と新しい経路を持つ PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1 に入れかえた 117 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.572（docs/play-convention-tr170-v0.572.md）: 「まきちらせ!ベトベトガス」で力が消えたら、［すごいへんしん］はメタモンにもどる（SV4。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE10）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR170@1 だけに入れる
TR170_SET_ID = "CS-KYUURA-PLAY-TR170"
TR170_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE10 の案 A: メタモンにもどる。効果が終わっても、自動では変身しない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR170_REFERENCES = ('docs/play-convention-tr170-v0.572.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/super-transform-dark-pulse-v0.124.md',
 'docs/play-convention-tr72-v0.363.md')

GOOP_GAS_REVERTS_SUPER_TRANSFORM_ID = "PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM"

_TR170_CONVENTIONS = (
    Convention(GOOP_GAS_REVERTS_SUPER_TRANSFORM_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［すごいへんしん］で変身しているメタモンの力を「まきちらせ!ベトベトガス」が消したら、メタモンにもどる。ベトベトガスの効果が終わっても、自動では変身しない",
               content={'adoption': TR170_ADOPTION,
                        'applies_when': 'SV4 の停止コードで止める箇所のうち、「まきちらせ!ベトベトガス」が［すごいへんしん］の力を消したとき',
                        'paths': ['goop_gas'],
                        'path_meanings': {'goop_gas': '「まきちらせ!ベトベトガス」の効果が、変身しているポケモンの［すごいへんしん］の力を消した'},
                        'identification': '停止コード UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM と、種類が power_suppression のトレーナーの効果。カード ID では分けない',
                        'on_apply': {'effect': 'トレーナーの処理の終わりに、変身の記録を消し、メタモンにもどす。効果が終わったあとは、［すごいへんしん］を新しく使えば変身できる',
                                     'knockout': 'もどって残りの HP がなくなるときは、変身がもどるときの今の決め方（CR-SUPER-TRANSFORM-REVERT-KNOCKOUT と、その時点の続行規約）に従う',
                                     'log': 'もどる記録（super_transform_reverted。理由 power_suppressed）のすぐ前に 1 回'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['メタモン自身が［かがくへんかガス］・［いあつ］などを写して、姿と力の消える条件が循環する場面（止める）', 'ほかの効果（ふしぎなガス・スタンウェーブなど）で力が消える場面（止める）', '力が消えなかったポケモン（［でんせつのからだ］など、今の決め方）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM',), references=TR170_REFERENCES),
)
TR170_MEMBERS = tuple((c.id, c.version) for c in _TR170_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR170_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR170_SET_ID, 1): ConventionSet(TR170_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR169_SET_ID, 1)].members + TR170_MEMBERS,
                                    description="v0.572 の開発用の部分的な集合: CS-KYUURA-PLAY-TR169@1 の 117 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.573（docs/play-convention-tr171-v0.573.md）: 「オールクリア」は、ポケモンにかかっている効果だけを消す（ZC1。2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE9）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR171@1 だけに入れる
TR171_SET_ID = "CS-KYUURA-PLAY-TR171"
TR171_ADOPTION = "利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE9 の案 A: ポケモンにかかっている効果（［へんしょく］で変わった色をふくむ）は消える。プレイヤーや場の全体に続いている効果は残る。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR171_REFERENCES = ('docs/play-convention-tr171-v0.573.md',
 'docs/play-stop-decision-sheet-v0.562.md',
 'docs/marker-check-field-reset-v0.91.md',
 'docs/power-suppression-lasting-locks-v0.92.md')

ALL_CLEAR_POKEMON_EFFECTS_ONLY_ID = "PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY"

_TR171_CONVENTIONS = (
    Convention(ALL_CLEAR_POKEMON_EFFECTS_ONLY_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "ポリゴンの「オールクリア」の「おたがいの場にいるポケモン全員を…「その他の効果」から、すべて回復させる」は、ポケモンにかかっている効果（［へんしょく］で変わった色をふくむ）を消し、プレイヤーや場の全体に続いている効果（「まきちらせ!ベトベトガス」「見えない壁」「ふしぎなガス」「やみのはどう」など）は残す",
               content={'adoption': TR171_ADOPTION,
                        'applies_when': 'ZC1 の停止コードで止める箇所（［へんしょく］で色を変えたポケモンか、この番のあとも続く、プレイヤー・場の全体に与えた効果があるとき）',
                        'identification': '停止コード UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS と、色を変えた記録・続く効果の種類。カード ID では分けない',
                        'on_apply': {'effect': '色を変えた記録は、特殊状態・ワザによる持続する効果と同じ時に消す（「ワザをうけない」状態のポケモンからは消さない）。プレイヤー・場の全体に続く効果は変えない', 'log': '特殊能力の抑止の記録のすぐ前に 1 回。色を消したら、ポケモンごとに type_shift_removed'},
                        'record': ['player', 'source', 'pokemon_ids'],
                        'unchanged': ['場になにかの化石のカードがある場面（ZC3。止める）', 'ワザを使っているあいだに、そのワザを持たなくなる場面（ZC2）', 'トレーナーカードのトラッシュ・特殊状態の回復・マーカーの取りのぞき（今までどおり）', '厳密側・既存の集合の停止']},
               scenes=('UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS',), references=TR171_REFERENCES),
)
TR171_MEMBERS = tuple((c.id, c.version) for c in _TR171_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR171_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR171_SET_ID, 1): ConventionSet(TR171_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR170_SET_ID, 1)].members + TR171_MEMBERS,
                                    description="v0.573 の開発用の部分的な集合: CS-KYUURA-PLAY-TR170@1 の 118 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.577（docs/play-convention-tr172-v0.577.md）: ［エネエネ］のつける先のうらのカードがトラッシュしても、マルマインはきぜつする（v0.574 の 4 章。2026-12-30 の利用者の決定。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の［エネエネ］）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR172@1 だけに入れる
TR172_SET_ID = "CS-KYUURA-PLAY-TR172"
TR172_ADOPTION = "利用者の決定（2026-12-30。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の［エネエネ］、提案のとおり: うらのカードをトラッシュし、マルマインもきぜつして、エネルギーはどこにもつかない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR172_REFERENCES = ('docs/play-convention-tr172-v0.577.md',
 'docs/face-down-lost-target-v0.574.md',
 'docs/energy-control-power-suppression-v0.59.md',
 'docs/secret-plan-preflight-v0.67.md')

BUZZAP_LOST_TARGET_KNOCKED_OUT_ID = "PC-BUZZAP-LOST-TARGET-KNOCKED-OUT"

_TR172_CONVENTIONS = (
    Convention(BUZZAP_LOST_TARGET_KNOCKED_OUT_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "［エネエネ］でつける先に選んだ自分のうらのカード（マチスの秘策）が、「たねポケモン」でなくトラッシュしたら、マルマインも「きぜつ」し、エネルギーはどこにもつかない",
               content={'adoption': TR172_ADOPTION,
                        'paths': ['buzzap_target'],
                        'path_meanings': {'buzzap_target': '［エネエネ］でエネルギーをつける先に選んだ自分のうらのカードが、おもてにしたら「たねポケモン」でなく、トラッシュした'},
                        'applies_when': '［エネエネ］のつける先の決定の答えが、自分の、「たねポケモン」でないうらのカード（マチスの秘策）のとき',
                        'identification': '停止コード UNSUPPORTED_SECRET_PLAN_LOST_TARGET の経路 buzzap_target。カード ID では分けない',
                        'on_apply': {'effect': 'うらのカードと、ついているすべてのカードをトラッシュしてから、マルマインをきぜつさせる。マルマインのカードもトラッシュする。色は選ばない。つける先は選び直せない',
                                     'knockout': 'ふつうの［エネエネ］と同じ（相手がサイドを取る・勝ち負け・かわりを出す）',
                                     'log': '対象がいなくなった記録（secret_plan_target_lost）のすぐあと・きぜつのすぐ前に 1 回'},
                        'record': ['player', 'pokemon_id'],
                        'unchanged': ['つける先が「たねポケモン」のうらのカード（おもてにして、つける。今までどおり）', '相手の場のポケモンを選ぶ場面（BZ1）', 'ほかの効果でうらのカードがトラッシュした場面', '厳密側・既存の集合の停止']},
               scenes=('UNSUPPORTED_SECRET_PLAN_LOST_TARGET',), references=TR172_REFERENCES),
)
TR172_MEMBERS = tuple((c.id, c.version) for c in _TR172_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR172_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR172_SET_ID, 1): ConventionSet(TR172_SET_ID, 1, USAGE_DEVELOPMENT, SETS[(TR171_SET_ID, 1)].members + TR172_MEMBERS,
                                    description="v0.577 の開発用の部分的な集合: CS-KYUURA-PLAY-TR171@1 の 119 規約と、続行規約 1 件。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# v0.578（docs/play-convention-tr173-v0.578.md）: うらのカードごとトラッシュしたエネルギーでは、「超エネルギーリムーブ」の条件を満たさない（v0.574 の 4 章。2026-12-30 の利用者の決定。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の「超エネルギーリムーブ」）。
# プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。新しい開発用の部分的な集合 CS-KYUURA-PLAY-TR173@1 だけに入れる。1 つの場面に 2 つの規約は置けないので、v0.577 の PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 を、その箇所と新しい経路を持つこの規約に入れかえる
TR173_SET_ID = "CS-KYUURA-PLAY-TR173"
TR173_ADOPTION = "利用者の決定（2026-12-30。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の「超エネルギーリムーブ」、提案のとおり: うらのカードごとトラッシュするので「はがしてすてる」を満たさず、相手のエネルギーははがせない。明示的に選んだ新しいプレイ用の集合だけで有効）。プレイ用の取り決めで、公式の裁定・エラッタ・kyuura の研究上の解決ではない"
TR173_REFERENCES = ('docs/play-convention-tr173-v0.578.md',
 'docs/face-down-lost-target-v0.574.md',
 'docs/play-convention-tr172-v0.577.md')

BUZZAP_AND_REMOVAL_COST_LOST_TARGET_ID = "PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET"

_TR173_CONVENTIONS = (
    Convention(BUZZAP_AND_REMOVAL_COST_LOST_TARGET_ID, 1, LAYER_CONTINUATION, APPROVAL_USER_AGREED,
               "「超エネルギーリムーブ」で、「たねポケモン」でない自分のうらのカード（マチスの秘策）についているエネルギーカードを選んだら、うらのカードごとトラッシュするので「はがしてすてることによって」を満たさず、相手のエネルギーカードははがせない。［エネエネ］のつける先の場面は、PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 と同じ",
               content={'adoption': TR173_ADOPTION,
                        'earlier_sites': 'PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 と同じ場面・同じ処理・同じ記録の項目（経路 buzzap_target）',
                        'paths': ['buzzap_target', 'energy_removal_cost'],
                        'path_meanings': {'energy_removal_cost': '「超エネルギーリムーブ」の「はがしてすてることによって」に選んだエネルギーカードが、自分の、「たねポケモン」でないうらのカードについていて、いっしょにトラッシュした'},
                        'applies_when': 'PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 と同じときと、「超エネルギーリムーブ」の条件の決定の答えが、自分の、「たねポケモン」でないうらのカード（マチスの秘策）についているエネルギーカードのとき',
                        'identification': '停止コード UNSUPPORTED_SECRET_PLAN_LOST_TARGET の、上の経路の確かめ。カード ID では分けない',
                        'on_apply': {'effect': 'うらのカードと、ついているすべてのカードをトラッシュして、効果を終える。相手のポケモンは選ばない。使ったカードはトラッシュする', 'log': '対象がいなくなった記録（secret_plan_target_lost）のすぐあと・使ったカードをトラッシュする前に 1 回'},
                        'record': ['player', 'pokemon_id', 'card'],
                        'unchanged': ['「たねポケモン」のうらのカードについたエネルギーカード（おもてにして、はがす。今までどおり）', '相手のうらのカードを選ぶ段階（今までどおり）', 'ほかの効果でうらのカードがトラッシュした場面', '厳密側・既存の集合の停止']},
               conflicts=(('PC-BUZZAP-LOST-TARGET-KNOCKED-OUT', 1),),
               scenes=('UNSUPPORTED_SECRET_PLAN_LOST_TARGET',), references=TR173_REFERENCES),
)
TR173_MEMBERS = tuple((c.id, c.version) for c in _TR173_CONVENTIONS)

CONVENTIONS = MappingProxyType({**CONVENTIONS, **{(c.id, c.version): c for c in _TR173_CONVENTIONS}})
SETS = MappingProxyType({
    **SETS,
    (TR173_SET_ID, 1): ConventionSet(TR173_SET_ID, 1, USAGE_DEVELOPMENT, tuple(m for m in SETS[(TR172_SET_ID, 1)].members if m not in (('PC-BUZZAP-LOST-TARGET-KNOCKED-OUT', 1),)) + TR173_MEMBERS,
                                    description="v0.578 の開発用の部分的な集合: CS-KYUURA-PLAY-TR172@1 の 120 規約のうち、PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 を、その箇所と新しい経路を持つ PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1 に入れかえた 120 規約。続行規約の場面だけを続け、ほかの未決の場面では今の停止コードで止める（完成したプレイ用の集合ではない）"),
})

# この版のエンジンが処理を持つ続行規約（``Registry.implemented_continuations``）
IMPLEMENTED_CONTINUATIONS = frozenset(S2A_MEMBERS + PO_MEMBERS + TR3_MEMBERS + TR4_MEMBERS + TR6_MEMBERS + TR7_MEMBERS + TR8_MEMBERS + TR9_MEMBERS + TR10_MEMBERS + TR11_MEMBERS
                                      + TR12_MEMBERS + TR13_MEMBERS + TR14_MEMBERS + TR15_MEMBERS + TR16_MEMBERS + TR17_MEMBERS + TR18_MEMBERS + TR19_MEMBERS + TR20_MEMBERS + TR21_MEMBERS + TR22_MEMBERS + TR23_MEMBERS + TR24_MEMBERS + TR25_MEMBERS + TR26_MEMBERS + TR27_MEMBERS + TR28_MEMBERS + TR29_MEMBERS + TR30_MEMBERS + TR31_MEMBERS + TR32_MEMBERS + TR33_MEMBERS + TR34_MEMBERS + TR35_MEMBERS + TR36_MEMBERS + TR37_MEMBERS + TR38_MEMBERS + TR39_MEMBERS + TR40_MEMBERS + TR41_MEMBERS + TR42_MEMBERS + TR43_MEMBERS + TR44_MEMBERS + TR45_MEMBERS + TR46_MEMBERS + TR47_MEMBERS + TR48_MEMBERS + TR49_MEMBERS + TR50_MEMBERS + TR51_MEMBERS + TR52_MEMBERS + TR53_MEMBERS + TR54_MEMBERS + TR55_MEMBERS + TR56_MEMBERS + TR57_MEMBERS + TR58_MEMBERS + TR59_MEMBERS + TR60_MEMBERS + TR61_MEMBERS + TR62_MEMBERS + TR63_MEMBERS + TR64_MEMBERS + TR65_MEMBERS + TR66_MEMBERS + TR67_MEMBERS + TR68_MEMBERS + TR69_MEMBERS + TR70_MEMBERS + TR71_MEMBERS + TR72_MEMBERS + TR73_MEMBERS + TR74_MEMBERS + TR75_MEMBERS + TR76_MEMBERS + TR77_MEMBERS + TR78_MEMBERS + TR79_MEMBERS + TR80_MEMBERS + TR81_MEMBERS + TR82_MEMBERS + TR83_MEMBERS + TR84_MEMBERS + TR85_MEMBERS + TR86_MEMBERS + TR87_MEMBERS + TR88_MEMBERS + TR89_MEMBERS + TR90_MEMBERS + TR91_MEMBERS + TR92_MEMBERS + TR93_MEMBERS + TR94_MEMBERS + TR95_MEMBERS + TR96_MEMBERS + TR97_MEMBERS + TR98_MEMBERS + TR99_MEMBERS + TR100_MEMBERS + TR101_MEMBERS + TR102_MEMBERS + TR103_MEMBERS + TR104_MEMBERS + TR105_MEMBERS + TR106_MEMBERS + TR107_MEMBERS + TR108_MEMBERS + TR109_MEMBERS + TR110_MEMBERS + TR111_MEMBERS + TR112_MEMBERS + TR113_MEMBERS + TR114_MEMBERS + TR115_MEMBERS + TR116_MEMBERS + TR117_MEMBERS + TR118_MEMBERS + TR119_MEMBERS + TR120_MEMBERS + TR121_MEMBERS + TR122_MEMBERS + TR123_MEMBERS + TR124_MEMBERS + TR125_MEMBERS + TR126_MEMBERS + TR127_MEMBERS + TR128_MEMBERS + TR129_MEMBERS + TR130_MEMBERS + TR131_MEMBERS + TR132_MEMBERS + TR133_MEMBERS + TR134_MEMBERS + TR135_MEMBERS + TR136_MEMBERS + TR137_MEMBERS + TR138_MEMBERS + TR139_MEMBERS + TR140_MEMBERS + TR141_MEMBERS + TR142_MEMBERS + TR143_MEMBERS + TR144_MEMBERS + TR145_MEMBERS + TR146_MEMBERS + TR147_MEMBERS + TR148_MEMBERS + TR149_MEMBERS + TR150_MEMBERS + TR151_MEMBERS + TR152_MEMBERS + TR153_MEMBERS + TR154_MEMBERS + TR155_MEMBERS + TR156_MEMBERS + TR157_MEMBERS + TR158_MEMBERS + TR159_MEMBERS + TR160_MEMBERS + TR161_MEMBERS + TR162_MEMBERS + TR163_MEMBERS + TR164_MEMBERS + TR165_MEMBERS + TR166_MEMBERS + TR167_MEMBERS + TR168_MEMBERS + TR169_MEMBERS + TR170_MEMBERS + TR171_MEMBERS + TR172_MEMBERS + TR173_MEMBERS)
# 形式 34 までの書き出し（規約集合の項目がない）に書いてよい集合: 記録のない状態の意味（その版のエンジンの今の挙動）と同じ意味の集合だけ
IMPLICIT_IN_OLD_FORMATS = frozenset({(CURRENT_SET_ID, 1), (LEGACY_SET_ID, 1)})

# 同じ ID・版の内容を変えない約束（変えたら版を上げ、ここに新しい値を加える。古い値は書き換えない）。tests/test_conventions_v0_142.py が、計算した値と同じことを確かめる
PINNED_CONVENTION_DIGESTS: Mapping[tuple[str, int], str] = MappingProxyType({
    ("USER-BIRTHDAY-COIN-ONLY", 1): "sha256:b54ad58f9d604c45e7385a32323dc54ff5c3e002687ea62c18a4b60e953fbb7c",
    ("USER-SPOKEN-CONDITION-IGNORED", 1): "sha256:88778bc6f7c4b9635cb80efeacda36293923e80122490bf1af67c49a76dcf97c",
    ("USER-QUIZ-HEIGHT-OFFICIAL-ZUKAN", 1): "sha256:8e217be7ac7d45e6ee5fbc036e02ba70fbef14bb19c35edebc7dd85efbdf4073",
    ("USER-SWAP-OWNERSHIP-RECEIVER", 1): "sha256:158dc036912409eb6825d11840e02dffdd3c8d6f2bb369c888b501e7ec1aaea3",
    ("USER-BILINGUAL-NAME-JAPANESE", 1): "sha256:4a2019d0466a30bcebab4b3f4b2f444bdaf560d3fd073f08a473ba76092e599e",
    ("USER-MIND-GAMES-OPTIONAL-BEFORE-COST", 1): "sha256:a81654749122531ab0952d14468dcacba62e7b32ced88fd33fc6ac41ef841fcb",
    ("USER-MOUNTAIN-CRUSH-MILL-UP-TO-DECK", 1): "sha256:c2de0518d7fcc05924cac85874404f1ae35f462613e449085caa0b838474c14b",
    ("USER-DESTRUCTIVE-FIRE-DECLARE-ORDER-UP-TO", 1): "sha256:c7b5a46b43024a3c4d4deeec0c82dbe0353379af9471ae51896824627044e611",
    ("USER-SUDDEN-DEATH-OWNERSHIP-RESET", 1): "sha256:7b3b66feb0a5147e1a6d64d9ec5092cc1c81ff820c1d0e5e9310e62990cc97ab",
    ("USER-PRIZE-ORDER-ALWAYS-CHOSEN", 1): "sha256:1b175a1760073605da85e31de2bf2310449b862db9bc257a93ffdd8776415785",
    ("USER-PRIZE-ORDER-PER-PLAYER", 1): "sha256:4a1eed17ff7d90234ce68bb92b8b862cc0e5d32478849553453a3e26104bac60",
    ("CB-IMPLEMENTATION-ASSUMPTIONS", 1): "sha256:347aadfadcc21580ceb1fbf047d66a5d10f92be930499370ae6d3f6534991a6a",
    # v0.143: S2a の続行規約（利用者の採用。2026-11-04）
    ("PC-SETUP-MULLIGAN-COUNT", 1): "sha256:8f6191a3dab82e4da776f07e7bb0a7b4dde299118330e363f4ffe6dbeb8e8867",
    ("PC-SETUP-PLAY-AS-POKEMON", 1): "sha256:38265187c44184466d8b476092a0df05aa9967fd6f98ebf67aafc67d5535e20c",
    ("PC-CHECK-SIDE-ORDER", 1): "sha256:c8f78ccaf484c12430fdc48e57bbb1f05a0c8d49207c364e0507380054292ba4",
    ("PC-COIN-COUNT-SHORT", 1): "sha256:6a0554ff17e94934eb5f81aff1533ef5b600b4e59f69a9ca2abd24d3055492c5",
    ("PC-CHECK-KO-POINT", 1): "sha256:7a91e7fe7f72e35828edb97e2c5661f6d6186b8607584c86631164c69fa8d2ad",
    # v0.145: PO の続行規約（利用者の採用。2026-11-05）
    ("PC-POISON-AMOUNT-ORDER", 1): "sha256:daf99cffee744cb70043c21f67702ebe6bef5fde1911e3e82ffeb19d3535e5aa",
    ("PC-POISON-MIST-TARGETS", 1): "sha256:e5e48dd17d5af226ae38f3004a21ae3bf9fd2639b1454f00a1a09f30d6d021d5",
    ("PC-POISON-MIST-SOURCE-LEFT", 1): "sha256:dbf6b8e8bae49b5c884446e367abd9a861d71f701ec420cc8feedfaf8b4609e6",
    # v0.186: 突風・ポケモンいれかえ・きずぐすりの続行規約（利用者の採用。2026-11-15）
    ("PC-GUST-WITHOUT-OPPONENT-BENCH", 1): "sha256:1e6d415ed92b89f1f02cb913e88096bd69a1f8b84b9d3e26ea4bacd3ae4dab57",
    ("PC-SWITCH-WITHOUT-BENCH", 1): "sha256:734c11c8869565c280b3c2384dd10a07b888060aeee7a7cd2ade84a520ebb48f",
    ("PC-POTION-WITHOUT-DAMAGE", 1): "sha256:ed5f64a10954cd3561061e0fe7c8adc084283553024c876cf58f75008d9ffebe",
    # v0.195: エネルギー回収の 0 枚の答えの続行規約（利用者の採用。2026-11-21）
    ("PC-ENERGY-RETRIEVAL-ZERO", 1): "sha256:42427e752631572b425d391783f362c0b88982328fd9231b57da0c1455fdba01",
    # v0.196: エナジーへんかんの 0 枚の答えの続行規約（利用者の採用。2026-11-21）
    ("PC-ENERGY-CONVERSION-ZERO", 1): "sha256:6a35ebb8f6aa772e051d0ade7a8fd6d771537d2f1205365b4c039a19dea44594",
    # v0.197: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約（利用者の採用。2026-11-22）
    ("PC-T19B-NULLIFIED-STATUS-COIN", 1): "sha256:e4082ecb8e189e1a4b67fbf66fc9c2d6b580de050b2696c711d6ba7ea81bd3b8",
    # v0.198: ラッキースタジアムの別の個体の同じ番の使用の続行規約（利用者の指示。2026-11-23）
    ("PC-LUCKY-STADIUM-REPLACEMENT", 1): "sha256:5b5d1b4f7dfa52299cb1502957d9d47262c7e47e684e09147a0d9c886cc4a017",
    # v0.256: 山札の上から決まった枚数をトラッシュする効果で山札が足りないときの続行規約（利用者の決定。2026-12-16）
    ("PC-DISCARD-DECK-SHORT", 1): "sha256:580d6928195c309527a6096f5908e8886bc22bb910a9bd0d6b3ee55c88bfe3e9",
    # v0.257: 決まった数に選べるものが足りないときの続行規約（利用者の採用。2026-12-16）
    ("PC-STATED-CARDS-SHORT", 1): "sha256:d869cef5cdd482a5a8a604d4eb1d14d18bb7acb484cf60916abad99e732829a8",
    # v0.258: 「最大 N」「好きなだけ」で 0 を選べる続行規約（利用者の採用。2026-12-16）
    ("PC-UP-TO-ZERO-CHOICE", 1): "sha256:669e8802560fa4203096bf17f0720388452936a4fa5f8e788ac39cff1bcc7659",
    # v0.259: 特殊能力で選ぶカードが 0 枚になるときの続行規約（利用者の採用。2026-12-16）
    ("PC-POWER-ZERO-CARDS", 1): "sha256:4198fa5023e90275d623ed1b6c3a1491b1928735a7ee5a7da9e498bf6f54b173",
    # v0.260: ［でんせつのからだ］のポケモンを対象にするトレーナーの続行規約（利用者の採用。2026-12-16）
    ("PC-LEGEND-BODY-TRAINER-TARGET", 1): "sha256:9f5f2da62b814986d0fc7a6fdf3df7b5b8d24142d4aa7295156103329e428e64",
    ("PC-LEAVE-KNOCKOUT-ORDER", 1): "sha256:aea17f60aba2f89205081bf5cc00a595afa818a537048e429de958f885edf6d9",
    ("PC-EXTRA-ENERGY-COLORLESS", 1): "sha256:17277cf19c966d8d931fee0754c341bee6de42fd8c15da4898a23a5ef1807b26",
    ("PC-CONFUSION-DAMAGE-AS-ATTACK", 1): "sha256:a044917da6c0f34ff04bc62bc642bdd17a3dcff3054fec9e9b1bd7a21cf4a9e5",
    ("PC-HYPER-TEXTURE-UNMARKED", 1): "sha256:58df67d5c16b7188528a131b2e53301db725132dd813a84f51c350fb48e8f8d8",
    ("PC-OPPONENT-POKEMON-COUNTERS-ACTIVE", 1): "sha256:b66007a1683a13b6e844ff5a1d5b56ace0fb344342a1544f0a84ddc413303158",
    ("PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED", 1): "sha256:a846ec318e49bcf9901f73f3fa45d45d5b21915d0d43cc8a7f6d1e416638cd2e",
    ("PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED", 1): "sha256:0544b4a8c395868a4d0cf7845a42e171b45792746afe5d7b0f1f808aa891da3e",
    ("PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED", 1): "sha256:250693bc2557a623c7a56a7044de92ff52233b65552aadd89c0a9d4722ef34a7",
    ("PC-PREVENTED-COIN-DAMAGE-FLIPPED", 1): "sha256:562d6c8c2d70d6eefd39967f30cef9fa4f5538daa998019aef53ca68719af350",
    ("PC-EVADED-EFFECT-COIN-FLIPPED", 1): "sha256:017410425181f2ea61062807746fea13e82e54a5cc66f125472db4085f9d16fa",
    ("PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED", 1): "sha256:f228fe01e855d9c456e091dcda2024b88aee21fda85fd8ba5edd9d444a7bbfa2",
    ("PC-SELF-EXCLUDING-POWER-ONE-WORKS", 1): "sha256:e1655bf5789a162e7ff5946c74f2f83d0402ac26c24982b323f1f06dc93a75bd",
    ("PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER", 1): "sha256:9660a3c535a01f2106b54f1f496a3eb809b5468ab4600fa80de75da0ead27acd",
    ("PC-EFFECT-AFTER-NO-DAMAGE-APPLIES", 1): "sha256:1ccbcdb5c5a699b81d68b6d30c374e1130b8cfd2a28ca75523e243a053b01859",
    ("PC-TRANSFORM-ENERGY-ANY-COLOR", 1): "sha256:918c7a54dbde28442b68aad3afeb577d70f6882949baf7b4654d43e2498be68a",
    ("PC-ENERGY-DRAIN-NO-ENERGY-COIN", 1): "sha256:f196fea23746e8a3ce88dc0a772d09ec50d383924938f2e6d17a9b0c367140f7",
    ("PC-DISCARDED-ENERGY-BONUS-APPLIES", 1): "sha256:b86cac4c8cbad67050cc672699076f4889252963df859e3affd447f3feb593e2",
    ("PC-MIRROR-MOVE-REFLECT-ONCE", 1): "sha256:c136c49e151d95d5a84ff8e0748e588979cf33a081e38f3dd6f66e19a784ca62",
    ("PC-MIRROR-MOVE-ATTACK-ONLY", 1): "sha256:7d2cfae95d39b95995ca034b0f10176b869157ead85677ee3635018500691507",
    ("PC-DARK-PULSE-VOIDED-COIN-FLIPPED", 1): "sha256:62e439dacd9992835d726a5e3e7033f99e3db5c34bb088beb51f5793f717d370",
    ("PC-COPIED-SELF-ATTACK-LOCK-HELD", 1): "sha256:c967eff5b1dfd2a1bff340531cd32cabcac53f7485d84f2aa088f213b11604d9",  # v0.282: 写したワザの「次の自分の番、使えない」を写したポケモンが持つ
    ("PC-TRANSPARENCY-COIN-BOARD-ORDER", 1): "sha256:b2cff1b753f4c80eec4202051d3f2f85861271c8786acd43e6bb7ba2c04cb743",  # v0.283: 2 匹以上の「とうめい」のコインを並びの順に投げる
    ("PC-POST-KNOCKOUT-POWERS-OWNER-ORDER", 1): "sha256:f99fd9e6113842cf7ec17bdb9bba4ee8e4c4458b36c77b30c32ac06edaf5b33c",  # v0.284: きぜつしたときの特殊能力の順番を持ち主が選ぶ
    ("PC-DAMAGE-TRIGGERS-OWNER-ORDER", 1): "sha256:2c4f3c37661e21062786d98ec9181f69ad1c9faee8d8cdc7ac77e1c357522b4b",  # v0.285: 「ダメージを受けたとき」の効果の順番を持ち主が選ぶ
    ("PC-SHIFT-COLOR-KEEPS", 1): "sha256:3bce51cad72f94cc23140602c00e40260d2edbeee8fbea50172f10f8a2bf2619",  # v0.286: ［へんしょく］で変えた色が続く
    ("PC-CHOSEN-ACTIVE-EXTRA-DAMAGE", 1): "sha256:bfcc8648717371bb8dc7504c8db47d2610526e1bd0a0e5614578d03046d6619e",  # v0.287: 「いしなだれ」で相手の対戦ポケモンも選べる
    ("PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN", 1): "sha256:4d738d1d84f45f9cec7016b4d2a3371c3f7ff70e3a6954148cc1d54b9a0fc8b9",  # v0.289: 手順 4 で失敗したら、こんらんのコインは投げない
    ("PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT", 1): "sha256:931802f5094529661cd63b467fa17011679262ba6a1d40dfaa9b40ef07a84a71",  # v0.290: はがすのはワザの効果（HC1）
    ("PC-NINJA-TRICK-BEFORE-ATTACK-COINS", 1): "sha256:72fd7c0ff639dc413e823353400dca7536fb6750dd74e492868ce631ac34ec7d",  # v0.291: 変わり身の術の入れ替えが先（NT1）
    ("PC-NINJA-TRICK-RETURNS-WITH-POKEMON", 1): "sha256:1f0078582016746a221a4d87d26cfc74199a964b0f2e7d96097d24941701fc1b",  # v0.292: 変わり身の術もいっしょにもどす（NT2）
    ("PC-FACE-UP-DECK-TAKE-SHOWN", 1): "sha256:1e9470f6839068fe092fb9e9190eefda916523616d5499858d336ae467ecc4e6",  # v0.293: 見えないまま手札へ移すおもてのカードを公開する（FU3）
    ("PC-FOCUS-BAND-COIN-AT-HP-ZERO", 1): "sha256:de916da175318b8073e3ef1db84e571988b74d85b3a699a72b0726ca57b7230d",  # v0.294: きあいのハチマキのコインを残りHPがなくなった時点で投げる（FB1）
    ("PC-TIME-TRAVEL-COIN-AT-HP-ZERO", 1): "sha256:66805742fa7517ee6499342354c2c711ecbd8e47404432e914a73afd9b6d7ebe",  # v0.295: ［ときわたり］のコインを残りHPがなくなった時点で投げる（TW1）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT", 1): "sha256:99fed8daacdd7627f7c029c44dbf9c411163ba3412da757198be36e76bb072f2",  # v0.323: 写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつは、相手のきぜつと同時に判定する。きぜつのあとの交代で出して変身したポケモンのきぜつは、出したすぐあとに判定する（TK1）
    ("PC-FIELD-SUPPRESSION-NEW-POKEMON", 1): "sha256:090c9ea0089dc04adc3a349b1b8e5d6340a818f357c174a49f09af378c8fc07f",  # v0.324: 「やみのはどう」・「モクモク」の効果の間に場に出た・進化したポケモンの特殊能力も止まる（DW1）
    ("PC-SCRAM-AT-REMAINING-HP", 1): "sha256:2016e8f262c63198941a00c2b7089c4401035a53fa1adbde87cbc2eeeb071cfd",  # v0.326: 相手のワザの途中で残りHPが「10」になったら、［ずらかる］はその時点ではたらく（SC1）
    ("PC-NULLIFIED-DAMAGE-COIN-FLIPPED", 1): "sha256:7ed3cdcb85a8901d0825720ff576ef9b2b9c87838647c25d59423bafbd2a0433",  # v0.328: ダメージを受けないポケモンを選んだときも、そのダメージを決めるコインは説明どおり投げる（v0.4b）
    ("PC-ATTACK-CHECKS-ONE-COIN-EACH", 1): "sha256:e428926280ce22ed642d9f647d84a260d7cf62511788745292222d0dacd34495",  # v0.329: ワザを使うときにコインを投げる効果を 2 つ以上受けていたら、効果ごとに 1 枚ずつ、受けた順に投げる（AC13）
    ("PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", 1): "sha256:afbfeef7b45a0156f33669286b8829cfe09fd5aa943ebae5804d01330a66fe31",  # v0.330: ［へんしん］のメタモンのエネルギーは、必要なエネルギーに無色がまじるワザの「多いエネルギー」でも、どの色としても数える（TE1）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", 1): "sha256:68a5710c68ffce1295017f98af4d57026c4fafaa10062f95a022c21e5ca24d9f",  # v0.331: オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・ワザを使うときのコインの効果も、1 度だけ与える（OM1）
    ("PC-KO-SURVIVAL-AT-HP-ZERO", 1): "sha256:12d9488a8d3e636b023a1d13e332cca12f106d895369904caa32140fad99e40b",  # v0.332: 「きぜつ」しない効果（こらえる・こうてつか）は、残りHPがなくなった時点で残りHPを「10」にする（KS1）
    ("PC-RAINBOW-AS-TYPED-OWN-CARD", 1): "sha256:0cb02365764d603c09acd6459e83908324ba75be2dbc90f38088edaaad608a0f",  # v0.333: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーカードとして数える・選べる（RB1）
    ("PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", 1): "sha256:eb9698da81f2c5418e884879cb4985f717654625d879ba5887b68f216bdd6b70",  # v0.334: ［とうめい］で受けないと決まったあとの、「おもて」と「うら」で別の特殊状態にするコインも、説明どおり投げる（T19b）
    ("PC-ARRANGE-DECK-TOP-SHORT", 1): "sha256:fdb9fc60058371fa79f510a7e40113332b640592d78f4e943a36a3042c4931f0",  # v0.335: 「みらいよち」で山札が 3 枚より少なければ、あるだけ見て並べかえる（LT1）
    ("PC-LEAVE-LOCKED-COIN-FLIPPED", 1): "sha256:a6f7649cf2f73e68774953fdd1f80ff93136ee197f980a152631b286f04d238a",  # v0.336: バトル場をはなれられないポケモンをもどす・入れ替えるかを決めるワザのコインは、説明どおり投げる。はなれない（AL2）
    ("PC-FOCUS-BAND-BEFORE-EXP-ALL", 1): "sha256:5628abf80df5d83892d366ba4388909741e748cc8e7ff287c40f9fb8d91b3e16",  # v0.337: きあいのハチマキのコインを先に投げ、「うら」で「きぜつ」するときだけ学習装置を使える（G40・G16）
    ("PC-COUNTER-SHIFT-OWN-SIDE-ONLY", 1): "sha256:e3a20e027ae84ee9e03f932fcbfa7ece3302e8fe9944e889d04c1bc1803ffa3f",  # v0.338: 「ダメージシフト」で相手が効果を受けないとき、自分の側のダメージカウンターはとりのぞき、相手にはのせない（CX1）
    ("PC-CHECK-DOUBLE-KNOCKOUT-AT-END", 1): "sha256:788964e4f3c26bb4d939c2915ca78f7b50c911ef34f389493933676dfd01a05d",  # v0.351: ポケモンチェックで、悪エネルギーのダメージもふくめて両方のプレイヤーのポケモンがきぜつするとき、どくまで終えてから、同時のきぜつとして判定する（ポケモンチェックの両方のきぜつ）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", 1): "sha256:5fe74f3c460b16a2b324b435b70b4ce12abbca96d346eb55eb18ca587789439f",  # v0.352: トレーナー・特殊能力の処理のあとや、ポケモンチェックで、変身の姿が変わって HP がのっているダメージ以下になったポケモンを、すぐあと（ポケモンチェックでは変身のもとと同時）に「きぜつ」させる（TK1）
    ("PC-PURSUIT-AFTER-SWITCH", 1): "sha256:d3791c956082a99f5247ff38f1170bc75f171ea167d82c290385ab64f218adfc",  # v0.353: 「おいうち」を受けたポケモンが「にげる」とき、入れ替えのあと、ベンチで受けるダメージにする（RR1）
    ("PC-SCRAM-NOT-ON-POWER-RETURN", 1): "sha256:6a8366972a2af73d5fdc802f6db4617d45a4b5c56f554f6eef04a351654bd8e5",  # v0.354: 残りHPが「10」のまま力がもどった［ずらかる］は、はたらかない（SC2）
    ("PC-MIRACLE-ENERGY-KEPT-UNDER-WIND", 1): "sha256:44e08c18824ce32318f13fc07126d4d2a2152148c9b03dcea7617dc8682d9a0f",  # v0.355: ［きせきのかぜ］がはたらいているあいだは、ミラクルエネルギーのトラッシュする効果も消え、場に残る（MEW1）
    ("PC-MARKED-DEFENDER-DAMAGES-SEPARATE", 1): "sha256:24947c09f75f1a3f408b26752e6b714d8b95aedd91f23d007acc37973e0f6e48",  # v0.356: 「かみなりショック」で、ひらいしんマーカーのある相手の対戦ポケモンは、10 ダメージと 20 ダメージを、別々のダメージとして受ける（HR1）
    ("PC-RAINBOW-AS-TYPED-OWN-ENERGY", 1): "sha256:0f836c0493e596e92a929de87c0bbb930ba921ab43c4634010755c63adaff0d5",  # v0.357: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーの数にも入れる（RB1）
    ("PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES", 1): "sha256:e49dc5961a132f025b8a0b8bc4e041c6a5375ad0bd5b61b70cdc33ba21ad9e2c",  # v0.358: ［とうめい］で受けないと決まったあとの、2 つの特殊状態や、ダメージの決まった「どく」を決めるコインも、説明どおり投げる（T19b）
    ("PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE", 1): "sha256:e7e1416d55917d13316bf7b6dbec3b2bb8c3f5136aefe00d6239cd21279bfb04",  # v0.359: ［だつりょくえき］は、ダメージを与えたポケモンの残りHPがなくなっていても、説明どおりコインを投げ、「おもて」ならエネルギーカードをトラッシュする（DR8）
    ("PC-COPIED-RETURN-WITHOUT-CARD-FAILS", 1): "sha256:43845c8633a797443515ff1023803ea66a8c15935836b2598a4c776ddae94d02",  # v0.360: 相手のワザを自分のワザとして使い、「はがして手札にもどす」エネルギーカードがついていなければ、ワザは失敗する（HC9）
    ("PC-ATTACK-DECK-TOP-SHORT", 1): "sha256:9c8369a628ceac57cabec96a220a2daee2881000c409d73b12be34d4e117f19f",  # v0.361: 「みずかき」で山札が 3 枚より少ないプレイヤーは、あるだけ見る（LT1）
    ("PC-TRANSPARENCY-COIN-RECEIVING-ORDER", 1): "sha256:ea5f90059361a2e36ca71ad3d75b9b81d56bca6c2ed12cb1cef58e94f1ae312f",  # v0.362: ［とうめい］のポケモンが、ワザの効果で［とうめい］のポケモンと入れ替わるとき、［とうめい］のコインは、ワザの処理で受ける順に投げる（T27）
    ("PC-GOOP-GAS-IN-PLAY-AT-USE", 1): "sha256:07fc5e7033728e4df02a942a194fe884deffeea6754f64d80c744473eef5b7d8",  # v0.363: まきちらせ!ベトベトガスは、使った時に場にいたポケモンの特殊能力だけを止める。あとから進化した・場に出たポケモンの特殊能力は止まらない（GG1）
    ("PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED", 1): "sha256:4364fe45ed946bd4c5e49aa76e80a38ad8a8a83437dbfa01cc33bf448e6dba9d",  # v0.364: ピジョンの「オウムがえし」は、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、そのワザを出せる（MM2）
    ("PC-COPIED-SHAPESHIFT-NOT-USABLE", 1): "sha256:81fd0cb3ea25318622f7f86c09551bef831a04345b34db9a81cb89b5fd01829f",  # v0.365: ［へんしん］のメタモンは、タケシのキュウコンの姿になっても、写した［ばける］を使えない（TF1）
    ("PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH", 1): "sha256:0fb3f60592c1240a3f79cc65a3e5fd61c3950af8cca84a8476e73a54b418dcf8",  # v0.366: ［おとしあな］のダメージは、入れ替えのあとにベンチで受けるので、控えのタケシのサイドンの［ベンチガード］を使える（SH1）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN", 1): "sha256:74dfffc946eb6d207d8ae2aeb621f8b7b6a8c3f7268941cde6b414c254b71d7b",  # v0.367: オニスズメの「オウムがえし」で、受けた「いやなおと」の「+20」の効果も、1 度だけ与える（OM1）
    ("PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED", 1): "sha256:b9ea804e59f9197218118524a43ab608c79ee7a088fdde3be3278469dc4ee75b",  # v0.368: 返すダメージの窓でも、「ダメージを受けたとき」の効果の順番を持ち主が選ぶ（C34・C35）
    ("PC-EVADED-EFFECT-COIN-FLIPPED-CARDS", 1): "sha256:f491dc73ff2894510a2d9cd9b338ec9f57e4ce8da5f96c3b6b6f0cf7abc43aec",  # v0.372: ［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュなどを決めるコインも、説明どおり投げる（T19b）
    ("PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS", 1): "sha256:417723a0109f5ed4304524a617694f7ff9b69f147a26b4001408932fd88363ad",  # v0.373: ダメージを受けないポケモンへの、［XXXXX］のコインと、「ほのおのかぜ」のコインも、説明どおり投げる（v0.4b）
    ("PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED", 1): "sha256:dc3e8fd3540f12b01d317a9dc96916ab466c9515bf43f051956c4b206d3387bf",  # v0.374: ［KEEP］でなくなる、エネルギーカードのトラッシュだけを決めるコインも、説明どおり投げる（KP2）
    ("PC-DISCARD-PROTECTED-COIN-FLIPPED", 1): "sha256:23f61f4ea93da193996e228ad6434eff6e37ee5b83ed1558ab2769cb2bebdb8f",  # v0.375: ［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるコインも、説明どおり投げる（AP1）
    ("PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT", 1): "sha256:0622cdaef443df2fd52cabfcd80146c6dfa50adf19475b3a06ba14b356e526d6",  # v0.376: 「ゆびをふる」で、ベンチに空きがないときの「いっしょにあそぼ」を写すと、写せて、ワザは失敗する（HC9）
    ("PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT", 1): "sha256:009afa950d3f542cd02c63297105ddd68d367ef412c3f2f75078440d85ca2163",  # v0.377: 「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなればきぜつする（AL1）
    ("PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS", 1): "sha256:d26e087bc8645fa34bea7fe1e868cc8cf9ed283261c05eb471c41fa584a00ff5",  # v0.378: ワザを使うときのコインを、［XXXXX］のコインより先に投げ、ワザが失敗したら［XXXXX］のコインは投げない（XP1）
    ("PC-SKETCH-FAILS-ON-FIRST-TURN", 1): "sha256:c7548a8f6510640108869367b817340ff82fd354b1be83c97ff3124280b65381",  # v0.379: 先攻の最初の番の「スケッチ」は、使うことはできるが失敗する（SK1）
    ("PC-FIELD-SUPPRESSION-SPARES-PROTECTED", 1): "sha256:a18c5f30b027981370059f281bcaa320c7d728954484ff7e01d06471529272fa",  # v0.380: 「やみのはどう」を受けない相手のポケモンの特殊能力は、止まらない（DW2）
    ("PC-COPIED-NEXT-TURN-EFFECTS-HELD", 1): "sha256:2cb8e2161924294afaed614e25664517656d474462548e55da70c00d41e99a7c",  # v0.381: 写したワザの「次の自分の番の、別のワザのダメージを変える」効果は、写したポケモンが持つ（HC9）
    ("PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT", 1): "sha256:174d8e051d50a6fcba0e18c7c2b8054a8dcd77b9fa7f77d36f8356967abd461a",  # v0.382: はんげきのツメのダメージカウンターによるきぜつを、ワザによるきぜつと同時のきぜつとして処理する（C18）
    ("PC-GUTS-AT-HP-ZERO", 1): "sha256:1fb9632cfe94e8a2046ef2fa77dc899c64f5c95723f22c3e4d9ff1b8bea60a16",  # v0.383: ［こんじょう］を、残りHPがなくなった時点で使い、「おもて」なら同じワザの残りの効果を受ける（G37）
    ("PC-MIRROR-MOVE-USES-PROCESSED-ATTACK", 1): "sha256:5f305fc1925e79bc54dc81adff9310f2417b0cd13c88d172f4651e111646b9dd",  # v0.384: 「オウムがえし」は、ほかのワザを使うワザを受けたとき、実際に処理したワザを出す（MM1）
    ("PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT", 1): "sha256:f7200e9189c71d6107707a301172db4cf6933cda85954312f341aaf6ddb17a77",  # v0.385: 「スケッチ」で写した「オウムがえし」を、ドーブルのワザとして説明どおり使う（HC9）
    ("PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK", 1): "sha256:22104cf3e8fe71f51bb6b81d5fa3383bb94cd371223889e5dced457465e31209",  # v0.386: おもてのカードがある山札の上に置くカードは、うらにする（FU4）
    ("PC-COPIED-TRANSFORM-NOT-USABLE", 1): "sha256:2a04c40c650843a188598930b5a2f09438067dedf7ea499755074d3bb7f7505f",  # v0.387: ［すごいへんしん］のメタモンは、［へんしん］のメタモンの姿になっても、写した［へんしん］を使えない（SV3）
    ("PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT", 1): "sha256:8d4e7ec53168d0be1b5d9defc4e4d867a488f57e54eaa280a0925c0de0d0c5c6",  # v0.390: ［とうめい］で受けないと決まったあとの、相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げる（T19b）
    ("PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS", 1): "sha256:dc2577169127e25a66bc62084bb47159bde1391a5903c20efaafdd93f3dea8d6",  # v0.391: ピクシーの「ゆびをふる」は、相手のどのワザも必要な条件がたりなければ使えない（HC9）
    ("PC-NEW-POISON-REPLACES", 1): "sha256:7cb339f2d9e2c5efe47860edcbf6e4c505db811b4bba7321be1e9b588e48c2b9",  # v0.392: 「どく」のポケモンが、ダメージの違う「どく」を受けたら、新しく受けた「どく」に置きかわる（TP3）
    ("PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", 1): "sha256:7e14cf0ee0131a0ff405914bec4b8b59a19e88cac8b5036388c2765f6b08cfa7",  # v0.393: ［へんしん］のメタモンは、「炎」「雷」などのエネルギーカードをトラッシュするワザで、どの色のカードでも選べる（TE1）
    ("PC-SCRAM-TOGETHER", 1): "sha256:14a00da7a2f6efa012f52f8e4d42063393e6c543db912976924ca1b6c131c209",  # v0.394: 1 つのワザで 2 匹の［ずらかる］が同時にはたらくなら、2 匹とも山札にもどしてから、まとめて 1 回切る（SC1）
    ("PC-COPIED-TRANSFORM-POWERS-NOT-USABLE", 1): "sha256:c278cea72c4ef3f56940b4d0e6156086eec261333e5df9c5151f64badb61d9be",  # v0.395: ［すごいへんしん］のメタモンは、もう 1 匹の［すごいへんしん］のメタモンも選べる。力は 1 つだけ持つ（SV3）
    ("PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION", 1): "sha256:f8511c929df752a62393daf675f6cb732511c3bd95d500cc9fd4a02b2771ff5f",  # v0.396: ［すごいへんしん］で選んだポケモンがあとで進化したら、メタモンも進化したあとの姿になる（SV2）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT", 1): "sha256:96c9fd250ca1a85c8ad579cc107b48ec1d410efdfe5430fda5d5d6b380d1e8da",  # v0.402: 「にげる」で変身の姿が変わって HP がのっているダメージ以下になったポケモンを、「にげる」のすぐあとに「きぜつ」させる（TK1）
    ("PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM", 1): "sha256:5417509e39543427105b80958ad58f05d9ef587e8b81e165993417dc5b286198",  # v0.403: ［へんしん］のメタモンは、相手の対戦ポケモンが［すごいへんしん］のメタモンでも同じ姿になる。写した［すごいへんしん］は使えない（TF1）
    ("PC-TRANSFORM-COPIES-BASIC-ENTRY", 1): "sha256:7bf73f1f2892d95285d56c5bd758175a2a2c07da0e7adc5fca7a37ec4d020e72",  # v0.404: ［へんしん］のメタモンは、「たねポケモン」としてあつかう進化カードの姿になり、種類も「たねポケモン」としてあつかう（TF3）
    ("PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED", 1): "sha256:c853eb92aa82d3259e750ceffa33cc84db43246020908b02c856678413e72b29",  # v0.405: ワザの効果を受けない相手に「ペイント」を使うとき、コインは説明どおり投げ、結果は使わない（HC3）
    ("PC-TRANSFORM-ENERGY-ANY-COLOR-COINS", 1): "sha256:1e83b7955c90d2d9dea528387e3ff0a2a7c3695994f962ef47b270bba8791d49",  # v0.406: ［へんしん］のメタモンは、「○」エネルギーの数ぶんコインを投げるワザでも、どの色のエネルギーも数える（TE1）
    ("PC-STADIUM-REPLACED-KNOCKOUT", 1): "sha256:80cf0178b1292b33008ae4d9e2d1a9d09678f9660ff2af8b6407cd0f0758ab43",  # v0.407: スタジアムが入れかわって最大HP がのっているダメージ以下に下がったポケモンを、スタジアムを出したすぐあとに「きぜつ」させる（MH1）
    ("PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD", 1): "sha256:37105516ada320e1a68f27d09e315406be1577f8c18c9903abd6773435d34a7c",  # v0.408: 相手の「ドライアップ」は、［へんしん］のメタモンについているどの色のエネルギーカードも「水」としてトラッシュさせる（TE1）
    ("PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD", 1): "sha256:313dbdee495e062c3da8b390504410cd4eefca637480a9becfb09f7a2123e9fa",  # v0.413: 「場に出てから、1回しか使えない」ワザを写せる。写したポケモンも、場に出てから 1 回だけ使える（VA1）
    ("PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR", 1): "sha256:ac49d366d88bf02d3516b9c93c1c131035c098eac936b111a7695da0421b93f8",  # v0.414: ［すごいへんしん］のメタモンのエネルギーカードは、数える・トラッシュするときも、どの色としてもあつかう（SV5）
    ("PC-COPIED-CHANGING-POWERS-NOT-USABLE", 1): "sha256:4eb044939577789d8873c44515c1edc1e094db9871f30e7fd2d41b410251aae2",  # v0.415: ［すごいへんしん］で、タケシのキュウコンを選べる。写した［ばける］は使えない（SV3）
    ("PC-TRANSFORMS-COPY-BASIC-ENTRY", 1): "sha256:184c239f8d1c3a2d560b6b2fb568846c0b585a62260f42fed16bce2bed114686",  # v0.416: ［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら、「たねポケモン」だけとしてあつかう（TF3）
    ("PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT", 1): "sha256:da06e4f71532b062c7f33ad405c98c00971d2e7f45a20425f7f06b91e29abed1",  # v0.418: バトル場をはなれて「きょだいか」の効果が消え、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる（MH1）
    ("PC-SCRAM-NOT-WHILE-LEAVE-LOCKED", 1): "sha256:9b505223ed9115430ae5b04fe1a9abf2f522bd7131fcf082b8ef4576f4026547",  # v0.419: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］は、はたらかない（AL3）
    ("PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED", 1): "sha256:2ea6d5b9c0b65fc1ff9e66ecaa384d84b508e7d79909e1e0f033a611a4310744",  # v0.420: 変身しているメタモンの「デンキとばし」は、どの色の基本エネルギーカードも「雷」として、控えにつけかえられる（TE1・SV5）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK", 1): "sha256:167dc68ab1ce09f7ac5530b76e5878b646297c4b749166c75bfbabf2d5776b91",  # v0.421: オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果も、1 度だけ与える（OM1）
    ("PC-COUNTER-SWAP-NOT-DONE", 1): "sha256:48fcd4be070f2070c2c1a36f2fc8360ad03c75c281a4fdf045216766a5f4b81c",  # v0.422: 「チェンジダメージ」で相手が効果を受けないときは、取り替えず、どちらのダメージカウンターも変えない（CX1）
    ("PC-FEINT-ATTACK-NO-EFFECTS", 1): "sha256:86b5a6b04aaf69033b856580f0eb2d6cc0a1bdda8f2dfb4adeff87990214ca44",  # v0.423: ブラッキーの「だましうち」は、だれの効果も計算せず、書いてあるとおり 30 ダメージを与える（FA1）
    ("PC-BABY-RULE-COIN-FIRST", 1): "sha256:b314150c03b555a34144a5edb9ce49d2d56251d4c0da641f943285d8154d1bbe",  # v0.427: ベイビィポケモンのルールのコインを先に投げ、「うら」なら、こんらんなどのコインは投げない（BQ1）
    ("PC-COPIED-POWERS-SCARE-WORKS", 1): "sha256:2e545f4a1e1156d116bfde61f8f630d1a8f58643992e2536ed218ff28df02cd7",  # v0.428: ［へんしん］のメタモンは、わるいオーダイルの姿にもなる。写した［いあつ］も、書いてあるとおりはたらく（TF1）
    ("PC-RAINBOW-AS-TYPED-OPPONENT-CARD", 1): "sha256:faad2e53e046176466593e111c0e9c469248ba36908bf3d27be548f5186b5b7e",  # v0.429: 相手のポケモンについているレインボーエネルギーも、ワザの説明の「○」エネルギーカードとして数え、選べる（RB1）
    ("PC-TRAINER-DAMAGE-REDUCED", 1): "sha256:8ff5d052e2fdeece348d7d9b964a929bd533fe3aef1d47f526152c9bb1f7ac34",  # v0.430: 「バトル場は穴だらけ!」のダメージにも、受けるダメージを減らす効果を当てはめる（TD1）
    ("PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT", 1): "sha256:7c396c5b56b564ec6458db4d9ed4d8b4996bc2bcc4ac1dc8669ff45710e14e82",  # v0.431: ワザの途中で決定を待つときも、［ショックボム］などで両方がきぜつするなら、同時のきぜつとして処理する（C18）
    ("PC-LOCK-ON-PROTECTED-TARGET", 1): "sha256:fd039814a70b62a517bc969c9a8fd0df490c156e71bea3efd210592d28af0efa",  # v0.432: ワザの効果を受けない相手に「ロックオン」を使っても、自分への効果ははたらく（LO1）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK", 1): "sha256:b0820983af2632d91a05a91552968b1acc1ea550128764682c902c960527fde7",  # v0.433: オニスズメの「オウムがえし」で、受けた「くいつく」の効果も、1 度だけ与える（OM1）
    ("PC-REACTION-SWITCH-MAX-HP-KNOCKOUT", 1): "sha256:314e3eb35c7ebaf19d30a73dac4cb8f90b49c466e18c7317e1d2d92e9c4a7812",  # v0.434: ［いなびかり］・［つるでひっぱる］で控えにもどって最大HP が下がったポケモンを、同じ時点の反応がすべて終わってから「きぜつ」させる（MH1）
    ("PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED", 1): "sha256:3f8e3d27434f6f97033f2e6bf5c69601e7b113b1b6edb454081379d507bf9fa3",  # v0.438: ワザの効果を受けない相手に「しんけいどく」を使うとき、コインは説明どおり投げ、結果は使わない（HC3）
    ("PC-FLASH-SEARCH-DECK-SHORT", 1): "sha256:258306e22751a5e8f38cec15d00e2a4a22277b79e0ca222b635bc6e7d2a47438",  # v0.439: 山札が 3 枚より少ないときの「フラッシュサーチ」は、あるだけ見て、1 枚を手札に加える（LT1）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-GROWL", 1): "sha256:80889967ae8989d1c4808f1c213252e4132a7d52f8766c9987de66737636b771",  # v0.440: オニスズメの「オウムがえし」で、受けた「なきごえ」の「-10」の効果も、1 度だけ与える（OM1）
    ("PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD", 1): "sha256:eeb796516aabeaf3cbe512cbc25f84f6f7320873c23d6a29d240ecaa6138faa9",  # v0.441: 「きあいいっぱつ」を写せる。次の自分の番に写す「どつく」が、2 倍になるか、使えなくなる（HC9）
    ("PC-VANISH-OTHER-ATTACHED-DISCARDED", 1): "sha256:eda01288c45727bb9b476a5f76596571921d5a9d2b8126f8de398f9a10f9c25d",  # v0.442: 「ぱっときえる」を使ったポケモンについているトレーナーカードは、トラッシュする（VH1）
    ("PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS", 1): "sha256:3c832d630d5e8d1c9471029982ca26211e5311cb86086b19f477c5315635a993",  # v0.443: クチバシティジムのコインは、ワザを失敗させるコインのあとに投げる。ワザが失敗したら投げない（VM1）
    ("PC-MIRROR-MOVE-REFLECT-HEAL", 1): "sha256:496b88aacf5a9a0161ad06a7de51f6122f44ba0f46c4e0507f4e55c874ef7563",  # v0.444: オニスズメの「オウムがえし」で、受けた回復も、同じ数だけ相手に与える（UQ-COPIED-ATTACK）
    ("PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK", 1): "sha256:17378520c72baf20190e0183bb744b8d213d09a3034349bcede44c4e8fc0517d",  # v0.445: オニスズメの「オウムがえし」で、受けた「選んだワザを使えない」効果を、相手のワザを新しく 1 つ選んで与える（OM1）
    ("PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED", 1): "sha256:6df9449a8088991b071dcb20be7ddd57190620f4db7fafba7fa96ca5002118fe",  # v0.451: ワザの効果を受けない相手に「げんかくおんぱ」を使うとき、コインは 2 枚とも投げ、結果は使わない（HC3）
    ("PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK", 1): "sha256:068e419e982db96aadfcc678fe0b4a3c6a7e75dce6e69e93808cf48721d38ceb",  # v0.452: ベイビィポケモンに「いかく」を使うとき、ベイビィポケモンは「たねポケモン」に入らない（NB1）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END", 1): "sha256:6f1db1b6a3a909026691fd9c5610756cf1f84c8f77a4b71ca9902dddeb037235",  # v0.453: ワザで HP がのっているダメージ以下になった変身のポケモンは、ワザの終わりにもとの姿にもどっても、もどる前の姿の HP で「きぜつ」させる（TK1）
    ("PC-COPIED-ATTACK-REPEATS-COPYING", 1): "sha256:42e56764dd82817007a14c31a5586f34536439349c5efdbcd75605bd392a43c8",  # v0.454: 「ちょうのうりょく」で相手の「ちょうのうりょく」を選んだら、もう一度コインを 3 枚投げる（HC9）
    ("PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT", 1): "sha256:f977fdf9d12219c28e06bedd73cc023edcf476bf42fa914c2cb819f13a9ce96b",  # v0.461: 効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げ、結果は使わない（HC3）
    ("PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT", 1): "sha256:3d947184b66d78775ba21f6ee6902e5b08c9b7359a2475d16899961f6f290b5e",  # v0.462: こんらんのコインで「にげる」が失敗しても、「ふうせんのみ」をトラッシュする（BB1）
    ("PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE", 1): "sha256:aacc5289d0c0d2b9790d32952008780ebb01ea779a8699d58b694e7ac10b2cd4",  # v0.466: ［カブトアーマー］を、「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる（KA1・RB4・EX1・DE1）
    ("PC-ALL-ATTACK-COINS-BEFORE-DAMAGE", 1): "sha256:851f0cf3dfe441b2e740c2c1d25acdc53dfc5d6f9955175bf26311b7f9c90e54",  # v0.467: ［とうめい］のポケモンがいるときも、1 匹に 1 枚ずつのワザのコインを、先にすべて投げる（TS1）
    ("PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS", 1): "sha256:58c0cbf9e6c4fd3f3f01702b1e3cb0988dcd7844b7b91497cd9558c111d01c11",  # v0.468: 相手の「サイコクラッシュ」などは、［へんしん］のメタモンについているどの色のエネルギーカードも、その色として数える（TE1・SV5）
    ("PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS", 1): "sha256:cd4735e5084db7a102107f5068bf0da4b3933326e7e03f349ce43355b4382992",  # v0.471: アンノーンの［DARK df］などが 2 匹以上ではたらきうるとき、1 つだけはたらく（DF1）
    ("PC-HP-POWER-WEAKENED-KNOCKOUT", 1): "sha256:81763585168b03c0af45bd83ec980cd119774c17d34f3aef2d4e1a5bc989d680",  # v0.472: ［ガスのからだ］の最大 HP が下がってダメージ以下になったポケモンは、カードを使い終わったすぐあとにきぜつする（MH1）
    ("PC-MINEFIELD-ON-ATTACK-HAND-BENCH", 1): "sha256:d31a080230b8c287af33ca03e649de60717d9abb58ef1b4aa4f144bbf693f660",  # v0.473: ワザで手札からベンチに出したポケモンにも、「ロケット団の爆発ジム」のコインを投げる（HB1）
    ("PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED", 1): "sha256:86f011532f8ff1ce7c5c9d2976eeecdf99c3df6b5c653c570038ec3bb062939e",  # v0.477: ダメージも効果も受けない相手への、「からではさむ」などのコインを、説明どおり投げる（HC3）
    ("PC-FOCUS-BANDS-IN-BOARD-ORDER", 1): "sha256:dd104cda5be410cfce41cb66ee50a1671c66b741391553cbf313b3f5a39ff894",  # v0.478: きあいのハチマキをつけた 2 匹以上が残りHPをなくしたとき、バトル場 → ベンチの順に 1 匹ずつコインを投げる（G40・G16）
    ("PC-COPIED-ATTACK-CHOOSES-COPYING", 1): "sha256:d95cdabfe274910afd4f990d7ee04ae83194118ad098569bb7cb2b84b009e85b",  # v0.479: 「サイコデュープ」などで「ゆびをふる」を選んだら、自分のワザとして使い、相手のワザを 1 つ選ぶ（HC9）
    ("PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS", 1): "sha256:edf072901d5bed040e764e32eebff4b4336b1e356ab6857ba22e86a27eca32b5",  # v0.483: 「まきちらせ!ベトベトガス」を使った時、バトル場で［でんせつのからだ］がはたらいているポケモンの特殊能力は止まらない（LB2）
    ("PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE", 1): "sha256:1f88c4be7b9c9fa2d37393e1b8af4e43577dc7070ea4b2ff482a3747b4f35db5",  # v0.516: ワザの効果で変わる「受けるダメージ」を、特殊能力のダメージにも当てはめる（DB1・IF1・GN1・TD1）
    ("PC-CHECK-BERRY-AFTER-REACHING-HP", 1): "sha256:14a837648b2a0f3cccb2217364f52df2864e93628288c2a2dc9852f897d5ad21",  # v0.536: ポケモンチェックの途中で HP に届いたポケモンを、「どく」まで終えてから 1 回だけ判定する（BY1）
    ("PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL", 1): "sha256:2834f61ebbec83c331283c78dcd5b75cf49772254b8039c0fe92178734ac7cb2",  # v0.542: きのみやくろこげマーカーがあるポケモンチェックでも、両方のきぜつを、すべて終えてから同時に判定する（ポケモンチェックの両方のきぜつ）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED", 1): "sha256:3944a975337f87568bd30f73f8b0b2494ca7788212f1aaa6275e10a3453f9324",  # v0.543: 相手がバトル場に出したポケモンで姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる（TK1）
    ("PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED", 1): "sha256:538c987d498bdde0a014dad4514877d96f7602aac42bac8c992dec411d720a2c",  # v0.544: 「ねむり・マヒ」から回復して姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる（TK1）
    ("PC-SCRAM-DURING-POKEMON-CHECK", 1): "sha256:f49a95272316858ee22d2a923f6260064eb74d6774fc8d77566491b890e7fcbd",  # v0.545: ポケモンチェックの途中で残りHPが「10」になったら、その時点で［ずらかる］をはたらかせる（SC1）
    ("PC-POISON-MIST-POWER-LOST", 1): "sha256:97ac2c985632d8422f8c8f5f4b28284553123f1a1a518b579e7ef86ea248d85d",  # v0.546: ［ポイズンミスト］を使ったポケモンの力が消えたら、その効果も終わる（PO3）
    ("PC-COPIED-POWERS-WIND-WORKS", 1): "sha256:9f9193130ab1b3088ee31430ffb7cf3f0e975b841a05ce90c2c88a906eb6d4a2",  # v0.547: ［へんしん］のメタモンは、やさしいカイリューの姿にもなり、写した［きせきのかぜ］も書いてあるとおりはたらく（TF1）
    ("PC-FACE-DOWN-DARKNESS-REVEALED", 1): "sha256:a08d14e6f8bf0e2c94815e43012c16037709b4ac0b03630c49fd884f9e4000b4",  # v0.548: うらのカードについた悪エネルギーは、ポケモンチェックでおもてにしてから処理する（FD1）
    ("PC-ATTACK-HAND-BENCH-REACTIONS", 1): "sha256:d893522fe074c7802a0d5261228db23a10b8af12987bfe4c312767211d12697d",  # v0.549: 「ぶきみなとおぼえ」で手札から出させられたアンノーンの、場に出した時の特殊能力を、持ち主が使える（HB1）
    ("PC-COPIED-POWERS-REBIRTH-USABLE", 1): "sha256:800575c94719f69a2b68faaab57b2dd7a8afdd74f3692323cf0b0069d40a4f8b",  # v0.556: ［へんしん］のメタモンは、「きぜつ」したとき、写した「ふしちょう」を使える（TF1）
    ("PC-SUPER-COPIED-REBIRTH-USABLE", 1): "sha256:1ad0683cc1777d3601fdaf50cd7127a49017313a42d98293f2aa8625d0d4a238",  # v0.557: ［すごいへんしん］のメタモンも、「きぜつ」したとき、写した「ふしちょう」を使える（SV3）
    ("PC-UP-TO-ZERO-CHOICE-ANY-USE", 1): "sha256:04aba5d0f56a5a3463f608671930e7894598ed0e44eb618b3508b93f185ebbb0",  # v0.564: 錯乱ジムなどを通して使ったエネルギー回収・超エネルギー回収でも、0 枚を選べる（ER9・SR2）
    ("PC-LEGEND-BODY-TRAINER-TARGET-ALL", 1): "sha256:456d7474a4469543ef1781ffa4fb7f73735f900e3f402e79d6955253905260e9",  # v0.565: ［でんせつのからだ］のポケモンに、お上品攻撃やマチスなど、残りのトレーナーも使える（LB1）
    ("PC-FACE-UP-DECK-LOOK-KEEPS-FACING", 1): "sha256:dfe57a7c876f42954381983548bd4490a9ecf55cd2d35b4040684ca74e5e7bae",  # v0.566: おもてのカードがある山札を見てもどすとき、おもて・うらを変えない（FU5）
    ("PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN", 1): "sha256:d4dfd8ea621af6a49fc447f7bc311f080efc34d80da53163c22e66561c369228",  # v0.567: 「たたきつけろ!挑戦状」で、おもてになっている山札のカードも選べる（FU6）
    ("PC-RAINBOW-AS-TYPED-OWN-FIELD", 1): "sha256:d6653a4bf2b8b67e5d2ac043ff5b4f9349ea48a3b1a5ec8c9a12a634ea5661ef",  # v0.568: 自分の場のレインボーエネルギーを、控えのカードを選ぶワザや特殊能力でも「○」エネルギーカードとして数え、選べる（RB1）
    ("PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT", 1): "sha256:4f906efa68131cbffbe730734be0ebb24b246eb6174bd61aaae3bf0cb5243f55",  # v0.569: 失敗することがあるワザ「かまいたち」でも、クチバシティジムのコインを投げられる（VM1）
    ("PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON", 1): "sha256:535e437086d8f5a052e4ed882c90e657473f3bec281d076debebda8f0c1b72ac",  # v0.570: 1 匹のポケモンに「ダメージを受けたとき」の効果が 2 つあるときも、持ち主が順番を選ぶ（C34・C35）
    ("PC-DAMAGE-TRIGGERS-EACH-DAMAGE", 1): "sha256:99df26e66e3c764bb8400b4a036dfa6aff73f81674a209d499fa9b843995927c",  # v0.571: 1 つのワザで 2 回ダメージを受けたら、「ダメージを受けたとき」の効果は受けるたびにはたらく（C35・S7）
    ("PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM", 1): "sha256:f88a7639dd4d21901bf43a912d71944fc52bd29bcb973a07fcf532ab44395719",  # v0.572: 「まきちらせ!ベトベトガス」で力が消えたら、［すごいへんしん］はメタモンにもどる（SV4）
    ("PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY", 1): "sha256:4845bd0f9889f7888bcbb8a7f58e06bf49b4a8328ad52d0b0d6c147a1b81f326",  # v0.573: 「オールクリア」は、ポケモンにかかっている効果だけを消す（ZC1）
    ("PC-BUZZAP-LOST-TARGET-KNOCKED-OUT", 1): "sha256:c9aae6bad4f129d774e25fab073c99234968b5c47cb1d84e058aa0702e75e20d",  # v0.577: ［エネエネ］のつける先のうらのカードがトラッシュしても、マルマインはきぜつする（v0.574 の 4 章）
    ("PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET", 1): "sha256:c57c22f0e158b147603e33e5c4f385db9e07d59bbb5ef7060090b9eef58e97f1",  # v0.578: うらのカードごとトラッシュしたエネルギーでは、「超エネルギーリムーブ」の条件を満たさない（v0.574 の 4 章）
})
PINNED_SET_DIGESTS: Mapping[tuple[str, int], str] = MappingProxyType({
    ("CS-KYUURA-CURRENT", 1): "sha256:9a9b95c689d86fa01a5b710984560efda3c08f4dbf1d7c6218094ac8666f3cee",
    ("CS-KYUURA-LEGACY-UNRECORDED", 1): "sha256:abf39e6d87755507a9169537608596246f4ed9a9bf0c2e8794ffa44a97742407",
    ("CS-KYUURA-PLAY-S2A", 1): "sha256:b317a3f050206577bff35ac05c87fdb4224ee28c6c0222e4e7f8460b5e9410c4",  # v0.143: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-PO", 1): "sha256:06d512194feee1857319f0c765ab2162d5259e4519895ed057d176d15fc43528",  # v0.145: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR3", 1): "sha256:a7b800cff2a8614d7b181cc3a8a39f68ec4e17be9ceab0a04e75a48c4358ffb4",  # v0.186: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR4", 1): "sha256:15af975a643c8d5844bf76e0a85ab20020ca331b01c463aeb344047806435552",  # v0.195: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR6", 1): "sha256:aa53bc52cfc1d2193a3e1692efc585cf7daef23251c5d08dd09d7e554cf6ead2",  # v0.196: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR7", 1): "sha256:4ee438eac0d76a1ec4fed207764fb0741c21b50f138ae3c699d73d7d6d828c45",  # v0.197: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR8", 1): "sha256:27dfe27ac1fcc1d25639cecd4bb7d2f95d96f60ddb07e6f32262c7ad01085b01",  # v0.198: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR9", 1): "sha256:6d8ff7f9ee82cbda8525ed761e14497a5dca9b6210c1f6ba92a89dd0723e6eff",  # v0.256: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR10", 1): "sha256:ee8c2e77ca5e1f03a26b39af0dec36443cf6e127e1fe1ff0afd7b6287510a549",  # v0.257: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR11", 1): "sha256:ed94ff9422b8277258bcdd2d722b05edbb8b22b29fbec17f33f33d368698990c",  # v0.258: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR12", 1): "sha256:b5ff6198a7fc46aeeb3f5cefefc6dd8dc444bbe8e0358f9b3fa62acbb3c42288",  # v0.259: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR13", 1): "sha256:b9fbf3008bc30e000d035035265daf678ab266f6f363669f2775da519c43982d",  # v0.260: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR14", 1): "sha256:401ae6ac980f0e4b4c12b8ce133ebbda2b6ff9f31518263f275e4c208657a333",  # v0.261: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR15", 1): "sha256:3a47479651bb248975839666b00b9c4639bab9cb7849ef21afc4137ac10f0f4d",  # v0.262: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR16", 1): "sha256:7786e7bcb21c17a703c077d006a896f6c2f5bbf0c82ae6125b2efe775486c751",  # v0.263: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR17", 1): "sha256:66da414f41e70122c0ba89ac7b59417109d1e435b5b117dbfbce3b0cfe76afc2",  # v0.264: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR18", 1): "sha256:c8c84cc30e3ae6bf4374c27e451415e3e93b514a7e032436b66671b88bf07fc6",  # v0.265: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR19", 1): "sha256:ebbde4af8975c65b1fbed8ca63f38cabfaea9299c6276ff9a9a13937893ba02c",  # v0.266: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR20", 1): "sha256:459117a9c1be9541831cb02244d5c31936db64ff355c0568a3f80e7f91d4f90a",  # v0.267: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR21", 1): "sha256:70fb1771bd4642c47cb79924e4e6e33437ce0640e2bd54584a63169ed6879951",  # v0.268: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR22", 1): "sha256:074a2c808e5dca31f54ed5a55a659824e5d7ed9942c16c59de9ded082ec50663",  # v0.269: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR23", 1): "sha256:0199a6958c512eb90952b58d98c69c17e864f11802825e782903c01b3c34794d",  # v0.270: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR24", 1): "sha256:3a8f91533558ab9958be2668bcc61f3def95b17727334805e39543bb44e3e82c",  # v0.271: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR25", 1): "sha256:403d99b3c126f0a047b94fbcbaad871394fe2f1a894b13bee711a5883b46d52c",  # v0.272: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR26", 1): "sha256:48cac340d2a2b38716d64c38c18e5d25792dc4f9e3fd86b4000ef26b9847f2b2",  # v0.273: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR27", 1): "sha256:70f07264eb90f58265ab4c2e8b962162b86c7cb6d6732babae5a905cb8df8816",  # v0.274: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR28", 1): "sha256:770b01cdfa04070d416276419aa38058280a0616da7ac3ed73b73525db332e15",  # v0.275: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR29", 1): "sha256:b3dff3c97d1a870ed6700136596832be8816c49af846ee4f141935f85aaa9cbd",  # v0.276: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR30", 1): "sha256:2cbec76136ead6fcce2773b881992a34a01f2acc649c7b6b8b0a4ea7ed3e6c37",  # v0.277: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR31", 1): "sha256:c88da64faf2000a509c88d8f8b753db76a7f42a7c9442cfd00633ef4f52bbe43",  # v0.278: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR32", 1): "sha256:8a4e23646a8394452b36224517d7c400783609690369180e8fa21d8b92fb1202",  # v0.281: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR33", 1): "sha256:54fc6062a1c7b62bd16f0bee5cf16c3705b900b3a1b1c707996e4d38fe4c870f",  # v0.282: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR34", 1): "sha256:26c2dea453d24d58932be0dab775f61b8bf55565e3da9f22b15a4d72cd70b99a",  # v0.283: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR35", 1): "sha256:b48af277b525bfb47cd6ef8f4e8740ae958c58e70c15dfff3823dbcfa8f90bb6",  # v0.284: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR36", 1): "sha256:b3762b3d53af01d34f3d64d8f9f5ef1882a87e2339881de2c85c993a1c140369",  # v0.285: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR37", 1): "sha256:68a77b4382abde998765fe704f7011c3f6165ce622a40760dd988a2529da335f",  # v0.286: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR38", 1): "sha256:28800f5b6f92b1a4c1b208fe91741bbb4aae727a5e9b74bf96224914fc9c391a",  # v0.287: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR39", 1): "sha256:8ae741cc10625c9bb6d5b920980e468e18527c4658dfd1368c59e43b08f6bdcb",  # v0.289: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR40", 1): "sha256:ea47bc6498b4ca57e14052471606283a66aab8c41de8d1aa7faec06f790b93c5",  # v0.290: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR41", 1): "sha256:6959666331237999ac581aad72ef8a754043472147e85f005d3dd666a5b469a6",  # v0.291: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR42", 1): "sha256:bde7b2fcfc34d5c6b05ed60291a4c792062036b362af59f629aad6a3c548784d",  # v0.292: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR43", 1): "sha256:d7832d25efa861184ae4ec97f3ec6b2ec01d42b9e5e5076a83a7e20e540c59c1",  # v0.293: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR44", 1): "sha256:7ebcfb66f7da04629f3954d0da75e08de60d4650a9d9196c3d9c8d2eda786080",  # v0.294: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR45", 1): "sha256:4e84163b99e2392395f6565332a91686ff30ace4ea01979a14f62735020450c7",  # v0.295: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR46", 1): "sha256:7453c93ed8d37a02963a180969ea2151cca70c0a6ed407ae44fea1909435a318",  # v0.323: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR47", 1): "sha256:7082b4e736338453aeb231b15ed6ee17432b52b5a4cafd71aba3859d95cd119f",  # v0.324: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR48", 1): "sha256:d97188f1ad059d0febb920afadc80d5828d73e70a94f9c6498b174b4dfbb1cdb",  # v0.326: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR49", 1): "sha256:991bee6afbb0da845e67851dd87c102cd4d9d3706db7ee7266f8ca1c7bd6f459",  # v0.328: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR50", 1): "sha256:a969c22372eca3d87ba58cb6ae82ea7f5f584a3136616c3fea1f5b5ca0bcbef8",  # v0.329: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR51", 1): "sha256:e4ab8160049d7c70554dc27c02a511d8eecd4d0f592ae6c0913eeff5fbcdb251",  # v0.330: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR52", 1): "sha256:a5d70b9ad7b801d58bde387f13505809b9b9a3fc58ac84d2adde28abefa1d117",  # v0.331: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR53", 1): "sha256:f52b526ae95e660d97b3bab66e54661d8a31218cc3205228cda3e0c80037ca61",  # v0.332: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR54", 1): "sha256:4dae2e48b6a93705bf87322615a6f7bb43dca2be1a762a5b3436ebf24f07150a",  # v0.333: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR55", 1): "sha256:b59a3fa5f3ce3fdf2191d83e9ee415451361e79bf507368d31148109ce5902e1",  # v0.334: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR56", 1): "sha256:fdf09f340791098187219b128c088c2bd54579308c7bd3e17d79dc2c4afb8597",  # v0.335: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR57", 1): "sha256:feaa9a2eb01a784cc55051724aa8e7fa6bbf389d0863d5db12288945056470c9",  # v0.336: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR58", 1): "sha256:8c16411e176baa466388afa0dece8a4251ee5a55dca57ad9634a6f5183b53f89",  # v0.337: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR59", 1): "sha256:bf3e75709e3f4c3efd7dbce98bf8640e4fcf1df28bc259bd5c7722b2ea23a83f",  # v0.338: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR60", 1): "sha256:c2bb51dc63d316f8009e424db5832455dd810049acf11b2f3ec8d61943077057",  # v0.351: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR61", 1): "sha256:6caab41552a866deb72cfc790d6e0f861691f9d40cd532d1ef760fc0401fda39",  # v0.352: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR62", 1): "sha256:43e065a4a12aed7346512139e8f99d8ec566a299380a0aa877f6a11963207a9c",  # v0.353: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR63", 1): "sha256:471e28535f35fbf8b7fbc9ddefaee55de4207d3158c0c61b3221997b3c105b6f",  # v0.354: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR64", 1): "sha256:c9dbaa952a862b6ec928743497882980b63d3aafe37de04d64aea1c0f8b8e1e8",  # v0.355: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR65", 1): "sha256:9375eaa37b00895f66a071483c460c05dcbbc2945e8954b0ceef3359b5c273ac",  # v0.356: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR66", 1): "sha256:babe64c42cf01ab142ab8dd5d69f7e963ea4dffbc3e63354112896634efca3f4",  # v0.357: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR67", 1): "sha256:384ba57b6e25909b0eb78409a834a2142299fcd9650ae759bf1f2d06db3e7ee0",  # v0.358: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR68", 1): "sha256:aecd4a02869b93fe2c050462bac17fe7721ca6465b73a77ffdfcc05c7a03abdc",  # v0.359: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR69", 1): "sha256:73552c3ff3c94620f29005098873cb3b26a325f0f3d53295d03030cbf405939c",  # v0.360: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR70", 1): "sha256:d3c97bf7366e86b234e00d8c0105ba95876f6a5ea5383a159ca5fb6fafd88ba3",  # v0.361: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR71", 1): "sha256:9d86158a5d33720887cb17323e98d0c05053fc27b72578a2c021e02275f55b50",  # v0.362: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR72", 1): "sha256:0d2b2e925d27e4f0e9ee9dbb28eeeface6539c4478560d2f6b425192b7e3193e",  # v0.363: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR73", 1): "sha256:25ca1f96ca69dd09c76574f1ff5cfd43459dc8a3d02a15f6b2000030642b4395",  # v0.364: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR74", 1): "sha256:8fd32ab565af5496406cd6533ffb3f14de0287fc0e80075a34d60f416aff5bd8",  # v0.365: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR75", 1): "sha256:855dcbbe39b2abf6d4f16d13aedc05daa6b51cc331386c869941d7af3b488120",  # v0.366: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR76", 1): "sha256:d10055d6e531306aedc2b6051d994c24b3eab941d227416557e9342c830594b5",  # v0.367: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR77", 1): "sha256:e84fbc4d3808a8dfb71dfdbca9306ab9e747056984c0344c3091b2c8b17ad42c",  # v0.368: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR78", 1): "sha256:380d750ed8ee565937776305503e297db781d4ef05cef0f493f2eba70ab07225",  # v0.372: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR79", 1): "sha256:1ee5a6c97f5116989284fdc5e9b37f9d4839fcb96d49c738afe0d358fcd7664c",  # v0.373: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR80", 1): "sha256:8b18b34fe3ea32ec99c505b69d12b21256e75157350ee5827fd8016a9c95142c",  # v0.374: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR81", 1): "sha256:24edb115ed1be8b8f1c79cd5182f876f925ee6ec313c702347d93c8052d60b4b",  # v0.375: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR82", 1): "sha256:0045f0ee34a2041738e0488b8d36aadb93fca41e6fd078462fa277ab58f21534",  # v0.376: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR83", 1): "sha256:54b45ded089a8d2beaeb4381ba91bfd38106d24128fa2f88fc2591df1e73b3a5",  # v0.377: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR84", 1): "sha256:70c289dd134b4d93e30842a8cf3b4d29d420f4aa601a27b6ba5b1fc78b1ced74",  # v0.378: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR85", 1): "sha256:3357f0e5c13746c76aa69eaee28d02fa0e0acd83fd2b11984168ee1e74c2c1d3",  # v0.379: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR86", 1): "sha256:73d1dc626a02b7cd0f3ce2cbf86e8597266d9c7e7d903e0016a95d3555bb6a7f",  # v0.380: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR87", 1): "sha256:b502c40edd0ae907de2a888683151cfc5475548981744a2612b9e26d5df9b98e",  # v0.381: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR88", 1): "sha256:79c13369c720c002ca0d96a66a7839241e65e7f254e4904abe0d2131b80dbe62",  # v0.382: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR89", 1): "sha256:531c246747e09bdf1ca1d431b5a9e4aa569e0a3b7f843ab3764569781479948e",  # v0.383: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR90", 1): "sha256:bdc9b082016ee70270984636428795a26d26f98dddd10e8c307eaa4e08199f30",  # v0.384: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR91", 1): "sha256:ddd0ab31efd87553ae6ee10fec2fff9a5db2795fd8fefe1749b72eb8d79608ca",  # v0.385: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR92", 1): "sha256:348acd20af28668cdf4e19ef6956152b736e9cdee8b9e9f19e6e1ec91bff9128",  # v0.386: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR93", 1): "sha256:3a4e6acdc98d14f7239f2d8e6513c1cde8812308c516a3fd4004009258d14922",  # v0.387: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR94", 1): "sha256:e2f907624d0532481fdf7b5cfcb21bca1931292b8af5689812a821cf7ccc154a",  # v0.390: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR95", 1): "sha256:647c5705ec32a2fee19ae027811e721412cc058d1d392e7d891a63ae10ede942",  # v0.391: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR96", 1): "sha256:196ba45b9a08bfd0577f342830b621d008d7668f3a1352ec4df888618a85653e",  # v0.392: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR97", 1): "sha256:26e2bf65b066ec88588f6bb9befad312e165c11143955bf73e4852313a97666c",  # v0.393: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR98", 1): "sha256:12ae908684286dd4569d5213459cb532eb4bf655a418d9f109f3e866b08493b3",  # v0.394: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR99", 1): "sha256:990b372821a59e1f6eef57ebb28f4cd7130f89565879b71d05067561b13439bb",  # v0.395: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR100", 1): "sha256:63620497e5382894ac95fd6c59dbedfc332a8b70db68922a16fc6a2cfcecc944",  # v0.396: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR101", 1): "sha256:cc4454b4ad9afb89ee6572a0d904e517b320ffff9cd0a58c5e011aaa0cafc310",  # v0.402: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR102", 1): "sha256:292c77508904de058ff23afd0b359b14a75570706541d0033674c245807ef524",  # v0.403: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR103", 1): "sha256:3191b7b3c030745e16904a5ba18431cb38df80ed21d15a7c18e83195fc47aa19",  # v0.404: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR104", 1): "sha256:7da21ce59489e3a4d350b4d5c764aa80bdfd137da15396448b9b73e217b90ed6",  # v0.405: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR105", 1): "sha256:55bc89f85a68a55c9a0c23110f2ae0a920078114807dfe5c270cc28d9dcfea85",  # v0.406: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR106", 1): "sha256:cd812b0e5219a8b7ed6c774b5f6d166f49f2f0e1615c79c5fcbdb4bed104b78a",  # v0.407: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR107", 1): "sha256:e0ad31d8e15f6a788eb5cdfae554da98b4f59fc635cddd37f4f47d46fced729a",  # v0.408: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR108", 1): "sha256:8786cf684c0cdb29e1c87f734f61b0a45ac9916d489a73ee9440d7cbd1360459",  # v0.413: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR109", 1): "sha256:5df931167e606abc43dffdc6749927a1df9d8010527982af92aeb916ff5c7013",  # v0.414: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR110", 1): "sha256:414221d7ae9137f16705406f3db8338d679b45a521bdd2b18b0726089857109d",  # v0.415: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR111", 1): "sha256:1107067ab34d50f448adba8093d835ad4baaa82610ea6a6dcd4bfef659d2535a",  # v0.416: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR112", 1): "sha256:74f03c62a1e6fa29a72834ae028102ee74ef923f0d087b5fc9632edcb8ab095b",  # v0.418: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR113", 1): "sha256:f8c2ef314e69441d5b49c4a1fd7e4a1d924a95bad5581cd924999c27286ac705",  # v0.419: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR114", 1): "sha256:06a4f166890985aaab7c253334adcdf858aa66b439624f035810420495b044c3",  # v0.420: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR115", 1): "sha256:03be5c6fb74a727a09e947488c2ec98f2fd54d7a3b8d8939c2d133910223f0a6",  # v0.421: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR116", 1): "sha256:580fee89d65e7e94d01f887fa158b0ac29faf655a05d32f23ad2d9fc11aa8981",  # v0.422: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR117", 1): "sha256:37320214b4cf557a13b0c149952cf6481babc0dd36cc986cf666d36708f8798e",  # v0.423: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR118", 1): "sha256:751618eff19c4ba91fd0530e06dc7cd5d28b2326da471d175490e1cbc6e4ec54",  # v0.427: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR119", 1): "sha256:0a52d5d3ca1be07e67ae6b785b3f85d391552dc7ae3d02d103fd66b5e8d1ba92",  # v0.428: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR120", 1): "sha256:08844e419a39a3bdb998afde1347f6dbefe9bb09e5c75ff2b942dfb64bb35ad5",  # v0.429: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR121", 1): "sha256:42a833572ddca5d6a46cf1a92a2b2088bcc311ad976fab9af973b4058d5c5519",  # v0.430: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR122", 1): "sha256:a92c51da75a21960c230679dd8c054e22b3279858d6ff309b79e4858c2aa4267",  # v0.431: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR123", 1): "sha256:c45d976a0cb2b6a4ed97f8bffd8d50d14557f99823961d25a3d860742ae5e5d7",  # v0.432: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR124", 1): "sha256:0ba87793477ccc34e589d968b593bbfb5a0031ec55aba02e4eed3ba77fb74f5c",  # v0.433: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR125", 1): "sha256:01e900316becf598b83fee02c0277a03f47166be250c693c87ac20eb0319be54",  # v0.434: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR126", 1): "sha256:e817f39a217332672e3ccdea8391e8cb6bfebe5b7117426c24b59ec1e69d40fc",  # v0.438: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR127", 1): "sha256:ea96680198bf5ccb6537491f82df2e5d6346f347f3f9d8adffa508841113394a",  # v0.439: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR128", 1): "sha256:b9e085c33f18f601299c7cb8c75d04058c56e0ac040fd8c0a30f2d1da1fe0cc8",  # v0.440: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR129", 1): "sha256:90970fd809e1366329b6bb387b934ac5a935254e9c5bfc59ae6c5254c86c1ca7",  # v0.441: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR130", 1): "sha256:8fcf88428bccd885e67502d1b36b8ef03a052429562737262f2fb9b0cabecb0c",  # v0.442: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR131", 1): "sha256:b7592ed13eac03ac81aeb96c1acdf6125ae2e9ee277d48fee66a3f0b0ef94759",  # v0.443: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR132", 1): "sha256:8ad2de0dc63232789bb0793685e4414d45e2038a17a37d9e3192928916b95eda",  # v0.444: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR133", 1): "sha256:1fdf31a5613d2d2385a1edbaf09a101dcd8f21d7ff4d56ead851d6eca0a6c265",  # v0.445: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR134", 1): "sha256:b162deafd7b1b8875488cf58ca493d017ec68a05ae6e6171164e7be8caf64adc",  # v0.451: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR135", 1): "sha256:0423f2d093c55184f2c8130e4314ef04a656ffda9aa7b2305ec6bff6bdee0267",  # v0.452: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR136", 1): "sha256:170c58633d84042c53abbde901b09dfcdae526326d87399005c68c434dff2b76",  # v0.453: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR137", 1): "sha256:f201161bc4ecb5a6c6a39745f859d0448a009743fe3c298f474bf8660cede550",  # v0.454: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR138", 1): "sha256:781e7b62802e35e8841a18756a9e6c34ae589089342a841db6fbea230aef3853",  # v0.461: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR139", 1): "sha256:10911df80e68c4af58229f5cd04c455a880e3fe50ed383e1b02ec7089ea7e269",  # v0.462: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR140", 1): "sha256:9438c04c91d83c5f773d2eef8a33400512529268c7b8c4ced211efdc80d696b6",  # v0.466: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR141", 1): "sha256:0814f545fc54f4d810665d77ae6562bbc42ed7dd344508c2af748294f17b3344",  # v0.467: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR142", 1): "sha256:85d169432c761290e64091d401ec64b84cb757e2e6963f3ecf66e28e59bc2ceb",  # v0.468: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR143", 1): "sha256:9403f56ffff8f9b9ba8127c295ef448d9abeaa6fbca31204157f00e450fa08f5",  # v0.471: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR144", 1): "sha256:4237f196fed8cdcda55e96666e02dc14f35c4547e03d9c4f80a2e4e9757ecf1d",  # v0.472: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR145", 1): "sha256:6adfcc0e5d41b732db9b3d1b63563846f3f0e6d53d99f8c542fc13a9f1073b11",  # v0.473: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR146", 1): "sha256:60c951c0866a28365c9ab779396b647e59fa55365f4b9b0c54681969a2e723fd",  # v0.477: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR147", 1): "sha256:ff04832465c4193f6796dcc09c4c1b6dda319f0e5959f8fcd427a6e0b9be5e10",  # v0.478: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR148", 1): "sha256:9cb01ac3a19ccc03d7b5766c7323932e86787a687347d5e9609daa6fdf0fb335",  # v0.479: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR149", 1): "sha256:d038e80d55697af1733e1a2697232f6ed14bbd0e35b67a98714e30ab48cc194b",  # v0.483: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR150", 1): "sha256:dd041089beaf182ceb543b06e9657b0b374b64b7f2f8494f3c78f7c14206a5a3",  # v0.516: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR151", 1): "sha256:aeccfa81c1a8d63cdbe81453231276531bbfe9eb5ded7615d43d477253d77261",  # v0.536: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR152", 1): "sha256:7d374148fbb87514193d15ec9edff8dfa57742e16c23c1d58bc952b4c6a1d527",  # v0.542: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR153", 1): "sha256:59b929ecea98d867e1c23c5b7dfe2e14952848819f48c165d2c4398732617ad6",  # v0.543: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR154", 1): "sha256:227ec9e1113136dd5b1f2af81e1005b1f2547f500a89f92d7e56e6cd0c1ee46d",  # v0.544: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR155", 1): "sha256:7884d17ed281bbeb907eca6903bceb5d3d81081eead00bbef10a560ae26d2d69",  # v0.545: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR156", 1): "sha256:5373448d9746081af9969ab48b7f083840441145fa12ac3df59858ce6a1c8a85",  # v0.546: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR157", 1): "sha256:408dfa200f5815014a6e6989005a09a288a4d873afdef2419ec5d6fd677d0cff",  # v0.547: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR158", 1): "sha256:91426c49fcdcb4a37704f444ec8f29cb943dd08045691a42be767a60c8bed7ae",  # v0.548: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR159", 1): "sha256:2f3ec9b8cef60712e0af2e78fe75d61f269c45445796296bc934b8c97d90d58e",  # v0.549: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR160", 1): "sha256:060ebd46a12f65f6a6e5b152ebc56e5da6ec809cebc3e76dd003da157401059a",  # v0.556: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR161", 1): "sha256:0a85b4eb226b3ce9b0d46611a5cd92f756dd0ef9a1bef02b7656d51043b5e1ab",  # v0.557: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR162", 1): "sha256:045cf3008b722d86174bcfe2faec942b68d99bb20016cc8612b2cb8f18888a69",  # v0.564: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR163", 1): "sha256:964b451ce3d7d8eded330cfe6e9636e11d20777b6a95d5cad37c535c18057df9",  # v0.565: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR164", 1): "sha256:928c5c421ddabb6a9a3049a209e380f014621224fb625dab87757a1e6c16ee8f",  # v0.566: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR165", 1): "sha256:ee2c11f9a72421918da1555dc19ac4b862fa54a0d75c4736d491fd0a21df0e0b",  # v0.567: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR166", 1): "sha256:18ba7c2045b22f33978e30cbea850fbc977c89563a5cdcab3f24b23dbc633c9f",  # v0.568: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR167", 1): "sha256:11606a63c3dff3890b0e501fb28969eedf1f005f396af530b950b5b65f614659",  # v0.569: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR168", 1): "sha256:9d6da5bf730b5f45745cbf026c82dedcd1c72f4887a041844340c1427dc07203",  # v0.570: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR169", 1): "sha256:5991d4e156226777fffa10af0a3939d96b6699b282a7505a6db3b3bc68e1027f",  # v0.571: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR170", 1): "sha256:f455ccf6236a4b4306633bda21c01423adf67a464b368f8aa73a019ccd87f988",  # v0.572: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR171", 1): "sha256:b1cd484a7ec0c8363e2f1c3eb3e3a600903f414e9c81789979918bed6bced74e",  # v0.573: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR172", 1): "sha256:4fd99cea8f64a636c85f032d1d0b7d6800ad0ece233b1f27ea9916ea521b3b43",  # v0.577: 開発用の部分的な集合
    ("CS-KYUURA-PLAY-TR173", 1): "sha256:f3a7b6a1424d248008d27fe68c47e105871864bf468d908b450a6d6b05bc5408",  # v0.578: 開発用の部分的な集合
})


# ---------------------------------------------------------------- 内容の読み出し


def _record_content(record) -> dict[str, Any]:
    """登録の記録（frozen dataclass）の意味の内容（説明上の参照 ``REFERENCE_FIELDS`` を除く）。簡略ルールの指定の文（``instruction`` の property）は加える。"""
    data = {f.name: getattr(record, f.name) for f in dataclasses.fields(record) if f.name not in REFERENCE_FIELDS}
    instruction = getattr(type(record), "instruction", None)
    if isinstance(instruction, property):
        data["instruction"] = record.instruction
    return data


def user_registrations() -> dict[str, list[dict[str, Any]]]:
    """利用者の指定の登録（エンジンがいつも当てはめる記録）を、指定の ID ごとに集める。``{指定 ID: [{"registry", "key", "record"}...]}``（キーの順）。"""
    from . import decisions, effects, sudden_death

    out: dict[str, list[dict[str, Any]]] = {}

    def add(rule_id: str, registry: str, key: str, record) -> None:
        out.setdefault(rule_id, []).append({"registry": registry, "key": key, "record": _record_content(record)})

    for name in ("USER_SIMPLIFICATIONS", "USER_SPECIFIED_REFERENCES", "USER_SPECIFIED_RULES", "USER_SPECIFIED_NAMES"):
        for key, record in sorted(getattr(effects, name).items()):
            add(record.rule, f"effects.{name}", key, record)
    for record in decisions.USER_PRIZE_ORDER_RULES:
        add(record.id, "decisions.USER_PRIZE_ORDER_RULES", record.id, record)
    segment = sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET
    add(segment.id, "sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET", segment.id, segment)
    return out


@lru_cache(maxsize=1)
def _bundled_records() -> Mapping[str, Any]:
    """同梱の記録（``kyuura_engine/data/convention_records.json``。``scripts/build_convention_records.py`` が台帳から作る。手で直さない）。"""
    text = resources.files(__package__).joinpath("data/convention_records.json").read_text(encoding="utf-8")
    return json.loads(text)


def current_behavior_records() -> dict[str, Any]:
    return {"items": _bundled_records()["current_behavior"]["items"]}


def scene_index() -> Mapping[str, Any]:
    """停止の方針の台帳の場面（事例のあるコードは事例）と停止コードの対応（同梱の記録）。``{"scenes": [...], "codes": {停止コード: [場面 ID...]}}``。"""
    return _bundled_records()["scene_index"]


CONTENT_SOURCES: Mapping[str, Callable[[Convention], Any]] = MappingProxyType({
    "user_registrations": lambda c: {"registrations": user_registrations().get(c.id, [])},
    "current_behavior_records": lambda c: current_behavior_records(),
})


def convention_payload(convention: Convention, sources: Mapping[str, Callable[[Convention], Any]] = CONTENT_SOURCES) -> dict[str, Any]:
    """照合値に入れる規約の意味の内容（``references`` を除く）。"""
    if (convention.content is None) == (convention.source is None):
        raise ValueError(f"規約 {convention.id} は content と source のどちらか 1 つを持つ")
    content = convention.content if convention.source is None else sources[convention.source](convention)
    return {"id": convention.id, "version": convention.version, "layer": convention.layer, "approval": convention.approval, "statement": convention.statement,
            "content": content, "requires": sorted([list(r) for r in convention.requires]), "conflicts": sorted([list(r) for r in convention.conflicts]),
            "scenes": sorted(convention.scenes)}


def convention_digest(convention: Convention, sources: Mapping[str, Callable[[Convention], Any]] = CONTENT_SOURCES) -> str:
    return _digest(_CONVENTION_DOMAIN, convention_payload(convention, sources))


def set_payload(spec: ConventionSet, member_digests: Mapping[tuple[str, int], str]) -> dict[str, Any]:
    return {"id": spec.id, "version": spec.version, "usage": spec.usage, "completeness": spec.completeness,
            "members": sorted([[m, v, member_digests[(m, v)]] for m, v in spec.members])}


# ---------------------------------------------------------------- 登録表（試験では別の登録表を作れる）


@dataclass(frozen=True)
class Registry:
    """規約と集合の登録表。``implemented_continuations`` は、この版のエンジンが処理を持つ続行規約（v0.143: S2a の 5 件）。``engine_baseline`` は、エンジンがいつも当てはめる基礎の規約の ID
    （集合から外せない）。"""

    conventions: Mapping[tuple[str, int], Convention]
    sets: Mapping[tuple[str, int], ConventionSet]
    pinned_conventions: Mapping[tuple[str, int], str]
    pinned_sets: Mapping[tuple[str, int], str]
    sources: Mapping[str, Callable[[Convention], Any]] = CONTENT_SOURCES
    implemented_continuations: frozenset[tuple[str, int]] = frozenset()
    engine_baseline: Callable[[], frozenset[str]] = field(default=lambda: frozenset(user_registrations()))


DEFAULT_REGISTRY = Registry(CONVENTIONS, SETS, PINNED_CONVENTION_DIGESTS, PINNED_SET_DIGESTS, implemented_continuations=IMPLEMENTED_CONTINUATIONS)


def implemented(convention: Convention, registry: Registry) -> bool:
    """この版のエンジンが、この規約の処理を持つか。基礎の規約は登録の記録があること、今の挙動の記録は同梱の記録があること、続行規約は登録表の ``implemented_continuations``
    にあること（v0.143 の登録表は S2a の 5 件。``IMPLEMENTED_CONTINUATIONS``）。"""
    if convention.layer == LAYER_BASELINE_USER:
        return convention.source == "user_registrations" and convention.id in registry.engine_baseline()
    if convention.layer == LAYER_CURRENT_BEHAVIOR:
        return convention.source == "current_behavior_records"
    return (convention.id, convention.version) in registry.implemented_continuations


def completeness_problems(spec: ConventionSet, registry: Registry) -> list[str]:
    """集合の完全性の主張の確かめ（拡張点）。この版は「止まらずに対戦を終えられる」ことの判定を実装していないので、その主張（``COMPLETENESS_PLAY``）は受け付けない。"""
    if spec.completeness == COMPLETENESS_PLAY:
        return ["止まらずに対戦を終えられる集合（play_complete）の完全性の判定は、この版では実装していない（主張できない）"]
    return []


def _is_key(value) -> bool:
    return (isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], str) and isinstance(value[1], int) and not isinstance(value[1], bool)
            and value[1] >= 1)


def validate(spec: ConventionSet, registry: Registry = DEFAULT_REGISTRY, *, for_new_game: bool = True) -> list[str]:
    """規約集合の構成の問題（なければ空）。対戦を始める前・状態を受け取ったときに確かめる（docs/ruleset-foundation-v0.142.md 5 章）。"""
    if not isinstance(spec, ConventionSet):
        return [f"規約集合は ConventionSet で渡す（{type(spec).__name__} は受け付けない）"]
    problems: list[str] = []
    if not (isinstance(spec.id, str) and spec.id and _is_key((spec.id, spec.version))):
        return ["規約集合の ID（空でない文字列）と版（1 以上の整数）がない"]
    if spec.usage not in USAGES:
        problems.append(f"規約集合の区分 {spec.usage!r} を知らない（{USAGES}）")
    if spec.completeness not in COMPLETENESS:
        problems.append(f"規約集合の完全性の主張 {spec.completeness!r} を知らない（{COMPLETENESS}）")
    if for_new_game and spec.usage == USAGE_LEGACY:
        problems.append("旧状態用の集合は、記録のない旧状態の対応付けだけに使う（新しい対戦には使わない）")
    if not (isinstance(spec.members, tuple) and all(_is_key(m) for m in spec.members)):
        return [*problems, "含む規約は (ID, 版) の並び（tuple）で渡す"]
    ids = [m for m, _ in spec.members]
    for duplicated in sorted({m for m in ids if ids.count(m) > 1}):
        problems.append(f"規約 {duplicated} が重複している（同じ ID の規約は 1 つの版だけ）")
    present = set(spec.members)
    digests: dict[tuple[str, int], str] = {}
    for key in sorted(present):
        convention = registry.conventions.get(key)
        if convention is None:
            known = sorted(v for (m, v) in registry.conventions if m == key[0])
            problems.append(f"規約 {key[0]}@{key[1]} を知らない" + (f"（知っている版は {known}）" if known else "（未知の規約 ID）"))
            continue
        if convention.layer not in LAYERS or convention.approval not in APPROVALS:
            problems.append(f"規約 {key[0]}@{key[1]} の層・承認の状態を知らない")
            continue
        try:
            digest = convention_digest(convention, registry.sources)
        except (KeyError, TypeError, ValueError) as exc:
            problems.append(f"規約 {key[0]}@{key[1]} の内容を読めない（{exc}）")
            continue
        digests[key] = digest
        pinned = registry.pinned_conventions.get(key)
        if pinned is None:
            problems.append(f"規約 {key[0]}@{key[1]} の照合値が固定されていない（内容の不変を確かめられない）")
        elif pinned != digest:
            problems.append(f"規約 {key[0]}@{key[1]} の内容が、固定した照合値と違う（同じ ID・版のまま内容を変えた。版を上げる）")
        if convention.layer == LAYER_BASELINE_USER and convention.approval != APPROVAL_USER_AGREED:
            problems.append(f"規約 {key[0]}@{key[1]} は利用者の指定の層なのに、承認の状態が {convention.approval}")
        if convention.layer == LAYER_CURRENT_BEHAVIOR and convention.approval != APPROVAL_NOT_APPROVED:
            problems.append(f"規約 {key[0]}@{key[1]} は今の挙動の記録で、承認の記録ではない（承認済みにしない）")
        if convention.layer == LAYER_CONTINUATION and spec.usage == USAGE_STANDARD and convention.approval != APPROVAL_USER_AGREED:
            problems.append(f"続行規約 {key[0]}@{key[1]} は承認されていないので、通常の集合に入れない（開発用の集合だけ）")
        if not implemented(convention, registry):
            problems.append(f"規約 {key[0]}@{key[1]} は、この版のエンジンが処理を持たない（未実装）")
        for need in convention.requires:
            if need not in present:
                problems.append(f"規約 {key[0]}@{key[1]} が必要とする {need[0]}@{need[1]} が集合にない（依存の不足）")
        for other in convention.conflicts:
            if other in present:
                problems.append(f"規約 {key[0]}@{key[1]} と {other[0]}@{other[1]} は同じ集合に入れられない（競合）")
    scenes: dict[str, list[str]] = {}
    known_scenes = {s["id"] for s in scene_index()["scenes"]}
    for key in sorted(present):
        convention = registry.conventions.get(key)
        for scene in (convention.scenes if convention is not None else ()):
            scenes.setdefault(scene, []).append(f"{key[0]}@{key[1]}")
            if scene not in known_scenes and scene not in NOT_RAISED_SCENES:
                problems.append(f"規約 {key[0]}@{key[1]} の場面 {scene} が、停止の方針の台帳の場面にない（v0.143。登録の不整合）")
        if convention is not None and convention.layer == LAYER_CONTINUATION and not convention.scenes:
            problems.append(f"続行規約 {key[0]}@{key[1]} に場面がない（v0.143）")
    for scene, owners in sorted(scenes.items()):
        if len(owners) > 1:
            problems.append(f"場面 {scene} に 2 つ以上の規約（{'・'.join(owners)}）が当たる（暗黙の優先順位を作らない。競合）")
    in_set = {m for (m, v) in present if (c := registry.conventions.get((m, v))) is not None and c.layer == LAYER_BASELINE_USER}
    missing_baseline = sorted(registry.engine_baseline() - in_set)
    for uid in missing_baseline:
        problems.append(f"利用者の指定 {uid} を外した集合は、この版のエンジンが実装できない（登録はいつもはたらく）")
    problems.extend(completeness_problems(spec, registry))
    registered = registry.sets.get((spec.id, spec.version))
    if registered is None:
        known = sorted(v for (s, v) in registry.sets if s == spec.id)
        problems.append(f"規約集合 {spec.id}@{spec.version} を知らない" + (f"（知っている版は {known}）" if known else "（未知の集合 ID）"))
    elif (registered.usage, registered.completeness, tuple(sorted(registered.members))) != (spec.usage, spec.completeness, tuple(sorted(spec.members))):
        problems.append(f"規約集合 {spec.id}@{spec.version} の中身が、登録した同じ ID・版の集合と違う（同じ ID・版の内容は変えない）")
    if not problems:
        digest = _digest(_SET_DOMAIN, set_payload(spec, digests))
        pinned = registry.pinned_sets.get((spec.id, spec.version))
        if pinned is None:
            problems.append(f"規約集合 {spec.id}@{spec.version} の照合値が固定されていない")
        elif pinned != digest:
            problems.append(f"規約集合 {spec.id}@{spec.version} の内容が、固定した照合値と違う（同じ ID・版のまま内容を変えた。版を上げる）")
    return problems


def identity_of(spec: ConventionSet, registry: Registry = DEFAULT_REGISTRY, *, for_new_game: bool = True) -> ConventionSetIdentity:
    """確かめた集合の識別。問題があれば ``ConventionSetError``。"""
    problems = validate(spec, registry, for_new_game=for_new_game)
    if problems:
        raise ConventionSetError(problems)
    digests = {key: convention_digest(registry.conventions[key], registry.sources) for key in spec.members}
    return ConventionSetIdentity(set_id=spec.id, version=spec.version, digest=_digest(_SET_DOMAIN, set_payload(spec, digests)), usage=spec.usage,
                                 completeness=spec.completeness, members=tuple(sorted((m, v, digests[(m, v)]) for m, v in spec.members)))


# 登録した集合の識別の写し（登録の記録のオブジェクトが同じあいだだけ使う。記録・登録表を差しかえたら作り直して比べる）
_IDENTITY_CACHE: dict[tuple, ConventionSetIdentity] = {}


def _source_marker() -> tuple:
    from . import decisions, effects, sudden_death

    return (id(CONVENTIONS), id(SETS), id(PINNED_CONVENTION_DIGESTS), id(PINNED_SET_DIGESTS), id(effects.USER_SIMPLIFICATIONS), id(effects.USER_SPECIFIED_REFERENCES),
            id(effects.USER_SPECIFIED_RULES), id(effects.USER_SPECIFIED_NAMES), id(decisions.USER_PRIZE_ORDER_RULES), id(sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET),
            id(_bundled_records()))


def registered_identity(key: tuple[str, int]) -> ConventionSetIdentity:
    """登録した集合（``SETS``）の識別。確かめに失敗すれば ``ConventionSetError``。"""
    marker = (key, _source_marker())
    cached = _IDENTITY_CACHE.get(marker)
    if cached is None:
        spec = DEFAULT_REGISTRY.sets.get(key)
        if spec is None:
            raise ConventionSetError([f"規約集合 {key[0]}@{key[1]} を知らない"])
        cached = identity_of(spec, DEFAULT_REGISTRY, for_new_game=False)
        _IDENTITY_CACHE.clear()
        _IDENTITY_CACHE[marker] = cached
    return cached


def default_identity() -> ConventionSetIdentity:
    """省略したときの集合（今の挙動の集合）の識別。``GameState`` を直接作ったときの既定値にも使う。"""
    return registered_identity(DEFAULT_SET)


def parse_key(text: str) -> tuple[str, int]:
    """``"ID@版"`` の文字列を (ID, 版) にする。形が違えば ``ConventionSetError``。"""
    name, sep, version = text.rpartition("@")
    if not (sep and name and version.isdigit() and version == str(int(version)) and int(version) >= 1):
        raise ConventionSetError([f"規約集合は ID@版（例 {CURRENT_SET_ID}@1）で指定する"])
    return name, int(version)


def resolve_for_new_game(conventions) -> ConventionSetIdentity:
    """``new_game`` の ``conventions`` を確かめて識別にする。省略（None）は今の挙動の集合。``ConventionSet``・``"ID@版"``・``ConventionSetIdentity`` を受け付け、どれも登録した集合と
    内容が同じときだけ。呼び出し元のオブジェクトは持たない（識別の値だけを状態に置く）。"""
    if conventions is None:
        return default_identity()
    if isinstance(conventions, str):
        spec = DEFAULT_REGISTRY.sets.get(parse_key(conventions))
        if spec is None:
            raise ConventionSetError([f"規約集合 {conventions} を知らない"])
        return identity_of(spec)
    if isinstance(conventions, ConventionSetIdentity):
        spec = DEFAULT_REGISTRY.sets.get(conventions.key) if isinstance(conventions.set_id, str) and _is_key(conventions.key) else None
        if spec is None:
            raise ConventionSetError(["規約集合の識別が、登録した集合のどれでもない"])
        identity = identity_of(spec)
        if identity != conventions:
            raise ConventionSetError([f"規約集合の識別が、登録した {spec.id}@{spec.version} の内容（照合値・規約）と違う"])
        return identity
    return identity_of(conventions)


# ---------------------------------------------------------------- 状態の規約集合


def legacy_problems(state) -> list[str]:
    """記録のない状態を旧状態として扱える条件（docs/ruleset-foundation-v0.142.md 6 章）。どの版で作ったかは推測しない。

    - 最初の区間のログの最初が ``game_created`` で、項目が v0.141 までと同じ（kind・turn・rules・seed・card_data_commit）、値が状態のルールの組・seed・写しの元と同じ
      （``new_game`` で作った対戦の状態であること。盤面を直接作った状態・ログの合わない状態は、どの処理で作ったかが分からないので扱わない）"""
    first_log = state.segments[0].log if getattr(state, "segments", ()) else state.log
    created = first_log[0] if first_log else None
    if created is None or created.get("kind") != "game_created":
        return ["規約集合の記録がなく、最初のログが対戦の作成（game_created）ではない（new_game で作った対戦の状態と確かめられない）"]
    if set(created) != {"kind", "turn", "rules", "seed", "card_data_commit"}:
        return ["規約集合の記録がなく、対戦の作成のログの項目が v0.141 までの形と違う"]
    if (created["rules"], created["seed"], created["card_data_commit"]) != (state.rules.id, state.seed, state.card_data.commit):
        return ["規約集合の記録がなく、対戦の作成のログが状態のルールの組・seed・写しの元と合わない"]
    return []


def state_conventions(state) -> tuple[ConventionSetIdentity | None, str | None]:
    """状態の規約集合の識別と、扱えないときの理由。記録のない旧状態は、条件を満たせば旧状態用の集合（``LEGACY_SET_ID``）。理由の文に状態の中の値を書かない（信頼できない）。"""
    value = getattr(state, "conventions", UNRECORDED)
    if isinstance(value, UnrecordedConventions):
        problems = legacy_problems(state)
        if problems:
            return None, problems[0]
        return registered_identity((LEGACY_SET_ID, 1)), None
    if not isinstance(value, ConventionSetIdentity):
        return None, "状態の規約集合の記録の形を知らない"
    if not (isinstance(value.set_id, str) and _is_key(value.key)) or value.key not in DEFAULT_REGISTRY.sets:
        return None, "状態の規約集合を、この版は知らない（どこで作った状態かは状態から分からない）"
    try:
        registered = registered_identity(value.key)
    except ConventionSetError:
        return None, "状態の規約集合の登録を、この版で確かめられない"
    if registered != value:
        return None, "状態の規約集合の識別（照合値・規約）が、この版の登録の内容と違う（推測で続けない）"
    return value, None


def require_state_conventions(state) -> ConventionSetIdentity:
    """コマンド・観測の前の確かめ。扱えなければ ``UnsupportedError``（``UNSUPPORTED_CONVENTION_SET``）。状態・乱数・ログを変えない。"""
    identity, problem = state_conventions(state)
    if identity is None:
        raise UnsupportedError(UNSUPPORTED_CONVENTION_SET_CODE, problem)
    return identity


# ---------------------------------------------------------------- 場面と規約の照会


@dataclass(frozen=True)
class ContinuationLookup:
    """未決の場面の続行規約の照会の結果。``convention`` が None なら続行規約はなく、呼ぶ側は今までどおり止める。``status``:

    - ``"no_continuation"``: 場面を特定でき、その場面の続行規約が集合にない
    - ``"case_not_identified"``: 停止コードに 2 つ以上の事例があり、この場所で事例を特定していない（コードだけで規約を決めない）
    - ``"unknown_scene"``: 停止の方針の台帳の場面にない停止（台帳の作り直しが要る）"""

    code: str
    scene: str | None
    candidates: tuple[str, ...]
    status: str
    convention: tuple[str, int] | None = None


def scenes_for_code(code: str) -> tuple[str, ...]:
    return tuple(scene_index()["codes"].get(code, ()))


def continuation_lookup(identity: ConventionSetIdentity, code: str, case: str | None = None) -> ContinuationLookup:
    """未決の場面（停止コード、事例が分かればその事例）の続行規約を、集合から引く。基礎の規約（利用者の指定）の照会とは別のもの（基礎の規約は、エンジンの登録がいつも当てはめる）。"""
    candidates = scenes_for_code(code)
    if case is not None:
        scene = f"{code}#{case}"
        if scene not in candidates:
            return ContinuationLookup(code, None, candidates, "unknown_scene")
    elif len(candidates) == 1:
        scene = candidates[0]
    elif not candidates:
        return ContinuationLookup(code, None, (), "unknown_scene")
    else:
        return ContinuationLookup(code, None, candidates, "case_not_identified")
    for member, version, _ in identity.members:
        convention = DEFAULT_REGISTRY.conventions.get((member, version))
        if convention is not None and convention.layer == LAYER_CONTINUATION and scene in convention.scenes:
            return ContinuationLookup(code, scene, candidates, "convention", (member, version))
    return ContinuationLookup(code, scene, candidates, "no_continuation")


def stop_without_continuation(state, code: str, case: str | None = None) -> ContinuationLookup:
    """止める箇所の照会（v0.142）。続行規約がないことを確かめて返す（呼ぶ側はそのまま止める）。

    v0.143: 続行規約のある場面は、止める理由を作る分岐の手前（``continuation_for``）で続けるので、止める直前にここで規約が見つかればエンジンの不具合（続ける分岐を通らずに
    止めようとした）。停止の例外を捕まえて無視する仕組みではない（止める前に引くだけ）。"""
    identity, problem = state_conventions(state)
    if identity is None:
        raise UnsupportedError(UNSUPPORTED_CONVENTION_SET_CODE, problem)
    lookup = continuation_lookup(identity, code, case)
    if lookup.convention is not None:
        raise RuntimeError(f"続行規約 {lookup.convention[0]}@{lookup.convention[1]} のある場面 {lookup.scene} で止めようとした（続ける分岐を通っていない。エンジンの不具合）")
    return lookup


def path_limited(state, code: str) -> bool:
    """v0.351: 状態の規約集合のこの停止コードの続行規約が、当てる経路を ``paths`` に書いた規約（``continuation_for_path`` で引く）か。その規約は書いた経路だけを続けるので、ほかの経路で対戦を
    止めるのは規約どおり（``procedures.halt``）。状態を変えない。"""
    identity, _ = state_conventions(state)
    lookup = None if identity is None else continuation_lookup(identity, code, None)
    return lookup is not None and lookup.convention is not None and "path_meanings" in (DEFAULT_REGISTRY.conventions[lookup.convention].content or {})


def continuation_for(state, code: str, case: str | None = None) -> ContinuationLookup | None:
    """v0.143: 止める理由を作る分岐の手前の照会。状態の規約集合に、この場面（停止コード、事例が分かればその事例）の続行規約があり、この版のエンジンが処理を持てば、その照会の結果
    （``convention`` あり）。なければ None（呼ぶ側は今までどおり止める）。停止コードに 2 つ以上の事例があって事例を渡さなければ、コードだけで規約を決めない（None）。

    規約の名前・カード ID で分岐する呼び方はしない（呼ぶ側は停止コードと事例だけを渡し、規約の意味は呼ぶ側の共通の処理が持つ）。状態の規約集合を扱えなければ
    ``UnsupportedError``（``UNSUPPORTED_CONVENTION_SET``）。状態を変えない。"""
    identity, problem = state_conventions(state)
    if identity is None:
        raise UnsupportedError(UNSUPPORTED_CONVENTION_SET_CODE, problem)
    lookup = continuation_lookup(identity, code, case)
    if lookup.convention is None:
        return None
    if lookup.convention not in DEFAULT_REGISTRY.implemented_continuations:
        raise RuntimeError(f"状態の規約集合の続行規約 {lookup.convention[0]}@{lookup.convention[1]} の処理が、この版にない（集合の確かめを通らないはず。エンジンの不具合）")
    return lookup


def continuation_for_path(state, code: str, path: str) -> ContinuationLookup | None:
    """v0.270: 1 つの場面（事例のない停止コード）に、当てる経路の違う続行規約が 2 つ以上あるときの照会。状態の規約集合の続行規約のうち、この場面を持ち、内容の ``paths`` に
    この経路 ``path`` を書いた最初の規約を返す。なければ None（呼ぶ側は今までどおり止める）。``paths`` を書いていない規約（v0.269 までの規約）は、この照会では選ばない
    （その規約の経路は、今までどおり ``continuation_for`` で引く）。規約の名前・カード ID で分岐しない（呼ぶ側は停止コードと経路だけを渡す）。状態を変えない。"""
    identity, problem = state_conventions(state)
    if identity is None:
        raise UnsupportedError(UNSUPPORTED_CONVENTION_SET_CODE, problem)
    candidates = scenes_for_code(code)
    if candidates != (code,):
        return None
    for member, version, _ in identity.members:
        convention = DEFAULT_REGISTRY.conventions.get((member, version))
        if (convention is not None and convention.layer == LAYER_CONTINUATION and code in convention.scenes and convention.content is not None
                and path in convention.content.get("paths", ())):
            if (member, version) not in DEFAULT_REGISTRY.implemented_continuations:
                raise RuntimeError(f"状態の規約集合の続行規約 {member}@{version} の処理が、この版にない（集合の確かめを通らないはず。エンジンの不具合）")
            return ContinuationLookup(code, code, candidates, "convention", (member, version))
    return None


# 規約を当てた記録（ログ ``convention_applied``）に書ける項目（全員に見える値だけ。手札・山札などの秘密の情報は書かない）
APPLIED_FIELDS = frozenset({"players", "player", "rounds_both", "rounds_single", "order", "pokemon_ids", "element", "heads", "available", "processed", "source",
                            "target_owner", "target",
                            "pokemon_id", "amount", "poison_mists", "ended_mists",  # v0.145: どくの量の規約（ポケモンの場の番号・受けるダメージ・［ポイズンミスト］の記録の発生源。公開）
                            "card", "used_cards",  # v0.198: ラッキースタジアムの規約（場に表で出ている新しいカードの uid・この番に使った同じ名前のカードの版 card_id。uid は書かない）
                            "energy_type",  # v0.275: TE1 の規約（聞いた色。公開）
                            "cards",  # v0.284: P32 の規約（「ふしちょう」の候補のカードの uid。トラッシュにあり公開）
                            "copied",  # v0.282: 写したワザの「使えない」の規約（写したワザの (カードの id, 位置) の文字列。ログ copy_attack の copied と同じ。公開）
                            "required"})  # v0.256: 山札の上からトラッシュする決まった枚数（公開。山札の枚数 available・処理した数 processed とあわせて書く）


def record_application(state, lookup: ContinuationLookup, **detail) -> None:
    """v0.143: 続行規約が実際に処理を決めたときのログ ``convention_applied``（規約 ID・版・場面・停止コードと、追跡に要る公開の値）。先読み・答えの確かめ・拒否した操作は状態の
    複製の上なので、このログは残らない（受け付けた処理の状態だけに残る）。"""
    if lookup is None or lookup.convention is None:
        raise RuntimeError("続行規約のない照会の結果を、規約を当てた記録にしようとした（エンジンの不具合）")
    unknown = sorted(set(detail) - APPLIED_FIELDS)
    if unknown:
        raise RuntimeError(f"規約を当てた記録に、決めていない項目 {unknown} を書こうとした（エンジンの不具合）")
    convention, version = lookup.convention
    state.add_event("convention_applied", convention=convention, version=version, scene=lookup.scene, code=lookup.code, **detail)
