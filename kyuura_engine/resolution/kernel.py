"""解決の核: 処理の枠・ダメージの要素の窓・送る効果・きぜつの原因（docs/event-model-v0.14.md 3 章・4 章）。

v0.13 の ``deal_attack_damage``・``attack_reaches``・``finish_damage_elements``・``_apply_counterattack``・``_apply_retaliation``・
``_ko_prevention_offer``・``_post_knockout_candidates`` が、それぞれ効果の種類を直接探していた処理を、次の共通の処理に置きかえます。

- 窓ごとに、場のポケモンの効果（``catalog``）から候補を集める（効果の種類で分岐しない。定義の項目で判定する）。
- 「ダメージを受けたとき」の効果は、受けた枠の送る効果の列に入れ、その枠の「ダメージの要素のあと」の窓で処理する（p.89）。
  窓を開く位置は、ワザの要素の分類から ``run_elements`` が決める（ワザの実装が呼ぶ必要がない）。
- 枠は、どの枠がどの枠を起こせるかの表（``events.SPAWNS``）で起こし、表にない連鎖は止める。
- ポケモンのダメージが HP 以上になった枠を記録し、きぜつの判定で、原因の枠が分かれていれば「同時のきぜつ」が決まらない
  場合（C18・W24・S37）として止める（効果の組み合わせごとの関数を書かない）。

状態を変える部品（ダメージの計算・コイン・特殊状態・持続する効果・ログ）は v0.13 のものをそのまま使い、ログの形と順番・乱数の
使い方は v0.13 と同じにします。
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable

from ..coins import CoinSide, flip_coins
from ..damage import ADD, HALVE_DOWN, HALVE_UP, MULTIPLY, SET, SET_IF_AT_LEAST, ZERO_IF_AT_LEAST, ZERO_IF_BELOW, DamageOrderRequired, DamageReductionRequired, step_orders
from ..damage import OPTION_AMBIGUOUS, SET_IF_AT_MOST, DamageModifier, DamageOptionRequired
from ..effects import (
    knocked_by_hp,
    calculate_with_stadium,
    stadium_coin_modifier,
    ATTACK_ELEMENTS,
    BENCH_TARGETS,
    COUNTERATTACK_TARGET_KNOCKED_OUT,
    DAMAGE_ELEMENT,
    OPPONENT_ACTIVE,
    OPPONENT_BENCH,
    RETALIATION_COIN_TAILS,
    RETALIATION_TARGET_KNOCKED_OUT,
    SELF,
    SELF_BENCH,
    AttackKey,
    DamageResult,
    EXCLUDE_DEFENDER_HELD,
    EXCLUDE_DEFENDER_SIDE,
    attack_damage_modifiers,
    counterattack_double_knockout_error,
    power_name_and_page,
    received_modifiers_log,
    received_power_damage,
    retaliation_double_knockout_error,
    TypeReadingsDiffer,
    definition_views,
    max_hp,
    same_for_type_readings,
    type_readings,
)
from ..conditions import confuse, poison, put_to_sleep
from ..decisions import KNOCK_OUT_POWER, KO_PREVENTION, REACTION_SWITCH
from ..persistent import (RETURN_IN_PLAY_TO_DECK, bench_protection, destiny_bond, effect_attack_card, expires_at_turn_start, knockout_survivals, reduced_damage_to_source,
                          reflect_shield, remove_on_damage, remove_persistent_effects, tails_damage_guard, timed_damage_guards)
from ..zones import designate_face_down, return_in_play_to_deck, shuffle_deck
from ..errors import UnsupportedError
from .. import effects as E
from ..state import GUARD_FLIPPER_OPPONENT, GUARD_SCOPE_ATTACK, RETALIATION_FIXED, KnockOutSurvival, Retaliation, TimedDamageGuard
from ..history import VOID_ATTACK_BARRIER, VOID_DAMAGE_ONLY, VOID_DODGED, VOID_EFFECT_ONLY, VOID_EVADED, VOID_FLED, VOID_IMMUNE, VOID_REFLECTED, note_received

from . import catalog as C
from .events import (
    DamageClass,
    FRAME_DAMAGE_CLASS,
    SPAWN_REFUSALS,
    SPAWNS,
    Activated,
    CandidateFound,
    DamageApplied,
    DamageEvaded,
    DamageProposal,
    DamageVoided,
    Frame,
    FrameKind,
    FrameOpened,
    FrameState,
    Incoming,
    KnockedOutRecorded,
    QuestionHit,
    Trace,
    Window,
    WindowOpened,
)
from .questions import OpenQuestion

if TYPE_CHECKING:
    from ..state import GameState, PokemonInPlay


class DryRunComplete(Exception):
    """先読みで、ワザの要素ときぜつの判定までを処理し終えた（決定は出さない）。"""


@dataclass(frozen=True)
class Deferred:
    """「ダメージを受けたとき」に候補になり、ダメージの要素のあとの窓で処理する効果（受けた枠の列に入る）。"""

    instance: C.EffectInstance
    frame: int  # ダメージを受けた枠
    received: int  # 受けたダメージ（最終ダメージ。HP で上限をつけない。こうらがえしの「同じダメージ」）


class Resolution:
    """1 つのコマンドの解決（状態に保存しない値）。

    - ``frames``: 開いた枠（id → ``FrameState``）
    - ``ko_prevention_able``: 「ダメージを受けるとき」の特殊状態の写し（こんじょう。v0.13 の ``AttackUse.ko_prevention_able``。返す効果の
      枠とも共有する）
    - ``knocked_by``: ダメージが HP 以上になった枠（場のポケモンの番号 → 枠の id）
    - ``dry_run``: 先読み（``preflight``）の中か。決定を出さず、``oracle`` が選ぶ
    - ``on_horizon``: 実際の処理が先読みの範囲（宣言からきぜつの判定まで）の終わりに来たら呼ぶ（v0.15c の ``preflight.after_real_run``）
    """

    def __init__(self, state: GameState, *, catalog: C.Catalog = C.DEFAULT_CATALOG, trace: Trace | None = None,
                 dry_run: bool = False, oracle: Any = None, on_horizon: Callable[[], None] | None = None,
                 dormant: frozenset[int] | None = None):
        self.state = state
        self.on_horizon = on_horizon
        self.catalog = catalog
        self.trace = trace if trace is not None else Trace()
        self.dry_run = dry_run
        self.oracle = oracle
        self.frames: dict[int, FrameState] = {}
        self.next_frame = 1
        self.ko_prevention_able: dict[int, bool] = {}
        self.knocked_by: dict[int, int] = {}
        # v0.31: ダメージによらず「きぜつ」するポケモン（「みちづれ」で、相手の対戦ポケモンも「きぜつ」する。場のポケモンの番号）。きぜつの判定・
        # 処理は、HP 以上のダメージのポケモンといっしょに扱う（``knocked``）
        self.forced: set[int] = set()
        # v0.100（docs/sketch-perish-song-history-v0.100.md 6 章）: ``forced`` のうち、ワザの効果で「きぜつ」させたポケモン（番号 → (ワザを使ったプレイヤー, ワザを使ったポケモンの番号)。
        # ムウマの「ほろびのうた」。``knock_out_by_effect``）。「みちづれ」で「きぜつ」するポケモンは入れない（原因の枠がない v0.31 の扱いのまま）。きぜつの原因（``ko_cause``）として
        # ［ファイナルビーム］の候補などに渡し、決定をまたぐときは続きの情報で運ぶ（``AttackRun.suspend``・``flow._finish_attack``）
        self.effect_ko: dict[int, tuple[int, int]] = {}
        # v0.46: ワザが使われた時（宣言）に「ねむり・マヒ・こんらん」状態だった、その時点の特殊状態で決める常にはたらく特殊能力（エリカのフシギソウの
        # ［くつろぐかおり］）を持つ場のポケモンの番号（``effects.status_at_attack_blocked``）。ワザの宣言で写し（``flow._attack_body``）、決定をまたぐときは
        # 続きの情報で運ぶ（``AttackRun.suspend``）。ワザの外（None）では今の特殊状態で決める
        self.attack_status: frozenset[int] | None = None
        # v0.56: このワザの中で、トレーナー「キョウ」の効果でどく状態にした場のポケモンの番号（KG1。``kernel.trainer_poison_after_damage``・``programs.Status``）
        self.trainer_poisoned: set[int] = set()
        # v0.57: このワザでクチバシティジムのコインを投げた結果（(スタジアムカード, 「おもて」か)。投げていなければ None）。ワザの宣言のあとに投げ（``flow._attack_body``）、
        # 決定をまたぐときは続きの情報の ``stadium_coin`` で運ぶ（投げ直さない）。「おもて」なら相手の対戦ポケモンへのダメージの要素に 6 段階の +10（``deal_damage``）
        self.stadium_coin: tuple[int, bool] | None = None
        # v0.368（docs/play-convention-tr77-v0.368.md）: 返すダメージの枠の窓で、送る効果を持ち主が選んだ順に処理している途中の枠（なければ None。決定をまたぐときは続きの情報の
        # 枠の値 ``returned`` で運ぶ）と、窓の途中で決定を出せるか（``programs.fire_or_suspend`` の中だけ真。v0.13 の約束の実装が処理の途中で開く窓では偽）
        self.returned: FrameState | None = None
        self.returned_reduction: tuple | None = None  # v0.575: 返すダメージのお上品攻撃の答えのあと、続きから処理する (続きの情報, 減らす量)
        self.secrete_bench: tuple | None = None  # v0.524: 「どくをだす」の控えへのダメージの［ベンチガード］の答えのあと、続きから処理する (続きの情報, 答え)
        self.window_decisions = False
        self.deferred_choice: int | None = None  # v0.285: 次に処理する送る効果を持つポケモン（決定 ``DEFERRED_ORDER`` の答え）
        self.deferred_effect: int | None = None  # v0.570: 次に処理する、そのポケモンの効果（決定 ``DEFERRED_EFFECT`` の答え。残りの違う効果の並びの位置）
        # v0.124: このワザで［わるいはどう］のコインを投げた結果（(持ち主のポケモンの番号, 追加の量 0・10・20)。投げていなければ None）。ダメージの要素で投げ（``dark_pulse_modifier``）、決定を
        # またぐときは続きの情報の ``dark_pulse`` で運ぶ（投げ直さない。同じワザの 2 つめのダメージは DP1 で止める）
        self.dark_pulse: tuple[int, int] | None = None
        # v0.88: このワザといっしょに使った特殊能力（ランターンの［すいりょくはつでん］。使ったら真）。ワザの宣言で決め（``flow._attack_body``）、決定をまたぐときは続きの情報の
        # ``attack_power`` で運ぶ。相手の対戦ポケモンへのワザのダメージの要素に 2 段階の追加（``attack_modifiers_of``）
        self.attack_power: bool = False
        # v0.277（DK1 の続行規約）: このワザの効果でトラッシュしたカードが、ついたままなら相手の対戦ポケモンへのこのワザのダメージに加えていた変更効果（(受けるポケモンの番号, 段階,
        # 加える数, トラッシュしたカード)。トラッシュする前に計算した値。``programs.DiscardTypeCardForBonus``）。規約を当てたときだけ入り、決定をまたぐときは続きの情報の
        # ``discarded_bonus`` で運ぶ。相手の対戦ポケモンへのそのワザのダメージの要素に加える（``attack_modifiers_of``）
        self.discarded_bonus: tuple[tuple[int, int, int, int], ...] = ()
        # v0.118（docs/unbounded-coins-heal-allocation-v0.118.md 5 章）: このワザといっしょに使った、自分の場のポケモンの［XXXXX］（アンノーンX。``UseAttack.with_power``）。(発生源の番号,
        # 発生源のカード, 特殊能力を印刷したカード id, 位置, 「おもて」の数（まだ投げていなければ None）)。宣言で決め、コインはワザのダメージの要素で投げる（``programs.Damage``）。
        # 決定をまたぐときは続きの情報の ``group_power`` で運ぶ。相手の対戦ポケモンへのそのワザのダメージに 2 段階か 6 段階の追加（``attack_modifiers_of``）。
        # v0.122（docs/unown-fossil-retreat-reactions-v0.122.md 3 章）: 2 つ以上の力をいっしょに使える（［ANGER］と［XXXXX］）ので、宣言の順の並び（使っていなければ空）。5 つめの値は
        # 実装ごと（「おもて」の数・数えたダメージカウンターの数・決まった量なら 0。まだ決まっていなければ None）。1 つなら続きの情報の ``group_power``、2 つ以上なら ``group_powers`` で運ぶ
        self.group_powers: tuple[tuple, ...] = ()
        # v0.61: ［ずらかる］（``effects.ReturnToDeckAtRemainingHp``）。``dormant`` はコマンドの始めに、残りHPが「10」で力が消えていた場のポケモンの番号（SC2 の比べのもと。
        # 渡さなければ、この解決を作った時点の状態から求める。コマンドの途中で作る解決（特殊能力・トレーナー・にげるのあと）は、コマンドの入口の状態から求めて渡す）。
        # ``scram_touched`` は、この解決のダメージで、力がはたらいたまま残りHPが「10」になった場のポケモンの番号（ダメージの処理のまとまりの途中で「10」を通ったか。SC1）
        # v0.458（docs/scram-power-return-v0.458.md）: ``dormant_later`` は、この解決の途中で残りHPが「10」になり、［ずらかる］を確かめた時点（``settle_scram``）で力が消えていた場のポケモンの番号
        self.dormant: frozenset[int] = E.dormant_scram(state) if dormant is None else dormant
        self.dormant_later: set[int] = set()
        self.scram_touched: set[int] = set()
        # v0.61: 決定をまたいで運んだ、HP 以上になった場のポケモンのきぜつの原因（番号 → (原因の枠のプレイヤー, ダメージを与えたポケモン, ワザの分類か)）。決定の前の
        # ``knocked_by`` の枠は残らないので、［ファイナルビーム］の候補はこれで求める（``AttackRun.suspend``・``restore``）
        self.ko_carried: dict[int, tuple[int, int, bool]] = {}
        # v0.62（docs/history-attacks-v0.62.md 2 章）: このワザの宣言したワザ（``AttackKey``。ワザの外では None）。受けた記録（``history.note_received``）の B に書く
        # （処理したワザは枠の ``attack_key``）。``flow._attack_body``・``_resume_attack`` が置く
        self.attack_declared: AttackKey | None = None
        # v0.65（docs/reactive-decisions-v0.65.md 4 章）: ［にげこむ］の候補（(持ち主, ポケモンの番号, カード id, 特殊能力の位置, 自分のワザの中の返す効果のダメージか)。``receiving`` が
        # ダメージを受けるときの特殊状態で加え、``programs.offer_flee`` がダメージの要素のあとに聞く）と、使って入れ替えたポケモン（もとのポケモンの番号 → かわりに出たポケモンの
        # 番号。このワザの残りのダメージ以外の効果をどちらにも与えない。``reaches``）。決定をまたぐときは続きの情報で運ぶ（``AttackRun.suspend``）
        self.flee_offers: list[tuple[int, int, str, int, int]] = []
        self.fled: dict[int, int] = {}
        # v0.67（docs/secret-plan-preflight-v0.67.md 4 章）: このワザの要素が対象にして、おもてにしたら「たねポケモン」でなくトラッシュした、うらのカードの場のポケモン（番号 →
        # (持ち主, 場をはなれた場のポケモン)）。このワザの残りの要素では対象がいない（ダメージ・効果を与えない。効果を決めるコインも投げない）。決定をまたぐときは続きの情報で運ぶ
        self.secret_lost: dict[int, tuple[int, PokemonInPlay, bool]] = {}  # 番号 → (持ち主, 場をはなれた場のポケモン, バトル場にいたか)
        # v0.81（docs/pokemon-tools-stadiums-v0.81.md 5 章）: ワザの分類の枠（ワザ・返す効果）のダメージ（``deal_damage``）で HP 以上になった場のポケモン（番号 → (原因の枠の
        # プレイヤー, ダメージを与えたポケモン)）。ダメージカウンターの移動・こんらん・特殊能力のダメージでは記録しない。きあいのハチマキ・学習装置の候補（きぜつの判定の窓）と、
        # きあいのハチマキの処理の時点の問い（FB1）に使う。決定をまたぐときは続きの情報で運ぶ（``AttackRun.suspend``）
        self.damage_ko: dict[int, tuple[int, int]] = {}
        # v0.203（docs/focus-band-paralysis-coin-v0.203.md）: このワザの処理の中で、きぜつの判定の窓より前にきあいのハチマキのコインを投げたポケモンの番号（``focus_band_now``）。
        # 「うら」でも、きぜつの判定の窓で投げ直さない（``focus_band_of`` が None を返す）
        self.focus_band_settled: set[int] = set()
        # v0.103（docs/neutral-shield-attack-origin-v0.103.md 4.4 節）: ワザの要素を始めるときの、枠の発生元（ワザを使ったポケモン）の今の姿が進化ポケモンか（番号 → 真偽。
        # ``note_source_form``）。その要素の中で発生元が場をはなれた（エリカのハクリューの「つれさる」は自分を山札にもどしてから相手の対戦ポケモンを評価する）あとも、続く要素の
        # 無効にする効果の判定（``source_evolved``）に要る事実だけを運ぶ（はなれたカードの uid を新しい対象として扱わない）。状態に保存しない。決定をまたいでは運ばない（運ぶ
        # 経路は今の写しにない。要るのに値がなければエンジンの未対応として止める）
        self.source_forms: dict[int, bool] = {}

    def open_frame(self, kind: FrameKind, *, parent: int | None, player: int, source_pid: int, attack_key: AttackKey) -> FrameState:
        if parent is not None:
            parent_kind = self.frames[parent].frame.kind
            if kind not in SPAWNS[parent_kind]:
                # 規定から起こらないはずの連鎖（返すダメージで返す効果など。v0.13 の S45）。回数の上限ではなく表で止める
                reason = SPAWN_REFUSALS.get((parent_kind, kind))
                raise RuntimeError(
                    f"枠 {parent_kind.value} から枠 {kind.value} は起こらないはず（events.SPAWNS。{reason + '。' if reason else ''}エンジンの不具合）"
                )
        frame = Frame(self.next_frame, kind, parent, player, source_pid, attack_key)
        self.next_frame += 1
        state = FrameState(frame)
        self.frames[frame.id] = state
        self.trace.record(FrameOpened(frame))
        return state

    def ancestors(self, frame_id: int) -> list[Frame]:
        out = []
        current: int | None = frame_id
        while current is not None:
            frame = self.frames[current].frame
            out.append(frame)
            current = frame.parent
        return out

    def horizon(self) -> None:
        """先読みの範囲の終わり（きぜつの判定の窓の候補を求めたあと。先読みはここで ``DryRunComplete``）。実際の処理だけが呼ぶ。"""
        if self.on_horizon is not None:
            self.on_horizon()

    def hidden_choice(self, alternatives, actual):
        """v0.95（docs/private-looks-deck-movement-v0.95.md 4.1 節）: ワザを使うプレイヤーが宣言の前に知らないカードで決まる値 ``actual``（見た相手の手札のトレーナーカードの枚数・
        山札の上からトラッシュしたカードの中のエネルギーカードの枚数）。``alternatives`` は、宣言の前にそのプレイヤーが知っている情報（手札の枚数・山札とサイドの中身）から
        ありうる値のすべて（同じ並び）。

        - 先読み（``dry_run``）: ``oracle`` で ``alternatives`` のすべてを試す（コイン・決定の答えと同じ台本の値）。状態の複製のカードは本当のカードのままで、この値だけを
          置きかえる（値を使う要素だけが読む）
        - 実際の処理: ``actual`` を返し、その位置を台本の値として記録する（``preflight.RecordingRandom.record_hidden``。まだ試していない値を、ほかの結果と同じに先読みで
          試す）。先読みの範囲の外（決定のあとの再開など）では記録しない
        - ありうる値が 1 つなら、台本の値を使わない（先読みと実際の処理のどちらも）

        受け付けるか・止める問いが、見えないカードの中身によらない（どの値でも当たる問いを、宣言の前に見つける）。"""
        alternatives = tuple(alternatives)
        if len(alternatives) <= 1:
            if alternatives and not self.dry_run and actual != alternatives[0]:
                raise RuntimeError(f"見えないカードで決まる値 {actual!r} が、ありうる値 {alternatives} にない（エンジンの不具合）")
            return alternatives[0] if self.dry_run and alternatives else actual
        if self.dry_run:
            return self.oracle.choose(list(alternatives))
        if actual not in alternatives:
            raise RuntimeError(f"見えないカードで決まる値 {actual!r} が、ありうる値 {alternatives} にない（エンジンの不具合）")
        record = getattr(type(self.state.rng), "record_hidden", None)
        if record is not None:
            self.state.rng.record_hidden(alternatives.index(actual), len(alternatives))
        return actual

    def question(self, key: str, detail: str = "", error=None) -> OpenQuestion:
        self.trace.record(QuestionHit(key, detail))
        return OpenQuestion(key, detail, error)


def hp_of(state: GameState, pokemon: PokemonInPlay) -> int:
    """v0.48: 今有効な最大HP（``effects.max_hp``。カードの定義の HP に、きょだいか・［ガスのからだ］を当てはめた値）。"""
    return max_hp(state, pokemon)


def type_question(res: Resolution, error: TypeReadingsDiffer, what: str) -> OpenQuestion:
    """v0.48: 色の読み方（VS1。``effects.type_readings``）で結果が変わった。問い ``shift_color_duration`` で止める（先読みが集め、宣言の前に止まる）。"""
    name = "shift_color_duration"
    for pokemon in error.pokemons:  # v0.88: 色の読み方が 2 つ以上になる理由が［せんすい］なら CE1・CE2（VS1 は［へんしょく］の問いだけ）
        cause = E.type_reading_cause(res.state, pokemon) if res.state.find_pokemon(pokemon.pokemon_id) is not None else None
        if cause in ("ce1", "ce2", "cm1"):
            name = COLOR_QUESTIONS[cause]
            break
    return res.question(name, f"{what}（ポケモン {[p.pokemon_id for p in error.pokemons]}）")


# v0.88: 色の読み方が決まらない理由の問い（``effects.type_reading_cause``・``card_color_cause``・``color_changed_cards``）。v0.90: 色マーカー（CM1）
COLOR_QUESTIONS = {"vs1": "shift_color_duration", "ce1": "color_effect_continuation", "ce2": "color_replacement_order", "ce3": "color_changed_energy_card",
                   "cm1": "color_marker_precedence"}


def track_ko(res: Resolution, fs: FrameState, pokemon: PokemonInPlay, before: int) -> None:
    """ダメージで HP 以上になったら、その枠を記録する（きぜつの原因。4 章）。v0.61: 力がはたらいている［ずらかる］のポケモンの残りHPが「10」になったら、それも記録する
    （``note_scram``。ダメージの処理のまとまりの途中で「10」を通ったかを ``settle_scram`` が見る）。"""
    hp = hp_of(res.state, pokemon)
    if before < hp <= pokemon.damage:
        res.knocked_by[pokemon.pokemon_id] = fs.frame.id
        res.trace.record(KnockedOutRecorded(pokemon.pokemon_id, fs.frame.id))
    note_scram(res, pokemon)


def note_damage_ko(res: Resolution, fs: FrameState, pokemon: PokemonInPlay, before: int) -> None:
    """v0.81: ワザの分類の枠のダメージで ``pokemon`` が HP 以上になったら、その原因（枠のプレイヤー・ダメージを与えたポケモン）を記録する（``res.damage_ko``）。"""
    if fs.frame.damage_class is DamageClass.ATTACK and before < hp_of(res.state, pokemon) <= pokemon.damage:
        res.damage_ko[pokemon.pokemon_id] = (fs.frame.player, fs.frame.source_pid)


def focus_band_of(res: Resolution, pokemon: PokemonInPlay):
    """v0.81: ``pokemon`` が相手のワザの分類のダメージで HP 以上になり（``res.damage_ko``）、きあいのハチマキ（``effects.FocusBand``）がついているなら (ついているカード, 実装)。
    なければ None。"""
    if pokemon.pokemon_id in res.focus_band_settled:
        return None  # v0.203: このワザの処理の中で、すでにコインを投げた（``focus_band_now``）
    cause = res.damage_ko.get(pokemon.pokemon_id)
    located = res.state.find_pokemon(pokemon.pokemon_id)
    if cause is None or located is None or cause[0] == located[0]:
        return None
    if E.trainer_immunity(res.state, pokemon) is not None:
        return None  # v0.117: ［でんせつのからだ］のバトル場のポケモンは、ついているトレーナーカードの効果を受けない（コマンドの終わりにトラッシュするまでのあいだ）
    return E.tool_effect_of(res.state, pokemon, E.FocusBand)


def apply_focus_band(res: Resolution, owner: int, pokemon: PokemonInPlay, attached, effect) -> bool:
    """v0.81（docs/pokemon-tools-stadiums-v0.81.md 5 章）: きあいのハチマキ。持ち主がコインを 1 枚投げ（``source="trainer"``）、「おもて」ならのっているダメージを今有効な最大HP
    − ``remaining_hp`` にして（「きぜつ」せず、残りHPは「10」。ログ ``focus_band`` の ``survived``）、このカードをトラッシュする（``reason`` ``used``）。「うら」ならそのまま
    （きぜつの処理でほかのついているカードといっしょにトラッシュする）。そのあと［ずらかる］を確かめる（残りHPが「10」になった）。「おもて」なら True。
    v0.203: きぜつの判定の窓（``flow._focus_band``）と、ワザの処理の中（``focus_band_now``）の両方から呼ぶ（v0.81 では flow の中にあった）。"""
    state = res.state
    flips = flip_coins(state, owner, 1, source="trainer", effect=state.cards[attached.card].card_id, card=attached.card, pokemon_id=pokemon.pokemon_id)
    survived = flips.results[0] is CoinSide.HEADS
    if survived:
        pokemon.damage = max(0, E.max_hp(state, pokemon) - effect.remaining_hp)
    state.add_event("focus_band", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, card=attached.card, result=flips.results[0].value,
                    survived=survived, total_damage=pokemon.damage)
    if survived:
        E.discard_attached_tool(state, pokemon, attached, E.TOOL_USED)
        settle_scram(res)
    return survived


def focus_band_now(res: Resolution, pokemon: PokemonInPlay) -> bool:
    """v0.203（docs/focus-band-paralysis-coin-v0.203.md）: 相手のワザのダメージで残りHPがなくなったきあいのハチマキのポケモンに、同じワザのあとの処理がマヒにするかを決める
    コインを投げるとき（``programs.Status.focus_band_before_paralysis_coin``）、その時点で（残りHPがなくなったとき。カード文面の「残りHPがなくなったとき、コインを投げる」に
    沿った実装解釈）きあいのハチマキのコインを投げる。どちらの面でも、このワザのきぜつの判定の窓では投げ直さない（``res.focus_band_settled``）。投げたら True。"""
    band = focus_band_of(res, pokemon)
    located = res.state.find_pokemon(pokemon.pokemon_id)
    if band is None or located is None:
        return False
    res.focus_band_settled.add(pokemon.pokemon_id)
    apply_focus_band(res, located[0], pokemon, band[0], band[1])
    return True


# v0.294（FB1 の続行規約。docs/play-convention-tr44-v0.294.md）: 止める箇所のうち、HP を変える前に止める経路。ダメージカウンター（のせたあとに確かめる）は入れない
FOCUS_BAND_ELEMENT_PATH = "attack_element_target"
FOCUS_BAND_LATER_DAMAGE_PATH = "later_damage"
FOCUS_BAND_DAMAGE_SOURCE_PATH = "damage_source_effect"


def focus_band_timing(res: Resolution, pokemon: PokemonInPlay, what: str, path: str | None = None) -> bool:
    """v0.81（FB1）: きあいのハチマキのコインを残りHPがなくなったすぐあとに投げるか、きぜつの判定の時に投げるかで結果が変わる場面（HP 以上になったあとに、同じワザの処理が
    このポケモンにダメージ・効果を与える・与えないを決める）なら止める。

    v0.294: 経路 ``path`` の FB1 の続行規約（残りHPがなくなった時点で投げる）があれば止めず、規約の記録を書いて、その時点できあいのハチマキのコインを投げる（``focus_band_now``。
    v0.203 と同じ処理。このワザのきぜつの判定の窓では投げ直さない）。投げたら True（呼ぶ側は、HP 以上かを確かめ直す）。ハチマキが当たらなければ False。"""
    if focus_band_of(res, pokemon) is None:
        return False
    from ..conventions import continuation_for_path, record_application

    lookup = None if path is None else continuation_for_path(res.state, E.FOCUS_BAND_TIMING_CODE, path)
    if lookup is None:
        raise res.question("focus_band_timing", f"ポケモン {pokemon.pokemon_id}・{what}")
    located = res.state.find_pokemon(pokemon.pokemon_id)
    record_application(res.state, lookup, player=located[0], pokemon_id=pokemon.pokemon_id)
    focus_band_now(res, pokemon)
    return True


# ---------------------------------------------------------------- 残りHPがなくなっても「きぜつ」しない効果（v0.110。docs/endure-armor-up-v0.110.md 5 章）


def knockout_survivals_of(res: Resolution, pokemon: PokemonInPlay, incoming: Incoming | None = None) -> tuple[KnockOutSurvival, ...]:
    """v0.110: ``pokemon`` が、このワザの処理の中で、はたらいている「残りHPがなくなっても「きぜつ」しない」効果（``state.KnockOutSurvival``。こらえる・こうてつか）の範囲のワザの
    ダメージで HP 以上になったなら、当てはまる効果。なければ空。

    - HP 以上になったのは、ワザの分類の枠（宣言したワザ・返す効果）のダメージ（``res.damage_ko``。``kernel.deal_damage`` が記録する）。ダメージカウンターの配置・移動・こんらん・
      特殊能力・どく・トレーナーのダメージ・最大HPの低下で HP 以上になったポケモンは記録がないので当たらない（前から HP 以上だったポケモンが、あとのダメージで記録されることもない）
    - ワザの効果で「きぜつ」するポケモン（``res.forced``。みちづれ・ほろびのうた）は、ダメージを受けていても当たらない（直接の「きぜつ」は残りHPがなくなったのではない）
    - 範囲は実際の使い手（HP 以上にした枠のプレイヤー。v0.103 の ``Incoming.player``）で決める: 「相手のワザ」（こらえる）は持ち主の相手、「ワザ」（こうてつか）は自分のワザの自分への
      ダメージ・返す効果も含む。今の番のプレイヤーでは決めない。``incoming`` を渡すと、HP 以上にした枠ではなく、そのダメージの発生元で範囲を決める（HP 以上のあとのダメージの確かめ）"""
    located = res.state.find_pokemon(pokemon.pokemon_id)
    cause = res.damage_ko.get(pokemon.pokemon_id)
    if located is None or cause is None or pokemon.pokemon_id in res.forced or not knocked_by_hp(res.state, pokemon):
        return ()
    owner = located[0]
    player = cause[0] if incoming is None else incoming.player
    return tuple(e for e in knockout_survivals(res.state, pokemon) if e.scope == GUARD_SCOPE_ATTACK or player != owner)


def knockout_survival_timing(res: Resolution, pokemon: PokemonInPlay, what: str, path: str | None = None) -> bool:
    """v0.110（KS1。``UNRESOLVED_KO_SURVIVAL_TIMING``）: 残りHPを「10」にする時点（残りHPがなくなったすぐあとか、ワザのあとのきぜつの判定か）は記録で決まらない。HP 以上になったあとに、
    同じワザの処理がこのポケモンにダメージ・ダメージカウンター・効果を与える（HP 以上なので与えない）・HP 以上かで選べるものが変わる場面では結果が変わるので、状態・乱数・ログを変える前に
    止める（先読みが宣言の前に見つける）。そのような処理のないワザでは、どちらの時点でも同じなので、きぜつの判定の窓で処理する（``flow._survive_knockouts``）。"""
    if knockout_survivals_of(res, pokemon):
        raise res.question("knockout_survival_timing", f"ポケモン {pokemon.pokemon_id}・{what}")
    # v0.117（TW1）: 同じ場面で［ときわたり］がはたらく候補なら、山札にもどる時点が同じく決まらない。v0.295: 経路 ``path`` に TW1 の続行規約があれば、ここでコインを投げて True
    return time_travel_timing(res, pokemon, what, path)


def time_travel_instance(res: Resolution, owner: int, pokemon: PokemonInPlay) -> C.EffectInstance | None:
    """v0.117: ``pokemon`` が今持つ［ときわたり］（``catalog.TIME_TRAVEL``。きぜつの判定の窓の ``Timing.KO_RETURN``）。なければ None。"""
    for instance in C.in_window(res.state, Window.KO_CHECK, owner, pokemon, res.catalog):
        if instance.definition.timing is C.Timing.KO_RETURN:
            return instance
    return None


TIME_TRAVEL_ELEMENT_PATH = "attack_element_target"


def time_travel_flipped(state, pokemon_id: int) -> bool:
    """v0.295: この番に、ポケモン ``pokemon_id`` の［ときわたり］のコインをもう投げたか（ログ ``time_travel``）。ワザの途中で投げて「うら」だったポケモンに、きぜつの判定の窓で
    投げ直さない。厳密側では、ワザの途中で投げないので、きぜつの判定の窓の 1 回だけ（今までと同じ）。"""
    for event in reversed(state.log):
        if event["turn"] != state.turn_number:
            return False
        if event["kind"] == "time_travel" and event["pokemon_id"] == pokemon_id:
            return True
    return False


def time_travel_due(res: Resolution, owner: int, pokemon: PokemonInPlay) -> C.EffectInstance | None:
    """v0.117: ``pokemon``（持ち主 ``owner``）の［ときわたり］が、このワザの処理ではたらく候補か: 相手のワザの分類の枠のダメージで HP 以上になった（``res.damage_ko`` の原因の枠の
    プレイヤーが持ち主でない。どく・ダメージカウンター・特殊能力のダメージ・ワザの効果の「きぜつ」は当たらない）・ダメージを受けたときにねむり・マヒ・こんらんでなかった（受けたときの写し
    ``ko_prevention_able``）・今、力が消えていない。当たれば効果、当たらなければ None。"""
    pid = pokemon.pokemon_id
    cause = res.damage_ko.get(pid)
    if cause is None or cause[0] == owner or pid in res.forced or pid in res.effect_ko or not knocked_by_hp(res.state, pokemon):
        return None
    if time_travel_flipped(res.state, pid):
        return None  # v0.295: ワザの途中（TW1 の続行規約）で、もう投げた
    instance = time_travel_instance(res, owner, pokemon)
    if instance is None or not res.ko_prevention_able.get(pid) or C.stopped(res.state, instance):
        return None
    return instance


def time_travel_timing(res: Resolution, pokemon: PokemonInPlay, what: str, path: str | None = None) -> bool:
    """v0.117（TW1）: ［ときわたり］で山札にもどるのが、残りHPがなくなったすぐあとか、きぜつの判定の時かは決まらない。HP 以上になったあとに同じワザの処理がこのポケモンにかかわる場面
    （KS1 と同じ呼ぶところ）では結果が変わるので止める。

    v0.295（docs/play-convention-tr45-v0.295.md）: 経路 ``path`` に TW1 の続行規約（``conventions.TIME_TRAVEL_AT_HP_ZERO_ID``）があれば止めず、きぜつの判定の窓と同じ確かめ
    （``flow.time_travel_checked``。TW2・持ち主の番・［ずらかる］は止める）のあと、規約の記録を書いて、ここでコインを投げる（``flow.time_travel_flip``）。「おもて」なら山札に
    もどり（このワザの残りの効果の対象はいない）、「うら」なら HP 以上のまま（きぜつの判定の窓で投げ直さない）。候補なら True、候補でなければ False。"""
    found = res.state.find_pokemon(pokemon.pokemon_id)
    if found is None or time_travel_due(res, found[0], pokemon) is None:
        return False
    from ..conventions import continuation_for_path, record_application
    lookup = None if path is None else continuation_for_path(res.state, E.TIME_TRAVEL_TIMING_CODE, path)
    if lookup is None:
        raise res.question("time_travel_timing", f"ポケモン {pokemon.pokemon_id}・{what}")
    if pokemon.pokemon_id in res.focus_band_settled:
        # このワザの中で、もうきあいのハチマキのコインを投げた（v0.203 のマヒのコインの場面・TR44 の規約）。どちらを先に処理するかが決まらない（きぜつの判定の窓の TW2 と同じ）
        raise res.question("time_travel_overlap", f"ポケモン {pokemon.pokemon_id}（きあいのハチマキ {pokemon.pokemon_id}）")
    from .flow import time_travel_candidates, time_travel_checked, time_travel_flip
    owner, checked, instance = time_travel_checked(res, time_travel_candidates(res))
    if checked is not pokemon:
        raise RuntimeError("［ときわたり］の候補が、確かめたポケモンと違う（候補が 1 つのときだけ続ける。エンジンの不具合）")
    record_application(res.state, lookup, player=owner, pokemon_id=pokemon.pokemon_id)
    was_active = res.state.players[owner].active is pokemon
    if time_travel_flip(res, owner, pokemon, instance):
        # v0.411（docs/time-travel-decision-v0.411.md）: 山札にもどったので、このワザの残りの要素では対象がいない。残りの要素が決定を待つあいだも覚えておく（［はしりさる］と同じ。v0.325）
        res.secret_lost[pokemon.pokemon_id] = (owner, pokemon, was_active)
    return True


def knockout_survival_after_damage(res: Resolution, fs: FrameState, pokemon: PokemonInPlay) -> None:
    """v0.110: すでにこのワザで HP 以上になった ``pokemon`` が、さらにワザの分類のダメージを受ける。そのダメージも、HP 以上にした効果のどれにも当てはまるなら、どちらの時点でも最後の
    残りHPは「10」で結果は同じ（ダメージは受けたまま。効果は 1 回で消えない）なので止めない。当てはまらない効果があれば、すぐあとの読み方では残りHP 10 のポケモンがそのダメージで
    「きぜつ」しうるので KS1。"""
    effects = knockout_survivals_of(res, pokemon)
    if effects and set(effects) != set(knockout_survivals_of(res, pokemon, incoming_of(fs))):
        raise res.question("knockout_survival_timing", f"ポケモン {pokemon.pokemon_id}・HP 以上になったあとに範囲の違うダメージを受ける")
    time_travel_timing(res, pokemon, "HP 以上になったあとにさらにダメージを受ける")  # v0.117（TW1）


def knockout_survival_candidates(res: Resolution) -> list[tuple[int, PokemonInPlay, tuple[KnockOutSurvival, ...]]]:
    """v0.110: きぜつの判定の窓で、残りHPがなくなっても「きぜつ」しない効果がはたらく候補 (持ち主, ポケモン, 当てはまる効果)（``knockout_survivals_of``）。番の順（解決の ``knocked``）。"""
    found = []
    for owner, pokemon in knocked(res):
        effects = knockout_survivals_of(res, pokemon)
        if effects:
            found.append((owner, pokemon, effects))
            res.trace.record(CandidateFound(Window.KO_CHECK, "knockout_survival", pokemon.pokemon_id, None))
    return found


def survived_damage(state: GameState, pokemon: PokemonInPlay, remaining: int) -> int:
    """残りHPを ``remaining`` にするときの、のっているダメージ（今有効な最大HP。v0.48。こんじょう・きあいのハチマキと同じ値）。"""
    return max(0, E.max_hp(state, pokemon) - remaining)


def survive_knockout(res: Resolution, owner: int, pokemon: PokemonInPlay, effects: tuple[KnockOutSurvival, ...]) -> None:
    """v0.110: 残りHPがなくなった ``pokemon`` を「きぜつ」させず、のっているダメージを今有効な最大HP − 残りHP（10）にする（ログ ``knockout_survived``）。きぜつの原因の記録を消す。止める場面は、
    呼ぶ側が先に確かめる。v0.332: きぜつの判定の窓（``flow._survive_knockouts``）と、ワザの途中の続行規約（``knockout_survival_now``）の両方から呼ぶ（v0.331 までは flow の中にあった）。"""
    state = res.state
    pid = pokemon.pokemon_id
    attacker, attacker_pid = res.damage_ko[pid]
    remaining = effects[0].remaining_hp
    before = pokemon.damage
    pokemon.damage = survived_damage(state, pokemon, remaining)
    state.add_event("knockout_survived", player=owner, pokemon=pokemon.card, pokemon_id=pid, persistent_effect=KnockOutSurvival.kind,
                    created_turns=tuple(e.created_turn for e in effects), scopes=tuple(e.scope for e in effects), attacker=attacker, attacker_pokemon_id=attacker_pid,
                    damage_before=before, total_damage=pokemon.damage, remaining_hp=remaining)
    for record in (res.knocked_by, res.damage_ko, res.ko_carried):
        record.pop(pid, None)


KO_SURVIVAL_ELEMENT_PATH = "attack_element_target"  # v0.332: KS1 の続行規約の経路（HP 以上になったポケモンが、同じワザの要素の対象になる）


def knockout_survival_now(res: Resolution, pokemon: PokemonInPlay) -> bool:
    """v0.332（docs/play-convention-tr53-v0.332.md。決定用の一覧の H9）: ワザの要素が、このワザで HP 以上になった ``pokemon`` に当たる前に、「きぜつ」しない効果（こらえる・こうてつか）が
    はたらくか。経路 ``attack_element_target`` の KS1 の続行規約があれば、規約を当てた記録を書いて、その時点で残りHPを「10」にし、真（要素の対象になる）。規約がなければ偽（呼ぶ側が
    今までどおり止める）。同じきぜつの判定の効果がかかわる場面は KS2、［ときわたり］もはたらくなら TW2、［ずらかる］を持つなら KS1 で、状態を変える前に止める（きぜつの判定の窓と同じ）。"""
    effects = knockout_survivals_of(res, pokemon)
    if not effects:
        return False
    from ..conventions import continuation_for_path, record_application
    from .questions import QUESTIONS

    state = res.state
    lookup = continuation_for_path(state, QUESTIONS["knockout_survival_timing"].code, KO_SURVIVAL_ELEMENT_PATH)
    if lookup is None:
        return False
    owner = state.find_pokemon(pokemon.pokemon_id)[0]
    knockout_survival_overlap(res, [(owner, pokemon, effects)])
    if pokemon.pokemon_id in res.focus_band_settled:
        raise res.question("knockout_survival_overlap", f"ポケモン {pokemon.pokemon_id}（きあいのハチマキのコインを投げた）")
    if time_travel_due(res, owner, pokemon) is not None:
        raise res.question("time_travel_overlap", f"ポケモン {pokemon.pokemon_id}（「きぜつ」しない効果）")
    if any(p is pokemon for _, p, _ in E.scram_slots(state)):
        raise res.question("knockout_survival_timing", f"ポケモン {pokemon.pokemon_id}・残りHP「10」ではたらく［ずらかる］")
    record_application(state, lookup, player=owner, pokemon_id=pokemon.pokemon_id)
    survive_knockout(res, owner, pokemon, effects)
    return True


def ko_prevention_overlaps(res: Resolution, pokemon: PokemonInPlay) -> bool:
    """v0.383（docs/play-convention-tr89-v0.383.md）: ［こんじょう］を使えるポケモン ``pokemon`` に、同じきぜつの判定ではたらくほかの効果（「きぜつ」しない効果・［ファイナルビーム］・きあいのハチマキ・
    学習装置・みちづれ・［ときわたり］・［ずらかる］）もかかわるか。かかわれば、［こんじょう］をワザの途中で使う続行規約は当てない（順番を決めていない）。解決の記録を残さず、状態を変えない。"""
    pid, state = pokemon.pokemon_id, res.state
    target = state.players[state.current_player].active
    return bool(knockout_survivals_of(res, pokemon) or any(o[1].pokemon_id == pid for o in focus_band_offers(res, record=False))
                or any(b[1].pokemon_id == pid or b[3] == pid for b in knock_out_power_offers(res, record=False)) or any(e[1].pokemon_id == pid for e in exp_all_offers(res, record=False))
                or destiny_bond(state, pokemon) is not None or (target is not None and target.pokemon_id == pid)
                or time_travel_due(res, state.find_pokemon(pid)[0], pokemon) is not None or any(p is pokemon for _, p, _ in E.scram_slots(state)))


def knockout_survival_overlap(res: Resolution, candidates) -> None:
    """v0.110（KS2。``UNRESOLVED_KO_SURVIVAL_OVERLAP``）: 「きぜつ」しない効果の候補のポケモンが、同じきぜつの判定ではたらく効果（こんじょう・［ファイナルビーム］（持つ・ダメージを与える
    相手）・きあいのハチマキ・学習装置（「きぜつ」する対戦ポケモン）・みちづれ（持つ・「きぜつ」させる相手））にもかかわるなら、残りHPを「10」にする時点（残りHPがなくなったすぐあとなら、
    ほかの効果ははたらかない）と、きぜつの判定の中の順番が記録で決まらず、結果（コイン・決定・どうぐ・「きぜつ」）が変わるので、状態・乱数・ログを変える前に止める。候補を求めるのに解決の
    記録を残さない（``record=False``）。かかわらない別のポケモンの効果とは、コインも決定もない「きぜつ」しない効果の順番で結果が変わらないので止めない。"""
    ids = {pokemon.pokemon_id for _, pokemon, _ in candidates}
    if not ids:
        return
    involved = [f"こんじょう {o[1].pokemon_id}" for o in ko_prevention_offers(res, record=False) if o[1].pokemon_id in ids]
    involved += [f"ファイナルビーム {b[1].pokemon_id}" for b in knock_out_power_offers(res, record=False) if b[1].pokemon_id in ids or b[3] in ids]
    involved += [f"きあいのハチマキ {b[1].pokemon_id}" for b in focus_band_offers(res, record=False) if b[1].pokemon_id in ids]
    involved += [f"学習装置 {e[1].pokemon_id}" for e in exp_all_offers(res, record=False) if e[1].pokemon_id in ids]
    state = res.state
    target = state.players[state.current_player].active
    bonds = [pokemon for owner, pokemon in knocked(res) if owner != state.current_player and destiny_bond(state, pokemon) is not None]
    if bonds and target is not None and (target.pokemon_id in ids or any(p.pokemon_id in ids for p in bonds)):
        involved.append(f"みちづれ {[p.pokemon_id for p in bonds]} → {target.pokemon_id}")
    if involved:
        raise res.question("knockout_survival_overlap", f"ポケモン {sorted(ids)}（{'・'.join(involved)}）")


# ---------------------------------------------------------------- ［ずらかる］（v0.61。docs/reactive-powers-trainer-damage-v0.61.md 4 章）


def note_scram(res: Resolution, pokemon: PokemonInPlay) -> None:
    """ダメージ・ダメージカウンターでのっている数が変わった ``pokemon`` が、力がはたらいている［ずらかる］を持ち、残りHPがちょうど「10」なら記録する（v0.61）。"""
    state = res.state
    for slot in E.powers_of(state, pokemon):
        if isinstance(slot.effect, E.ReturnToDeckAtRemainingHp) and E.scram_due(state, pokemon, slot) and E.scram_working(state, pokemon, slot):
            res.scram_touched.add(pokemon.pokemon_id)


SCRAM_COMMAND_CASE = "command"  # v0.326: SC1 の続行規約の事例（コマンドの処理の中。ポケモンチェックの中の事例ではない）


SCRAM_TOGETHER_PATH = "together"  # v0.394: 同じ規約の、1 つのワザで 2 匹以上が同時にもどる経路


def scram_command_lookup(state: GameState, *, together: bool = False):
    """SC1 の事例 ``command`` の続行規約（v0.326）。``together``（v0.394。docs/play-convention-tr98-v0.394.md。決定用の一覧の L3）なら、2 匹以上が同時にもどる経路を持つ規約だけ。なければ None。
    状態を変えない。"""
    from ..conventions import DEFAULT_REGISTRY, continuation_for

    lookup = continuation_for(state, E.SCRAM_TIMING_CODE, SCRAM_COMMAND_CASE)
    if lookup is None or not together:
        return lookup
    return lookup if SCRAM_TOGETHER_PATH in DEFAULT_REGISTRY.conventions[lookup.convention].content.get("paths", ()) else None


def settle_scram(res: Resolution, *, rest: tuple | None = None, attack: tuple[int, str] | None = None) -> list[int]:
    """［ずらかる］を確かめる決まった時点（v0.61）: 残りHPがちょうど「10」で力がはたらいている場のポケモンを、山札にもどす（``fire_scram``）。もどした番号を返す。

    呼ぶ時点: ワザの処理のダメージの要素のまとまりのあと・ダメージ以外の要素のあと（``programs.run_elements``）・きぜつの判定の窓の始め（``flow._finish_attack``）・
    ［ファイナルビーム］のダメージのあと・特殊能力・エネルギー・トレーナー・にげる・ポケモンチェックのどくのあと。

    - 決まった時点のあいだに残りHPが「10」を通って変わった（「10」になったあと、同じまとまりでさらにダメージを受けた）なら、はたらく時点で結果が変わるので SC1
    - コマンドの始めに残りHPが「10」で力が消えていて、今もどった（``res.dormant``）なら SC2。v0.458: 前の時点で残りHPが「10」になっていて力が消えていた（``res.dormant_later``）なら、
      同じ解決の中で力がもどっても同じ（続行規約があれば、ここで記録を書いてはたらかせない）
    - ワザの途中（``rest`` がワザの残りの要素）なら、残りの要素がどれもポケモンによらないもの（``independent_of_pokemon``。スタジアムのトラッシュ）でなければ SC1。2 匹以上が
      同時にもどるなら、山札を切る順番が決まらないので SC1
    - v0.326（docs/play-convention-tr48-v0.326.md。決定用の一覧の H7）: ワザの途中でもどるのが、ワザを使ったプレイヤーの相手のポケモン 1 匹だけで、事例 ``command`` の続行規約があれば、
      規約を当てた記録を書いて、その時点でもどす。残りの要素では、そのポケモンは対象がいない扱い（``res.secret_lost``。効果を与えず、それを決めるコインも投げない。新しく出る
      ポケモンにも当てない）。自分への要素は今までどおり処理する。``attack`` は（ワザを使ったプレイヤー, ワザ）
    """
    state = res.state
    touched, res.scram_touched = res.scram_touched, set()
    due = []
    for owner, pokemon, slot in E.scram_slots(state):
        if not E.scram_due(state, pokemon, slot):
            if pokemon.pokemon_id in touched:
                raise res.question("scram_timing", f"ポケモン {pokemon.pokemon_id} の残りHPが「10」を通って変わった")
            res.dormant_later.discard(pokemon.pokemon_id)
            continue
        if not E.scram_working(state, pokemon, slot):
            res.dormant_later.add(pokemon.pokemon_id)
            continue
        if pokemon.pokemon_id in res.dormant and pokemon.pokemon_id not in touched and E.scram_restored_lookup(state) is not None:
            continue  # v0.354（SC2 の続行規約）: 力がもどっても、はたらかせない（記録はコマンドの終わりに書く）
        if pokemon.pokemon_id in res.dormant:
            raise res.question("scram_power_restored", f"ポケモン {pokemon.pokemon_id}")
        from ..conventions import record_application
        from ..persistent import leave_lock

        if pokemon.pokemon_id in res.dormant_later and pokemon.pokemon_id not in touched:
            restored = E.scram_restored_lookup(state)
            if restored is None:
                raise res.question("scram_power_restored", f"ポケモン {pokemon.pokemon_id}")
            record_application(state, restored, player=owner, pokemon_id=pokemon.pokemon_id, amount=pokemon.damage)
            continue
        if leave_lock(state, owner, pokemon) is not None:
            # v0.93（AL3）: 「バトル場をはなれられない」効果を受けたバトル場のポケモンは、山札にもどれない。もどれないまま、あとではたらくのかが決まらない
            # v0.419（docs/play-convention-tr113-v0.419.md）: 続行規約があれば、記録を書いてはたらかせない（残りHPが変わらないあいだ、あとからもはたらかない。``effects.scram_passed``）
            lookup = E.leave_lock_scram_lookup(state)
            if lookup is None:
                raise res.question("leave_lock_scram", f"ポケモン {pokemon.pokemon_id}")
            record_application(state, lookup, player=owner, pokemon_id=pokemon.pokemon_id, amount=pokemon.damage)
            continue
        due.append((owner, pokemon, slot))
    if not due:
        return []
    remaining = bool(rest) and not all(getattr(element, "independent_of_pokemon", False) for element in rest)
    if len(due) > 1:
        # v0.394（docs/play-convention-tr98-v0.394.md。決定用の一覧の L3）: 1 つのワザのダメージで 2 匹以上が同時にもどるなら、続行規約があれば、すべてもどしてから、持ち主ごとに山札を 1 回切る。
        # ワザの残りの要素があるのは、どれもワザを使ったプレイヤーの相手のポケモンのときだけ（v0.326 と同じ。残りの要素では対象がいない扱い）
        lookup = scram_command_lookup(state, together=True) if attack is not None and not (remaining and any(owner == attack[0] for owner, _, _ in due)) else None
        if lookup is None:
            raise res.question("scram_timing", f"ポケモン {[p.pokemon_id for _, p, _ in due]} が同時にもどる")
        from ..conventions import record_application

        for owner, pokemon, slot in due:
            record_application(state, lookup, player=owner, pokemon_id=pokemon.pokemon_id, source=attack[1])
            if remaining:
                res.secret_lost[pokemon.pokemon_id] = (owner, pokemon, state.players[owner].active is pokemon)
            fire_scram(res, owner, pokemon, slot, shuffle=False)
        if not res.dry_run:
            for owner, key in {owner: str(slot.key) for owner, _, slot in due}.items():
                shuffle_deck(state, owner, power=key)
        return [pokemon.pokemon_id for _, pokemon, _ in due]
    if remaining:
        from ..conventions import record_application

        owner, pokemon, _ = due[0]
        lookup = scram_command_lookup(state) if attack is not None and owner != attack[0] else None
        if lookup is None:
            raise res.question("scram_timing", f"ポケモン {pokemon.pokemon_id}・ワザの残りの要素 {[type(e).__name__ for e in rest]}")
        record_application(state, lookup, player=owner, pokemon_id=pokemon.pokemon_id, source=attack[1])
        res.secret_lost[pokemon.pokemon_id] = (owner, pokemon, state.players[owner].active is pokemon)
    for owner, pokemon, slot in due:
        fire_scram(res, owner, pokemon, slot)
    return [pokemon.pokemon_id for _, pokemon, _ in due]


def fire_scram(res: Resolution, owner: int, pokemon: PokemonInPlay, slot, *, shuffle: bool = True) -> None:
    """［ずらかる］がはたらく（v0.61）: ログ ``scram`` → 場のポケモンを山札にもどす（``zones.return_in_play_to_deck``。出どころ ``power``）→ 持続する効果を消す → 山札を切る
    （先読みでは切らない）。きぜつではない。``shuffle`` が偽なら、呼ぶ側がまとめて切る（v0.394）。"""
    state = res.state
    key = str(slot.key)
    res.trace.record(Activated(Window.KO_CHECK, "scram", pokemon.pokemon_id, None))
    state.add_event("scram", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, power=key, remaining_hp=slot.effect.remaining_hp)
    return_in_play_to_deck(state, owner, pokemon, power=key)
    remove_persistent_effects(state, owner, pokemon, RETURN_IN_PLAY_TO_DECK)
    if shuffle and not res.dry_run:
        shuffle_deck(state, owner, power=key)


def record_scram_back(res: Resolution, before: GameState | None) -> None:
    """v0.458（docs/scram-power-return-v0.458.md）: ``before``（きぜつの処理・ポケモンチェックの 3・4 の前の状態。なければ何もしない）で残りHPが「10」で力が消えていた［ずらかる］の力がもどったら、
    SC2 の続行規約の記録を書く（はたらかせない）。コマンドの始めから「10」だったポケモン（``res.dormant``）の記録は、今までどおりコマンドの終わりに書く（``engine``）。規約がなければ、
    もどる前に止めている（``scram_restored_question``・``procedures._recovery_stop``）ので、何もしない。"""
    from ..conventions import record_application

    lookup = None if before is None else E.scram_restored_lookup(res.state)
    if lookup is None:
        return
    for owner, pokemon in E.scram_powers_back(before, res.state):
        if pokemon.pokemon_id not in res.dormant:
            record_application(res.state, lookup, player=owner, pokemon_id=pokemon.pokemon_id, amount=pokemon.damage)


def scram_restored_question(res: Resolution, gone) -> None:
    """きぜつの処理でかがくへんかガスの発生源が場をはなれると、残りHPが「10」で力が消えていた［ずらかる］の力がもどるなら SC2（v0.61。きぜつの判定の窓で、きぜつの処理の
    前に確かめる。先読みの範囲の中）。"""
    # v0.144: 判定は ``effects.scram_restored_by_leaving``（ポケモンチェックのダメージの前の確かめと同じ）。まきちらせ!ベトベトガスなどの抑止はきぜつで消えないので見ない
    restored = E.scram_restored_by_leaving(res.state, {pokemon.pokemon_id for _, pokemon in gone})
    if restored is not None:
        pid, sources = restored
        raise res.question("scram_power_restored", f"ポケモン {pid}（かがくへんかガスのポケモン {sources} がきぜつする）")


# ---------------------------------------------------------------- ダメージの要素（窓: 適用の前 → 受けるとき → 適用 → 受けたとき）


def first_void(res: Resolution, incoming: Incoming, owner: int, pokemon: PokemonInPlay, window: Window = Window.BEFORE_DAMAGE, *,
               held_by_receiver: bool = True) -> C.EffectInstance | None:
    """受けるポケモンのダメージの要素を無効にする効果（「ダメージを受けない」状態。かたまる）のうち、今はたらいているもの。v0.31: ``window`` に
    ``Window.BEFORE_EFFECT`` を渡すと、効果の要素を無効にする効果（「ワザをうけない」状態。バリアー）。

    v0.60: ``held_by_receiver`` が False なら、受けるポケモン自身が持っている効果（持続する効果・特殊能力）は除く（タケシのサンドパンの「スピードスター」。トレーナーの
    効果（見えない壁。プレイヤーの記録）は受けるポケモンの持っている効果ではないので残す）。

    v0.86: 「ほのおのまもり」（``BenchProtection``）を当てはめる範囲が決まらない場面（PL1）は、ここで問いにする（``protective_flame_scope``）。

    v0.103（docs/neutral-shield-attack-origin-v0.103.md 4 章）: ``incoming`` は受ける要素の発生元（``events.Incoming``。省略できない。実際の使い手・発生元の個体・処理の分類・
    処理したワザ）。発生元で無効にするかが決まる効果（相手の進化ポケモンからのワザだけを受けない［ニュートラルシールド］。``EffectDefinition.from_evolved_opponent``）は、
    はたらいているときに ``from_evolved_opponent`` で判定する。ほかの効果の判定は v0.102 までと同じ（エフェクトガードなどの「相手の」は今の番のプレイヤーで判定したまま）。"""
    protective_flame_scope(res, owner, pokemon)
    for instance in C.in_window(res.state, window, owner, pokemon, res.catalog):
        if not held_by_receiver and instance.definition.origin not in (C.Origin.TRAINER_EFFECT, C.Origin.POWER_EFFECT) and instance.pokemon_id == pokemon.pokemon_id:
            continue
        if instance.definition.by_opponent and instance.definition.timing is C.Timing.VOID and owner == res.state.current_player:
            continue  # v0.80: 「相手のワザによる」（エフェクトガード）。受けるポケモンの持ち主のワザ（自分のワザの自分への効果）には当てはめない
        if instance.definition.timing is C.Timing.VOID and C.working(res.state, instance, pokemon):
            if instance.definition.from_evolved_opponent and not from_evolved_opponent(res, incoming, owner):
                continue  # v0.103: 発生元が相手の進化ポケモンのワザでない（自分のワザ・たねポケモン・特殊能力・こんらん）
            if instance.definition is C.QUICKEN:
                stopped = E.quicken_suppressed_question(res.state, instance.implementation)  # v0.117（QK1）
                if stopped is not None:
                    raise res.question("quicken_suppressed", f"ポケモン {pokemon.pokemon_id}・{stopped}")
            return instance
    return None


def from_evolved_opponent(res: Resolution, incoming: Incoming, owner: int) -> bool:
    """v0.103: 受ける要素の発生元 ``incoming`` が、持ち主 ``owner`` の相手の進化ポケモンからのワザか（［ニュートラルシールド］の「相手の進化ポケモンからの「ワザ」」）。

    - ワザの分類（``DamageClass.ATTACK``。宣言したワザ・返す効果。p.321 の「ワザによるダメージ」と同じ既存の分類）だけ。特殊能力のダメージ・こんらんは、発生元が進化ポケモンでもワザに
      しない（親の枠がワザでも、子の分類で決める）
    - 相手: 実際の使い手（``incoming.player``）が ``owner`` でない（今の番のプレイヤーで決めない。返す効果の使い手は番でないプレイヤー）
    - 進化ポケモン: 発生元の個体の、その時点の今の姿（``effects.form_def``。v0.49。［へんしん］・「ばける」を含む）が 1 進化・2 進化のポケモン（``CardDefinition.is_evolution_pokemon``）。
      処理しているワザを印刷したカード（借りたワザの ``AttackKey.card_id``）・名前・進化の重なりの長さでは決めない（``source_evolved``）。v0.114: ベイビィポケモンから進化したたねポケモンも
      場にいるかぎり進化ポケモン（``effects.is_evolution_in_play``。印刷の段階ではなく場の分類。GR-2000-P315-EVOLVED-BABY・CR-NEUTRAL-SHIELD-EVOLVED-BABY）。進化していないベイビィポケモンは
      進化ポケモンではない"""
    if incoming.damage_class is not DamageClass.ATTACK or incoming.player == owner:
        return False
    return source_evolved(res, incoming)


SOURCE_LEFT_CODE = "UNSUPPORTED_ATTACK_SOURCE_LEFT_PLAY"
SOURCE_LEFT_REASON = (
    "ワザを使ったポケモンがワザの途中で場をはなれ、続く要素の無効にする効果（［ニュートラルシールド］）の判定に要る、はなれる前の今の姿（進化ポケモンか）の記録がない"
    "（エンジンの情報の不足。ワザの要素を始めるときに記録し、決定をまたいでは運ばない。研究上の未解決ではない）"
)


def source_evolved(res: Resolution, incoming: Incoming) -> bool:
    """v0.103: 発生元の個体の今の姿が進化ポケモンか。場にいれば、その時点の場から求める（宣言の前の場で固定しない。途中で進化・退化・［へんしん］が変われば、その時点の姿）。この解決の
    ワザの中で場をはなれていれば、要素を始めたときの記録（``Resolution.source_forms``。``note_source_form``）。記録もなければエンジンの未対応（``SOURCE_LEFT_CODE``。推測しない）。"""
    state = res.state
    found = state.find_pokemon(incoming.source_pid)
    if found is not None:
        if found[0] != incoming.player:
            raise RuntimeError(f"発生元のポケモン {incoming.source_pid} の持ち主 {found[0]} が、使い手 {incoming.player} と違う（エンジンの不具合）")
        return E.is_evolution_in_play(state, found[1])  # v0.114: 場の進化ポケモン（ベイビィから進化したたねポケモンをふくむ。GR-2000-P315-EVOLVED-BABY・CR-NEUTRAL-SHIELD-EVOLVED-BABY）
    recorded = res.source_forms.get(incoming.source_pid)
    if recorded is None:
        raise UnsupportedError(SOURCE_LEFT_CODE, f"ポケモン {incoming.source_pid}・ワザ {incoming.attack_key}: {SOURCE_LEFT_REASON}")
    return recorded


def note_source_form(res: Resolution, frame: Frame) -> None:
    """v0.103: ワザの要素を始めるとき（``programs.run_elements``）、枠の発生元が場にいれば、その今の姿が進化ポケモンかを記録する（``Resolution.source_forms``。状態を変えない）。"""
    found = res.state.find_pokemon(frame.source_pid)
    if found is not None and found[0] == frame.player:
        res.source_forms[frame.source_pid] = E.is_evolution_in_play(res.state, found[1])  # v0.114: 場の分類（source_evolved と同じ問い合わせ）


def incoming_of(fs: FrameState) -> Incoming:
    """v0.103: 開いた枠 ``fs`` の発生元（``events.Incoming.of``）。"""
    return Incoming.of(fs.frame)


def void_source_log(void: C.EffectInstance, incoming: Incoming) -> dict[str, Any]:
    """v0.103: 発生元で無効にするかが決まる効果（［ニュートラルシールド］）が無効にしたときだけ、ログ ``damage_prevented``・``effect_prevented`` に加える発生元（実際の使い手・
    個体）。ほかの効果のログの形は v0.102 までと同じ（書かない）。監査はこれをログから組み立てた場の発生元・今の姿と独立に照らす。"""
    if not void.definition.from_evolved_opponent:
        return {}
    return {"attacker": incoming.player, "attacker_pokemon_id": incoming.source_pid}


def protective_flame_scope(res: Resolution, owner: int, pokemon: PokemonInPlay) -> None:
    """v0.86（PL1）: 相手のワザの要素が持ち主 ``owner`` のポケモン ``pokemon`` に来るとき、「ほのおのまもり」の効果（``BenchProtection``）を当てはめるかが決まらない場面なら問いにする:
    効果を受けたポケモンが今バトル場にいる・効果を受けていない控えポケモンが、持ち主のほかのポケモンが効果を受けている間にワザを受ける。自分のワザには当てはめない（相手のワザだけ）。"""
    state = res.state
    if owner == state.current_player:
        return
    side = state.players[owner]
    holders = [p for p in side.in_play() if bench_protection(state, p) is not None]
    if not holders:
        return
    if side.active is pokemon and bench_protection(state, pokemon) is not None:
        raise res.question("protective_flame_scope", f"効果を受けたポケモン {pokemon.pokemon_id} がバトル場にいる")
    if side.active is not pokemon and bench_protection(state, pokemon) is None:
        raise res.question("protective_flame_scope", f"効果を受けていない控えポケモン {pokemon.pokemon_id}（効果を受けたポケモン {[p.pokemon_id for p in holders]}）")


def note_receipt(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, **what) -> None:
    """v0.62: 相手のワザの要素が ``pokemon`` を対象にしたことを、受けた記録（``history.note_received``）に加える。ワザの枠（``FrameKind.ATTACK``）だけ（こんらんの枠・
    返す効果の枠は記録しない）。"""
    frame = fs.frame
    if frame.kind is not FrameKind.ATTACK or res.attack_declared is None:
        return
    note_received(res.state, attacker_player=frame.player, source=frame.source_pid, declared=res.attack_declared, processed=frame.attack_key,
                  owner=owner, pokemon=pokemon, **what)


def _void_reason(res: Resolution, incoming: Incoming, owner: int, pokemon: PokemonInPlay) -> str:
    """v0.62: ダメージの要素を無効にした効果が、効果の要素も無効にする効果（「ワザをうけない」）か、ダメージだけを無効にする効果か。v0.103: 無効にした判定と同じ発生元 ``incoming``
    で引き直す（［ニュートラルシールド］で受けなかったワザを、ダメージだけの無効と取り違えない）。"""
    # v0.80: ダメージの要素を無効にした効果そのものが、効果の要素も無効にするか（エフェクトガードは効果の要素だけを無効にするので、「ダメージを受けない」状態と重なっても
    # ダメージだけの無効のまま）
    void = first_void(res, incoming, owner, pokemon)
    return VOID_ATTACK_BARRIER if void is not None and Window.BEFORE_EFFECT in void.definition.windows else VOID_DAMAGE_ONLY


def lost_pokemon(res: Resolution, owner: int, pokemon_id: int | None = None) -> PokemonInPlay | None:
    """v0.67: このワザで、おもてにしてトラッシュした持ち主 ``owner`` のうらのカードの場のポケモン（``pokemon_id`` を省けば、持ち主のバトル場にいたもの）。なければ None。"""
    for pid, (side, pokemon, was_active) in res.secret_lost.items():
        if side == owner and (pid == pokemon_id or (pokemon_id is None and was_active)):
            return pokemon
    return None


def designate(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, cause: str) -> PokemonInPlay | None:
    """v0.67: ワザの要素がダメージ・効果を与える場のポケモン ``pokemon`` がうらのカード（マチスの秘策）なら、その前におもてにする（``zones.designate_face_down``）。
    本当のカードが「たねポケモン」なら同じポケモンを返し、そうでなければトラッシュして ``res.secret_lost`` に加え None を返す（このワザの残りの要素では対象がいない）。
    うらでなければそのまま返す。"""
    if pokemon.pokemon_id in res.secret_lost:
        return None
    state = res.state
    if not state.is_face_down(pokemon):
        return pokemon
    was_active = state.players[owner].active is pokemon
    revealed = designate_face_down(state, owner, pokemon, by_player=fs.frame.player, cause=cause, can_lose=True)
    if revealed is None:
        res.secret_lost[pokemon.pokemon_id] = (owner, pokemon, was_active)
    return revealed


def receiver_of(res: Resolution, fs: FrameState, target: str, pokemon_id: int | None = None) -> tuple[int, PokemonInPlay]:
    state = res.state
    if target == OPPONENT_ACTIVE:
        active = state.players[1 - fs.frame.player].active
        if active is None and res.secret_lost:
            active = lost_pokemon(res, 1 - fs.frame.player)  # v0.67: おもてにしてトラッシュしたバトル場のうらのカード（対象がいない）
        return 1 - fs.frame.player, active
    if target == SELF:
        return fs.frame.player, state.find_pokemon(fs.frame.source_pid)[1]
    if target in (OPPONENT_BENCH, SELF_BENCH):
        # v0.31: 相手の控えポケモン（ワザの説明が選ばせる・決める場のポケモンの番号）。v0.33: 自分の控えポケモン（タケシのディグダの「ミニじしん」）
        side = 1 - fs.frame.player if target == OPPONENT_BENCH else fs.frame.player
        found = next((p for p in state.players[side].bench if p.pokemon_id == pokemon_id), None)
        if found is None and pokemon_id in res.secret_lost:
            found = res.secret_lost[pokemon_id][1]  # v0.67: おもてにしてトラッシュした控えのうらのカード（対象がいない）
        if found is None:
            raise RuntimeError(f"ダメージを受ける{'相手' if target == OPPONENT_BENCH else '自分'}の控えポケモン {pokemon_id!r} がいない（エンジンの不具合）")
        return side, found
    raise ValueError(f"ダメージを受けるポケモンの種類 {target!r} は未対応")


def weakness_resistance_matters(res: Resolution, fs: FrameState, target: str, base: int, pokemon_id: int) -> bool:
    """控えポケモン（``target`` は ``OPPONENT_BENCH``・``SELF_BENCH``）へのダメージで、弱点・抵抗力を計算するかどうかで最終ダメージが変わるか（v0.37。
    説明に「「弱点・抵抗力」に関係なく」のない控えへのダメージ。JS1）。状態を変えず、``deal_damage`` と同じ変更効果（``attack_damage_modifiers``）と
    計算（``calculate_attack_damage``）で 2 とおりを比べる。ダメージの要素が無効になる（「ワザをうけない」・「ダメージを受けない」）ポケモンは、どちらの
    読み方でも計算しないので変わらない。同じ段階の順番が要る計算は、``deal_damage`` が今までどおり止める（ここでは比べない）。"""
    state = res.state
    _, attacker = state.find_pokemon(fs.frame.source_pid)
    receiver_player, receiver = receiver_of(res, fs, target, pokemon_id)
    if first_void(res, incoming_of(fs), receiver_player, receiver) is not None:
        return False
    # v0.97: 同じ力が 2 匹以上ではたらきうるときは、どれがはたらくかの読み方（``effects.self_excluding_readings``）ごとにも比べる（読み方の違いそのものは deal_damage が DF1 で見る）
    for copies in E.self_excluding_readings(state, attacker, receiver, attack_status=res.attack_status):
        modifiers = attack_damage_modifiers(state, attacker, receiver, attack=fs.frame.attack_key, bench=True, attack_status=res.attack_status, copies=copies)
        # v0.48: 今有効な値の定義（``effects.definition_views``）で比べる。色の読み方（VS1）が 2 つあれば、どの読み方でも弱点・抵抗力の計算で変わるかを見る（読み方で
        # 結果が変わることは、ダメージを与えるとき ``deal_damage`` が止める）
        try:
            for attacker_def in definition_views(state, attacker):
                for receiver_def in definition_views(state, receiver):
                    # v0.102: 弱点・抵抗力の影響を受けない特殊能力も、実際の処理と同じ問い合わせで当てはめる（控えには［ニュートラルダメージ］は当てはまらない。［グリーンシールド］は
                    # 弱点だけ）
                    # v0.119: 受けるポケモンの使うかを選ぶ効果（［シェルアーマー］）は、使う・使わないのどちらかで変わるかを比べる（``option_finals``）
                    finals = {option_finals(lambda used, flag=flag, a=attacker_def, d=receiver_def, m=modifiers: calculate_with_stadium(
                        state, base, a, d, m, receiving=E.Receiving(receiver_player, receiver), weakness_resistance=flag, optional_used=used))
                              for flag in (True, False)}
                    if len(finals) > 1:
                        return True
        except (DamageOrderRequired, DamageReductionRequired):
            continue
    return False


def option_finals(compute) -> Any:
    """v0.119: ``compute(optional_used)``（``DamageCalculation`` を返す）の最終ダメージ。受けるポケモンの 8 段階の使うかを選ぶ効果（［シェルアーマー］）の決定が要れば、使わない・使う
    それぞれの最終ダメージの組（``("option", 使わない, 使う)``）。選べるかが決まらない（``OPTION_AMBIGUOUS``）なら ``("option_ambiguous",)``。比べる問いが、決定の答えのどちらかで
    変わるかを見るのに使う（決定を出す処理は ``deal_damage``）。順番・減らす量の決定・色の読み方はそのまま投げる。"""
    try:
        return compute(None).final
    except DamageOptionRequired as need:
        if need.reason == OPTION_AMBIGUOUS:
            return ("option_ambiguous",)
        return ("option", compute(False).final, compute(True).final)


def attack_modifiers_of(res: Resolution, frame, attacker: PokemonInPlay, receiver: PokemonInPlay, target: str, *, defender_effects: bool = True,
                        exclude: str | None = None, copies=None) -> list:
    """ワザの分類のダメージの要素 1 つの、場の変更効果（p.321 の 2・5〜8 段階。クチバシティジムのコインを除く）（v0.64。``deal_damage`` から分けた。先読みの
    「うら」が出るまで投げるコインの組（``resolution.unbounded``）が同じ関数を使う）。状態を変えず、乱数を使わない。v0.89: ``exclude`` を渡すと、除く範囲をそれにする
    （FA1 の読み方の比べ。``ignored_effects_scope_difference``）。v0.97: ``copies`` は同じ力が 2 匹以上ではたらきうるときの読み方（``effects.with_copies``。DF1 の比べ）。"""
    if exclude is None:
        exclude = None if defender_effects else EXCLUDE_DEFENDER_HELD
    modifiers = list(attack_damage_modifiers(res.state, attacker, receiver, attack=frame.attack_key, bench=target in BENCH_TARGETS,
                                             attack_status=res.attack_status, exclude=exclude, copies=copies))
    if res.attack_power and target == OPPONENT_ACTIVE and frame.kind is FrameKind.ATTACK:
        # v0.88: ワザといっしょに使った特殊能力（［すいりょくはつでん］。p.321 の 2 段階。ワザを使うポケモンの効果）
        extra = E.attack_power_modifier(res.state, attacker, frame.attack_key)
        if extra is not None:
            modifiers.append(extra)
    if res.discarded_bonus and target == OPPONENT_ACTIVE and frame.kind is FrameKind.ATTACK:
        # v0.277: このワザの効果でトラッシュしたカードの変更効果（トラッシュする前に計算した値。続行規約を当てたときだけ）。計算したときの受けるポケモンにだけ加える
        for pid, step, amount, card in res.discarded_bonus:
            if pid == receiver.pokemon_id:
                modifiers.append(DamageModifier(step=step, amount=amount, label=res.state.card_def(card).name_ja, source=card))
    if res.group_powers and target == OPPONENT_ACTIVE and frame.kind is FrameKind.ATTACK:
        # v0.118: ワザといっしょに使った自分の場のポケモンの［XXXXX］（発生源がワザを使うポケモンなら 2 段階、ほかのポケモンなら 6 段階。「おもて」が決まってから）。v0.122: 宣言の順に
        # それぞれ加える（［ANGER］は数えたダメージカウンターの数が決まってから）
        for entry in res.group_powers:
            extra = E.group_attack_power_modifier(res.state, attacker, entry)
            if extra is not None:
                modifiers.append(extra)
    return modifiers


def primal_dream_questions(res: Resolution, frame, attacker: PokemonInPlay, receiver: PokemonInPlay, target: str, base: int, modifiers: list,
                           weakness_resistance: bool, resistance: bool, orders, reduction) -> None:
    """v0.122（docs/unown-fossil-retreat-reactions-v0.122.md 4 章）: ［げんしのゆめ］の効果がはたらく番の、ワザの分類の相手へのダメージ（``effects.attack_damage_modifiers`` が 6 段階の追加を
    加える範囲。控え・自分へのダメージは除く）の計算の前の問い。ワザを使うポケモンが当たるかが決まらない（FE3）・使ったポケモンが場にいて力が消えている（PM1）・使ったポケモン自身がワザを
    使い、追加を 2 段階にしたときと 6 段階のときで計算の結果が変わる（PM2）。状態を変えず、乱数を使わない。"""
    from dataclasses import replace

    state = res.state
    if frame.attack_key is None or target in BENCH_TARGETS or receiver is attacker or not E.fossil_attack_bonuses(state):
        return
    problem = E.fossil_attack_bonus_problem(state, attacker)
    if problem is not None:
        key = "fossil_evolved_reading" if problem.code == E.FOSSIL_EVOLVED_READING_CODE else "primal_dream_suppressed"
        raise res.question(key, f"ポケモン {attacker.pokemon_id} のワザ {frame.attack_key} → ポケモン {receiver.pokemon_id}", problem)
    own = [record for record, _ in E.fossil_attack_bonuses(state) if record.pokemon_id == attacker.pokemon_id]
    if not own or E.fossil_evolution(state, attacker)[0] != E.FOSSIL_EVOLVED_YES:
        return
    label = f"［{E.PRIMAL_DREAM_NAME}］"
    sources = {record.source_card for record in own}
    moved = [replace(m, step=2) if m.label == label and m.step == 6 and m.source in sources else m for m in modifiers]

    def outcome(mods):
        try:
            calc = compute_damage(state, attacker, receiver, base, mods, weakness_resistance=weakness_resistance, orders=orders, resistance=resistance,
                                  reduction=reduction)
        except (TypeReadingsDiffer, DamageOrderRequired, DamageReductionRequired, DamageOptionRequired) as error:
            return ("raised", type(error).__name__)  # 順番の決定・減らす量の決定などの要求は、2 つの段階で同じか（種類）だけを比べる
        return ("final", calc.final, calc.stopped_after_step_2)

    if outcome(modifiers) != outcome(moved):
        raise res.question("primal_dream_damage_step", f"ポケモン {attacker.pokemon_id} のワザ {frame.attack_key} → ポケモン {receiver.pokemon_id}（6 段階 {outcome(modifiers)}・"
                                                       f"2 段階 {outcome(moved)}）")


def with_stadium_coin(res: Resolution, frame, target: str, modifiers: list) -> list:
    """v0.57: クチバシティジムの「おもて」（そのワザによって相手の対戦ポケモンに与えるダメージは「+10」。p.321 の 6 段階。控えへのダメージ・返す効果のダメージは
    そのまま）を加えた変更効果（v0.64。``deal_damage`` から分けた）。"""
    if res.stadium_coin is not None and res.stadium_coin[1] and target == OPPONENT_ACTIVE and frame.kind is FrameKind.ATTACK:
        return [*modifiers, stadium_coin_modifier(res.state, res.stadium_coin[0])]
    return modifiers


def compute_damage(state: GameState, attacker: PokemonInPlay, receiver: PokemonInPlay, base: int, modifiers, *, weakness_resistance: bool = True,
                   orders=None, resistance: bool = True, reduction: int | None = None, exclude: str | None = None, optional_used: bool | None = None):
    """p.321 の計算（v0.64。``deal_damage`` から分けた）。v0.48: ワザを使うポケモン・受けるポケモンの今有効な最大HP・タイプ（色）・弱点・抵抗力
    （``effects.definition_views``）。色の読み方（VS1）が 2 つあり、読み方で計算の結果が変わるなら ``TypeReadingsDiffer``（変わらなければ、読み方が 1 つのときと
    同じ計算）。順番の決定が要れば ``DamageOrderRequired``。状態を変えず、乱数を使わない。v0.81: ワザを使うポケモンにピントレンズがついていて、受けるのが相手の対戦ポケモンなら
    抵抗力を計算しない（``effects.attack_ignores_resistance``）。v0.102: 受ける個体（``receiver`` と今の場の持ち主。``exclude`` は除く効果の範囲）を、弱点・抵抗力の影響を受けない
    特殊能力の問い合わせ（``effects.weakness_resistance_ignored``）に渡す。v0.119: ``optional_used`` は 8 段階の使うかを選ぶ効果（［シェルアーマー］）を使うか（決まっていなければ None。
    8 段階に来たときに ``DamageOptionRequired``）。"""
    if resistance and E.attack_ignores_resistance(state, attacker, receiver) is not None:
        resistance = False
    receiving = E.receiving_of(state, receiver, exclude=exclude)
    return same_for_type_readings(state, (attacker, receiver), lambda views: calculate_with_stadium(state,
        base, views[0], views[1], modifiers, receiving=receiving, weakness_resistance=weakness_resistance, orders=orders, resistance=resistance,
        reduction=reduction, optional_used=optional_used))


class BenchGuardRequest(Exception):
    """v0.65: 控えポケモンが受けるダメージを計算したあと・のせる前に、［ベンチガード］を使うかを聞く決定が要る（``deal_damage`` の ``guard_suspend``）。呼ぶ側の要素が
    続きの情報を作って決定を出す（``programs.guarded_damages``）。状態は、計算までのもの（「とうめい」の写しなど。続きの情報で運ぶ）しか変えていない。"""

    def __init__(self, owner: int, receiver: int, final: int, options: tuple[int, ...], max_choices: int, unresolved: tuple[int, ...], code: str | None,
                 reason: str | None):
        super().__init__(f"［ベンチガード］の決定（ポケモン {receiver}・{final} ダメージ）")
        self.owner = owner
        self.receiver = receiver
        self.final = final
        self.options = options
        self.max_choices = max_choices
        self.unresolved = unresolved
        self.code = code
        self.reason = reason

    def extra(self) -> tuple:
        if not self.unresolved:
            return ()
        return (("unresolved_choices", self.unresolved), ("unresolved_code", self.code), ("unresolved_reason", self.reason))


def _bench_guard_unresolved(res: Resolution, fs: FrameState, attacker, owner: int, receiver, final: int, holders, target: str,
                            weakness_resistance: bool, resistance: bool) -> tuple[tuple[int, ...], str | None, str | None]:
    """v0.65: ［ベンチガード］の決定の、選ぶと止める選択（BG1・BG2）。BG2 はもとのポケモンが受けるダメージが 0 になるときで、受けるポケモンに「ダメージを受けるとき」の候補
    （送る効果・こんじょう）があるとき。BG1 は、かわりに受ける 10 を、そのサイドンが受けるダメージとして計算し直すと量が変わる（無効になる・弱点・抵抗力・受けるダメージを
    変える効果）とき。"""
    state = res.state
    frame = fs.frame
    options = tuple(p.pokemon_id for p, _ in holders)
    reacting = bool(deferred_receivers(res, frame, owner, receiver)) or any(
        instance.definition.decision_kind == KO_PREVENTION for instance in _receiving_candidates(res, frame, owner, receiver))
    if reacting and final // 10 <= 1:
        return options, E.BENCH_GUARD_ZERO_CODE, E.BENCH_GUARD_ZERO_REASON
    if reacting and len(options) >= final // 10:
        # 2 匹以上のサイドンで、もとのポケモンのダメージがすべて移る答えだけが止まる（選択ごとには表せない。今の写しでは控えに［ベンチガード］が 2 匹・ちょうど 20 など）
        raise res.question("bench_guard_zero_reaction", f"ポケモン {receiver.pokemon_id}・{final} ダメージ・サイドン {list(options)}")
    knocked_out = tuple(p.pokemon_id for p, _ in holders if E.knocked_by_hp(state, p))
    if knocked_out:
        # KD1。ほかのサイドンの BG1 の確かめより先（同じ決定に両方がいるときも、すでに HP 以上のサイドンだけを KD1 で止め、残りは下で確かめる）
        rest = [(p, slot) for p, slot in holders if p.pokemon_id not in knocked_out]
        others, _, _ = _bench_guard_unresolved(res, fs, attacker, owner, receiver, final, rest, target, weakness_resistance, resistance) if rest else ((), None, None)
        if others:
            return knocked_out + others, E.KNOCKED_OUT_REACTION_CODE, (E.KNOCKED_OUT_REACTION_REASON + f"。サイドン {list(others)} は "
                                                                         + E.BENCH_GUARD_RECOMPUTE_REASON)
        return knocked_out, E.KNOCKED_OUT_REACTION_CODE, E.KNOCKED_OUT_REACTION_REASON
    differs = []
    for holder, _ in holders:
        if first_void(res, incoming_of(fs), owner, holder) is not None:
            differs.append(holder.pokemon_id)
            continue
        try:
            modifiers = with_stadium_coin(res, frame, target, attack_modifiers_of(res, frame, attacker, holder, target))
            again = compute_damage(state, attacker, holder, 10, modifiers, weakness_resistance=weakness_resistance, resistance=resistance).final
        except (TypeReadingsDiffer, DamageOrderRequired, DamageReductionRequired, DamageOptionRequired):
            again = None  # v0.119: かわりに受けるサイドンに使うかを選ぶ効果があるときも、計算し直すと結果が決まらないので BG1
        if again != 10:
            differs.append(holder.pokemon_id)
    if differs:
        return tuple(differs), E.BENCH_GUARD_RECOMPUTE_CODE, E.BENCH_GUARD_RECOMPUTE_REASON
    return (), None, None


def bench_guard_answer(res: Resolution, fs: FrameState, attacker, owner: int, receiver, final: int, target: str, *, weakness_resistance: bool,
                       resistance: bool, guard: tuple[int, ...] | None, guard_suspend: bool) -> tuple:
    """v0.65（docs/reactive-decisions-v0.65.md 5 章）: 控えポケモン ``receiver`` が ``final``（10 以上）のワザのダメージを受けるときの［ベンチガード］。使えるサイドンがいなければ ()。
    答え（``guard``。かわりに受けるサイドンの番号）があればそれを確かめて返す。先読みなら答えを選ぶ。``guard_suspend`` なら ``BenchGuardRequest``（呼ぶ側が決定を出す）。
    決定を出せない呼ぶ側では問い（コードのない問い。今の写しのワザの要素はどれも出せる）。"""
    holders = E.bench_guard_holders(res.state, owner, receiver)
    if not holders:
        if guard:
            raise RuntimeError(f"［ベンチガード］の答え {guard} に、使えるサイドンがいない（続きの情報の誤り）")
        return ()
    options = tuple(p.pokemon_id for p, _ in holders)
    limit = min(len(options), final // 10)
    unresolved, code, reason = _bench_guard_unresolved(res, fs, attacker, owner, receiver, final, holders, target, weakness_resistance, resistance)
    if guard is not None:
        if len(set(guard)) != len(guard) or len(guard) > limit or not set(guard) <= set(options) or set(guard) & set(unresolved):
            raise RuntimeError(f"［ベンチガード］の答え {guard} が、選べるもの {options}（最大 {limit}。止める {unresolved}）と合わない（続きの情報の誤り）")
        return tuple(guard)
    if res.dry_run:
        allowed = [p for p in options if p not in unresolved]
        answers = [answer for count in range(min(limit, len(allowed)) + 1) for answer in itertools.combinations(allowed, count)]
        return tuple(res.oracle.choose(answers))
    if not guard_suspend:
        raise res.question("bench_guard_element", f"ポケモン {receiver.pokemon_id}・{final} ダメージ")
    raise BenchGuardRequest(owner, receiver.pokemon_id, final, options, limit, unresolved, code, reason)


IGNORE_HELD = "held"  # v0.89: 説明が「相手の持っている」と書く（スピードスター）。除くのは受けるポケモン自身の持っている効果（SS1 で受けるポケモンの持ち主の場と比べる）
IGNORE_UNSTATED = "unstated"  # v0.89: 説明がだれの効果かを書かない（ブラッキーの「だましうち」）。読み方で結果が変われば FA1（``ignored_effects_scope_difference``）
# v0.97（docs/unown-research-idfnj-v0.97.md 9 章）: 説明が「そのポケモンの持っている」と書く（ヤミカラスの「だましうち」。v0.92 の型の定義）。除くのは受けるポケモン自身の持っている効果だけ
# （p.321 の 8 段階の「ワザを受けるポケモンの持っている」と同じ言い方。ほかのポケモンの効果は 6 段階）で、スピードスターの「相手の持っている」の SS1 の比べはしない（v0.92〜v0.96 は
# 同じ IGNORE_HELD で SS1 の比べを通していた。実装上のことで、裁定ではない）
IGNORE_RECEIVER_HELD = "receiver_held"
IGNORE_SCOPES = (IGNORE_HELD, IGNORE_UNSTATED, IGNORE_RECEIVER_HELD)


def ignored_effects_scope_difference(res: Resolution, fs: FrameState, attacker: PokemonInPlay, owner: int, receiver: PokemonInPlay, target: str, base: int, *,
                                     orders=None, reduction: int | None = None) -> str | None:
    """v0.89（FA1。docs/selected-target-damage-v0.89.md 4.3 節）: 説明が「「弱点・抵抗力・特殊能力・その他の効果」に関係なく」とだけ書き、「相手の持っている」（スピードスター）・
    「そのポケモンの持っている」のない書き方（ブラッキーの「だましうち」）で、除く効果の範囲の読み方によって受けるダメージが変わるなら、その違い（理由の文の一部）。変わらなければ None。

    比べる 3 つの読み方（どれも弱点・抵抗力は計算しない。状態を変えず、乱数を使わない）:

    - A（受けるポケモン自身の持っている効果だけを除く。スピードスターと同じ処理。実際の処理はこの読み方）: ワザを使うポケモン・場のほかのポケモン・プレイヤー・スタジアムの効果は
      当てはめる（``EXCLUDE_DEFENDER_HELD``）。受けるポケモン自身の持っていない、ダメージの要素を無効にする効果（見えない壁・こおりのはしら・［オーロラヴェール］）と
      ［ベンチガード］も当てはめる
    - A'（受けるポケモンの持ち主の場のポケモンの持っている効果も除く。``EXCLUDE_DEFENDER_SIDE``。SS1 と同じ比べ）
    - B（すべての効果を除く。基本となるダメージのまま）

    無効にする効果・［ベンチガード］は A だけにあるので、当てはまるなら違う。お上品攻撃の減らす量・順番の決定が要る計算は、B（決定がない）と違う。"""
    state = res.state
    frame = fs.frame
    void = first_void(res, incoming_of(fs), owner, receiver, held_by_receiver=False)
    if void is not None:
        return f"受けるポケモンの持っていない、ダメージの要素を無効にする効果 {void.implementation.kind}"
    if target in BENCH_TARGETS and E.bench_guard_holders(state, owner, receiver):
        return "受けるポケモンの持っていない［ベンチガード］"
    plain = max(base, 0)
    for label, exclude in (("A", EXCLUDE_DEFENDER_HELD), ("A'", EXCLUDE_DEFENDER_SIDE)):
        modifiers = with_stadium_coin(res, frame, target, attack_modifiers_of(res, frame, attacker, receiver, target, exclude=exclude))
        receiving = E.Receiving(owner, receiver, exclude)  # v0.102: 除く範囲を問い合わせまで運ぶ（弱点・抵抗力は計算しないので、ここでは力は当てはまらない）
        final = _finals_over_reductions(lambda r, v=modifiers, g=receiving: same_for_type_readings(state, (attacker, receiver), lambda views: calculate_with_stadium(state,
            base, views[0], views[1], v, receiving=g, weakness_resistance=False, orders=orders, resistance=False, reduction=r)), reduction)
        if final != plain:
            return f"読み方 {label} の受けるダメージ {final!r} と、すべての効果を除く読み方の {plain}"
    return None


ALL_EFFECTS_IGNORED_PATH = "all_effects_ignored"  # v0.423: FA1 の続行規約の経路（「…その他の効果」に関係なく、を、だれの効果も計算しないと読む）


def unstated_scope_problem(res: Resolution, fs: FrameState, attacker: PokemonInPlay, owner: int, receiver: PokemonInPlay, target: str, base: int, *,
                           orders=None, reduction: int | None = None) -> tuple[tuple[str, str] | None, Any]:
    """だれの効果かを書かない「…その他の効果」に関係なく（``IGNORE_UNSTATED``）のダメージの確かめ: (止める問いと理由の文か None, 当てる続行規約か None)。状態を変えない。

    - 除く範囲の読み方で受けるダメージが変わる（FA1。``ignored_effects_scope_difference``）・読み方のどれかで、同じ力のどれがはたらくかで変わる（DF1。v0.97）なら止める
    - v0.423（docs/play-convention-tr117-v0.423.md。決定用の一覧の O6）: 続行規約があれば止めずに、だれの効果も計算しない（基本となるダメージのまま）。受けるポケモンをかえる
      ［ベンチガード］がはたらきうる控えへのダメージは、規約があっても止める。読み方で変わらないダメージには当てない（今までどおりの処理）"""
    difference = ignored_effects_scope_difference(res, fs, attacker, owner, receiver, target, base, orders=orders, reduction=reduction)
    problem = None if difference is None else ("ignored_effects_scope", f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}・{difference}")
    if problem is None:
        copies = self_excluding_copies_question(res, fs, attacker, receiver, target, base, excludes=(EXCLUDE_DEFENDER_HELD, EXCLUDE_DEFENDER_SIDE),
                                                weakness_resistance=False, resistance=False, orders=orders, reduction=reduction)
        problem = None if copies is None else ("self_excluding_power_copies", copies)
    if problem is None or target in BENCH_TARGETS and E.bench_guard_holders(res.state, owner, receiver):
        return problem, None
    from ..conventions import continuation_for_path
    from .questions import QUESTIONS

    lookup = continuation_for_path(res.state, QUESTIONS["ignored_effects_scope"].code, ALL_EFFECTS_IGNORED_PATH)
    return (problem, None) if lookup is None else (None, lookup)


def dark_pulse_applies(res: Resolution, fs: FrameState, attacker: PokemonInPlay) -> bool:
    """v0.124: このダメージの要素に［わるいはどう］がはたらきうるか（ワザを使うポケモンの持ち主の場にはたらく力があり、ワザを使うポケモンが「わるい」ポケモン）。状態を変えない。"""
    return bool(E.dark_pulse_holders(res.state, fs.frame.player)) and E.field_name_matches(res.state, attacker, E.DARK_POKEMON)


def _evasion_possible(res: Resolution, fs: FrameState, owner: int, receiver: PokemonInPlay) -> bool:
    """v0.124: 受けるポケモンが、このダメージを受けないことになりうる（とうめい・かげぶんしん・ぬるぬる・リフレクトシールドなど、受けるときのコイン・置きかえ）か。状態を変えない。"""
    state = res.state
    memo = fs.reception.get(receiver.pokemon_id)
    if memo is False:
        return True
    if memo is None and any(c.definition.timing is C.Timing.REPLACE and C.working(state, c, receiver)
                            for c in C.in_window(state, Window.BEFORE_DAMAGE, owner, receiver, res.catalog)):
        return True
    return tails_damage_guard(receiver) is not None or bool(timed_damage_guards(state, receiver)) or reflect_shield(state, receiver) is not None


def dark_pulse_modifier(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver_player: int, receiver: PokemonInPlay, target: str, calc):
    """v0.124（docs/super-transform-dark-pulse-v0.124.md 6 章）: ［わるいはどう］（``effects.DarkPulse``）の追加。はたらかないなら None。

    処理するのは、他の読みと結果が同じになる通常の場面だけ: ワザの枠で、相手のポケモン（バトル場・ベンチ）1 匹への、2 段階までに正のダメージ（このワザのはじめのダメージ）で、
    6 段階に足し算でない効果がなく、受けないことになりうる効果がない。持ち主のプレイヤーがコインを投げ（特殊能力のコイン。ログ ``coin_flip`` の ``source`` は ``"power"``、ログ ``dark_pulse``）、
    1 枚目が「おもて」なら 2 枚目（T → 0、HT → 10、HH → 20）。量が 0 なら None（変更効果を加えない）。投げる位置は、同値な範囲での実装上の順序（ワザの説明のコインのあと・弱点の計算のまえに
    結果が決まる。公式に時点が決まったのではない）。

    止める（DP1・DF1）: 2 匹以上ではたらきうる（DF1。v0.272: 状態の規約集合に続行規約があれば、1 つだけはたらく（1 匹ぶんのコインと追加）として続ける）、ワザの枠でない、同じワザの 2 つめのダメージ、自分・自分の場へのダメージ、2 段階までに 0 以下、6 段階に半分などの足し算でない効果、
    受けないことになりうる。どれもコインの前（乱数を使わない）。"""
    state = res.state
    frame = fs.frame
    if not dark_pulse_applies(res, fs, attacker):
        return None
    holders = E.dark_pulse_holders(state, frame.player)
    where = f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}"

    def stop(detail: str):
        return res.question("dark_pulse_timing", f"{where}（{detail}）", UnsupportedError(E.DARK_PULSE_TIMING_CODE, f"{where}（{detail}）: {E.DARK_PULSE_TIMING_REASON}"))

    copies_lookup = None
    if len(holders) > 1:
        # v0.272（docs/play-convention-tr25-v0.272.md。決定用の一覧の E6）: 状態の規約集合に続行規約があれば、1 つだけはたらく（効果は 1 匹ぶん。コインは 1 度）。候補の追加の量が
        # 同じでなければ、どれがはたらくかで結果が変わるので、規約があっても止める（どれがはたらくかは決めていない）。規約を当てた記録は、下の DP1 の停止のあと・コインの前
        from ..conventions import continuation_for
        from .questions import QUESTIONS

        copies_lookup = continuation_for(state, QUESTIONS["self_excluding_power_copies"].code)
        if copies_lookup is None or len({(h[3].per_heads, h[3].per_tails) for h in holders}) > 1:
            raise res.question("self_excluding_power_copies", f"{where}・［わるいはどう］を持つポケモン {[h[1].pokemon_id for h in holders]}（1 つもはたらかない読みと 1 匹の読みで追加が変わる）")
    if frame.kind is not FrameKind.ATTACK:
        raise stop(f"{frame.kind.value} の枠のダメージ")
    if res.dark_pulse is not None:
        raise stop("同じワザの 2 つめのダメージ")
    if receiver_player == frame.player or target not in (OPPONENT_ACTIVE, OPPONENT_BENCH):
        raise stop("自分・自分の場へのダメージ")
    if calc.stopped_after_step_2:
        raise stop("2 段階までに 0 以下")
    if any(m.step == 6 and m.operation != ADD for m in calc.modifiers):
        raise stop("6 段階の足し算でない効果との順番")
    if _evasion_possible(res, fs, receiver_player, receiver):
        raise stop("受けないことになりうる")
    slot, amount = _dark_pulse_coins(res, fs, attacker, receiver, holders, copies_lookup)
    if not amount:
        return None
    return DamageModifier(step=6, amount=amount, label="［わるいはどう］", source=slot.card)


def _dark_pulse_coins(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver: PokemonInPlay, holders, copies_lookup):
    """［わるいはどう］のコインを投げ、結果を ``res.dark_pulse`` とログ ``dark_pulse`` に書く（v0.124 の ``dark_pulse_modifier`` の後半。v0.281 で、ダメージの要素を無効にした
    ときの続行規約（``dark_pulse_voided``）と共有するために分けた。動作は変えていない）。(力のスロット, 追加の量) を返す。"""
    state = res.state
    frame = fs.frame
    _, holder, key, effect = holders[0]
    slot = next(s for s in E.powers_of(state, holder) if s.key == key)
    if copies_lookup is not None:
        # v0.272: 候補のどれがはたらいても結果（コインを投げるプレイヤー・枚数・追加の量）は同じ。コインと ``dark_pulse`` の記録に書く持ち主は、記録のための代表（候補の最初）で、
        # どれがはたらくかを決めたのではない（候補の全員を ``pokemon_ids`` に書く）
        from ..conventions import record_application

        record_application(state, copies_lookup, player=frame.player, source=str(frame.attack_key), pokemon_ids=tuple(h[1].pokemon_id for h in holders),
                           pokemon_id=holder.pokemon_id)
    first = flip_coins(state, frame.player, 1, source="power", effect=str(key), card=slot.card, pokemon_id=holder.pokemon_id).results[0]
    results = [first.value]
    amount = 0
    if first is CoinSide.HEADS:
        second = flip_coins(state, frame.player, 1, source="power", effect=str(key), card=slot.card, pokemon_id=holder.pokemon_id).results[0]
        results.append(second.value)
        amount = effect.per_heads if second is CoinSide.HEADS else effect.per_tails
    res.dark_pulse = (holder.pokemon_id, amount)
    state.add_event("dark_pulse", player=frame.player, pokemon=slot.card, pokemon_id=holder.pokemon_id, power=str(key), attacker_pokemon_id=attacker.pokemon_id,
                    target_pokemon_id=receiver.pokemon_id, effect=str(frame.attack_key), coins=tuple(results), amount=amount)
    return slot, amount


DARK_PULSE_VOIDED_PATH = "voided_damage_element"


def dark_pulse_voided(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver_player: int, receiver: PokemonInPlay, target: str) -> None:
    """v0.281（docs/play-convention-tr32-v0.281.md。決定用の一覧の F1）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にした（「かくれる」の効果・
    ［ニュートラルシールド］など。ログ ``damage_prevented`` のあと）。コインを投げるかは決まらない（DP1）ので、今までどおり止める。

    状態の規約集合にこの経路の続行規約があれば、止めずに、コインは説明どおり投げ、結果は使わない（追加するダメージがない。記録 ``dark_pulse`` の ``amount`` はコインの面から
    求めた量のまま書く）。当てるのは、``dark_pulse_modifier`` がコインを投げる場面と同じ形（ワザの枠・このワザでまだコインを投げていない・相手のポケモンへのダメージ）だけで、
    ほかは規約があっても止める。持ち主が 2 匹以上なら、v0.272 の規約（1 つだけはたらく。追加の量が同じ）も要る。結果は ``res.dark_pulse`` に残すので、同じワザのあとのダメージは、
    今までどおり「同じワザの 2 つめのダメージ」で止まる。"""
    state = res.state
    frame = fs.frame
    where = f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}"
    stop = res.question("dark_pulse_timing", f"{where}（ダメージの要素を無効にした）", UnsupportedError(E.DARK_PULSE_TIMING_CODE, f"{where}（無効）: {E.DARK_PULSE_TIMING_REASON}"))
    from ..conventions import continuation_for, continuation_for_path, record_application
    from .questions import QUESTIONS

    lookup = continuation_for_path(state, E.DARK_PULSE_TIMING_CODE, DARK_PULSE_VOIDED_PATH)
    if (lookup is None or frame.kind is not FrameKind.ATTACK or res.dark_pulse is not None or receiver_player == frame.player
            or target not in (OPPONENT_ACTIVE, OPPONENT_BENCH)):
        raise stop
    holders = E.dark_pulse_holders(state, frame.player)
    copies_lookup = None
    if len(holders) > 1:
        copies_lookup = continuation_for(state, QUESTIONS["self_excluding_power_copies"].code)
        if copies_lookup is None or len({(h[3].per_heads, h[3].per_tails) for h in holders}) > 1:
            raise stop
    record_application(state, lookup, player=frame.player, source=str(frame.attack_key), pokemon_id=holders[0][1].pokemon_id, target_owner=receiver_player,
                       target=receiver.pokemon_id)
    _dark_pulse_coins(res, fs, attacker, receiver, holders, copies_lookup)


def reduction_outcomes(choices, compute) -> list[int]:
    """先読みで試す、お上品攻撃の減らす量（v0.66。v0.575 で分けた）: ``compute(量)`` の結果（最終ダメージ・2 段階で終えるか・そのあとの決定の要否）が同じものは、いちばん小さい量だけ。"""
    seen: dict = {}
    for amount in choices:
        try:
            calc = compute(amount)
            key = ("final", calc.final, calc.stopped_after_step_2, calc.nonpositive_alternative)
        except DamageOrderRequired as order:
            key = ("order", amount, order.step)  # 順番の決定が要る量は、まとめずに試す
        except DamageOptionRequired:
            key = ("option", amount)  # v0.119: 受けるポケモンの使うかを選ぶ効果の決定が要る量も、まとめずに試す
        seen.setdefault(key, amount)
    return list(seen.values())


def deal_damage(res: Resolution, fs: FrameState, target: str, base: int, *, log_extra: dict | None = None, pokemon_id: int | None = None,
                weakness_resistance: bool = True, orders: dict[int, tuple[int, ...]] | None = None,
                order_decision: bool = False, resistance: bool = True, defender_effects: bool = True,
                guard: tuple[int, ...] | None = None, guard_suspend: bool = False, reduction: int | None = None,
                ignore_scope: str = IGNORE_HELD, private_amount: bool = False, optional: bool | None = None,
                optional_decision: bool = False, reduction_decision: bool = False) -> DamageResult:
    """ワザの分類のダメージの要素 1 つ（v0.13 の ``deal_attack_damage`` と同じ結果・ログ・乱数）。

    v0.575: ``reduction_decision`` なら、お上品攻撃の減らす量を、順番の決定を出せない呼ぶ側（順に与えるダメージの並び・返すダメージ）でも聞ける（状態を変える前に
    ``damage.DamageReductionRequired`` を投げる。先読みは、ここで量を選んで続ける）。

    v0.31: ``target`` が ``OPPONENT_BENCH`` なら ``pokemon_id`` の相手の控えポケモン（プラスパワーは変えない。``attack_damage_modifiers`` の
    ``bench``）。v0.33: ``SELF_BENCH`` なら自分の控えポケモン（計算は相手の控えと同じ）。``weakness_resistance`` が False なら弱点・抵抗力を計算しない（「「弱点・抵抗力」に関係なく」。ログに ``ignore_weakness_resistance``）。

    v0.35: 同じ段階の変更効果の計算の順番によって結果が変わるとき（``damage.DamageOrderRequired``）、``order_decision`` なら、状態を変える前に
    その例外をそのまま投げる（呼ぶ側のダメージの要素が、順番を選ぶ決定を出し、選んだ順番を ``orders`` に渡してもう一度呼ぶ。``programs.Damage``）。
    ``order_decision`` でない呼ぶ側（控えへのダメージ・返す効果のダメージなど。今の対応カードでは起こらない）は、エンジンの未対応として止める
    （問い ``damage_step_order``・``UNSUPPORTED_DAMAGE_STEP_ORDER``）。順番を決定で選んだときは、ログ ``damage`` に ``step_orders``（(段階, その段階の
    変更効果の名前を計算した順に)）を残す。

    v0.45: ``resistance`` が False なら抵抗力（4 段階）だけを計算しない（「「抵抗力」の影響を受けない」。ログに ``ignore_resistance``）。8 段階の
    「決まった数より小さければ 0 にする」効果（「かたくなる」。``damage.ZERO_IF_BELOW``）を計算したら、ログに ``damage_zero_below``（(段階, 発生源のカード,
    しきい値)）を残す。

    v0.60（docs/coins-defense-rebellion-v0.60.md）:

    - ``defender_effects`` が False なら、受けるポケモン自身が持っている効果の影響を受けない（タケシのサンドパンの「スピードスター」の「相手の持っている「弱点・抵抗力・
      特殊能力・その他の効果」の影響を受けない」）: 弱点・抵抗力を計算せず、受けるポケモンの持っている要素を無効にする効果（かたまる・バリアー）・ダメージを変える効果
      （ディフェンダー・持続する効果・常にはたらく特殊能力）・ダメージを受ける前の置きかえ（とうめい・かげぶんしん）を当てはめない。ワザを使うポケモンの持っている効果・
      場のほかのポケモン・スタジアムの効果は当てはめる。ダメージを受けたあとの反応（はんげき・返す効果・こんじょう）は「このワザのダメージ」への影響ではないので、今までどおり
      （実装上の読み方）。受けるポケモンの持ち主の場のほかのポケモンの常にはたらく特殊能力を当てはめるかで最終ダメージが変わるなら SS1（コードのない問い。今の写しの
      ［くつろぐかおり］はバトル場にいる限りはたらくので、持っているのは受けるポケモン自身で、起こらない）
    - 受けるポケモンが「かげぶんしん」の効果（``state.TailsDamageGuard``）を持ち、相手のワザによるダメージ（最終ダメージが 0 より大きい）を受ける時、相手プレイヤー（ワザ・
      返す効果を使うプレイヤー）がコインを 1 枚投げ（``coin_flip`` の ``source`` は ``"persistent_effect"``。ログ ``damage_guard_check``）、「うら」ならそのダメージを
      受けない（``DamageResult.dodged``）。「おもて」ならダメージを受けて、効果は消える（``persistent.remove_on_damage``。理由 ``damaged``。どのダメージでも消える）

    v0.109（docs/timed-damage-guards-v0.109.md 4 章）: 受けるポケモンが、受けるときのコインでダメージを防ぐ期限つきの効果（``state.TimedDamageGuard``。ぬるぬる・かわす・ブリンク）を
    持ち、その範囲のダメージ（最終ダメージが 0 より大きい）を受ける時、かげぶんしんと同じ位置でコインを投げる（``timed_guard_passes``）。ダメージを受けない面ならそのダメージを受けない
    （``DamageResult.dodged``・``guard``）。受けるときにコインで受けないと決める効果が 2 つ以上重なれば、どのコインの前にも止める（リフレクトシールドとなら RF1、ほかは GO1。
    ``timed_guard_overlap``）

    v0.119（docs/damage-reactions-poison-sleep-v0.119.md 3 章・4 章）:

    - ``optional``: 受けるポケモンの 8 段階の使うかを選ぶ効果（［シェルアーマー］。``DamageModifier.optional``）を使うか（決めた答え。決まっていなければ None）。p.321 の計算が 8 段階に
      来たとき、選べるなら（``damage.DamageOptionRequired``）、``optional_decision`` でワザの枠の呼ぶ側（決定を出せるダメージの要素）には、状態を変える前にその例外をそのまま投げる
      （受けるポケモンの持ち主が選び、``optional`` に渡してもう一度呼ぶ）。決定を出せない呼ぶ側（返す効果の枠・決定を運べない要素）は、エンジンの未対応として止める
      （問い ``damage_option_element``）。使わない計算の最終ダメージが 8 段階の順番によって 0 にも 0 より大きくもなるなら、選べるかが決まらないので止める（``damage_option_timing``）。
      選べたときはログ ``damage`` に ``damage_option``（(段階, 発生源のカード, 数, 使ったなら 1)）を書く
    - 8 段階の「「40」以下のダメージは、すべて「10」になる」（［かたいから］。``damage.SET_IF_AT_MOST``）が 0 以下のダメージに来て、0 以下にも当てはめる読み方で最終ダメージ・2 段階で
      終えるか・要る決定が変わるなら止める（``hard_shell_nonpositive``。当てはめない読み方を裁定として採らない）。当てはめたらログ ``damage_set_if_at_most``（(段階, 発生源のカード,
      しきい値, その数)）
    """
    state = res.state
    frame = fs.frame
    _, attacker = state.find_pokemon(frame.source_pid)
    receiver_player, receiver = receiver_of(res, fs, target, pokemon_id)
    if receiver.pokemon_id in res.secret_lost or (state.is_face_down(receiver) and designate(res, fs, receiver_player, receiver, "damage") is None):
        # v0.67: うらのカード（マチスの秘策）は、ダメージを受ける時におもてにする。「たねポケモン」でなければトラッシュしたので、このダメージの要素の対象はいない
        return DamageResult(target, receiver_player, receiver.pokemon_id, False, None, False, lost=True)
    if res.fled and frame.kind is FrameKind.ATTACK and receiver.pokemon_id in res.fled.values():
        # v0.65: ［にげこむ］のあとに、そのワザの残りのダメージの要素がかわりに出たポケモンに来た（今の写しのワザの並びでは起こらない。コードのない問い）
        raise res.question("flee_then_damage", f"ポケモン {receiver.pokemon_id}")
    if not defender_effects and target not in (OPPONENT_ACTIVE, OPPONENT_BENCH):
        # v0.89: 相手の控えポケモンへのダメージにも当てはめる（ブラッキーの「だましうち」の選んだポケモン）。自分・自分の控えへのダメージに、受けるポケモンの持っている効果を除く
        # ワザはない
        raise ValueError(f"相手の持っている効果を除くダメージは相手のポケモンへのダメージだけ（{target!r}）")
    if ignore_scope not in IGNORE_SCOPES:
        raise ValueError(f"除く効果の範囲の書き方 {ignore_scope!r} は未定義")
    res.trace.record(DamageProposal(frame.id, receiver.pokemon_id, receiver_player, target, base))
    res.trace.record(WindowOpened(Window.BEFORE_DAMAGE, frame.id))
    ignored = None  # v0.423: だれの効果も計算しない続行規約（FA1）
    if not defender_effects and ignore_scope == IGNORE_UNSTATED:
        # v0.89（FA1）: だれの効果かを書かない「…その他の効果」に関係なく。除く範囲の読み方で受けるダメージが変わるなら止める（無効にする効果を見る前。B の読み方では無効にならない）
        # v0.97（DF1）: 除く範囲の読み方 A・A' のどれかで、同じ力のどれがはたらくかの読み方で受けるダメージが変わる（B の読み方には特殊能力がない）
        problem, ignored = unstated_scope_problem(res, fs, attacker, receiver_player, receiver, target, base, orders=orders, reduction=reduction)
        if problem is not None:
            raise res.question(*problem)
        if ignored is not None:
            # v0.423: 続行規約（だれの効果も計算しない）。無効にする効果・ダメージを変える効果・スタジアムのコイン・［わるいはどう］を当てはめず、基本となるダメージを与える
            from ..conventions import record_application

            record_application(state, ignored, player=frame.player, source=str(frame.attack_key), pokemon_id=receiver.pokemon_id, target_owner=receiver_player)
    incoming = incoming_of(fs)  # v0.103: 受けるダメージの要素の発生元（無効にする効果の判定に渡す）
    void = None if ignored is not None else first_void(res, incoming, receiver_player, receiver, held_by_receiver=defender_effects)
    if void is not None:
        # 無効（p.321）。計算しない。ログは v0.13 の damage_prevented
        state.add_event(
            "damage_prevented",
            player=receiver_player,
            pokemon=receiver.card,
            pokemon_id=receiver.pokemon_id,
            target=target,
            effect=str(frame.attack_key),
            persistent_effect=void.implementation.kind,
            source_card=void.implementation.source_card,
            **void_source_log(void, incoming),
            # v0.103: 返す効果の枠のダメージの要素を無効にした（［ニュートラルシールド］。ログ ``damage`` の ``retaliation`` と同じ印。v0.102 までの写しでは、返す効果のダメージを無効にする
            # 効果は起こらなかった）
            **({"retaliation": True} if frame.kind is FrameKind.RETALIATION else {}),
        )
        res.trace.record(DamageVoided(frame.id, receiver.pokemon_id, void.name))
        note_receipt(res, fs, receiver_player, receiver, voided=(DAMAGE_ELEMENT, _void_reason(res, incoming, receiver_player, receiver)))
        if dark_pulse_applies(res, fs, attacker):
            # v0.124（DP1）: ダメージを与えない（無効にした）ときに［わるいはどう］のコインを投げるかは決まらない。v0.281: 続行規約があれば、コインを投げて結果を使わない
            dark_pulse_voided(res, fs, attacker, receiver_player, receiver, target)
        return DamageResult(target, receiver_player, receiver.pokemon_id, True, None, receiver.damage >= hp_of(state, receiver))
    if target in BENCH_TARGETS and ignored is None:
        cry = reduced_damage_to_source(state, attacker)
        if cry is not None and cry.source_card == receiver.card:
            # v0.34: 「なきつく」を受けたポケモンのワザが、効果を与えたポケモン（「このカード」）が控えにいるときにダメージを与える。説明の「このカードに
            # ワザを使う時」に控えポケモンへのダメージを含むかは決められない（NK5）
            # v0.76: 「なきごえ」（期限が次の相手の番の終わりの部分型。説明は「このカードにダメージを与える時」）も、控えにいるこのカードへのダメージに当てはめるかは記録で
            # 決まらないので同じ問い（NK5）。理由の文（「なきつく」の文）は v0.75 までと同じにし、なきごえのときだけ補足に書く
            growl = f"「なきごえ」（このカードにダメージを与える時、そのダメージが「-{cry.amount}」）の効果。" if not expires_at_turn_start(cry) else ""
            raise res.question("reduced_damage_bench_target", f"{growl}ポケモン {attacker.pokemon_id} → 控えのポケモン {receiver.pokemon_id}")
    lens = E.attack_ignores_resistance(state, attacker, receiver) if weakness_resistance and resistance and defender_effects else None
    if lens is not None:
        resistance = False  # v0.81: ピントレンズ（相手の対戦ポケモンの「抵抗力」に関係なく。``compute_damage`` も同じ関数で決める。ログに ``resistance_ignored_by``）
    base_modifiers = [] if ignored is not None else attack_modifiers_of(res, frame, attacker, receiver, target, defender_effects=defender_effects)
    if not defender_effects:
        weakness_resistance = False
        if ignore_scope == IGNORE_HELD:
            speed_star_scope_question(res, frame.attack_key, attacker, receiver, base, base_modifiers, orders, resistance, reduction)
    # v0.97（DF1）: 同じ力（［DARK df］・［NORMAL df］）が 2 匹以上ではたらきうるとき、どれがはたらくかの読み方で受けるダメージ・要る決定が変わるなら止める（だましうち（ブラッキー）は上で見た）
    if defender_effects or ignore_scope != IGNORE_UNSTATED:
        excludes = (None,) if defender_effects else ((EXCLUDE_DEFENDER_HELD, EXCLUDE_DEFENDER_SIDE) if ignore_scope == IGNORE_HELD else (EXCLUDE_DEFENDER_HELD,))
        copies = self_excluding_copies_question(res, fs, attacker, receiver, target, base, excludes=excludes, weakness_resistance=weakness_resistance,
                                                resistance=resistance, orders=orders, reduction=reduction)
        if copies is not None:
            raise res.question("self_excluding_power_copies", copies)
        one_works = self_excluding_applied(res, fs, attacker, receiver, target, base, excludes=excludes, weakness_resistance=weakness_resistance, resistance=resistance, orders=orders,
                                           reduction=reduction)
    else:
        one_works = ()
    modifiers = base_modifiers if ignored is not None else with_stadium_coin(res, frame, target, base_modifiers)
    if ignored is None:
        primal_dream_questions(res, frame, attacker, receiver, target, base, modifiers, weakness_resistance, resistance, orders, reduction)  # v0.122: FE3・PM1・PM2
    if frame.kind is FrameKind.RETALIATION:
        calming_retaliation_question(res, fs, attacker, receiver, base, target, weakness_resistance, resistance)
    while True:
        try:
            calc = compute_damage(state, attacker, receiver, base, modifiers, weakness_resistance=weakness_resistance, orders=orders, resistance=resistance,
                                  reduction=reduction, optional_used=optional)
            break
        except TypeReadingsDiffer as differ:
            raise type_question(res, differ, f"ワザ {frame.attack_key} のダメージの計算（ワザを使うポケモンの色と受けるポケモンの弱点・抵抗力）") from None
        except DamageOrderRequired as need:
            # v0.35: p.321 の同じ段階に、順番によって結果が変わる効果が重なった（「つるぎのまい」・「きあいだめ」と「なきつく」など）。計算の順番は
            # DAMAGE_STEP_CHOOSER のプレイヤーが決める（p.321。SC15）。決定を出せる呼ぶ側（ダメージの要素）に返す。出せない呼ぶ側では v0.34 と同じ問いで止める
            if order_decision:
                raise
            raise res.question("damage_step_order", f"ポケモン {attacker.pokemon_id}・{need.step} 段階の効果 {[m.label for m in need.modifiers]}") from None
        except DamageReductionRequired as need:
            # v0.66（docs/optional-trainers-v0.66.md 2 章）: お上品攻撃の「のぞむなら、そのダメージを好きなだけ小さくしてよい」（5 段階）。0 より小さくすることで結果が
            # 変わるなら CA1。減らせるダメージがなければ（5 段階で 0 以下）決定を出さずに減らさない。決定を出せる呼ぶ側（ワザのダメージの要素。v0.575:
            # 順に与えるダメージの並び・返す効果のダメージも）に返し、出せない呼ぶ側ではエンジンの未対応として止める
            if need.below_zero:
                raise res.question("charity_below_zero", f"ポケモン {attacker.pokemon_id}・5 段階のダメージ {need.value}") from None
            if len(need.choices) == 1:
                reduction = 0
                continue
            if reduction_decision and res.dry_run:
                # v0.575: 先読みは、計算の結果が違う量をすべて試す（決定を出す呼ぶ側にもどさずに、ここで選んで続ける）
                reduction = res.oracle.choose(reduction_outcomes(need.choices, lambda amount: compute_damage(
                    state, attacker, receiver, base, modifiers, weakness_resistance=weakness_resistance, orders=orders, resistance=resistance, reduction=amount)))
                continue
            if reduction_decision or order_decision and frame.kind is FrameKind.ATTACK:
                raise
            raise res.question("damage_reduction_decision", f"ポケモン {attacker.pokemon_id}・{frame.kind.value} の枠のダメージ {need.value}") from None
        except DamageOptionRequired as need:
            # v0.119: 8 段階の使うかを選ぶ効果（［シェルアーマー］）。選ぶのは受けるポケモンの持ち主
            if need.reason == OPTION_AMBIGUOUS:
                raise res.question("damage_option_timing", f"ポケモン {receiver.pokemon_id}・使わない計算の最終ダメージ {sorted(need.finals)}") from None
            if optional_decision and frame.kind is FrameKind.ATTACK:
                need.reduction = reduction
                raise
            raise res.question("damage_option_element", f"ポケモン {receiver.pokemon_id}・{frame.kind.value} の枠のダメージ（{need.value}）") from None
    if calc.nonpositive_differs:
        # v0.119（HS1）: 0 以下のダメージに来た「「40」以下のダメージは、すべて「10」になる」を当てはめるかで結果が変わる
        raise res.question("hard_shell_nonpositive", f"ポケモン {receiver.pokemon_id}・{list(calc.nonpositive_at_most)}（当てはめない {calc.final}・当てはめる "
                                                       f"{calc.nonpositive_alternative}）")
    pulse = None if ignored is not None else dark_pulse_modifier(res, fs, attacker, receiver_player, receiver, target, calc)
    if pulse is not None:
        # v0.124: ［わるいはどう］の 6 段階の追加をふくめて計算し直す（決まった順番・使うかの答えは同じものを使う。追加をふくめると決定・順番が要るなら DP1）
        modifiers = [*modifiers, pulse]
        try:
            calc = compute_damage(state, attacker, receiver, base, modifiers, weakness_resistance=weakness_resistance, orders=orders, resistance=resistance,
                                  reduction=reduction, optional_used=optional)
        except (TypeReadingsDiffer, DamageOrderRequired, DamageReductionRequired, DamageOptionRequired):
            raise res.question("dark_pulse_timing", f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}（追加のあとの計算に決定が要る）",
                               UnsupportedError(E.DARK_PULSE_TIMING_CODE, f"ポケモン {attacker.pokemon_id}: {E.DARK_PULSE_TIMING_REASON}")) from None
    if target == SELF:
        trainer_self_bonus_question(res, attacker, receiver, base, modifiers, calc.final, weakness_resistance, orders, resistance,
                                    None if calc.optional_choice is None or not calc.optional_choice[1] else calc.optional_choice[2])
    if calc.final > 0 and defender_effects and receiver_player != frame.player:
        reflect_shield_overlap(res, fs, receiver)
    if calc.final > 0 and defender_effects:
        timed_guard_overlap(res, fs, receiver_player, receiver)  # v0.109（GO1）。リフレクトシールドとの重なりは上の RF1
    if calc.final > 0 and defender_effects and not reaches(res, fs, receiver_player, receiver, DAMAGE_ELEMENT, amount=calc.final, amount_private=private_amount):
        fs.evaded[receiver.pokemon_id] = calc.final
        res.trace.record(DamageEvaded(frame.id, receiver.pokemon_id, calc.final))
        note_receipt(res, fs, receiver_player, receiver, voided=(DAMAGE_ELEMENT, VOID_EVADED))
        return DamageResult(target, receiver_player, receiver.pokemon_id, False, None, receiver.damage >= hp_of(state, receiver), evaded=True)
    if calc.final > 0 and defender_effects and not timed_guard_passes(res, fs, receiver_player, receiver, calc.final, private=private_amount):
        # v0.109: ぬるぬる・かわす・ブリンク。そのダメージだけを受けない（ワザ全体を無効にしない。``fs.evaded`` に入れない。T19b の「受けない」とは別）
        res.trace.record(DamageEvaded(frame.id, receiver.pokemon_id, calc.final))
        note_receipt(res, fs, receiver_player, receiver, voided=(DAMAGE_ELEMENT, VOID_DODGED))
        return DamageResult(target, receiver_player, receiver.pokemon_id, False, None, receiver.damage >= hp_of(state, receiver), dodged=True,
                            guard=TimedDamageGuard.kind)
    if calc.final > 0 and defender_effects and receiver_player != frame.player and not damage_guard_passes(res, fs, receiver_player, receiver, calc.final,
                                                                                                         private=private_amount):
        res.trace.record(DamageEvaded(frame.id, receiver.pokemon_id, calc.final))
        note_receipt(res, fs, receiver_player, receiver, voided=(DAMAGE_ELEMENT, VOID_DODGED))
        return DamageResult(target, receiver_player, receiver.pokemon_id, False, None, receiver.damage >= hp_of(state, receiver), dodged=True)
    if calc.final > 0 and defender_effects and receiver_player != frame.player and reflect_shield_holds(res, fs, receiver_player, receiver, attacker, calc.final,
                                                                                                        private=private_amount):
        # v0.83: 「リフレクトシールド」の「おもて」。このダメージの要素で受けるダメージはない（のせない。受けたときの効果・きぜつ・こんじょうの写しもない）
        res.trace.record(DamageEvaded(frame.id, receiver.pokemon_id, calc.final))
        note_receipt(res, fs, receiver_player, receiver, voided=(DAMAGE_ELEMENT, VOID_REFLECTED))
        return DamageResult(target, receiver_player, receiver.pokemon_id, False, None, receiver.damage >= hp_of(state, receiver), dodged=True)
    # v0.65: ［ベンチガード］（控えポケモンが受けるダメージを計算したあと・のせる前。受けるときの候補（送る効果・こんじょうの写し）は、もとのポケモンが受ける量で集める）
    guarded = ()
    if target in BENCH_TARGETS and calc.final >= 10:
        guarded = bench_guard_answer(res, fs, attacker, receiver_player, receiver, calc.final, target, weakness_resistance=weakness_resistance,
                                     resistance=resistance, guard=guard, guard_suspend=guard_suspend)
    elif guard:
        raise RuntimeError(f"［ベンチガード］の答え {guard} が、控えポケモンの 10 以上のダメージではない（続きの情報の誤り）")
    final = calc.final - 10 * len(guarded)
    deferred: list[Deferred] = []
    by_opponent = receiver_player != frame.player
    if final > 0:
        res.trace.record(WindowOpened(Window.DAMAGE_RECEIVING, frame.id))
        deferred = receiving(res, fs, receiver_player, receiver, final)
    if final > 0 and receiver.damage >= hp_of(state, receiver):
        # v0.81（FB1）。v0.294: 続行規約があれば、ここでハチマキのコインを投げる（「おもて」なら残りHP 10 で、このダメージを受ける）
        focus_band_timing(res, receiver, "HP 以上になったあとにさらにダメージを受ける", FOCUS_BAND_LATER_DAMAGE_PATH)
        if receiver.damage >= hp_of(state, receiver):
            knockout_survival_after_damage(res, fs, receiver)  # v0.110（KS1。HP 以上にした「きぜつ」しない効果の範囲の外のダメージのときだけ）
    before = receiver.damage
    receiver.damage += final
    fs.applied[receiver.pokemon_id] = final
    extra: dict[str, Any] = {}
    added = tuple((m.step, m.source, m.amount) for m in calc.modifiers if m.operation == ADD)
    if added:
        extra["modifiers"] = added
    replaced = tuple((m.step, m.source, m.amount) for m in calc.modifiers if m.operation == SET)
    if replaced:
        # v0.27: 「その数にする」効果（「つるぎのまい」の 2 段階）。加える数の modifiers と混ぜない（(段階, 発生源のカード, その数)）
        extra["damage_set"] = replaced
    multiplied = tuple((m.step, m.source, m.amount) for m in calc.modifiers if m.operation == MULTIPLY)
    if multiplied:
        # v0.35: 「数をかける」効果（「きあいだめ」の 2 段階）。(段階, 発生源のカード, かける数)
        extra["damage_multiplied"] = multiplied
    zeroed = tuple((m.step, m.source, m.amount) for m in calc.modifiers if m.operation == ZERO_IF_BELOW)
    if zeroed:
        # v0.45: 「決まった数より小さければ 0 にする」効果（「かたくなる」の 8 段階）。(段階, 発生源のカード, しきい値)
        extra["damage_zero_below"] = zeroed
    # v0.46: 常にはたらく特殊能力・「リフレクター」の計算（docs/continuous-powers-v0.46.md 3 章）。どれも計算したときだけ書く（v0.45 までのログの形は変えない）
    zeroed_large = tuple((m.step, m.source, m.amount) for m in calc.modifiers if m.operation == ZERO_IF_AT_LEAST)
    if zeroed_large:
        extra["damage_zero_at_least"] = zeroed_large  # ［なぞのかべ］。(段階, 発生源のカード, しきい値)
    capped = tuple((m.step, m.source, m.threshold, m.amount) for m in calc.modifiers if m.operation == SET_IF_AT_LEAST)
    if capped:
        extra["damage_set_if_at_least"] = capped  # ［ふしぎなバリアー］。(段階, 発生源のカード, しきい値, その数)
    capped_small = tuple((m.step, m.source, m.threshold, m.amount) for m in calc.modifiers if m.operation == SET_IF_AT_MOST)
    if capped_small:
        extra["damage_set_if_at_most"] = capped_small  # v0.119: ［かたいから］。(段階, 発生源のカード, しきい値, その数)
    if calc.optional_choice is not None and calc.optional_choice[1]:
        # v0.119: 8 段階の使うかを選ぶ効果（［シェルアーマー］）を選べた（使ったかどうか）。選べなかった（使わない計算で 0 以下）ときは書かない
        option = next(m for m in modifiers if m.optional and m.source == calc.optional_choice[0])
        extra["damage_option"] = ((option.step, option.source, option.amount, int(calc.optional_choice[2])),)
    halved = tuple((m.step, m.source, "up" if m.operation == HALVE_UP else "down") for m in calc.modifiers if m.operation in (HALVE_UP, HALVE_DOWN))
    if halved:
        extra["damage_halved"] = halved  # ［くつろぐかおり］（切り上げ）・「リフレクター」（切りすて）。(段階, 発生源のカード, 丸め)
    if calc.reduction:
        # v0.66: お上品攻撃で小さくした量（(段階, 発生源のカード, 減らした数)）。減らさなかったら書かない（v0.65 までのログの形は変えない）
        extra["damage_reduced"] = ((5, calc.reduced_by[0], calc.reduction),)
    if orders:
        # v0.35: 順番の決定で選んだ計算の順番（(段階, その段階の変更効果の名前を計算した順に)）
        extra["step_orders"] = tuple((step, tuple(m.label for m in calc.modifiers if m.step == step)) for step in sorted(orders))
    if calc.stopped_after_step_2:
        extra["stopped_after_step_2"] = True
    if calc.weakness_multiplier is not None:
        extra["weakness_multiplier"] = calc.weakness_multiplier  # v0.90: のろいマーカーの「×4」（共通のルールの数のときは書かない。v0.89 までのログの形は変えない）
    extra.update(E.weakness_resistance_log(calc))  # v0.102: 特殊能力で影響を受けなかった弱点・抵抗力（その力がなければ当てはめていたときだけ）
    if target != OPPONENT_ACTIVE:
        extra.update(target=target, pokemon_id=receiver.pokemon_id, effect=str(frame.attack_key))
    if not defender_effects:
        extra["ignore_defender_effects"] = True  # v0.60: 「スピードスター」（弱点・抵抗力も計算しない）
        if ignore_scope == IGNORE_UNSTATED:
            extra["ignore_effects_scope"] = IGNORE_UNSTATED  # v0.89: 「だましうち」（FA1 の読み方で変わらないことを確かめた。スピードスターのログの形は変えない）
    if not weakness_resistance:
        extra["ignore_weakness_resistance"] = True  # v0.31
    elif not resistance:
        extra["ignore_resistance"] = True  # v0.45
        if lens is not None:
            extra["resistance_ignored_by"] = lens  # v0.81: ピントレンズ
    if log_extra:
        extra.update(log_extra)
    if guarded:
        extra["bench_guard"] = tuple((pid, 10) for pid in guarded)  # v0.65: かわりに受けたサイドン（計算した最終ダメージは steps の最後。のせたのは amount）
    record_self_excluding(res, frame, receiver, one_works)
    state.add_event(
        "damage",
        player=receiver_player,
        pokemon=receiver.card,
        amount=final,
        steps=calc.steps,
        weakness=calc.weakness_applied,
        resistance=calc.resistance_applied,
        total_damage=receiver.damage,
        **extra,
    )
    note_receipt(res, fs, receiver_player, receiver, damage=final)  # v0.62: 受けたダメージ（最終ダメージ。0 でも受けた要素として記録する）
    remove_on_damage(state, receiver_player, receiver, final)  # v0.60: 「かげぶんしん」はダメージを受けたら消える
    res.trace.record(DamageApplied(frame.id, frame.damage_class, frame.source_pid, receiver.pokemon_id, receiver_player, final,
                                   before, receiver.damage, by_opponent))
    track_ko(res, fs, receiver, before)
    note_damage_ko(res, fs, receiver, before)  # v0.81: きあいのハチマキ・学習装置（ワザの分類のダメージで HP 以上になった）
    for pid in guarded:
        # v0.65: ［ベンチガード］のサイドンが、そのダメージのうちの 10 をかわりに受ける（計算し直さない。BG1 で変わる場合は止めた）。かわりに受けた 10 で、もう一度［ベンチガード］・
        # 「ダメージを受けたとき」の効果の候補を集めない（どの順番でも、のる組み合わせは同じ。実装上の正規化）
        holder = state.find_pokemon(pid)[1]
        held = holder.damage
        holder.damage += 10
        state.add_event("bench_guard", player=receiver_player, pokemon=holder.card, pokemon_id=pid, from_pokemon_id=receiver.pokemon_id, amount=10,
                        total_damage=holder.damage, effect=str(frame.attack_key))
        note_receipt(res, fs, receiver_player, holder, damage=10)
        remove_on_damage(state, receiver_player, holder, 10)
        res.trace.record(DamageApplied(frame.id, frame.damage_class, frame.source_pid, pid, receiver_player, 10, held, holder.damage, by_opponent))
        track_ko(res, fs, holder, held)
        note_damage_ko(res, fs, holder, held)
    fs.pending.extend(deferred)
    if target == OPPONENT_ACTIVE and final > 0:
        trainer_poison_after_damage(res, attacker, receiver_player, receiver, fs)
    return DamageResult(target, receiver_player, receiver.pokemon_id, False, final, receiver.damage >= hp_of(state, receiver))


def _amount_privacy(private: bool) -> dict:
    """v0.95（docs/private-looks-deck-movement-v0.95.md 4 章）: 基本となるダメージが見た手札の中身で決まるワザ（ゴーストの「ポルターガイスト」）のダメージの要素で、受けなかった
    ダメージの量を書くログ（``attack_evaded``・``damage_guard_check``・``reflect_shield_check`` の ``amount``）の印 ``amount_private``。観戦者にはその量を見せない（見たプレイヤーと
    手札の持ち主は、手札の中身を知っている。``observation.PRIVATE_FIELDS``）。印のないワザのログの形は v0.94 と同じ。のせたダメージ（ログ ``damage``）はワザの結果で公開。"""
    return {"amount_private": True} if private else {}


def damage_guard_passes(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, final: int, *, private: bool = False) -> bool:
    """v0.60: 「かげぶんしん」（R団のストライク。``state.TailsDamageGuard``）。``pokemon``（持ち主 ``owner``）がこの効果を持っていれば、相手プレイヤー（``owner`` の相手。
    ワザ・返す効果を使うプレイヤー）がコインを 1 枚投げ、「おもて」なら True（ダメージを受ける）、「うら」なら False（そのダメージを受けない）。効果がなければ True（コインなし）。

    - 「ダメージを受ける時」は、相手のワザのダメージの要素で最終ダメージが 0 より大きいとき（呼ぶ側が確かめる。最終ダメージが 0 なら「ダメージを受けなかった」（p.319・p.321）
      ので投げない。v0.9 の T21 と同じ読み方）。要素を無効にする効果（かたまる・バリアー）・「とうめい」で受けないと決まったなら、その前に終わっている
    - ダメージ以外の効果は「そのまま」なので、受けないのはこのダメージの要素だけ（ワザ全体を無効にしない。``fs.evaded`` に入れない（T19b の「受けない」とは別））
    - 「とうめい」と同じポケモンに重なることは、今の対応カードでは起こらない（R団のストライクは「とうめい」を持たず、［へんしん］で写す特殊能力は TF1 で止まる）ので、
      重なったら ``RuntimeError``（順番を推測しない）
    - コインは効果ごとではなくダメージの要素ごとに投げる（同じワザでもう一度ダメージを受ける時も、効果が残っていればまた投げる）。「おもて」でダメージを受けたら効果は消える
      （``deal_damage`` が ``remove_on_damage`` を呼ぶ）ので、同じワザのあとのダメージには投げない"""
    guard = tails_damage_guard(pokemon)
    if guard is None:
        return True
    if pokemon.pokemon_id in fs.reception:
        raise RuntimeError(f"ポケモン {pokemon.pokemon_id} に「とうめい」と「かげぶんしん」が重なった（今の対応カードでは起こらない。エンジンの不具合）")
    state = res.state
    frame = fs.frame
    flips = flip_coins(state, 1 - owner, 1, source="persistent_effect", effect=str(frame.attack_key), card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    received = flips.results[0] is CoinSide.HEADS
    state.add_event("damage_guard_check", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, flipped_by=1 - owner,
                    persistent_effect=guard.kind, source_card=guard.source_card, created_turn=guard.created_turn, effect=str(frame.attack_key),
                    amount=final, result=flips.results[0].value, received=received, **_amount_privacy(private))
    return received


def timed_guards_for(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay) -> tuple[TimedDamageGuard, ...]:
    """v0.109: 持ち主 ``owner`` の ``pokemon`` が受けるこのダメージの要素（開いた枠 ``fs``）に当たる、受けるときのコインで防ぐ期限つきの効果（今の番にはたらくもの）。

    - 範囲（``TimedDamageGuard.scope``）は発生元（v0.103 の ``Incoming``）で決める: どちらもワザの分類（宣言したワザ・返す効果）のダメージだけ。「相手のワザによる」（ぬるぬる・
      かわす）は実際の使い手（``Incoming.player``）が持ち主でないもの、「ワザによる」（ブリンク）は使い手を問わない。今の番のプレイヤーでは決めない
    - 特殊能力のダメージ・こんらん・どく・トレーナー・ダメージカウンターをのせる・移す効果は ``deal_damage`` を通らないので当たらない"""
    guards = timed_damage_guards(res.state, pokemon)
    if not guards:
        return ()
    incoming = incoming_of(fs)
    if incoming.damage_class is not DamageClass.ATTACK:
        return ()
    return tuple(g for g in guards if g.scope == GUARD_SCOPE_ATTACK or incoming.player != owner)


def timed_guard_flipper(guard: TimedDamageGuard, owner: int) -> int:
    """v0.109: 受けるときのコインで防ぐ期限つきの効果のコインを投げるプレイヤー。説明が「相手プレイヤー」と書く（ぬるぬる）なら持ち主 ``owner`` の相手、「このカードの持ち主」と書く
    （かわす）なら持ち主。書かない（ブリンク）なら持ち主（記録上の規約: v0.2d の「ワザの説明のコインは、ワザを使うポケモン側のプレイヤーが投げる」を、効果を与えたワザを使った側
    （持ち主）に当てはめた実装上の扱い。個別の裁定ではない。コインの結果は共通の乱数で決まり、投げる人はログの ``coin_flip``・``timed_damage_guard_check`` の記録だけを変える）。"""
    return 1 - owner if guard.flipper == GUARD_FLIPPER_OPPONENT else owner


def timed_guard_overlap(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay) -> None:
    """v0.109（GO1）: このダメージの要素（最終ダメージが 0 より大きい。呼ぶ側が確かめる）に当たる受けるときのコインで防ぐ期限つきの効果（``timed_guards_for``）があり、受けるときにコインで
    受けないと決めるほかの効果（もう 1 つの期限つきの効果・「かげぶんしん」（相手のワザのとき）・はたらいている「とうめい」）も当たるなら、どのコインも投げる前に問い
    ``damage_guard_overlap``（GO1。``UNRESOLVED_DAMAGE_GUARD_OVERLAP``）で止める。どれを先に投げるか・先のコインのあとに次を投げるか・「かげぶんしん」が消えるかが記録から決まらない
    （片方を無視する・確率でまとめる・順番を決めて投げる処理にしない）。リフレクトシールドとの重なりは RF1（``reflect_shield_overlap``。この前に確かめる）。状態・乱数・ログを変えない。"""
    guards = timed_guards_for(res, fs, owner, pokemon)
    if not guards:
        return
    others = ["受けるときのコインで防ぐ期限つきの効果"] * len(guards)
    if tails_damage_guard(pokemon) is not None and incoming_of(fs).player != owner:
        others.append("かげぶんしん")
    if pokemon.pokemon_id in fs.reception or E.evasion_power(res.state, pokemon) is not None:
        others.append("とうめい")
    if len(others) > 1:
        raise res.question("damage_guard_overlap", f"ポケモン {pokemon.pokemon_id}（{'・'.join(others)}）")


def timed_guard_passes(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, final: int, *, private: bool = False) -> bool:
    """v0.109（docs/timed-damage-guards-v0.109.md 4 章）: 受けるときのコインで防ぐ期限つきの効果（``TimedDamageGuard``）。``pokemon``（持ち主 ``owner``）がこのダメージの要素に当たる効果を
    持てば（``timed_guards_for``）、投げる人（``timed_guard_flipper``）がコインを 1 枚投げ（``coin_flip`` の ``source`` は ``"persistent_effect"``。ログ ``timed_damage_guard_check``）、
    効果の面（``prevent_on``）なら False（そのダメージを受けない）、ほかの面なら True（ダメージを受ける。効果は消えない）。当たる効果がなければ True（コインなし）。

    - 「ダメージを受けるとき」は、最終ダメージが 0 より大きいとき（呼ぶ側が確かめる。0 なら「ダメージを受けなかった」（p.319・p.321）ので投げない。かげぶんしん・T21 と同じ読み方）。
      要素を無効にする効果（かたまる・バリアー）・「とうめい」で受けないと決まったなら、その前に終わっている。お上品攻撃・計算の順番の決定のあとの計算の結果で決める
    - コインはダメージの要素ごと（かげぶんしん・リフレクトシールドと同じ単位。「とうめい」の 1 匹 1 ワザ 1 回ではない）。効果は消えないので、同じワザのもう 1 つのダメージの要素でも
      また投げる。決定の前の要素で投げたコインは、決定のあとに投げ直さない（このコインのあとに同じ要素の中の決定はない。バトル場のポケモンだけが持つので［ベンチガード］は当たらない）
    - 防ぐのはそのダメージの要素だけ（ワザ全体を無効にしない。``fs.evaded`` に入れない（T19b の「受けない」とは別））
    - ほかの受けるときのコインで受けないと決める効果と重なれば、呼ぶ側がこの前に止める（``timed_guard_overlap``・``reflect_shield_overlap``）。ここで重なっていればエンジンの不具合"""
    guards = timed_guards_for(res, fs, owner, pokemon)
    if not guards:
        return True
    state = res.state
    frame = fs.frame
    incoming = incoming_of(fs)
    if len(guards) > 1 or (tails_damage_guard(pokemon) is not None and incoming.player != owner) or pokemon.pokemon_id in fs.reception \
            or (reflect_shield(state, pokemon) is not None and incoming.player != owner):
        raise RuntimeError(f"ポケモン {pokemon.pokemon_id} に受けるときのコインで受けないと決める効果が重なった（``timed_guard_overlap``・``reflect_shield_overlap`` が先に止めるはず。"
                           "エンジンの不具合）")
    guard = guards[0]
    flipper = timed_guard_flipper(guard, owner)
    flips = flip_coins(state, flipper, 1, source="persistent_effect", effect=str(frame.attack_key), card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    result = flips.results[0]
    received = result.value != guard.prevent_on
    state.add_event("timed_damage_guard_check", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, flipped_by=flipper,
                    persistent_effect=guard.kind, source_card=guard.source_card, created_turn=guard.created_turn, prevent_on=guard.prevent_on,
                    flipper=guard.flipper, scope=guard.scope, effect=str(frame.attack_key), attacker=incoming.player, attacker_pokemon_id=incoming.source_pid,
                    amount=final, result=result.value, received=received, **({"retaliation": True} if frame.kind is FrameKind.RETALIATION else {}),
                    **_amount_privacy(private))
    return received


REFLECT_SHIELD_RETURN = C.EffectDefinition(
    "reflect_shield", C.Origin.PERSISTENT_EFFECT, C.Mode.AUTOMATIC, C.Timing.DEFER, frozenset({Window.AFTER_DAMAGE_ELEMENTS}), frozenset(), "now", False,
    "damage_source", "reflect_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,
)


def reflect_shield_holds(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, attacker: PokemonInPlay, final: int, *,
                         private: bool = False) -> bool:
    """v0.83: 「リフレクトシールド」（ひかるミュウツー。``state.ReflectShield``）。``pokemon``（持ち主 ``owner``）が今この効果を持ち、相手のワザによるダメージ（最終ダメージが 0 より
    大きい。呼ぶ側が確かめる）を受けるとき、持ち主がコインを 1 枚投げ（``coin_flip`` の ``source`` は ``"persistent_effect"``。ログ ``reflect_shield_check``）、「おもて」なら
    True（このダメージの要素で受けるダメージはない）。相手（ダメージを与えたポケモン）に与える ``amount`` は、このワザのダメージの要素のあとの窓で与える（``fs.pending`` に
    送る効果を加える。``reflect_damage_to_damage_source``）。効果がない・「うら」なら False（ダメージを受ける。効果は消えない）。

    - 「受けるとき」は、要素を無効にする効果（かたまる・バリアー）・「とうめい」・「かげぶんしん」で受けないと決まったあと、［ベンチガード］・ダメージをのせる前（呼ぶ側の順番）。
      最終ダメージが 0 なら「ダメージを受けなかった」（p.319・p.321）ので投げない
    - 「かげぶんしん」・「とうめい」と同じポケモンに重なる（v0.84 の A2。ゆびをふるで両方のワザを写す）と、どちらのコインを先に投げるかが決まらないので、呼ぶ側が先に
      ``reflect_shield_overlap``（RF1）で止める（コインの前。順番を推測しない）
    - 送る効果の ``received`` には、コインの時点のダメージを与えたポケモンのダメージを書く（与える時点までにそのポケモンのダメージが変わっていれば、20 を与える時点で結果が
      変わりうるので止める。``reflect_damage_to_damage_source``）"""
    shield = reflect_shield(res.state, pokemon)
    if shield is None:
        return False
    if tails_damage_guard(pokemon) is not None or pokemon.pokemon_id in fs.reception or timed_damage_guards(res.state, pokemon):
        raise RuntimeError(f"ポケモン {pokemon.pokemon_id} に「リフレクトシールド」と「かげぶんしん」・「とうめい」・受けるときのコインで防ぐ期限つきの効果が重なった"
                           "（``reflect_shield_overlap`` が先に止めるはず。エンジンの不具合）")
    state = res.state
    frame = fs.frame
    flips = flip_coins(state, owner, 1, source="persistent_effect", effect=str(frame.attack_key), card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    held = flips.results[0] is CoinSide.HEADS
    state.add_event("reflect_shield_check", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, persistent_effect=shield.kind,
                    source_card=shield.source_card, created_turn=shield.created_turn, effect=str(frame.attack_key), attacker=frame.player,
                    attacker_pokemon_id=attacker.pokemon_id, amount=final, result=flips.results[0].value, reflected=held, **_amount_privacy(private))
    if held:
        instance = C.EffectInstance(REFLECT_SHIELD_RETURN, owner, pokemon.pokemon_id, pokemon.card, implementation=shield)
        fs.pending.append(Deferred(instance, frame.id, attacker.damage))
        res.trace.record(CandidateFound(Window.DAMAGE_RECEIVING, REFLECT_SHIELD_RETURN.name, pokemon.pokemon_id, frame.id))
    return held


def reflect_shield_overlap(res: Resolution, fs: FrameState, pokemon: PokemonInPlay) -> None:
    """v0.84（docs/light-powers-evolution-v0.84.md 2 章の A2）: 相手のワザによるダメージ（最終ダメージが 0 より大きい。呼ぶ側が確かめる）を受けるポケモンに、「リフレクトシールド」と、
    受けるときにコインで受けないと決める効果（「かげぶんしん」の ``TailsDamageGuard``・はたらいている「とうめい」）が重なっていれば、どのコインも投げる前に問い
    ``reflect_shield_overlap``（RF1）で止める。どちらかを優先する・片方を無視する形にしない（先のコインの結果で、あとのコインを投げるか・20 を返すかが変わる）。
    「とうめい」と「かげぶんしん」の重なり（v0.60）・どちらか 1 つだけの場面は、今までどおり。

    v0.109: 受けるときのコインで防ぐ期限つきの効果（``TimedDamageGuard``。ぬるぬる・かわす・ブリンク）も、受けるときにコインで受けないと決める効果として数える（同じ問い RF1。
    リフレクトシールドは相手のワザのダメージだけなので、どの範囲の効果も当たる）。"""
    if reflect_shield(res.state, pokemon) is None:
        return
    others = []
    if tails_damage_guard(pokemon) is not None:
        others.append("かげぶんしん")
    if timed_damage_guards(res.state, pokemon):
        others.append("受けるときのコインで防ぐ期限つきの効果")
    if pokemon.pokemon_id in fs.reception or E.evasion_power(res.state, pokemon) is not None:
        others.append("とうめい")
    if others:
        raise res.question("reflect_shield_overlap", f"ポケモン {pokemon.pokemon_id}（リフレクトシールドと{'・'.join(others)}）")


def reflect_damage_to_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.83: 「リフレクトシールド」の「おもて」の「相手に20ダメージを与え」。効果を与えたワザ（``ReflectShield.attack_index``）によるダメージとして、ダメージを与えたポケモン
    （相手の対戦ポケモン）に与える（返す効果の枠（ワザの分類）を起こし、``deal_damage`` で弱点・抵抗力・ディフェンダーなどを計算する。v0.12 の「ほのおのかべ」と同じ処理）。
    ログ ``reflect_shield_damage``。

    - 時点: そのワザのダメージの要素のあとの窓（ダメージ以外の効果の前）。説明は「受けるとき」に与えると書くので、コインを投げた時点と、この窓のあいだにダメージを与えた
      ポケモンのダメージが変わったら（同じワザの自分へのダメージ・ほかの「ダメージを受けたとき」の効果）、20 をどちらの時点で与えるかで結果（きぜつの原因・返す効果の対象）が
      変わりうるので、問い ``reflect_shield_timing``（RS1）で止める（先読みが宣言の前に見つける）。変わらなければ、どちらの時点でも同じ
    - ダメージを与えたポケモンがすでに HP 以上なら与えない（ログ ``reflect_shield_skipped``。C15 と同じ読み方。上の確かめで、コインの時点でもすでに HP 以上）"""
    state = res.state
    instance = deferred.instance
    shield = instance.implementation
    attacker = _damage_source(res, fs, "「リフレクトシールド」のダメージ")
    holder_found = state.find_pokemon(instance.pokemon_id)
    if holder_found is None or holder_found[0] != instance.owner:
        raise RuntimeError(f"「リフレクトシールド」の効果を持つポケモン {instance.pokemon_id} が場にいない（エンジンの不具合）")
    if attacker.damage != deferred.received:
        raise res.question("reflect_shield_timing", f"ポケモン {attacker.pokemon_id}（コインの時点のダメージ {deferred.received}・窓の時点 {attacker.damage}）")
    key = AttackKey(effect_attack_card(state, shield), shield.attack_index)
    base = {
        "player": instance.owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "persistent_effect": shield.kind, "source_card": shield.source_card,
        "effect": str(key), "trigger": str(fs.frame.attack_key), "attacker": fs.frame.player, "attacker_pokemon": attacker.card,
        "attacker_pokemon_id": attacker.pokemon_id,
    }
    if attacker.damage >= hp_of(state, attacker):
        state.add_event("reflect_shield_skipped", **base, reason=RETALIATION_TARGET_KNOCKED_OUT)
        return
    if state.players[1 - instance.owner].active is not attacker:
        raise RuntimeError(f"「リフレクトシールド」のダメージの相手が、ワザを使ったポケモン {attacker.pokemon_id} ではない（エンジンの不具合）")
    state.add_event("reflect_shield_damage", **base, amount=shield.amount)
    _deal_returned_damage(res, fs, deferred, attacker, key, shield.amount)


