"""効果の定義と、場のポケモンからはたらきうる効果を集める共通の処理（docs/event-model-v0.14.md 2 章・6 章）。

v0.13 では、自動的にはたらく・常にはたらく・決められたときに使う特殊能力を、境界の関数がそれぞれ実装の型で探していました
（``evasion_power``・``counterattack_power``・``ko_prevention_power``・``post_knockout_power``・``continuous._suppressor``。
docs/event-architecture-audit-v0.14.md 4.1）。ここでは、v0.13 の効果の登録表の実装の型・持続する効果の型から、効果の定義
（``EffectDefinition``）への対応表を 1 か所に持ち、窓ごとに「その窓ではたらきうる効果」を同じ関数で集めます。

- 特殊状態（ねむり・マヒ・こんらん）・かがくへんかガス（``continuous.suppressors_of``。v0.8 の部品をそのまま使う）・持続する効果の
  はたらく番は、定義の項目で宣言し、共通の関数（``working``・``blocked_by_status``・``suppressors``）で判定します。
- 効果の数値（はんげきの 10・こんじょうの残り HP 10 など）は、v0.13 の実装の値を読みます（ここに複製しない）。
- 宣言して使う特殊能力（エナジートランス・あまごい・ダメージスワップ）は、v0.13 の ``_use_pokemon_power`` がそのまま扱うので、
  この表にはありません（プロトタイプはそのコマンドを v0.13 のエンジンに渡す）。
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any

from .. import effects as E
from ..continuous import attack_field_power_suppressions, attack_power_suppressions, goop_gas_stops, suppressors_of
from ..persistent import powers_stopped, powers_use_prevented
from ..decisions import BENCH_GUARD, KNOCK_OUT_POWER, KO_PREVENTION, POST_KNOCKOUT_POWER, REACTION_SWITCH, SPLIT_FROM_DECK
from ..state import AttackBarrier, AttackEffectGuard, BenchAttackDamageGuard, BenchProtection, PreventDamage, Retaliation, SecretePoison

from .events import DamageClass, Window

if TYPE_CHECKING:
    from ..cards import Power
    from ..state import GameState, PokemonInPlay


class Origin(str, Enum):
    PRINTED_POWER = "printed_power"  # いちばん上のカードの特殊能力（p.310）
    PERSISTENT_EFFECT = "persistent_effect"  # ワザによる持続する効果（PokemonInPlay.persistent_effects）
    TRAINER_EFFECT = "trainer_effect"  # v0.56: トレーナーを使ったプレイヤーに与えた期限のある効果（GameState.trainer_effects。見えない壁）
    # v0.117: 特殊能力で使ったプレイヤーに与えた期限のある効果（GameState.trainer_effects の ``GROUP_ATTACK_IMMUNITY``。［QUICKEN］）。特殊能力そのものではないので、特殊状態・ガスでは
    # 判定しない（使ったアンノーンQ の力が消えているときは QK1。``kernel.first_void``）
    POWER_EFFECT = "power_effect"


class Mode(str, Enum):
    AUTOMATIC = "automatic"  # 決められたときに自動的にはたらく（宣言しない。p.323）
    OPTIONAL = "optional"  # 決められたときに使える（使うかはプレイヤーが決める。p.311）
    CONTINUOUS = "continuous"  # 常にはたらく（宣言しない。p.311・p.323）


class Timing(str, Enum):
    VOID = "void"  # ダメージの要素を無効にする（計算しない。p.321）
    REPLACE = "replace"  # 受ける前に、受けるかを決める（とうめい）
    DEFER = "defer"  # 受けたときに候補になり、ダメージの要素のあとの窓で処理する（p.89）
    OFFER = "offer"  # 決められた窓で、プレイヤーに決定で使うかを聞く
    QUERY = "query"  # 求められたときに今の状態から答える（かがくへんかガス）
    # v0.117: ダメージを受けるときに特殊状態を写し、きぜつの判定の窓で、きぜつのかわりにはたらく（コインで山札にもどる。［ときわたり］。``flow._time_travel``）
    KO_RETURN = "ko_return"


BLOCKING_CONDITIONS = frozenset({"sleep", "paralysis", "confusion"})


@dataclass(frozen=True)
class EffectDefinition:
    """効果の定義（必要な項目だけ）。

    - ``windows``: 候補になる窓
    - ``disabled_by``: この特殊状態のときははたらかない・使えない（``status_time`` の時点の特殊状態で判定する）
    - ``requires``（v0.17b）: この特殊状態のときだけはたらく（R団のカビゴンの［わるいねぞう］はねむり。``status_time`` の時点で判定する）。
      ``disabled_by`` と同じ ``blocked_by_status`` で判定する（ねむり・マヒ・こんらんで消える力と同じ判定に、カードごとの分岐を加えない）
    - ``status_time``: 特殊状態を判定する時点（``now``: 窓の時点、``on_damage``: ダメージを受けるとき（「すでに」）、
      ``on_knock_out``: きぜつするとき）
    - ``suppressible``: かがくへんかガスで消える（印刷された特殊能力。かがくへんかガス自身は名前で除かれる）
    - ``trigger_classes``・``by_opponent``: 受けたときの効果が候補になるダメージの分類と、相手のワザのダメージだけか
    - ``target``: 効果の対象（``damage_source``: ダメージを与えたポケモン、``self``、``receiving_element``: 受ける要素、
      ``discarded_card``: トラッシュのこのカード、``other_powers``: ほかの特殊能力）
    - ``action``: 処理（``kernel.ACTIONS`` の名前。効果の中身）
    - ``decision_kind``: 任意の効果の決定の種類（v0.13 と同じ）
    - ``from_evolved_opponent``（v0.103）: 発生元で無効にするかが決まる（ミュウの［ニュートラルシールド］「相手の進化ポケモンからの「ワザ」を受けない」）。受ける要素の発生元
      （``events.Incoming``）が、ワザの分類で、使い手が受けるポケモンの持ち主の相手で、発生元の個体の今の姿が進化ポケモンのときだけ無効にする（``kernel.first_void``）。
      ``by_opponent`` の今の番のプレイヤーでの判定は使わない（返す効果の使い手は番のプレイヤーではない）
    """

    name: str
    origin: Origin
    mode: Mode
    timing: Timing
    windows: frozenset[Window]
    disabled_by: frozenset[str]
    status_time: str
    suppressible: bool
    target: str
    action: str | None
    trigger_classes: frozenset[DamageClass] = frozenset()
    by_opponent: bool = False
    decision_kind: str | None = None
    requires: frozenset[str] = frozenset()
    # v0.42: 受けるポケモンがバトル場にいるときだけ候補になる（エリカのラフレシアの［ぼうぎょかふん］「このカードがバトル場でワザによるダメージを受けた時」）。
    # 既定（はんげき・わるいねぞう・返す効果）は場所を見ない（p.311・p.323）
    active_only: bool = False
    # v0.81: 受けるポケモンの持ち主の相手の番だけ候補になる（はんげきのツメ「相手の番に」）
    opponent_turn_only: bool = False
    # v0.103: 発生元（実際の使い手・個体の今の姿・処理の分類）で無効にするかが決まる（［ニュートラルシールド］。``kernel.first_void``）
    from_evolved_opponent: bool = False


TRANSPARENCY = EffectDefinition(
    "transparency", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.REPLACE, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}),
    BLOCKING_CONDITIONS, "now", True, "receiving_element", "evade_on_heads", frozenset({DamageClass.ATTACK}),
)
STRIKES_BACK = EffectDefinition(
    "strikes_back", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,
)
GUTS = EffectDefinition(
    "guts", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.OFFER, frozenset({Window.DAMAGE_RECEIVING, Window.KO_CHECK}),
    BLOCKING_CONDITIONS, "on_damage", True, "self", "coin_then_remaining_hp", frozenset({DamageClass.ATTACK}), True, KO_PREVENTION,
)
REBIRTH = EffectDefinition(
    "rebirth", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.OFFER, frozenset({Window.KO_PROCESS, Window.AFTER_JUDGE}),
    BLOCKING_CONDITIONS, "on_knock_out", True, "discarded_card", "return_card_to_hand", decision_kind=POST_KNOCKOUT_POWER,
)
CHEMICAL_GAS = EffectDefinition(
    "chemical_gas", Origin.PRINTED_POWER, Mode.CONTINUOUS, Timing.QUERY, frozenset(), BLOCKING_CONDITIONS, "now", False, "other_powers", None,
)
HARDEN = EffectDefinition(
    "harden", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE}), frozenset(), "now", False,
    "receiving_element", "void_damage", frozenset({DamageClass.ATTACK}),
)
# v0.17b: R団のカビゴンの［わるいねぞう］。はんげきと同じ窓・同じ処理（特殊能力のダメージをダメージを与えたポケモンに）で、特殊状態の条件だけが違う
# （ねむりのときだけはたらく。マヒ・こんらんはねむりと重ならないので、ねむりならマヒ・こんらんではない。どくは関係しない。p.245・p.322）
RESTLESS_SLEEP = EffectDefinition(
    "restless_sleep", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "on_damage", True, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,
    requires=frozenset({"sleep"}),
)
# v0.31: ミュウツーの「バリアー」（「次の相手の番の「ワザ」をうけない」）。「かたまる」と同じく要素を無効にする効果で、ダメージの要素だけでなく
# 効果の要素の前の窓（BEFORE_EFFECT）でも無効にする（ワザのダメージも効果も受けない）
BARRIER = EffectDefinition(
    "barrier", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}), frozenset(), "now",
    False, "receiving_element", "void_attack", frozenset({DamageClass.ATTACK}),
)
# v0.42: エリカのラフレシアの［ぼうぎょかふん］。はんげきと同じ窓（受けたときに候補になり、ダメージの要素のあとの窓で処理する。CR-COUNTERATTACK-TIMING と同じ
# 時点）で、処理は「コインを投げ、「おもて」ならダメージを与えたポケモンをこんらん状態にする」（``kernel.power_confusion_to_damage_source``）。特殊状態の条件は
# ない（「ねむり・マヒ・こんらん」状態でも、必ずはたらく）。受けるときにバトル場にいること（``active_only``）。説明は「ワザによるダメージ」で「相手の」と書かない
# （``by_opponent`` は偽。今の対応カードでは、エリカのラフレシアが自分のワザのダメージを受けることはない）
DEFENSIVE_POLLEN = EffectDefinition(
    "defensive_pollen", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "on_damage", True, "damage_source", "power_confusion_to_damage_source", frozenset({DamageClass.ATTACK}), False,
    active_only=True,
)
# v0.61: わるいギャラドスの［ファイナルビーム］。こんじょうと同じ言い回し（「…「きぜつ」する時」）の任意の効果で、きぜつの判定の窓で持ち主に決定で聞く（決定の種類は
# ``KNOCK_OUT_POWER``。こんじょうの ``KO_PREVENTION`` と分ける）。特殊状態はきぜつの判定の時点（「状態のまま「きぜつ」する時」）。候補は ``kernel.knock_out_power_offers``
# （相手のワザ（ワザの分類の枠）で HP 以上になったポケモン。「ダメージを受けるとき」の写しはない）
FINAL_BEAM = EffectDefinition(
    "final_beam", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.OFFER, frozenset({Window.KO_CHECK}), BLOCKING_CONDITIONS, "on_knock_out", True,
    "damage_source", "beam_on_knock_out", frozenset({DamageClass.ATTACK}), True, KNOCK_OUT_POWER,
)
# v0.65（docs/reactive-decisions-v0.65.md 4 章）: カスミのドククラゲの［にげこむ］。受けるとき（バトル場・ワザの分類のダメージ・最終ダメージが 0 より大きい）に特殊状態を写して候補にし
# （``kernel.receiving``）、そのワザのダメージの要素のあと・ダメージ以外の効果の前に持ち主に決定（``REACTION_SWITCH``）で聞く（``programs.offer_flee``）。説明は「相手の」と
# 書かない（``by_opponent`` は偽。自分のワザの中の返す効果のダメージは FL1）
FLEE = EffectDefinition(
    "flee", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.OFFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "self", "switch_with_bench", frozenset({DamageClass.ATTACK}), False, REACTION_SWITCH, active_only=True,
)
# v0.65（5 章）: タケシのサイドンの［ベンチガード］。ほかの自分の控えポケモンがワザのダメージを受ける処理の中（計算のあと・のせる前）に、持ち主に決定（``BENCH_GUARD``）で聞く
# （``kernel.deal_damage``）。特殊状態の条件はない。候補は受けるポケモンではなくサイドンの効果なので、``receiving`` では集めない（``effects.bench_guard_holders``）
BENCH_GUARD_DEFINITION = EffectDefinition(
    "bench_guard", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.OFFER, frozenset(), frozenset(), "now", True, "receiving_element", "take_damage_instead",
    frozenset({DamageClass.ATTACK}), False, BENCH_GUARD,
)
# v0.68（docs/final-pmcg-cards-v0.68.md 3 章）: キョウのベトベトンの［だつりょくえき］。この特殊能力に限った採用の仕様で、自動的にはたらく（DR1）。はんげきと同じ窓（受けるときに
# 特殊状態（「すでに」）・ガスで候補にし、そのワザのダメージの要素のあと・ダメージ以外の効果の前に処理する。DR6 の時点はこうらがえしの解説の時点を当てはめた類推）。処理は
# コイン →「おもて」なら持ち主がダメージを与えたポケモンのエネルギーカードを 1 枚選んでトラッシュする（``kernel.drain_energy_from_damage_source``。決定 ``ENERGY_DRAIN_DISCARD``
# を出す）。場所は見ない（ベンチでもはたらく。DR17）
ENERGY_DRAIN = EffectDefinition(
    "energy_drain", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "damage_source", "drain_energy_from_damage_source", frozenset({DamageClass.ATTACK}), True,
)
RETALIATION = EffectDefinition(
    "retaliation", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "now", False, "damage_source", "attack_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,
)
# v0.119（docs/damage-reactions-poison-sleep-v0.119.md 6 章）: コクーンの「どくをだす」（ワザで自分に与えた持続する効果。``state.SecretePoison``）。返す効果と同じ窓・同じ分類（相手のワザの分類の
# ダメージで、受けたら候補。きぜつしても処理する。特殊能力ではないので特殊状態・かがくへんかガスでは消えない）。処理は相手の対戦ポケモンのどくと相手の控え全員へのダメージ
# （``kernel.poison_and_bench_damage_to_opponent``）。対象はダメージを与えたポケモンではなく、効果を持つポケモンの持ち主の相手の場（``opponent_side``）
SECRETE_POISON = EffectDefinition(
    "secrete_poison", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "now", False, "opponent_side", "poison_and_bench_damage_to_opponent", frozenset({DamageClass.ATTACK}), True,
)
# v0.56: 見えない壁（「次の相手の番が終わるまで、あなたの控えポケモンは、ワザによるダメージを受けない。(ダメージ以外の効果はそのまま)」）。使ったプレイヤーの、ダメージを
# 受ける時点の控えポケモンへのワザのダメージの要素を無効にする（「かたまる」と同じく計算しない。p.321）。効果の要素は無効にしない（BEFORE_EFFECT の窓に入れない）。
# 特殊能力ではないので、特殊状態・かがくへんかガスでは消えない（``disabled_by`` は空、``suppressible`` は偽）。はたらく期間は状態の記録（``state.TrainerTurnEffect``）で決める
INVISIBLE_WALL = EffectDefinition(
    "invisible_wall", Origin.TRAINER_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE}), frozenset(), "now", False,
    "receiving_element", "void_damage", frozenset({DamageClass.ATTACK}),
)
# v0.80（docs/neo-trainer-components-v0.80.md 6 章）: エフェクトガード（「このカードをつけているポケモンは、相手のワザによる「ダメージ以外の効果」を受けない。(ダメージは、そのまま
# 受ける)」）。ついているトレーナーの効果で、効果の要素の前の窓（BEFORE_EFFECT）だけで無効にする（ダメージの要素は無効にしない。BEFORE_DAMAGE の窓に入れない）。「相手の」ワザだけ
# （``by_opponent``。受けるポケモンの持ち主がワザを使うプレイヤーなら当てはめない。``kernel.first_void``）。特殊能力ではないので、特殊状態・かがくへんかガスでは消えない
EFFECT_GUARD = EffectDefinition(
    "effect_guard", Origin.TRAINER_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_EFFECT}), frozenset(), "now", False,
    "receiving_element", "void_effect", frozenset({DamageClass.ATTACK}), True,
)

# v0.84（docs/light-powers-evolution-v0.84.md 4 章）: やさしいジュゴンの「こおりのはしら」（「次の相手の番が終わるまで、自分の控えポケモン全員は、ワザによるダメージを受けない
# (ダメージ以外の効果は受ける)」）。見えない壁と同じ窓・同じ処理（受ける時点の控えポケモンへのワザのダメージの要素を無効にする）。効果はバトル場のやさしいジュゴンが持つ
# 持続する効果（``state.BenchAttackDamageGuard``。はたらく番は次の相手の番。``active_now``）で、受けるポケモンは持ち主の控え（``instances`` が今の場で決める）
ICE_PILLAR = EffectDefinition(
    "ice_pillar", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE}), frozenset(), "now", False,
    "receiving_element", "void_damage", frozenset({DamageClass.ATTACK}),
)
# v0.84（4 章）: やさしいカイリューの「ひかりのはどう」（「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)」）。エフェクトガードと同じ窓
# （効果の要素の前だけ）。自分自身に与える持続する効果（``state.AttackEffectGuard``）。説明は「相手の」と書かないが、はたらく番は次の相手の番なので、受けるのは相手のワザ
# （``by_opponent``。その番に自分のワザはない）
LIGHT_PULSE = EffectDefinition(
    "light_pulse", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_EFFECT}), frozenset(), "now", False,
    "receiving_element", "void_effect", frozenset({DamageClass.ATTACK}), True,
)
# v0.84（5 章）: やさしいイノムーの［ふかふかなからだ］（「相手の番の中で、このカードが、バトル場でワザによるダメージを受けたとき(それによって、このカードが「きぜつ」しても)、
# このカードの持ち主はコインを投げる。「おもて」なら、ダメージを与えたポケモンを「ねむり」状態にする。ダメージを受けるとき、すでにこのカードが「ねむり・マヒ・こんらん」状態
# だったなら、この力は、はたらかない」）。［ぼうぎょかふん］と同じ窓・同じ形の処理（``kernel.power_sleep_to_damage_source``）で、特殊状態の条件（受けるときの「すでに」）・
# 相手の番（``opponent_turn_only``）・バトル場（``active_only``）・相手のワザ（``by_opponent``）がある
FLUFFY_WOOL = EffectDefinition(
    "fluffy_wool", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "damage_source", "power_sleep_to_damage_source", frozenset({DamageClass.ATTACK}), True,
    active_only=True, opponent_turn_only=True,
)

# v0.81（docs/pokemon-tools-stadiums-v0.81.md 5 章）: はんげきのツメ（ポケモンのどうぐ）。はんげきと同じ窓（受けるときに候補にし、そのワザのダメージの要素のあと・ダメージ以外の
# 効果の前に処理する。CR-COUNTERATTACK-TIMING）で、処理は「持ち主がコインを投げ、「おもて」なら相手の対戦ポケモンにダメージカウンターを 2 個のせる。その後、このカードを
# トラッシュする」（``kernel.counters_to_damage_source_on_heads``）。ついているトレーナーの効果なので、特殊状態・かがくへんかガスでは消えない。相手の番に（``opponent_turn_only``）、
# バトル場で（``active_only``）、相手のワザ（``by_opponent``）のダメージを受けたとき
COUNTER_CLAW = EffectDefinition(
    "counter_claw", Origin.TRAINER_EFFECT, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "on_damage", False, "damage_source", "counters_to_damage_source_on_heads", frozenset({DamageClass.ATTACK}), True,
    active_only=True, opponent_turn_only=True,
)


@dataclass(frozen=True)
class EffectGuardRecord:
    """v0.80: エフェクトガードの効果のもと（ついているカード）。``first_void`` が返す効果の ``implementation``（ログ ``effect_prevented`` の ``persistent_effect``・``source_card``）。"""

    source_card: int
    kind: str = "effect_guard"

@dataclass(frozen=True)
class PowerVoidRecord:
    """v0.86: 要素を無効にする特殊能力（［クリスタルボディ］）の効果のもと（特殊能力を持つポケモンのカード・種類・特殊能力の実装）。``first_void`` が返す効果の ``implementation``
    （エフェクトガードの ``EffectGuardRecord`` と同じ形。ログ ``effect_prevented`` の ``persistent_effect``・``source_card``）。"""

    source_card: int
    kind: str
    effect: object

# v0.13 の実装の型 → 効果の定義（型での振り分けはここだけ。部分型は親の型の定義を使う）
# v0.86（docs/entry-energy-evolution-reactions-v0.86.md 6 章）: スイクンの［クリスタルボディ］（「場にいるかぎり、相手のワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。
# ねむり・マヒ・こんらんのとき、はたらかない」）。エフェクトガード・ひかりのはどうと同じ窓（効果の要素の前だけ）・同じ処理。特殊能力なので特殊状態・ガス・スタンウェーブで消える
CRYSTAL_BODY = EffectDefinition(
    "crystal_body", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_EFFECT}), BLOCKING_CONDITIONS, "now", True,
    "receiving_element", "void_effect", frozenset({DamageClass.ATTACK}), True,
)
# v0.86（6.1 節）: エンテイの［はしりさる］。はんげきと同じ窓（バトル場で相手のワザの分類のダメージを受けるときに、受けるときの特殊状態（「すでに」）で候補にし、そのワザのダメージの
# 要素のあと・ダメージ以外の効果の前に処理する。``kernel.bolt_return_on_heads``）
BOLT = EffectDefinition(
    "bolt", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "self", "bolt_return_on_heads", frozenset({DamageClass.ATTACK}), True, active_only=True,
)
# v0.86（7 章）: エンテイの「ほのおのまもり」（「次の相手の番が終わるまで、自分の控えポケモン全員は、ワザによるダメージや効果を受けない」）。バリアーと同じ窓（ダメージと効果の要素の前）。
# 効果を受けた控えポケモンが持つ持続する効果（``state.BenchProtection``）で、相手のワザだけ（``by_opponent``）。当てはめる範囲が決まらない場面は PL1（``kernel.protective_flame_scope``）
PROTECTIVE_FLAME = EffectDefinition(
    "protective_flame", Origin.PERSISTENT_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}), frozenset(), "now",
    False, "receiving_element", "void_attack", frozenset({DamageClass.ATTACK}), True,
)
# v0.117（docs/retreat-return-active-powers-v0.117.md 6 章）: ［QUICKEN］の「次の相手の番、自分の場の「アンノーン」全員は、ワザによるダメージや効果を受けない」。ほのおのまもりと同じ窓・同じ処理
# （ワザのダメージの要素・効果の要素の前に無効にする）。効果は使ったプレイヤーの記録（``TrainerTurnEffect`` の ``GROUP_ATTACK_IMMUNITY``）で、受けるポケモンは問い合わせの時点の場の今の姿の
# 名前のグループで決める（``effects.group_attack_immunities``）。説明は「相手の」と書かないが、はたらく番は次の相手の番なので、受けるのは相手のワザ
QUICKEN = EffectDefinition(
    "quicken", Origin.POWER_EFFECT, Mode.AUTOMATIC, Timing.VOID, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}), frozenset(), "now", False,
    "receiving_element", "void_attack", frozenset({DamageClass.ATTACK}), True,
)
# v0.117（7 章）: ［ときわたり］。こんじょうと同じく、相手のワザのダメージを受けるときの特殊状態（「すでに」）を写し（``ko_prevention_able``）、きぜつの判定の窓で、きぜつのかわりに
# 持ち主のコインで山札にもどる（自動的にはたらく。使うかを聞かない。``flow._time_travel``）。場所の条件はない
TIME_TRAVEL = EffectDefinition(
    "time_travel", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.KO_RETURN, frozenset({Window.DAMAGE_RECEIVING, Window.KO_CHECK}),
    BLOCKING_CONDITIONS, "on_damage", True, "self", "coin_return_to_deck", frozenset({DamageClass.ATTACK}), True,
)

# v0.87（docs/movement-damage-reactions-v0.87.md 5 章）: マチスのマルマインの［ショックボム］。はんげきと同じ窓（受けたときに候補にし、そのワザのダメージの要素のあと・ダメージ以外の
# 効果の前に処理する）。かならずはたらく（特殊状態の条件はない）。バトル場で（``active_only``）、ワザの分類のダメージ（自分のワザを含む。``by_opponent`` は偽）
SHOCK_BLAST = EffectDefinition(
    "shock_blast", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "on_damage", True, "both_actives", "power_damage_both_actives_on_tails", frozenset({DamageClass.ATTACK}), False, active_only=True,
)
# v0.87（5.2 節）: コクーンの［どくのたいえき］（v0.10 の読取記録の最新の説明。自動的にはたらく）。はんげきと同じ窓・同じ条件（相手のワザ・受けるときの特殊状態・場所を見ない）
POISON_FLUID = EffectDefinition(
    "poison_fluid", Origin.PRINTED_POWER, Mode.AUTOMATIC, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    BLOCKING_CONDITIONS, "on_damage", True, "damage_source", "poison_damage_source", frozenset({DamageClass.ATTACK}), True,
)
# v0.87（5.3 節）: ドガースの［ぶんれつ］。使うかは持ち主が決める（決定 ``SPLIT_FROM_DECK``）が、時点ははんげきと同じ窓（ダメージの要素のあと・ダメージ以外の効果の前）なので、
# 送る効果として集める（受けるときにはたらいている（特殊状態の条件はない）なら候補。使えるか（ガス・ショックアイ）は処理する時点で ``offer_stopped`` が見る）。場所・相手のワザかを問わない
SPLIT = EffectDefinition(
    "split", Origin.PRINTED_POWER, Mode.OPTIONAL, Timing.DEFER, frozenset({Window.DAMAGE_RECEIVING, Window.AFTER_DAMAGE_ELEMENTS}),
    frozenset(), "on_damage", True, "self", "split_from_deck", frozenset({DamageClass.ATTACK}), False, SPLIT_FROM_DECK,
)
# v0.87（7.1 節）: フリーザーの［オーロラヴェール］。バリアーと同じ窓（ダメージと効果の要素の前）。効果を持つのはバトル場のフリーザーで、受けるポケモンは持ち主の控え（``instances`` が
# 今の場で決める）。はたらいているか（バトル場・特殊状態・力が消えているか）は ``effects.continuous_powers`` で求める（ここでは重ねて見ない。``suppressible`` は偽）。自分のワザも守る
AURORA_VEIL = EffectDefinition(
    "aurora_veil", Origin.PRINTED_POWER, Mode.CONTINUOUS, Timing.VOID, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}), frozenset(), "now",
    False, "receiving_element", "void_attack", frozenset({DamageClass.ATTACK}),
)
# v0.87（7.2 節）: ダグトリオの［もぐる］。見えない壁と同じ窓（ダメージの要素の前だけ）。受けるポケモン自身がベンチにいるとき（``continuous_powers`` で求める）。自分のワザも
DIG_UNDER = EffectDefinition(
    "dig_under", Origin.PRINTED_POWER, Mode.CONTINUOUS, Timing.VOID, frozenset({Window.BEFORE_DAMAGE}), frozenset(), "now",
    False, "receiving_element", "void_damage", frozenset({DamageClass.ATTACK}),
)

# v0.103（docs/neutral-shield-attack-origin-v0.103.md 3 章）: ミュウの［ニュートラルシールド］（「ミュウは相手の進化ポケモンからの「ワザ」を受けない。「ねむり・マヒ・こんらん」状態の
# ときにはつかえない」）。バリアーと同じ窓（ダメージと効果の要素の前）・同じ処理（``void_attack``）。受けるのはこの特殊能力を持つポケモン自身（``instances`` は受けるポケモンの
# 特殊能力だけを集める。場のほかのミュウは守らない）。特殊能力なので特殊状態（「つかえない」。今の特殊状態）・ガス・スタンウェーブで消える。どのワザを無効にするかは発生元で決める
# （``from_evolved_opponent``。``by_opponent`` は使わない）
NEUTRAL_SHIELD = EffectDefinition(
    "neutral_shield", Origin.PRINTED_POWER, Mode.CONTINUOUS, Timing.VOID, frozenset({Window.BEFORE_DAMAGE, Window.BEFORE_EFFECT}), BLOCKING_CONDITIONS, "now",
    True, "receiving_element", "void_attack", frozenset({DamageClass.ATTACK}), from_evolved_opponent=True,
)

POWER_DEFINITIONS: tuple[tuple[type, EffectDefinition], ...] = (
    (E.AttackImmunityOnHeads, TRANSPARENCY),
    (E.CounterattackDamage, STRIKES_BACK),
    (E.CounterattackDamageWhileAsleep, RESTLESS_SLEEP),  # v0.17b（CounterattackDamage の部分型。型の並びの順は関係しない。definition_for）
    (E.PreventKnockOutOnHeads, GUTS),
    (E.ReturnToDeckOnHeadsInsteadOfKnockOut, TIME_TRAVEL),  # v0.117
    (E.ReturnToHandOnKnockOut, REBIRTH),
    (E.SuppressOtherPowers, CHEMICAL_GAS),
    (E.ConfuseDamageSourceOnHeads, DEFENSIVE_POLLEN),  # v0.42
    (E.BeamOnKnockOut, FINAL_BEAM),  # v0.61
    (E.FleeAfterAttackDamage, FLEE),  # v0.65
    (E.TakeBenchDamageInstead, BENCH_GUARD_DEFINITION),  # v0.65
    (E.DiscardAttackerEnergyOnDamage, ENERGY_DRAIN),  # v0.68
    (E.SleepDamageSourceOnHeads, FLUFFY_WOOL),  # v0.84
    (E.OpponentAttackEffectImmunity, CRYSTAL_BODY),  # v0.86
    (E.ReturnToDeckOnHeadsAfterDamage, BOLT),  # v0.86
    (E.CoinDamageBothActivesOnAttackDamage, SHOCK_BLAST),  # v0.87
    (E.PoisonDamageSourceOnAttackDamage, POISON_FLUID),  # v0.87
    (E.BenchNamedFromDeckOnAttackDamage, SPLIT),  # v0.87
    (E.EvolvedOpponentAttackImmunity, NEUTRAL_SHIELD),  # v0.103
)
PERSISTENT_DEFINITIONS: tuple[tuple[type, EffectDefinition], ...] = (
    (PreventDamage, HARDEN),
    (Retaliation, RETALIATION),
    (SecretePoison, SECRETE_POISON),  # v0.119
    (AttackBarrier, BARRIER),  # v0.31
    (AttackEffectGuard, LIGHT_PULSE),  # v0.84
    (BenchProtection, PROTECTIVE_FLAME),  # v0.86
)


@dataclass(frozen=True)
class EffectInstance:
    """場のポケモンが今持っている効果 1 つ（定義と持ち主・発生源）。状態から求め、状態に保存しない。"""

    definition: EffectDefinition
    owner: int
    pokemon_id: int
    card: int
    power_key: Any = None  # 印刷された特殊能力なら PowerKey
    power: Power | None = None  # 印刷された特殊能力のデータ（かがくへんかガスの判定に使う）
    implementation: Any = None  # v0.13 の実装（PowerEffect）か、持続する効果の値

    @property
    def name(self) -> str:
        return self.definition.name


def definition_for(implementation: Any, table: tuple[tuple[type, EffectDefinition], ...]) -> EffectDefinition | None:
    for cls in type(implementation).__mro__:
        for kind, definition in table:
            if cls is kind:
                return definition
    return None


def instances(state: GameState, owner: int, pokemon: PokemonInPlay, table=None) -> tuple[EffectInstance, ...]:
    """場のポケモン ``pokemon`` の効果（今持つ特殊能力（いちばん上のカードの。p.310。v0.49 から ``effects.powers_of``。「ばける」でのせたカードの特殊能力を含む）と、
    受けている持続する効果）。"""
    powers = POWER_DEFINITIONS if table is None else table.powers
    persistent = PERSISTENT_DEFINITIONS if table is None else table.persistent
    found = []
    for slot in E.powers_of(state, pokemon):
        implementation = slot.effect
        if implementation is None:
            continue
        effect_definition = definition_for(implementation, powers)
        if effect_definition is not None:
            if effect_definition in (CRYSTAL_BODY, NEUTRAL_SHIELD):
                # v0.86: 要素を無効にする特殊能力。``first_void`` の結果のログ（``effect_prevented`` の ``persistent_effect``・``source_card``）に、効果のもと（このポケモンのカード）を書く
                # （v0.103: ［ニュートラルシールド］も）
                implementation = PowerVoidRecord(pokemon.card, effect_definition.name, implementation)
            found.append(EffectInstance(effect_definition, owner, pokemon.pokemon_id, pokemon.card, slot.key, slot.power, implementation))
    for effect in pokemon.persistent_effects:
        effect_definition = definition_for(effect, persistent)
        if effect_definition is not None:
            found.append(EffectInstance(effect_definition, owner, pokemon.pokemon_id, pokemon.card, implementation=effect))
    # v0.56: プレイヤーに与えた期限のある効果のうち、このポケモンに今はたらくもの（見えない壁。持ち主が使ったもので、今そのポケモンが持ち主の控え）。場のポケモンに写さず、
    # 問い合わせの時点の場で決める（``effects.bench_damage_preventions``）
    for record in E.bench_damage_preventions(state, owner, pokemon):
        found.append(EffectInstance(INVISIBLE_WALL, owner, pokemon.pokemon_id, pokemon.card, implementation=record))
    # v0.80: ついているエフェクトガード（効果の登録表の実装が ``blocks_attack_effects``。カード id で分けない）
    for card in E.effect_guards(state, pokemon):
        found.append(EffectInstance(EFFECT_GUARD, owner, pokemon.pokemon_id, pokemon.card, implementation=EffectGuardRecord(card)))
    # v0.84: こおりのはしら（持ち主のバトル場のポケモンが持つ持続する効果。受けるポケモンが今、持ち主の控えなら）
    side = state.players[owner]
    if side.active is not None and side.active is not pokemon and any(b is pokemon for b in side.bench):
        for effect in side.active.persistent_effects:
            if isinstance(effect, BenchAttackDamageGuard):
                found.append(EffectInstance(ICE_PILLAR, owner, pokemon.pokemon_id, pokemon.card, implementation=effect))
    # v0.81: ついているはんげきのツメ（ポケモンのどうぐ。効果の登録表の実装の型で探す）。実装は (ついているカード, 実装)
    # v0.87: ［オーロラヴェール］（持ち主のバトル場のポケモンの常にはたらく特殊能力。受けるポケモンが今、持ち主の控えなら）と［もぐる］（受けるポケモン自身。ベンチにいるとき）。
    # はたらいているかは ``continuous_powers``（場所・特殊状態・力が消えているか）。効果のもとはその特殊能力を持つポケモンのカード（``PowerVoidRecord``）
    if any(b is pokemon for b in side.bench):
        for holder_owner, holder, key, effect in E.continuous_powers(state, (E.OwnBenchAttackImmunityWhileActive, E.BenchAttackDamageImmunity)):
            if holder_owner != owner:
                continue
            if isinstance(effect, E.OwnBenchAttackImmunityWhileActive) and holder is side.active and holder is not pokemon:
                found.append(EffectInstance(AURORA_VEIL, owner, holder.pokemon_id, holder.card, key, None, PowerVoidRecord(holder.card, AURORA_VEIL.name, effect)))
            elif isinstance(effect, E.BenchAttackDamageImmunity) and holder is pokemon:
                found.append(EffectInstance(DIG_UNDER, owner, holder.pokemon_id, holder.card, key, None, PowerVoidRecord(holder.card, DIG_UNDER.name, effect)))
    claw = E.tool_effect_of(state, pokemon, E.CounterClaw)
    if claw is not None:
        found.append(EffectInstance(COUNTER_CLAW, owner, pokemon.pokemon_id, pokemon.card, implementation=claw))
    # v0.117: ［QUICKEN］（使ったプレイヤーの記録。受けるポケモンが今、持ち主の場の「アンノーン」なら）
    for record in E.group_attack_immunities(state, owner, pokemon):
        found.append(EffectInstance(QUICKEN, owner, pokemon.pokemon_id, pokemon.card, implementation=record))
    if E.trainer_immunity(state, pokemon) is not None:
        # v0.117（docs 5 章）: ［でんせつのからだ］で「トレーナーカード」の効果を受けないポケモンには、ついているトレーナーカードの効果（エフェクトガード・はんげきのツメ）・トレーナーで
        # 与えた効果（見えない壁）は当てはまらない（コマンドの終わりにトラッシュするまでのあいだ。バトル場なので見えない壁は当たらない）
        found = [i for i in found if i.definition.origin is not Origin.TRAINER_EFFECT]
    return tuple(found)


def in_window(state: GameState, window: Window, owner: int, pokemon: PokemonInPlay, table=None) -> tuple[EffectInstance, ...]:
    """``window`` で候補になりうる効果（特殊状態・ガス・はたらく番はまだ見ない）。"""
    return tuple(i for i in instances(state, owner, pokemon, table) if window in i.definition.windows)


def blocked_by_status(instance: EffectInstance, pokemon: PokemonInPlay) -> bool:
    """今の特殊状態で、はたらかない・使えないか: ``disabled_by`` の特殊状態がある、または ``requires`` の特殊状態がない（v0.17b）。
    どくは、どの定義の ``disabled_by``・``requires`` にもない（関係しない）。"""
    names = set(pokemon.conditions.names())
    return bool(names & instance.definition.disabled_by) or not instance.definition.requires <= names


def suppressors(state: GameState, instance: EffectInstance) -> tuple[int, ...]:
    """この効果を今消している、はたらいているかがくへんかガスのポケモン（v0.8 の部品。印刷された特殊能力だけ）。"""
    if instance.definition.origin is not Origin.PRINTED_POWER or not instance.definition.suppressible:
        return ()
    return suppressors_of(state, instance.power)


def stopped(state: GameState, instance: EffectInstance) -> bool:
    """この効果（印刷された特殊能力）が今「使えず、その力も消え」ているか（v0.59）: かがくへんかガス（``suppressors``）か、まきちらせ!ベトベトガスの効果
    （``continuous.goop_gas_effects``）。印刷された特殊能力でない効果・消えない効果は False。"""
    if instance.definition.origin is not Origin.PRINTED_POWER or not instance.definition.suppressible:
        return False
    found = state.find_pokemon(instance.pokemon_id)
    if found is not None and powers_stopped(state, found[1]) is not None:
        return True  # v0.86: スタンウェーブを受けたポケモンの特殊能力（「使うことができず、その効果も消える」）
    if found is not None and E.scared_by(state, found[0], found[1]):
        return True  # v0.119: 相手の［いあつ］を受けているベイビィポケモンの特殊能力（``continuous.power_suppressed`` と同じ問い合わせ）
    # v0.87: ふしぎなガス（相手プレイヤーが与えた効果。この効果の持ち主の側だけ）
    # v0.91: オールクリアのワザを使っているあいだ。v0.92: やみのはどう（``continuous.field_powers_suppressed``）
    # v0.363: まきちらせ!ベトベトガスは、使ったあとに場に出た・進化したポケモンを除く続行規約がある（``continuous.goop_gas_stops``）
    return (goop_gas_stops(state, instance.card) or bool(attack_power_suppressions(state) or attack_field_power_suppressions(state)) or bool(suppressors_of(state, instance.power))
            or bool(E.strange_gas_effects(state, instance.owner)))


def offer_stopped(state: GameState, instance: EffectInstance, pokemon: PokemonInPlay) -> bool:
    """宣言して使う任意の効果（こんじょう・ふしちょう。``Timing.OFFER``）を ``pokemon`` が今使えないか（v0.59）: ``stopped`` か、「ショックアイ」で特殊能力を使うことが
    できない（``persistent.powers_use_prevented``。宣言して使う特殊能力の使用だけを止める。CR-CHEMICAL-GAS-USE-VS-POWER）。"""
    return stopped(state, instance) or (instance.definition.origin is Origin.PRINTED_POWER and powers_use_prevented(state, pokemon) is not None)


def active_now(state: GameState, instance: EffectInstance) -> bool:
    """持続する効果なら、はたらく番が今の番か（p.82・p.89・p.18「次の相手の番」）。印刷された特殊能力はいつも True。"""
    if instance.definition.origin is Origin.PERSISTENT_EFFECT:
        return instance.implementation.active_turn == state.turn_number
    return True


def working(state: GameState, instance: EffectInstance, pokemon: PokemonInPlay) -> bool:
    """今の時点ではたらいているか（特殊状態・ガス・はたらく番）。"""
    return not blocked_by_status(instance, pokemon) and active_now(state, instance) and not stopped(state, instance)


@dataclass(frozen=True)
class Catalog:
    """対応表（試験用に定義を差しかえるため。既定は ``DEFAULT_CATALOG``）。"""

    powers: tuple[tuple[type, EffectDefinition], ...] = POWER_DEFINITIONS
    persistent: tuple[tuple[type, EffectDefinition], ...] = PERSISTENT_DEFINITIONS

    def with_power(self, kind: type, definition: EffectDefinition) -> Catalog:
        return Catalog(((kind, definition), *self.powers), self.persistent)


DEFAULT_CATALOG = Catalog()