def _damage_outcome(compute, orders, reduction, optional=None):
    """v0.97: 読み方の比べ（DF1）に使う、ダメージの計算の結果。最終ダメージと、要る決定（同じ段階の順番・お上品攻撃の減らす量）とその答えごとの結果（``compute(orders, reduction, optional)`` は
    ``DamageCalculation``）。色の読み方で変わるなら ``("type_readings",)``。状態を変えず、乱数を使わない。v0.119: 受けるポケモンの使うかを選ぶ効果（［シェルアーマー］）の決定も、答え
    （使わない・使う）ごとの結果を並べる。"""
    try:
        return ("final", compute(orders, reduction, optional).final)
    except TypeReadingsDiffer:
        return ("type_readings",)
    except DamageReductionRequired as need:
        return ("reduce", need.below_zero, tuple(_damage_outcome(compute, orders, choice, optional) for choice in need.choices))
    except DamageOrderRequired as need:
        return ("order", need.step, tuple(m.label for m in need.modifiers),
                tuple(_damage_outcome(compute, {**(orders or {}), need.step: order}, reduction, optional) for order in step_orders(len(need.modifiers))))
    except DamageOptionRequired as need:
        if need.reason == OPTION_AMBIGUOUS:
            return ("option_ambiguous", need.value, tuple(sorted(need.finals)))
        return ("option", tuple(_damage_outcome(compute, orders, reduction, used) for used in (False, True)))


def self_excluding_applied(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver: PokemonInPlay, target: str, base: int, **options) -> tuple:
    """v0.471（docs/play-convention-tr143-v0.471.md）: 続行規約で、同じ力の 2 匹以上の候補のうち 1 つだけがはたらくとしたダメージ（規約がなければ DF1 で止まるもの）なら、力ごとの
    (候補の場の番号, 記録のための代表) の並び。そうでなければ空。状態を変えない。"""
    state = res.state
    if E.self_excluding_one_works(state) is None or self_excluding_copies_question(res, fs, attacker, receiver, target, base, strict=True, **options) is None:
        return ()
    groups = {key: tuple(holder.pokemon_id for _, holder, _, _ in members) for key, members in E.self_excluding_groups(E.continuous_powers(state, attack_status=res.attack_status)).items()}
    relevant = E.self_excluding_readings(state, attacker, receiver, attack_status=res.attack_status)[0] or {}
    return tuple((groups[key], groups[key][0]) for key in groups if key in relevant)


def record_self_excluding(res: Resolution, frame, receiver: PokemonInPlay, one_works: tuple) -> None:
    """v0.471: 同じ力が 1 つだけはたらくとした続行規約の記録を、ダメージの記録の直前に書く。"""
    if one_works:
        from ..conventions import record_application

        lookup = E.self_excluding_one_works(res.state)
        for candidates, representative in one_works:
            record_application(res.state, lookup, player=frame.player, source=str(frame.attack_key), pokemon_ids=candidates, pokemon_id=representative,
                               target=receiver.pokemon_id, element=E.SELF_EXCLUDING_MODIFIER_PATH)


def self_excluding_copies_question(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver: PokemonInPlay, target: str, base: int, *,
                                   excludes: tuple, weakness_resistance: bool, resistance: bool, orders=None, reduction: int | None = None, strict: bool = False) -> str | None:
    """v0.97（DF1。docs/unown-research-idfnj-v0.97.md 8 章）: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」の常にはたらく特殊能力（``self_excluding``。［DARK df］・
    ［NORMAL df］）が、このダメージにはたらきうる 2 匹以上のとき、どれがはたらくか（1 つもはたらかないか）の読み方（``effects.self_excluding_readings``。0 と各候補）で、受けるダメージ・
    要る決定（``_damage_outcome``）が変わるなら、その違い（理由の文の一部）。変わらなければ None。

    ``excludes`` は除く効果の範囲の読み方（ふつうのダメージは ``(None,)``、スピードスターは ``(EXCLUDE_DEFENDER_HELD, EXCLUDE_DEFENDER_SIDE)``、だましうち（ブラッキー）も同じ 2 つ
    （すべての効果を除く読み方 B には特殊能力がない）、ヤミカラスのだましうちは ``(EXCLUDE_DEFENDER_HELD,)``）。範囲の読み方を 1 つに決めたうえで、どれがはたらくかの読み方で変わるか
    を比べる（範囲の読み方だけで変わる場合は SS1・FA1 が見る）。無視される力も、はたらいている候補として数える（無視される力を存在しなかったことにして、ほかの候補がはたらく読み方を
    暗黙に選ばない）。状態を変えず、乱数を使わない。v0.471: 続行規約があれば、1 つだけはたらく読み方のあいだだけで比べる（``strict`` が真なら、規約があっても厳密側の読み方で比べる）。"""
    state = res.state
    frame = fs.frame
    readings = E.self_excluding_readings(state, attacker, receiver, attack_status=res.attack_status, strict=strict)
    if len(readings) <= 1:
        return None
    for exclude in excludes:
        outcomes = {}
        for copies in readings:
            modifiers = with_stadium_coin(res, frame, target, attack_modifiers_of(res, frame, attacker, receiver, target, exclude=exclude, copies=copies))
            receiving = E.receiving_of(state, receiver, exclude=exclude)  # v0.102

            def compute(o, r, u=None, m=modifiers, g=receiving):
                return same_for_type_readings(state, (attacker, receiver), lambda views: calculate_with_stadium(
                    state, base, views[0], views[1], m, receiving=g, weakness_resistance=weakness_resistance, orders=o, resistance=resistance, reduction=r,
                    optional_used=u))

            outcomes[E.copies_label(copies)] = _damage_outcome(compute, orders, reduction)
        if len(set(outcomes.values())) > 1:
            scope = "" if exclude is None else f"（除く範囲 {exclude}）"
            return f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}{scope}・読み方ごとの結果 {outcomes}"
    return None


def speed_star_scope_question(res: Resolution, attack_key, attacker: PokemonInPlay, receiver: PokemonInPlay, base: int, modifiers, orders, resistance: bool,
                              reduction: int | None = None) -> None:
    """v0.60（SS1）: 「スピードスター」の「相手の持っている…その他の効果」が、相手の対戦ポケモン自身が持っている効果だけか、相手プレイヤーの場のほかのポケモンが持っている
    効果（常にはたらく特殊能力。エリカのフシギソウの［くつろぐかおり］の「すべてのワザのダメージ」）も含むかは、印刷の文面・kyuura の記録から決まらない（太字の「相手」の
    定義（p.320）は相手の対戦ポケモンだが、「相手の持っている」という言い方を扱う記録はない。v0.33 の CD4 と同じ理由で決めない）。2 つの読み方（``EXCLUDE_DEFENDER_HELD``・
    ``EXCLUDE_DEFENDER_SIDE``）で最終ダメージ（または順番の決定の要否）が変わるときだけ止める（問い ``speed_star_scope``。v0.96 まではコードのない問い。v0.97 から、ベンチの
    アンノーン[N] の［NORMAL df］（相手の場のほかのポケモンの特殊能力）で起こるので、停止コード ``UNRESOLVED_SPEED_STAR_SCOPE`` にした（問い・分類は変えていない））。"""
    state = res.state
    side = attack_damage_modifiers(state, attacker, receiver, attack=attack_key, attack_status=res.attack_status, exclude=EXCLUDE_DEFENDER_SIDE)
    if tuple(side) == tuple(modifiers):
        return
    finals = set()
    for variant, exclude in ((modifiers, EXCLUDE_DEFENDER_HELD), (side, EXCLUDE_DEFENDER_SIDE)):
        receiving = E.receiving_of(state, receiver, exclude=exclude)  # v0.102: 除く範囲を問い合わせまで運ぶ
        finals.add(_finals_over_reductions(lambda r, v=variant, g=receiving: same_for_type_readings(state, (attacker, receiver), lambda views: calculate_with_stadium(state,
            base, views[0], views[1], v, receiving=g, weakness_resistance=False, orders=orders, resistance=resistance, reduction=r)), reduction))
    if len(finals) > 1:
        raise res.question("speed_star_scope", f"ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}")


def _finals_over_reductions(compute, reduction: int | None):
    """``compute(reduction)`` の最終ダメージ（v0.66。比べる問い（SS1）が使う）。お上品攻撃の減らす量がまだ決まっていなければ、選べる量ごとの最終ダメージの並び
    （どの量を選んでも 2 つの読み方で同じかを比べる）。順番の決定・色の読み方で求められなければ None。"""
    try:
        return compute(reduction).final
    except (TypeReadingsDiffer, DamageOrderRequired):
        return None
    except DamageOptionRequired as need:
        # v0.119: 受けるポケモンの使うかを選ぶ効果（［シェルアーマー］）の決定が要る（決定を出す処理は ``deal_damage``）。比べる値は、その決定の形（どちらの読み方でも同じかを見る）
        return ("option", need.reason, need.value, tuple(sorted(need.finals)))
    except DamageReductionRequired as need:
        outcomes = []
        for choice in need.choices:
            try:
                outcomes.append(compute(choice).final)
            except (TypeReadingsDiffer, DamageOrderRequired):
                outcomes.append(None)
        return ("reduce", need.below_zero, tuple(outcomes))


def trainer_self_bonus_question(res: Resolution, attacker: PokemonInPlay, receiver: PokemonInPlay, base: int, modifiers, final: int,
                                weakness_resistance: bool, orders, resistance: bool, optional: bool | None = None) -> None:
    """v0.56（MS1。docs/trainer-decisions-turn-effects-v0.56.md 7 章）: トレーナー「カスミ」の「「カスミのポケモン」が使うワザが対戦ポケモンにダメージを与える時、…+20」を、
    ワザを使うポケモン自身（自分のバトル場の対戦ポケモン）へのダメージ（カスミのジュゴンの「とっしん」の「自分にも20ダメージ」）に当てはめるかは、印刷の文面（「対戦ポケモン」は
    お互いのバトル場のポケモン。控えポケモンだけを除くと書く）・kyuura の記録で決まらない。当てはめるかどうかで最終ダメージが変わるときだけ止める（問い ``trainer_self_bonus``）。
    当てはめない計算（``attack_damage_modifiers`` は自分へのダメージに +20 を入れない）の結果 ``final`` と、+20 を 6 段階に加えた計算を比べる。"""
    from ..damage import DamageModifier
    from ..effects import trainer_attack_damage_bonuses

    state = res.state
    bonuses = trainer_attack_damage_bonuses(state, attacker)
    if not bonuses:
        return
    extra = tuple(DamageModifier(step=6, amount=amount, label=state.card_def(record.source_card).name_ja, source=record.source_card) for record, amount in bonuses)
    try:
        receiving = E.receiving_of(state, receiver)  # v0.102
        # v0.119: 使うかを選ぶ効果（［シェルアーマー］）は、実際の計算で決めた答え（``optional``）で比べる
        alternative = same_for_type_readings(state, (attacker, receiver), lambda views: calculate_with_stadium(state,
            base, views[0], views[1], (*modifiers, *extra), receiving=receiving, weakness_resistance=weakness_resistance, orders=orders,
            resistance=resistance, optional_used=optional)).final
    except (TypeReadingsDiffer, DamageOrderRequired, DamageOptionRequired):
        alternative = None
    if alternative != final:
        raise res.question("trainer_self_bonus", f"ポケモン {attacker.pokemon_id} の自分へのダメージ（{final} か {alternative}）")


def trainer_poison_after_damage(res: Resolution, attacker: PokemonInPlay, owner: int, receiver: PokemonInPlay, fs: FrameState | None = None) -> None:
    """v0.56（docs/trainer-decisions-turn-effects-v0.56.md 5 章）: トレーナー「キョウ」の「この番に、「キョウのポケモン」が、ワザによって相手の対戦ポケモンにダメージを
    与えたら、ダメージを受けたポケモンを「どく」状態にする」。ワザのダメージの要素が相手の対戦ポケモンに 0 より大きいダメージをのせた直後に呼ぶ（``deal_damage``。無効・
    「とうめい」・最終ダメージ 0・控えポケモンへのダメージでは呼ばない）。

    - 「キョウのポケモン」は、ダメージを与える時点のワザを使うポケモンの今の姿の名前（``effects.trainer_poison_effects``）。相手のワザとして使うワザ（ちょうのうりょく）も、
      使ったのが「キョウのポケモン」なら当てはまる
    - どく状態にするのは ``conditions.poison``（通常のどく。［めんえき］で防ぐ。すでにどく状態なら重ならない。特殊などく状態なら通常のどくになる（v0.3a の #14））。何枚
      使っていても、1 つのダメージで 1 回（同じ結果）。トレーナーの効果なので「ワザをうけない」状態・「とうめい」は評価しない（ダメージをのせたあとなので、ダメージを受けて
      いる）
    - 受けたポケモンがこのダメージで HP 以上なら、きぜつするポケモンなのでどく状態にしない。ただし、そのポケモンがきぜつの判定で使える効果（こんじょう）を持つなら、
      「おもて」で残ったポケモンが受けるかが決まらない（G37 と同じ問い ``ko_prevention_attack_effect``。そのダメージにともなう効果を受けるか）
    - どく状態にしたポケモンを ``res.trainer_poisoned`` に記録する（同じワザのあとの要素がこのポケモンを受けるダメージの違うどく状態にするとき、順番が決まらない。KG1。
      ``programs.Status`` が聞く）"""
    from ..conditions import poison
    from ..effects import trainer_poison_effects

    state = res.state
    records = trainer_poison_effects(state, attacker)
    if not records:
        return
    if knocked_by_hp(state, receiver):
        knockout_survival_timing(res, receiver, f"HP 以上になったあとのトレーナー「{state.card_def(records[0].source_card).name_ja}」のどく")  # v0.110（KS1）
        for instance in C.in_window(state, Window.KO_CHECK, owner, receiver, res.catalog):
            if instance.definition.timing is C.Timing.OFFER and res.ko_prevention_able.get(receiver.pokemon_id) and not C.offer_stopped(state, instance, receiver):
                raise res.question("ko_prevention_attack_effect", f"ポケモン {receiver.pokemon_id}（トレーナー「{state.card_def(records[0].source_card).name_ja}」のどく）")
        return
    poison(state, owner, receiver, effect=records[0].card_id)
    if fs is not None and receiver.conditions.poison is not None and E.status_immunity(state, owner, receiver) is None:
        # v0.62: このワザのダメージにともなう、トレーナーの効果のどく（受けた記録の C に入れる。オニスズメの「オウムがえし」は、どくのような続く効果を返すときに止める）
        note_receipt(res, fs, owner, receiver, reached=E.POISON)
    if receiver.conditions.poison is not None:
        res.trainer_poisoned.add(receiver.pokemon_id)


def calming_retaliation_question(res: Resolution, fs: FrameState, attacker: PokemonInPlay, receiver: PokemonInPlay, base: int, target: str,
                                 weakness_resistance: bool, resistance: bool) -> None:
    """返す効果のダメージ（ほのおのかべ・こうらがえし・クロスカウンター。前の番のワザの効果）に、ワザが使われた時の特殊状態で決める常にはたらく特殊能力
    （［くつろぐかおり］の「ワザが使われた時、すでに…」）が当てはまりうるとき（v0.46。CP1）。返すダメージは「こうらがえし」などのワザによるダメージ
    （GR-2000-P321-ATTACK-DAMAGE）だが、「ワザが使われた時」が返す効果を与えた前の番のワザか、きっかけになったこの番のワザかは決まらず、前の番のワザのときの
    特殊状態は記録していない。場所・かがくへんかガスの条件を満たす特殊能力があり、特殊状態によって当てはめるかどうかで最終ダメージ（または順番の決定の要否）が
    変わるなら止める（問い ``calming_retaliation``）。変わらなければ（半分にしても同じ数・特殊能力がない）止めない。"""
    if calming_retaliation_differs(res.state, fs.frame.attack_key, attacker, receiver, base, target, weakness_resistance, resistance):
        raise res.question("calming_retaliation", f"返すダメージ {base}（ポケモン {attacker.pokemon_id} → ポケモン {receiver.pokemon_id}）")


def calming_retaliation_differs(state: GameState, attack_key, attacker: PokemonInPlay, receiver: PokemonInPlay, base: int, target: str,
                                weakness_resistance: bool, resistance: bool) -> bool:
    """CP1 の比べ（v0.64。``calming_retaliation_question`` から分けた。先読みの「うら」が出るまで投げるコインの組も同じ関数で比べる）。状態を変えず、乱数を使わない。"""
    from ..effects import status_at_attack_powers

    if not status_at_attack_powers(state):
        return False
    every = frozenset(p.pokemon_id for player in state.players for p in player.in_play())
    # v0.48: 色の読み方（VS1）が 2 つあるポケモンは、読み方の組ごとに比べる（どれかの組で当てはめるかどうかで変われば止める。読み方の違いそのものは deal_damage が VS1 で見る）
    readings = [(a, r) for a in definition_views(state, attacker) for r in definition_views(state, receiver)]
    by_reading: list[set] = [set() for _ in readings]
    receiving = E.receiving_of(state, receiver)  # v0.102
    for snapshot in (frozenset(), every):  # 当てはめる読み方・当てはめない読み方
        modifiers = attack_damage_modifiers(state, attacker, receiver, attack=attack_key, bench=target in BENCH_TARGETS, attack_status=snapshot)
        for outcomes, (attacker_def, receiver_def) in zip(by_reading, readings):
            try:
                outcomes.add(_finals_over_reductions(lambda r, a=attacker_def, d=receiver_def, m=modifiers: calculate_with_stadium(
                    state, base, a, d, m, receiving=receiving, weakness_resistance=weakness_resistance, resistance=resistance, reduction=r), None))
            except DamageOrderRequired:
                outcomes.add(None)
    return any(len(outcomes) > 1 for outcomes in by_reading)


def _receiving_candidates(res: Resolution, frame, owner: int, pokemon: PokemonInPlay):
    """「ダメージを受けるとき」の窓の候補のうち、枠のダメージの分類・相手のワザか・場所の条件に合うもの（v0.64。``receiving`` から分けた）。状態を変えない。"""
    state = res.state
    for instance in C.in_window(state, Window.DAMAGE_RECEIVING, owner, pokemon, res.catalog):
        definition = instance.definition
        if frame.damage_class not in definition.trigger_classes:
            continue
        if definition.by_opponent and owner == frame.player:
            continue
        if definition.active_only and state.players[owner].active is not pokemon:
            continue  # v0.42: バトル場で受けたときだけ（ぼうぎょかふん）
        if definition.opponent_turn_only and owner == state.current_player:
            continue  # v0.81: 相手の番に受けたときだけ（はんげきのツメ。返す効果のダメージを自分の番に受けたときは当たらない）
        yield instance


def deferred_receivers(res: Resolution, frame, owner: int, pokemon: PokemonInPlay) -> list:
    """``receiving`` が送る効果として集めるもの（``Timing.DEFER``・はたらいている・同じ定義は最初の 1 つ）と同じ候補（v0.64。状態・解決の記録・こんじょうの写しを
    変えない。先読みの「うら」が出るまで投げるコインの組が使う）。"""
    found: list = []
    for instance in _receiving_candidates(res, frame, owner, pokemon):
        definition = instance.definition
        if definition.timing is C.Timing.DEFER and C.working(res.state, instance, pokemon):
            if any(other.definition is definition for other in found):
                continue
            found.append(instance)
    return found


def receiving(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, received: int) -> list[Deferred]:
    """「ダメージを受けるとき」の窓: 受けるポケモンの効果のうち、この枠のダメージの分類・相手のワザかで候補になるものを集める。

    - 送る効果（``Timing.DEFER``。はんげき・返す効果）は、受けるときの状態ではたらいていれば候補（特殊状態は「すでに」の時点。
      ガス・はたらく番も今）。
    - 任意の効果（``Timing.OFFER``。こんじょう）は、受けるときの特殊状態を写す（ガスはきぜつの判定の時点で見る。v0.13 と同じ）。
    """
    state = res.state
    frame = fs.frame
    found: list[Deferred] = []
    for instance in _receiving_candidates(res, frame, owner, pokemon):
        definition = instance.definition
        if definition.timing is C.Timing.OFFER and definition.decision_kind == REACTION_SWITCH:
            # v0.65: ［にげこむ］。ダメージを受けるときの特殊状態（「すでに」）で使えるかを決め、使えるなら、ダメージの要素のあと・ダメージ以外の効果の前に聞く候補にする
            # （``programs.offer_flee``）。同じワザで同じポケモンが 2 回受けても候補は 1 つ（どちらの答えも同じ時点で聞くので、まとめても結果は同じ）
            if not C.blocked_by_status(instance, pokemon) and all(entry[1] != pokemon.pokemon_id for entry in res.flee_offers):
                key = instance.power_key
                res.flee_offers.append((owner, pokemon.pokemon_id, key.card_id, key.power_index, int(frame.kind is FrameKind.RETALIATION)))
                res.trace.record(CandidateFound(Window.DAMAGE_RECEIVING, definition.name, pokemon.pokemon_id, frame.id))
            continue
        if definition.timing in (C.Timing.OFFER, C.Timing.KO_RETURN):
            # v0.13 と同じく、受けるたびに写しを書きかえる（同じポケモンが 1 つのコマンドで 2 回受けることは今の対応カードでは起こらない）。v0.117: ［ときわたり］も同じ写し
            # （ダメージを受けたとき、すでにねむり・マヒ・こんらんだったか）
            res.ko_prevention_able[pokemon.pokemon_id] = not C.blocked_by_status(instance, pokemon)
            res.trace.record(CandidateFound(Window.DAMAGE_RECEIVING, definition.name, pokemon.pokemon_id, frame.id))
            continue
        if definition.timing is C.Timing.DEFER and C.working(state, instance, pokemon):
            if any(d.instance.definition is definition for d in found):
                continue  # 同じ定義の 2 つめ（同じカードに同じ種類の特殊能力が 2 つ）は v0.13 と同じく最初の 1 つ
            found.append(Deferred(instance, frame.id, received))
            res.trace.record(CandidateFound(Window.DAMAGE_RECEIVING, definition.name, pokemon.pokemon_id, frame.id))
    return found


def reaches(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, element: str, *, amount: int | None = None,
            amount_private: bool = False) -> bool:
    """受ける前の置きかえ（とうめい）の窓（v0.13 の ``attack_reaches`` と同じ結果・ログ・乱数）。1 つの枠で 1 匹 1 回（T4）。v0.95: ``amount_private`` なら、受けなかった
    ダメージの量（ログ ``attack_evaded`` の ``amount``）は対戦するプレイヤーだけに見える（``_amount_privacy``）。"""
    state = res.state
    frame = fs.frame
    if element not in ATTACK_ELEMENTS:
        raise ValueError(f"受ける要素の種類 {element!r} は未定義")
    if element != DAMAGE_ELEMENT and fs.pending:
        raise RuntimeError(f"効果の要素 {element} の前に、送る効果が残っている（窓の位置の誤り。エンジンの不具合）")
    window = Window.BEFORE_DAMAGE if element == DAMAGE_ELEMENT else Window.BEFORE_EFFECT
    if pokemon.pokemon_id in res.secret_lost or (state.is_face_down(pokemon) and designate(res, fs, owner, pokemon, element) is None):
        # v0.67: うらのカード（マチスの秘策）は、効果を受ける時におもてにする。「たねポケモン」でなければトラッシュしたので、この要素の対象はいない（ログは
        # ``secret_plan_revealed``・``secret_plan_discarded``。前にトラッシュしたなら、何も残さない）
        return False
    if element != DAMAGE_ELEMENT and res.fled and frame.kind is FrameKind.ATTACK and (
            pokemon.pokemon_id in res.fled or pokemon.pokemon_id in res.fled.values()):
        # v0.65: ［にげこむ］で入れ替えたポケモンは、そのワザによる「ダメージ以外の効果」を受けない（p.100 の最新の説明。v0.18b の記録の再利用）。かわりに出たポケモンにも、
        # その効果を移さない（もとの対象ではない）。コイン・「とうめい」の判定はしない
        fled = pokemon.pokemon_id in res.fled
        state.add_event("flee_effect_skipped", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, effect=str(frame.attack_key), element=element,
                        reason="fled" if fled else "replacement")
        if fled:
            note_receipt(res, fs, owner, pokemon, voided=(element, VOID_FLED))
        return False
    if element != DAMAGE_ELEMENT:
        # v0.31: 効果の要素を無効にする効果（「ワザをうけない」状態。バリアー）。「とうめい」より先（ダメージの要素の無効（first_void）と同じ順番）
        incoming = incoming_of(fs)
        void = first_void(res, incoming, owner, pokemon, Window.BEFORE_EFFECT)
        if void is not None:
            state.add_event("effect_prevented", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, effect=str(frame.attack_key),
                            element=element, persistent_effect=void.implementation.kind, source_card=void.implementation.source_card,
                            **void_source_log(void, incoming))
            res.trace.record(DamageVoided(frame.id, pokemon.pokemon_id, void.name))
            reason = VOID_ATTACK_BARRIER if Window.BEFORE_DAMAGE in void.definition.windows else VOID_EFFECT_ONLY  # v0.80: エフェクトガード
            note_receipt(res, fs, owner, pokemon, voided=(element, reason))
            return False
    memo = fs.reception.get(pokemon.pokemon_id)
    if memo is None:
        instance = None
        for candidate in C.in_window(state, window, owner, pokemon, res.catalog):
            if candidate.definition.timing is C.Timing.REPLACE and C.working(state, candidate, pokemon):
                instance = candidate
                break
        if instance is None:
            _note_reached(res, fs, owner, pokemon, element)
            return True
        if any(pid != pokemon.pokemon_id for pid in fs.reception):
            _evasion_order_continue(res, fs, owner, pokemon)
        res.trace.record(Activated(window, instance.name, pokemon.pokemon_id, frame.id))
        flips = flip_coins(state, owner, 1, source="power", effect=str(instance.power_key), card=pokemon.card, pokemon_id=pokemon.pokemon_id)
        evaded = flips.results[0] is CoinSide.HEADS
        memo = not evaded
        fs.reception[pokemon.pokemon_id] = memo
        state.add_event(
            "evade_check",
            player=owner,
            pokemon=pokemon.card,
            pokemon_id=pokemon.pokemon_id,
            power=str(instance.power_key),
            attacker=frame.player,
            attacker_pokemon_id=frame.source_pid,
            effect=str(frame.attack_key),
            element=element,
            result=flips.results[0].value,
            evaded=evaded,
        )
    if not memo:
        extra = {} if amount is None else {"amount": amount, **_amount_privacy(amount_private)}
        state.add_event(
            "attack_evaded", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, effect=str(frame.attack_key), element=element, **extra
        )
        note_receipt(res, fs, owner, pokemon, voided=(element, VOID_EVADED))
    else:
        _note_reached(res, fs, owner, pokemon, element)
    return memo


def _board_position(state, owner: int, pid: int) -> int | None:
    """v0.283: 持ち主 ``owner`` の場での並びの位置（バトル場 0、ベンチは 1 から並びの順）。その場にいなければ None。"""
    player = state.players[owner]
    if player.active is not None and player.active.pokemon_id == pid:
        return 0
    return next((i + 1 for i, p in enumerate(player.bench) if p.pokemon_id == pid), None)


SWITCHED_IN_PATH = "switched_in"  # v0.362: T27 の続行規約の経路（同じワザの効果で入れ替わったポケモン）


def _switched_in_for(state: GameState, owner: int, pokemon: PokemonInPlay, earlier) -> bool:
    """v0.362: ``earlier`` が 1 匹で、今のワザ（最後のログ ``attack`` のあと）の効果でそのポケモンと入れ替わって、``pokemon`` が対戦ポケモンになったか（ログ ``forced_switch``）。状態を変えない。"""
    if state.players[owner].active is not pokemon or len(earlier) != 1:
        return False
    for event in reversed(state.log):
        if event["kind"] == "attack":
            return False
        if event["kind"] == "forced_switch" and event.get("player") == owner:
            return event.get("new_active_pokemon_id") == pokemon.pokemon_id and event.get("old_active_pokemon_id") == earlier[0]
    return False


def _evasion_order_continue(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay) -> None:
    """v0.283（docs/play-convention-tr34-v0.283.md）: 1 つのワザで、2 匹目からの「とうめい」を持つポケモンがダメージ・効果を受けるとき（T27）。状態の規約集合に続行規約があり、
    コインを投げる順が、同じ持ち主の場のバトル場 → ベンチの並びの順になっている（このワザでコインを投げたポケモンが、どれも同じ持ち主の場で、このポケモンより前に並ぶ）なら、
    規約を当てた記録を書いて続ける（呼ぶ側がこのポケモンのコインを投げる）。そうでなければ今までどおり止める。状態を変えるのは記録だけ。
    v0.362（docs/play-convention-tr71-v0.362.md。決定用の一覧の J5）: 同じワザの効果で、コインを投げたポケモンと入れ替わって対戦ポケモンになったポケモンも、その経路を持つ続行規約があれば、
    受ける順（入れ替えのあと）に投げる。"""
    from ..conventions import continuation_for, continuation_for_path, record_application
    from .questions import QUESTIONS

    state, frame = res.state, fs.frame
    lookup = continuation_for(state, QUESTIONS["multiple_evasion"].code)
    earlier = [pid for pid in fs.reception if pid != pokemon.pokemon_id]
    here = _board_position(state, owner, pokemon.pokemon_id)
    positions = [_board_position(state, owner, pid) for pid in earlier]
    if (lookup is None or here is None or any(p is None or p >= here for p in positions)) and _switched_in_for(state, owner, pokemon, earlier):
        lookup = continuation_for_path(state, QUESTIONS["multiple_evasion"].code, SWITCHED_IN_PATH)
        positions = []
    if lookup is None or here is None or any(p is None or p >= here for p in positions):
        raise res.question("multiple_evasion", f"枠 {frame.id}")
    record_application(state, lookup, player=frame.player, source=str(frame.attack_key), target_owner=owner, target=pokemon.pokemon_id, pokemon_ids=tuple(earlier))


def _note_reached(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay, element: str) -> None:
    """v0.62: 効果の要素が届いた（受ける）ことを受けた記録に加える。ダメージの要素は ``deal_damage`` がのせたあとに記録する（ここでは何もしない）。特殊状態にする要素で、
    受けるポケモンが特殊状態にならない（［めんえき］）なら、受けなかった要素として記録する。"""
    if element == DAMAGE_ELEMENT:
        return
    if element in (E.POISON, E.SLEEP, E.PARALYSIS, E.CONFUSION) and E.status_immunity(res.state, owner, pokemon) is not None:
        note_receipt(res, fs, owner, pokemon, voided=(element, VOID_IMMUNE))
        return
    note_receipt(res, fs, owner, pokemon, reached=element)


# ---------------------------------------------------------------- ダメージの要素のあとの窓（送る効果）


def restore_deferred(res: Resolution, fs: FrameState, entries) -> list[Deferred]:
    """決定をまたいで運んだ送る効果（v0.34。``AttackRun.suspend`` の ``carry``）を、今の場の効果から作り直す。決定を待つ間は場が変わらないので、
    受けたときに候補になった効果（持ち主・持つポケモン・定義の名前）は今も同じポケモンにある。見つからない・2 つ以上なら、続きの情報の誤り。

    受けたときの「はたらいているか」（特殊状態の「すでに」・ガス・はたらく番）は受けたときに確かめたので、ここで確かめ直さない（``receiving``）。"""
    restored = []
    for owner, pokemon_id, name, received in entries:
        located = res.state.find_pokemon(pokemon_id)
        if located is None or located[0] != owner:
            raise RuntimeError(f"運んだ送る効果 {name} の持ち主 {owner} のポケモン {pokemon_id} が場にいない（続きの情報の誤り）")
        matches = carried_instances(res.state, owner, located[1], name, res.catalog)
        if len(matches) != 1:
            raise RuntimeError(f"運んだ送る効果 {name} が、ポケモン {pokemon_id} に {len(matches)} つある（続きの情報の誤り）")
        restored.append(Deferred(matches[0], fs.frame.id, received))
    return restored


def carried_instances(state: GameState, owner: int, pokemon: PokemonInPlay, name: str, catalog: C.Catalog = C.DEFAULT_CATALOG) -> list[C.EffectInstance]:
    """運んだ送る効果の名前 ``name`` に当たる、今の場のポケモン ``pokemon`` の効果（``restore_deferred`` と不変条件 ``engine._carried_deferred_problems`` が共通に使う）。

    ふつうの送る効果は「ダメージを受けたとき」の窓（``DAMAGE_RECEIVING``）の候補から探す。v0.84（docs 2 章の A1）: 「リフレクトシールド」の「おもて」の 20（``REFLECT_SHIELD_RETURN``）は、
    受けるときにコインを投げて「おもて」と決まったものだけが送る効果になり、窓の候補には入らない（候補にすると 2 回返す）ので、今そのポケモンにはたらいている
    ``ReflectShield`` から作り直す（コインは投げ直さない。決定を待つ間は場が変わらないので、効果は同じポケモンにある）。"""
    if name == REFLECT_SHIELD_RETURN.name:
        shield = reflect_shield(state, pokemon)
        return [] if shield is None else [C.EffectInstance(REFLECT_SHIELD_RETURN, owner, pokemon.pokemon_id, pokemon.card, implementation=shield)]
    return [instance for instance in C.in_window(state, Window.DAMAGE_RECEIVING, owner, pokemon, catalog)
            if instance.definition.name == name and instance.definition.timing is C.Timing.DEFER]


def _same_effect_for_separate_damages(res: Resolution, fs: FrameState, pending) -> bool:
    """v0.356（docs/play-convention-tr65-v0.356.md）: このワザで、同じポケモンが 2 つのダメージを別々に受ける続行規約（HR1）の記録があり、送る効果がどれもそのポケモンの同じ効果か。
    同じ効果をダメージごとに 1 回ずつはたらかせるだけなので、順番の問い（C34・C35）は起こらない。状態を変えない。"""
    from .questions import QUESTIONS

    if fs.fired or len({(d.instance.owner, d.instance.pokemon_id, d.instance.name) for d in pending}) != 1:
        return False
    code = QUESTIONS["lightning_bolt_units"].code
    for event in reversed(res.state.log):
        if event["kind"] == "attack":
            return False
        if event["kind"] == "convention_applied" and event.get("code") == code:
            return event["pokemon_id"] == pending[0].instance.pokemon_id
    return False


def fire_pending(res: Resolution, fs: FrameState) -> None:
    """枠の「ダメージの要素のあと」の窓（p.89）: 送る効果を処理する。2 つ以上なら順番が原典で決まらない（C34・C35）。同じポケモンの同じ効果がダメージごとに 1 回ずつはたらくとき
    （``_same_effect_for_separate_damages``）だけは、受けた順に 1 つずつ処理する。v0.369: 処理した効果が決定を出すなら、残りを ``fs.pending`` に残して止まり（``fs.repeating``。続きの
    情報の枠の値で運ぶ）、答えのあとに同じ位置で窓を開き直して続ける（v0.368 までは、残りの効果を失っていた。docs/repeated-damage-trigger-v0.369.md）。"""
    if not fs.pending:
        return
    if not fs.repeating:
        pending = tuple(fs.pending)
        res.trace.record(WindowOpened(Window.AFTER_DAMAGE_ELEMENTS, fs.frame.id))
        if len(pending) + fs.fired > 1 and not _same_effect_for_separate_damages(res, fs, pending):
            # v0.31: 1 つのワザの中で、効果の要素をはさんで 2 回目にはたらいた「ダメージを受けたとき」の効果（わるいギャロップの「ひばしら」で
            # 対戦ポケモンと控えポケモンの両方の「はんげき」など）も、同じ問い（C34・C35）。``fs.fired`` は決定をまたいで運ぶ
            raise res.question("multiple_deferred_effects", f"{[d.instance.name for d in pending]}（この枠ですでに {fs.fired}）")
    while fs.pending:
        deferred = fs.pending.pop(0)
        fs.fired += 1
        fs.repeating = bool(fs.pending)
        res.trace.record(Activated(Window.AFTER_DAMAGE_ELEMENTS, deferred.instance.name, deferred.instance.pokemon_id, fs.frame.id))
        ACTIONS[deferred.instance.definition.action](res, fs, deferred)


def deferred_order_lookup(res: Resolution, fs: FrameState):
    """v0.285（docs/play-convention-tr36-v0.285.md）: ワザの枠のダメージの要素のあとの窓で、送る効果を持ち主が選んだ順に処理する続行規約 ``PC-DAMAGE-TRIGGERS-OWNER-ORDER@1``
    （C34・C35）を引く。当てるのは、選んだ順に処理している途中（``fs.ordering``）か、窓を開くときに、送る効果が 2 つ以上で、この枠でまだ送る効果を処理しておらず、どれも同じ
    持ち主で、効果を持つポケモンが重ならないとき。ほかは None（呼ぶ側は今までどおり ``fire_pending`` で、2 つ以上なら止める）。状態を変えない。"""
    from ..conventions import continuation_for
    from .questions import QUESTIONS

    lookup = continuation_for(res.state, QUESTIONS["multiple_deferred_effects"].code)
    if fs.ordering:
        if lookup is None or not fs.pending:
            raise RuntimeError("送る効果を選んだ順に処理している途中なのに、続行規約・残りの効果がない（エンジンの不具合）")
        return lookup
    pending = fs.pending
    if len(pending) < 2 or fs.fired or lookup is None:
        return None
    if len({d.instance.owner for d in pending}) != 1 or not _held_together(res, fs, pending):
        return None
    return lookup


SAME_POKEMON_EFFECTS_PATH = "same_pokemon_effects"  # v0.570: C34・C35 の続行規約の経路（1 匹のポケモンに、違う効果が 2 つ以上ある）
EACH_DAMAGE_PATH = "each_damage"  # v0.571: 同じ規約の経路（1 匹のポケモンの同じ効果が、1 つのワザの別々のダメージで 2 回以上はたらく）


def _held_together(res: Resolution, fs: FrameState, pending) -> bool:
    """v0.570（docs/play-convention-tr168-v0.570.md。決定用の一覧の AE5）: 送る効果 ``pending`` を、効果を持つポケモンの重なりから見て、持ち主が選んだ順に処理できるか。どれも違うポケモンの効果なら
    真（v0.285）。1 匹に違う効果が 2 つ以上あるなら、その経路を持つ続行規約があるとき。v0.571（docs/play-convention-tr169-v0.571.md。決定用の一覧の AE6）: 同じポケモンの同じ効果が 2 つ以上あるなら、
    その経路を持つ続行規約があるとき（受けるたびに 1 回ずつ、受けた順にはたらく。HR1 の規約の場面は、今までどおり ``fire_pending``）。状態を変えない。"""
    from ..conventions import continuation_for_path
    from .questions import QUESTIONS

    pairs = [(d.instance.pokemon_id, d.instance.name) for d in pending]
    if len({pid for pid, _ in pairs}) == len(pairs):
        return True
    code = QUESTIONS["multiple_deferred_effects"].code
    if len(set(pairs)) < len(pairs) and (_same_effect_for_separate_damages(res, fs, pending) or continuation_for_path(res.state, code, EACH_DAMAGE_PATH) is None):
        return False
    return len({pid for pid, _ in pairs}) == len(set(pairs)) or continuation_for_path(res.state, code, SAME_POKEMON_EFFECTS_PATH) is not None


RETURNED_DAMAGE_PATH = "returned_damage"  # v0.368: 返すダメージの枠の窓（C34・C35 の続行規約の経路）


def returned_order_lookup(res: Resolution, fs: FrameState):
    """v0.368（docs/play-convention-tr77-v0.368.md）: 返すダメージの枠 ``fs`` の窓で、送る効果を持ち主が選んだ順に処理する続行規約（C34・C35 の、経路 ``returned_damage`` を持つもの）を引く。
    条件はワザの枠（``deferred_order_lookup``）と同じ。窓の途中で決定を出せない処理（``res.window_decisions`` が偽）では None。状態を変えない。"""
    from ..conventions import continuation_for_path
    from .questions import QUESTIONS

    if not res.window_decisions or deferred_order_lookup(res, fs) is None:
        return None
    return continuation_for_path(res.state, QUESTIONS["multiple_deferred_effects"].code, RETURNED_DAMAGE_PATH)


class DeferredOrderRequest(Exception):
    """v0.285・v0.368: 次に処理する送る効果を、持ち主に選ばせる（窓を開いた ``programs.fire_or_suspend`` が決定 ``DEFERRED_ORDER`` を出し、答えのあとに同じ窓を続ける）。"""

    def __init__(self, owner: int, holders: tuple[int, ...]):
        super().__init__(owner, holders)
        self.owner = owner
        self.holders = holders


class DeferredEffectRequest(Exception):
    """v0.570: 次に処理する、1 匹のポケモン ``holder`` の送る効果を、持ち主に選ばせる（決定 ``DEFERRED_EFFECT``。``names`` は違う効果の、見せる名前）。"""

    def __init__(self, owner: int, holder: int, names: tuple[str, ...]):
        super().__init__(owner, holder, names)
        self.owner = owner
        self.holder = holder
        self.names = names


def deferred_label(state: GameState, instance: C.EffectInstance) -> str:
    """v0.570: 送る効果の、プレイヤーに見せる名前（特殊能力・つけているトレーナー・続く効果を与えたワザ）。どれも公開。"""
    if instance.power_key is not None:
        key = instance.power_key
        return state.definitions[key.card_id].powers[key.power_index].name_ja
    source = instance.implementation
    if isinstance(source, tuple):
        return state.card_def(source[0].card).name_ja
    return state.definitions[effect_attack_card(state, source)].attacks[source.attack_index].name_ja


def _still_held(state: GameState, deferred: Deferred) -> bool:
    """v0.570: 先に処理した効果のあとも、残りの送る効果 ``deferred`` があるか（持つポケモンが場にいて、どうぐの効果なら、そのカードがまだついている）。"""
    instance = deferred.instance
    found = state.find_pokemon(instance.pokemon_id)
    if found is None or found[0] != instance.owner:
        return False
    return not isinstance(instance.implementation, tuple) or instance.implementation[0] in found[1].trainers


def fire_ordered(res: Resolution, fs: FrameState, lookup) -> None:
    """v0.285（docs/play-convention-tr36-v0.285.md）: C34・C35 の続行規約 ``lookup``。ダメージの要素のあとの窓の送る効果（同じ持ち主の 2 つ以上）を、持ち主が選んだ順に 1 つずつ
    処理する。窓を開いたときに 1 回だけ規約の記録（持ち主・枠のワザ・効果を持つポケモンの番号）を書く。残りが 2 つ以上なら、次に処理する効果を持つポケモンを持ち主に聞く
    （``DeferredOrderRequest``。先読みは答えを選んで続ける）。残りが 1 つならそれを処理する。処理した効果が決定を出す（［ぶんれつ］・［だつりょくえき］）なら、残りを運んで止まり、
    答えのあとに同じ位置で窓を開き直して続ける。v0.368: 返すダメージの枠でも同じ処理を使う。"""
    from ..conventions import record_application

    owner = fs.pending[0].instance.owner
    if not fs.ordering:
        res.trace.record(WindowOpened(Window.AFTER_DAMAGE_ELEMENTS, fs.frame.id))
        record_application(res.state, lookup, player=owner, source=str(fs.frame.attack_key), pokemon_ids=tuple(d.instance.pokemon_id for d in fs.pending))
        fs.ordering = True
    while fs.pending:
        deferred = fs.pending[0]
        choice, res.deferred_choice = res.deferred_choice, None
        picked, res.deferred_effect = res.deferred_effect, None
        holders = tuple(dict.fromkeys(d.instance.pokemon_id for d in fs.pending))
        if len(holders) > 1:
            if choice is None:
                if not res.dry_run:
                    raise DeferredOrderRequest(owner, holders)
                choice = res.oracle.choose(list(holders))
            if choice not in holders:
                raise RuntimeError(f"次に処理する送る効果の答え {choice!r} が、残りの効果を持つポケモン {holders} にない（エンジンの不具合）")
            deferred = next(d for d in fs.pending if d.instance.pokemon_id == choice)
        mine = [d for d in fs.pending if d.instance.pokemon_id == deferred.instance.pokemon_id]
        kinds = list(dict.fromkeys(d.instance.name for d in mine))
        if len(kinds) > 1:
            # v0.570: そのポケモンに違う効果が 2 つ以上残っている。どれを先に処理するかも、持ち主が選ぶ
            if picked is None:
                if not res.dry_run:
                    raise DeferredEffectRequest(owner, deferred.instance.pokemon_id, tuple(deferred_label(res.state, next(d for d in mine if d.instance.name == kind).instance) for kind in kinds))
                picked = res.oracle.choose(list(range(len(kinds))))
            if picked not in range(len(kinds)):
                raise RuntimeError(f"次に処理する送る効果の答え {picked!r} が、残りの効果 {kinds} の位置ではない（エンジンの不具合）")
            deferred = next(d for d in mine if d.instance.name == kinds[picked])
        fs.pending.remove(deferred)
        fs.fired += 1
        fs.ordering = bool(fs.pending)
        res.trace.record(Activated(Window.AFTER_DAMAGE_ELEMENTS, deferred.instance.name, deferred.instance.pokemon_id, fs.frame.id))
        ACTIONS[deferred.instance.definition.action](res, fs, deferred)
        # v0.570: 処理した効果で、ポケモンが場をはなれた・どうぐがトラッシュされたなら、残りのその効果はない
        fs.pending[:] = [d for d in fs.pending if _still_held(res.state, d)]
        fs.ordering = bool(fs.pending)


def fire_returned(res: Resolution, child: FrameState) -> None:
    """v0.368: 返すダメージの枠 ``child`` の「ダメージの要素のあと」の窓。続行規約があれば持ち主が選んだ順に処理し（途中の枠は ``res.returned``）、なければ今までどおり ``fire_pending``。"""
    lookup = returned_order_lookup(res, child)
    if lookup is None:
        fire_pending(res, child)
        return
    res.returned = child
    fire_ordered(res, child, lookup)
    res.returned = None


def _damage_source(res: Resolution, fs: FrameState, what: str) -> PokemonInPlay:
    found = res.state.find_pokemon(fs.frame.source_pid)
    if found is None or found[0] != fs.frame.player:
        raise RuntimeError(f"{what}を与える相手（ダメージを与えたポケモン {fs.frame.source_pid}）が場にいない（エンジンの不具合）")
    if found[1].damage >= hp_of(res.state, found[1]):
        focus_band_timing(res, found[1], f"HP 以上になったあとの{what}", FOCUS_BAND_DAMAGE_SOURCE_PATH)  # v0.81（FB1）。v0.294: 続行規約があれば、ここで投げる
        if found[1].damage >= hp_of(res.state, found[1]):
            knockout_survival_timing(res, found[1], f"HP 以上になったあとの{what}")  # v0.110（KS1）
    return found[1]


def power_damage_to_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """特殊能力のダメージを、ダメージを与えたポケモンに（はんげき。v0.13 の ``_apply_counterattack`` と同じ結果・ログ）。

    特殊能力の分類の枠を起こし、そのダメージは弱点・抵抗力・ダメージを変える効果・置きかえを通さない。特殊能力の分類のダメージでは、
    どの「ダメージを受けたとき」の効果も候補にならない（枠を起こさない）。"""
    state = res.state
    instance = deferred.instance
    attacker = _damage_source(res, fs, "特殊能力のダメージ")
    hp = hp_of(state, attacker)
    base = {
        "player": instance.owner,
        "pokemon": instance.card,
        "pokemon_id": instance.pokemon_id,
        "power": str(instance.power_key),
        "attacker": fs.frame.player,
        "attacker_pokemon": attacker.card,
        "attacker_pokemon_id": attacker.pokemon_id,
        "effect": str(fs.frame.attack_key),
    }
    if attacker.damage >= hp:
        state.add_event("counterattack_skipped", **base, reason=COUNTERATTACK_TARGET_KNOCKED_OUT)
        return
    # v0.242: ［わるいねぞう］も弱点・抵抗力を計算しない（``ignores_weakness_resistance`` は真。docs/power-damage-weakness-resistance-v0.242.md）ので、今の登録では下の比べに入らない
    if not instance.implementation.ignores_weakness_resistance:
        # v0.17b: 説明に「弱点・抵抗力」に関係なく、がない特殊能力のダメージ（わるいねぞう）に弱点・抵抗力を計算するかは原典で決まらない（Z9）。
        # 計算しない処理で結果が同じなのは、受けるポケモンの弱点・抵抗力が与えるポケモンのタイプでないときだけ（今の対応カードでは起こらない）
        # v0.48: 与えるポケモンの今有効な色（読み方のどれか）と、受けるポケモンの今有効な弱点・抵抗力（``effects.weakness_of``・``resistance_of``）で比べる
        # v0.102: 弱点・抵抗力を計算する読み方でも、受けるポケモンが影響を受けない特殊能力（［ニュートラルダメージ］など）がはたらく色は比べない（どちらの読み方でも同じ量）
        source = state.find_pokemon(instance.pokemon_id)[1]
        against = {color for reading in E.weakness_resistance_readings(state, fs.frame.player, attacker) for color in reading[:2]} - {None}
        if any(color in against for color in type_readings(state, source)):
            raise res.question("power_damage_weakness_resistance", f"{instance.power_key} → ポケモン {attacker.pokemon_id}")
    # v0.103: これから起こす特殊能力のダメージの発生元（子の枠を開く前。特殊能力の分類なので、発生元が進化ポケモンでも［ニュートラルシールド］は当てはまらない）
    incoming = Incoming(instance.owner, instance.pokemon_id, FRAME_DAMAGE_CLASS[FrameKind.POWER_DAMAGE], fs.frame.attack_key)
    if first_void(res, incoming, fs.frame.player, attacker) is not None:
        raise RuntimeError(f"ワザを使ったポケモン {attacker.pokemon_id} が自分の番に「ダメージを受けない」状態（エンジンの不具合）")
    child = res.open_frame(FrameKind.POWER_DAMAGE, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id,
                           attack_key=fs.frame.attack_key)
    child.origin = instance
    before = attacker.damage
    # v0.46: 受けるポケモンの、受けるダメージ全体を書く常にはたらく特殊能力（エリカのミニリュウの［ふしぎなバリアー］は R団のカビゴン（たねポケモン）の
    # ［わるいねぞう］の 20 を 10 にする）。p.321 の計算（ワザによるダメージ）ではない。当てはめたときだけログに書く
    holder = state.find_pokemon(instance.pokemon_id)[1]
    amount, applied = received_power_damage(state, fs.frame.player, attacker, holder, instance.implementation.amount)
    attacker.damage += amount
    child.applied[attacker.pokemon_id] = amount
    extra = {} if not applied else {"amount_before": instance.implementation.amount, "received_modifiers": received_modifiers_log(applied)}
    state.add_event("counterattack", **base, amount=amount, total_damage=attacker.damage,
                    knocked_out=attacker.damage >= hp, **extra)
    remove_on_damage(state, fs.frame.player, attacker, amount)  # v0.60: 「かげぶんしん」はダメージを受けたら消える（特殊能力のダメージでも）
    track_ko(res, child, attacker, before)


def attack_damage_to_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """前の番のワザの効果のダメージを、ダメージを与えたポケモンに（ほのおのかべ・こうらがえし。v0.13 の ``_apply_retaliation`` と同じ
    結果・ログ）。返す効果の枠（ワザの分類）を起こし、そのダメージの要素を同じ ``deal_damage`` で処理する（弱点・抵抗力・ディフェンダー・
    とうめい・受けたポケモンのはんげき）。枠の中の送る効果は、その枠のダメージの要素のあとの窓で処理してから親にもどる。"""
    state = res.state
    instance = deferred.instance
    effect = instance.implementation
    attacker = _damage_source(res, fs, "返すダメージ")
    holder_found = state.find_pokemon(instance.pokemon_id)
    if holder_found is None or holder_found[0] != instance.owner:
        raise RuntimeError(f"返す効果を持つポケモン {instance.pokemon_id} が場にいない（エンジンの不具合）")
    key = AttackKey(effect_attack_card(state, effect), effect.attack_index)  # v0.49: 効果を与えたワザを印刷したカード（``attack_card``）
    if state.players[1 - instance.owner].active is not attacker:
        raise RuntimeError(f"返すダメージの相手が、ワザを使ったポケモン {attacker.pokemon_id} ではない（エンジンの不具合）")
    base = {
        "player": instance.owner,
        "pokemon": instance.card,
        "pokemon_id": instance.pokemon_id,
        "persistent_effect": effect.kind,
        "source_card": effect.source_card,
        "effect": str(key),
        "trigger": str(fs.frame.attack_key),
        "attacker": fs.frame.player,
        "attacker_pokemon": attacker.card,
        "attacker_pokemon_id": attacker.pokemon_id,
    }
    if attacker.damage >= hp_of(state, attacker):
        # 与える相手がいない（C15・W23）。v0.45: コインの条件のある効果（「クロスカウンター」）も、処理の対象がないのでコインを投げない（p.309。v0.38 の
        # ``has_target``・v0.42 の［ぼうぎょかふん］と同じ読み方）
        state.add_event("retaliation_skipped", **base, reason=RETALIATION_TARGET_KNOCKED_OUT)
        return
    scaled = {}
    if effect.scaled:
        # v0.45: 「クロスカウンター」（kyuura の最新の説明）: ダメージを受けたときにコインを投げ（効果を持つポケモンの持ち主。効果を与えたのはそのポケモンの
        # ワザなので ``source="attack"``・ワザの識別子）、「おもて」なら受けたダメージの ``multiplier`` 倍を与える。「うら」なら与えない（ログ
        # ``retaliation_skipped`` の理由 ``coin_tails``）。効果を与えたときにはコインを投げない
        scaled = {"multiplier": effect.multiplier}
        if effect.on_heads:
            flips = flip_coins(state, instance.owner, 1, source="attack", effect=str(key), card=instance.card, pokemon_id=instance.pokemon_id)
            if flips.results[0] is not CoinSide.HEADS:
                state.add_event("retaliation_skipped", **base, reason=RETALIATION_COIN_TAILS, received_damage=deferred.received)
                return
            scaled["coin"] = CoinSide.HEADS.value
    amount = effect.base_damage(deferred.received)
    if effect.basis == RETALIATION_FIXED:
        state.add_event("retaliation", **base, amount=amount)
    else:
        state.add_event("retaliation", **base, amount=amount, basis=effect.basis, received_damage=deferred.received, **scaled)
    _deal_returned_damage(res, fs, deferred, attacker, key, amount)


class ReturnedReductionRequest(Exception):
    """v0.575（docs/polite-attack-decisions-v0.575.md）: 返すダメージの、お上品攻撃の減らす量を、返す側に聞く（呼ぶ側の ``programs.fire_or_suspend`` が決定 ``DAMAGE_REDUCTION`` を出し、答えの
    あとに ``resume_returned_reduction`` で続ける）。``entry`` は (返す側, 返すポケモンの番号, 効果の定義の名前, 受けたダメージ, 返すワザのカード, ワザの位置, 基本となるダメージ)。"""

    def __init__(self, need: DamageReductionRequired, entry: tuple, receiver: int):
        super().__init__(entry)
        self.need = need
        self.entry = entry
        self.receiver = receiver


def _deal_returned_damage(res: Resolution, fs: FrameState, deferred: Deferred, attacker: PokemonInPlay, key: AttackKey, amount: int, reduction: int | None = None) -> None:
    """返す効果の枠（ワザの分類）を起こし、``attacker`` に ``amount`` を基本となるダメージとして与え、その枠の窓を処理する。v0.575: 返すポケモンにお上品攻撃がついていれば、減らす量を聞く
    （``reduction`` は決めた量）。聞けるのは、ワザの枠の窓から返すとき（``res.window_decisions``）だけ。"""
    instance = deferred.instance
    child = res.open_frame(FrameKind.RETALIATION, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id, attack_key=key)
    child.origin = instance
    try:
        deal_damage(res, child, OPPONENT_ACTIVE, amount, log_extra={"retaliation": True, "effect": str(key), "pokemon_id": attacker.pokemon_id}, reduction=reduction,
                    reduction_decision=res.window_decisions and fs.frame.kind is FrameKind.ATTACK)
    except DamageReductionRequired as need:
        raise ReturnedReductionRequest(need, (instance.owner, instance.pokemon_id, instance.definition.name, deferred.received, key.card_id, key.attack_index, amount),
                                       attacker.pokemon_id) from None
    fire_returned(res, child)


def resume_returned_reduction(res: Resolution, fs: FrameState) -> None:
    """v0.575: ``res.returned_reduction`` の続き。返す効果を作り直し（コイン・返すと決まったログは処理し直さない）、決めた量でダメージを与える。"""
    (owner, pokemon_id, name, received, card_id, attack_index, amount), reduction = res.returned_reduction
    res.returned_reduction = None
    deferred = restore_deferred(res, fs, ((owner, pokemon_id, name, received),))[0]
    _deal_returned_damage(res, fs, deferred, _damage_source(res, fs, "返すダメージ"), AttackKey(card_id, attack_index), amount, reduction)


def power_confusion_to_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """コインを投げ、「おもて」なら、ダメージを与えたポケモンをこんらん状態にする（v0.42。エリカのラフレシアの［ぼうぎょかふん］）。

    コインを投げるのは効果を持つポケモンの持ち主（``source="power"``、``effect`` は ``PowerKey``。とうめい（T33）・こんじょうと同じ）。特殊能力の効果なので、
    受けるポケモンの「ワザをうけない」状態・「とうめい」は評価しない。ダメージを与えたポケモンがすでに HP 以上なら、処理の対象がないので投げない（ログ
    ``power_confusion_skipped``。はんげきの C15・v0.38 の ``has_target`` と同じ読み方）。ログ ``power_confusion``（``result``・``confused``）。こんらんにするのは
    ``conditions.confuse``（ログ ``special_condition`` の ``effect`` は特殊能力の識別子）。"""
    state = res.state
    instance = deferred.instance
    source = _damage_source(res, fs, "こんらん")
    base = {
        "player": instance.owner,
        "pokemon": instance.card,
        "pokemon_id": instance.pokemon_id,
        "power": str(instance.power_key),
        "attacker": fs.frame.player,
        "attacker_pokemon": source.card,
        "attacker_pokemon_id": source.pokemon_id,
        "effect": str(fs.frame.attack_key),
    }
    if source.damage >= hp_of(state, source):
        state.add_event("power_confusion_skipped", **base, reason=COUNTERATTACK_TARGET_KNOCKED_OUT)
        return
    if state.players[fs.frame.player].active is not source:
        raise RuntimeError(f"ダメージを与えたポケモン {source.pokemon_id} がバトル場にいない（こんらん状態にできない。エンジンの不具合）")
    flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=instance.card, pokemon_id=instance.pokemon_id)
    confused = flips.results[0] is CoinSide.HEADS
    state.add_event("power_confusion", **base, result=flips.results[0].value, confused=confused)
    if confused:
        confuse(state, fs.frame.player, source, effect=str(instance.power_key))


def power_sleep_to_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.84（docs/light-powers-evolution-v0.84.md 5 章）: やさしいイノムーの［ふかふかなからだ］。持ち主がコインを投げ、「おもて」なら、ダメージを与えたポケモンを「ねむり」状態に
    する（［ぼうぎょかふん］の ``power_confusion_to_damage_source`` と同じ形。特殊能力の効果なので、ダメージを与えたポケモンの「ワザをうけない」状態・「とうめい」は評価しない。
    ［めんえき］なら「ねむり」にならない（``conditions.put_to_sleep``））。

    - このカードが同じダメージで HP 以上になっても処理する（「それによって、このカードが「きぜつ」しても」。窓はきぜつの処理の前）
    - ダメージを与えたポケモンがすでに HP 以上なら、処理の対象がないので投げない（ログ ``power_sleep_skipped``。［ぼうぎょかふん］と同じ読み方）
    - ログ ``power_sleep``（``result``・``asleep``）。ねむりにするのは ``conditions.put_to_sleep``（ログ ``special_condition`` の ``effect`` は特殊能力の識別子）"""
    state = res.state
    instance = deferred.instance
    source = _damage_source(res, fs, "ねむり")
    base = {
        "player": instance.owner,
        "pokemon": instance.card,
        "pokemon_id": instance.pokemon_id,
        "power": str(instance.power_key),
        "attacker": fs.frame.player,
        "attacker_pokemon": source.card,
        "attacker_pokemon_id": source.pokemon_id,
        "effect": str(fs.frame.attack_key),
    }
    if source.damage >= hp_of(state, source):
        state.add_event("power_sleep_skipped", **base, reason=COUNTERATTACK_TARGET_KNOCKED_OUT)
        return
    if state.players[fs.frame.player].active is not source:
        raise RuntimeError(f"ダメージを与えたポケモン {source.pokemon_id} がバトル場にいない（ねむり状態にできない。エンジンの不具合）")
    flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=instance.card, pokemon_id=instance.pokemon_id)
    asleep = flips.results[0] is CoinSide.HEADS
    state.add_event("power_sleep", **base, result=flips.results[0].value, asleep=asleep)
    if asleep:
        put_to_sleep(state, fs.frame.player, source, effect=str(instance.power_key))


class EnergyDrainRequest(Exception):
    """v0.68: ［だつりょくえき］の「おもて」で、トラッシュするエネルギーカードを持ち主に選ばせる（呼ぶ側の ``programs.run_elements`` が決定 ``ENERGY_DRAIN_DISCARD`` を出し、
    答えのあとに ``apply_energy_drain`` で続ける）。コインはもう投げたので、答えのあとで投げ直さない。"""

    def __init__(self, entry: tuple[int, int, str, int, int], options: tuple[int, ...], unresolved: tuple = ((), None, None)):
        super().__init__(entry)
        self.entry = entry  # (持ち主, ポケモンの番号, カード id, 特殊能力の位置, ダメージを与えたポケモンの番号)
        self.options = options
        self.unresolved = unresolved  # v0.83: (選ぶと止めるカード, 停止コード, 理由)。TE2


def drain_energy_from_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.68（docs/final-pmcg-cards-v0.68.md 3 章）: ［だつりょくえき］。コインを投げ、「おもて」なら、持ち主がダメージを与えたポケモンについているエネルギーカードを 1 枚選び、
    その持ち主のトラッシュに置く。

    - コインの前に、ダメージを与えたポケモンがすでに HP 以上なら DR8、エネルギーカードがついていなければ DR13 で止める（どちらも採用の仕様で決まらない。宣言の前に先読みが見つける。v0.276: DR13 は、続行規約があればコインを投げて結果を使わない）
    - コインは持ち主（``source="power"``、``effect`` は ``PowerKey``。ログ ``energy_drain_check``）。特殊能力の効果なので「ワザをうけない」状態・「とうめい」は関係しない
    - 「おもて」なら、先読みは答えのすべてを試し、実際の処理は ``EnergyDrainRequest`` で決定を出す（答えは ``apply_energy_drain``）"""
    state = res.state
    instance = deferred.instance
    source = _damage_source(res, fs, "エネルギーカードのトラッシュ")
    detail = f"{instance.power_key} → ポケモン {source.pokemon_id}"
    if source.damage >= hp_of(state, source):
        # v0.359（docs/play-convention-tr68-v0.359.md。決定用の一覧の J9）: 続行規約があれば、まだ場にいるポケモンとして、今までと同じに処理する（コイン →「おもて」なら 1 枚トラッシュ）
        from ..conventions import continuation_for, record_application
        from .questions import QUESTIONS

        lookup = continuation_for(state, QUESTIONS["energy_drain_attacker_knocked_out"].code)
        if lookup is None:
            raise res.question("energy_drain_attacker_knocked_out", detail)
        record_application(state, lookup, player=instance.owner, source=str(instance.power_key), pokemon_id=instance.pokemon_id, target=source.pokemon_id)
    if not source.energy:
        # v0.276: エネルギーカードがついていない（DR13）。続行規約があれば、コインは説明どおり投げ、結果は使わない（選ぶカードがない）。［KEEP］もはたらく場面は入れない
        from ..conventions import continuation_for, record_application
        from .questions import QUESTIONS
        lookup = continuation_for(state, QUESTIONS["energy_drain_no_energy"].code)
        if lookup is None or E.energy_discard_void(state, source, cause=E.DISCARD_BY_POWER, by_player=instance.owner) is not None:
            raise res.question("energy_drain_no_energy", detail)
        located = state.find_pokemon(source.pokemon_id)
        if located is None:
            raise RuntimeError(f"ダメージを与えたポケモン {source.pokemon_id} が場にいない（エンジンの不具合）")
        record_application(state, lookup, player=instance.owner, source=str(instance.power_key), pokemon_id=instance.pokemon_id, target_owner=located[0],
                           target=source.pokemon_id)
        flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=instance.card, pokemon_id=instance.pokemon_id)
        state.add_event("energy_drain_check", player=instance.owner, pokemon=instance.card, pokemon_id=instance.pokemon_id, power=str(instance.power_key),
                        attacker=fs.frame.player, attacker_pokemon=source.card, attacker_pokemon_id=source.pokemon_id, effect=str(fs.frame.attack_key),
                        result=flips.results[0].value)
        return
    if E.energy_discard_void(state, source, cause=E.DISCARD_BY_POWER, by_player=instance.owner) is not None:
        # v0.101: ダメージを与えたアンノーンに［KEEP］がはたらき、このコインが決めるトラッシュの効果はなくなる。投げるかは決まらない（KP2。DR13 と同じく宣言の前に先読みが見つける）
        raise res.question("keep_voided_discard_coin", f"{detail}（［KEEP］でトラッシュの効果がなくなる）")
    flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=instance.card, pokemon_id=instance.pokemon_id)
    heads = flips.results[0] is CoinSide.HEADS
    state.add_event("energy_drain_check", player=instance.owner, pokemon=instance.card, pokemon_id=instance.pokemon_id, power=str(instance.power_key),
                    attacker=fs.frame.player, attacker_pokemon=source.card, attacker_pokemon_id=source.pokemon_id, effect=str(fs.frame.attack_key),
                    result=flips.results[0].value)
    if not heads:
        return
    key = instance.power_key
    entry = (instance.owner, instance.pokemon_id, key.card_id, key.power_index, source.pokemon_id)
    options = tuple(source.energy)
    # v0.83: 手札にもどるかが TE2 の答えで変わるカード（エコロジムと［へんしん］のメタモンの無色の特殊エネルギー）は、選べるが選ぶと止める。どれもそうなら止める
    problems = {uid: E.energy_discard_problem(state, source, uid, cause=E.DISCARD_BY_POWER, by_player=instance.owner) for uid in options}
    blocked = tuple(uid for uid in options if problems[uid] is not None)
    if blocked and len(blocked) == len(options):
        raise UnsupportedError(*problems[blocked[0]])
    if res.dry_run:
        apply_energy_drain(state, entry, res.oracle.choose([(card,) for card in options if card not in blocked]))
        return
    raise EnergyDrainRequest(entry, options, (blocked, *problems[blocked[0]]) if blocked else ((), None, None))


def apply_energy_drain(state: GameState, entry: tuple, choices: tuple[int, ...]) -> None:
    """v0.68: ［だつりょくえき］の答え。選んだエネルギーカードを、ダメージを与えたポケモンからはがして、そのカードの持ち主のトラッシュに置く（ログ ``energy_drain_discard``）。"""
    owner, pokemon_id, card_id, power_index, source_pid = entry
    located = state.find_pokemon(source_pid)
    if located is None or len(choices) != 1 or choices[0] not in located[1].energy:
        raise RuntimeError(f"［だつりょくえき］でトラッシュするエネルギーカード {choices} が、ポケモン {source_pid} についていない（エンジンの不具合）")
    holder, source = located
    card = choices[0]
    E.discard_energy_from_play(  # v0.82: 相手（だつりょくえきの持ち主）の特殊能力でトラッシュ（リサイクルエネルギー・エコロジム）
        state, source, (card,), cause=E.DISCARD_BY_POWER, by_player=owner,
        log=lambda: state.add_event("energy_drain_discard", player=owner, pokemon_id=pokemon_id, power=str(E.PowerKey(card_id, power_index)), attacker=holder,
                                    attacker_pokemon_id=source_pid, card=card))


def counters_to_damage_source_on_heads(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.81（docs/pokemon-tools-stadiums-v0.81.md 5 章）: はんげきのツメ（``effects.CounterClaw``）。持ち主がコインを 1 枚投げ（``source="trainer"``。ログ ``counter_claw``）、
    「おもて」なら相手の対戦ポケモン（ダメージを与えたワザを使ったプレイヤーのバトル場のポケモン）にダメージカウンターを ``counters`` 個のせ（ダメージではない。ログ
    ``tool_damage_counters``）、このカードをトラッシュする（ログ ``discard_attached_trainer`` の ``reason`` ``used``）。「うら」ならついたまま。

    - のせる前に、のせたカウンターでそのポケモンが HP 以上になり、同じワザでほかのポケモンも HP 以上で、どちらのきぜつを先に処理するかで勝ち負けが変わるなら、既存の C18
      （同時のきぜつか決まらない。［ファイナルビーム］と同じ確かめ）。先読みがコインのどちらの結果も試すので、宣言の前に止まる
    - のせたカウンターで HP 以上になったら、ワザのあとのきぜつの判定でまとめて処理する（きぜつの原因の枠はこのワザ。こんじょうは使えない）"""
    state = res.state
    instance = deferred.instance
    attached, effect = instance.implementation
    owner = instance.owner
    target_owner = 1 - owner
    target = state.players[target_owner].active
    base = {"player": owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "card": attached.card, "effect": str(fs.frame.attack_key)}
    flips = flip_coins(state, owner, 1, source="trainer", effect=state.cards[attached.card].card_id, card=attached.card, pokemon_id=instance.pokemon_id)
    heads = flips.results[0] is CoinSide.HEADS
    state.add_event("counter_claw", **base, result=flips.results[0].value)
    if not heads:
        return
    if target is None:
        raise RuntimeError("はんげきのツメの相手の対戦ポケモンがいない（エンジンの不具合）")
    amount = effect.counters * state.rules.damage_per_counter
    before = target.damage
    hp = hp_of(state, target)
    simultaneous = None  # v0.382: 同時のきぜつとして扱う続行規約（勝ち負けが変わる場面だけ）
    if before < hp <= before + amount:
        others = [(o, p) for o, p in knocked(res) if p is not target]
        if others:
            gone = others + [(target_owner, target)]
            taken = {player: sum(1 for o, p in gone if o != player and E.counts_as_knockout(state, p)) for player in (0, 1)}
            ends = [(taken[player] and taken[player] >= len(state.players[player].prizes))
                    or not [p for p in state.players[player].in_play() if all(p is not k for _, k in gone)] for player in (0, 1)]
            if any(ends):
                # v0.382（docs/play-convention-tr88-v0.382.md。決定用の一覧の K4）: 続行規約があれば、特殊能力の「はんげき」（v0.243〜v0.245）と同じく、同時のきぜつとして扱う
                from ..conventions import continuation_for

                simultaneous = continuation_for(state, "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT")
            if any(ends) and simultaneous is None:
                raise res.question("counterattack_double_knockout", f"はんげきのツメ {attached.card} → ポケモン {target.pokemon_id}",
                                   UnsupportedError("UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT",
                                                    f"はんげきのツメのダメージカウンター {effect.counters} 個でポケモン {target.pokemon_id} もきぜつする: ワザによるきぜつと、"
                                                    "それがはたらかせたどうぐの効果によるきぜつが「同時に「きぜつ」した」ことになるか（p.324）は決められず、どちらのきぜつを先に処理"
                                                    "するかで勝ち負けが変わる（C18 と同じ問い）"))
    if simultaneous is not None:
        from ..conventions import record_application

        record_application(state, simultaneous, player=owner, source=str(fs.frame.attack_key), pokemon_id=instance.pokemon_id, target_owner=target_owner, target=target.pokemon_id)
    target.damage += amount
    state.add_event("tool_damage_counters", **base, target_player=target_owner, target_pokemon=target.card, target_pokemon_id=target.pokemon_id,
                    counters=effect.counters, total_damage=target.damage)
    track_ko(res, fs, target, before)
    if before < hp <= target.damage:
        res.ko_prevention_able[target.pokemon_id] = False  # ダメージカウンターでは「こんじょう」を使えない（G3〜G7）
    if simultaneous is not None and _other_ko_window_effects(res, exp_all_group=True):
        # v0.382: 同じきぜつの判定ではたらくほかの効果（こんじょう・きあいのハチマキなど）があれば、特殊能力の「はんげき」（v0.243）と同じく、続行規約でも止める
        raise res.question("counterattack_double_knockout", f"はんげきのツメ {attached.card} → ポケモン {target.pokemon_id}（同じきぜつの判定のほかの効果）")
    holder = state.find_pokemon(instance.pokemon_id)
    if holder is None or attached not in holder[1].trainers:
        raise RuntimeError(f"はんげきのツメ {attached.card} が、ポケモン {instance.pokemon_id} についていない（エンジンの不具合）")
    E.discard_attached_tool(state, holder[1], attached, E.TOOL_USED)


def bolt_return_on_heads(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.86（docs/entry-energy-evolution-reactions-v0.86.md 6.1 節）: エンテイの［はしりさる］。持ち主がコインを投げ、「おもて」ならこのカードとついているすべてのカードを
    持ち主の山札にもどし（``zones.return_in_play_to_deck`` の ``power``）、持続する効果を消し、その山札を切る（先読みでは切らない）。

    - 処理する時点でこのカードが HP 以上なら（「それによって、このカードが「きぜつ」しなければ」）はたらかない（コインを投げない。ログ ``bolt_skipped``）
    - このカードの持ち主のワザの処理の中（相手の返す効果のダメージ）なら BT1（``bolt_during_own_attack``）
    - もどしたら、このワザの残りの要素では対象がいない（``res.secret_lost`` に入れる。サイドは取られない。空いたバトル場は、ワザのあとの勝ち負けの判定・バトル場に出す決定でうめる）"""
    state = res.state
    instance = deferred.instance
    found = state.find_pokemon(instance.pokemon_id)
    if found is None or found[0] != instance.owner:
        raise RuntimeError(f"［はしりさる］のポケモン {instance.pokemon_id} が場にいない（エンジンの不具合）")
    pokemon = found[1]
    base = {"player": instance.owner, "pokemon": pokemon.card, "pokemon_id": pokemon.pokemon_id, "power": str(instance.power_key),
            "effect": str(fs.frame.attack_key)}
    if pokemon.damage >= hp_of(state, pokemon):
        state.add_event("bolt_skipped", **base, reason="knocked_out")
        return
    if state.current_player == instance.owner:
        raise res.question("bolt_during_own_attack", f"ポケモン {pokemon.pokemon_id}")
    from ..persistent import leave_lock

    if leave_lock(state, instance.owner, pokemon) is not None:
        # v0.93（AL2）: 「バトル場をはなれられない」なら、このコインは山札にもどる部分（起こらない）だけを決める
        raise res.question("leave_locked_coin", f"ポケモン {pokemon.pokemon_id}（［はしりさる］のコイン）")
    flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    returned = flips.results[0] is CoinSide.HEADS
    state.add_event("bolt_check", **base, result=flips.results[0].value, returned=returned)
    if not returned:
        return
    was_active = state.players[instance.owner].active is pokemon
    return_in_play_to_deck(state, instance.owner, pokemon, power=str(instance.power_key))
    remove_persistent_effects(state, instance.owner, pokemon, RETURN_IN_PLAY_TO_DECK)
    res.secret_lost[pokemon.pokemon_id] = (instance.owner, pokemon, was_active)
    if not res.dry_run:
        shuffle_deck(state, instance.owner, power=str(instance.power_key))


def power_damage_both_actives_on_tails(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.87（docs/movement-damage-reactions-v0.87.md 5.1 節）: マチスのマルマインの［ショックボム］。持ち主がコインを投げ（かならずはたらく。ログ ``shock_blast_check``）、「うら」なら、
    お互いの対戦ポケモン（このカードも含む。番のプレイヤー → 相手の順）に、それぞれ特殊能力のダメージ（ログ ``shock_blast_damage``）。

    - すでに HP 以上のポケモンには与えない（処理の対象がない。ログ ``shock_blast_skipped``）。2 匹ともそうならコインを投げない
    - 特殊能力のダメージ（ワザのダメージの計算をしない。``effects.received_power_damage`` は当てはめる）。特殊能力の分類の枠なので、どの「ダメージを受けたとき」の効果もはたらかない
    - コインの前に、受けるポケモンごとに Z9（弱点・抵抗力を計算するかで量が変わる）、「ダメージを受けない」状態（SB1）を確かめる（先読みが見つける）
    - v0.241: 効果が ``ignores_weakness_resistance`` なら Z9 を確かめない（［ショックボム］は弱点・抵抗力を計算せずそれぞれ 20。docs/shock-blast-fixed-damage-v0.241.md）"""
    state = res.state
    instance = deferred.instance
    holder_found = state.find_pokemon(instance.pokemon_id)
    if holder_found is None:
        raise RuntimeError(f"［ショックボム］のポケモン {instance.pokemon_id} が場にいない（エンジンの不具合）")
    holder = holder_found[1]
    base = {"player": instance.owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "power": str(instance.power_key),
            "effect": str(fs.frame.attack_key)}
    order = (state.current_player, 1 - state.current_player)
    targets = []
    for side in order:
        target = state.players[side].active
        if target is None:
            continue
        if target.damage >= hp_of(state, target):
            state.add_event("shock_blast_skipped", **base, target_player=side, target_pokemon=target.card, target_pokemon_id=target.pokemon_id,
                            reason=COUNTERATTACK_TARGET_KNOCKED_OUT)
            continue
        targets.append((side, target))
    if not targets:
        return
    amount = instance.implementation.amount
    for side, target in targets:
        # Z9（kyuura の UQ-POWER-DAMAGE-WEAKNESS-RESISTANCE。［ショックボム］も挙げる）: 弱点・抵抗力を計算する読み方と計算しない読み方で、受けるダメージ全体を書く効果
        # （``received_power_damage``）を当てはめたあとの量が違うときだけ止める（このカード自身の側も同じに比べる。量が同じなら進む）
        plain = received_power_damage(state, side, target, holder, amount)[0]  # DB1・MT1 はここで（コインの前に）止まる
        # v0.102: 弱点・抵抗力を計算する読み方でも、影響を受けない特殊能力（［ニュートラルダメージ］など）がはたらくものは当てはめない（``weakness_resistance_readings``）
        # v0.241: 弱点・抵抗力を計算しない効果（``ignores_weakness_resistance``。［ショックボム］は v0.241 の実装解釈で真）は比べる読み方がない（Z9 にならない）
        readings = () if instance.implementation.ignores_weakness_resistance else E.weakness_resistance_readings(state, side, target)
        for weakness, resistance, value in readings:
            for color in type_readings(state, holder):
                computed = amount
                if weakness is not None and color == weakness:
                    computed *= state.rules.weakness_multiplier
                if resistance is not None and color == resistance:
                    computed -= value
                computed = max(computed, 0)
                if received_power_damage(state, side, target, holder, computed)[0] != plain:
                    raise res.question("power_damage_weakness_resistance", f"{instance.power_key} → ポケモン {target.pokemon_id}")
        # v0.103: これから起こす特殊能力のダメージの発生元（子の枠を開く前。特殊能力の分類）
        if first_void(res, Incoming(instance.owner, instance.pokemon_id, FRAME_DAMAGE_CLASS[FrameKind.POWER_DAMAGE], fs.frame.attack_key), side, target) is not None:
            raise res.question("power_damage_prevented", f"{instance.power_key} → ポケモン {target.pokemon_id}")
    flips = flip_coins(state, instance.owner, 1, source="power", effect=str(instance.power_key), card=instance.card, pokemon_id=instance.pokemon_id)
    tails = flips.results[0] is CoinSide.TAILS
    state.add_event("shock_blast_check", **base, result=flips.results[0].value)
    if not tails:
        return
    for side, target in targets:
        child = res.open_frame(FrameKind.POWER_DAMAGE, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id,
                               attack_key=fs.frame.attack_key)
        child.origin = instance
        before = target.damage
        hp = hp_of(state, target)
        dealt, applied = received_power_damage(state, side, target, holder, amount)
        E.note_lasting_power_damage(state, instance.owner, instance.power_key, holder, side, target, amount, dealt)  # v0.516
        target.damage += dealt
        child.applied[target.pokemon_id] = dealt
        extra = {} if not applied else {"amount_before": amount, "received_modifiers": received_modifiers_log(applied)}
        state.add_event("shock_blast_damage", **base, target_player=side, target_pokemon=target.card, target_pokemon_id=target.pokemon_id, amount=dealt,
                        total_damage=target.damage, knocked_out=target.damage >= hp, **extra)
        remove_on_damage(state, side, target, dealt)
        track_ko(res, child, target, before)


def poison_damage_source(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.87（5.2 節）: コクーンの［どくのたいえき］（v0.10 の読取記録の最新の説明。自動的にはたらく）。ダメージを与えたポケモンを「どく」状態にする（コインなし）。

    - ダメージを与えたポケモンがすでに HP 以上なら、処理の対象がない（ログ ``poison_fluid_skipped``）
    - 特殊能力の効果なので、ダメージを与えたポケモンの「ワザをうけない」状態・「とうめい」は評価しない。［めんえき］なら「どく」にならない（``conditions.poison``）
    - ログ ``poison_fluid``。どくにするのは ``conditions.poison``（通常のどく。特殊などくのポケモンは通常のどくになる）"""
    state = res.state
    instance = deferred.instance
    source = _damage_source(res, fs, "どく")
    base = {"player": instance.owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "power": str(instance.power_key),
            "attacker": fs.frame.player, "attacker_pokemon": source.card, "attacker_pokemon_id": source.pokemon_id, "effect": str(fs.frame.attack_key)}
    if source.damage >= hp_of(state, source):
        state.add_event("poison_fluid_skipped", **base, reason=COUNTERATTACK_TARGET_KNOCKED_OUT)
        return
    if state.players[fs.frame.player].active is not source:
        raise RuntimeError(f"ダメージを与えたポケモン {source.pokemon_id} がバトル場にいない（どく状態にできない。エンジンの不具合）")
    state.add_event("poison_fluid", **base)
    poison(state, fs.frame.player, source, effect=str(instance.power_key))


class SplitRequest(Exception):
    """v0.87: ［ぶんれつ］を使うかを持ち主に聞く（呼ぶ側の ``programs.fire_or_suspend`` が決定 ``SPLIT_FROM_DECK`` を出し、答えのあとに ``apply_split`` で続ける）。"""

    def __init__(self, entry: tuple[int, int, str, int, str], options: tuple[int, ...], unresolved: tuple = ((), None, None)):
        super().__init__(entry)
        self.entry = entry  # (持ち主, ポケモンの番号, カード id, 特殊能力の位置, 出すカードの名前)
        self.options = options
        self.unresolved = unresolved


def split_from_deck(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.87（5.3 節）: ドガースの［ぶんれつ］。持ち主に、山札の「ドガース」をベンチに出すかを聞く（使うかは持ち主が決める）。

    - 処理する時点で使えない（かがくへんかガス・まきちらせ!ベトベトガス・ふしぎなガス・スタンウェーブ・ショックアイ。``catalog.offer_stopped``）なら聞かない（ログ ``split_skipped``）
    - ベンチに空きがない（``stadiums.bench_has_room``）・山札が 0 枚なら聞かない（ログ ``split_skipped``。どちらも公開の情報）。山札に「ドガース」がなくても聞く（選べるものは空。
      見えない山札の中身で、決定の有無・人を変えない）
    - 選べるカードのうち、出すと止める（GG1・MG1）ものは、選べるが選ぶと止める答え。先読みは答えのすべて（出さないを含む）を試す"""
    from ..stadiums import bench_has_room

    state = res.state
    instance = deferred.instance
    owner = instance.owner
    found = state.find_pokemon(instance.pokemon_id)
    base = {"player": owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "power": str(instance.power_key), "effect": str(fs.frame.attack_key)}
    reason = None
    if found is None:
        raise RuntimeError(f"［ぶんれつ］のポケモン {instance.pokemon_id} が場にいない（エンジンの不具合）")
    if C.offer_stopped(state, instance, found[1]):
        reason = "power_stopped"
    elif not bench_has_room(state, owner):
        reason = "bench_full"
    elif not state.players[owner].deck:
        reason = "deck_empty"
    if reason is not None:
        state.add_event("split_skipped", **base, reason=reason)
        return
    name = instance.implementation.name
    options = tuple(E.deck_named_basics(state, owner, name))
    blocked, code, why = E.bench_entry_unresolved(state, options)
    key = instance.power_key
    entry = (owner, instance.pokemon_id, key.card_id, key.power_index, name)
    if res.dry_run:
        answers = [()] + [(card,) for card in options if card not in blocked]
        apply_split(state, entry, res.oracle.choose(answers), dry_run=True)
        return
    raise SplitRequest(entry, options, (blocked, code, why) if blocked else ((), None, None))


def apply_split(state: GameState, entry: tuple, choices: tuple[int, ...], *, dry_run: bool = False) -> None:
    """v0.87: ［ぶんれつ］の答え。0 枚なら出さない（ログ ``split_declined``。山札を切らない）。1 枚なら、手札を通さずにベンチに出し（``zones.bench_from_deck`` の ``power``）、
    山札を切る（先読みでは切らない）。"""
    from ..zones import bench_from_deck

    owner, pokemon_id, card_id, power_index, name = entry
    power = str(E.PowerKey(card_id, power_index))
    if not choices:
        state.add_event("split_declined", player=owner, pokemon_id=pokemon_id, power=power)
        return
    if len(choices) != 1 or choices[0] not in state.players[owner].deck or state.card_def(choices[0]).name_ja != name:
        raise RuntimeError(f"［ぶんれつ］で出すカード {choices} が、山札の「{name}」ではない（エンジンの不具合）")
    holder = state.find_pokemon(pokemon_id)
    placed = bench_from_deck(state, owner, choices[0])
    state.add_event("bench_from_deck", player=owner, pokemon=None if holder is None else holder[1].card, pokemon_id=pokemon_id, power=power, card=choices[0],
                    to_pokemon_id=placed.pokemon_id)
    if not dry_run:
        shuffle_deck(state, owner, power=power)


def poison_and_bench_damage_to_opponent(res: Resolution, fs: FrameState, deferred: Deferred) -> None:
    """v0.119（docs/damage-reactions-poison-sleep-v0.119.md 6 章）: コクーンの「どくをだす」の持続する効果（``state.SecretePoison``）がはたらく。効果を持つポケモンの持ち主の相手の対戦ポケモン
    （「相手」）をどくにし、相手の控えポケモン全員に、弱点・抵抗力を計算せず ``amount`` ずつダメージ（説明の順）。

    - 効果を与えたワザの枠（返す効果と同じ ``FrameKind.RETALIATION``。ワザの分類。使い手は効果を持つポケモンの持ち主、発生元は効果を持つポケモン、ワザは効果を与えたワザ）を起こし、どくは
      ``reaches``（「ワザをうけない」状態・「とうめい」・［ニュートラルシールド］など）、ダメージは ``deal_damage`` で処理する。効果を持つポケモンがこのダメージで HP 以上でも処理する
    - 「相手」が、ダメージを与えたポケモン（``_damage_source``）でなければ PX1 で止める（読み方で対象が変わる）。HP 以上なら、どくにする対象はない（ログ ``secrete_poison_skipped``）
    - 枠の中の送る効果（控えポケモンの「ダメージを受けたとき」の効果）は、その枠のダメージの要素のあとの窓で処理してから親にもどる"""
    state = res.state
    instance = deferred.instance
    effect = instance.implementation
    source = _damage_source(res, fs, "どくをだす")
    opponent = 1 - instance.owner
    target = state.players[opponent].active
    if target is not source:
        raise res.question("secrete_poison_target", f"ポケモン {instance.pokemon_id}（相手の対戦ポケモン {None if target is None else target.pokemon_id}・"
                                                    f"ダメージを与えたポケモン {source.pokemon_id}）")
    key = AttackKey(effect_attack_card(state, effect), effect.attack_index)
    base = {"player": instance.owner, "pokemon": instance.card, "pokemon_id": instance.pokemon_id, "persistent_effect": effect.kind, "source_card": effect.source_card,
            "effect": str(key), "trigger": str(fs.frame.attack_key), "attacker": fs.frame.player, "attacker_pokemon": source.card, "attacker_pokemon_id": source.pokemon_id,
            "received_damage": deferred.received}
    state.add_event("secrete_poison", **base)
    child = res.open_frame(FrameKind.RETALIATION, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id, attack_key=key)
    child.origin = instance
    if target.damage >= hp_of(state, target):
        state.add_event("secrete_poison_skipped", **base, reason=RETALIATION_TARGET_KNOCKED_OUT)  # どくにする対象がない（p.309）
    elif reaches(res, child, opponent, target, E.POISON):
        poison(state, opponent, target, effect=str(key))
    _secrete_bench_damage(res, child, deferred, tuple(pokemon.pokemon_id for pokemon in state.players[opponent].bench), None)


class SecreteGuardRequest(Exception):
    """v0.524（docs/secrete-poison-bench-guard-v0.524.md）: 「どくをだす」の控えへのダメージで、［ベンチガード］を使うかを聞く（呼ぶ側の ``programs.fire_or_suspend`` が決定 ``BENCH_GUARD`` を出し、
    答えのあとに ``resume_secrete_bench`` で続ける）。``entry`` は (効果を持つポケモンの持ち主, 番号, 受けたダメージ, これからダメージを受ける控えの番号の並び, 枠で処理した数, 枠の残りの送る効果)。"""

    def __init__(self, request: BenchGuardRequest, entry: tuple):
        super().__init__(entry)
        self.request = request
        self.entry = entry


def _secrete_bench_damage(res: Resolution, child: FrameState, deferred: Deferred, bench: tuple[int, ...], guard: tuple[int, ...] | None) -> None:
    """「どくをだす」の控えポケモン全員へのダメージ（``bench`` の順。``guard`` は最初のダメージの［ベンチガード］の答え）と、そのあとの枠の窓。v0.524: ［ベンチガード］を使えるなら、のせる前に
    持ち主に聞く（ワザのダメージの要素と同じ。v0.523 までは内部エラーで、ワザを使えなかった）。"""
    effect = deferred.instance.implementation
    for i, pokemon_id in enumerate(bench):
        try:
            deal_damage(res, child, OPPONENT_BENCH, effect.amount, pokemon_id=pokemon_id, weakness_resistance=False, guard=guard if i == 0 else None,
                        guard_suspend=res.window_decisions, log_extra={"secrete_poison": True, "effect": str(child.frame.attack_key)})
        except BenchGuardRequest as request:
            raise SecreteGuardRequest(request, (deferred.instance.owner, deferred.instance.pokemon_id, deferred.received, tuple(bench[i:]), child.fired,
                                                tuple((d.instance.owner, d.instance.pokemon_id, d.instance.definition.name, d.received) for d in child.pending))) from None
    fire_returned(res, child)


def resume_secrete_bench(res: Resolution, fs: FrameState) -> None:
    """v0.524: ``res.secrete_bench`` の続き。効果・枠を作り直し（どく・それまでのダメージは処理し直さない）、答えた控えのダメージから続ける。"""
    (owner, pokemon_id, received, bench, fired, pending), guard = res.secrete_bench
    res.secrete_bench = None
    deferred = restore_deferred(res, fs, ((owner, pokemon_id, "secrete_poison", received),))[0]
    effect = deferred.instance.implementation
    child = res.open_frame(FrameKind.RETALIATION, parent=fs.frame.id, player=owner, source_pid=pokemon_id, attack_key=AttackKey(effect_attack_card(res.state, effect), effect.attack_index))
    child.origin = deferred.instance
    child.fired = fired
    child.pending.extend(restore_deferred(res, child, pending))
    _secrete_bench_damage(res, child, deferred, tuple(bench), guard)


ACTIONS: dict[str, Callable[[Resolution, FrameState, Deferred], None]] = {
    "power_damage_to_damage_source": power_damage_to_damage_source,
    "attack_damage_to_damage_source": attack_damage_to_damage_source,
    "power_confusion_to_damage_source": power_confusion_to_damage_source,  # v0.42
    "drain_energy_from_damage_source": drain_energy_from_damage_source,  # v0.68
    "counters_to_damage_source_on_heads": counters_to_damage_source_on_heads,  # v0.81
    "reflect_damage_to_damage_source": reflect_damage_to_damage_source,  # v0.83
    "power_sleep_to_damage_source": power_sleep_to_damage_source,  # v0.84
    "bolt_return_on_heads": bolt_return_on_heads,  # v0.86
    "power_damage_both_actives_on_tails": power_damage_both_actives_on_tails,  # v0.87
    "poison_damage_source": poison_damage_source,  # v0.87
    "split_from_deck": split_from_deck,  # v0.87
    "poison_and_bench_damage_to_opponent": poison_and_bench_damage_to_opponent,  # v0.119
}


# ---------------------------------------------------------------- きぜつの判定（同時のきぜつ・任意の効果）・きぜつの処理（写し）


def knocked_out(state: GameState, forced: set[int] | frozenset[int] = frozenset()) -> list[tuple[int, PokemonInPlay]]:
    """HP 以上のダメージの場のポケモン（番でないプレイヤー → 番のプレイヤー、それぞれバトル場 → ベンチ。v0.13 と同じ順番）。v0.31: ``forced``
    （ダメージによらず「きぜつ」するポケモンの番号。「みちづれ」）も同じ順番で含める。"""
    current = state.current_player
    return [
        (owner, pokemon)
        for owner in (1 - current, current)
        for pokemon in state.players[owner].in_play()
        if pokemon.pokemon_id in forced or (not state.is_face_down(pokemon) and pokemon.damage >= hp_of(state, pokemon))  # v0.67: うらのカードはダメージなし
    ]


def knocked(res: Resolution) -> list[tuple[int, PokemonInPlay]]:
    """この解決で「きぜつ」するポケモン（HP 以上のダメージと、``res.forced``。v0.31）。"""
    return knocked_out(res.state, res.forced)


def win_conditions(state: GameState, gone) -> tuple[bool, bool]:
    """v0.243（docs/c18-one-side-win-v0.243.md）: ポケモン ``gone``（(持ち主, ポケモン) の並び）が「きぜつ」してサイドを取ったとき、プレイヤーごとに勝ちの条件（自分がサイドを
    取り終える・相手の場にポケモンがいなくなる。p.311）を満たすか。カウントされないきぜつ（なにかの化石・ピッピ人形。v0.47）では相手はサイドを取らない。v0.239 の「みちづれ」
    （``flow._destiny_bond``）・C18 の枠の比べ（``check_simultaneous``）・［ファイナルビーム］の使う答えの確かめ（``knock_out_beam_problem``）・v0.13 の止める関数の経路の確かめ
    が同じ条件を使った。v0.245（docs/both-win-v0.245.md）で双方が満たす場合も止めなくなり、エンジンの判定では使わない（勝ち負けは ``judge.decide``。テストが盤面の確かめに使う）。
    状態を変えない。"""
    taken = {player: sum(1 for owner, pokemon in gone if owner != player and E.counts_as_knockout(state, pokemon)) for player in (0, 1)}
    return tuple(  # type: ignore[return-value]
        bool(taken[player] and taken[player] >= len(state.players[player].prizes))
        or not [p for p in state.players[1 - player].in_play() if all(p is not k for _, k in gone)]
        for player in (0, 1)
    )


def check_simultaneous(res: Resolution, *, after_attack: bool = False) -> None:
    """HP 以上のポケモンの「HP 以上になった枠」が分かれていれば、同時のきぜつか（p.324）が決まらない場合として止める。

    同じ枠（1 つのワザ）の中のきぜつは同時（p.324。CONFIRMED）。分かれる枠に返す効果の枠（またはその中の枠）があれば W24・S37、
    特殊能力のダメージの枠があれば C18。記録のないポケモン（前のコマンドで HP 以上になった。決定のあと）は比べない。

    v0.243（docs/c18-one-side-win-v0.243.md）・v0.244（docs/c18-no-win-v0.244.md）・v0.245（docs/both-win-v0.245.md）: ``after_attack`` なら（ワザのあとのきぜつの判定の窓。
    ``flow._finish_attack``）、C18 の場合は止めない（片方だけが勝ちの条件を満たす: v0.243、どちらも満たさない: v0.244、双方が満たす: v0.245。v0.239 の「みちづれ」と同じ読み S:
    ワザと特殊能力によるきぜつを同じきぜつの処理で扱い、両方のプレイヤーが取るならサイドを取る順番を番のプレイヤーが選び、サイドを取ったあとで勝ち負けを ``judge.decide``
    （p.311 の表。満たした条件の多いほうの勝ち、同じならサドン・デス）で決める。勝ち負けが決まらなければ、両方がバトル場に出して対戦を続ける。プレイ用エンジンの実装解釈で、
    当時の公式の裁定ではない）。同じきぜつの判定ではたらくほかの効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・学習装置・「みちづれ」）がある場合は今までどおり止める。
    決定の前の確かめ（``programs`` の ``suspend``。答えていない選択があり、あとの要素できぜつが増えうる）は ``after_attack`` を使わない。

    v0.246（docs/retaliation-both-ko-v0.246.md）: 返す効果の枠（W24・S37。前の番のワザの効果で返すダメージ: ［ほのおのかべ］・［こうらがえし］・［クロスカウンター］・
    「リフレクトシールド」・「どくをだす」）も、``after_attack`` で同じきぜつの判定のほかの効果がなければ止めない（C18 と同じ読み S。今のワザによるきぜつと、そのワザが
    はたらかせた返すダメージによるきぜつを同じきぜつの処理で扱う。プレイ用エンジンの実装解釈）。

    v0.247（docs/exp-all-both-ko-v0.247.md）: 同じきぜつの判定のほかの効果が学習装置の候補 1 件だけなら、C18・W24・S37 で止めない（学習装置はエネルギーを移すだけで、
    きぜつするポケモンと勝ちの条件を変えない。``flow._finish_attack`` が今までどおり学習装置の決定を出し、答えのあとのきぜつの処理が 2 匹を同時のきぜつとして扱う。プレイ用
    エンジンの実装解釈）。学習装置の候補が 2 件以上・きぜつしない効果や加える効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・「みちづれ」）がある場合は止める。

    v0.248（docs/multi-exp-all-v0.248.md）: 学習装置の候補が 2 件以上でも、同じ持ち主の同じ対戦ポケモンのきぜつの候補だけなら止めない（``exp_all_group``。持ち主が順番を選んで
    1 つずつ答え、すべて答えたあとのきぜつの処理が 2 匹を同時のきぜつとして扱う）。ほかの効果がある場合は止める。"""
    frames = {res.knocked_by[pokemon.pokemon_id] for _, pokemon in knocked(res) if pokemon.pokemon_id in res.knocked_by}
    if len(frames) < 2:
        return
    involved = {frame.id: frame for frame_id in frames for frame in res.ancestors(frame_id)}
    for kind, key, error in ((FrameKind.RETALIATION, "retaliation_double_knockout", _retaliation_error),
                             (FrameKind.POWER_DAMAGE, "counterattack_double_knockout", _counterattack_error)):
        found = [frame for frame in involved.values() if frame.kind is kind]
        if found:
            if after_attack and not _other_ko_window_effects(res, exp_all_group=True):
                return
            if kind is FrameKind.POWER_DAMAGE and not after_attack and mid_attack_simultaneous(res, res.frames[min(f.id for f in found)]):
                return  # v0.431: ワザの途中の決定の前でも、続行規約があれば止めない
            raise res.question(key, f"枠 {sorted(frames)}", error(res, res.frames[min(f.id for f in found)]))
    raise RuntimeError(f"原因の枠が分かれたきぜつ（枠 {sorted(frames)}）の問いが questions にない（エンジンの不具合）")


MID_ATTACK_KNOCKOUT_PATH = "decision_after_power_damage"  # v0.431: C18 の続行規約の経路


def mid_attack_simultaneous(res: Resolution, fs: FrameState) -> bool:
    """v0.431（docs/play-convention-tr122-v0.431.md。C18。決定用の一覧の P6）: ワザのダメージで HP 以上になったポケモンと、特殊能力のダメージ（［ショックボム］など。枠 ``fs``）で HP 以上になった
    ポケモンがいて、ワザの残りの処理が決定を待つとき、続行規約があれば規約を当てた記録を書いて真（止めない。ワザのあとのきぜつの判定で、同時のきぜつとして処理する。決定をまたぐと原因の
    枠の記録はなくなるが、判定はまとめて行う）。同じきぜつの判定ではたらくほかの効果（こんじょう・きあいのハチマキなど）があれば偽。同じワザの記録は 1 回。"""
    from ..conventions import continuation_for_path, record_application

    state = res.state
    lookup = continuation_for_path(state, "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT", MID_ATTACK_KNOCKOUT_PATH)
    if lookup is None or _other_ko_window_effects(res, exp_all_group=True):
        return False
    for event in reversed(state.log):
        if event["kind"] == "attack":
            break
        if event["kind"] == "convention_applied" and event.get("element") == MID_ATTACK_KNOCKOUT_PATH:
            return True
    parent = res.frames[fs.frame.parent].frame
    record_application(state, lookup, player=fs.frame.player, source=str(parent.attack_key), pokemon_id=fs.frame.source_pid, target_owner=parent.player, target=parent.source_pid,
                       element=MID_ATTACK_KNOCKOUT_PATH)
    return True


def _other_ko_window_effects(res: Resolution, *, exp_all_group: bool = False) -> bool:
    """v0.243: 同じきぜつの判定ではたらくほかの効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・学習装置・「みちづれ」）の候補があるか（解決の記録を残さない。
    ``knockout_survival_overlap`` と同じ求め方）。あれば片方だけの勝ちでも C18 で止める（きぜつするポケモン・勝ち負けがその効果で変わりうる）。
    v0.247: 学習装置の候補 1 件だけは数えない（エネルギーを移すだけで、きぜつするポケモン・勝ちの条件を変えない）。v0.248: ``exp_all_group`` なら、同じ持ち主の同じ対戦ポケモンの
    きぜつの学習装置の候補（``exp_all_group``）は何件でも数えない。"""
    state = res.state
    current = state.current_player
    if any(owner != current and destiny_bond(state, pokemon) is not None for owner, pokemon in knocked(res)):
        return True
    if ko_prevention_offers(res, record=False) or knock_out_power_offers(res, record=False) or focus_band_offers(res, record=False):
        return True
    exps = exp_all_offers(res, record=False)
    return bool(exps) and not (exp_all_group and is_exp_all_group(exps))


def is_exp_all_group(exps) -> bool:
    """v0.248: 学習装置の候補（``exp_all_offers``）が、同じ持ち主の同じ対戦ポケモンのきぜつのものだけか（候補は番でないプレイヤーのバトル場のポケモンのきぜつだけなので、今の
    写しではいつも真。持ち主が順番を選んで 1 つずつ処理できる場合）。空なら偽。"""
    return bool(exps) and len({(owner, pokemon.pokemon_id) for owner, pokemon, _, _ in exps}) == 1


def _damage_target(res: Resolution, fs: FrameState) -> int:
    """返す効果・特殊能力のダメージの枠がダメージを与えた相手（起こした枠の、ダメージを与えたポケモン）。"""
    return res.frames[fs.frame.parent].frame.source_pid


def _retaliation_error(res: Resolution, fs: FrameState):
    """W24・S37 の理由の文（v0.13 と同じ文。``effects.retaliation_double_knockout_error``）。返すダメージは、この枠でのせた最終ダメージ。"""
    target = _damage_target(res, fs)
    if fs.origin is None or target not in fs.applied or not isinstance(fs.origin.implementation, Retaliation):
        return None  # 理由の文の値がない（questions の表の文を使う。v0.83: 「リフレクトシールド」の枠も表の文）
    return retaliation_double_knockout_error(fs.frame.source_pid, fs.origin.implementation, fs.applied[target], target, res.state)


def _counterattack_error(res: Resolution, fs: FrameState):
    """C18 の理由の文（v0.13 と同じ文。``effects.counterattack_double_knockout_error``）。"""
    target = _damage_target(res, fs)
    if target not in fs.applied:
        return None  # 理由の文の値がない（questions の表の文を使う）
    # v0.17b: 理由の文に、ダメージを与えた特殊能力の名前とページ（はんげきは v0.16 までと同じ文）
    return counterattack_double_knockout_error(fs.frame.source_pid, fs.applied[target], target, *power_name_and_page(res.state, fs.origin.power_key))


def ko_prevention_offers(res: Resolution, *, record: bool = True) -> list[tuple[int, PokemonInPlay, C.EffectInstance]]:
    """きぜつの判定の窓: 任意の効果（こんじょう）の候補（v0.13 の ``_ko_prevention_offer`` と同じ答え）。v0.110: ``record`` が偽なら、解決の記録を残さず、2 つ以上でも問いにしない
    （「きぜつ」しない効果とかかわるかを確かめるだけ。``knockout_survival_overlap``）。"""
    state = res.state
    offers = []
    for owner, pokemon in knocked(res):
        for instance in C.in_window(state, Window.KO_CHECK, owner, pokemon, res.catalog):
            if instance.definition.timing is not C.Timing.OFFER or instance.definition.decision_kind != KO_PREVENTION:
                continue  # v0.61: ［ファイナルビーム］（KNOCK_OUT_POWER）は knock_out_power_offers
            able = res.ko_prevention_able.get(pokemon.pokemon_id)
            if able is None:
                if owner == state.current_player:
                    break  # 相手のワザのダメージで HP 以上になったのではない（G4・G5）
                if pokemon.pokemon_id in res.effect_ko:
                    break  # v0.100: ワザの効果で「きぜつ」する（ダメージではない。こんじょうは「相手のワザによるダメージで」）
                raise RuntimeError(f"任意の効果を持つポケモン {pokemon.pokemon_id} が HP 以上なのに、ダメージを受けたときの写しがない（エンジンの不具合）")
            if able and not C.offer_stopped(state, instance, pokemon):
                offers.append((owner, pokemon, instance))
                if record:
                    res.trace.record(CandidateFound(Window.KO_CHECK, instance.name, pokemon.pokemon_id, None))
            break
    if len(offers) > 1 and record:
        raise res.question("multiple_ko_prevention", f"{[o[1].pokemon_id for o in offers]}")
    return offers


def ko_cause(res: Resolution, pokemon_id: int) -> tuple[int, int, bool] | None:
    """HP 以上になった場のポケモンのきぜつの原因（v0.61）: (原因の枠のプレイヤー, ダメージを与えたポケモンの番号, ワザの分類の枠か)。この解決の枠（``knocked_by``）か、決定を
    またいで運んだ値（``ko_carried``）。どちらもなければ None。v0.100: ワザの効果で「きぜつ」させたポケモン（``effect_ko``）は、(ワザを使ったプレイヤー, ワザを使ったポケモン, 真)。"""
    if pokemon_id in res.knocked_by:
        frame = res.frames[res.knocked_by[pokemon_id]].frame
        return frame.player, frame.source_pid, frame.damage_class is DamageClass.ATTACK
    if pokemon_id in res.effect_ko:
        player, source = res.effect_ko[pokemon_id]
        return player, source, True
    return res.ko_carried.get(pokemon_id)


def knock_out_by_effect(res: Resolution, fs: FrameState, owner: int, pokemon: PokemonInPlay) -> None:
    """v0.100（docs/sketch-perish-song-history-v0.100.md 6 章）: ワザの効果で、``owner`` の場のポケモン ``pokemon`` を「きぜつ」させる（ムウマの「ほろびのうた」の「相手は「きぜつ」する」）。

    - ダメージではない: ダメージ・ダメージカウンターをのせず（残りHPぶんの架空のダメージにしない）、ダメージの計算（弱点・抵抗力）・ダメージを受けたときの効果・［ずらかる］・ワザのダメージで
      HP 以上になった記録（``knocked_by``・``damage_ko``。こんじょう・きあいのハチマキ・学習装置の候補）は起こらない
    - きぜつの判定・処理は、ワザのあとの既存の処理（``flow._finish_attack``）で HP 以上のポケモンといっしょに扱う（``res.forced``。同じワザの中のきぜつは同時。p.324）。サイド・
      トラッシュ・リサイクルエネルギー・勝ち負け・バトル場に出す決定・ふしちょう・「みちづれ」の判定は、その処理が決める
    - 原因（ワザを使ったプレイヤー・ワザを使ったポケモン）を ``res.effect_ko`` に残す（``ko_cause``。［ファイナルビーム］の「相手のワザによって「きぜつ」する時」の候補）
    - ログ ``effect_knock_out``（``player``・``pokemon``・``pokemon_id``（ワザを使ったプレイヤー・ポケモン）・``effect``・``target_player``・``target_pokemon``・``target_pokemon_id``）"""
    if fs.frame.kind is not FrameKind.ATTACK or owner == fs.frame.player:
        raise RuntimeError("ワザの効果できぜつさせるのは、ワザの枠の、相手のポケモンだけ（今の写しでは起こらない。エンジンの不具合）")
    res.forced.add(pokemon.pokemon_id)
    res.effect_ko[pokemon.pokemon_id] = (fs.frame.player, fs.frame.source_pid)
    located = res.state.find_pokemon(fs.frame.source_pid)
    res.state.add_event("effect_knock_out", player=fs.frame.player, pokemon=None if located is None else located[1].card, pokemon_id=fs.frame.source_pid,
                        effect=str(fs.frame.attack_key), target_player=owner, target_pokemon=pokemon.card, target_pokemon_id=pokemon.pokemon_id)


def effect_ko_entries(res: Resolution) -> tuple[tuple[int, int, int], ...]:
    """v0.100: 決定の続きの情報に運ぶ、ワザの効果で「きぜつ」させたポケモン（``res.effect_ko``。(番号, ワザを使ったプレイヤー, ワザを使ったポケモン) の並び。番号の順）。"""
    return tuple(sorted((pid, player, source) for pid, (player, source) in res.effect_ko.items()))


def restore_effect_ko(res: Resolution, entries) -> None:
    """v0.100: 続きの情報で運んだ ``effect_ko_entries`` を、新しい解決にもどす（決定のあとのきぜつの判定でも「きぜつ」する。``res.forced`` にも入れる）。"""
    for pid, player, source in entries:
        res.forced.add(pid)
        res.effect_ko.setdefault(pid, (player, source))


def knock_out_power_offers(res: Resolution, *, record: bool = True) -> list[tuple[int, PokemonInPlay, C.EffectInstance, int | None]]:
    """きぜつの判定の窓: 相手のワザによって「きぜつ」する時に使えるダメージを与える特殊能力（［ファイナルビーム］。``KNOCK_OUT_POWER``）の候補 (持ち主, ポケモン, 効果,
    「きぜつ」させたポケモンの番号)（v0.61）。

    - 原因の枠がワザの分類（ワザ・返す効果のダメージ・ワザでのせたダメージカウンター）で、そのプレイヤーが持ち主の相手。特殊能力のダメージ・こんらん・自分のワザでは使えない
    - きぜつの判定の時点でねむり・マヒ・こんらんでない（「状態のまま「きぜつ」する時」）、かがくへんかガス・まきちらせ!ベトベトガス・ショックアイでない（``offer_stopped``）
    - 「きぜつ」させたポケモンが場にいる（いなければダメージを与える相手がいない）
    - 「みちづれ」で「きぜつ」するポケモンは原因の枠がない（「きぜつ」させたポケモンは None。呼ぶ側が HC2 と同じ問いで止める）
    - v0.100: ワザの効果で「きぜつ」するポケモン（``effect_ko``。ほろびのうた）は、そのワザを使ったポケモンが「きぜつ」させたポケモン（``ko_cause``）"""
    state = res.state
    offers = []
    for owner, pokemon in knocked(res):
        for instance in C.in_window(state, Window.KO_CHECK, owner, pokemon, res.catalog):
            if instance.definition.decision_kind != KNOCK_OUT_POWER:
                continue
            if C.blocked_by_status(instance, pokemon) or C.offer_stopped(state, instance, pokemon):
                break
            if pokemon.pokemon_id in res.forced and pokemon.pokemon_id not in res.knocked_by and pokemon.pokemon_id not in res.effect_ko:
                offers.append((owner, pokemon, instance, None))
                break
            cause = ko_cause(res, pokemon.pokemon_id)
            if cause is None or not cause[2] or cause[0] == owner:
                break
            located = state.find_pokemon(cause[1])
            if located is None:
                break
            offers.append((owner, pokemon, instance, cause[1]))
            if record:  # v0.110: 偽なら記録を残さない（``knockout_survival_overlap``）
                res.trace.record(CandidateFound(Window.KO_CHECK, instance.name, pokemon.pokemon_id, None))
            break
    return offers


def focus_band_offers(res: Resolution, *, record: bool = True) -> list[tuple[int, PokemonInPlay, Any, Any]]:
    """v0.81: きぜつの判定の窓で、きあいのハチマキがはたらく候補 (持ち主, ポケモン, ついているカード, 実装)。相手のワザの分類のダメージで HP 以上になった（``res.damage_ko``）
    ポケモンで、きあいのハチマキがついているもの。"""
    found = []
    for owner, pokemon in knocked(res):
        band = focus_band_of(res, pokemon)
        if band is not None:
            found.append((owner, pokemon, band[0], band[1]))
            if record:  # v0.110: 偽なら記録を残さない（``knockout_survival_overlap``）
                res.trace.record(CandidateFound(Window.KO_CHECK, "focus_band", pokemon.pokemon_id, None))
    return found


def exp_all_offers(res: Resolution, *, record: bool = True) -> list[tuple[int, PokemonInPlay, PokemonInPlay, Any]]:
    """v0.81: きぜつの判定の窓で、学習装置を使うかを聞く候補 (持ち主, きぜつする対戦ポケモン, 学習装置をつけたポケモン, ついているカード)。

    - 相手の番に（持ち主が番でないプレイヤー）、持ち主の対戦ポケモン（バトル場）が、相手のワザの分類のダメージで HP 以上になった（``res.damage_ko``）
    - 学習装置をつけたポケモンは、その対戦ポケモンと別で、同じ判定できぜつしない（つけ替えても結果が変わらないので聞かない。実装上の読み方）
    - 対戦ポケモンに、選べるエネルギーカード（基本エネルギーカード。v0.249 からレインボーエネルギーは入らない）がある（なければ選ぶものがないので聞かない）
    - v0.250（docs/exp-all-legend-body-v0.250.md）: 対戦ポケモンが［でんせつのからだ］（バトル場にいるかぎり「トレーナーカード」の効果を受けない。力がはたらいているとき。
      ``effects.trainer_immunity``）なら、学習装置の効果（バトル場のポケモンからエネルギーカードを移す）を受けないので聞かない（学習装置が何枚でも、順番の決定も出さない。学習装置は
      ついたまま、エネルギーカードはきぜつしたポケモンといっしょにトラッシュ。カード文面に基づく実装解釈で、当時の直接裁定は未確認）。v0.249 までは聞いて、選ぶと LB1 で止めた"""
    state = res.state
    gone = knocked(res)
    gone_ids = {pokemon.pokemon_id for _, pokemon in gone}
    found = []
    for owner, pokemon in gone:
        cause = res.damage_ko.get(pokemon.pokemon_id)
        if owner == state.current_player or state.players[owner].active is not pokemon or cause is None or cause[0] == owner:
            continue
        if not exp_all_options(state, pokemon) or E.trainer_immunity(state, pokemon) is not None:
            continue
        for holder in state.players[owner].in_play():
            if holder is pokemon or holder.pokemon_id in gone_ids:
                continue
            tool = E.tool_effect_of(state, holder, E.ExpAll)
            if tool is not None:
                found.append((owner, pokemon, holder, tool[0]))
                if record:  # v0.110: 偽なら記録を残さない（``knockout_survival_overlap``）
                    res.trace.record(CandidateFound(Window.KO_CHECK, "exp_all", holder.pokemon_id, None))
    return found


def exp_all_options(state: GameState, pokemon: PokemonInPlay) -> tuple[int, ...]:
    """v0.81: 学習装置でつけ替えるのを選べるカード（ついている順）: 基本エネルギーカード。

    v0.249（docs/exp-all-basic-only-v0.249.md）: 場についているレインボーエネルギーは、カードの文面の「基本エネルギーカード」に当たらない特殊エネルギーカードとして外す（場で
    基本タイプのエネルギーを供給していても、カード分類は特殊エネルギー。v0.199 のエナジーコントロールと同じ読みで、カード文面とカード分類に基づく実装解釈。当時の直接裁定は未確認）。
    v0.248 までは選べるが選ぶと止める（RB3）カードとして入れていた。ほかの処理の RB3 には当てはめない。"""
    return tuple(uid for uid in pokemon.energy if state.card_def(uid).is_basic_energy)


def exp_all_unresolved(state: GameState, active: PokemonInPlay, holder: PokemonInPlay) -> tuple[tuple[int, ...], str | None, str | None]:
    """v0.81: 学習装置の決定のうち、選ぶと止めるカード・停止コード・理由（きぜつする対戦ポケモンが［でんせつのからだ］（LB1）・つけ替える先がクリスタルビームの効果を受けている
    （CB1））。v0.249: レインボーエネルギーは選べるもの（``exp_all_options``）に入らないので、RB3 の判定はない。

    v0.250（docs/exp-all-legend-body-v0.250.md）: 新しい対戦では、［でんせつのからだ］の対戦ポケモンは学習装置の候補にならない（``exp_all_offers``）ので、LB1 の判定に来ない。
    来るのは、v0.249 までに作った状態の写し（pickle。前の版の写しを後の版で読む向きの互換）が待つ学習装置の順番の決定に答えたあとだけで、その写しの決定と同じ形（移すを選ぶと
    LB1 で止める。見送るはいつも答えになる）で次の決定を出す。"""
    options = exp_all_options(state, active)
    if E.trainer_immunity(state, active) is not None:
        # v0.117（LB1）: v0.249 までの形の写しの続きだけ（上の説明）。つけ替えない答えはいつも選べる
        return options, E.LEGEND_BODY_TARGET_CODE, E.LEGEND_BODY_TARGET_REASON
    if E.energy_attach_block(state, holder) is not None:
        error = E.attach_block_scope_error(holder, "学習装置のつけ替え")
        return options, error.code, error.message
    return (), None, None


def knock_out_beam_problem(res: Resolution, owner: int, pokemon: PokemonInPlay, instance: C.EffectInstance, source_id: int) -> tuple[str, str] | None:
    """［ファイナルビーム］を使うを選んだときに止める理由（v0.61）: 数え方・弱点・抵抗力（RB1・BZ2・Z9。``effects.BeamOnKnockOut.use_problem``）。
    v0.61〜v0.244 は、ダメージで「きぜつ」させたポケモンもきぜつし勝ち負けが変わる場合も C18 で止めた（v0.243 からは双方が勝ちの条件を満たす場合だけ）。v0.245
    （docs/both-win-v0.245.md）: 勝ちの条件によらず止めない（ワザのあとの判定 ``check_simultaneous`` と揃える。双方のきぜつを同じきぜつの処理で扱い、サイドを取ったあとで
    勝ち負けを ``judge.decide`` で決める。v0.239 の「みちづれ」と同じ読み S。プレイ用エンジンの実装解釈）。"""
    state = res.state
    _, source = state.find_pokemon(source_id)
    return instance.implementation.use_problem(state, pokemon, source)


def capture_post_knockout(res: Resolution, knocked: list[tuple[int, PokemonInPlay]], *, record: bool = True) -> tuple[tuple[int, int, str, int], ...]:
    """きぜつの処理の窓（トラッシュの前）: きぜつしたときに使える効果（ふしちょう）を使えるかを、きぜつするときの状態で写す
    （v0.13 の ``_post_knockout_candidates`` と同じ答え）。

    v0.31: ``record`` が False なら、記録（窓・候補）を残さずに、問い（P19・P32）に当たるかだけを確かめる（ワザのあとのきぜつの判定の窓で、
    先読みの範囲の中で確かめるため。``flow._finish_attack``）。"""
    state = res.state
    if record:
        res.trace.record(WindowOpened(Window.KO_PROCESS, None))
    knocked_ids = {pokemon.pokemon_id for _, pokemon in knocked}
    candidates = []
    for owner, pokemon in knocked:
        for instance in C.in_window(state, Window.KO_PROCESS, owner, pokemon, res.catalog):
            if instance.definition.timing is not C.Timing.OFFER:
                continue
            if C.blocked_by_status(instance, pokemon):
                break  # ねむり・マヒ・こんらんのまま「きぜつ」する（P13〜P15）
            gas = C.suppressors(state, instance)
            tower = E.discard_to_hand_suppressor(state)
            towered = tower is not None and getattr(instance.implementation, "discard_to_hand_only", False)
            if gas and all(pid in knocked_ids for pid in gas) and not towered:
                raise res.question("post_knockout_gas_source_knocked", f"{pokemon.pokemon_id} と {gas}")
            # v0.75: ポケモンタワーで効果が消える特殊能力（ふしちょう）は、ガスの発生源がいっしょにきぜつしても、ガスで消えていても消えていなくても
            # 使っても状態が同じなので P19 に当たらず、機会を出さない（P19 の問いそのものは変えない。タワーがなければ今までどおり止める）
            if gas or C.offer_stopped(state, instance, pokemon):
                break  # v0.59: まきちらせ!ベトベトガス・「ショックアイ」（きぜつするときの状態で決める。P13〜P18 と同じ時点）
            if towered:
                # v0.74: ポケモンタワーで、ふしちょう（トラッシュから手札に加える。CR-PHOENIX-RETURN）の効果が消える。使っても状態は同じなので、機会を出さない
                # （きぜつ・トラッシュ・サイドは変えない）
                if record:
                    E.log_discard_to_hand_suppressed(state, owner, tower, power=str(instance.power_key), card=pokemon.card)
                break
            copied = copied_rebirth_question(state, pokemon, instance.power_key)
            if copied is not None:
                raise res.question(copied, f"ポケモン {pokemon.pokemon_id}・{instance.power_key}")
            candidates.append((owner, pokemon.card, instance.power_key.card_id, instance.power_key.power_index))
            if record:
                res.trace.record(CandidateFound(Window.KO_PROCESS, instance.name, pokemon.pokemon_id, None))
            break
    if len(candidates) > 1 and post_knockout_order_lookup(state, candidates) is None:
        raise res.question("multiple_post_knockout", f"{candidates}")
    return tuple(candidates)


COPIED_REBIRTH_QUESTIONS = ("post_knockout_copied_transform", "post_knockout_copied_super_transform")


def copied_rebirth_question(state: GameState, pokemon: PokemonInPlay, key) -> str | None:
    """v0.556（docs/play-convention-tr160-v0.556.md）: きぜつする ``pokemon`` の、きぜつしたときに使える特殊能力 ``key`` が、変身で写したもので、使えるかが決まらないなら、その問いの名前。
    自分のカードの特殊能力か、続行規約（［へんしん］は TF1、v0.557: ［すごいへんしん］は SV3）があれば None。状態を変えない。"""
    if pokemon.disguise is not None or key.card_id == state.cards[pokemon.card].card_id:
        return None
    if E.current_form(state, pokemon).kind == E.FORM_SUPER_TRANSFORM:
        return "post_knockout_copied_super_transform" if E.copied_super_rebirth_lookup(state) is None else None
    return "post_knockout_copied_transform" if E.copied_rebirth_lookup(state) is None else None


def post_knockout_order_lookup(state: GameState, candidates):
    """v0.284（docs/play-convention-tr35-v0.284.md）: 同じきぜつの処理で、きぜつしたときに使える効果（ふしちょう）の候補が 2 つ以上のとき（P32）、続行規約
    ``PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1``（持ち主のプレイヤーが順番を選ぶ）を引く。候補がどれも同じ持ち主のときだけ当てる（持ち主の違う候補は止める）。
    なければ None。状態を変えない。"""
    from ..conventions import continuation_for
    from .questions import QUESTIONS
    if len({owner for owner, *_ in candidates}) != 1:
        return None
    return continuation_for(state, QUESTIONS["multiple_post_knockout"].code)


# ---------------------------------------------------------------- v0.117: おいうちのダメージ（docs/retreat-return-active-powers-v0.117.md 3 章）


def pursuit_source(state: GameState, effect) -> tuple[int, PokemonInPlay] | None:
    """v0.117: おいうちの効果（``PursuitOnRetreat``）を与えたポケモン（効果を与えたプレイヤーの場の、重なったカードに ``source_card`` をふくむポケモン。進化しても同じ個体）。いなければ None。"""
    for pokemon in state.players[effect.source_player].in_play():
        if effect.source_card in pokemon.cards():
            return effect.source_player, pokemon
    return None


def _pursuit_key(effect) -> AttackKey:
    card_id, _, index = effect.attack.partition("#")
    return AttackKey(card_id, int(index))


def pursuit_amount(state: GameState, owner: int, receiver: PokemonInPlay, effect, *, bench: bool) -> tuple[int, str | None]:
    """v0.117: おいうちの効果 ``effect`` で、持ち主 ``owner`` の ``receiver`` が「にげる」ときに受ける最終ダメージと、無効にした効果の名前（無効でなければ None）。状態を変えない。

    - 効果を与えたワザ（``effect.attack``）によるダメージ（ワザの分類。発生元は効果を与えたポケモン ``pursuit_source``・実際の使い手は効果を与えたプレイヤー）。基本となるダメージは
      ``effect.amount``。弱点・抵抗力は計算しない（「「弱点・抵抗力」に関係なく」）。ワザを使ったポケモン・受けるポケモン・場の「ダメージを変更する効果」（p.321 の 2・5〜8 段階）と
      スタジアムは、ワザのダメージと同じ共通の計算（``attack_damage_modifiers``・``calculate_with_stadium``。``bench`` は受けるポケモンが控えか）
    - 受けるポケモンのダメージの要素を無効にする効果（「ダメージを受けない」状態・見えない壁・［ニュートラルシールド］など）は ``first_void``（発生元をワザの分類で渡す）
    - 発生元が場にいない（ワザを使ったポケモンを効果のあとで場から探せない）なら、発生元の効果を計算できないので止める（エンジンの未対応）。計算の順番の決定・減らす量の決定が要るときも
      決定を出せないので止める。色の読み方で答えが変わるなら VS1"""
    found = pursuit_source(state, effect)
    if found is None:
        raise UnsupportedError(E.PURSUIT_UNSUPPORTED_CODE, f"おいうちの効果を与えたポケモン（カード {effect.source_card}）が場にいない。ワザを使ったポケモンの効果をふくむダメージの"
                               "計算をできない（エンジンの未対応）")
    source = found[1]
    key = _pursuit_key(effect)
    res = Resolution(state)
    void = first_void(res, Incoming(effect.source_player, source.pokemon_id, DamageClass.ATTACK, key), owner, receiver, Window.BEFORE_DAMAGE)
    if void is not None:
        return 0, void.name
    modifiers = E.attack_damage_modifiers(state, source, receiver, attack=key, bench=bench)
    receiving = E.receiving_of(state, receiver)
    try:
        final = E.same_for_type_readings(state, (source, receiver), lambda views: E.calculate_with_stadium(
            state, effect.amount, views[0], views[1], modifiers, receiving=receiving, weakness_resistance=False).final)
    except (DamageOrderRequired, DamageReductionRequired, DamageOptionRequired):
        # v0.119: 受けるポケモンの使うかを選ぶ効果（［シェルアーマー］）の決定も同じ
        raise UnsupportedError(E.PURSUIT_UNSUPPORTED_CODE, f"おいうちのダメージ（ポケモン {receiver.pokemon_id}）の計算に、順番・減らす量・使うかの決定が要る（「にげる」の中で決定を"
                               "出すのはエンジンの未対応）") from None
    except E.TypeReadingsDiffer as differ:
        raise E.shift_duration_error(differ.pokemons[0], f"おいうちのダメージの計算（ポケモン {receiver.pokemon_id}）", state=state) from None
    return final, None


def pursuit_problems(state: GameState, owner: int, receiver: PokemonInPlay, final: int, worst_before: int | None = None) -> None:
    """v0.117: おいうちのダメージ ``final`` を ``receiver`` に与えるときに、「にげる」の処理の中で扱えない（エンジンの未対応）共通の処理があれば止める（状態を変える前）。

    - 受けるときにコインで受けるかを決める効果（「とうめい」など。``Timing.REPLACE``）・「ダメージを受けたとき」の効果（はんげき・返す効果・［はしりさる］など。受けたときの窓の候補）
    - HP 以上になりうる（``worst_before`` は、同じ時点のほかの反応のあとにのりうるダメージ）とき、きぜつの判定の窓の効果（こんじょう・［ときわたり］・［ファイナルビーム］など）・
      こらえる・こうてつか・きあいのハチマキ（「にげる」のあとの場の整理は、ワザのきぜつの判定の窓を通らない）
    - 控えのポケモンへのダメージの［ベンチガード］（v0.65 の ``bench_guard_outside_attack_check``）"""
    if final <= 0:
        return
    for window in (Window.BEFORE_DAMAGE, Window.DAMAGE_RECEIVING):
        for instance in C.in_window(state, window, owner, receiver):
            definition = instance.definition
            reacts = definition.timing is C.Timing.REPLACE if window is Window.BEFORE_DAMAGE else (
                definition.timing is C.Timing.DEFER or (definition.timing is C.Timing.OFFER and definition.decision_kind == REACTION_SWITCH))
            if reacts and C.working(state, instance, receiver) and (DamageClass.ATTACK in definition.trigger_classes or not definition.trigger_classes):
                raise UnsupportedError(E.PURSUIT_UNSUPPORTED_CODE, f"おいうちのダメージを受けるポケモン {receiver.pokemon_id} の「{definition.name}」（受けるときの効果）を、「にげる」の中で"
                                       "処理するのはエンジンの未対応")
    before = receiver.damage if worst_before is None else worst_before
    if before + final >= E.max_hp(state, receiver):
        effects = [i.definition.name for i in C.in_window(state, Window.KO_CHECK, owner, receiver)]
        effects += ["knockout_survival"] if knockout_survivals(state, receiver) else []
        effects += ["focus_band"] if E.tool_effect_of(state, receiver, E.FocusBand) is not None else []
        effects += [str(slot.key) for slot in E.powers_of(state, receiver) if isinstance(slot.effect, E.ReturnToDeckOnHeadsInsteadOfKnockOut)]
        if effects:
            raise UnsupportedError(E.PURSUIT_UNSUPPORTED_CODE, f"おいうちのダメージで HP 以上になりうるポケモン {receiver.pokemon_id} の、きぜつの判定の効果 {effects} を「にげる」の中で"
                                   "処理するのはエンジンの未対応")
    if state.players[owner].active is not receiver:
        E.bench_guard_outside_attack_check(state, owner, receiver, final)
