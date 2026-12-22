"""ログと状態の整合・書き出しの形式の監査（v0.4e。docs/integration-audit-v0.4e.md 8 章・9 章）。テスト・ツールから使う道具。

ファイル名が ``test_`` で始まらないので、``python3 -m unittest`` はこのファイルを読み込まない（テストはしない）。

- ``log_problems(state)``: ``new_game`` から進めた対戦のログ（内部の完全な記録）だけから、場のポケモンのダメージ・ついている
  エネルギー・トラッシュ・サイドの枚数を組み立て直し、状態と同じかを確かめる。番の進行（番の始まりが 1 つずつ交互・番と番の
  あいだに番の終わりとポケモンチェックが 1 回ずつ）・ワザ 1 回あたりの要素の数（同じポケモンへのダメージの要素は 1 回）・
  サイドとカードの重複・持続する効果の付与と解除の対応・進化の番も確かめる。v0.5 から、特殊能力（エナジートランス）の
  エネルギーの移動（``move_energy``。直前に同じポケモンの宣言 ``pokemon_power`` が 1 つ）も組み立て直しに含める。v0.6 から、
  手札（引いた・取ったサイド → 場に出した・つけた・使った）と、特殊能力（あまごい）で手札からつけたエネルギー
  （``power_attach_energy``。直前に同じポケモンの宣言が 1 つ。手札にあった自分のカードを自分の場のポケモンへ）も組み立て直し、
  手札からつける通常の操作（``attach_energy``）が 1 番に 1 回までで、特殊能力でつけたあと（通常の操作をまだしていない番）に
  ないこと（R13 はエンジンが止める）も確かめる。宣言（``pokemon_power``）のすぐあとには、その処理（``move_energy``・
  ``power_attach_energy``・``move_damage_counter``）が 1 つある（v0.5〜v0.7 の特殊能力は決定を出さず、1 回の宣言で 1 回処理する。
  p.311）。v0.7 から、特殊能力（ダメージスワップ）のダメージカウンターの移動（``move_damage_counter``。移動元から 1 個へり、
  移動先に 1 個ふえる。自分の場のポケモンのあいだだけ・移動元と移動先が別・移動元にカウンターがあった・移動先がきぜつしない・
  登録された実装がダメージカウンターを移す特殊能力）と、ワザ（じこさいせい）のエネルギーのトラッシュ（``discard_energy``）・
  ダメージカウンターをすべてとりのぞく処理（``remove_all_damage_counters``）も組み立て直しに含める。v0.8 から、場のポケモンの
  ねむり・マヒ・こんらん（``special_condition``・``special_conditions_removed``・きぜつ）も組み立て直し、特殊能力の宣言
  （``pokemon_power``）のたびに、その時点の場（いちばん上のカード・特殊状態）から、はたらいている「かがくへんかガス」
  （``SuppressOtherPowers``）を求めて、消されている特殊能力・宣言しない特殊能力の宣言がないことを確かめる（最後の状態だけから過去の
  使用を決めない）。v0.9 から、ワザを受けるときに自動的にはたらく特殊能力（ゴーストの「とうめい」。``AttackImmunityOnHeads``）の
  ログ（``evade_check``・``attack_evaded``）を、その時点の場（いちばん上のカード・ねむり・マヒ・こんらん・かがくへんかガス）と比べる:
  はたらいている「とうめい」を持つポケモンがワザのダメージ（0 より大きい）・効果（特殊状態・入れ替え）を受ける前に判定がある・
  判定はワザ 1 回につき 1 匹 1 回（T4）・直前にゴースト側のプレイヤーの ``source: "power"`` のコインがあり結果が同じ（T33）・
  判定したポケモンがはたらいている「とうめい」を持つ（T9〜T14）・ワザの中だけ・「おもて」なら、そのワザのダメージ・効果を受けず
  （``attack_evaded`` が続く。T5）、「うら」なら、その要素をすぐに処理する・``attack_evaded`` のダメージは 0 より大きい（T21）。
  ワザ（エナジーへんかん）でトラッシュから手札に加えたエネルギーカード（``recover_energy``）も組み立て直しに含める（v0.23 からトレーナー
  （エネルギー回収）の ``retrieve_energy`` も。基本エネルギーカード・1〜2 枚・そのトレーナーを使うためにトラッシュしたカードでないこと）。
  v0.25 から、進化（``evolve``）の名前（通常の進化）と、``trainer_card`` のある進化（ポケモン育て屋さん。使っている最中のトレーナーの効果で、
  たねポケモンに系統の合う 2 進化カードを重ねた）を確かめる。
  v0.24 から、トレーナー（ポケモン交換おじさん）の ``return_to_deck``（手札 → 山札）・``reveal_from_deck``（山札 → 手札）も手札の組み立て直しに
  含める（どちらもたねポケモン・進化カード。山札は組み立て直さないので、山札にあったかは持ち主・手札とトラッシュにないことで確かめる）。
  v0.10 から、ダメージを受けたときに自動的にはたらく特殊能力（カイリキーの「はんげき」。``CounterattackDamage``）のログ
  （``counterattack``・``counterattack_skipped``）を、その時点の場と比べる: 相手のワザのダメージ（0 より大きい）を、そのときに
  はたらいている「はんげき」を持つポケモン（いちばん上のカード・ねむり・マヒ・こんらんでない・かがくへんかガスに消されていない）が
  受けたら、そのワザの中に 1 回ある（C2・C8・C19〜C24）・それ以外のダメージ（自分のワザ・どく・こんらん・移動・はんげき）では
  ない（C3〜C6・C14）・与える相手はワザを使ったポケモン・量は登録の数（10）・そのワザのダメージのあと（あとにダメージの要素が
  ない）で、ダメージ以外の効果（特殊状態・入れ替え・回復）・きぜつの前（p.89）・ダメージの組み立て直し・与えなかったのは相手が
  すでに HP 以上のとき（C15）・「はんげき」できぜつしたポケモンへの回復がない（C16）・「はんげき」できぜつしたワザのときに、
  ほかのポケモンのきぜつがない（C18。エンジンが止めるはず）。
  v0.11 から、相手のワザによるダメージで「きぜつ」するときに使える特殊能力（サカキのカイリキーの「こんじょう」。
  ``PreventKnockOutOnHeads``）のログ（``ko_prevention_declined``・``ko_prevention_declared``・``ko_prevented``・
  ``ko_prevention_failed``）を、その時点の場と比べる: 相手のワザのダメージ（0 より大きい）を受けたときにねむり・マヒ・こんらんで
  なく（G25〜G29）、ワザのあと HP 以上で、かがくへんかガスに消されていない（G31）なら、きぜつの前に答えが 1 つある（G2・G10）・
  答えはワザのあと・持ち主・登録がこんじょう・相手のワザのダメージを受けた（G3〜G7）・答えはワザ 1 回につき 1 回まで（G14）・
  宣言のすぐあとに持ち主の ``source: "power"`` のコイン（1 枚）とその結果があり、結果がコインと同じ（G13・G17）・使わない答えの
  あとにコインがない（G11）・「おもて」なら残り HP 10（G18・G20）で、そのワザのあときぜつしない（サイドもない。G33）・「うら」・
  使わないならきぜつする（G19・G34）・ダメージの組み立て直しに ``ko_prevented`` を含める。決定の中身はログにない（v0.2a）ので、
  答えと決定の対応はエンジンの不変条件で確かめる。
  v0.30 から、ワザのエネルギーのトラッシュ（``discard_energy``）の数を、そのワザの登録した実装で確かめる: じこさいせい
  （``DiscardEnergyAndRemoveAllCounters``）はダメージカウンターをすべてとりのぞく処理と同じ数、エネルギーをトラッシュしてダメージを与える
  ワザ（``DiscardEnergyThenDamage``。ひのこ・かえんほうしゃ）は、こんらんで「うら」でなければ 1 回で、そのワザのダメージの要素
  （``damage``・``damage_prevented``・「とうめい」の判定）より前・トラッシュしたのはワザを使ったポケモンについていた登録のタイプの基本
  エネルギーカード（ワザの途中の決定を待っている最後のワザだけは 0 回）。ほかのワザにはエネルギーのトラッシュがない。
  v0.31 から、v0.31 のワザ（docs/held-cards-v0.31.md）のトラッシュは、登録した実装の要素の並び（``resolution.programs.BUILDERS``）で確かめる:
  トラッシュの要素（``DiscardOwnEnergy``・自分に控えがいない／受けなかったときにトラッシュする ``MoveOwnEnergyToBench``）がなければ 0 回、
  決まった枚数の要素だけなら（こんらんの「うら」・ワザの失敗・トラッシュできなかった・効果の対象がいない・決定を待つ最後のワザでなければ）その数、
  トラッシュの要素がダメージの要素より前ならダメージの要素より前・あとならダメージの要素（``damage``・``damage_prevented``・``attack_evaded``）の
  あと、トラッシュしたのはワザを使ったポケモンについていた、要素のタイプ（None ならどのエネルギーカードでも）のエネルギーカード。相手のワザを
  自分のワザとして使ったワザ（``copy_attack``）は、そのあとを使ったワザの登録で確かめる。控えポケモンへのダメージ（``target`` が
  ``opponent_bench``）はポケモンごとに 1 回。新しいイベント（``discard_attached_energy``・``attack_heal``・``power_heal``・``recover_trainer``・
  ``attach_energy_from_discard``・``attack_attach_energy``・``discard_from_deck``・``energy_burn``・``destiny_bond``）を組み立て直しに含め、
  宣言する特殊能力のすぐあとの処理に ``energy_burn``・``power_heal`` を加え、「みちづれ」できぜつしたポケモン（``destiny_bond`` の相手）は HP 未満で
  きぜつしてよい。「とうめい」の判定のあとに続く処理に、相手のエネルギーのトラッシュ・ワザを使えなくする効果・控えへのエネルギーをつける処理を加える。
  v0.32 から、山札からベンチに出したカード（``bench_from_deck``。ワザを使ったプレイヤーの山札（手札・トラッシュにない）の、登録の名前のたねポケモン。
  場のポケモンの番号は次の番号）を場の組み立て直しに含め、``bench_from_deck``・``bench_from_deck_none`` のすぐあとに同じプレイヤーの ``shuffle``
  があること、ワザ 1 回に 1 回までであることを確かめる。``drain_heal`` のとりのぞく数（``drain_counters``）を登録の実装（半分の切り上げ・決まった数・
  与えたぶん）と照らし、実際にとりのぞいた数がのっている数までであることを確かめる。
  ログは記録で、状態の正本ではない（状態とログが食い違えば、どちらかの不具合として報告する）。
- ``serialization_problems(state)``: 形式 1〜10 の書き出しが、表せない状態では ``ValueError``（黙って落とさない）、表せる状態では
  形式 10 の書き出しから後の形式の項目を除いたものと同じになることを確かめる（v0.31 で形式 10 を加えた）。形式 11 はない。
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from kyuura_engine import effects as E
from kyuura_engine import state_to_dict
from kyuura_engine.cards import EnergyType
from kyuura_engine.decisions import DISCARD_ENERGY
from kyuura_engine.effects import ActiveRetreatIncreaseStadium, CoinReturnOwnerPokemonStadium, OwnerRetreatReductionStadium  # v0.57
from kyuura_engine.effects import HealOnAttachEnergy, RainbowEnergy  # v0.58
from kyuura_engine.effects import ConvertSelfToEnergy  # v0.59
from kyuura_engine.effects import CoinsUntilTailsReturnOpponentActiveEnergyThenEndTurn  # v0.127: 怪電波マシーン
from kyuura_engine.effects import FlashTrainer  # v0.126（カードの見分けだけに使う。並べる枚数・順番・公開の範囲は監査が独立に持つ）
from kyuura_engine.effects import DiscardAttackerEnergyOnDamage  # v0.68
from kyuura_engine.effects import EachPlayerRecoverFromDiscard  # v0.83
from kyuura_engine.effects import CoinChooseEitherPokemonHeal  # v0.89
from kyuura_engine.effects import MarkOpponentIfAbsent, MarkSelfIfAbsent, MarkSelfUpToLimit  # v0.90
from kyuura_engine.effects import AllClear, ChooseOpponentPokemonMarkIfAbsent, DamageThenCoinMarkOpponentIfAbsent  # v0.91
from kyuura_engine.effects import CoinAttackAndRetreatLock, DamageDrainThenPoison  # v0.92
from kyuura_engine.effects import LEAVE_CAUSES, LEAVE_LOCK_ELEMENT, DamageThenRetreatLockAndAttackCoinCheck  # v0.93
from kyuura_engine.markers import CLEARED as MARKERS_CLEARED
from kyuura_engine.markers import REMOVAL_REASONS as MARKER_REMOVAL_REASONS
from kyuura_engine.markers import REPLACED as MARKERS_REPLACED
from kyuura_engine.markers import USED as MARKERS_USED
from kyuura_engine.state import MARKER_AND_COUNTER_KINDS, MARKER_COLOR, MARKER_KINDS  # v0.90
from kyuura_engine.effects import CoinWashChosenBench, DamageSleepThenHealBothBench, EachPlayerLookTopTakeBasicEnergy, HealChosenBenchByEnergy  # v0.83
from kyuura_engine.effects import HealOwnPokemonWithoutDamage, LookTopTakeOneThenShuffle  # v0.83
from kyuura_engine.effects import BenchBabyOrBasicFromOwnDiscardAttack, DamageThenBubbleJump, ReturnOwnBenchToDeckAttack  # v0.84
from kyuura_engine.effects import EachPlayerEvolutionSong, EachPlayerSearchToolOnEntry, HealActiveThenSwitchOnBenchEntry  # v0.84
from kyuura_engine.effects import (  # v0.85
    AttachFromDeckUpToNamedCount, CoinAttachFromDeckOnEntry, CoinAttachFromDiscardToTypePokemon, CoinChosenSideHealAttack, CoinHealTypePokemonOnEntry,
    CoinMillDeckOnEvolve, DiscardTypeEnergyFromHand, GatherTypeEnergyCardsToSelf,
)
from kyuura_engine.effects import SleepDamageSourceOnHeads, SwitchOpponentChosenByOpponent  # v0.84
from kyuura_engine.effects import (  # v0.86
    CoinPerOpponentPokemonDamageThenHealDealt, CureBothActivesOncePerTurn, DamageOnOpponentHandEnergyAttach, DiscardDeckTopAttachTypeEnergyThenEndTurn, EvolveFromDeckByAttachedEnergyColor,
    EvolveFromDeckOnOtherEvolution, HealEachOwnPokemonOnEntry, HealThenCoinHealOnEvolve, ReturnToDeckOnHeadsAfterDamage, SwitchOpponentOnTypeEnergyAttach,
    TriggeredPower, DamageThenLockOpponentHandTrainersOnHeads, DamageThenProtectOwnBench, ATTACK_HAND_TRAINER_LOCK,
)
from kyuura_engine.state import PowersStopped  # v0.86
from kyuura_engine.state import AttackBarrier  # v0.100: やみのひとみを「ワザをうけない」で受けなかった（受けていない）
from kyuura_engine.state import StatusImmunityWhileActive, ZeroDamageAtLeast  # v0.84
from kyuura_engine.effects import BenchBasicFromOwnDiscardThenCounters  # v0.71
from kyuura_engine.effects import CoinReturnOwnPokemonWithAttachedToHand, DiscardDeckTopThenReturnTypeEnergy, LookTopTakePokemonThenShuffle  # v0.73
from kyuura_engine.effects import DiscardEnergyThenBenchBasicFromDiscard, DiscardFromHandThenRetrieveEnergy, SearchNamedFromDeckOrDiscard  # v0.73
from kyuura_engine.effects import EachPlayerMayBenchBasicFromDeck, LookDeckTopStadium  # v0.80
from kyuura_engine.effects import CoinTakeEvolutionOrBasicFromDiscard, DrawThenReturnHandCardsToDeck, LookTopTakeTrainerThenShuffleLock  # v0.80
from kyuura_engine.effects import ReturnHandDrawThenHandLock, ReturnHandEnergyThenCoinSearchBasicEnergy, SetAsideGuessKindQuiz, ShuffleThenArrangeDeckTop  # v0.80
from kyuura_engine.effects import HAND_LOCK_TRAINERS, HAND_TRAINER_LOCK, CoinsSearchBasicEnergyPerHeads, DevolveOneToHandWithBan  # v0.80
from kyuura_engine.effects import EachPlayerReturnDiscardToDeckThenHandLock, RevealDeckTopTakeSameNamed  # v0.80
from kyuura_engine.effects import GuessOpponentPrizeKind, LookOpponentHandReturnOneThenMayDraw, LookOpponentPrizesMayRedeal  # v0.80
from kyuura_engine.effects import CoinHealOwnActiveStadium  # v0.80
from kyuura_engine.effects import (  # v0.81
    BalloonBerry, BasicRetreatIncreaseStadium, CounterBerry, CounterClaw, ExpAll, FocusBand, NamedMaxHpStadium, RetreatCost, is_pokemon_tool_card,
)
from kyuura_engine.effects import ATTACK_ELEMENTS as _ATTACK_ELEMENTS, PlaceFaceDownOnBench  # v0.67
from kyuura_engine.effects import BeamOnKnockOut, DamageOnOpponentRetreat, ReturnToDeckAtRemainingHp  # v0.61
from kyuura_engine.effects import FailAndReturnOnAttack  # v0.60
from kyuura_engine.effects import (  # v0.75
    AttachDiscardEnergyCardsToSelf, AttachEnergyFromDeckToBench, AttachEnergyFromDeckToSelfExactly, CoinAttachEnergyFromDeckToSelf, RevealNamedPokemonFromDeckAny,
    ChooseBenchThenAttachFromDeck, OptionalDiscardEnergyBonusDamage,
)
from kyuura_engine.effects import CoinBenchOwnerBasicFromDeckStadium, CoinRetrieveBasicEnergyStadium, DiscardToHandSuppressionStadium  # v0.74
from kyuura_engine.effects import AttackLockWhileSourceActiveOnHeads, CoinNextTurnMultiplyElseLockAttack, LockOpponentAttackOnHeads  # v0.76
from kyuura_engine.effects import EXPIRE_TO_HAND, RockPaperScissorsRefreshHand  # v0.66
from kyuura_engine.effects import BlainesQuiz, ChallengeBenchFromDecks, CoinSetAsideOpponentHandElseEndTurn, RevealAllPrizesTrainer  # v0.63
from kyuura_engine.effects import BlainesHeightQuiz  # v0.129: カツラのクイズ その1（カードの見分けだけに使う。正解の判定・引く側・公開の範囲は監査が独立に持つ）
from kyuura_engine.heights import load_species_heights  # v0.129: 正解の参照値（写しの値。図鑑番号だけで引く）
from kyuura_engine.effects import (
    AskOpponentEachTakePrizeElseDraw,
    BenchActiveThenHandBasicToActive,
    CoinReturnOpponentHandPositions,
    CoinsReturnOpponentBenchElseEndTurn,
    LookOpponentHandThenBenchBasics,
    LookPrizeAskSwapElseDraw,
    TrainerTurnEffectTrainer,
    TO_DECK,
    TO_DECK_TOP,
    TO_HAND,
    ArrangeOwnDeckTopTrainer,
    DiscardFromHandThenDrawTrainer,
    DrawIfOnlyNamedInHand,
    EachPlayerMayDraw,
    ReturnHandsToDeckTrainer,
    ReturnHandToDeckThenDraw,
    SearchDeckTrainer,
    TakeFromDiscardTrainer,
    BenchBasicFromEitherDiscard,
    BenchBasicFromOpponentDiscard,
    BenchBasicFromOwnDiscardWithCounters,
    DevolveChosenPokemon,
    DevolveOwnPokemon,
    Shapeshift,
    TransformIntoDefender,
    ATTACK_ELEMENTS,
    ATTACK_CHECK_ELEMENT,
    COLORS,
    MaxHpPerAttachedEnergyCards,
    PlaceCountersOnDamagedOpponentPokemon,
    ShiftColor,
    ATTACK_LOCK_ELEMENT,
    DAMAGE_ELEMENT,
    ENERGY_ATTACH_ELEMENT,
    ENERGY_DISCARD_ELEMENT,
    FORCED_SWITCH_ELEMENT,
    REDUCED_DAMAGE_ELEMENT,
    DEALT_DAMAGE_ELEMENT,  # v0.108
    CURE_ELEMENT,  # v0.108
    RETREAT_LOCK_ELEMENT,
    RETURN_IN_PLAY_TO_DECK_ELEMENT,
    COUNTERS_ELEMENT,
    EVOLVE_ELEMENT,
    HEAL_ELEMENT,
    RETURN_IN_PLAY_TO_HAND_ELEMENT,
    DEVOLVE_ELEMENT,
    AttachEnergyFromDeckToSelf,
    BenchBasicsFromDeckOnEntry,
    ChargeBenchEnergyToSelf,
    CoinConditionOnEitherActive,
    DamageOpponentPokemonOnEntry,
    EntryPower,
    RecoverPokemonFromDiscardOnEntry,
    SearchEvolutionCardToHand,
    # v0.47（docs/fossil-hidden-info-v0.47.md）
    ArrangeDeckTopEffect,
    DamageThenLockOpponentTrainersOnHeads,
    HalveDamageReceived,
    LockOpponentTrainersNextTurn,
    LookOpponentHandCardToDeck,
    PeekCard,
    PlayAsPokemon,
    PreventEvolution,
    RevealOpponentHand,
    SwapPrizeWithDeckTop,
    # v0.45（docs/conditional-damage-energy-v0.45.md）
    CoinOpponentDeckTopDiscardTrainerElseHand,
    DamageThenMoveOpponentEnergyToBench,
    PutOwnerBasicFromDeckOntoBenchOnHeads,
    ENERGY_MOVE_ELEMENT,
    WAKE_ELEMENT,
    RETALIATION_COIN_TAILS,
    # v0.44（docs/search-evolution-once-attacks-v0.44.md）
    CoinDrawOrReturnHandToDeck,
    CoinEvolveSelfFromDeck,
    CoinPutOpponentDiscardOnDeckTop,
    DamageThenReturnOpponentToHand,
    CoinReturnOpponentToHandElseForceSwitch,  # v0.94
    DamageThenReturnSelfToHandOnHeads,
    EvolutionPermissionForOwnerPokemon,
    EvolveSelfFromDeck,
    ReturnHandThenRevealBasicEnergy,
    SearchNamedTrainerOnEntry,
    SearchTrainerOnHeads,
    SearchTrainerRequiredOnHeads,
    SpecialPoisonOnHeadsWithoutDamage,
    TakeEnergiesToSelf,
    TakeEnergyToSelf,
    ConfuseDamageSourceOnHeads,
    DiscardThenDraw,
    EvolveFromDeckOnHeads,
    HealChosenOpponentThenDraw,
    HealOwnPokemonOnHeads,
    MoveDamageCounter,
    MoveDamageCounterToSelf,
    MoveOpponentDamageCounter,
    PlaceCountersToRemainingHpOnHeads,
    ReturnBenchedPokemonToDeck,
    ReturnOwnPokemonBasicToHand,
    ReturnOwnPokemonToHandOnHeads,
    ReturnSelfToHand,
    SwitchOpponentOnHeads,
    SwitchSelfFromBench,
    CoinsHealOwnPokemon,
    HealAllPokemonBothSides,
    MoveOwnCountersToOpponent,
    SwapCountersOnHeads,
    DamageAndSpecialPoison,
    DamageThenSpecialPoisonOnHeads,
    AttackImmunityOnHeads,
    ConvertAttachedEnergy,
    HealOnEnergyAttach,
    RemoveOwnCounterOncePerTurn,
    CounterattackDamage,
    DamageAndDrain,
    DamageAndFullDrain, DamageAndOptionalFullDrain, RevealBasicEnergyFromDeck,
    DamageAndRemoveCounters,
    DiscardEnergyAndRemoveAllCounters,
    DiscardEnergyThenDamage,
    PreventKnockOutOnHeads,
    ReturnToHandOnKnockOut,
    SuppressOtherPowers,
    # v0.46（docs/continuous-powers-v0.46.md）
    CONTINUOUS_ACTIVE,
    CONTINUOUS_BENCH,
    AttachEnergyFromHandOnHeads,
    BonusDamageWhileConfused,
    CapDamageFromBasic,
    ContinuousPower,
    HalveActiveAttackDamage,
    IncreaseOpponentActiveRetreatCost,
    PreventTrainerUse,
    ReduceOwnActiveRetreatCost,
    ShuffleHandIntoDeckThenDraw,
    SpecialConditionImmunity,
    ZeroLargeDamageReceived,
    # v0.55
    CoinStatusOnOpponentActiveTrainer, CureSpecialConditionsTrainer, DiscardAttachedEnergyTrainer, DiscardEnergyThenHealTrainer, DiscardPileExchange,
    HealEachDamagedPokemonTrainer, HealOwnerPokemonThenDiscardHand, LookTopTakeRestDiscardTrainer, MoveAllEnergyBetweenOwnerPokemon, OpponentHandTrainerToDeck,
    ReturnBasicEnergyToHandTrainer, SwitchBothActivesTrainer,
)
from kyuura_engine.damage import ADD, HALVE_DOWN, HALVE_UP, MULTIPLY, SET, SET_IF_AT_LEAST, SET_IF_AT_MOST, ZERO_IF_AT_LEAST
from kyuura_engine.evolution import skipped_stage1_basic
from kyuura_engine.resolution.programs import (
    BUILDERS, Damage, DiscardOwnEnergy, MoveOneEnergyToBench, MoveOwnEnergyToBench, OptionalDiscardBenchDamage, ReturnOwnEnergyToHand,
    DiscardEachType, OptionalDiscardAll, OptionalDiscardForBonus,
)
from kyuura_engine.resolution.programs import TargetDamage  # v0.89
from kyuura_engine.effects import TARGET_IN_PLAY, TARGET_SIDE_BOTH, TARGET_SIDE_OPPONENT, TARGET_SIDE_OWN  # v0.89
from kyuura_engine.effects import (  # v0.95
    ArrangeDeckTopExactlyEffect, CoinLookOpponentHandMayReturnTrainer, CoinLookOpponentHandTrainerToDeck, CoinPeekOpponentDeckTopMayShuffle, DamageThenMillReturnTypeEnergy,
    DamageTimesLookedHandTrainers, LookOpponentHandAttack, OpponentDeckTopDiscardIfTrainer, ReturnOpponentAttachedTrainerToDeck,
)
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.state import (
    RETALIATION_FIXED,
    RETALIATION_KINDS,
    RETALIATION_RECEIVED,
    RETALIATION_RECEIVED_SCALED_KIND,
    NEXT_TURN_DAMAGE_KINDS,
    SOURCE_LEAVES_ACTIVE,
    PeriodAttackCoinCheck,
    PeriodAttackLock,
    PeriodLeaveLock,
    PeriodRetreatLock,
    ReceivedAttackDamageBonus,
    DealtAttackDamageReduction,  # v0.108
    CannotAttack,
    CannotAttackNextOwnTurn,
    CannotAttackWhileSourceActive,
    AttackCoinCheck,
    CannotRetreat,
    CannotUseAttack,
    CannotUseOwnAttack,
    HalvedDamage,
    DoubledDamage,
    MaxHpSet,
    NextTurnAttackDamage,
    Phase,
    ReducedDamageToSource,
    ReducedDamageToSourceNextTurn,
    ResistanceChange,
    TailsDamageGuard,
    WeaknessChange,
)

TERMINAL = (Phase.GAME_OVER, Phase.SUDDEN_DEATH, Phase.HALTED)
# v0.48: 期限のない（与えた番からはたらき、ベンチにもどる・場をはなれる・進化で消える）効果の種類。テクスチャー1・テクスチャー2・きょだいか
V048_LASTING_KINDS = (WeaknessChange.kind, ResistanceChange.kind, MaxHpSet.kind)
# v0.60: 「かげぶんしん」（与えた番からはたらき、期限では消えない。ダメージを受けた・ベンチにもどる・進化・場をはなれると消える）
# v0.84: 「きらめきタッチ」の効果（与えた番からはたらき、期限では消えない。バトル場をはなれると消える）
LASTING_KINDS = (*V048_LASTING_KINDS, TailsDamageGuard.kind, StatusImmunityWhileActive.kind)
# v0.76: 「このカード」に与えるダメージを 2 段階で減らす相手に与える効果（なきつく・かみつく は次の自分の番の始め、なきごえ は次の相手の番の終わりに消える）
REDUCED_DAMAGE_KINDS = (ReducedDamageToSource.kind, ReducedDamageToSourceNextTurn.kind)
# v0.92: 期間を明示した持続する効果の種類（はたらき始める番・最後の番（end_turn。null は期限なし）・発生源・消える契機をログに書く）と、受ける要素の種類
PERIOD_KINDS = {PeriodRetreatLock.kind: RETREAT_LOCK_ELEMENT, PeriodAttackLock.kind: ATTACK_LOCK_ELEMENT, ReceivedAttackDamageBonus.kind: "damage_taken",
                # v0.93: 「バトル場をはなれられない」効果・期間を明示した手順 4 のコイン（かぶりつく）
                PeriodLeaveLock.kind: LEAVE_LOCK_ELEMENT, PeriodAttackCoinCheck.kind: ATTACK_CHECK_ELEMENT,
                # v0.108: 使うワザのダメージを減らす効果（マイナスイオン・あまえる）
                DealtAttackDamageReduction.kind: DEALT_DAMAGE_ELEMENT}
# v0.108: 期間を明示した効果のうち、数（ログの amount）を持つ種類（登録の ``period_terms`` の 6 つめと照らす。エンジンの ``state.PERIOD_AMOUNT_TYPES`` を読まない）
PERIOD_AMOUNT_KINDS = (ReceivedAttackDamageBonus.kind, DealtAttackDamageReduction.kind)
# v0.93: 場のポケモンがバトル場からはなれるログ（きぜつを除く）と、その場のポケモンの番号の項目（retreat はいちばん上のカードの uid）
LEAVE_EVENTS = ("retreat", "switch", "forced_switch", "trainer_hand_to_active", "return_in_play_to_deck", "return_in_play_to_hand", "return_basic_to_hand",
                "discard_from_play", "secret_plan_discarded")
# v0.92: おたがいの場のすべての特殊能力を止める期限のある効果（まきちらせ!ベトベトガス・オールクリアのワザを使っているあいだ・やみのはどう）
FIELD_POWER_SUPPRESSION_KINDS = ("power_suppression", "attack_power_suppression", "attack_field_power_suppression")
NEUTRAL_SHIELD_KIND = "neutral_shield"  # v0.103: ［ニュートラルシールド］で無効にしたログの persistent_effect（エンジンの定義から読まず、ここで独立に持つ）
# v0.104: 独立に確かめる回復のワザの登録の型（v0.79 のだっぴの型も、同じ確かめを当てはめる）
V104_HEAL_TYPES = (E.HealSelfWithoutDamage, E.CoinsHealSelfTimes, E.HealAllSelfThenSelfSleep, E.HealBothActivesThenSleep, E.OptionalHealSelf, E.CoinChooseOwnPokemonHealAll)
# v0.105: 独立に確かめるワザの型（log_problems の ``v105_problems``）
V105_TYPES = (E.CoinHealAllThenEvolveSelfFromDeck, E.DefenderEnergyUnitsDamageAndFullDrain, E.CoinsPerDefenderEnergyBonusAndFullDrain, E.ThreeCoinDamageOrOpponentHeal)
# v0.106: 独立に確かめるワザの型（log_problems の ``v106_problems``）と、v0.106 で加えた場のポケモンの数の範囲と名前の組（v0.39 の型。この 2 組だけを照らす）
V106_TYPES = (E.DamagePlusOwnCountersThenSelfDamage, E.CoinsHeadsTableBonusDamage, E.CappedCoinsPerAttachedEnergyCardsDamage, E.DamagePlusOpponentPrizesTaken,
              E.CoinsBonusAndSelfDamagePerHeads, E.DamagePlusPokemonCount)
V106_COUNT_SCOPES = {("both_in_play", ("ビリリダマ",)), ("own_bench", ("ニドラン♂", "ニドラン♀", "ニドリーノ", "ニドリーナ", "ニドキング", "ニドクイン"))}
# v0.107: 独立に確かめるワザの型（log_problems の ``v107_problems``）。1 枚の失敗のコインでワザ全体が決まる型（v0.33 のからではさむの型を含む）、ダメージのあとのコインで相手か自分が
# こんらんになる型、1 枚のコインで (マヒ, どく) のどちらかになる組（v0.41 の型。この組だけを照らす）
V107_FAIL_TYPES = (E.FailOnTailsDamageThenPoison, E.DamageAndParalyzeOnHeadsElseFail, E.FailOnTailsSelfDestruct, E.FailOnTailsDamageThenSelfBarrier)
V107_TYPES = (*V107_FAIL_TYPES, E.DamageThenConfuseOpponentOrSelf, E.DamageThenStatusByCoin)
V107_STATUS_PAIR = (E.PARALYSIS, E.POISON)
# v0.108: 独立に確かめるワザの型（log_problems の ``v108_problems``）。使うワザのダメージを減らす効果・ダメージのある受けるダメージの増加・相手の特殊状態を参照する追加と、わるいうたの
# (ねむり, こんらん) の組（``StatusByCoinWithoutDamage`` のほかの組はこの確かめに含めない）
V108_TYPES = (E.DamageThenDealtDamageReduction, E.DealtDamageReductionWithoutDamage, E.DamageThenReceivedAttackDamageBonus, E.PlusIfDefenderPoisonedThenPoison,
              E.PlusIfDefenderStatusThenCure, E.StatusByCoinWithoutDamage)
V108_DARK_SONG_PAIR = (E.SLEEP, E.CONFUSION)
# v0.109: 受けるときのコインで防ぐ期限つきの効果の種類（エンジンの定義から読まず、ここで独立に持つ）と、印刷の文面ごとの (ダメージを受けない面, 投げる人, 範囲)。投げる人を書かない文面
# （ブリンク）は "unstated"（監査は、記録上の規約の持ち主が投げたことを確かめる）
V109_GUARD_KIND = "timed_damage_guard"
V109_GUARD_TEXT_TERMS = {
    "次の相手の番、このカードが相手のワザによるダメージを受けるとき、相手プレイヤーはコインを投げる。「うら」なら、このカードはそのダメージを受けない。(ダメージ以外の効果は受ける。)":
        ("tails", "opponent", "opponent_attack"),
    "次の相手の番、このカードが相手のワザによるダメージを受けるとき、このカードの持ち主はコインを投げる。「おもて」なら、このカードはそのダメージを受けない。（ダメージ以外の効果は受ける）。":
        ("heads", "owner", "opponent_attack"),
    "次の相手の番、このカードがワザによるダメージを受ける時、コインを投げて「おもて」なら、このカードはそのダメージを受けない。(ダメージ以外の効果は受ける)":
        ("heads", "unstated", "attack"),
}
# v0.110: 残りHPがなくなっても「きぜつ」しない効果（こらえる・こうてつか）。期間・範囲・残りHPは、効果を与えたワザの印刷の文面から読む（エンジンの登録を読まない）:
# 文面 → (与えた番から数えたはたらき始める番, 最後の番, 範囲（``opponent_attack``・``attack``）, 残りHP)
V110_SURVIVAL_KIND = "knockout_survival"
V110_SURVIVAL_TEXT_TERMS = {
    "コインを投げて「おもて」なら、次の相手の番、相手のワザによるダメージで、このカードの残りHPがなくなっても、このカードは「きぜつ」しない。その場合、このカードの残りHPは「10」になる。":
        (1, 1, "opponent_attack", 10),
    "コインを投げて「おもて」なら、次の自分の番が終わるまで、ワザによるダメージで、このカードの残りHPがなくなっても、このカードは「きぜつ」せず、このカードの残りHPは「10」になる。":
        (0, 2, "attack", 10),
}
V109_SET_AGAINST_TYPE = re.compile(r"このワザを受ける相手が「(.+)」ポケモンなら、このワザのダメージは(\d+)になる。")
# v0.111: 場のエネルギーカードの枚数で決まるワザ。数える色・1 枚あたりの数と、ワザを使うための条件は、処理したワザの印刷の文面から読む（エンジンの登録を読まない）
V111_FIELD_ENERGY_CARDS = re.compile(r"相手の場のポケモンについている「(.+)」エネルギーカードの数×(\d+)のダメージ。")
V111_EQUAL_ENERGY_CARDS_TEXT = "自分と相手に同じ数のエネルギーカードがついている時だけ、このワザは使える。"
# v0.112: 自分のエネルギーの数だけのコインで引くワザ・コインでマヒか自分のワザの制限のワザ。色・1 枚あたりの数・面は、処理したワザの印刷の文面から読む（エンジンの登録を読まない）
V112_COINS_DRAW = re.compile(r"自分についている「(.+)」エネルギーの数だけコインを投げ、「おもて」の数×(\d+)枚のカードを、自分の山札から引く。")
V112_PARALYZE_ELSE_LOCK_TEXT = "コインを投げて「おもて」なら、相手を「マヒ」状態にする。「うら」なら、次の自分の番、このカードはこのワザを使えない。"
# v0.113: 可変枚数のコインと、山札の検索・つける・場全体のトラッシュのワザ。数・色・名前・係数は、処理したワザの印刷の文面から読む（エンジンの登録を読まない）
V113_SQUAREDANCE_TEXT = ("おたがいの場にいるポケモンの数ぶんコインを投げ、「おもて」の数以下の枚数の「基本エネルギーカード」を自分の山札から選び出し、相手プレイヤーに見せてから、"
                         "手札に加える。その後、その山札をよく切る。")
V113_ATTRACT = re.compile(r"コインを(\d+)枚投げ、「おもて」の数ぶんの「(.+)」エネルギーカードを自分の山札から選び出し、自分の場の「\2」ポケモンそれぞれに、好きなようにつける。"
                          r"その後、その山札をよく切る。")
V113_COIN_BONUS_ELSE_PARALYZE = re.compile(r"コインを投げて「おもて」なら、(\d+)ダメージを追加する。「うら」なら、相手を「マヒ」状態にする。")
V113_CALL_OR_FAIL = re.compile(r"自分の山札から「(.+)」を1枚選び出し、ベンチに出す。その後、その山札をよく切る。\(自分のベンチに空きがないとき、このワザは失敗する。\)")
V113_BENCH_NAMED_COINS = re.compile(r"自分のベンチの「(.+)」の数ぶんコインを投げ、「おもて」の数×(\d+)のダメージを追加する。")
V113_DISCARD_THEN_ATTACH = re.compile(r"自分についている「(.+)」エネルギーカードを1枚トラッシュする。その後、自分のトラッシュに「(.+)」エネルギーカードがあれば、1枚を選び出し、"
                                      r"自分につける。\(トラッシュできないとき、このワザは失敗する。\)")
V113_OWN_TYPED_COINS_BONUS = re.compile(r"自分についている「(.+)」エネルギーの数ぶんコインを投げ、「おもて」の数×(\d+)のダメージを追加する。")
V113_FIELD_DISCARD_COINS = re.compile(r"自分の場の「(.+)」エネルギーカードを、好きなだけトラッシュする。その後、トラッシュした枚数ぶんコインを投げ、「おもて」の数×(\d+)のダメージ。")
V113_FIELD_COINS_HEADS_TAILS = re.compile(r"お互いの場にいるポケモン全員の数だけコインを投げ、相手に「おもて」の数×(\d+)のダメージ。その後、自分に「うら」の数×(\d+)のダメージ。")
# v0.115（docs/spread-damage-allocation-v0.115.md 8 章）: 監査が印刷の文面から読むワザ（エンジンの登録・型を読まない）
V115_SHOCK_WAVE = re.compile(r"コインを投げて「おもて」なら、相手の場のポケモン全員に、「弱点・抵抗力」に関係なく、それぞれ(\d+)ダメージ。その後、相手を相手の控えポケモンと入れ替える。"
                             r"入れ替わるポケモンは、相手が選ぶ。\(相手に控えがいないとき、入れ替えはおこらない。\)")
V115_SURPRISE = re.compile(r"コインを投げて「おもて」なら、もう1枚コインを投げる。2枚目のコインが「おもて」なら、相手の控えポケモン全員にも、「弱点・抵抗力」に関係なく、それぞれ(\d+)"
                           r"ダメージ。2枚目のコインが「うら」なら、相手の控えポケモン全員にも、「弱点・抵抗力」に関係なく、それぞれ(\d+)ダメージ。")
V115_SANDSTORM = re.compile(r"おたがいの場の「(.+)」ポケモン以外のポケモン全員に、「弱点・抵抗力」に関係なく、それぞれ(\d+)ダメージ。")
V115_MOW_DOWN = re.compile(r"おたがいの控えポケモン全員に対して、1枚ずつコインを投げ、「おもて」が出たポケモンに、「弱点・抵抗力」に関係なく、(\d+)ダメージ。\(コインを投げるのは、相手側から。\)")
V115_PSYCHO_SPLASH = re.compile(r"相手の場の「エネルギーカード」をつけているポケモン全員に、それぞれがつけている「エネルギーカード」の枚数×(\d+)のダメージを、「弱点・抵抗力」に関係なく与える。")
V115_EXPLOSIVE = re.compile(r"コインを投げて「おもて」なら、相手の場のポケモン全員に、「弱点・抵抗力」に関係なく、それぞれ(\d+)ダメージ。その後、自分の山札から「(.+)」を1枚選び出し、"
                            r"この(.+)の上にのせ、進化させる。山札を見た場合は、その山札をよく切る。")
V115_MOUNTAIN = re.compile(r"自分についている「(.+)」エネルギーカードの枚数ぶんコインを投げ、「おもて」の数×(\d+)のダメージ。その後、「おもて」の数ぶんのカードを、相手の山札の上から"
                           r"トラッシュする。")
V115_HURL = re.compile(r"相手に控えポケモンがいるとき、このワザのダメージは「(\d+)」になる。その場合、相手の控えポケモンを1匹選び、そのポケモンにも、「弱点・抵抗力」に関係なく、(\d+)ダメージ。")
V115_EARTH_MOVE = re.compile(r"相手の控えポケモンから最大(\d+)匹を選び、それぞれに\(「弱点・抵抗力」に関係なく\)(\d+)ダメージ。このワザを使ったポケモンは、次の自分の番にワザを使えない。")
V115_WATER_BOMB = re.compile(r"ワザに必要なエネルギーよりも多く「(.+)」エネルギーがついている時、多い「\1」エネルギー1つにつき(\d+)ダメージを、相手の控えポケモンに好きなようにわりふって与える。"
                             r"\(控えへのダメージ追加は(\d+)つぶんまで。また、控えへのダメージは「弱点・抵抗力」の影響を受けない\)")
V115_ROCK_SMASH = re.compile(r"コインを(\d+)枚投げ、「おもて」の数×(\d+)のダメージを、相手の控えポケモンに好きなようにわりふって与える。\(控えへのダメージは「弱点・抵抗[力カ]」の影響を受けない\)")
V115_ROCK_BLAST = re.compile(r"自分についている「(.+)」エネルギーカードを最大(\d+)枚トラッシュして、トラッシュした数ぶん、相手の場のポケモンを選ぶ。\(同じポケモンを2回以上選んでもよい\)。"
                             r"その後、選んだポケモンのそれぞれに、それが選ばれた回数×(\d+)のダメージを、「弱点・抵抗力」に関係なく与える。")
V115_ROCK_SLIDE = re.compile(r"相手のポケモンを1匹選び、そのポケモンにも、「弱点・抵抗力」に関係なく、(\d+)ダメージ。")
# v0.116（docs/energy-movement-attachment-devolution-v0.116.md）: 確かめるワザの印刷の文面（エンジンの登録を読まない）
V116_ATTACH_STATUS = re.compile(r"次の相手の番、このワザを受けた相手に「エネルギーカード」がついたとき、相手は「(どく|マヒ)」状態になる。"
                                r"|このワザを受けた相手は、次の相手の番、エネルギーカードがついた時、「(どく|マヒ)」状態になる。")
V116_DARK_TENTACLE = re.compile(r"次の相手の番、相手プレイヤーはこのワザを受けた相手を進化させることが出来ない。")
V116_BATON = re.compile(r"自分のベンチにいる「(.+)」ポケモンを1匹選ぶ。自分についている「エネルギーカード」をすべてはがし、選んだポケモンに付け替えてから、選んだポケモンを自分と入れ替える。")
V116_BELLY = re.compile(r"自分にダメージカウンターを(\d+)個のせる。その後、自分の山札から「基本エネルギーカード」を(\d+)枚選び出し、自分につけ、その山札をよく切る。")
V116_CYCLE = re.compile(r"コインを投げて「おもて」なら、相手についている「エネルギーカード」を1枚選んで、はがす。その後、相手の控えポケモンを1匹選び、はがした「エネルギーカード」を、"
                        r"そのポケモンにつけ替える。\(相手に控えがいないとき、このワザは失敗する。\)")
V116_CONTROL = re.compile(r"コインを投げて「うら」なら、このワザは失敗する。相手の場のエネルギーカード\(特殊エネルギー以外\)を1枚選んではがす。その後、相手の場のポケモンを1匹選び、"
                          r"はがしたエネルギーをそのポケモンにつける。")
V116_PRIMAL = re.compile(r"コインを投げて「おもて」なら、相手の場の「進化ポケモン」を1匹選ぶ。その後、そのポケモンにのっている「進化カード」を1枚はがし、そのポケモンを退化させる。"
                         r"はがした「進化カード」は、相手の山札にもどし、その山札をよく切る。")
V116_CALL_BACK = re.compile(r"相手のトラッシュから「ベイビィポケモン」または「たねポケモン」を1枚選び出す。その後、そのカードにダメージカウンターを(\d+)個のせ、相手のベンチに出す。"
                            r"\(相手のベンチに空きがないとき、このワザは失敗する。\)")
V116_SURROUND = re.compile(r"コインを投げて「おもて」なら、相手を「ねむり」状態にする。「うら」なら、次の相手の番、このワザを受けた相手は「にげる」ことができない。")
V116_REGENERATE = re.compile(r"自分にのっているダメージカウンターをすべてとりのぞく。その後、自分についている「進化カード」と「エネルギーカード」をすべてトラッシュして、「たねポケモン」にもどる。")
V116_RECYCLE = re.compile(r"自分のトラッシュから、「特殊エネルギーカード」を1枚選び出し、手札に加える。")
V116_TWISTER = re.compile(r"相手が「きぜつ」しなかったなら、コインを投げる。「おもて」なら、このワザを受けた相手についているすべてのエネルギーカードとトレーナーカードを、持ち主の手札にもどす。")
V116_TRANS = re.compile(r"自分についているエネルギーカードをすべてトラッシュしなければ、このワザは使えない。自分にのっているすべてのダメージカウンターを、相手にのせかえる。")
V116_CROSS = re.compile(r"コインを(\d+)枚投げ、「おもて」の数×(\d+)のダメージ。「おもて」が(\d+)枚以上なら、相手を「こんらん」状態にする。")

# v0.10: はたらいた「はんげき」より先にあってはならない、ワザのダメージ以外の効果・きぜつ・番の終わり（p.89）
COUNTER_BARRIERS = (
    "special_condition", "forced_switch", "forced_switch_skipped", "drain_heal", "drain_heal_skipped", "drain_heal_declined", "knock_out", "turn_end", "game_end",
    "halted", "recover_energy", "discard_energy", "remove_all_damage_counters", "persistent_effect_added", "persistent_effect_skipped",
    # v0.31: ダメージ以外の効果（エネルギーのトラッシュ・つける・回復・トレーナーの回収・山札・引く）と、ワザの失敗・効果を受けない状態
    "discard_attached_energy", "attack_heal", "recover_trainer", "attach_energy_from_discard", "attack_attach_energy", "discard_from_deck",
    "draw", "effect_prevented", "effect_skipped", "destiny_bond",
    # v0.133: 利用者の指定で足りないときにあるだけ処理した記録（ワザのダメージ以外の効果のあと）
    "user_rule_count_short",
    # v0.104: 取り除くかを選ぶ回復で取り除かなかった（プリンの「かいふく」）
    "attack_heal_declined",
    # v0.32: 山札からベンチに出す（なかまをよぶ・ふえる）
    "bench_from_deck", "bench_from_deck_none",
    # v0.34: ワザの効果で自分のポケモンを入れ替える（テレポート）
    "switch",
    # v0.41: ダメージカウンターをのせる・取り替える・山札からエネルギーをつける
    "place_damage_counters", "swap_damage_counters", "attach_energy_from_deck", "attach_energy_from_deck_none",
    # v0.46: 特殊状態にならない（めんえき）・手札からエネルギーをつける（せいちょう）
    "special_condition_prevented", "attach_energy_from_hand",
    # v0.51: トラッシュからベンチに出す（よみがえらせる）
    "bench_from_discard", "bench_from_discard_none",
    # v0.75: エナジーサポートで「とうめい」の控えにつけなかったカード
    "deck_energy_evaded",
    # v0.90: マーカー・カウンターをのせる・取りのぞく（ほねこんぼうの「それを1つとりのぞいて」はダメージのあと）
    "marker_added", "marker_removed", "marker_removal_declined",
    # v0.93: 「バトル場をはなれられない」効果で、入れ替え・もどす部分が起こらなかった
    "leave_prevented",
)
# v0.10: ダメージの要素のあとのワザのコインが、ダメージ以外の効果（特殊状態）を決めるワザ（「はんげき」はそのコインより先）。でんげきの
# コインは自分へのダメージ（ダメージの要素）を決めるので含めない
EFFECT_COIN_AFTER_DAMAGE = ("poison_on_heads", "paralyze_on_heads", "confuse_on_heads",
                            # v0.41: ダメージの要素のあとのコインが、ダメージ以外の効果（回復・特殊状態・「にげる」ことができない効果・引く）だけを決めるワザ
                            "damage_then_heal_self", "damage_then_status_by_coin", "damage_then_chosen_status_on_heads",
                            "damage_then_confuse_on_any_heads", "damage_then_sleep_on_heads", "damage_then_retreat_lock_on_heads",
                            "damage_then_draw_on_heads",
                            # v0.90: ほねこんぼう（ダメージのあと、ほねカウンターを取りのぞいてからマヒのコイン）
                            "damage_then_remove_own_marker_paralyze_on_heads",
                            # v0.93: ダメージのあとのコインが、期間を明示した禁止（はなれられない・ワザを使えない）だけを決める（からまるいと・からみつく・こおりつかせる。どくしばりは
                            # どくのあと）
                            "damage_then_period_lock", "damage_then_poison_then_leave_lock_on_heads")

# 形式ごとに加わった場のポケモンの項目（serialize.py の説明）
POKEMON_FIELDS_SINCE = {
    "pokemon_id": 2, "trainers": 4, "special_conditions": 5, "retreat_failed_turn": 6, "evolution_stack": 7, "played_turn": 7,
    "evolved_turn": 7, "persistent_effects": 8, "attacks_used_once": 11, "evolution_permission_turn": 11, "type_shift": 13, "disguise": 14,
    "devolved_turn": 15, "history": 20, "markers": 24,
    "basic_entry": 28,  # v0.120: 進化元を重ねずに出し、場ではたねポケモンとしてあつかう進化カードの事実（ないポケモンは書かない）
    "super_transform": 29,  # v0.124: ［すごいへんしん］で選んだ変身のもと（ないポケモンは書かない）
}
TOP_FIELDS_SINCE = {
    "format_version": 2, "effects": 2, "next_pokemon_id": 2, "next_decision_id": 2, "decision": 2, "trainer_in_use": 3,
    "energy_attached_by_powers_this_turn": 9, "power_uses_this_turn": 10, "energy_burn": 10, "trainer_locks": 12, "recalls": 14,
    "trainer_effects": 16, "stadium": 17, "stadium_uses_this_turn": 17, "trainer_stack": 18, "energy_roles": 19, "set_aside": 21, "face_up_prizes": 21, "face_down_cards": 22,
    "color_effects": 23,
    "turn_history": 26,  # v0.100: プレイヤーの番ごとの記録（使ったワザ・番でないプレイヤーの場にいたカード）
    "poison_mists": 27, "replacement_poisons": 27,  # v0.119: ［ポイズンミスト］の効果・「ガスばくはつ」のまだ与えていないどく
    "frozen_forms": 29,  # v0.124: 処理のあいだ固定した変身の状態
    "face_up_deck": 31,  # v0.126: おもてを上にして山札に置かれたカード（フラッシュ）
    "user_simplifications": 32,  # v0.127: 利用者が指定した簡略ルールで処理するワザの対象（登録表とカードの組から求める識別の情報）
    "ownership_changes": 33,  # v0.130: 対戦の中の所有者の変更の記録（とりかえっこプリーズの交換）
    "user_ownership_rules": 33,  # v0.130: 利用者が指定した所有者の簡略化を当てはめる登録の対象（登録表とカードの組から求める識別の情報）
    "segment": 34, "initial_prize_count": 34, "segments": 34,  # v0.134: 今の対戦の区間・準備で置くサイドの枚数・終わった区間の記録（サドン・デスの延長戦）
    "convention_set": 35, "engine_version": 35,  # v0.142: 規約集合の識別・エンジンの版
}
# v0.125: 形式 30 は、持続する効果 ``"damage_reduction"`` の項目 ``non_attack_unresolved``（「ふくらむ」の効果だけ）を加えた（場のポケモン・最上位の項目は変わらない）
# v0.126: 形式 31 は、最上位の ``face_up_deck``（フラッシュでおもてにした山札のカード）を加えた
# v0.127: 形式 32 は、``halt`` の ``interruption``（途中停止の記録。なければ null）と、最上位の ``user_simplifications`` を加えた
# v0.130: 形式 33 は、所有者の変わったカードの ``cards`` の ``origin`` と、最上位の ``ownership_changes`` を加えた
# v0.134: 形式 34 は、最上位の ``segment``・``initial_prize_count``・``segments``（サドン・デスの延長戦の区間）を加えた
# v0.142: 形式 35 は、最上位の ``convention_set``（規約集合の識別）・``engine_version`` を加えた
LATEST_FORMAT = 35
# v0.142（docs/ruleset-foundation-v0.142.md 7 章）: 形式 34 までに書いてよい規約集合（記録のない状態の意味と同じ集合）。監査が独立に持つ（エンジンの一覧を読まない）
OLD_FORMAT_CONVENTION_SETS = {("CS-KYUURA-CURRENT", 1), ("CS-KYUURA-LEGACY-UNRECORDED", 1)}
# v0.99: 形式 25 で、場のポケモンの履歴の受けた記録（``"kind": "received"``）に加わった項目（ダメージを受けた場所）
RECEIVED_FIELDS_SINCE = {"active_damage": 25}



# v0.67: うらのカードをおもてにする理由（``zones.reveal_face_down`` の ``cause``）
SECRET_PLAN_CAUSES = frozenset({"choice", "attack", "power", "evolve", "retreat", "damage", "effect", "trainer", "energy", "heal", "devolve",
                                "damage_counters", "switch", "energy_move", "poison", "sleep", "paralysis", "confusion"}) | frozenset(_ATTACK_ELEMENTS)

def _project(data_latest: dict, version: int) -> dict:
    """最新の形式（9）の書き出しから、形式 ``version`` にない項目を除いたもの。"""
    data = {k: v for k, v in data_latest.items() if TOP_FIELDS_SINCE.get(k, 1) <= version}
    if "format_version" in data:
        data["format_version"] = version

    def record(r):
        if r.get("kind") != "received":
            return r
        return {k: v for k, v in r.items() if RECEIVED_FIELDS_SINCE.get(k, 1) <= version}  # v0.99: 受けた場所は形式 25 から

    def pokemon(p):
        if p is None:
            return None
        projected = {k: v for k, v in p.items() if POKEMON_FIELDS_SINCE.get(k, 1) <= version}
        if "history" in projected:
            projected["history"] = [record(r) for r in projected["history"]]
        return projected

    data["players"] = [
        {**player, "active": pokemon(player["active"]), "bench": [pokemon(b) for b in player["bench"]]} for player in data_latest["players"]
    ]
    if version < 18 and isinstance(data.get("trainer_in_use"), dict):
        data["trainer_in_use"] = {k: v for k, v in data["trainer_in_use"].items() if k != "via"}  # v0.58: 外側のトレーナーのカードは形式 18 から
    if version < 17 and isinstance(data.get("trainer_in_use"), dict):
        data["trainer_in_use"] = {k: v for k, v in data["trainer_in_use"].items() if k != "user"}  # v0.57: 借りて使っているプレイヤーは形式 17 から
    if version < 32 and isinstance(data.get("halt"), dict):
        data["halt"] = {k: v for k, v in data["halt"].items() if k != "interruption"}  # v0.127: 途中停止の記録は形式 32 から
    if version < 33 and "cards" in data:
        data["cards"] = {uid: {k: v for k, v in card.items() if k != "origin"} for uid, card in data["cards"].items()}  # v0.130: 出所は形式 33 から
    if version < 16 and "trainer_locks" in data:
        data["trainer_locks"] = [{k: v for k, v in lock.items() if k != "origin"} for lock in data["trainer_locks"]]  # v0.56: 禁止の出どころは形式 16 から
    return data


# v0.134（docs/sudden-death-v0.134.md 9 章）: サドン・デスの延長戦の準備で置くサイドの枚数（p.324「サイドカードは、1枚だけしかセットしません」）。監査が独立に持つ
# （エンジンのルールの組・状態の値から読まない）。最初の区間はルールの枚数
SUDDEN_DEATH_PRIZES = 1
# 延長戦の区間の始まりのログに書いてよい項目（新しい山札の並び・手札・サイド・前の区間のカードの場所を書かない）
SEGMENT_START_FIELDS = frozenset({"kind", "turn", "segment", "prize_count"})


def _audit_prize_count(state, index: int | None = None) -> int:
    """v0.134: 区間 ``index``（省くと今の区間）の準備で置くサイドの枚数（監査の値）。区間の番号は ``segment_problems`` がログの並びで確かめる。"""
    index = len(getattr(state, "segments", ())) if index is None else index
    return state.rules.prize_count if index == 0 else SUDDEN_DEATH_PRIZES


def _segment_log_problems(state, log: list[dict], index: int, initial: dict[int, int], where: str) -> list[str]:
    """v0.134: 1 つの区間のログの、区間の始まり・準備・サイドの枚数の確かめ（今の区間・終わった区間の共通）。"""
    problems: list[str] = []
    expected = _audit_prize_count(state, index)
    start = dict(log[0]) if log else {}
    if index == 0:
        if start.get("kind") != "game_created":
            problems.append(f"{where}（最初の区間）のログが game_created から始まっていない")
    elif start != {"kind": "sudden_death_started", "turn": 0, "segment": index, "prize_count": expected} or set(start) != SEGMENT_START_FIELDS:
        problems.append(f"{where} の始まり {start} が、区間の番号 {index}・サイド {expected} 枚だけの sudden_death_started ではない")
    if any(e["kind"] in ("game_created", "sudden_death_started") for e in log[1:]):
        problems.append(f"{where} のログの途中に、区間の始まりのイベントがある")
    # 準備の始まり: 2 人の山札を切り、手札を 7 枚ずつ引く（p.308）。引いたカードは、そのプレイヤーが最初のデッキに入れたカード（区間の始まりに出所へもどしたことの確かめ）
    head = log[1:5]
    if [(e["kind"], e.get("player")) for e in head] != [("shuffle", 0), ("shuffle", 1), ("draw", 0), ("draw", 1)]:
        problems.append(f"{where} の準備の始まりが、2 人の山札を切って手札を引く並びではない {[(e['kind'], e.get('player')) for e in head]}")
    else:
        for e in head[2:]:
            cards = list(e.get("cards", ()))
            if len(cards) != state.rules.opening_hand_size or any(initial.get(uid) != e["player"] for uid in cards):
                problems.append(f"{where} の最初の手札 {cards} が、プレイヤー {e['player']} の最初のデッキの {state.rules.opening_hand_size} 枚ではない")
    for e in log:
        if e["kind"] == "set_prizes" and e.get("count") != expected:
            problems.append(f"{where} でプレイヤー {e.get('player')} が置いたサイドが {e.get('count')} 枚（{expected} 枚のはず）")
    return problems


def _replayed_exchanges(state, log: list[dict], initial: dict[int, int]) -> list[tuple]:
    """v0.134: 区間のログの交換（cards_exchanged）を、最初のデッキの持ち主から組み立て直した所有者の変更（v130_problems と同じ形）。"""
    owner = dict(initial)
    changes = []
    for e in log:
        if e["kind"] != "cards_exchanged":
            continue
        for card, previous, new, origin in e["ownership"]:
            changes.append((card, state.cards[card].card_id, previous, new, origin, e["turn"], e["trainer_card"], e["exchange"]))
            owner[card] = new
    return changes


def segment_problems(state) -> list[str]:
    """v0.134（docs/sudden-death-v0.134.md 9 章）: サドン・デスの延長戦の区間を、ログの並びから確かめる（エンジンの区間の番号・サイドの枚数・出所の値を信じない）。

    - 区間の記録（``segments``）の i 番目のログは、i が 0 なら ``game_created``、ほかは区間の番号 i・サイド 1 枚だけの ``sudden_death_started`` から始まり、準備（切る・7 枚）の並び・
      置いたサイドの枚数（最初の区間は 6 枚、延長戦は 1 枚。監査の値）・サドン・デスの終わり（``game_end`` が 1 つ・勝者なし）を持つ。記録の結果・先攻・番が、ログのそれと同じ
    - 区間ごとの所有者の変更が、その区間のログの交換を最初のデッキの持ち主（デッキリストの並びの uid の付け方。エンジンの出所を読まない）から組み立て直したものと同じ（区間の始まりに
      出所へもどしたので、どの区間も最初のデッキの持ち主から始まる）
    - 今の区間のログも、同じ始まり・準備・サイドの枚数を持つ。最初の手札は、そのプレイヤーの最初のデッキのカード
    区間のない対戦（最初の区間の中）は、最初の区間の始まりだけを確かめる（盤面を直接作った状態は確かめない）。
    """
    segments = tuple(getattr(state, "segments", ()))
    log = [dict(e) for e in state.log]
    if not segments and not (log and log[0]["kind"] == "game_created"):
        return []
    try:
        initial = initial_owners(state)
    except ValueError as error:
        return [str(error)]
    problems: list[str] = []
    for index, record in enumerate(segments):
        where = f"区間 {index}"
        events = [dict(e) for e in record.log]
        # 盤面を直接作った状態（テスト専用）から始めた最初の区間は、準備・番の始まりのログがないので、その確かめをしない（終わり・交換は確かめる。延長戦の区間からはすべて確かめる）
        constructed = index == 0 and not (events and events[0]["kind"] == "game_created")
        if constructed:
            if any(e["kind"] in ("game_created", "sudden_death_started") for e in events):
                problems.append(f"{where} のログの途中に、区間の始まりのイベントがある")
        else:
            problems.extend(_segment_log_problems(state, events, index, initial, where))
        ends = [e for e in events if e["kind"] == "game_end"]
        if len(ends) != 1 or ends[0].get("outcome") != "sudden_death" or ends[0].get("winner") is not None:
            problems.append(f"{where} のログの終わりが、サドン・デスの game_end 1 つではない（{len(ends)} 個）")
        elif (record.result.outcome, record.result.winner, tuple(map(tuple, ends[0]["conditions"]))) != ("sudden_death", None, tuple(map(tuple, record.result.conditions))):
            problems.append(f"{where} の記録の結果 {record.result} が、ログの game_end と違う")
        janken = next((e for e in events if e["kind"] == "janken"), None)
        starts = [e for e in events if e["kind"] == "turn_start"]
        if not constructed and ((None if janken is None else janken["first_player"]) != record.first_player
                                or (starts[-1]["turn"] if starts else 0) != record.turn_number):
            problems.append(f"{where} の記録の先攻・番 {(record.first_player, record.turn_number)} が、ログのジャンケン・最後の番の始まりと違う")
        if any(e["turn"] != i + 1 or (janken is not None and e["player"] != (janken["first_player"] + i) % 2) for i, e in enumerate(starts)):
            problems.append(f"{where} の番の始まりが、1 番から 1 つずつ交互になっていない")
        recorded = [(c.card, c.card_id, c.previous, c.owner, c.origin, c.turn, c.trainer_card, c.exchange) for c in record.ownership_changes]
        if recorded != _replayed_exchanges(state, events, initial):
            problems.append(f"{where} の記録の所有者の変更が、その区間のログの交換を最初のデッキの持ち主から組み立て直したものと違う")
    problems.extend(_segment_log_problems(state, log, len(segments), initial, f"今の区間 {len(segments)}"))
    return problems


def initial_owners(state) -> dict[int, int]:
    """v0.130: 対戦開始時のカードの持ち主（uid → プレイヤー）。``new_game`` で作った対戦は、デッキリストの並びで uid を付ける（プレイヤー 0 のデッキ、続けてプレイヤー 1 の
    デッキ）ので、エンジンの所有者・出所の値を読まずに求める（カードの id がデッキリストと違えば ``ValueError``）。デッキリストのない盤面（テスト専用）は、カードの表の出所
    （``deck_owner``）を使う。"""
    if not any(state.decklists):
        return {uid: card.deck_owner for uid, card in state.cards.items()}
    sizes = len(state.decklists[0]), len(state.decklists[1])
    owners = {}
    for uid, card in state.cards.items():
        player, index = (0, uid) if uid < sizes[0] else (1, uid - sizes[0])
        if index >= sizes[player] or state.decklists[player][index] != card.card_id:
            raise ValueError(f"カード {uid} が、デッキリストの並びの uid の付け方と合わない")
        owners[uid] = player
    return owners


def required_format(state) -> tuple[int, bool]:
    """状態を表すのに要る最小の形式と、形式 1 で表せない決定があるか。"""
    in_play = [pokemon for p in state.players for pokemon in p.in_play()]
    needed = 1
    if state.trainer_in_use is not None:
        needed = max(needed, 3)
    if any(pokemon.trainers for pokemon in in_play):
        needed = max(needed, 4)
    if any(pokemon.conditions.names() for pokemon in in_play):
        needed = max(needed, 5)
    if any(pokemon.retreat_failed_turn is not None for pokemon in in_play):
        needed = max(needed, 6)
    if any(pokemon.evolution_stack for pokemon in in_play):
        needed = max(needed, 7)
    if any(pokemon.persistent_effects for pokemon in in_play):
        needed = max(needed, 8)
    if state.energy_attached_by_powers_this_turn:
        needed = max(needed, 9)
    if state.power_uses_this_turn or state.energy_burn:
        needed = max(needed, 10)  # v0.31
    if any(pokemon.attacks_used_once or pokemon.evolution_permission_turn is not None for pokemon in in_play):
        needed = max(needed, 11)  # v0.44
    if state.trainer_locks:
        needed = max(needed, 12)  # v0.47
    if any(pokemon.type_shift is not None for pokemon in in_play):
        needed = max(needed, 13)  # v0.48: ［へんしょく］の記録
    if (state.recalls or any(len(use) != 2 for use in state.power_uses_this_turn) or any(pokemon.disguise is not None for pokemon in in_play)
            or any(getattr(e, "attack_card", None) is not None or getattr(e, "target_attack_card", None) is not None
                   for pokemon in in_play for e in pokemon.persistent_effects)):
        needed = max(needed, 14)  # v0.49: 「ばける」でのせたカード・「思い出させる」の記録・ワザを印刷したカードを持つ効果・のせたカードの特殊能力の使用の記録
    disguise_uses = set()
    for event in reversed(state.log):
        if event["kind"] == "turn_start":
            break
        if event["kind"] == "pokemon_power" and event.get("card") is not None:
            disguise_uses.add((event.get("pokemon_id"), event.get("power_index"), event.get("card")))
    if (any(pokemon.devolved_turn is not None for pokemon in in_play)
            or any(len(use) == 3 and use not in disguise_uses for use in state.power_uses_this_turn)):
        needed = max(needed, 15)  # v0.50: 退化した番・進化や退化でいちばん上でなくなったカードの特殊能力の使用の記録
    if state.trainer_effects or any(lock.origin != "attack" for lock in state.trainer_locks):
        needed = max(needed, 16)  # v0.56: 期限のあるトレーナーの効果・トレーナーの効果によるトレーナーの使用の禁止
    if (state.stadium is not None or state.stadium_uses_this_turn
            or (state.trainer_in_use is not None and state.trainer_in_use.user is not None)):
        needed = max(needed, 17)  # v0.57: 場のスタジアム・スタジアムの効果を使った記録・錯乱ジムで借りて使っているトレーナー
    if state.trainer_stack or (state.trainer_in_use is not None and state.trainer_in_use.via is not None):
        needed = max(needed, 18)  # v0.58: 外側のトレーナーの効果で相手のトラッシュから使っているトレーナー（サイキックコントロール）
    if state.energy_roles:
        needed = max(needed, 19)  # v0.59: エネルギーとしてついているカード（マルマインの［エネエネ］）
    if any(pokemon.history for pokemon in in_play):
        needed = max(needed, 20)  # v0.62: 場のポケモンのワザの履歴
    if state.set_aside or state.face_up_prizes:
        needed = max(needed, 21)  # v0.63: 一時的に置いておくカード・おもてのサイド
    if state.face_down_cards:
        needed = max(needed, 22)  # v0.67: うらにしてベンチに出したカード（マチスの秘策）
    if state.color_effects:
        needed = max(needed, 23)  # v0.88: 特殊能力で色を変える効果（［せんすい］・［エナジーコンバーター］）
    if any(pokemon.markers for pokemon in in_play):
        needed = max(needed, 24)  # v0.90: 場のポケモンのマーカー・カウンター（ダメージカウンター以外）
    if any(type(record).__name__ == "AttackReceived" and record.damage > 0 and record.active_damage is not None
           for pokemon in in_play for record in pokemon.history):
        needed = max(needed, 25)  # v0.99: 受けた場所の分かる 0 より大きいダメージの受けた記録（形式 24 までは合計だけ）
    if state.turn_history:
        needed = max(needed, 26)  # v0.100: プレイヤーの番ごとの記録（「スケッチ」の対戦だけ）
    if (state.poison_mists or state.replacement_poisons
            or any(pokemon.conditions.poison is not None and pokemon.conditions.poison.multiplier != 1 for pokemon in in_play)):
        needed = max(needed, 27)  # v0.119: カウンターの数を倍にするどく・［ポイズンミスト］の効果・「ガスばくはつ」のまだ与えていないどく
    if any(pokemon.basic_entry is not None for pokemon in in_play):
        needed = max(needed, 28)  # v0.120: たねポケモンとしてあつかう進化カードの事実
    if state.frozen_forms or any(pokemon.super_transform is not None for pokemon in in_play):
        needed = max(needed, 29)  # v0.124: ［すごいへんしん］で選んだ変身のもと・処理のあいだ固定した変身の状態
    if any(type(effect).__name__ == "DamageReduction" and effect.non_attack_unresolved for pokemon in in_play for effect in pokemon.persistent_effects):
        needed = max(needed, 30)  # v0.125: ワザ以外のダメージに当てはめるかが決まらない「ふくらむ」の効果（IF1）
    if state.face_up_deck:
        needed = max(needed, 31)  # v0.126: おもてを上にして山札に置かれたカード（フラッシュ）
    if state.halt is not None and state.halt.interruption is not None:
        needed = max(needed, 32)  # v0.127: 途中停止の状態（在途のカードを残した終端）
    if state.ownership_changes:
        needed = max(needed, 33)  # v0.130: 対戦の中の所有者の変更（とりかえっこプリーズの交換）
    if state.segments:
        needed = max(needed, 34)  # v0.134: サドン・デスの延長戦の区間（終わった区間の記録・延長戦のサイドの枚数）
    conventions = getattr(state, "conventions", None)
    if hasattr(conventions, "set_id") and (conventions.set_id, conventions.version) not in OLD_FORMAT_CONVENTION_SETS:
        needed = max(needed, 35)  # v0.142: 今の挙動・旧状態用のほかの規約集合（落とすと意味が変わる）
    d = state.decision
    not_v0_1 = d is not None and (
        d.context_value("then") is not None or d.resume in ("attack", "knock_out", "post_knockout", "power")  # v0.42: 特殊能力の途中の決定
        or d.context_value("post_knockout") is not None
    )
    return needed, not_v0_1


def serialization_problems(state) -> list[str]:
    problems = []
    needed, not_v0_1 = required_format(state)
    if max(FORMAT_VERSIONS) != LATEST_FORMAT:
        problems.append(f"形式の一覧 {FORMAT_VERSIONS} の最後が、監査の知っている形式 {LATEST_FORMAT} ではない（監査を更新する）")
    data_latest = state_to_dict(state, format_version=LATEST_FORMAT)
    for version in FORMAT_VERSIONS:
        expected = version >= needed and not (version == 1 and not_v0_1)
        try:
            data = state_to_dict(state, format_version=version)
        except ValueError:
            if expected:
                problems.append(f"形式 {version} で書き出せるはずの状態が ValueError")
            continue
        if not expected:
            problems.append(f"形式 {version} で表せない状態（要る形式 {needed}）を書き出した（黙って落とした）")
        elif data != _project(data_latest, version):
            problems.append(f"形式 {version} の書き出しが、形式 {LATEST_FORMAT} から後の項目を除いたものと違う")
    try:
        state_to_dict(state, format_version=LATEST_FORMAT + 1)
        problems.append(f"形式 {LATEST_FORMAT + 1} を書き出せた（監査の知っている形式は {LATEST_FORMAT} まで）")
    except ValueError:
        pass
    return problems


def _without_stadium_steps(events):
    """v0.57: 1 回ぶんのトレーナーの並び（play_trainer から discard_trainer まで）から、スタジアムの処理（錯乱ジムのコイン・chaos_check・chaos_answered・
    chaos_not_borrowable・リムーブ禁止ジムの追加の条件の discard_from_hand）を除く。錯乱ジムで相手が借りて使ったら、play_trainer の写しのプレイヤーを借りた
    プレイヤーにする。使わなかったカード（借りなかった・借りられなかった）は (None, None)。スタジアムの処理がなければ (0, None) で、呼ぶ側は今までどおり確かめる。"""
    # v0.132: ［ちえくらべ］の答え・コイン・判定（使わない・「うら」のときの、カードの効果の前の段階）も除く。「おもて」で使えなかったカードはトラッシュしない（ここには来ない）
    reaction = [e for e in events if e["kind"] in ("trainer_reaction_answered", "trainer_reaction_check")]
    if reaction:
        keys = {e["power"] for e in reaction}
        events = [e for e in events if e["kind"] not in ("trainer_reaction_answered", "trainer_reaction_check")
                  and not (e["kind"] == "coin_flip" and e.get("source") == "power" and e.get("effect") in keys)]
    chaos = [e for e in events if e["kind"] in ("chaos_check", "chaos_answered", "chaos_not_borrowable")]
    cost = [e for e in events if e["kind"] == "discard_from_hand" and "stadium_card" in e]
    if not chaos and not cost:
        return (None, events) if reaction else (0, None)
    if any(e["kind"] == "chaos_not_borrowable" for e in chaos) or any(e["kind"] == "chaos_answered" and not e["accepted"] for e in chaos):
        return None, None
    borrower = next((e["player"] for e in chaos if e["kind"] == "chaos_answered"), None)
    stadium_coin = {e.get("stadium_card") for e in chaos if e["kind"] == "chaos_check"}
    kept = []
    for e in events:
        if e["kind"] in ("chaos_check", "chaos_answered") or (e["kind"] == "discard_from_hand" and "stadium_card" in e) \
                or (e["kind"] == "coin_flip" and e.get("source") == "stadium" and e.get("card") in stadium_coin):
            continue
        if e["kind"] == "play_trainer" and borrower is not None:
            e = {**e, "player": borrower}
        kept.append(e)
    return None, kept


def _follows_presentation(log: list[dict], e: dict, card: int) -> bool:
    """v0.132: ログのイベント ``e`` が、カード ``card`` を手札から出して見せた ``play_trainer`` のすぐあとか（あいだにあってよいのは、そのカードへの［ちえくらべ］の答え・コイン・判定だけ。
    使わない・「うら」の続き）。"""
    here = next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)
    i = here - 1
    while i >= 0 and ((log[i]["kind"] in ("trainer_reaction_answered", "trainer_reaction_check") and log[i].get("card") == card)
                      or (log[i]["kind"] == "coin_flip" and log[i].get("source") == "power" and i > 0 and log[i - 1]["kind"] == "trainer_reaction_answered"
                          and log[i - 1].get("card") == card)):
        i -= 1
    return i >= 0 and log[i]["kind"] == "play_trainer" and log[i]["card"] == card


def _trainer_effect_of(state, card):
    """v0.53: 使っている最中のトレーナー（カードの uid）の実装（なければ None）。"""
    entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
    return None if entry is None else entry.effect


def search_retrieval_problems(state, events: list[dict]) -> list[str]:
    """v0.53: 山札・トラッシュからカードを選ぶトレーナー（``SearchDeckTrainer``・``TakeFromDiscardTrainer``・``ReturnHandToDeckThenDraw``）1 回ぶんのイベント
    （``play_trainer`` から ``discard_trainer`` まで）の並びが、登録の実装（使うための条件 → コイン → 選んだカード → 切る・引く）と合うか。カードの種類・枚数・
    見せるか（``reveal_from_deck``・``search_deck``）・出どころ（``trainer_card``）を確かめる。ゾーンの組み立て直しは ``log_problems`` の本体が行う。"""
    play = events[0]
    card, player = play["card"], play["player"]
    effect = _trainer_effect_of(state, card)
    if not isinstance(effect, (SearchDeckTrainer, TakeFromDiscardTrainer, ReturnHandToDeckThenDraw)):
        return []
    body = list(events[1:-1])
    label = f"{play['turn']} 番の {state.cards[card].card_id}（カード {card}）"
    problems: list[str] = []

    def mine(e: dict) -> bool:
        return e.get("player") == player and e.get("trainer_card", card) == card

    def take(kind: str) -> dict | None:
        if body and body[0]["kind"] == kind and mine(body[0]):
            return body.pop(0)
        problems.append(f"{label} のイベントの並びに {kind} がない（{[e['kind'] for e in body[:3]]}）")
        body.clear()
        return None

    if isinstance(effect, ReturnHandToDeckThenDraw):
        returned = take("hand_to_deck")
        if returned is not None and (len(returned["cards"]) != effect.count or returned.get("trainer_card") != card):
            problems.append(f"{label} で山札にもどしたカード {returned['cards']} が {effect.count} 枚ではない")
        take("shuffle")
        drawn = take("draw")
        if drawn is not None and len(drawn["cards"]) != effect.draw:
            problems.append(f"{label} で引いたカード {drawn['cards']} が {effect.draw} 枚ではない（もどしたあとの山札は足りる）")
    else:
        if getattr(effect, "reveal_hand", False):
            shown = take("reveal_hand")  # v0.55: 礼儀作法（山札をさがす前に手札を見せる。見せた手札にたねポケモンはない）
            if shown is not None and any(state.printed_def(uid).is_basic_pokemon for uid in shown["cards"]):
                problems.append(f"{label} で見せた手札 {shown['cards']} にたねポケモンがある（使うための条件を満たしていない）")
        if effect.discard_cost:
            paid = take("discard_from_hand")
            if paid is not None and len(paid["cards"]) != effect.discard_cost:
                problems.append(f"{label} の使うための条件でトラッシュしたカード {paid['cards']} が {effect.discard_cost} 枚ではない")
        if isinstance(effect, SearchDeckTrainer) and effect.return_cost:
            paid = take("hand_to_deck")
            if paid is not None and len(paid["cards"]) != effect.return_cost:
                problems.append(f"{label} の使うための条件で山札にもどしたカード {paid['cards']} が {effect.return_cost} 枚ではない")
        if effect.coin:
            coin = take("coin_flip")
            if coin is not None and (coin["source"] != "trainer" or coin["card"] != card or coin["count"] != 1):
                problems.append(f"{label} のコインが、このトレーナーのコイン（source trainer）ではない")
            if coin is not None and coin["result"] == "tails":
                if isinstance(effect, SearchDeckTrainer) and effect.tails_self_lock:
                    # v0.56: ロケット団の実験（「うら」なら、次の自分の番が終わるまで、自分はトレーナーカードを使えない。期限は使った番 + 2）
                    lock = take("trainer_lock_added")
                    if lock is None or lock.get("origin") != "trainer" or lock["player"] != player or lock.get("trainer_card") != card \
                            or lock["expires_turn"] != play["turn"] + 2:
                        problems.append(f"{label} のコインが「うら」なのに、自分のトレーナーの使用の禁止（使った番 + 2 まで）がない・違う")
                if body:
                    problems.append(f"{label} のコインが「うら」なのに、そのあとに {[e['kind'] for e in body]} がある（何もしない）")
                return problems
        zone = "deck" if isinstance(effect, SearchDeckTrainer) else "discard"
        if body and body[0]["kind"] == "trainer_take_none":
            none = body.pop(0)
            if none["zone"] != zone or not effect.optional:
                problems.append(f"{label} で選ばずに終わった（{none['zone']}）が、選ばなくてよいトレーナーの{zone}ではない")
            chosen = []
        elif isinstance(effect, SearchDeckTrainer):
            moved = "reveal_from_deck" if effect.reveal else "search_deck"
            chosen = []
            while body and body[0]["kind"] in ("reveal_from_deck", "search_deck") and body[0]["player"] == player:
                e = body.pop(0)
                if e["kind"] != moved:
                    problems.append(f"{label} で山札から手札に加えたログが {e['kind']}（{moved} のはず。見せる指示{'がある' if effect.reveal else 'がない'}）")
                chosen.append(e["card"])
        elif effect.destination == TO_HAND:
            chosen = []
            while body and body[0]["kind"] == "retrieve_trainer" and mine(body[0]):
                chosen.append(body.pop(0)["card"])
        elif effect.destination == TO_DECK_TOP:
            put = take("put_discard_on_deck_top")
            chosen = [] if put is None else [put["card"]]
            if put is not None and put["chooser"] != player:
                problems.append(f"{label} で山札の上にのせたカードを選んだのが {put['chooser']}")
        else:
            back = take("discard_to_deck")
            chosen = [] if back is None else list(back["cards"])
        if not 0 <= len(chosen) <= effect.count or (not effect.optional and not getattr(effect, "zero_undetermined", False) and len(chosen) != effect.count) \
                or (getattr(effect, "zero_undetermined", False) and not chosen):
            problems.append(f"{label} で選んだカード {chosen} の枚数が、登録（最大 {effect.count} 枚・選ばなくてよい {effect.optional}）と合わない")
        for uid in chosen:
            if not effect.target.matches(state.printed_def(uid)) or state.cards[uid].owner != player:
                problems.append(f"{label} で選んだカード {uid} が、プレイヤー {player} の登録の種類のカードではない")
        if zone == "deck" or effect.destination == TO_DECK:
            take("shuffle")
    if body:
        problems.append(f"{label} の最後に、処理にないイベント {[e['kind'] for e in body]} がある")
    return problems


def hand_deck_problems(state, events: list[dict]) -> list[str]:
    """v0.54: 手札の入れ替え・ドロー・情報の確認のトレーナー（``ReturnHandsToDeckTrainer``・``DrawIfOnlyNamedInHand``・``EachPlayerMayDraw``・
    ``DiscardFromHandThenDrawTrainer``・``ArrangeOwnDeckTopTrainer``）1 回ぶんのイベント（``play_trainer`` から ``discard_trainer`` まで）の並びが、登録の実装
    （使うための条件 → 見せる・見る → もどす → 切る → コイン → 引く。プレイヤーの順は使ったプレイヤー → 相手）と合うか。引いた枚数（山札が足りなければ引けるだけ）・
    もどしたカードの種類・見せるか・出どころ（``trainer_card``）を確かめる。ゾーンの組み立て直しは ``log_problems`` の本体が行う。"""
    play = events[0]
    card, user = play["card"], play["player"]
    effect = _trainer_effect_of(state, card)
    if not isinstance(effect, (ReturnHandsToDeckTrainer, DrawIfOnlyNamedInHand, EachPlayerMayDraw, DiscardFromHandThenDrawTrainer, ArrangeOwnDeckTopTrainer)):
        return []
    body = list(events[1:-1])
    label = f"{play['turn']} 番の {state.cards[card].card_id}（カード {card}）"
    problems: list[str] = []
    order = {"self": (user,), "opponent": (1 - user,), "both": (user, 1 - user)}

    def take(kind: str, player: int) -> dict | None:
        if body and body[0]["kind"] == kind and body[0].get("player") == player and body[0].get("trainer_card", card) == card:
            return body.pop(0)
        problems.append(f"{label} のイベントの並びに プレイヤー {player} の {kind} がない（{[e['kind'] for e in body[:3]]}）")
        body.clear()
        return None

    def drew(player: int, count: int) -> None:
        e = take("draw", player)
        if e is not None and len(e["cards"]) > count:
            problems.append(f"{label} でプレイヤー {player} が引いたカード {e['cards']} が {count} 枚より多い")

    if isinstance(effect, ReturnHandsToDeckTrainer):
        players = order[effect.who]
        if effect.discard_cost:
            paid = take("discard_from_hand", user)
            if paid is not None and len(paid["cards"]) != effect.discard_cost:
                problems.append(f"{label} の使うための条件でトラッシュしたカード {paid['cards']} が {effect.discard_cost} 枚ではない")
        shown = {}
        if effect.reveal:
            for player in players:
                e = take("reveal_hand", player)
                shown[player] = () if e is None else tuple(e["cards"])
        returned = {player: 0 for player in players}
        moved = "revealed_hand_to_deck" if effect.reveal else "hand_to_deck"
        while body and body[0]["kind"] == moved:
            e = body.pop(0)
            if e["player"] not in returned or e.get("trainer_card") != card or returned[e["player"]]:
                problems.append(f"{label} で手札を山札にもどしたプレイヤー {e['player']} が、処理のプレイヤー {players} の順ではない")
                continue
            returned[e["player"]] = len(e["cards"])
            if effect.returns == "trainers" and (tuple(uid for uid in shown.get(e["player"], ()) if state.printed_def(uid).category == "trainer") != tuple(e["cards"])):
                problems.append(f"{label} でもどしたカード {e['cards']} が、見せた手札のトレーナーカードのすべてではない")
        for player in players:
            take("shuffle", player)
        if effect.returns == "all":
            count = None
            if effect.coin_draws is not None:
                coin = take("coin_flip", user)
                if coin is not None:
                    if coin["source"] != "trainer" or coin["card"] != card or coin["count"] != 1:
                        problems.append(f"{label} のコインが、このトレーナーのコイン（source trainer）ではない")
                    count = effect.coin_draws[0] if coin["result"] == "heads" else effect.coin_draws[1]
            for player in players:
                drew(player, effect.draw if effect.draw is not None else returned[player] if effect.draw_returned else (count or 0))
    elif isinstance(effect, DrawIfOnlyNamedInHand):
        drew(user, effect.count)
    elif isinstance(effect, EachPlayerMayDraw):
        for player in (user, 1 - user):
            if body and body[0]["kind"] == "trainer_draw_declined" and body[0]["player"] == player:
                body.pop(0)
            else:
                drew(player, effect.max_count)
    elif isinstance(effect, DiscardFromHandThenDrawTrainer):
        if effect.look_opponent_hand:
            seen = take("look_at_hand", user)
            if seen is not None and seen["owner"] != 1 - user:
                problems.append(f"{label} で見た手札の持ち主 {seen['owner']} が相手ではない")
        if body and body[0]["kind"] == "trainer_discard_declined":
            if not effect.optional and body[0]["reason"] == "declined":
                problems.append(f"{label} で 0 枚のトラッシュを受け付けた（HC5 で止めるはず）")
            body.pop(0)
        else:
            paid = take("discard_from_hand", user)
            if paid is not None:
                heads = True
                if effect.coin:
                    coin = take("coin_flip", user)
                    heads = coin is not None and coin["result"] == "heads" and coin["source"] == "trainer" and coin["card"] == card
                if heads:
                    drew(user, len(paid["cards"]) * effect.multiplier)
    else:
        if body and body[0]["kind"] in ("look_at_deck_top_none", "look_at_deck_top_declined"):
            body.pop(0)
        else:
            looked = take("look_at_deck_top", user)
            arranged = take("arrange_deck_top", user)
            if looked is not None and arranged is not None and (not 1 <= looked["count"] <= effect.max_cards or looked["owner"] != user
                                                                or sorted(arranged["cards"]) != sorted(looked["cards"])):
                problems.append(f"{label} で見た・もどしたカード {looked['cards']}・{arranged['cards']} が、自分の山札の上の {effect.max_cards} 枚までの並べかえではない")
    if body:
        problems.append(f"{label} の最後に、処理にないイベント {[e['kind'] for e in body]} がある")
    return problems


def instant_trainer_problems(state, events: list[dict]) -> list[str]:
    """v0.55: すぐに使い終わるトレーナー（docs/instant-trainers-v0.55.md）1 回ぶんのイベント（``play_trainer`` から ``discard_trainer`` まで）の並びが、登録の実装
    （見る → 手札・トラッシュ／もどす → 切る／使うための条件 → 相手の側／とりのぞく → すてる／相手 → 使ったプレイヤーの入れ替え）と合うか。動かしたカードの数・側・
    出どころ（``trainer_card``）を確かめる。ゾーンの組み立て直しは ``log_problems`` の本体が行う（礼儀作法は ``search_retrieval_problems``）。"""
    play = events[0]
    card, user = play["card"], play["player"]
    effect = _trainer_effect_of(state, card)
    kinds = (LookTopTakeRestDiscardTrainer, OpponentHandTrainerToDeck, DiscardPileExchange, DiscardAttachedEnergyTrainer, DiscardEnergyThenHealTrainer,
             CureSpecialConditionsTrainer, CoinStatusOnOpponentActiveTrainer, ReturnBasicEnergyToHandTrainer, HealEachDamagedPokemonTrainer,
             HealOwnerPokemonThenDiscardHand, MoveAllEnergyBetweenOwnerPokemon, SwitchBothActivesTrainer,
             CoinsUntilTailsReturnOpponentActiveEnergyThenEndTurn)
    if not isinstance(effect, kinds):
        return []
    body = list(events[1:-1])
    label = f"{play['turn']} 番の {state.cards[card].card_id}（カード {card}）"
    problems: list[str] = []
    opponent = 1 - user

    def take(kind: str, player: int | None = None) -> dict | None:
        if body and body[0]["kind"] == kind and (player is None or body[0].get("player") == player) and body[0].get("trainer_card", card) == card:
            return body.pop(0)
        problems.append(f"{label} のイベントの並びに プレイヤー {player} の {kind} がない（{[e['kind'] for e in body[:3]]}）")
        body.clear()
        return None

    def skip(*names: str) -> None:
        while body and body[0]["kind"] in names:
            body.pop(0)

    if isinstance(effect, LookTopTakeRestDiscardTrainer):
        looked, taken, rest = take("look_at_deck_top", user), take("looked_to_hand", user), take("looked_to_discard", user)
        if None not in (looked, taken, rest) and (len(taken["cards"]) != effect.take or sorted(taken["cards"] + rest["cards"]) != sorted(looked["cards"])):
            problems.append(f"{label} で手札に加えたカード {taken['cards']}・トラッシュしたカード {rest['cards']} が、見た {effect.look} 枚を {effect.take} 枚と残りに分けたものではない")
    elif isinstance(effect, OpponentHandTrainerToDeck):
        seen = take("look_at_hand", user)
        trainers = [] if seen is None else [uid for uid in seen["cards"] if state.printed_def(uid).category == "trainer"]
        if trainers:
            moved = take("opponent_hand_to_deck", opponent)
            if moved is not None and moved["card"] not in trainers:
                problems.append(f"{label} で相手の山札にもどさせたカード {moved['card']} が、見た手札のトレーナーカードではない")
            take("shuffle", opponent)
    elif isinstance(effect, DiscardPileExchange):
        back, _, top = take("discard_pile_to_deck", user), take("shuffle", user), take("deck_top_to_discard", user)
        if back is not None and top is not None and len(back["cards"]) != len(top["cards"]):
            problems.append(f"{label} で山札の上からトラッシュした枚数 {len(top['cards'])} が、数えたトラッシュの枚数 {len(back['cards'])} と違う")
    elif isinstance(effect, DiscardAttachedEnergyTrainer):
        if effect.own_cost:
            paid = take("trainer_discard_energy", user)
            if paid is not None and len(paid["cards"]) != effect.own_cost:
                problems.append(f"{label} の使うための条件ではがしてすてたカード {paid['cards']} が {effect.own_cost} 枚ではない")
        removed = take("trainer_discard_energy", opponent)
        if removed is not None and (len(removed["cards"]) != effect.opponent_cards or removed["user"] != user):
            problems.append(f"{label} で相手のポケモン {removed['pokemon_id']} からはがしてすてたカード {removed['cards']} が {effect.opponent_cards} 枚ではない（1 匹から）")
    elif isinstance(effect, DiscardEnergyThenHealTrainer):
        paid = take("trainer_discard_energy", user)
        healed = take("remove_damage_counters", user)
        if paid is not None and healed is not None and (len(paid["cards"]) != 1 or healed["pokemon_id"] != paid["pokemon_id"]
                                                        or not 0 <= healed["counters"] <= effect.max_counters):
            problems.append(f"{label} で、はがしたポケモン {paid['pokemon_id']} とダメージカウンターをとりのぞいたポケモン {healed['pokemon_id']}・数 {healed['counters']} が合わない")
    elif isinstance(effect, CureSpecialConditionsTrainer):
        cured = take("special_conditions_removed", user)
        if cured is not None and cured["reason"] != "cured":
            problems.append(f"{label} で特殊状態を消した理由が {cured['reason']}（cured のはず）")
    elif isinstance(effect, CoinStatusOnOpponentActiveTrainer):
        coin = take("coin_flip", user)
        if coin is not None and (coin["source"] != "trainer" or coin["card"] != card or coin["count"] != 1):
            problems.append(f"{label} のコインが、このトレーナーのコイン（source trainer）ではない")
        if coin is not None and coin["result"] == "heads":
            results = [e for e in body if e["kind"] in ("special_condition", "special_condition_prevented")]
            if len(results) != 1 or results[0]["player"] != opponent or results[0]["condition"] != effect.condition or results[0].get("effect") != state.cards[card].card_id:
                problems.append(f"{label} の「おもて」のあとに、相手の対戦ポケモンを {effect.condition} にする処理が 1 回ない")
            skip("special_conditions_removed", "special_condition", "special_condition_prevented", "disguise_removed")
    elif isinstance(effect, ReturnBasicEnergyToHandTrainer):
        while body and body[0]["kind"] == "trainer_return_energy":
            if body.pop(0)["player"] != user:
                problems.append(f"{label} で相手のエネルギーカードを手札にもどした")
    elif isinstance(effect, HealEachDamagedPokemonTrainer):
        order = (user,) if effect.who == "self" else (user, opponent)
        position = 0
        while body and body[0]["kind"] == "remove_damage_counters":
            e = body.pop(0)
            while position < len(order) and order[position] != e["player"]:
                position += 1
            per = state.rules.damage_per_counter
            if position == len(order) or e["counters"] <= 0 or (effect.counters is not None and e["counters"] > effect.counters) \
                    or (effect.counters is None and e["total_damage"] != 0) or (effect.counters is not None and e["counters"] < effect.counters and e["total_damage"] != 0):
                problems.append(f"{label} でポケモン {e['pokemon_id']} からとりのぞいた数 {e['counters']}（残り {e['total_damage'] // per} 個）が登録と合わない・プレイヤーの順ではない")
            if effect.discard_energy and body and body[0]["kind"] == "trainer_discard_energy" and body.pop(0)["pokemon_id"] != e["pokemon_id"]:
                problems.append(f"{label} でエネルギーカードをすてたポケモンが、とりのぞいたポケモンではない")
    elif isinstance(effect, HealOwnerPokemonThenDiscardHand):
        healed = take("remove_damage_counters", user)
        take("discard_hand", user)
        if healed is not None and (healed["total_damage"] != 0 or healed["counters"] <= 0):
            problems.append(f"{label} で、選んだポケモンのダメージカウンターをすべてとりのぞいていない")
    elif isinstance(effect, MoveAllEnergyBetweenOwnerPokemon):
        take("trainer_move_energy", user)
        skip("power_heal")
    elif isinstance(effect, SwitchBothActivesTrainer):
        for player in (opponent, user):
            if body and body[0]["kind"] == "trainer_switch_skipped" and body[0]["player"] == player:
                body.pop(0)
            else:
                take("switch", player)
                skip("special_conditions_removed", "persistent_effect_removed")
    elif isinstance(effect, CoinsUntilTailsReturnOpponentActiveEnergyThenEndTurn):
        # v0.127: 「うら」が出るまでのトレーナーのコイン（使ったプレイヤー。「おもて」の並びと最後の「うら」1 枚）→ ちょうど「おもて」の数のエネルギーカードを、相手の手札にもどす（``user`` は使った
        # プレイヤー。0 なら何もない）。使い終えたあとの番の終わりは、この並びのあと（``discard_trainer`` のあと）。途中停止した使用は ``discard_trainer`` がないので、ここでは来ない（本体が確かめる）
        coins = []
        while body and body[0]["kind"] == "coin_flip" and body[0].get("source") == "trainer" and body[0].get("card") == card:
            coins.append(body.pop(0))
        sides = [c["result"] for c in coins]
        if not sides or sides[-1] != "tails" or any(side != "heads" for side in sides[:-1]) or any(c.get("until") != "tails" or c["player"] != user for c in coins):
            problems.append(f"{label} のコイン {sides} が、使ったプレイヤーの「うら」が出るまでのコインではない")
        returned = []
        while body and body[0]["kind"] == "trainer_return_energy":
            e = body.pop(0)
            if e["player"] != opponent or e.get("user") != user:
                problems.append(f"{label} で手札にもどしたのが相手のカード（user が使ったプレイヤー）ではない")
            returned += list(e["cards"])
        if sides and len(returned) != len(sides) - 1:
            problems.append(f"{label} で手札にもどした枚数 {len(returned)} が、「おもて」の数 {len(sides) - 1} と違う")
    if body:
        problems.append(f"{label} の最後に、処理にないイベント {[e['kind'] for e in body]} がある")
    return problems


def _effect_of_event(state, e: dict):
    """ワザの効果のログ ``e`` の ``effect``（処理したワザ。相手のワザを自分のワザとして使ったら、そのワザ）の登録の実装（v0.41）。"""
    entry = state.effects.attack_entry(*_attack_key(e["effect"]))
    return None if entry is None else entry.effect


def _same_attack(attack_window: dict | None, e: dict) -> bool:
    """ワザの効果のログ ``e`` の ``effect`` が、今のワザ（``attack_window``）か、そのワザが自分のワザとして使った相手のワザ（``copy_attack`` の ``copied``）か（v0.44）。"""
    return attack_window is not None and e.get("effect") is not None and e.get("effect") in (attack_window["effect"], attack_window.get("copied"))


def coin_gated_effect_problems(state, log: list[dict]) -> list[str]:
    """v0.76（docs/persistent-attack-modifiers-v0.76.md 8 章）: コインの面で与える持続する効果が決まるワザの、コインと与えた効果の対応。

    - ワンリキーの「きあいいっぱつ」（``CoinNextTurnMultiplyElseLockAttack``）: ワザ全体のコインを 1 枚だけ投げ、「おもて」なら「数をかける」効果
      （``next_turn_attack_damage_multiplier``）、「うら」なら登録の位置（``attack_lock_terms``）のワザを使えない効果（``cannot_use_own_attack``）を、ワザを使ったポケモンに
      ちょうど 1 つ与える（両方を与えない）
    - コンパンの「かなしばり」（``LockOpponentAttackOnHeads``）・「にらみつける」など（``AttackLockWhileSourceActiveOnHeads``）: コインは 1 枚まで。「うら」なら効果を与えない。
      効果を与えたら、そのすぐ前のこのワザのコインが「おもて」
    ワザの処理は、そのワザの ``attack`` のあと、次の ``attack``・``turn_start`` の前までのログ（決定をまたいでも同じ番の中）。"""
    problems = []
    gated = (CoinNextTurnMultiplyElseLockAttack, LockOpponentAttackOnHeads, AttackLockWhileSourceActiveOnHeads)
    for i, e in enumerate(log):
        if e["kind"] != "attack":
            continue
        effect = _attack_effect_of(state, e)
        if not isinstance(effect, gated):
            continue
        key = f"{_attack_card_id(state, e)}#{e['attack_index']}"
        end = next((j for j in range(i + 1, len(log)) if log[j]["kind"] in ("attack", "turn_start")), len(log))
        window = log[i + 1:end]
        coins = [x for x in window if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == key]
        given = [x for x in window if x["kind"] == "persistent_effect_added" and x.get("effect") == key]
        where = f"{e['turn']} 番のワザ {key}"
        if len(coins) > 1 or len(given) > 1:
            problems.append(f"{where} のコイン {len(coins)} 枚・与えた効果 {len(given)} つが、1 つまでではない")
            continue
        if given and (not coins or coins[0]["result"] != "heads") and not isinstance(effect, CoinNextTurnMultiplyElseLockAttack):
            problems.append(f"{where} が、「おもて」のコインなしに効果を与えた")
        if isinstance(effect, CoinNextTurnMultiplyElseLockAttack) and coins:
            # 「数をかける」効果のログは位置・かける数を書かない（v0.35 と同じ形。状態の効果の位置・数は不変条件 ``engine._next_turn_attack_damage_problems`` が
            # 登録の ``next_turn_terms`` と照らす）。使えなくなる効果のログは使えなくなるワザの位置を書く
            heads = coins[0]["result"] == "heads"
            expected = ("next_turn_attack_damage_multiplier", None) if heads else ("cannot_use_own_attack", effect.attack_lock_terms()[1])
            found = [(x["persistent_effect"], x.get("target_attack_index")) for x in given]
            skipped = any(x["kind"] == "persistent_effect_skipped" and x.get("effect") == key for x in window)
            if found != [expected] and not (skipped and not found):
                problems.append(f"{where} のコイン {coins[0]['result']} で与えた効果 {found} が、{expected} の 1 つではない")
    return problems


def _attack_key(text: str) -> tuple[str, int]:
    """ログのワザ（``AttackKey`` の文字列 ``"カード id#位置"``）を (カード id, 位置) にする（v0.12）。"""
    card_id, _, index = text.partition("#")
    return card_id, int(index) if index.isdigit() else -1


def _attack_card_id(state, attack_event: dict) -> str:
    """ログのワザ（``attack``）を印刷したカードの id（v0.49。ワザの出どころがいちばん上のカードと違うときはログの ``card_id``。なければいちばん上のカード）。"""
    return attack_event.get("card_id") or state.in_play_def(attack_event["pokemon"]).id


def _attack_effect_of(state, attack_event: dict | None):
    """ログのワザ（``attack``）の、その対戦の登録表の実装（v0.30。v0.49 からワザを印刷したカードで引く）。"""
    if attack_event is None:
        return None
    entry = state.effects.attack_entry(_attack_card_id(state, attack_event), attack_event["attack_index"])
    return None if entry is None else entry.effect


def _v046_rank(label: str) -> int:
    """ダメージの記録の段階の名前（v0.46）: 0 = v0.45 までの効果、1 = 「リフレクター」（持続する効果 ``halved_damage``）、2 = 常にはたらく特殊能力（名前に［］）。
    計算の順番の決定がない段階では、エンジンが集めた順番（v0.45 までの効果 → リフレクター → 常にはたらく特殊能力）に並ぶ。"""
    if "［" in label:
        return 2
    if label.endswith((f"（{HalvedDamage.kind}）", f"（{DoubledDamage.kind}）", f"（{ZeroDamageAtLeast.kind}）",  # v0.84: 「パルスガード」も
                       f"（{ReceivedAttackDamageBonus.kind}）")):  # v0.92: 「いやなおと」の +20（もろばバサミのあとに集める）
        return 1  # v0.75: 「もろばバサミ」（doubled_damage）も同じ 8 段階の持続する効果
    return 0


def _poison_problems(state, e: dict, current: int | None) -> list[str]:
    """ログ ``special_condition``（どく）の量（v0.34）。どく状態にしたワザの登録が特殊などく（``DamageAndSpecialPoison``。v0.39 からキョウのマタドガスの
    ``DamageThenSpecialPoisonOnHeads`` も）ならその量、ほかは通常のどくの 10（p.322）。すでにどく状態なら ``already``。受けるダメージの違うどく状態から特殊などくにすることはない（v0.3a の #15。
    止めるはず）。特殊などく → 通常のどくは通常のどくになる（v0.3a の #14）。"""
    found = []
    entry = state.effects.attack_entry(*_attack_key(e["effect"]))
    effect = entry.effect if entry is not None else None
    # v0.44: キョウのコクーンの「どくどくえき」（SpecialPoisonOnHeadsWithoutDamage）
    expected = effect.poison_damage if isinstance(effect, (DamageAndSpecialPoison, DamageThenSpecialPoisonOnHeads, SpecialPoisonOnHeadsWithoutDamage)) else 10
    if e.get("damage") != expected:
        found.append(f"{e['turn']} 番のどく（ワザ {e['effect']}）の量 {e.get('damage')} が、登録の実装の量 {expected} と違う")
    if current is not None and not e.get("already"):
        found.append(f"{e['turn']} 番のどく（ポケモン {e['pokemon_id']}）の already {e.get('already')} が、ログから組み立てたどく状態 {current} と合わない")
    if current is not None and current != expected and expected != 10:
        found.append(f"{e['turn']} 番に、どくの量 {current} のポケモン {e['pokemon_id']} を、量の違う特殊などく {expected} にした（v0.3a の #15。止めるはず）")
    return found


# v0.31: ワザを使ったポケモンのエネルギーカードをトラッシュしうる要素（トラッシュの要素・自分に控えがいない／受けなかったときにトラッシュする
# エナジーボム・のぞむならトラッシュするひばしら）
# v0.72: デンキとばし（MoveOneEnergyToBench）も、控えがいない・つける控えが受けなかったときにトラッシュする
DISCARDING_ELEMENTS = (DiscardOwnEnergy, MoveOwnEnergyToBench, MoveOneEnergyToBench, OptionalDiscardBenchDamage,
                       OptionalDiscardForBonus, OptionalDiscardAll, DiscardEachType)  # v0.82


# v0.42: 宣言する特殊能力の宣言（pokemon_power）のすぐあとに続く処理のログ（v0.41 までの move_energy・power_attach_energy・move_damage_counter・
# energy_burn・power_heal は、それぞれの分岐が宣言との対応を確かめる）
DECLARED_FOLLOWERS = ("move_energy", "power_attach_energy", "move_damage_counter", "energy_burn", "power_heal")


def _power_effect(state, key: str | None):
    """ログの特殊能力（``PowerKey`` の文字列 ``"カード id@power位置"``）の登録の実装（v0.42。なければ None）。"""
    card_id, _, index = str(key).partition("@power")
    entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
    return None if entry is None else entry.effect


def _attack_entry_args(state, key: str) -> tuple:
    """v0.117: ワザ ``key``（"カード id#位置"）の (カード id, ワザ)（``EffectRegistry.attack_effect`` に渡す形）。"""
    card_id, _, index = key.partition("#")
    return card_id, state.definitions[card_id].attacks[int(index)]


# v0.117: おいうちの文面（量は数字。v117_problems が効果の量と照らす）
V117_PURSUIT = re.compile(r"次の相手の番、このワザを受けた相手が「にげる」とき、「弱点・抵抗力」に関係なく、(\d+)ダメージ。")
# v0.118（docs/unbounded-coins-heal-allocation-v0.118.md 11 章）: 監査が読む印刷の文面（kyuura の日本語。エンジンの登録・計算を読まない）
V118_WINDFALL = re.compile(r"「うら」が出るまでコインを投げつづけ、その間に出た「おもて」の数だけ、カードを引く。")
V118_INK = re.compile(r"ワザに必要な｢エネルギー｣よりも多く｢エネルギー｣がついているとき、多い「エネルギー」1個につき、(\d+)ダメージを追加する。ダメージ追加は(\d+)個ぶんまで。")
V118_CONSTRICT = re.compile(r"コインを投げて「おもて」なら、相手を「マヒ」状態にする。「うら」なら、次の相手の番、このワザを受けた相手は、「にげる」ときに必要な「エネルギー」が、(\d+)個ぶん"
                            r"多くなる。")
V118_DARK_MAX = re.compile(r"相手の場のポケモン全員についている「エネルギー」の数ぶんコインを投げ、「おもて」の数×(\d+)のダメージ。")
V118_AROMA = re.compile(r"お互いのプレイヤーは、それぞれコインを投げる。「おもて」を出したプレイヤーは、自分の場のポケモンにのっているダメージカウンターを、最大(\d+)つとりのぞく。"
                        r"\(合計が\d+つ以下なら、2匹以上のポケモンから、とりのぞいてもよい\)")
V118_BLISS = re.compile(r"コインを投げて「おもて」なら、自分の控えポケモンを1匹選び、そのポケモンにのっているダメージカウンター最大(\d+)つと、自分にのっているダメージカウンター最大(\d+)つを、"
                        r"それぞれ、とりのぞく。")
V118_AERO = re.compile(r"のぞむなら、コインを投げてよい。コインを投げて「おもて」なら、このワザのダメージは「(\d+)」になる。「うら」なら、このワザは失敗する。")
V118_X_POWER = re.compile(r"この力は、自分の場の「(.+)」が「(.+)」を使うとき、使うことができる。「うら」が出るまでコインを投げつづけ、その間に出た「おもて」の数×(\d+)のダメージを、その「\2」の"
                          r"ダメージに追加する。この番に、すでに自分の場のほかの.+の「(.+)」を使っていたなら、この力を使うことはできない。")
V118_TIME_SHIFT = "コインを投げて「おもて」なら、自分のトラッシュから「スタジアムカード」を1枚選び出し、場に出す(すでに場にある「スタジアムカード」は、トラッシュする)。"
V118_TRANSPORT = "自分の山札からカードを1枚引いて、手札に加える。その後、自分の手札からカードを1枚選び、山札の上に置く。"
# v0.119（docs/damage-reactions-poison-sleep-v0.119.md 11 章）: 監査が読む印刷の文面（kyuura の日本語。エンジンの登録・計算を読まない）
V119_HARD_SHELL = re.compile(r"このカードがワザによって受ける「(\d+)」以下のダメージは、すべて「(\d+)」になる\(ダメージ以外の効果はそのまま\)。")
V119_SHELL_ARMOR = re.compile(r"この力は、このカードがワザによるダメージを受けるたびに、1回使える。このカードが受けるダメージを「-(\d+)」する。")
V119_TOXIC = re.compile(r"コインを投げて「おもて」なら、相手を「どく」状態にする。このワザによって「どく」状態になったポケモンは、ポケモンチェックのときにのせる「どく」による"
                        r"ダメージカウンターの数が、(\d+)倍になる。")
V119_POISON_MIST = re.compile(r"この力は、自分の番ごとに1回使える。コインを投げて「おもて」なら、次の自分の番の始めまで、「どく」状態になったポケモンがポケモンチェックで受ける"
                              r"「どく」のダメージは、(\d+)ダメージになる。")
V119_DEEP_SLEEP = re.compile(r"「ねむり」状態のポケモンは、ポケモンチェックのときに投げるコインの枚数が(\d+)枚になり、すべて「おもて」が出ないと、「ねむり」状態から回復できない。")
V119_SECRETE = re.compile(r"次の相手の番、このカードが相手のワザによるダメージを受けたとき\(それによって、このカードが「きぜつ」しても\)、相手を「どく」状態にし、相手の控えポケモン全員に、"
                          r"「弱点・抵抗力」に関係なく、それぞれ(\d+)ダメージ。")
V119_GAS = re.compile(r"自分にも(\d+)ダメージ。このワザによって相手が「きぜつ」したなら、そのかわりに出てくる対戦ポケモンを「どく」状態にする。")
V119_PAIN_SPLIT = "自分にのっているダメージカウンターと同じ数のダメージカウンターを、相手にのせる。"
V119_PULL_IN = "相手を「ねむり」状態にする。のぞむなら、ダメージと効果を与える前に、相手の控えポケモンを1匹選び、相手と入れ替えてよい。"
V119_COMMAND = re.compile(r"この力は、自分の「(.+)」、「(.+)」がワザを使う時、使える。そのワザによるダメージは、「\+(\d+)」される。")
# v0.122（docs/unown-fossil-retreat-reactions-v0.122.md 11 章）: ［ANGER］の印刷の文面（kyuura の日本語。エンジンの登録・計算を読まない）
V122_ANGER = re.compile(r"この力は、自分の場の「(.+)」が「(.+)」を使うとき、使える。その「\2」のダメージに、このカードにのっているダメージカウンターの数×(\d+)のダメージを追加する。"
                        r"このカード以外の\1「(.)」が「(.+)」を使っているとき、この力は使えない。")
# v0.122: ［UNDO］・［WANT］の使える条件（「自分のベンチに、このカードとアンノーン「N」「D」「O」がいるとき」。［WANT］は半角の「｢｣」）
V122_BENCH_LETTERS = re.compile(r"この力は、自分のベンチに、このカードとアンノーン((?:[「｢].[」｣])+)がいるとき")
# v0.123（docs/arcanine-name-migration-v0.123.md 11 章）: いかりのほのお（PR1-016）の印刷の文面（kyuura の日本語。文末に句点がない。エンジンの登録・計算を読まない）
V123_RAGE_FLAMES = re.compile(r"このカードについている「(.)」エネルギーカードを(\d+)枚はがして捨てなければこのワザは使えない。自分にのっているダメージカウンター×(\d+)のダメージを追加する")
V119_ALLERGY = "おたがいのトラッシュにあるすべてのカードは、ポケモンの「ワザ・特殊能力」による効果を受けない。"
V119_BEAM = re.compile(r"次の相手の番、自分の場の「(.)」ポケモンは「弱点」の影響を受けない。")
# v0.120（docs/fossil-basic-virtual-attacks-v0.120.md 12 章）: 監査が読む印刷の文面（kyuura の日本語。エンジンの登録・計算を読まない）
V120_COPY_DEFENDER = "相手のワザを1つ選び"
V120_COPY_FIELD = ("相手の場にいるポケモンのワザを1つ選び", "相手の場のポケモンのワザから1つを選び")
V120_COPY_PRE_EVOLUTION = "自分が進化する前に持っていたワザを1つ選び"
V120_COPY_COIN = "コインを投げて「おもて」なら、"
V120_COMBINED = re.compile(r"「(.+)」に必要なエネルギーに加えて、そのワザに必要なエネルギーがこのカードについていない限り")
V120_PREHISTORIC = "進化する前に持っていたワザを1つ選び、そのポケモンのワザとして使うことができる"
V120_PUPPET = re.compile(r"自分のバトル場にいる「(.+?)」は、このカードが持っているワザを使ってよい")
V120_MIMIC = "このカードは、バトル場にいるかぎり、相手の対戦ポケモンの持っているワザを使うことができる。"
V120_TWISTER = re.compile(r"コインを(\d+)枚投げ、「おもて」の数ぶんの「エネルギーカード」を、相手からトラッシュする。すべて「うら」なら、このワザは失敗する。")
V120_WORK_TOGETHER = re.compile(r"コインを投げて「おもて」なら、自分のベンチの((?:「[^」]+」)+)の数×(\d+)のダメージを追加する。")
V120_SPORE = re.compile(r"自分の場の((?:「[^」]+」)+)を好きなだけ選ぶ。その後、自分の山札から、選んだポケモンから進化する「進化カード」を、それぞれ1枚ずつ選びだし、それぞれのポケモンの上に"
                        r"のせ、進化させる。山札を見た場合は、その山札をよく切る。")
V120_REVIVE = re.compile(r"この力は、自分の番ごとに1回使える。コインを投げて「おもて」なら、自分の山札から.+を1枚選び出し、ベンチに出す。その後、その山札をよく切る。")
V120_EGG = "「なにかの化石」を進化させる「進化カード」を1枚選び出し、ベンチに出す。山札を見た場合は、その山札をよく切る。"
V120_DOUBLE_COLORLESS = "無色2個エネルギー"


def _effect_of_key(state, key: str | None):
    """v0.117: ワザ ``key``（"カード id#位置"）の登録された実装（なければ None）。"""
    if key is None or "#" not in key:
        return None
    card_id, _, index = key.partition("#")
    definition = state.definitions.get(card_id)
    if definition is None or not index.isdigit() or int(index) >= len(definition.attacks):
        return None
    return state.effects.attack_effect(card_id, definition.attacks[int(index)], definition.attacks)


_EITHER_CONDITION = re.compile(r"コインを投げて「おもて」なら、相手を「(どく|マヒ|こんらん|ねむり)」状態に、「うら」なら「(どく|マヒ|こんらん|ねむり)」状態にする。")
_CONDITION_ELEMENT = {"どく": "poison", "マヒ": "paralysis", "こんらん": "confusion", "ねむり": "sleep"}


def _prevented_side_matches(state, source: str, result, element) -> bool:
    """v0.315（docs/audit-prevented-tails-v0.315.md）: ワザ ``source`` のコインの結果 ``result`` で、相手が受けなかった効果 ``element`` が起こるか。印刷の文面が「おもて」と「うら」で別の
    特殊状態を書くワザは、その面の特殊状態。ほかのワザは「おもて」だけ（v0.268 から）。"""
    card_id, _, index = source.rpartition("#")
    definition = state.definitions.get(card_id)
    text = definition.attacks[int(index)].text_ja if definition is not None and index.isdigit() and int(index) < len(definition.attacks) else None
    either = _EITHER_CONDITION.search(text or "")
    if either is None:
        return result == "heads"
    return result in ("heads", "tails") and element == _CONDITION_ELEMENT[either.group(1 if result == "heads" else 2)]


def _stated_short_processed(events, key: str, player: int, required: int) -> int | None:
    """v0.316（docs/audit-attack-stated-short-v0.316.md）: ワザ ``key`` の出来事 ``events``（種類, ログ）の中の、続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）の記録の処理した数。
    ちょうど 1 つで、使ったプレイヤー・発生元・必要な数（``required``）が合い、選べる数 = 処理した数 < 必要な数のとき。なければ None（記録の形は ``s2a_problems`` が確かめる）。"""
    found = [x for k, x in events if k == "convention_applied" and x.get("convention") in TR10_RULES and x.get("source") == key]
    if len(found) != 1 or found[0].get("player") != player or found[0].get("required") != required:
        return None
    available, processed = found[0].get("available"), found[0].get("processed")
    return processed if type(processed) is int and available == processed and 0 <= processed < required else None


def _heal_allocations(caps: list[int], total: int) -> int:
    """v0.312: ポケモンごとに ``caps`` 個まで・合計 ``total`` 個までダメージカウンターをとりのぞく組の数（0 個の組を除く）。"""
    ways = [1] + [0] * total  # 合計ごとの組の数
    for cap in caps:
        ways = [sum(ways[n - k] for k in range(min(cap, n) + 1)) for n in range(total + 1)]
    return sum(ways) - 1


def _other_players_heal(record: dict, following: dict) -> bool:
    """v0.312（docs/audit-aroma-zero-v0.312.md）: 「ふしぎなかおり」で、ワザを使ったプレイヤーが 0 個を選んだ記録 ``record`` のすぐあとの ``following`` が、続く相手プレイヤーのぶんの
    とりのぞきか（記録のプレイヤーの処理ではない）。"""
    return (record.get("scene") == "UNRESOLVED_HEAL_UP_TO_ZERO" and following["kind"] == "attack_heal" and record.get("player") in (0, 1)
            and following.get("player") == 1 - record["player"] and following.get("attacker") == record["player"])


def _transform_any_color(events: list[dict], e: dict, types: set) -> bool:
    """v0.307（docs/audit-transform-discard-v0.307.md）: 同じワザの宣言からワザのトラッシュ ``e`` までのログ ``events`` に、続行規約 PC-TRANSFORM-ENERGY-ANY-COLOR@1
    （v0.275。TR28 からの集合。［へんしん］のメタモンについている基本エネルギーカードを、トラッシュするときもどの色としても扱う）の記録があるか。記録のプレイヤー・ポケモンの番号・
    ワザ（``effect``）がトラッシュと同じで、要素が自分のエネルギーカードのトラッシュ、色が登録のタイプのもの。規約は基本エネルギーカードだけに当たる（特殊エネルギーがあれば
    エンジンは止まる）ので、呼ぶ側が基本エネルギーカードかを先に確かめる。記録の形そのものは ``s2a_problems`` が確かめる。"""
    colors = {getattr(t, "value", None) for t in types}
    for x in reversed(events):
        if x["kind"] == "turn_end":
            return False
        if (x["kind"] == "convention_applied" and x.get("convention") in TR28_RULES and x.get("element") == "discard_own_energy"
                and x.get("player") == e["player"] and x.get("pokemon_id") == e.get("pokemon_id") and x.get("source") == e.get("effect")
                and x.get("energy_type") in colors):
            return True
    return False


def _power_zero_record(e: dict, player: int, pid) -> bool:
    """v0.304（docs/audit-power-zero-cards-v0.304.md）: ログ ``e`` が、プレイヤー ``player`` のポケモン ``pid`` の特殊能力で選ぶカードが 0 枚になり、0 枚で続けた続行規約
    PC-POWER-ZERO-CARDS@1（v0.259。TR12 からの集合）の記録か。規約の記録そのもの（集合にあるか・項目・すぐあとにカードを処理した出来事がないか）は ``s2a_problems`` が確かめる。"""
    return e["kind"] == "convention_applied" and e.get("convention") in TR12_RULES and e.get("player") == player and e.get("pokemon_id") == pid


def _follows_declaration(state, key: str, player: int, pid: int, e: dict) -> bool:
    """v0.42: 特殊能力 ``key``（プレイヤー ``player`` のポケモン ``pid`` が宣言した）の宣言のすぐあとのログ ``e`` が、その処理の最初のログか。コインを投げる
    特殊能力（ヒーリング・かおりのわな）は持ち主のそのコイン、かけつけるは自分の場の入れ替え（``switch`` の ``effect``）、ぶっしつこうかんは手札のトラッシュ
    （``discard_from_hand`` の ``power``。そのあいだに決定がある）、おくびょうはダメージカウンターをすべてとりのぞく処理（``remove_all_damage_counters`` の ``power``）。"""
    effect = _power_effect(state, key)
    kind = e["kind"]
    if _power_zero_record(e, player, pid):
        return True  # v0.304: 選ぶカードが 0 枚で続けた規約の記録が、処理の最初のログ
    if isinstance(effect, (E.CoinFossilAttackBonusThisTurn, E.CoinRecoverTrainerWithBenchLetters, E.CoinRecoverNamedFromDiscard)):
        # v0.122: ［げんしのゆめ］・［WANT］・［かせきのみちびき］は持ち主のコイン（「おもて」の結果は _power_coin_follows・v122_problems が確かめる）
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.ChooseFossilEvolvedThenCoinDevolveAll):
        # v0.122: ［かせきか］は、選んだポケモン（fossilize_target。そのあいだに決定がある）。そのあと持ち主のコイン
        return kind == "fossilize_target" and e.get("power") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.ReturnActiveToHandWithBenchLetters):
        # v0.122: ［UNDO］は、自分のバトル場のポケモンを手札にもどす処理（return_in_play_to_hand の power）
        return kind == "return_in_play_to_hand" and e.get("power") == key and e["player"] == player
    if isinstance(effect, E.CoinGroupAttackImmunityNextTurn):
        # v0.117: ［QUICKEN］は、コインの前に使った記録（trainer_effect_added の quicken_used。使ったポケモンの番号・特殊能力）
        return kind == "trainer_effect_added" and e.get("effect_kind") == "quicken_used" and e.get("power") == key and e.get("pokemon_id") == pid and e["player"] == player
    if isinstance(effect, ConvertSelfToEnergy):
        # v0.59: ［エネエネ］は、決定（つける先・色）のあと、使ったマルマインのきぜつ（timing power・to_energy）
        return kind == "knock_out" and e["player"] == player and e.get("timing") == "power" and "to_energy" in e
    if isinstance(effect, (HealOwnPokemonOnHeads, SwitchOpponentOnHeads, CoinLookOpponentHandMayReturnTrainer, CoinPeekOpponentDeckTopMayShuffle, E.SuperTransformPower,
                           E.CureOneActiveConditionOnHeadsFromBench)):
        # v0.95: ［みやぶる］・［わるぢえ］も、持ち主のコイン。v0.124: ［すごいへんしん］も。v0.125: ［てだすけ］も
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, SwitchSelfFromBench):
        return kind == "switch" and e.get("effect") == key and e["player"] == player
    if isinstance(effect, DiscardThenDraw):
        return kind == "discard_from_hand" and e.get("power") == key and e["player"] == player
    if isinstance(effect, ReturnSelfToHand):
        return kind == "remove_all_damage_counters" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    # v0.43: くさいかふん・えんかくさいみんは持ち主のコイン、しんかのひかりは山札から見せて手札に加える処理（そのあいだに決定がある）、場に出たときの特殊能力は
    # こっそりかみつくの特殊能力のダメージ・つりあげるのトラッシュから手札に加える処理（加えるものがないなら recover_pokemon_none）・てしたをよぶの山札からベンチに
    # 出す処理（つける・つけかえるもの（ほのおをもらう・ようぶんきゅうしゅう・エナジーチャージ）は move_energy の分岐が確かめる）
    if isinstance(effect, CoinConditionOnEitherActive):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.CoinPoisonMistUntilNextTurn):
        # v0.119: ［ポイズンミスト］は持ち主のコイン（「おもて」なら poison_mist_added。v119_problems が量・期間・使う前のどくを確かめる）
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.CoinReviveFromDeck):
        # v0.120: ［なかまのふっかつ］・［かせきのふっかつ］は持ち主のコイン（「おもて」なら bench_as_basic・revive_none。v120_problems が出したカード・山札を切ることを確かめる）
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, SearchEvolutionCardToHand):
        return kind == "reveal_from_deck" and e.get("power") == key and e["player"] == player
    if isinstance(effect, DamageOpponentPokemonOnEntry):
        return kind == "power_damage" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    if isinstance(effect, RecoverPokemonFromDiscardOnEntry):
        return kind in ("recover_pokemon", "recover_pokemon_none") and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    if isinstance(effect, BenchBasicsFromDeckOnEntry):
        return kind == "bench_from_deck" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    # v0.44: ［うか］は持ち主のコイン、［ボスをよぶ］は山札のサカキを手札に加える処理（search_deck の power。そのあいだに決定がある）
    if isinstance(effect, CoinEvolveSelfFromDeck):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, SearchNamedTrainerOnEntry):
        return kind == "search_deck" and e.get("power") == key and e["player"] == player
    # v0.47: ［スパイ］は見る処理（look_at_card の power）、［わるふざけ］はサイドと山札の一番上の入れかえ（そのあいだに決定がある）
    if isinstance(effect, PeekCard):
        return kind == "look_at_card" and e.get("power") == key and e["player"] == player
    if isinstance(effect, SwapPrizeWithDeckTop):
        return kind == "swap_prize_with_deck_top" and e.get("power") == key and e["player"] == player
    # v0.48: ［へんしょく］は色を変えた記録（type_shift。そのあいだに色を選ぶ決定がある）
    if isinstance(effect, ShiftColor):
        return kind == "type_shift" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    # v0.49: 「ばける」は手札の進化カードをのせた記録（disguise。そのあいだに手札の進化カードを選ぶ決定がある）
    if isinstance(effect, Shapeshift):
        return kind == "disguise" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    # v0.84: ［おいはらう］は相手の場の入れ替え（switch の power。そのあいだに相手の決定がある）、［たすけだす］はバトルポケモンのカウンターをとりのぞく処理
    # （tag_team_heal）、［おくりもの］はどちらかのプレイヤーの答えの結果（gift_declined・reveal_from_deck・gift_take_none。そのあいだに決定がある）
    if isinstance(effect, SwitchOpponentChosenByOpponent):
        return kind == "switch" and e.get("power") == key and e["player"] == 1 - player
    if isinstance(effect, HealActiveThenSwitchOnBenchEntry):
        return kind == "tag_team_heal" and e.get("power") == key and e["player"] == player
    if isinstance(effect, EachPlayerSearchToolOnEntry):
        return kind in ("gift_declined", "reveal_from_deck", "gift_take_none") and e.get("power") == key
    # v0.85: ［あばれんぼう］（かならずはたらく）・［ハーブのかおり］・［ファイヤーブースト］・［ファイヤーリチャージ］は持ち主のコイン、［どしゃぶり］は手札のトラッシュ
    # （discard_from_hand の power）。［ファイヤーレイズ］のつけ替えは move_energy の分岐が確かめる
    if isinstance(effect, (CoinMillDeckOnEvolve, CoinHealTypePokemonOnEntry, CoinAttachFromDeckOnEntry, CoinAttachFromDiscardToTypePokemon)):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, DiscardTypeEnergyFromHand):
        return kind == "discard_from_hand" and e.get("power") == key and e["player"] == player
    # v0.86: ［エナジーしんか］・［タマゴうみ］の 2 回目は持ち主のコイン（［タマゴうみ］の 1 回目は remove_damage_counters の step 1）、［れんさしんか］は山札から重ねる・重ねるカードが
    # ない（そのあいだに決定がある）、［おたけび］は山札の上からのトラッシュ、［いなびかり］は相手の場の入れ替え（そのあいだに相手の決定がある）、［いやしのかぜ］はポケモンごとの
    # remove_damage_counters（ダメージカウンターのあるポケモンがいなければ何もない）、［ソーラーパワー］はお互いの対戦ポケモンの特殊状態の回復（cured）
    if isinstance(effect, EvolveFromDeckByAttachedEnergyColor):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, HealThenCoinHealOnEvolve):
        return kind == "remove_damage_counters" and e.get("power") == key and e.get("step") == 1 and e["pokemon_id"] == pid
    if isinstance(effect, EvolveFromDeckOnOtherEvolution):
        return kind in ("evolve", "evolve_from_deck_none") and e.get("power") == key and e["pokemon_id"] == pid
    if isinstance(effect, DiscardDeckTopAttachTypeEnergyThenEndTurn):
        # v0.317（docs/audit-howl-deck-short-v0.317.md）: 山札が 5 枚より少なければ、続行規約 PC-DISCARD-DECK-SHORT@1（v0.256。TR9 からの集合）の記録が先（そのすぐあとのトラッシュは
        # s2a_problems と tr9_mill_count が確かめる）
        if kind == "convention_applied" and e.get("convention") in TR9_RULES:
            return e.get("source") == key and e.get("player") == player and e.get("target_owner") == player and e.get("required") == effect.count
        return kind == "deck_top_to_discard" and e.get("power") == key and e["player"] == player
    if isinstance(effect, (SwitchOpponentOnTypeEnergyAttach, E.SwitchOpponentOnRetreat)):
        # v0.93: 相手の対戦ポケモンが「バトル場をはなれられない」なら、入れ替えずに leave_prevented。v0.122: ［つるでひっぱる］も同じ形（相手プレイヤーが選んだ控えとの入れ替え）
        return kind in ("switch", "leave_prevented") and e.get("power") == key and e["player"] == 1 - player
    if isinstance(effect, HealEachOwnPokemonOnEntry):
        return not (kind == "remove_damage_counters" and (e.get("power") != key or e["player"] != player))
    if isinstance(effect, CureBothActivesOncePerTurn):
        return kind == "special_conditions_removed" and e.get("reason") == "cured"
    # v0.87: ［マグネット］・［やみのちから］は持ち主のコイン
    if isinstance(effect, (E.CoinBenchNamedFromDeck, E.CoinReturnOpponentPokemonToHandOnEntry)):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    # v0.88: ［せんすい］・［エナジーコンバーター］は色を変える効果の記録（color_effect_added の power。［エナジーコンバーター］はそのあいだに色を選ぶ決定がある）。
    # ［でんじりょく］のつけ替えは move_energy の分岐が確かめる
    if isinstance(effect, (E.TypeChangeSelfUntilTurnEnd, E.ConvertBasicEnergyColor)):
        return kind == "color_effect_added" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    # v0.96: ［ENGAGE］は使ったプレイヤーの答えの結果（hand_to_deck・hand_return_declined の power。そのあいだに決定がある）、［REASSURE］はポケモンごとの
    # remove_damage_counters（ダメージカウンターのあるアンノーンがいなければ何もない）、［OBSERVE］は相手の山札の上を見る処理（look_at_deck_top の power）、［SEARCH］は自分の
    # サイドを見る処理（look_at_card の power。そのあいだに決定がある）、［LAUGH］・［TELL］は持ち主のコイン
    if isinstance(effect, E.EachPlayerMayReturnHandThenDrawOnEntry):
        return kind in ("hand_to_deck", "hand_return_declined") and e.get("power") == key and e["player"] == player
    if isinstance(effect, E.HealAllNameGroupOnEntry):
        return not (kind == "remove_damage_counters" and (e.get("power") != key or e["player"] != player))
    if isinstance(effect, E.LookOpponentDeckTopKeepOrder):
        return kind == "look_at_deck_top" and e.get("power") == key and e["player"] == player
    if isinstance(effect, E.LookOwnPrizeCard):
        return kind == "look_at_card" and e.get("power") == key and e["player"] == player
    if isinstance(effect, (E.CoinEachPlayerShufflesOpponentDeck, E.CoinEachPlayerLooksOpponentHand)):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    # v0.97: ［INCREASE］は山札からベンチに出す処理（bench_from_deck の power。そのあいだに決定がある）、［FIND］・［JOIN］は山札から見せて手札に加える処理（reveal_from_deck の
    # power。そのあいだに決定がある）
    if isinstance(effect, E.BenchNameGroupFromDeckOnEntry):
        return kind == "bench_from_deck" and e.get("power") == key and e["player"] == player and e["pokemon_id"] == pid
    if isinstance(effect, E.SearchDeckWithBenchLettersToHand):
        return kind == "reveal_from_deck" and e.get("power") == key and e["player"] == player
    # v0.99: ［HELP］は手札を山札にもどす処理（hand_to_deck の power）か、手札が 0 枚なら山札を切る処理（shuffle の power）
    if isinstance(effect, E.ReturnHandThenDrawSameWithBenchLetters):
        return kind in ("hand_to_deck", "shuffle") and e.get("power") == key and e["player"] == player
    # v0.98: ［YIELD］・［GIVE］・［VANISH］は持ち主のコイン（［BEAR］の move_damage_counter は、その分岐が宣言との対応を確かめる）
    if isinstance(effect, (E.CoinAttachEnergyFromDeckToOwnPokemon, E.CoinReturnOtherGroupToHandOnEntry)):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    # v0.114: ［わんぱくパンチ］は持ち主のコイン、［じっとみる］は選んだ相手のベンチのポケモンへの持続する効果（persistent_effect_added の effect が PowerKey）
    if isinstance(effect, E.CoinDamageOpponentActiveThenEndTurn):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.StopOpponentBenchPowersThisTurn):
        return kind == "persistent_effect_added" and e.get("effect") == key and e["player"] == 1 - player and e.get("persistent_effect") == "bench_powers_stopped"
    # v0.118: ［じくうへんかん］は持ち主のコイン、［トランスポート］は使ったプレイヤーの 1 枚までのドロー（山札が 0 枚なら 0 枚のドロー。そのあとの決定・山札の上に置く処理は
    # hand_to_deck_top の分岐が確かめる）
    if isinstance(effect, E.CoinPutStadiumFromDiscard):
        return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == key and e["player"] == player and e.get("pokemon_id") == pid
    if isinstance(effect, E.DrawThenPutHandCardOnDeckTop):
        return kind == "draw" and e["player"] == player and len(e["cards"]) <= 1
    return False


def _power_coin_follows(state, coin: dict, e: dict) -> bool:
    """特殊能力のコイン（``coin_flip`` の ``source`` が ``power``）のすぐあとのログ ``e`` が、そのコインの結果か。v0.9 の「とうめい」は判定（evade_check）、
    v0.11 の「こんじょう」は結果（ko_prevented・ko_prevention_failed）。v0.42 の「ぼうぎょかふん」は結果（power_confusion）、ヒーリング・かおりのわなは
    「おもて」なら処理（power_heal・switch。そのあいだに決定がある）、「うら」なら何もしない（そのあとに処理がない）。"""
    effect = _power_effect(state, coin.get("effect"))
    kind = e["kind"]
    if _power_zero_record(e, coin["player"], coin.get("pokemon_id")):
        return True  # v0.304: コインの結果で選ぶカードが 0 枚になり、0 枚で続けた規約の記録
    if isinstance(effect, E.BlockOpponentHandTrainerOnHeads):
        # v0.132: ［ちえくらべ］。持ち主のコインのすぐあとに判定（trainer_reaction_check。中身と「おもて」のあとは v132_problems）
        return kind == "trainer_reaction_check" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"] \
            and e["pokemon_id"] == coin.get("pokemon_id")
    if isinstance(effect, E.DarkPulse):
        # v0.124: ［わるいはどう］。1 枚目が「おもて」なら同じ特殊能力の 2 枚目、そうでなければ（2 枚目のあとも）結果 dark_pulse
        if kind == "coin_flip":
            return coin["result"] == "heads" and e.get("source") == "power" and e.get("effect") == coin["effect"]
        return kind == "dark_pulse" and e.get("power") == coin["effect"]
    if isinstance(effect, E.SuperTransformPower):
        # v0.124: ［すごいへんしん］。「おもて」なら選んだ変身のもと（super_transform。そのあいだに決定がある）、「うら」なら、もどる（super_transform_reverted）か何もしない
        if coin["result"] == "heads":
            return kind == "super_transform" and e.get("pokemon_id") == coin.get("pokemon_id")
        return kind != "super_transform"
    if isinstance(effect, ConfuseDamageSourceOnHeads):
        return kind == "power_confusion" and e["power"] == coin["effect"] and e["result"] == coin["result"]
    if isinstance(effect, E.CoinPoisonMistUntilNextTurn):
        # v0.119: ［ポイズンミスト］。「おもて」なら、すぐあとに使ったポケモンの効果（poison_mist_added）。「うら」なら何もしない
        mine = kind == "poison_mist_added" and e.get("power") == coin["effect"]
        return (mine and e["player"] == coin["player"] and e.get("pokemon_id") == coin.get("pokemon_id")) if coin["result"] == "heads" else not mine
    if isinstance(effect, HealOwnPokemonOnHeads):
        return (kind == "power_heal" and e.get("power") == coin["effect"]) if coin["result"] == "heads" else kind != "power_heal"
    if isinstance(effect, E.CureOneActiveConditionOnHeadsFromBench):
        # v0.125: ［てだすけ］。「おもて」なら、使ったプレイヤーの対戦ポケモンの状態の回復（special_conditions_removed の effect）。「うら」なら何もしない（中身は v125_problems）
        mine = kind == "special_conditions_removed" and e.get("effect") == coin["effect"]
        return (mine and e["player"] == coin["player"]) if coin["result"] == "heads" else not mine
    if isinstance(effect, SwitchOpponentOnHeads):
        return (kind == "switch" and e.get("effect") == coin["effect"]) if coin["result"] == "heads" else not (
            kind == "switch" and e.get("effect") == coin["effect"])
    if isinstance(effect, CoinConditionOnEitherActive):
        # v0.43: 「おもて」なら相手の、「うら」なら自分の対戦ポケモンが、その特殊状態になる（ほかのねむり・マヒ・こんらんがあれば、それを消してから。p.322）
        side = coin["player"] if coin["result"] == "tails" else 1 - coin["player"]
        if kind == "special_conditions_removed":
            return e["player"] == side and e["reason"] == "replaced"
        # v0.46: その対戦ポケモンが［めんえき］で特殊状態にならない（special_condition_prevented。置きかえる前に防ぐ）
        return kind in ("special_condition", "special_condition_prevented") and e.get("effect") == coin["effect"] and e["player"] == side \
            and e["condition"] == effect.condition
    if isinstance(effect, CoinEvolveSelfFromDeck):
        # v0.44: ［うか］。「おもて」なら山札のカードを重ねる（evolve。そのあいだに決定がある）か、重ねられるカードがない（evolve_from_deck_none）。「うら」なら何もしない
        mine = kind in ("evolve", "evolve_from_deck_none") and e.get("power") == coin["effect"] and e["pokemon_id"] == coin.get("pokemon_id")
        return mine if coin["result"] == "heads" else not (kind in ("evolve", "evolve_from_deck_none") and e.get("power") == coin["effect"])
    if isinstance(effect, FailAndReturnOnAttack):
        # v0.60: ［はんこう］。同じ特殊能力の次のコインか、すべて投げたあとの判定（rebellion_check）
        if coin["number"] < coin["count"]:
            return kind == "coin_flip" and e["source"] == "power" and e["effect"] == coin["effect"] and e["number"] == coin["number"] + 1
        return kind == "rebellion_check" and e["power"] == coin["effect"]
    if isinstance(effect, DamageOnOpponentRetreat):
        # v0.61: ［おとしあな］。にげたプレイヤーのコインのすぐあとに判定（sinkhole_check）
        return kind == "sinkhole_check" and e["power"] == coin["effect"] and e["flipper"] == coin["player"] and e["result"] == coin["result"]
    if isinstance(effect, E.CountersOnOpponentRetreatWhileActive):
        # v0.117: ［CHASE］。この特殊能力を持つポケモンの持ち主のコインのすぐあとに判定（chase_check。にげたプレイヤーのコインではない）
        return kind == "chase_check" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"] \
            and e["pokemon_id"] == coin.get("pokemon_id")
    if isinstance(effect, E.ReturnToDeckOnHeadsInsteadOfKnockOut):
        # v0.117: ［ときわたり］。持ち主のコインのすぐあとに結果（time_travel）
        return kind == "time_travel" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"] \
            and e["pokemon_id"] == coin.get("pokemon_id")
    if isinstance(effect, E.CoinGroupAttackImmunityNextTurn):
        # v0.117: ［QUICKEN］。「おもて」なら使ったプレイヤーの記録（group_attack_immunity）、「うら」なら何もしない
        added = kind == "trainer_effect_added" and e.get("effect_kind") == "group_attack_immunity" and e.get("power") == coin["effect"]
        return added if coin["result"] == "heads" else not added
    if isinstance(effect, DiscardAttackerEnergyOnDamage):
        # v0.68: ［だつりょくえき］。持ち主のコインのすぐあとに判定（energy_drain_check）。「おもて」ならそのあとに決定とトラッシュ（energy_drain_discard）
        return kind == "energy_drain_check" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"]
    if isinstance(effect, BeamOnKnockOut):
        # v0.61: ［ファイナルビーム］。「おもて」ならダメージ（knock_out_power_damage）、「うら」なら knock_out_power_failed
        return kind == ("knock_out_power_damage" if coin["result"] == "heads" else "knock_out_power_failed") and e["power"] == coin["effect"]
    if isinstance(effect, SleepDamageSourceOnHeads):
        # v0.84: ［ふかふかなからだ］。持ち主のコインのすぐあとに結果（power_sleep）
        return kind == "power_sleep" and e["power"] == coin["effect"] and e["result"] == coin["result"]
    if isinstance(effect, CoinMillDeckOnEvolve):
        # v0.85: ［あばれんぼう］。「おもて」なら相手の、「うら」なら自分の山札の上から（power_discard_deck）
        side = 1 - coin["player"] if coin["result"] == "heads" else coin["player"]
        return kind == "power_discard_deck" and e["power"] == coin["effect"] and e["player"] == side and e["user"] == coin["player"]
    if isinstance(effect, CoinHealTypePokemonOnEntry):
        # v0.85: ［ハーブのかおり］。「おもて」ならポケモンごとの remove_damage_counters（「草」ポケモンにダメージカウンターがなければ何もない）。「うら」なら何もしない
        healed = kind == "remove_damage_counters" and e.get("power") == coin["effect"]
        return True if coin["result"] == "heads" else not healed
    if isinstance(effect, CoinAttachFromDeckOnEntry):
        # v0.85: ［ファイヤーブースト］。「おもて」なら山札からつける（power_attach_from_deck）か、つけずに切る（shuffle。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind in ("power_attach_from_deck", "shuffle") and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, CoinAttachFromDiscardToTypePokemon):
        # v0.85: ［ファイヤーリチャージ］。「おもて」ならトラッシュからつける（power_attach_from_discard。そのあいだに 2 つの決定がある）。「うら」なら何もしない
        mine = kind == "power_attach_from_discard" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, ReturnToDeckOnHeadsAfterDamage):
        # v0.86: ［はしりさる］。持ち主のコインのすぐあとに判定（bolt_check）。「おもて」ならそのあとに山札にもどす（return_in_play_to_deck）
        return kind == "bolt_check" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"]
    if isinstance(effect, EvolveFromDeckByAttachedEnergyColor):
        # v0.86: ［エナジーしんか］。「おもて」なら山札から重ねる（evolve）か、重ねるカードがない（evolve_from_deck_none。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind in ("evolve", "evolve_from_deck_none") and e.get("power") == coin["effect"] and e["pokemon_id"] == coin.get("pokemon_id")
        return mine if coin["result"] == "heads" else not (kind in ("evolve", "evolve_from_deck_none") and e.get("power") == coin["effect"])
    if isinstance(effect, HealThenCoinHealOnEvolve):
        # v0.86: ［タマゴうみ］。「おもて」なら 2 回目の remove_damage_counters（step 2）。「うら」なら何もしない
        mine = kind == "remove_damage_counters" and e.get("power") == coin["effect"] and e.get("step") == 2
        return mine if coin["result"] == "heads" else not (kind == "remove_damage_counters" and e.get("power") == coin["effect"])
    if isinstance(effect, E.CoinDamageBothActivesOnAttackDamage):
        # v0.87: ［ショックボム］。持ち主のコインのすぐあとに判定（shock_blast_check）。「うら」ならそのあとにお互いの対戦ポケモンへのダメージ（shock_blast_damage）
        return kind == "shock_blast_check" and e["power"] == coin["effect"] and e["player"] == coin["player"] and e["result"] == coin["result"]
    if isinstance(effect, E.CoinReviveFromDeck):
        # v0.120: ［なかまのふっかつ］・［かせきのふっかつ］。「おもて」なら山札からたねとしてあつかう進化カードを出す（bench_as_basic）か出せない（revive_none。そのあいだに決定が
        # ある。山札が 0 枚なら決定なし）。「うら」なら何もしない
        mine = kind in ("bench_as_basic", "revive_none") and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinBenchNamedFromDeck):
        # v0.87: ［マグネット］。「おもて」なら山札からベンチに出す（bench_from_deck）か出さない（bench_from_deck_declined。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind in ("bench_from_deck", "bench_from_deck_declined") and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, (CoinLookOpponentHandMayReturnTrainer, CoinPeekOpponentDeckTopMayShuffle)):
        # v0.95: ［みやぶる］は「おもて」なら相手の手札を見る（look_at_hand）、［わるぢえ］は相手の山札の一番上を見る（look_at_card）。「うら」なら何もしない
        mine = kind == ("look_at_hand" if isinstance(effect, CoinLookOpponentHandMayReturnTrainer) else "look_at_card") and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinReturnOpponentPokemonToHandOnEntry):
        # v0.87: ［やみのちから］。「おもて」なら相手の場のポケモンを手札にもどす（return_in_play_to_hand。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind == "return_in_play_to_hand" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinEachPlayerShufflesOpponentDeck):
        # v0.96: ［LAUGH］。「おもて」なら、まず使ったプレイヤーが相手の山札を切る（shuffle の power・shuffled_by）。2 回目は shuffle の分岐が確かめる。「うら」なら何もしない
        mine = kind == "shuffle" and e.get("power") == coin["effect"]
        return (mine and e["player"] == 1 - coin["player"] and e.get("shuffled_by") == coin["player"]) if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinEachPlayerLooksOpponentHand):
        # v0.96: ［TELL］。「おもて」なら、まず使ったプレイヤーが相手の手札を見る（look_at_hand の power）。2 回目は look_at_hand の分岐が確かめる。「うら」なら何もしない
        mine = kind == "look_at_hand" and e.get("power") == coin["effect"]
        return (mine and e["player"] == coin["player"]) if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinAttachEnergyFromDeckToOwnPokemon):
        # v0.98: ［YIELD］・［GIVE］。「おもて」なら山札からつける（power_attach_from_deck。そのあいだに 2 つの決定がある）。「うら」なら何もしない（山札を見ない・切らない）
        mine = kind in ("power_attach_from_deck", "shuffle") and e.get("power") == coin["effect"]
        return (kind == "power_attach_from_deck" and mine and e["player"] == coin["player"]) if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinDamageOpponentActiveThenEndTurn):
        # v0.114: ［わんぱくパンチ］。「おもて」なら相手の対戦ポケモンへの特殊能力のダメージ（power_damage）、「うら」なら何もしない（そのあと番を終える）
        mine = kind == "power_damage" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinReturnOtherGroupToHandOnEntry):
        # v0.98: ［VANISH］。「おもて」なら選んだアンノーンについているカードのトラッシュ（discard_attached_cards。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind in ("discard_attached_cards", "return_in_play_to_hand") and e.get("power") == coin["effect"]
        return (kind == "discard_attached_cards" and mine and e["player"] == coin["player"]) if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinPutStadiumFromDiscard):
        # v0.118: ［じくうへんかん］。「おもて」ならトラッシュのスタジアムを場に出す（stadium_placed の power・from_zone discard。そのあいだに決定がある）。「うら」なら何もしない
        placed = kind == "stadium_placed" and e.get("power") == coin["effect"]
        return (placed and e["player"] == coin["player"] and e.get("from_zone") == "discard") if coin["result"] == "heads" else not placed
    if isinstance(effect, E.CoinFossilAttackBonusThisTurn):
        # v0.122: ［げんしのゆめ］。「おもて」なら、すぐあとにその番だけの効果（trainer_effect_added の fossil_attack_bonus）。「うら」なら何もしない
        mine = kind == "trainer_effect_added" and e.get("effect_kind") == "fossil_attack_bonus" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, (E.CoinRecoverTrainerWithBenchLetters, E.CoinRecoverNamedFromDiscard)):
        # v0.122: ［WANT］・［かせきのみちびき］。「おもて」なら、トラッシュから手札に加える（power_recover_from_discard。そのあいだに決定がある）。「うら」なら何もしない
        mine = kind == "power_recover_from_discard" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.ChooseFossilEvolvedThenCoinDevolveAll):
        # v0.122: ［かせきか］。「おもて」なら、選んだポケモンの進化カードすべてを手札にもどす退化（devolve の power）。「うら」なら何もしない
        mine = kind == "devolve" and e.get("power") == coin["effect"]
        return mine if coin["result"] == "heads" else not mine
    if isinstance(effect, E.CoinsUntilTailsBonusToGroupAttack):
        # v0.118: ［XXXXX］（ワザの中の特殊能力のコイン）。「おもて」なら同じ特殊能力の次のコイン、「うら」ならすぐあとに数えた結果（group_attack_power_coins。「おもて」の数）
        if coin["result"] == "heads":
            return kind == "coin_flip" and e["source"] == "power" and e.get("effect") == coin["effect"] and e["number"] == coin["number"] + 1 and e["player"] == coin["player"]
        return kind == "group_attack_power_coins" and e.get("power") == coin["effect"] and e.get("heads") == coin["number"] - 1
    return kind in ("evade_check", "ko_prevented", "ko_prevention_failed")


def _returns_without_shuffle(state, effect: str) -> bool:
    """v0.38: ワザ ``effect``（ログの ``AttackKey`` の文字列）の要素の並びの、自分を山札にもどす要素が、もどしたあとに山札を切らない（あとの要素が
    山札をさがしてから切る。キョウのポッポの「でんれい」）か。"""
    card_id, _, index = effect.partition("#")
    entry = state.effects.attack_entry(card_id, int(index)) if index.isdigit() else None
    return any(type(element).__name__ == "ReturnSelfToDeck" and not element.shuffle for element in _program_of(None if entry is None else entry.effect))


def _benches_any_from_deck(state, effect: str) -> bool:
    """v0.40: ワザ ``effect`` の要素の並びに、山札から好きなだけベンチに出す要素（キョウのズバットの「むれでおそう」。``BenchFromDeckAny``）があるか。そのワザの
    ``bench_from_deck`` は 1 回のワザに何回もあり、出したあと 1 回だけ山札を切る。"""
    card_id, _, index = str(effect).partition("#")
    entry = state.effects.attack_entry(card_id, int(index)) if index.isdigit() else None
    return any(type(element).__name__ == "BenchFromDeckAny" for element in _program_of(None if entry is None else entry.effect))


def _damage_element_limits(effect) -> tuple[int, int]:
    """v0.40: 登録した実装の要素の並びの、相手の対戦ポケモン・自分へのダメージの要素の数（1 回のワザで同じポケモンが受けるダメージの要素の上限。わるいマタドガスの
    「みんなでばくはつ」は相手の対戦ポケモンに 2 つ）。並びのない実装は 1 つずつ。"""
    program = _program_of(effect)
    opponent = sum(1 for element in program if isinstance(element, Damage) and element.target == "opponent_active")
    own = sum(1 for element in program if isinstance(element, Damage) and element.target == "self")
    # v0.89: 選んだ個体へのダメージ（``TargetDamage``）は、選べる範囲に相手の対戦ポケモン・ワザを使ったポケモン自身があれば、そのダメージの要素に数える
    for element in program:
        if isinstance(element, TargetDamage) and element.scope == TARGET_IN_PLAY:
            opponent += element.side in (TARGET_SIDE_OPPONENT, TARGET_SIDE_BOTH)
            own += element.side in (TARGET_SIDE_OWN, TARGET_SIDE_BOTH)
    return max(opponent, 1), max(own, 1)


def _program_of(effect) -> tuple:
    """登録した実装の、解決の基盤の要素の並び（v0.31。対応表にない実装は空）。"""
    builder = None if effect is None else BUILDERS.get(type(effect))
    return () if builder is None else tuple(builder(effect))


def _is_discarding(element) -> bool:
    """ワザを使ったポケモンのエネルギーカードをトラッシュしうる要素か（v0.31）。v0.42 のエネループ（``ReturnOwnEnergyToHand``。トラッシュの要素と同じ選び方で、
    行き先が手札。ログ ``return_energy_to_hand``）はトラッシュしない。"""
    return isinstance(element, DISCARDING_ELEMENTS) and not isinstance(element, ReturnOwnEnergyToHand)


def _discard_elements(program) -> list:
    """要素の並びのうち、ワザを使ったポケモンのエネルギーカードをトラッシュしうる要素（v0.31）。"""
    return [element for element in program if _is_discarding(element)]


def _discard_position(program) -> str | None:
    """トラッシュの要素が、相手へのダメージの要素より前（``"before"``）か、あと（``"after"``）か（v0.31。どちらもなければ None）。"""
    discards = [i for i, element in enumerate(program) if _is_discarding(element)]
    damages = [i for i, element in enumerate(program) if isinstance(element, Damage) and element.target != "self"]
    if not discards or not damages:
        return None
    return "before" if discards[0] < damages[0] else "after"


def _discard_energy_window_problems(state, effect, window: Counter, *, log_ended: bool) -> list[str]:
    """ワザ 1 回のエネルギーのトラッシュ（``discard_energy``）の数が、登録した実装と合うか（v0.30。v0.31 から要素の並びで確かめる）。"""
    discarded = window["discard_energy"]
    if isinstance(effect, DiscardEnergyAndRemoveAllCounters):
        if discarded != window["remove_all_damage_counters"]:
            return ["1 回のワザで、エネルギーのトラッシュとダメージカウンターをすべてとりのぞく処理の数が違う（じこさいせい）"]
        return []
    if isinstance(effect, DiscardEnergyThenDamage):
        if window["confusion_damage"] or window["discard_energy_failed"] or window["attack_failed:baby_rule"]:
            # こんらんで「うら」なら、もとのワザの要素はない（p.309 の手順 5）。v0.82: 相手のワザとして使い、トラッシュできなかった（v0.31 から起こりうる。ログ
            # discard_energy_failed。この確かめが数えていなかった）
            expected = {0}
        elif log_ended and state.decision is not None and state.decision.kind == DISCARD_ENERGY:
            expected = {0}  # トラッシュするカードを選ぶ決定を待っている（最後のワザ）
        else:
            expected = {1}
        if discarded not in expected:
            return [f"1 回のワザ（{effect.implementation_id}）で、エネルギーのトラッシュが {discarded} 回（{sorted(expected)} のはず）"]
        return []
    if isinstance(effect, (E.HealAllThenRegressToBasic, E.DamageThenMoveAllEnergyToTypeBenchThenSwitch)):
        return []  # v0.116: さいせい（ついているエネルギーカードすべて）・バトンタッチ（受けない控えのかわりのトラッシュ）。枚数は v116_problems が確かめる
    elements = _discard_elements(_program_of(effect))
    if not elements:
        if discarded:
            return [f"エネルギーをトラッシュしないワザ（{type(effect).__name__}）で、エネルギーのトラッシュが {discarded} 回"]
        return []
    # v0.117: 「うら」の数のトラッシュ（メガフレイム。``tails_of``）も「おもて」の数（``heads_of``）と同じく数が決まらない（枚数は v117_close がコインと照らす）
    exact = [element for element in elements if isinstance(element, DiscardOwnEnergy) and isinstance(element.count, int) and element.gate is None
             and element.local_coin is None and element.heads_of is None and element.tails_of is None and not element.any_number]
    interrupted = (window["confusion_damage"] or window["attack_failed"] or window["discard_energy_failed"] or window["effect_skipped"]
                   or (log_ended and state.decision is not None and state.decision.resume == "attack"))
    if len(exact) == len(elements) and not interrupted and discarded != sum(element.count for element in exact):
        return [f"1 回のワザ（{type(effect).__name__}）で、エネルギーのトラッシュが {discarded} 回（{sum(e.count for e in exact)} のはず）"]
    return []


def _persistent_effect_live(state, event) -> bool:
    """v0.84: ログの ``event`` の時点で、同じポケモンに同じ種類の持続する効果がある（``persistent_effect_added`` があり、そのあとに ``persistent_effect_removed`` がない）か。"""
    live = False
    for e in state.log:
        if e == event:  # 監査はログの写しを読むので、同じ内容のイベントで比べる
            return live
        if e.get("pokemon_id") == event["pokemon_id"] and e.get("persistent_effect") == event["persistent_effect"]:
            if e["kind"] == "persistent_effect_added":
                live = True
            elif e["kind"] == "persistent_effect_removed":
                live = False
    return False


def _trainer_coins_since_play(state, event) -> list[dict]:
    """v0.121: ログの ``event`` の前の、同じトレーナー（``trainer_card``）の最後の ``play_trainer`` からあとの、そのトレーナーのコイン（ボロのつりざおの 2 枚）。"""
    index = next(i for i, e in enumerate(state.log) if e is event or e == event)
    start = max((i for i, e in enumerate(state.log[:index]) if e["kind"] == "play_trainer" and e["card"] == event["trainer_card"]), default=index)
    return [e for e in state.log[start:index] if e["kind"] == "coin_flip" and e.get("source") == "trainer" and e.get("card") == event["trainer_card"]]


def _retaken_without_return(log: list[dict]) -> list[int]:
    """v0.143: 2 回取ったサイドのカードのうち、2 回の取得のあいだに、そのカードがサイドにもどりうるログがないもの。山札の上とサイドを入れかえる特殊能力（``swap_prize_with_deck_top``。
    入れかえたカードの uid は秘密なので書かない）は、前に取って山札にもどったカードを、その持ち主のサイドに置きうる（v0.143 の続行側の計測で、化石の手札の切り直しのあとの対戦で
    初めて起こった。同じカードの 2 回目の取得として数えない）。カスミのわがまま（``swap_prize_with_hand``）は呼ぶ側が取り除く（v0.57）。"""
    taken: dict[int, tuple[int, int]] = {}  # カード → (取ったプレイヤー, 取ったログの位置)
    found = []
    for i, e in enumerate(log):
        if e["kind"] not in ("take_prize", "trainer_take_prize"):
            continue
        card = e["card"]
        if card in taken:
            player, at = taken[card]
            if not any(x["kind"] == "swap_prize_with_deck_top" and x.get("player") == player for x in log[at + 1:i]):
                found.append(card)
        taken[card] = (e["player"], i)
    return found


def log_problems(state) -> list[str]:
    """``new_game`` から進めた対戦のログと状態の整合の問題（なければ空）。"""
    log = [dict(e) for e in state.log]
    problems: list[str] = []

    # 1. 番は増えていき、番の始まりは 1 つずつ交互（p.309）
    turns = [e["turn"] for e in log]
    if turns != sorted(turns):
        problems.append("ログの番が増えていく順になっていない")
    starts = [e for e in log if e["kind"] == "turn_start"]
    janken = next((e for e in log if e["kind"] == "janken"), None)
    for index, event in enumerate(starts):
        expected_player = None if janken is None else (janken["first_player"] + index) % 2
        if event["turn"] != index + 1 or event["player"] != expected_player:
            problems.append(f"{index + 1} 回目の番の始まりが {event['turn']} 番・プレイヤー {event['player']}")
            break

    # 2. 番ごと: 番と番のあいだに turn_end → pokemon_check が 1 回ずつ。ワザ・ワザを使わずに終える は合わせて 1 回まで
    per_turn: dict[int, list[str]] = {}
    for e in log:
        per_turn.setdefault(e["turn"], []).append(e["kind"])
    last_turn = starts[-1]["turn"] if starts else 0
    for turn, kinds in per_turn.items():
        if turn == 0:
            continue
        marks = [k for k in kinds if k in ("turn_end", "pokemon_check")]
        if turn < last_turn and marks != ["turn_end", "pokemon_check"]:
            problems.append(f"{turn} 番の番の終わり・ポケモンチェックが {marks}")
        if turn == last_turn and marks not in ([], ["turn_end", "pokemon_check"]):
            problems.append(f"最後の {turn} 番の番の終わり・ポケモンチェックが {marks}")
        ends = kinds.count("attack") + kinds.count("end_turn_without_attack") + kinds.count("trainer_turn_end")  # v0.56: ロケット団員の「うら」でも番が終わる
        if ends > 1:
            problems.append(f"{turn} 番にワザ・番を終える操作が {ends} 回")

    # 3. ワザ 1 回の要素: 同じポケモンへのダメージの要素は 1 回（相手の対戦ポケモン・自分）。こんらんしたらワザの要素はない
    window = None
    attack_event: dict | None = None
    window_effect = None  # v0.31: 今のワザの登録の実装（相手のワザを自分のワザとして使ったら、そのワザの実装）
    regressed_cards: set[int] = set()  # v0.116: 今のワザで退化したあとの、ワザを使ったポケモンのいちばん上のカード（さいせい）
    attack_events: list[dict] = []  # v0.307: 今のワザの宣言からのログ（_transform_any_color。今の出来事もふくむ）
    for e in log + [{"kind": "turn_end", "turn": None}]:
        kind = e["kind"]
        attack_events.append(e)
        if kind == "attack":
            attack_events = []
            window = Counter()
            attack_event = e
            window_effect = _attack_effect_of(state, e)
            regressed_cards = set()
            continue
        if window is None:
            continue
        if kind in ("turn_end", "game_end", "halted"):
            problems.extend(_discard_energy_window_problems(state, window_effect, window, log_ended=e["turn"] is None))
            opponent_limit, own_limit = _damage_element_limits(window_effect)  # v0.40: みんなでばくはつは相手の対戦ポケモンに 2 つ
            if window["damage:opponent"] + window["prevented:opponent_active"] > opponent_limit or window["damage:self"] + window["prevented:self"] > own_limit:
                problems.append(f"1 回のワザで同じポケモンへのダメージの要素が、登録の要素の数より多い {dict(window)}")
            if any(count > 1 for key, count in window.items() if key.startswith("damage:bench:") or key.startswith("prevented:bench:")):
                problems.append(f"1 回のワザで同じ控えポケモンへのダメージの要素が 2 回以上 {dict(window)}")
            if window["confusion_damage"] and (window["damage:opponent"] or window["damage:self"] or window["prevented:opponent_active"]):
                problems.append("こんらんしたワザに、もとのワザのダメージの要素がある")
            if window["attack_failed:attack_check"] and (window["confusion_check"] or window["damage:opponent"] or window["damage:self"]
                                                          or window["prevented:opponent_active"] or window["persistent_effect_added"]
                                                          or window["special_condition"] or window["evade_check"]):
                problems.append(f"手順 4 のコインで失敗したワザに、こんらんのコイン・ワザの要素がある {dict(window)}")  # v0.36
            # v0.86: ほのおのまもり（DamageThenProtectOwnBench）は、自分の控えポケモン全員に 1 つずつ（下で確かめる）
            protects_bench = isinstance(window_effect, DamageThenProtectOwnBench)
            # v0.92: こわいかお（CoinAttackAndRetreatLock）は、「おもて」なら同じポケモンに使えなくなる効果とにげられなくなる効果の 2 つ（種類の違う 2 つ。下の鍵で確かめる）
            # v0.93: かぶりつく（DamageThenRetreatLockAndAttackCoinCheck）も、にげられなくなる効果と手順 4 のコインの効果の 2 つ（受けないなら 0）
            # v0.122: ドリルダイブ（DamageThenSelfCannotAttackOrRetreat）も、自分の次の自分の番のワザとにげるの禁止の 2 つ（このワザで HP 以上なら 0）
            two_locks = isinstance(window_effect, (CoinAttackAndRetreatLock, DamageThenRetreatLockAndAttackCoinCheck, E.DamageThenSelfCannotAttackOrRetreat))
            # v0.313（docs/audit-texture-magic-v0.313.md）: テクスチャーマジック（ChangeWeaknessAndResistanceOptional。v0.88）は、相手の弱点 → 自分の抵抗力の 2 つまで（どちらも
            # 「変えてよい」なので、0〜2 つ。種類ごとに 1 回）
            changes_both = isinstance(window_effect, E.ChangeWeaknessAndResistanceOptional)
            if changes_both:
                added = [(x.get("persistent_effect"), x["player"]) for x in attack_events if x["kind"] == "persistent_effect_added"]
                full = [("weakness_change", 1 - attack_event["player"]), ("resistance_change", attack_event["player"])]
                if added not in ([], full[:1], full[1:], full):
                    problems.append(f"1 回のテクスチャーマジックの効果 {added} が、相手の弱点 → 自分の抵抗力の 1 回ずつまでではない")
            if two_locks and window["persistent_effect_added"] not in (0, 2):
                problems.append(f"1 回のワザで 2 つの禁止を与えるワザの効果が {window['persistent_effect_added']} 回（与えるなら 2 つ、与えないなら 0）")
            if protects_bench and window["persistent_effect_added"] > 5:
                problems.append(f"1 回のワザでほのおのまもりの効果が {window['persistent_effect_added']} 回（控えポケモンの数より多い）")
            for once in ("forced_switch", "drain_heal", "confusion_check", "confusion_damage", *(() if protects_bench or two_locks or changes_both else ("persistent_effect_added",)),
                         "remove_all_damage_counters", "recover_energy", "drain_heal_skipped",
                         # v0.31
                         "copy_attack", "attack_failed", "recover_trainer", "attach_energy_from_discard", "destiny_bond",
                         # v0.36
                         "attack_check",
                         # v0.52: つれさる（ReturnBothActivesToDeck）は自分と相手で 2 回まで（下で確かめる）
                         *(() if getattr(window_effect, "returns_both_actives", False) else ("return_in_play_to_deck",)),
                         # v0.38
                         "discard_attached_cards",
                         # v0.41（v0.48 のダメージぞうふくは、相手の場のポケモンごとに 1 回。下で確かめる）
                         *(() if isinstance(window_effect, PlaceCountersOnDamagedOpponentPokemon) else ("place_damage_counters",)), "swap_damage_counters",
                         # v0.42（v0.120 のしんかのほうしは、選んだポケモンごとに 1 回。v120_problems で確かめる）
                         "return_energy_to_hand", *(() if isinstance(window_effect, (E.EvolveChosenNamedFromDeck, EachPlayerEvolutionSong)) else ("evolve", "evolve_from_deck_none")),
                         "switch_declined", "power_confusion",
                         "power_confusion_skipped",
                         # v0.46
                         "attach_energy_from_hand",
                         # v0.51
                         "bench_from_discard", "bench_from_discard_none"):
                if window[once] > 1:
                    problems.append(f"1 回のワザで {once} が {window[once]} 回")
            if isinstance(window_effect, EachPlayerEvolutionSong):
                # v0.311（docs/audit-evolution-song-v0.311.md）: しんかのうたは、おたがいのプレイヤーが 1 回ずつ（ワザを使ったプレイヤー → 相手。v0.84）。進化させた・進化カードが
                # なかった・選ばなかったのどれか 1 つ（決定を待ったまま終わったときは、途中まで）
                song = [x["player"] for x in attack_events if x["kind"] in ("evolve", "evolve_from_deck_none", "each_player_declined") and x.get("effect")]
                if song != [attack_event["player"], 1 - attack_event["player"]][:len(song)]:
                    problems.append(f"1 回のしんかのうたで進化の処理をしたプレイヤー {song} が、ワザを使ったプレイヤー → 相手の 1 回ずつではない")
            if any(count > 1 for key, count in window.items() if key.startswith("place_damage_counters:")):
                problems.append(f"1 回のワザで同じポケモンにダメージカウンターをのせる処理が 2 回以上 {dict(window)}")  # v0.48: ダメージぞうふく
            if any(count > 1 for key, count in window.items() if key.startswith("attack_heal:")):
                # v0.31・v0.41: ワザでダメージカウンターをとりのぞくのは、ポケモンごとに 1 回（v0.41 から、複数のポケモンからとりのぞくワザがある）
                problems.append(f"1 回のワザで同じポケモンからダメージカウンターをとりのぞく処理が 2 回以上 {dict(window)}")
            if window["return_in_play_to_deck"] > 2:
                problems.append(f"1 回のワザで山札にもどす処理が {window['return_in_play_to_deck']} 回")  # v0.52: つれさるでも自分と相手の 2 回まで
            if window["attack_energy_from_deck"] > (window_effect.max_cards if isinstance(window_effect, CoinAttachEnergyFromDeckToSelf)
                                                     else 6 if isinstance(window_effect, AttachFromDeckUpToNamedCount)
                                                     else window_effect.coins if isinstance(window_effect, E.DamageThenCoinsAttachTypedEnergyFromDeck)
                                                     else window_effect.cards if isinstance(window_effect, E.SelfCountersThenAttachBasicEnergyFromDeck) else 1):  # v0.116: はらだいこ
                # v0.41。v0.75: しおまねきは最大 3 枚（1 枚に 1 つの attach_energy_from_deck）
                problems.append("1 回のワザで山札からエネルギーをつける処理（attach_energy_from_deck・attach_energy_from_deck_none）が多すぎる")
            if isinstance(window_effect, ReturnHandThenRevealBasicEnergy):
                # v0.44: てじなは、もどした枚数と同じ枚数を 1 枚ずつ見せる（山札の基本エネルギーカードがなければ reveal_from_deck_none が 1 回。もどさなければどちらもない）
                # （決定を待ったまま対戦が終わったときは、見せる前のことがあるので 0 も許す）
                if window["hand_to_deck"] > 1 or (window["reveal_from_deck_none"] and window["reveal_from_deck"]) or window["reveal_from_deck_none"] > 1 \
                        or window["reveal_from_deck"] not in (0, window["hand_to_deck_cards"]) \
                        or (window["reveal_from_deck"] or window["reveal_from_deck_none"]) and not window["hand_to_deck"]:
                    problems.append(f"てじなで、山札にもどした枚数と見せて手札に加えた枚数・回数が合わない {dict(window)}")
            elif isinstance(window_effect, RevealNamedPokemonFromDeckAny):
                # v0.75: くらげのむれは好きなだけ見せる（reveal_from_deck が何回もあり、reveal_from_deck_none・reveal_from_deck_declined とはいっしょにない）
                if (window["reveal_from_deck_none"] + window["reveal_from_deck_declined"]) and window["reveal_from_deck"] \
                        or window["reveal_from_deck_none"] + window["reveal_from_deck_declined"] > 1:
                    problems.append(f"くらげのむれで、見せて手札に加えた処理の回数が合わない {dict(window)}")
            elif isinstance(window_effect, EachPlayerLookTopTakeBasicEnergy):
                # v0.83: みずかき。おたがいのプレイヤーが、それぞれ見た中の基本エネルギーカードを好きなだけ見せて手札に加える（見せない回は deck_top_take_declined）
                if window["reveal_from_deck_none"]:
                    problems.append(f"みずかきで、見せて手札に加えた処理の回数が合わない {dict(window)}")
            elif isinstance(window_effect, E.CoinsPerPokemonInPlaySearchBasicEnergy):
                # v0.113: みんなでおどるは「おもて」の数以下を 1 枚ずつ見せる（reveal_from_deck が何回もあり、0 枚なら reveal_from_deck_declined が 1 回。枚数は v113_problems が確かめる）
                if window["reveal_from_deck_none"] or (window["reveal_from_deck_declined"] and window["reveal_from_deck"]) or window["reveal_from_deck_declined"] > 1:
                    problems.append(f"みんなでおどるで、見せて手札に加えた処理の回数が合わない {dict(window)}")
            elif window["reveal_from_deck"] + window["reveal_from_deck_none"] > 1:
                problems.append("1 回のワザで山札から見せて手札に加える処理（reveal_from_deck・reveal_from_deck_none）が 2 回以上")  # v0.38
            if window["bench_from_deck"] + window["bench_from_deck_none"] > 1 and not (
                    attack_event is not None and _benches_any_from_deck(state, f"{_attack_card_id(state, attack_event)}#{attack_event['attack_index']}")
                    and not window["bench_from_deck_none"]):
                # v0.40: むれでおそうは好きなだけ出す（bench_from_deck が何回もあり、bench_from_deck_none はない）
                problems.append("1 回のワザで山札からベンチに出す処理（bench_from_deck・bench_from_deck_none）が 2 回以上")  # v0.32
            if window["forced_switch"] + window["forced_switch_skipped"] > 1:
                problems.append("1 回のワザで入れ替えの結果が 2 回以上")
            if window["counterattack"] + window["counterattack_skipped"] > 1:
                problems.append(f"1 回のワザで「はんげき」が {window['counterattack'] + window['counterattack_skipped']} 回（今の対応カードでは 1 回まで）")
            if window["drain_heal"] + window["drain_heal_skipped"] + window["drain_heal_declined"] > 1:  # v0.72: 取りのぞかなかった（きゅうけつの「取りのぞいてよい」）
                problems.append("1 回のワザで回復の結果が 2 回以上")
            # v0.11: 「こんじょう」を使うかの決定はワザ 1 回につき 1 回まで（今の対応カードでは、ワザのダメージを受ける相手のポケモンは 1 匹）。
            # 宣言 1 回につき結果（ko_prevented・ko_prevention_failed）が 1 回
            if window["ko_prevention_declined"] + window["ko_prevention_declared"] > 1:
                problems.append(f"1 回のワザで「こんじょう」を使うかの決定が {window['ko_prevention_declined'] + window['ko_prevention_declared']} 回（G14・G40）")
            if window["ko_prevented"] + window["ko_prevention_failed"] != window["ko_prevention_declared"]:
                problems.append("1 回のワザで「こんじょう」の宣言と結果（ko_prevented・ko_prevention_failed）の数が違う")
            # v0.12: 「ほのおのかべ」はワザ 1 回につき 1 回まで（ダメージを受ける相手のポケモンは 1 匹。W25）。そのダメージの要素も 1 回まで
            if window["retaliation"] + window["retaliation_skipped"] > 1 or window["damage:retaliation"] > window["retaliation"]:
                problems.append(f"1 回のワザで「ほのおのかべ」・「こうらがえし」が {window['retaliation'] + window['retaliation_skipped']} 回・そのダメージが {window['damage:retaliation']} 回")
            if window["post_knockout_power_declined"] + window["post_knockout_power_declared"] > 1 + window["tr35:cards"]:
                # v0.284: 順番を持ち主が選ぶ規約（TR35）の記録があれば、そのカードの数まで（記録の形は s2a_problems の 36）
                problems.append("1 回のワザのあとで「ふしちょう」を使うかの答えが 2 回以上")
            window = None
            continue
        if kind in ("pokemon_power", "move_energy", "power_attach_energy", "move_damage_counter"):
            # v0.5: ワザを使ったら番は終わる（p.309）ので、ワザのあと（番の終わりまで）に特殊能力の使用はない（v0.6 のあまごい・
            # v0.7 のダメージスワップも）
            problems.append(f"{e['turn']} 番のワザのあとに特殊能力の使用（{kind}）がある")
        if kind == "devolve" and attack_event is not None and e.get("from_card") == attack_event["pokemon"]:
            regressed_cards.add(e["to_card"])  # v0.116: ワザを使ったポケモンが同じワザで退化した（さいせい）
        if kind == "copy_attack":
            # v0.31: 相手のワザを自分のワザとして使った。このあとの要素は、そのワザの登録の実装で確かめる
            window_effect = state.effects.attack_entry(*_attack_key(e["copied"])).effect if state.effects.attack_entry(*_attack_key(e["copied"])) else None
        if kind == "discard_energy":
            # v0.30: エネルギーをトラッシュしてダメージを与えるワザは、トラッシュしてからダメージの要素を処理する（RUL-ENERGY-DISCARD-ATTACKS の
            # 最新の説明の順番）。トラッシュしたのは、ワザを使ったポケモンについていた、登録のタイプの基本エネルギーカード。v0.31 から、トラッシュの
            # 要素とダメージの要素の順番・トラッシュするタイプを、登録の要素の並びで確かめる
            effect = window_effect
            program = _program_of(effect)
            damaged = (window["damage:opponent"] + window["damage:self"] + window["prevented:opponent_active"] + window["prevented:self"]
                       + window["evade_check"])
            position = "before" if isinstance(effect, DiscardEnergyThenDamage) else _discard_position(program)
            if position == "before" and damaged:
                problems.append(f"{e['turn']} 番のワザのエネルギーのトラッシュが、そのワザのダメージの要素のあと")
            if position == "after" and not (window["damage:opponent"] + window["prevented:opponent_active"] + window["attack_evaded"]):
                problems.append(f"{e['turn']} 番のワザのエネルギーのトラッシュが、そのワザの相手へのダメージの要素より前")
            bench_discard = ((isinstance(effect, OptionalDiscardEnergyBonusDamage) and effect.include_bench or isinstance(effect, E.DiscardFieldEnergyThenCoinsDamage))
                             and e["player"] == attack_event["player"]
                             and e.get("attacker_pokemon_id") is not None)  # v0.82: ファイヤーバーンの控えのカード（ワザを使ったポケモンの番号を書く）。v0.113: ファイヤーラッシュも
            # v0.116: さいせいは「たねポケモン」にもどってからトラッシュする（ログの pokemon は、同じワザの退化のあとのいちばん上のカード）
            regressed = isinstance(effect, E.HealAllThenRegressToBasic) and e["player"] == attack_event["player"] and e["pokemon"] in regressed_cards
            if (e["player"], e["pokemon"]) != (attack_event["player"], attack_event["pokemon"]) and not bench_discard and not regressed:
                problems.append(f"{e['turn']} 番のワザのエネルギーのトラッシュが、ワザを使ったポケモンのものでない")
            elements = _discard_elements(program)
            types = {getattr(element, "energy_type", None) for element in elements} if elements else {getattr(effect, "energy_type", None)}
            if isinstance(effect, E.DamageThenMoveAllEnergyToTypeBenchThenSwitch):
                types = {None}  # v0.116: バトンタッチで受けない控えのかわりにトラッシュしたカード（すべてのエネルギーカード。「草」は選ぶ控えのタイプ）
            definition = state.printed_def(e["energy"])
            if None in types:
                if definition.category != "energy":
                    problems.append(f"{e['turn']} 番のワザでトラッシュしたカード {e['energy']} が、エネルギーカードでない")
            elif isinstance(effect, E.DiscardTypeEnergyCardForBonus):
                # v0.306（docs/audit-dark-fire-card-v0.306.md）: じごくのほのお（v0.121）の「「悪」エネルギーカード」は、カードとしての種類・タイプで読む。基本エネルギーカードは
                # 印刷のタイプ、特殊エネルギーカードは出すエネルギーがどれもその 1 色のもの（悪エネルギー）。カードの名前では決めない
                typed = definition.is_basic_energy and definition.provides in types or definition.is_special_energy and all(
                    unit == frozenset({effect.energy_type}) for unit in state.effects.energy_effect(definition).units())
                if not typed:
                    problems.append(f"{e['turn']} 番のじごくのほのおでトラッシュしたカード {e['energy']} が、カードとしてのタイプが {effect.energy_type.ja} のエネルギーカードでない")
            elif not definition.is_basic_energy or definition.provides not in types and not _transform_any_color(attack_events, e, types):
                problems.append(f"{e['turn']} 番のワザでトラッシュしたカード {e['energy']} が、登録のタイプ {types} の基本エネルギーカードでない")
        if kind == "damage":
            if e.get("target") in ("opponent_bench", "self_bench"):
                window[f"damage:bench:{e['pokemon_id']}"] += 1  # v0.31: 控えポケモンへのダメージ（v0.33 から自分の控えも）
            else:
                window["damage:retaliation" if e.get("retaliation") else "damage:self" if e.get("target") == "self" else "damage:opponent"] += 1
        elif kind == "damage_prevented":
            if e.get("retaliation"):
                window["prevented:retaliation"] += 1  # v0.103: 返す効果のダメージを無効にした（［ニュートラルシールド］。ワザのダメージの要素の数に入れない）
            elif e["target"] in ("opponent_bench", "self_bench"):
                window[f"prevented:bench:{e['pokemon_id']}"] += 1
            else:
                window[f"prevented:{e['target']}"] += 1
        else:
            window[kind] += 1
            if kind == "convention_applied" and e.get("convention") in TR35_RULES:
                window["tr35:cards"] += len(e.get("cards") or ()) - 1
            if kind == "attack_failed" and e.get("reason") == "attack_check":
                window["attack_failed:attack_check"] += 1  # v0.36
            if kind == "attack_failed" and e.get("reason") == "baby_rule":
                window["attack_failed:baby_rule"] += 1  # v0.114: ベイビィポケモンのルールのコインの「うら」（説明の処理の前の失敗）
            if kind == "attack_heal":
                window[f"attack_heal:{e['pokemon_id']}"] += 1  # v0.41
            if kind == "place_damage_counters":
                window[f"place_damage_counters:{e['pokemon_id']}"] += 1  # v0.48
            if kind == "hand_to_deck":
                window["hand_to_deck_cards"] += len(e["cards"])  # v0.44: てじな・ラッキーたまごで山札にもどした枚数
            if kind in ("attach_energy_from_deck", "attach_energy_from_deck_none"):
                window["attack_energy_from_deck"] += 1  # v0.41

    # 4. ログからの組み立て直し: 場のポケモンの番号・ダメージ・エネルギー・トラッシュ・サイド
    ids: dict[int, int] = {}  # いちばん上のカードの uid → 場のポケモンの番号
    next_id = 1
    damage: Counter = Counter()
    energy: dict[int, list[int]] = {}
    in_play: set[int] = set()
    discard: dict[int, list[int]] = {0: [], 1: []}
    prizes_taken: Counter = Counter()
    taken_cards: list[int] = []
    trainer_prizes = [0, 0]  # v0.56: トレーナーの効果（マチスの交渉）で取ったサイドの数（きぜつで取ったサイド prizes_taken とは別に数える）
    knocked: Counter = Counter()
    evolve_turns: dict[int, list[int]] = {}
    devolve_turns: dict[int, list[int]] = {}  # v0.50: 場のポケモンの番号 → 退化した番（ログの順）
    trainer_damaged: set[tuple[int, int]] = set()  # v0.61: バトル場は穴だらけ!でダメージを受けた (場のポケモンの番号, 番)（timing trainer のきぜつの確かめ）
    power_devolved: set[tuple[int, int]] = set()  # v0.122: 特殊能力（［かせきか］）で退化した (場のポケモンの番号, 番)。そのあとの特殊能力の処理のきぜつ（timing power）
    trainer_devolved: set[tuple[int, int]] = set()  # v0.50: トレーナー（退化スプレー）で退化した (場のポケモンの番号, 番)（timing trainer のきぜつの確かめ）
    permitted: set[tuple[int, int]] = set()  # v0.44: トレーナー「サカキ」の許可（場のポケモンの番号, 番）
    once_used: set[tuple[int, int, int]] = set()  # v0.44: 場に出てから 1 度しか使えないワザの記録（場のポケモンの番号, カードの uid, ワザの位置）
    added: dict[tuple, int] = {}
    removed: Counter = Counter()

    pokemon_owner: dict[int, int] = {}  # 場のポケモンの番号 → 持ち主（v0.5。エネルギーの移動は自分の場のポケモンのあいだだけ）
    top: dict[int, int] = {}  # 場のポケモンの番号 → いちばん上のカードの uid（v0.6。つける先のタイプを見る）
    baby_evolved: set[int] = set()  # v0.114: ベイビィポケモンから進化した（いちばん下がベイビィポケモンカードで、上にカードがある）場のポケモンの番号
    ko_batch_hp: dict[int, int] = {}  # v0.114: 同時のきぜつのまとまりの最初のログの時点の、場のポケモンの今の姿の HP
    turn_player: int | None = None  # 今の番のプレイヤー（最後の turn_start）
    hand: dict[int, list[int]] = {0: [], 1: []}  # 手札（v0.6。引いた・取ったサイド → 場に出した・つけた・使った）
    # v0.23: 使っている最中のトレーナーの使うための条件でトラッシュした手札（discard_from_hand から discard_trainer まで）
    trainer_discarded: dict[int, tuple[int, ...]] = {0: (), 1: ()}
    using_trainer: dict[int, int | None] = {0: None, 1: None}  # v0.25: 使っている最中のトレーナー（play_trainer から discard_trainer まで）
    egg_looked: dict[int, bool] = {}  # v0.120: たまごの化石を使っている最中に、使ったプレイヤーが山札を見たか（見た場合だけ山札を切る）
    empty_decks: dict[int, int] = {}  # v0.318: あたためるで山札を切らなかったので、山札が 0 枚のはずのプレイヤー → その番
    promoted_now: int | None = None  # v0.319: きぜつのあとの交代で今出たポケモンの番号
    howl_milled: dict[int, tuple[str, set[int]]] = {}  # v0.86: ［おたけび］で今トラッシュしたカード（プレイヤーごと。power_attach_from_discard で確かめる）
    outer_trainers: dict[int, list] = {}  # v0.58: 内側のカードを使っている間の外側のトレーナー（サイキックコントロール。プレイヤーごとに積む）
    attached_this_turn = 0  # この番の、手札からつける通常の操作（attach_energy）でつけた枚数（v0.6。v0.59 からカツラの 2 枚を 2 と数える）
    blaine_turns: set[int] = set()  # v0.59: カツラの効果で 2 枚をいっしょにつけた番
    converted_units: dict[int, int] = {}  # v0.59: ［エネエネ］でエネルギーとしてついたカード → 出すエネルギーの個数（ログ energy_conversion）
    pending_conversion: dict[int, tuple[int, int]] = {}  # v0.59: ［エネエネ］できぜつし、まだエネルギーとしてついていないカード → (持ち主, きぜつしたポケモンの番号)
    power_attached_this_turn = 0  # この番の、特殊能力で手札からつけた数（power_attach_energy。v0.6）
    exclusive: dict[int, str] = {}  # 場のポケモンの番号 → ねむり・マヒ・こんらんのどれか（v0.8。かがくへんかガスがはたらいているかを見る）
    poisoned: dict[int, int] = {}  # 場のポケモンの番号 → どくで受けるダメージ（v0.34。特殊などく（どくどく）は 20）
    replaced: dict[int, str] = {}  # 特殊状態が置きかわる直前の、ねむり・マヒ・こんらん（v0.9。置きかえたワザの効果を受けた時点の状態）
    attack_window: dict | None = None  # 今の番のワザ（attack から番の終わりまで。v0.9）: 使ったプレイヤー・ポケモン・ワザ・受けるかの判定
    expect: tuple | None = None  # 直前の evade_check のすぐあとに続くはずの処理（場のポケモンの番号, 要素, 受けるか。v0.9）
    previous: dict | None = None  # 1 つ前のイベント（v0.9。evade_check の直前のコイン）
    # v0.12: ログから組み立てた、今ある持続する効果（(場のポケモンの番号, 与えた番, 種類) → 種類・はたらく番・ワザ）。v0.92 から鍵に種類を加えた（こわいかおは
    # 1 回のワザで同じポケモンに、使えなくなる効果とにげられなくなる効果の 2 つを与える）
    alive: dict[tuple[int, int, str], dict] = {}
    # v0.12: 直前のきぜつで「ふしちょう」を使えた・使えなかったカード（答えを待つもの）と、その答えのあとの状態
    rebirth_pending: list[dict] = []
    rebirth_answered: dict | None = None  # 直前の答え（宣言なら、すぐあとに return_to_hand が続くはず）
    batch_answered = False  # このきぜつの処理で答えがあった（そのあとにサイド・きぜつ・対戦の終わりはないはず）
    destiny_knocked: set[int] = set()  # v0.31: 「みちづれ」できぜつする相手の対戦ポケモン（HP 未満できぜつしてよい）
    # v0.100（docs/sketch-perish-song-history-v0.100.md）: ログから組み立てた、番ごとに番のプレイヤーが使ったワザ（番 → [プレイヤー, 宣言したワザ, まねたワザ]）・場のポケモンが場に出た番・
    # 番でないプレイヤーの、その番に場にいたカード（(番, プレイヤー) → uid の集合）とうらのカードの数・受けたやみのひとみ（(番, 場のポケモンの番号) → received・undetermined）。スケッチの
    # 切りかえ・何もしない・失敗と、ほろびのうたの「きぜつ」を、エンジンのプレイヤーの記録・場のポケモンの履歴と別に確かめる。ワザの効果できぜつしたポケモンは HP 未満できぜつしてよい
    v100_attacks: dict[int, list] = {}
    v100_entered: dict[int, int] = {}
    v100_field: dict[tuple[int, int], set[int]] = {}
    v100_face_down: dict[tuple[int, int], int] = {}
    v100_night_eyes: dict[tuple[int, int], str] = {}
    v100_due: dict[str, Any] = {"sketch": None, "perish": None}  # v0.100: 今のスケッチ（番, ポケモンの番号）・今のほろびのうた
    effect_knocked: set[int] = set()
    shuffle_due: dict | None = None  # v0.32: 直前の bench_from_deck・bench_from_deck_none（すぐあとに同じプレイヤーの shuffle が続くはず）
    static_attaches: set[int] = set()  # v0.85: せいでんきのつけるログ（続けてつけるあいだは山札を切らない）
    v113_attaches: set[int] = set()  # v0.113: ゆうでんのつけるログ（つける先の違うポケモンに続けてつけるあいだは山札を切らない）
    discard_entered: dict[int, int] = {}  # v0.51: トラッシュからベンチに出したポケモンの番号 → 出した番（状態の場に出た番と同じはず）
    revive_then_counters: tuple | None = None  # v0.71: ポケモンジム第1弾の元気のかけらで出したポケモン（番号・トレーナーのカード・番）。すぐあとにカウンターをのせる
    # v0.38: 直前の、山札を切らずにもどした return_in_play_to_deck（キョウのポッポの「でんれい」。かわりの対戦ポケモンを出してから山札をさがし、その
    # すぐあとに切る。もどしたあとに切らない）
    search_due: dict | None = None
    # v0.52: つれさる（自分と相手を山札にもどす）。もどした return_in_play_to_deck の並び（自分 → 相手）。そのあと（もう一方の受けるかの判定・もどす処理・持続する
    # 効果を消すログのあと）に、同じ順番で同じワザの shuffle が続くはず
    both_due: list | None = None
    both_shuffling = False
    # v0.36: p.309 の手順 4 のコイン（すなかけ・えんまくなど）。ワザの宣言（attack）のときにはたらいている効果（場のポケモンの番号, 与えた番, 1回で消えるか）が
    # あれば、宣言のすぐあとに coin_flip（source attack_check）→ attack_check が続くはず。「うら」なら、そのあと（1回で消える効果は消したログのあと）に
    # attack_failed（reason attack_check）が続き、ワザの要素はない
    check_due: tuple | None = None
    ninja_first = False  # v0.291: TR41 の規約の記録のあと、手順 4 のコインの前（入れ替えの答え・入れ替えのログ）
    check_failed: dict | None = None
    used_due: tuple | None = None
    # v0.42: 直前の宣言の特殊能力（PowerKey の文字列）。手札をトラッシュした・相手のポケモンのカウンターをとりのぞいたあとに続くはずの引く処理
    # （プレイヤー, 枚数の上限, 番, 前のログ）。特殊能力の処理（のろい）で HP 以上になったポケモン（すぐあとに timing power のきぜつ）。
    # 「ぼうぎょかふん」の「おもて」でこんらんにする相手（すぐあとに、その特殊能力のこんらん）
    declared_key: str | None = None
    draw_due: tuple | None = None
    power_ko_due: int | None = None
    confusion_due: tuple | None = None
    # v0.43: 場に出たときの特殊能力の使う機会（(番, 場のポケモンの番号, 特殊能力の PowerKey の文字列)。進化のすぐあと（進化の手順のログのあと）に、答え（pokemon_power
    # の entry・entry_power_declined）が 1 つ続くはず）。くさいかふん・えんかくさいみんのコインのあとに置きかえたねむり・マヒ・こんらん（すぐあとにその特殊状態）。
    # 1 回の宣言で何枚もつけかえる特殊能力（ようぶんきゅうしゅう・エナジーチャージ）の今の宣言（番, プレイヤー, ポケモン, 特殊能力, つけかえた枚数）
    entry_due: dict[int, tuple] = {}  # v0.86: 答えを待つ場に出たときの特殊能力の使う機会（場のポケモンの番号 → (番, PowerKey)。同じ時点のほかの反応のあとに答えることがある）
    condition_due: tuple | None = None
    moving: tuple | None = None
    # v0.46: 各プレイヤーのバトル場のポケモンの番号（常にはたらく特殊能力の場所の条件を確かめる。場をはなれたら in_play にない）。
    # サイコエクスチェンジ（手札を山札にもどしたあと、切ってから引く）の引く処理（プレイヤー, 枚数の上限, 番）
    active_of: dict[int, int | None] = {0: None, 1: None}
    exchange_due: tuple | None = None
    # v0.99: ログから組み立てた、相手のワザのダメージの要素で受けたダメージ（(番, 場のポケモンの番号, いちばん上のカードの uid) → [バトル場で受けた分, ベンチで受けた分]。のせた時の
    # 場所で分ける。返す効果のダメージ・自分のワザのダメージは入れない）。［PERFORM］の 2 段階の追加・「ひれがえし」の基本となるダメージを、エンジンの履歴と別に確かめる
    received_places: dict[tuple[int, int, int], list[int]] = {}
    # v0.96: ［LAUGH］・［TELL］の 1 回目（使ったプレイヤーが相手の山札を切った・相手の手札を見た）。すぐあとに 2 回目（相手が、使ったプレイヤーの山札を切る・手札を見る）が続くはず
    each_due: dict | None = None
    # v0.47: ログから組み立てた、期限のあるトレーナーの使用の禁止（(禁止されたプレイヤー, 消える番) → 与えたログ）。みらいよちの見たカード（すぐあとに、その並べかえ
    # arrange_deck_top が続くはず）
    trainer_locks_log: dict[tuple, dict] = {}  # v0.56: (使えなくなるプレイヤー, 消える番, 出どころ)
    trainer_effects_log: dict[tuple[int, int], dict] = {}  # v0.56: (使ったプレイヤー, トレーナーのカード) → 与えたログ
    stadium_zone: tuple[int, int] | None = None  # v0.57: 場のスタジアム（カードの uid, 持ち主）。stadium_placed から stadium_discarded まで
    tools_on: dict[int, list[int]] = {}  # v0.81: ログから組み立てた、場のポケモンについているポケモンのどうぐ（番号 → カード。attach_trainer から discard_attached_trainer・きぜつまで）
    # v0.63: ログから組み立てた、おもてのサイドのカード（prizes_revealed で加え、サイドをはなれたら除く）と、一時的に置いておくカード
    # （(種類, 持ち主, トレーナーのカード) → カード・もどす番）
    face_up_log: set[int] = set()
    set_aside_log: dict[tuple, dict] = {}

    def trainer_user(card) -> int | None:
        """v0.57: 使っている最中のトレーナー ``card`` を使っているプレイヤー（錯乱ジムで相手が借りて使っていれば借りたプレイヤー。ほかは持ち主）。"""
        return next((p_index for p_index in (0, 1) if using_trainer.get(p_index) == card), owner.get(card))

    def bench_limit_now() -> int:
        """v0.57: ログから組み立てた場のスタジアム（せまいジムなら上限 4）のベンチの上限。"""
        effect = None if stadium_zone is None else _trainer_effect_of(state, stadium_zone[0])
        return effect.bench_limit if getattr(effect, "bench_limit", None) is not None else state.rules.max_bench

    arrange_due: dict | None = None
    looked_due: dict | None = None  # v0.55: カスミのいかりで見たカード（look_at_deck_top）。手札に加える・トラッシュするカードはその中から
    # v0.48: ログから組み立てた、特殊能力で色を変えた記録（場のポケモンの番号 → 色・番・使ったときのいちばん上のカード・使ってからベンチにもどったか）。
    # ログから組み立てた今の番（最後の turn_start の番）
    shifts: dict[int, dict] = {}
    current_turn = 0
    # v0.49: ログから組み立てた、「ばける」でのせたカード（場のポケモンの番号 → カードの uid）
    disguised: dict[int, int] = {}
    # v0.124: ログから組み立てた、［すごいへんしん］の変身のもと（場のポケモンの番号 → (もとの番号, 選んだときのもとのいちばん上のカード)。ログ super_transform・super_transform_reverted）・
    # 選んだあとバトル場をはなれたメタモン（もどってきても変身はもどる）・処理（ワザ・宣言する特殊能力・トレーナー）のあいだ固定した変身の姿（番号 → 写したカードの uid。変身して
    # いなければ None。処理のはじめのログで固定し、処理の終わりを示すログで解除する。CR-TRANSFORM-FROZEN-DURING-ACTION）
    super_of: dict[int, tuple[int, int]] = {}
    super_left: set[int] = set()
    frozen_forms: dict[int, int | None] | None = None
    # v0.60: ログから組み立てた、はたらいている「まきちらせ!ベトベトガス」（使ったトレーナーのカード → 消える番）。v0.59 から特殊能力を消すが、「とうめい」・はんげきの
    # 確かめはかがくへんかガスしか見ていなかった（v0.59 の対戦では起こらなかった）
    goop_gases: dict[int, int] = {}
    v103_strange_gases: dict[int, int] = {}  # v0.103: ログから組み立てた、はたらいている「ふしぎなガス」（カード → 消える番）。［ニュートラルシールド］の確かめを飛ばす
    v104_window: dict | None = None  # v0.104: 今のワザの回復の確かめ（宣言の時点のダメージ・特殊状態、このワザのコイン・回復・取り除かなかった・受けなかった要素）
    v105_window: dict | None = None  # v0.105: 今のワザの確かめ（宣言の時点のダメージ・相手のエネルギーの個数、このワザのコイン・ダメージ・回復・進化・切る回数・受けなかった要素）
    v106_window: dict | None = None  # v0.106: 今のワザの確かめ（宣言の時点のカウンター・エネルギーカードの枚数・相手が取ったサイド、このワザのコイン・相手と自分へのダメージ）
    v107_window: dict | None = None  # v0.107: 今のワザの確かめ（宣言の時点の場、このワザのコイン・失敗・ダメージ・特殊状態・防護の並び）
    v108_window: dict | None = None  # v0.108: 今のワザの確かめ（宣言の時点の相手の特殊状態、このワザのダメージ・特殊状態・回復・与えた効果の並び）
    v109_guards: dict[int, dict] = {}  # v0.109: ログから組み立てた、受けるときのコインで防ぐ期限つきの効果（持つポケモンの番号 → 与えた番・はたらく番・面・投げる人・範囲・持ち主）
    v109_due: dict | None = None  # v0.109: 直前の受けるときのコインの判定（すぐあとのログで、受けたならそのダメージ・受けなかったならダメージがないことを確かめる）
    v110_effects: dict[int, list[dict]] = {}  # v0.110: ログから組み立てた、「きぜつ」しない効果（持つポケモンの番号 → 与えた番・はたらく番・最後の番・範囲・残りHP・持ち主）
    v110_window: dict | None = None  # v0.110: 今のワザの確かめ（処理したワザ・使うときのコイン・与えた数・HP 以上にしたワザのダメージの使い手・「きぜつ」しなかったポケモン）
    v112_window: dict | None = None  # v0.112: 今のワザの確かめ（処理したワザ・コイン・引いたカード・与えた使えない効果・マヒ・宣言の時点のエネルギーと手札）
    v112_empty_deck: set[int] = set()  # v0.112: しょくしゅをつかうで「おもて」の数 × N より少なく引いた（山札がなくなった）プレイヤー
    v113_window: dict | None = None  # v0.113: 今のワザの確かめ（処理したワザ・コイン（ESPでやり直した結果）・ワザの中のログ・処理する時点の場）
    v114_due: dict | None = None  # v0.114: ベイビィポケモンのルールのコインを待つ・コインのあとのワザ（宣言 → コイン → 失敗。宣言の時点の相手のバトル場）
    v115_window: dict | None = None  # v0.115: 今のワザの確かめ（処理したワザ・コイン（ESPでやり直した結果）・ワザの中のログと受けたポケモン・処理する時点の場）
    v116_window: dict | None = None  # v0.116: 今のワザの確かめ（処理したワザ・コイン（ESPでやり直した結果）・ワザの中のログ・処理する時点の場）
    v116_triggers: dict[int, list[dict]] = {}  # v0.116: ログから組み立てた、ついた時に発動するワザの持続効果（場のポケモンの番号 → 与えた番・はたらく番・特殊状態・ワザ）
    v116_locks: dict[int, int] = {}  # v0.116: ログから組み立てた、やみのしょくしゅの効果（場のポケモンの番号 → はたらく番）
    v116_expected: Counter = Counter()  # v0.116: はたらくはずの (番, 番号, カード, 特殊状態, 与えた番)
    v116_actual: Counter = Counter()  # v0.116: はたらいた (番, 番号, カード, 特殊状態, 与えた番)
    v116_trigger_due: dict | None = None  # v0.116: すぐあとに特殊状態のログが続くはずの attach_status_triggered
    # v0.117: v117_problems の記録（1 つ前のログ・今の「にげる」の反応の確かめ・トラッシュを待つ［でんせつのからだ］のカード・もちさるのもどしたあと・今のワザ・ログから組み立てたおいうちの効果
    # （場のポケモンの番号 → 与えた番・はたらく番・ワザ・量）・［ときわたり］の「おもて」「うら」のポケモン（その番）・［QUICKEN］の効果（使ったプレイヤー, 与えた番））
    v117: dict = {"prev": None, "retreat": None, "legend_due": [], "take_away": None, "window": None, "pursuits": {}, "tt_heads": set(), "tt_tails": set(),
                  "quickens": []}
    # v0.118: v118_problems の記録（今のワザ・［XXXXX］を使った (番, プレイヤー)・［トランスポート］の引いたあと・1 つ前のログ）
    v118: dict = {"window": None, "x_used": set(), "transport": None, "prev": None}
    # v0.119: v119_problems の記録（今のワザ・［ポイズンミスト］の記録（(プレイヤー, 番号, 番) → 使う前のどく・中断）・どくのかける数（番号 → 数）・「どくをだす」の効果（番号 → 与えた番・
    # ワザ）・「ガスばくはつ」の予定（プレイヤー → 状態）・「なぞのこうせん」の効果・1 つ前のログ）
    v119: dict = {"window": None, "mists": {}, "mult": {}, "secrete": {}, "gas": {}, "beams": [], "prev": None, "secrete_due": None, "sleep_coins": [],
                  "po_pending": []}  # v0.145: poison_damage の直前の PO の規約の記録
    po_members = {m for m, _, _ in getattr(getattr(state, "conventions", None), "members", ())} & set(PO_RULES)  # v0.145: 状態の規約集合の PO の続行規約
    # v0.120: v120_problems の記録（今のワザ・進化の重なり（いちばん上のカードの uid → (場のポケモンの番号, 下のカードの並び)）・たねポケモンとしてあつかって出したカード（uid →
    # (場のポケモンの番号, 出した番)）・復活の特殊能力を使った (番, 番号)・使っている最中のたまごの化石）
    v120: dict = {"window": None, "below": {}, "revived": {}, "power_used": set(), "egg": None}
    # v0.122: 今のワザの確かめ・「にげる」の直後の［つるでひっぱる］・その番にはたらいた［つるでひっぱる］・［げんしのゆめ］の効果・［かせきか］で選んだポケモン
    v122: dict = {"window": None, "retreat": None, "vine_used": set(), "vine_due": None, "dream": [], "fossilize": None, "prev": None}
    # v0.123: 今のワザの確かめ（宣言したポケモン・宣言のときについていたエネルギーカードとダメージカウンター）
    v123: dict = {"window": None}
    v124: dict = {"coins": [], "pending": None}  # v0.124: ［わるいはどう］の直前の特殊能力のコインと、決まった追加の量
    # v0.125: ［てだすけ］の宣言（使ったプレイヤー・ポケモン・特殊能力・回復しうる状態・コインの面）と、番ごとに使ったポケモン
    v125: dict = {"window": None, "used": set()}
    # v0.126: フラッシュ。使っている最中のカード → 並べ終えた側の並び。おもての山札の印（ログから。持ち主 → 上からの uid の並び）
    v126: dict = {"flash": {}, "flash_user": {}, "marks": {0: [], 1: []}, "pending_look": None}
    tr43_members = any(m in TR43_RULES for m, _, _ in getattr(getattr(state, "conventions", None), "members", ()))  # v0.293: FU3 の続行規約のある集合
    color_types: dict[int, dict] = {}  # v0.88: ［せんすい］の記録（対象のポケモンの番号 → 色・発生源のカード・特殊能力の位置）
    # v0.90: ログから組み立てた、場のポケモンのマーカー・カウンター（番号 → のせた順の {"marker", "color", "turn"}）と、進化・退化で取りのぞくはずのポケモン（番号 → 理由）
    marks: dict[int, list[dict]] = {}
    marker_clear_due: dict[int, str] = {}
    char_due: dict[int, bool] = {}  # v0.91: ポケモンチェックのくろこげマーカーのコインの結果（「うら」ならダメージを受ける）

    def power_defs(pid: int, *, copied: bool = True) -> list[tuple[object, int, object]]:
        """v0.49: ログから組み立てた今の場の、ポケモン ``pid`` が今持つ特殊能力（``effects.powers_of`` と同じ求め方）: [(印刷したカードの定義, 位置, 特殊能力)]。
        「ばける」でのせたカードがあれば、そのカードの特殊能力（先）といちばん上のカードの特殊能力。v0.123 までは［へんしん］で写したカードの特殊能力を持たなかった（TF1）。
        v0.124 から、変身して同じカードとしてあつかうカード（``copied_card``）の特殊能力も、自分のカードの特殊能力のあとに持つ（CR-TRANSFORM-COPIES-TOP-CARD）。``copied`` が偽なら
        写した特殊能力を見ない（ほかの特殊能力を消す特殊能力を探すとき。写したかがくへんかガスはエンジンが TF1 で止める）。"""
        definitions = ([state.in_play_def(disguised[pid])] if pid in disguised else []) + [state.in_play_def(top[pid])]
        if copied and (card := copied_card(pid)) is not None:
            definitions.append(state.in_play_def(card))
        return [(definition, index, power) for definition in definitions for index, power in enumerate(definition.powers)]

    def transform_target(pid: int) -> int | None:
        """v0.49: ログから組み立てた今の場で、ポケモン ``pid`` の［へんしん］がはたらいていれば、同じカードとしてあつかう相手の対戦ポケモンの番号（バトル場にいて、
        ねむり・マヒ・こんらんでなく、かがくへんかガスに消されていない。``effects.transform_defender`` と同じ求め方）。"""
        if pid not in in_play or pid in disguised or not is_active(pid) or pid in exclusive:
            return None
        definition = state.in_play_def(top[pid])
        for power in definition.powers:
            if isinstance(state.effects.power_effect(definition.id, power), TransformIntoDefender):
                if [g for _, g in working_gases() if g.suppresses(power)]:
                    return None
                target = active_of.get(1 - pokemon_owner.get(pid))
                return target if target in in_play else None  # 相手のバトル場が空いている（きぜつのあと、出す前・対戦の終わり）なら、はたらく相手がいない
        return None

    def evolved_in_play(pid: int) -> bool:
        """v0.114: ログから組み立てた、ポケモン ``pid`` が場の「進化ポケモン」か（今の姿が 1 進化・2 進化か、今の姿がいちばん上のカードで、ベイビィポケモンから進化した
        たねポケモン。GR-2000-P315-EVOLVED-BABY）。"""
        return form_def(pid).is_evolution_pokemon or (pid in baby_evolved and pid not in disguised and copied_card(pid) is None)

    def basic_in_text(pid: int, era: str) -> bool | None:
        """v0.297（docs/audit-barrier-baby-v0.297.md）: ログから組み立てた、ポケモン ``pid`` が、版 ``era`` のカードの説明の「たねポケモン」に当たるか（v0.114 のエンジンの
        ``effects.field_is_basic_in_text`` と同じ読み方を、ログから組み立てた場で持つ）。たねポケモン（ベイビィから進化していない）は True、進化ポケモン（ベイビィから進化した
        たねポケモンをふくむ。GR-2000-P315-EVOLVED-BABY）は False。ベイビィポケモンは、ネオより前の説明では True（GR-2000-P325-PRE-NEO-BABY）、neo の説明では None（決まらない。
        エンジンは NB1 で止める）。変身したポケモンは、変身の後の種類と、変身の前の種類（自分のいちばん上のカード）のどちらかが当たれば当たる（v0.124）。"""
        def kind(definition, evolved: bool) -> str:
            return "evolved" if evolved else "baby" if definition.is_baby_pokemon else "basic"
        kinds = {kind(form_def(pid), evolved_in_play(pid))}
        if copied_card(pid) is not None:
            own = state.in_play_def(top[pid])
            kinds.add(kind(own, own.is_evolution_pokemon))
        if "basic" in kinds:
            return True
        if "baby" in kinds:
            return True if era == E.TEXT_PRE_NEO else None
        return False

    def form_def(pid: int):
        """v0.49: ログから組み立てた、ポケモン ``pid`` の今の姿のカードの定義（「ばける」でのせたカード・変身して同じカードとしてあつかうカード・いちばん上のカード）。"""
        if pid in disguised:
            return state.in_play_def(disguised[pid])
        card = copied_card(pid)
        if card is not None:
            return state.in_play_def(card)
        return state.in_play_def(top[pid])

    def transform_holder(pid: int) -> bool:
        """v0.124: ログから組み立てた今の場で、ポケモン ``pid`` のいちばん上のカードが変身する特殊能力（［へんしん］・［すごいへんしん］）を持つか（処理のはじめに姿を固定するポケモン）。"""
        definition = state.in_play_def(top[pid])
        return any(isinstance(state.effects.power_effect(definition.id, power), (TransformIntoDefender, E.SuperTransformPower)) for power in definition.powers)

    def live_copy(pid: int) -> int | None:
        """v0.124: ログから組み立てた今の場で、ポケモン ``pid`` が変身して同じカードとしてあつかうカードの uid（固定した姿を見ない）。［すごいへんしん］の変身のもとがあり、もどる場面
        （選んだあとバトル場をはなれた・ねむり・マヒ・こんらん・もとが場にいない。CR-SUPER-TRANSFORM-REVERT-CONDITIONS）でなければ選んだときのもとのいちばん上のカード、
        ［へんしん］がはたらいていれば相手の対戦ポケモンのいちばん上のカード。どちらでもなければ None。"""
        record = super_of.get(pid)
        if record is not None and pid not in super_left and is_active(pid) and pid not in exclusive and record[0] in in_play:
            return record[1]
        target = transform_target(pid)
        return top[target] if target is not None and target in top else None

    def copied_card(pid: int) -> int | None:
        """v0.124: ログから組み立てた、ポケモン ``pid`` の今の姿として写したカードの uid（「ばける」でのせたカードがあれば None）。処理のあいだは、処理のはじめに固定した姿。"""
        if pid in disguised:
            return None
        if frozen_forms is not None and pid in frozen_forms:
            return frozen_forms[pid]
        return live_copy(pid)

    def entry_opportunity(uid: int, *, from_hand: bool, on_bench: bool = True) -> str | None:
        """v0.43: カード ``uid`` を重ねた進化（手札から ``from_hand``）で、場に出たときの特殊能力を使う機会があるか（その特殊能力の PowerKey の文字列。経路が
        合わない（「手札から」の特殊能力を山札から重ねた）・ログから組み立てた今の場ではたらいている「かがくへんかガス」に消されているなら None）。"""
        definition = state.in_play_def(uid)
        for index, power in enumerate(definition.powers):
            effect = state.effects.power_effect(definition.id, power)
            if isinstance(effect, EntryPower):
                if prior is not None and prior["kind"] == "convention_applied" and prior.get("convention") in TR47_RULES and prior.get("card") == uid:
                    return None  # v0.324: 場の特殊能力を止める効果の間に出た・進化した（すぐ前に規約の記録）。力が消えているので、使う機会はない
                if (effect.from_hand_only and not from_hand) or [pid for pid, gas in working_gases() if gas.suppresses(power)]:
                    return None
                if effect.bench_only and not on_bench:
                    return None  # v0.84: ［たすけだす］は、このポケモンがベンチにいるときだけ使える
                if effect.discard_to_hand_only and tower_in_play():
                    return None  # v0.74: ポケモンタワーで効果が消える（使う機会を出さない）
                if effect.discard_to_hand_only and v119_protectors():
                    return None  # v0.119: ［アレルギーほうし］でトラッシュのカードが効果を受けない（使っても同じなので、使う機会を出さない。ログ discard_protected）
                holder = pokemon_owner.get(ids.get(uid))
                # v0.314（docs/audit-entry-bench-full-v0.314.md）: ［てしたをよぶ］も、続行規約 PC-POWER-ZERO-CARDS@1（v0.259。TR12 からの集合）があれば、ベンチに空きがないときは機会を出さない
                if (isinstance(effect, E.BenchNameGroupFromDeckOnEntry)
                    or isinstance(effect, E.BenchBasicsFromDeckOnEntry) and E.power_zero_continuation(state) is not None) \
                        and sum(1 for q in in_play if pokemon_owner.get(q) == holder) - (1 if active_of.get(holder) in in_play else 0) >= bench_limit_now():
                    return None  # v0.97: ［INCREASE］の「自分のベンチに空きがないとき、この力は使えない」（場に出したあとのログから組み立てた場。機会を出さない）
                return f"{definition.id}@power{index}"
        return None

    def tower_in_play() -> bool:
        """v0.74: ログから組み立てた今の場のスタジアムが、ポケモンタワー（トラッシュから手札に加える効果を消す）か。"""
        return stadium_zone is not None and isinstance(_trainer_effect_of(state, stadium_zone[0]), DiscardToHandSuppressionStadium)

    def working_gases() -> list[tuple[int, SuppressOtherPowers]]:
        """ログから組み立てた今の場で、はたらいている「ほかの特殊能力を消す」特殊能力（v0.8。かがくへんかガス）。"""
        found = []
        for pid in sorted(in_play):
            for definition, _, power in power_defs(pid, copied=False):  # v0.49: 今持つ特殊能力（「ばける」でのせたカードを含む。v0.124: 写した特殊能力は見ない）
                effect = state.effects.power_effect(definition.id, power)
                if isinstance(effect, SuppressOtherPowers) and pid not in exclusive:
                    found.append((pid, effect))
        return found

    def evasion(pid: int, *, blocked: str | None = None) -> tuple[str | None, str | None]:
        """ログから組み立てた今の場の、ポケモン ``pid`` の「とうめい」（v0.9）: (持っている特殊能力の PowerKey の文字列, はたらいて
        いない理由)。持っていなければ (None, None)。``blocked`` はその時点のねむり・マヒ・こんらん（置きかわる直前の値を渡すため）。"""
        for definition, index, power in power_defs(pid):  # v0.49
            effect = state.effects.power_effect(definition.id, power)
            if isinstance(effect, AttackImmunityOnHeads):
                key = f"{definition.id}@power{index}"
                condition = blocked if blocked is not None else exclusive.get(pid)
                if condition is not None:
                    return key, f"{condition} 状態"
                gases = [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(power)]
                if gases:
                    return key, f"かがくへんかガス（ポケモン {gases}）"
                if goop_gases:
                    return key, f"まきちらせ!ベトベトガス（{sorted(goop_gases)}）"
                return key, None
        return None, None

    def counter_power(pid: int) -> tuple[str | None, int | None, str | None]:
        """ログから組み立てた今の場の、ポケモン ``pid`` の「はんげき」（v0.10）・「わるいねぞう」（v0.17b）: (持っている特殊能力の PowerKey の
        文字列, 与える量, はたらいていない理由)。持っていなければ (None, None, None)。ねむり・マヒ・こんらんは、その時点（ダメージを受けるとき）
        の値で、はたらくかは実装の ``works_with`` で決める（はんげきはどれでもないとき、わるいねぞうはねむりのときだけ）。"""
        for definition, index, power in power_defs(pid):  # v0.49
            effect = state.effects.power_effect(definition.id, power)
            if isinstance(effect, CounterattackDamage):
                key = f"{definition.id}@power{index}"
                if not effect.works_with(exclusive.get(pid)):
                    return key, effect.amount, f"{exclusive.get(pid) or '特殊状態なし'}（ねむり・マヒ・こんらん）の状態"
                gases = [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(power)]
                if gases:
                    return key, effect.amount, f"かがくへんかガス（ポケモン {gases}）"
                if goop_gases:
                    return key, effect.amount, f"まきちらせ!ベトベトガス（{sorted(goop_gases)}）"
                return key, effect.amount, None
        return None, None, None

    def guts_power(pid: int) -> tuple[str | None, PreventKnockOutOnHeads | None, object | None]:
        """ログから組み立てた今の場の、ポケモン ``pid`` の「こんじょう」（v0.11）: (持っている特殊能力の PowerKey の文字列, 実装,
        特殊能力の定義)。持っていなければ (None, None, None)。"""
        for definition, index, power in power_defs(pid):  # v0.49
            effect = state.effects.power_effect(definition.id, power)
            if isinstance(effect, PreventKnockOutOnHeads):
                return f"{definition.id}@power{index}", effect, power
        return None, None, None

    def rebirth_power(uid: int) -> tuple[str | None, object | None]:
        """カード ``uid`` の「ふしちょう」（v0.12。``ReturnToHandOnKnockOut``）: (PowerKey の文字列, 特殊能力の定義)。なければ (None, None)。"""
        definition = state.in_play_def(uid)
        for index, power in enumerate(definition.powers):
            if isinstance(state.effects.power_effect(definition.id, power), ReturnToHandOnKnockOut):
                return f"{definition.id}@power{index}", power
        return None, None

    def active_retaliation(pid: int, turn: int) -> dict | None:
        """ログから組み立てた、ポケモン ``pid`` の今の番 ``turn`` にはたらく「ほのおのかべ」（v0.12）・「こうらがえし」（v0.13）の効果。"""
        for (effect_pid, _, _), info in alive.items():
            if effect_pid == pid and info["kind"] in (*RETALIATION_KINDS.values(), RETALIATION_RECEIVED_SCALED_KIND) and info["active_turn"] == turn:
                return info
        return None

    def lasting_value(pid: int, kind: str, field: str):
        """v0.48: ログから組み立てた、ポケモン ``pid`` の期限のない効果（``kind``。テクスチャー1・2・きょだいか）の値（色・最大HP）。なければ None。"""
        values = [info[field] for (effect_pid, _, _), info in alive.items() if effect_pid == pid and info["kind"] == kind]
        if len(values) > 1:
            problems.append(f"ポケモン {pid} に同じ種類の期限のない効果（{kind}）が 2 つ以上ある（置きかえたはず）")
        return values[-1] if values else None

    def max_hp_now(pid: int) -> int:
        """v0.48: ログから組み立てた今の場の、ポケモン ``pid`` の今有効な最大HP（``effects.max_hp`` と同じ求め方を、ログから組み立てた値で）。「きょだいか」の効果
        （max_hp_set）があればその数、なければいちばん上のカードの HP に、はたらいている［ガスのからだ］（ついている「超」の基本エネルギーカードの枚数 × 10。ねむり・
        マヒ・こんらんでもはたらき、ログから組み立てたかがくへんかガスで消える）を足す。"""
        form = form_def(pid)  # v0.49: 今の姿のカードの HP
        fixed = lasting_value(pid, MaxHpSet.kind, "amount")
        bonus = 0
        for definition, _, power in power_defs(pid):
            effect = state.effects.power_effect(definition.id, power)
            if isinstance(effect, MaxHpPerAttachedEnergyCards) and not [g for _, g in working_gases() if g.suppresses(power)]:
                bonus += effect.per * sum(1 for uid in energy.get(pid, ())
                                          if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is effect.energy_type)
        if stadium_zone is not None:
            hideout = _trainer_effect_of(state, stadium_zone[0])
            if isinstance(hideout, NamedMaxHpStadium) and form.name_ja.startswith(hideout.prefix):
                bonus += hideout.amount  # v0.81: ロケット団のアジト（今の姿の名前が「わるい」で始まるポケモン）
        if fixed is not None and bonus:
            problems.append(f"ポケモン {pid} の最大HPを、その数にする効果と大きくする特殊能力が同時に変えている（MH2。その状態にならないはず）")
        return fixed if fixed is not None else form.hp + bonus

    def hp_of(pid: int) -> int:
        """v0.48: ログから組み立てた今の場のポケモン ``pid`` の今有効な最大HP（場にいなければ 0）。"""
        return max_hp_now(pid) if pid in top and pid in in_play else 0

    def weakness_now(pid: int):
        """v0.48: ログから組み立てた、ポケモン ``pid`` の今有効な弱点の色（「テクスチャー1」の効果があればその色）。"""
        color = lasting_value(pid, WeaknessChange.kind, "color")
        return EnergyType(color) if color is not None else form_def(pid).weakness  # v0.49: 今の姿

    def resistance_now(pid: int):
        """v0.48: ログから組み立てた、ポケモン ``pid`` の今有効な抵抗力の色（「テクスチャー2」の効果があればその色。数は変えない）。"""
        color = lasting_value(pid, ResistanceChange.kind, "color")
        return EnergyType(color) if color is not None else form_def(pid).resistance  # v0.49: 今の姿

    def marker_event_problems(e: dict) -> list[str]:
        """v0.90（docs/markers-counters-v0.90.md 3 章）: マーカー・カウンターのログ（marker_added・marker_removed・marker_removal_declined）を組み立て、進化・退化のあとに残って
        いないかを確かめる（エンジンの記録とは別に、ログだけから）。"""
        nonlocal marker_clear_due
        found: list[str] = []
        kind = e["kind"]
        pid = e.get("pokemon_id")
        if marker_clear_due and not ((kind == "marker_removed" and marker_clear_due.get(pid) == e.get("reason"))
                                     or (kind in ("special_conditions_removed", "persistent_effect_removed", "retreat_failure_cleared") and pid in marker_clear_due)):
            for due_pid, reason in marker_clear_due.items():
                if marks.get(due_pid):
                    found.append(f"{e['turn']} 番に{'進化' if reason == 'evolve' else '退化'}したポケモン {due_pid} に、マーカー・カウンター {marks[due_pid]} が残っている（p.310・p.324）")
            marker_clear_due = {}
        if kind in ("evolve", "devolve"):
            marker_clear_due[e["pokemon_id"]] = kind
            return found
        if kind not in ("marker_added", "marker_removed", "marker_removal_declined"):
            return found
        present = marks.setdefault(pid, [])
        same = [m for m in present if m["marker"] == e["marker"]]
        where = f"{e['turn']} 番の {kind}（ポケモン {pid}・{e['marker']}）"
        if kind != "marker_removal_declined" and (pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid):
            found.append(f"{where} が、持ち主の場のポケモン（いちばん上のカード）のものではない")
        if e["marker"] not in MARKER_AND_COUNTER_KINDS or ("color" in e) != (e["marker"] == MARKER_COLOR):
            found.append(f"{where} の種類・色の項目が正しくない")
        in_attack = attack_window is not None and e.get("effect") in (attack_window["effect"], attack_window.get("copied"))
        if kind == "marker_added":
            effect = state.effects.attack_entry(*_attack_key(e["effect"])).effect if in_attack else None
            if not in_attack or e["by_player"] != attack_window["player"] or e["source_card"] != top.get(attack_window["pokemon_id"]):
                found.append(f"{where} が、そのワザ（{e.get('effect')}）を使ったポケモンのワザの処理の中にない")
            if e["count"] != len(same) + 1:
                found.append(f"{where} の数 {e['count']} が、ログから組み立てた {len(same)} + 1 と違う")
            if isinstance(effect, (MarkOpponentIfAbsent, MarkSelfIfAbsent, DamageThenCoinMarkOpponentIfAbsent, ChooseOpponentPokemonMarkIfAbsent)) and same:
                found.append(f"{where}: 「のっていなければ」のワザで、のっているポケモンにのせた")
            if isinstance(effect, MarkSelfUpToLimit) and len(same) >= effect.limit:
                found.append(f"{where}: {effect.limit} つのっているのに、使えないワザを使った")
            if e["marker"] == MARKER_COLOR and same:
                found.append(f"{where}: 色マーカーを取りのぞかずにのせた（のせ替える）")
            received(e, pid, E.MARKER_ELEMENT)
            present.append({"marker": e["marker"], "color": e.get("color"), "turn": e["turn"]})
        elif kind == "marker_removed":
            reason = e["reason"]
            if reason not in MARKER_REMOVAL_REASONS or not 1 <= e["count"] <= len(same) or e["remaining"] != len(same) - e["count"]:
                found.append(f"{where} の理由 {reason}・数 {e['count']}・残り {e['remaining']} が、ログから組み立てた {len(same)} 個と合わない")
            if reason in ("evolve", "devolve") and (marker_clear_due.get(pid) != reason or e["count"] != len(same)):
                found.append(f"{where}: {reason} で取りのぞくのは、その直後のすべて")
            if reason in (MARKERS_USED, MARKERS_CLEARED, MARKERS_REPLACED) and not in_attack:
                found.append(f"{where} が、ワザ（{e.get('effect')}）の処理の中にない")
            # v0.91: オールクリアは、おたがいの場のポケモン全員のマーカーとカウンター（すべての種類）を取りのぞく
            all_clear = reason == MARKERS_CLEARED and in_attack and isinstance(state.effects.attack_entry(*_attack_key(e["effect"])).effect, AllClear)
            if reason in (MARKERS_USED, MARKERS_CLEARED) and not all_clear and (attack_window is None or attack_window["pokemon_id"] != pid):
                found.append(f"{where}: ワザの説明で取りのぞくのは、ワザを使ったポケモン自身のもの")
            if (reason == MARKERS_CLEARED and not all_clear and e["marker"] not in MARKER_KINDS) or (reason == MARKERS_REPLACED and e["marker"] != MARKER_COLOR):
                found.append(f"{where}: 理由 {reason} で取りのぞけない種類")
            for marker in same[:e["count"]]:
                present.remove(marker)
        elif not in_attack or attack_window["pokemon_id"] != pid:
            found.append(f"{where} が、そのポケモンのワザの処理の中にない")
        return found

    shift_keeps = _shift_color_keeps(state)  # v0.303

    def type_readings_now(pid: int) -> tuple:
        """v0.48: ログから組み立てた、ポケモン ``pid`` の色の読み方（``effects.type_readings`` と同じ求め方。［へんしょく］の記録が、使った番のうちで、ベンチに
        もどっておらず、いちばん上のカードが同じで、この力が消えていない（ねむり・マヒ・こんらん・かがくへんかガス）なら変えた色だけ。記録があって決まらなければ
        （VS1）変えた色と印刷の色の 2 つ）。

        v0.88: ログから組み立てた［せんすい］の記録（``color_types``。color_effect_added・color_effect_removed）があり、発生源のカードが今のいちばん上のカード（か「ばける」で
        のせたカード）なら、変えた色を先にする。力が消えている（ログから組み立てたかがくへんかガス・まきちらせ!ベトベトガス・ふしぎなガス・スタンウェーブ）なら続くかが決まらず
        （CE1）、変える前の読み方も加える。［へんしょく］の記録といっしょにあれば（CE2）、変える前の読み方も加える。"""
        printed = form_def(pid).pokemon_type  # v0.49: 今の姿のカードの色
        shift = shifts.get(pid)
        painted = [m["color"] for m in marks.get(pid, []) if m["marker"] == MARKER_COLOR]
        if painted:
            # v0.90: 色マーカーがあれば、その色を先にし、［へんしょく］の記録・［せんすい］の記録の色を加える（CM1）。印刷の色は入れない
            record = color_types.get(pid)
            powered = [record["color"]] if record is not None and pid in top and record["source_card"] in (top[pid], disguised.get(pid)) else []
            return tuple(dict.fromkeys([EnergyType(painted[0])] + ([shift["color"]] if shift is not None else []) + powered))
        if shift is None:
            base: tuple = (printed,)
        else:
            works = False
            for definition, _, power in power_defs(pid):
                if isinstance(state.effects.power_effect(definition.id, power), ShiftColor):
                    works = pid not in exclusive and not [g for _, g in working_gases() if g.suppresses(power)]
            determined = shift["turn"] == current_turn and not shift["returned"] and shift["source_card"] == top[pid] and works
            # v0.303（docs/audit-shift-color-keeps-v0.303.md）: 続行規約 PC-SHIFT-COLOR-KEEPS@1（v0.286。TR37 からの集合）があれば、いちばん上のカードが使ったときと同じ記録の色は、
            # 使った番のあと・ベンチにもどったあと・この力が消えているあいだも 1 つの読み方（観測の確かめの _effective_from_state と同じ条件）
            determined = determined or (shift["source_card"] == top[pid] and shift_keeps)
            base = (shift["color"],) if determined or shift["color"] is printed else (shift["color"], printed)
        record = color_types.get(pid)
        if record is None or pid not in top or record["source_card"] not in (top[pid], disguised.get(pid)):
            return base
        power = state.in_play_def(record["source_card"]).powers[record["power_index"]]
        stopped = bool([g for _, g in working_gases() if g.suppresses(power)]) or bool(goop_gases) \
            or any(effect.get("effect_kind") == "opponent_power_suppression" and effect["player"] != pokemon_owner.get(pid) for effect in trainer_effects_log.values()) \
            or any(effect_pid == pid and info["kind"] in (PowersStopped.kind, "bench_powers_stopped") for (effect_pid, _, _), info in alive.items())  # v0.114: じっとみる
        readings = [record["color"]]
        if shift is not None or stopped:
            readings += [color for color in base if color not in readings]
        return tuple(readings)

    def retaliation_damage_problems(e: dict, ret: dict) -> list[str]:
        """「ほのおのかべ」のダメージのログ（v0.12）: 基本となるダメージが効果の量で、弱点・抵抗力は R団のファイヤーのタイプと、受けた
        ポケモン（いちばん上のカード）の弱点・抵抗力で計算した（W15・W16。p.82「この10ダメージは、弱点・抵抗力の影響を受けます」）。
        v0.13 の「こうらがえし」も同じ（基本となるダメージは受けたダメージ。弱点・抵抗力はわるいカメールのタイプで計算する。S20〜S22。p.89）。"""
        found = []
        pid = e.get("pokemon_id")
        steps = e.get("steps") or ()
        if not steps or tuple(steps[0]) != ("1 基本となる計算", ret["amount"]):
            found.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のダメージの基本となるダメージ {steps[:1]} が {ret['amount']} ではない（W14）")
        holders = wr_power_holders(pid, e["player"]) if pid in top else None
        if pid in top and ret["pokemon_id"] in top:
            # v0.48: 受けたポケモンの今有効な弱点・抵抗力（テクスチャー1・2）と、効果を持つポケモンの色の読み方（読み方で結果が変わる場合はエンジンが止める）
            # v0.102: ログから組み立てた、弱点・抵抗力の影響を受けない特殊能力がはたらけば、その段階は当てはめない（``wr_power_holders``。ログから決められなければ v0.101 までと同じ確かめ）
            readings = type_readings_now(ret["pokemon_id"])
            weakness, resistance = weakness_now(pid), resistance_now(pid)
            if holders is not None and holders[0]:
                weakness = None
            if holders is not None and holders[1]:
                resistance = None
            if e["weakness"] not in {weakness is not None and weakness is color for color in readings}:
                found.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のダメージの弱点 {e['weakness']} が、タイプと弱点に合わない（W15）")
            if e["resistance"] not in {resistance is not None and resistance is color for color in readings}:
                found.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のダメージの抵抗力 {e['resistance']} が、タイプと抵抗力に合わない（W16）")
        return found

    def zero_damage_below_problems(e: dict) -> list[str]:
        """ワザのダメージのログ（v0.45）の p.321 の 8 段階の「決まった数より小さければ 0 にする」効果（イワークの「かたくなる」）の記録。ダメージを受けた
        ポケモンが、今の番にはたらく ``zero_damage_below`` の効果（ログから組み立てた）を持つときだけ記録があり、しきい値は効果を与えたワザの登録の値、
        受けたダメージは 0 かしきい値以上。"""
        pid = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
        expected = []
        for (effect_pid, _, _), info in alive.items():
            if e.get("ignore_defender_effects"):
                break  # v0.97: 受けるポケモンの持っている効果を除くワザ（スピードスター・だましうち）は、受けるポケモンの持続する効果を集めない（エンジンの EXCLUDE_DEFENDER_HELD）
            if effect_pid == pid and info["kind"] == "zero_damage_below" and info["active_turn"] == e["turn"]:
                card_id, index = info["effect"].split("#")
                expected.append((8, info["source_card"], state.effects.attack_entry(card_id, int(index)).effect.threshold_terms()[1]))
        recorded = [tuple(m) for m in e.get("damage_zero_below", ())]
        ended_early = e["amount"] == 0 and not any(str(step[0]).startswith("8 ") for step in (e.get("steps") or ()))
        if expected and not recorded and ended_early:
            return []  # p.321: 途中の段階で 0 以下になって計算を終えた（8 段階まで進まない）
        if recorded != expected:
            return [f"{e['turn']} 番のポケモン {pid} へのダメージの 8 段階の記録 {recorded} が、はたらいている「かたくなる」の効果 {expected} と違う"]
        if recorded and 0 < e["amount"] < recorded[0][2]:
            return [f"{e['turn']} 番のポケモン {pid} へのダメージ {e['amount']} が、0 でもしきい値 {recorded[0][2]} 以上でもない"]
        return []

    def attack_damage_set_problems(e: dict) -> list[str]:
        """ワザのダメージのログ（v0.27）の p.321 の 2 段階の記録。ワザを使ったポケモンが持つ効果（ログから組み立てた）から、そのダメージにはたらく
        2 段階の変更効果を求めて、記録と照らす:

        - 「つるぎのまい」（v0.27。「その数にする」）・「きあいだめ」（v0.35。「数をかける」）: 効果の登録の ``next_turn_terms`` の位置のワザ（名前では
          探さない）のダメージで、はたらく番が今の番。自分へのダメージ（``target`` が ``self``）は、登録が自分へのダメージにも当てはめるときだけ
        - 「なきつく」（v0.34）: 受けたポケモン（ワザを使ったポケモン）が、効果の発生源のカードの対戦ポケモンに与えるダメージ
        はたらく効果がなければ 2 段階の記録はない。あれば、1 段階のすぐあとに効果の数だけ 2 段階の記録が並び、計算した順番に当てはめた数が記録の数と同じ。
        「その数にする」は ``damage_set``、「数をかける」は ``damage_multiplied``、加える数は ``modifiers`` に入る。2 つ以上なら、順番の決定で選んだ順番
        （``step_orders``。v0.35）が記録の並びと同じで、決定がなければ集めた順番（効果の登録 → なきつく）。"""
        target = e.get("target")
        expected: list[tuple[str, str, int, int]] = []  # (名前, 計算, 数, 発生源のカード)。集めた順番
        for (effect_pid, _, _), info in alive.items():
            if effect_pid != attack_window["pokemon_id"] or info["kind"] not in NEXT_TURN_DAMAGE_KINDS.values() or info["active_turn"] != e["turn"]:
                continue
            card_id, index = info["effect"].split("#")
            entry = state.effects.attack_entry(card_id, int(index))
            terms = entry.effect.next_turn_terms()
            operation, includes_self = (terms[2], terms[3]) if len(terms) == 4 else ("set", False)
            if attack_window["effect"] == f"{card_id}#{terms[0]}" and (target != "self" or includes_self):
                expected.append((entry.name_ja, operation, terms[1], info["source_card"]))
        for (effect_pid, _, _), info in alive.items():
            # v0.34: 「なきつく」を受けたポケモン（ワザを使ったポケモン）が、なきつくを使ったポケモン（効果の発生源のカード）の対戦ポケモンにワザの
            # ダメージを与えるときは、p.321 の 2 段階で効果の量をへらす
            # v0.76: 「なきごえ」（期限が次の相手の番の終わり。種類 reduced_damage_to_source_next_turn）も同じ 2 段階
            if (effect_pid == attack_window["pokemon_id"] and info["kind"] in REDUCED_DAMAGE_KINDS and info["active_turn"] == e["turn"]
                    and target is None and e["pokemon"] == info["source_card"]):
                card_id, index = info["effect"].split("#")
                amount = state.effects.attack_entry(card_id, int(index)).effect.amount
                expected.append((f"{state.printed_def(info['source_card']).name_ja}（{info['kind']}）", "add", -amount, info["source_card"]))
        for (effect_pid, _, _), info in alive.items():
            # v0.108: 「マイナスイオン」・「あまえる」を受けたポケモン（ワザを使ったポケモン）が使うワザのダメージは、受けるのがだれでも（相手の対戦ポケモン・控え・自分）、はたらく番
            # （与えた番 + 1。ログの active_turn〜end_turn）に p.321 の 2 段階で減らす。なきつくの「このカード」の条件はない。数は効果を与えたワザの登録（period_terms の 6 つめ）
            if effect_pid == attack_window["pokemon_id"] and info["kind"] == DealtAttackDamageReduction.kind and info["active_turn"] <= e["turn"] <= info["until"]:
                amount = state.effects.attack_entry(*_attack_key(info["effect"])).effect.period_terms()[5]
                expected.append((f"{state.printed_def(info['source_card']).name_ja}（{info['kind']}）", "add", -amount, info["source_card"]))
        steps = [tuple(step) for step in (e.get("steps") or ())]
        # v0.46: 常にはたらく特殊能力の 2 段階の記録（くつろぐかおり・きょうぼう）は continuous_damage_problems が確かめる（ここでは並びの位置だけに数える）
        step2_all = [step for step in steps if str(step[0]).startswith("2 ")]
        step2 = [step for step in step2_all if not _v046_rank(str(step[0])[2:])]
        # v0.117: 常にはたらく特殊能力の「その数にする」（［きしかいせい］）は continuous_damage_problems が確かめる
        receiver = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
        continuous_set = [(2, x[5], x[4]) for x in continuous_expected(attack_window["pokemon_id"], receiver, attack_window.get("status_at_attack"),
                                                                     held_excluded=bool(e.get("ignore_defender_effects"))) if x[2] == SET]
        damage_set = tuple(tuple(m) for m in e.get("damage_set", ()) if tuple(m) not in continuous_set)
        multiplied = tuple(tuple(m) for m in e.get("damage_multiplied", ()) if m[0] == 2)  # v0.75: 8 段階（もろばバサミ）は continuous_damage_problems
        orders = {step: tuple(labels) for step, labels in e.get("step_orders", ())}
        orders2 = [label for label in orders.get(2, ()) if not _v046_rank(label)]
        where = f"{e['turn']} 番のワザ {attack_window['effect']} のダメージの 2 段階 {step2}"
        if not expected:
            if step2 or damage_set or multiplied or orders2:
                return [f"{where}: はたらいている効果のない 2 段階の記録・{damage_set}・{multiplied}・{orders} がある"]
            return []
        by_label = {label: (operation, amount, source) for label, operation, amount, source in expected}
        applied = [str(step[0])[2:] for step in step2]
        if len(by_label) != len(expected) or sorted(applied) != sorted(by_label) or steps[1:1 + len(step2_all)] != step2_all:
            return [f"{where} が、はたらく効果 {[x[0] for x in expected]} と合わない"]
        value = steps[0][1]
        for label, recorded in ((str(step[0])[2:], step[1]) for step in step2_all):
            if _v046_rank(label):
                value = recorded  # v0.46: 常にはたらく特殊能力のあとの数（continuous_damage_problems が確かめる）
                continue
            operation, amount, _ = by_label[label]
            value = amount if operation == "set" else value * amount if operation == "multiply" else value + amount
            if recorded != value:
                return [f"{where} の「{label}」のあとの数 {recorded} が、計算した {value} と違う"]
        if damage_set != tuple((2, by_label[label][2], by_label[label][1]) for label in applied if by_label[label][0] == "set") \
                or multiplied != tuple((2, by_label[label][2], by_label[label][1]) for label in applied if by_label[label][0] == "multiply") \
                or any((2, by_label[label][2], by_label[label][1]) not in [tuple(m) for m in e.get("modifiers", ())]
                       for label in applied if by_label[label][0] == "add"):
            return [f"{where} の damage_set {damage_set}・damage_multiplied {multiplied}・modifiers が、計算した順番の効果と合わない"]
        if len(expected) > 1:
            if 2 in orders and orders2 != applied:
                return [f"{where} の並びが、順番の決定で選んだ順番 {orders[2]} と違う"]
            if 2 not in orders and applied != [x[0] for x in expected]:
                return [f"{where} が、順番の決定がないのに集めた順番 {[x[0] for x in expected]} でない"]
        elif 2 in orders and len(step2_all) < 2:
            # v0.46: 2 段階の効果が 1 つでも、常にはたらく特殊能力（くつろぐかおり）と重なれば順番の決定がある
            return [f"{where}: 2 段階の効果が 1 つなのに順番の決定の記録 {orders} がある"]
        return []

    def is_active(pid: int | None) -> bool:
        """ログから組み立てた今の場で、ポケモン ``pid`` がバトル場にいるか（v0.46）。"""
        return pid is not None and pid in in_play and active_of.get(pokemon_owner.get(pid)) == pid

    def working_continuous(pid: int | None, types, *, attack_status: frozenset | None = None) -> list[tuple[str, object, object]]:
        """ログから組み立てた今の場で、ポケモン ``pid`` のいちばん上のカードの、はたらいている常にはたらく特殊能力（``types`` の型。v0.46）:
        [(PowerKey の文字列, 実装, 特殊能力の定義)]。場所（バトル場・ベンチ）・特殊状態（説明ごと。［くつろぐかおり］はワザの宣言の時点 ``attack_status``）・
        はたらいているかがくへんかガスで決める（エンジンの ``effects.continuous_powers`` と別に、ログから求める）。"""
        if pid is None or pid not in in_play:
            return []
        found = []
        for definition, index, power in power_defs(pid):  # v0.49: 今持つ特殊能力
            effect = state.effects.power_effect(definition.id, power)
            if not isinstance(effect, types):
                continue
            if (effect.location == CONTINUOUS_ACTIVE and not is_active(pid)) or (effect.location == CONTINUOUS_BENCH and is_active(pid)):
                continue
            if effect.requires_confusion:
                blocked = exclusive.get(pid) != "confusion"
            elif not effect.blocked_by_status:
                blocked = False
            elif effect.status_at_attack and attack_status is not None:
                blocked = pid in attack_status
            else:
                blocked = pid in exclusive
            if blocked or [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(power)]:
                continue
            found.append((f"{definition.id}@power{index}", effect, power))
        return found

    def continuous_expected(attacker_pid: int | None, receiver_pid: int | None, attack_status: frozenset | None, *,
                            held_excluded: bool = False) -> list[tuple]:
        """ワザのダメージ（``attacker_pid`` → ``receiver_pid``）に当てはまる、常にはたらく特殊能力と「リフレクター」の変更効果（v0.46）:
        [(段階, 名前, 計算, しきい値, 数, 発生源のカード)]。ログから組み立てた場（場所・特殊状態・かがくへんかガス・持続する効果）で求める。

        v0.97: ``held_excluded`` は、受けるポケモンの持っている効果を除くワザ（スピードスター・ブラッキーとヤミカラスの「だましうち」。ログの ``ignore_defender_effects``）の
        ダメージ。受けるポケモンの持っている持続する効果と、受けるポケモン自身の常にはたらく特殊能力を集めない（エンジンが計算に使う ``EXCLUDE_DEFENDER_HELD`` の読み方。場の
        ほかのポケモンの特殊能力は残す。SS1・FA1 の比べで止まらなかったダメージだけがログにある）。［DARK df］・［NORMAL df］（同時にはたらくのは多くても 1 つ）は、持ち主ごとに
        同じ力がはたらいているポケモンが 2 匹以上なら当てはめない（1 つもはたらかない読み方。エンジンは DF1 で読み方の結果が同じことを確かめてから使う）。2 匹以上かは除く前に
        数える（除かれる受けるポケモン自身の力も、はたらいている候補）。与えるポケモンの色は今の色の読み方の最初（読み方で計算が変わるならエンジンが VS1 で止める）"""
        expected = []
        if attacker_pid not in in_play or receiver_pid not in in_play:
            return expected
        receiver_held = {} if held_excluded else alive
        for (effect_pid, _, _), info in receiver_held.items():
            # v0.84: 「パルスガード」（8 段階の、決まった数以上なら 0。リフレクターの前に集める）。しきい値は効果を与えたワザの登録（threshold_terms）
            if effect_pid == receiver_pid and info["kind"] == ZeroDamageAtLeast.kind and info["active_turn"] == turn_now:
                entry = state.effects.attack_entry(*_attack_key(info["effect"]))
                threshold = entry.effect.threshold_terms()[1]
                expected.append((8, f"{state.printed_def(info['source_card']).name_ja}（{ZeroDamageAtLeast.kind}）", ZERO_IF_AT_LEAST, None, threshold,
                                 info["source_card"]))
        for (effect_pid, _, _), info in receiver_held.items():
            if effect_pid == receiver_pid and info["kind"] == HalvedDamage.kind and info["active_turn"] == turn_now:
                expected.append((8, f"{state.printed_def(info['source_card']).name_ja}（{HalvedDamage.kind}）", HALVE_DOWN, None, 2, info["source_card"]))
        for (effect_pid, _, _), info in receiver_held.items():
            # v0.75: 「もろばバサミ」（8 段階の 2 倍。リフレクターのあとに集める）
            if effect_pid == receiver_pid and info["kind"] == DoubledDamage.kind and info["active_turn"] == turn_now:
                expected.append((8, f"{state.printed_def(info['source_card']).name_ja}（{DoubledDamage.kind}）", MULTIPLY, None, 2, info["source_card"]))
        for (effect_pid, _, _), info in receiver_held.items():
            # v0.92: 「いやなおと」（8 段階の加算。はたらき始める番から最後の番まで。期間の重なる 2 つは両方を加える）
            if effect_pid == receiver_pid and info["kind"] == ReceivedAttackDamageBonus.kind and info["active_turn"] <= turn_now <= info["until"]:
                expected.append((8, f"{state.printed_def(info['source_card']).name_ja}（{ReceivedAttackDamageBonus.kind}）", ADD, None, info["amount"],
                                 info["source_card"]))
        attacker_active = is_active(attacker_pid)
        # v0.97: 同時にはたらくのが多くても 1 つの特殊能力（［DARK df］・［NORMAL df］）の、持ち主と力ごとの、はたらいているポケモンの数（除く前に数える）
        copies = Counter((pokemon_owner.get(q), effect) for q in in_play for _, effect, _ in working_continuous(q, ContinuousPower, attack_status=attack_status)
                         if getattr(effect, "self_excluding", False))
        for pid in sorted(in_play, key=lambda q: (pokemon_owner.get(q), not is_active(q), q)):
            if held_excluded and pid == receiver_pid:
                continue  # v0.97: 受けるポケモン自身の常にはたらく特殊能力（効果を除くワザ）
            for key, effect, power in working_continuous(pid, ContinuousPower, attack_status=attack_status):
                label, source = f"{state.definitions[key.partition('@')[0]].name_ja}［{power.name_ja}］", top[pid]  # v0.49: 特殊能力を印刷したカードの名前
                if isinstance(effect, ZeroLargeDamageReceived) and pid == receiver_pid:
                    expected.append((8, label, ZERO_IF_AT_LEAST, None, effect.threshold, source))
                elif isinstance(effect, CapDamageFromBasic) and pid == receiver_pid and basic_in_text(attacker_pid, E.text_era(form_def(receiver_pid).id)):
                    # v0.297: 「たねポケモン」は説明の版で読む（v0.114。ネオより前の説明のエリカのミニリュウでは、場のベイビィポケモンもたねポケモン。ベイビィから進化したたねポケモンは
                    # 進化ポケモン）。版はエンジンの登録（effects.TEXT_ERAS。カードの説明の版の写し）を使う
                    expected.append((8, label, SET_IF_AT_LEAST, effect.threshold, effect.amount, source))
                elif isinstance(effect, HalveActiveAttackDamage) and attacker_active:
                    expected.append((2 if pid == attacker_pid else 8 if pid == receiver_pid else 6, label, HALVE_UP, None, 2, source))
                elif isinstance(effect, BonusDamageWhileConfused) and pid == attacker_pid:
                    expected.append((2, label, ADD, None, effect.amount, source))
                elif isinstance(effect, E.AddActiveDamageReceivedToNamedAttack) and pid == attacker_pid and attack_window is not None                         and state.definitions[_attack_key(attack_window["effect"])[0]].attacks[_attack_key(attack_window["effect"])[1]].name_ja == effect.attack_name:
                    # v0.99: ［PERFORM］（このカード自身の「めざめるパワー」に、前の番にバトル場で相手のワザから受けたダメージを 2 段階で加える。ベンチでだけ受けた分は加えない。両方の
                    # 場所で受けていればエンジンは PFM1 で止める）
                    active_part, bench_part = received_before(pid)
                    if active_part > 0 and bench_part > 0:
                        expected.append((2, label, "PFM1", None, 0, source))  # 止まるはずの場面（記録と合わない）
                    elif active_part > 0:
                        expected.append((2, label, ADD, None, active_part, source))
                elif isinstance(effect, E.NamedAttackDamageSetWhileLowHp) and pid == attacker_pid and attack_window is not None \
                        and attack_name_now() == effect.attack_name and hp_of(pid) - damage[pid] <= effect.remaining_hp:
                    # v0.117: ［きしかいせい］（このカード自身の「メガホーン」を、残りHPが決まった数以下なら 2 段階で「その数にする」）
                    expected.append((2, label, SET, None, effect.amount, source))
                elif isinstance(effect, E.AttackDamageBonusWithNamedFieldCount) and pid == attacker_pid \
                        and sum(1 for q in in_play if form_def(q).name_ja in effect.names) >= effect.at_least:
                    # v0.117: ［かえるのうた］（おたがいの場の今の姿の名前が決まったポケモンの数。うらのカードの名前は、エンジンが読むのは答えが変わるときだけだが、
                    # 数えた答えはすべての名前を数えたものと同じ）
                    expected.append((2, label, ADD, None, effect.amount, source))
                elif isinstance(effect, HalveDamageReceived) and pid == receiver_pid:
                    expected.append((8, label, HALVE_DOWN, None, 2, source))  # v0.47: ［カブトアーマー］
                elif pid == receiver_pid and V119_HARD_SHELL.fullmatch(power.text_ja.split("このカードが「ねむり")[0] if power.text_ja else ""):
                    # v0.119: ［かたいから］（8 段階。1 以上しきい値以下を、その数にする。文面の数）
                    matched = V119_HARD_SHELL.fullmatch(power.text_ja.split("このカードが「ねむり")[0])
                    expected.append((8, label, SET_IF_AT_MOST, int(matched.group(1)), int(matched.group(2)), source))
                elif pid == receiver_pid and power.text_ja and V119_SHELL_ARMOR.match(power.text_ja):
                    # v0.119: ［シェルアーマー］（8 段階の「-その数」。受けるポケモンの持ち主が使うかを選ぶ。使ったかはログの damage_option で照らす（continuous_damage_problems））
                    expected.append((8, label, "optional", None, -int(V119_SHELL_ARMOR.match(power.text_ja).group(1)), source))
                elif isinstance(effect, E.ReduceOwnGroupDamageFromType) and copies[(pokemon_owner.get(pid), effect)] == 1 \
                        and pokemon_owner.get(pid) == pokemon_owner.get(receiver_pid) and form_def(receiver_pid).name_group == effect.group \
                        and type_readings_now(attacker_pid)[0] is effect.attacker_type:
                    # v0.97: ［DARK df］・［NORMAL df］（持ち主の場の、今の姿の名前のグループが「アンノーン」のポケモンが、今の色が決まったタイプのポケモンから受ける。
                    # 受けるのがこの力を持つポケモン自身なら 8 段階、ほかは 6 段階の「-30」）
                    expected.append((8 if pid == receiver_pid else 6, label, ADD, None, -effect.amount, source))
        return expected

    def attack_name_now() -> str:
        """v0.117: 処理しているワザ（借りたワザならそのワザ）の名前。"""
        card_id, index = _attack_key(attack_window.get("copied") or attack_window["effect"])
        return state.definitions[card_id].attacks[index].name_ja

    def received_before(pid: int | None) -> tuple[int, int]:
        """v0.99: ログから組み立てた、ポケモン ``pid``（今のいちばん上のカード）が前の番（今の番の 1 つ前）に相手のワザから受けたダメージ（バトル場で受けた分, ベンチで受けた分）。"""
        return tuple(received_places.get((turn_now - 1, pid, top.get(pid)), (0, 0)))

    def fin_slap_problems(e: dict) -> list[str]:
        """v0.99: 「ひれがえし」（``PlusIfDamagedByAttackLastOpponentTurn``）のダメージの基本となる計算（1 段階）が、ワザを使ったポケモンが前の番に相手のワザによるダメージを受けていたなら
        目安の数字 + 追加、受けていなければ目安の数字（場所は問わない。ログから組み立てた受けたダメージで確かめる）。"""
        if e.get("retaliation"):
            return []
        key = _attack_key(attack_window.get("copied") or attack_window["effect"])
        entry = state.effects.attack_entry(*key)
        if entry is None or not isinstance(entry.effect, E.PlusIfDamagedByAttackLastOpponentTurn):
            return []
        steps = [tuple(step) for step in (e.get("steps") or ())]
        expected = state.definitions[key[0]].attacks[key[1]].damage + (entry.effect.bonus if sum(received_before(attack_window["pokemon_id"])) > 0 else 0)
        if not steps or steps[0][1] != expected:
            return [f"{e['turn']} 番の「ひれがえし」（ポケモン {attack_window['pokemon_id']}）の基本となるダメージ {steps[:1]} が、前の番に受けたダメージから求めた {expected} と違う"]
        return []

    def continuous_damage_problems(e: dict) -> list[str]:
        """ワザのダメージのログ（v0.46）の、常にはたらく特殊能力（なぞのかべ・ふしぎなバリアー・くつろぐかおり・きょうぼう）と「リフレクター」の記録。ログから組み立てた
        場で当てはまる効果（``continuous_expected``）が、その段階の記録に 1 回ずつあり（計算が 2 段階で終わったら 3 段階からあとはない）、当てはまらない効果の記録が
        なく、記録の数が直前の数から計算した数（しきい値・その数・半分の丸め・加える数）で、``damage_zero_at_least``・``damage_set_if_at_least``・``damage_halved``・
        ``modifiers`` が記録と合う。計算の順番の決定のない段階では、v0.45 までの効果 → リフレクター → 常にはたらく特殊能力の順。決定があれば選んだ順番。"""
        if e.get("retaliation"):
            ret = attack_window.get("ret")
            attacker_pid = ret["pokemon_id"] if ret is not None else None
        else:
            attacker_pid = attack_window["pokemon_id"]
        receiver_pid = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
        where = f"{e['turn']} 番のポケモン {attacker_pid} → {receiver_pid} のワザのダメージ"
        steps = [tuple(step) for step in (e.get("steps") or ())]
        early = [step for step in steps if str(step[0])[:2] in ("1 ", "2 ")]
        ended_early = bool(early) and early[-1][1] <= 0 and len(early) == len(steps)
        expected = [x for x in continuous_expected(attacker_pid, receiver_pid, attack_window.get("status_at_attack"),
                                                   held_excluded=bool(e.get("ignore_defender_effects")))  # v0.97
                    if not ended_early or x[0] <= 2]
        # v0.119: ［シェルアーマー］（使うかを選ぶ 8 段階の「-その数」）。はたらく力があれば、計算が 2 段階で終わらない限りログに damage_option（段階・発生源のカード・数・使ったか）が
        # ちょうど 1 つあり、使ったときだけ段階の記録がある（使わない計算の最終ダメージが 0 以下で選ぶ必要がないときはエンジンが聞かない。そのときは damage_option がない）
        optional = [x for x in expected if x[2] == "optional"]
        offered = [tuple(m) for m in e.get("damage_option", ())]
        option_problems = []
        if len(optional) > 1 or len(offered) > 1 or (offered and not optional):
            option_problems.append(f"{e['turn']} 番のポケモン {receiver_pid} のダメージの damage_option {offered} が、はたらく［シェルアーマー］ {[x[1] for x in optional]} と合わない")
        elif optional and offered and offered[0][:3] != (8, optional[0][5], optional[0][4]):
            option_problems.append(f"{e['turn']} 番のポケモン {receiver_pid} のダメージの damage_option {offered} が、［シェルアーマー］の段階・発生源・文面の数と合わない")
        used = bool(offered and offered[0][3])
        expected = [(x[0], x[1], ADD, None, x[4], x[5]) if x[2] == "optional" else x for x in expected if x[2] != "optional" or used]
        by_label = {f"{x[0]} {x[1]}": x for x in expected}
        labels = [f"{x[0]} {x[1]}" for x in expected]  # v0.92: 期間の重なる同じ名前の「いやなおと」は、同じ記録が 2 つある
        found = list(option_problems)  # v0.119
        power = attack_window.get("attack_power") if not e.get("retaliation") else None
        if power is not None and e.get("target", "opponent_active") == "opponent_active":
            # v0.88: ワザといっしょに使った特殊能力（［すいりょくはつでん］）の 2 段階の追加は、相手の対戦ポケモンへのダメージだけ。追加は 1 個につき登録の数の倍数（多い
            # エネルギーがなければ記録はない）。ほかの常にはたらく特殊能力の記録と分けて確かめる
            for i, step in enumerate(steps):
                if str(step[0]) == f"2 {power[0]}" and (i == 0 or step[1] - steps[i - 1][1] <= 0 or (step[1] - steps[i - 1][1]) % power[1]):
                    found.append(f"{where} の「{step[0]}」の追加 {step[1] - (steps[i - 1][1] if i else 0)} が、{power[1]} の正の倍数ではない")
            steps_for_continuous = [step for step in steps if str(step[0]) != f"2 {power[0]}"]
        else:
            steps_for_continuous = steps
        group = attack_window.get("group_power") if not e.get("retaliation") else None
        if group is not None and e.get("target", "opponent_active") == "opponent_active":
            # v0.118: ワザといっしょに使った［XXXXX］の 2・6 段階の追加（相手の対戦ポケモンへのダメージだけ）。量・段階は v118_close が確かめる。v0.122: 2 つ以上の力（［ANGER］）も
            groups = {f"［{name}］" for name in attack_window.get("group_powers", {group})}
            steps_for_continuous = [step for step in steps_for_continuous if str(step[0]).partition(" ")[2] not in groups]
        # v0.122: ［げんしのゆめ］の 6 段階（使った個体のワザなら 2・6 段階が決まらず PM2 で止まる）の追加は、v122_close が効果の数・相手の対戦ポケモンへのダメージかを確かめる
        # v0.124: ［わるいはどう］の 6 段階の追加は、v124_problems がコインの面と量を確かめる
        steps_for_continuous = [step for step in steps_for_continuous if str(step[0]).partition(" ")[2] not in ("［げんしのゆめ］", "［わるいはどう］")]
        recorded = [(i, step) for i, step in enumerate(steps) if step in steps_for_continuous and _v046_rank(str(step[0]).partition(" ")[2])]
        if any(by_label[label][:5] != x[:5] for label, x in zip(labels, expected)) or sorted(str(step[0]) for _, step in recorded) != sorted(labels):
            return found + [f"{where} の記録 {[step[0] for _, step in recorded]} が、当てはまる効果 {sorted(by_label)} と合わない"]
        for i, step in recorded:
            stage, _, operation, threshold, amount, _ = by_label[str(step[0])]
            before = steps[i - 1][1]
            per = state.rules.damage_per_counter
            value = (0 if before >= amount else before) if operation == ZERO_IF_AT_LEAST else \
                (amount if before >= threshold else before) if operation == SET_IF_AT_LEAST else \
                (amount if 1 <= before <= threshold else before) if operation == SET_IF_AT_MOST else \
                before if before <= 0 and operation in (HALVE_UP, HALVE_DOWN) else \
                ((before // per + 1) // 2 * per) if operation == HALVE_UP else (before // per // 2 * per) if operation == HALVE_DOWN else \
                before * amount if operation == MULTIPLY else amount if operation == SET else before + amount
            if step[1] != value:
                found.append(f"{where} の「{step[0]}」のあとの数 {step[1]} が、{before} から計算した {value} と違う")
        applied = [by_label[str(step[0])] for _, step in recorded]
        zero = sorted((x[0], x[5], x[4]) for x in applied if x[2] == ZERO_IF_AT_LEAST)
        capped = sorted((x[0], x[5], x[3], x[4]) for x in applied if x[2] == SET_IF_AT_LEAST)
        capped_small = sorted((x[0], x[5], x[3], x[4]) for x in applied if x[2] == SET_IF_AT_MOST)  # v0.119: ［かたいから］
        if sorted(tuple(m) for m in e.get("damage_set_if_at_most", ())) != capped_small:
            found.append(f"{where} の damage_set_if_at_most {e.get('damage_set_if_at_most')} が、記録した［かたいから］ {capped_small} と合わない")
        halved = sorted((x[0], x[5], "up" if x[2] == HALVE_UP else "down") for x in applied if x[2] in (HALVE_UP, HALVE_DOWN))
        if sorted(tuple(m) for m in e.get("damage_zero_at_least", ())) != zero \
                or sorted(tuple(m) for m in e.get("damage_set_if_at_least", ())) != capped \
                or sorted(tuple(m) for m in e.get("damage_halved", ())) != halved \
                or sorted(tuple(m) for m in e.get("damage_multiplied", ()) if m[0] != 2) != sorted((x[0], x[5], x[4]) for x in applied if x[2] == MULTIPLY) \
                or any((x[0], x[5], x[4]) not in [tuple(m) for m in e.get("damage_set", ())] for x in applied if x[2] == SET) \
                or any((x[0], x[5], x[4]) not in [tuple(m) for m in e.get("modifiers", ())] for x in applied if x[2] == ADD):
            found.append(f"{where} の damage_zero_at_least・damage_set_if_at_least・damage_halved・modifiers が、記録した効果 {[x[1] for x in applied]} と合わない")
        orders = {stage: tuple(labels) for stage, labels in e.get("step_orders", ())}
        for stage in sorted({int(str(step[0]).split(" ")[0]) for step in steps if str(step[0])[0].isdigit()}):
            at = [str(step[0]).partition(" ")[2] for step in steps if str(step[0]).split(" ")[0] == str(stage)]
            if stage in orders:
                if list(orders[stage]) != at or len(at) < 2:
                    found.append(f"{where} の {stage} 段階の並び {at} が、順番の決定で選んだ順番 {orders[stage]} と違う")
            elif [_v046_rank(label) for label in at] != sorted(_v046_rank(label) for label in at):
                found.append(f"{where} の {stage} 段階の並び {at} が、順番の決定がないのに集めた順番（v0.45 までの効果 → リフレクター → 常にはたらく特殊能力）でない")
        return found

    def received_power_expected(receiver_pid: int, source_pid: int | None, amount: int) -> tuple[int, tuple]:
        """特殊能力のダメージ（はんげき・わるいねぞう・こっそりかみつく。v0.46）を ``receiver_pid`` が ``source_pid`` から受けるときの、受けるダメージ全体を書く
        常にはたらく特殊能力（なぞのかべ・ふしぎなバリアー）を当てはめた数と記録（(発生源のカード, 計算, しきい値, 数)）。ログから組み立てた場で求める。"""
        applied = []
        for _, effect, _ in working_continuous(receiver_pid, (ZeroLargeDamageReceived, CapDamageFromBasic, HalveDamageReceived)):
            if isinstance(effect, HalveDamageReceived):
                # v0.47: ［カブトアーマー］（半分。切りすて）
                applied.append((top[receiver_pid], HALVE_DOWN, None, 2))
                amount = amount if amount <= 0 else amount // state.rules.damage_per_counter // 2 * state.rules.damage_per_counter
            elif isinstance(effect, ZeroLargeDamageReceived):
                applied.append((top[receiver_pid], ZERO_IF_AT_LEAST, None, effect.threshold))
                amount = 0 if amount >= effect.threshold else amount
            elif source_pid in in_play and form_def(source_pid).is_basic_pokemon:
                applied.append((top[receiver_pid], SET_IF_AT_LEAST, effect.threshold, effect.amount))
                amount = effect.amount if amount >= effect.threshold else amount
        return amount, tuple(applied)

    def received_power_problems(e: dict, receiver_pid: int, source_pid: int | None, registered: int) -> list[str]:
        """特殊能力のダメージのログ（counterattack・power_damage）の量と、受けるダメージを変える特殊能力の記録（v0.46。``amount_before``・``received_modifiers``。
        当てはめたときだけある）。"""
        expected, applied = received_power_expected(receiver_pid, source_pid, registered)
        recorded = tuple(tuple(m) for m in e.get("received_modifiers", ()))
        if not applied and not recorded and "amount_before" not in e:
            # 当てはめる特殊能力がないときは v0.45 までと同じ確かめと文（登録の量）
            if e["amount"] == registered:
                return []
            if e["kind"] == "counterattack":
                return [f"{e['turn']} 番の「はんげき」の量 {e['amount']} が、登録の {registered} と違う"]
            return [f"{e['turn']} 番の power_damage（{e['power']} → ポケモン {receiver_pid}）が、場に出たときに相手の場のポケモンにダメージを与える特殊能力の処理と合わない"]
        if e["amount"] != expected or recorded != applied or (("amount_before" in e) != bool(applied)) \
                or (applied and e["amount_before"] != registered):
            return [f"{e['turn']} 番の {e['kind']}（→ ポケモン {receiver_pid}）の量 {e['amount']}・記録 {recorded} が、登録の {registered} に受けるポケモンの"
                    f"特殊能力 {applied} を当てはめた {expected} と合わない"]
        return []

    def source_of(e: dict) -> dict | None:
        """イベント ``e``（判定・ダメージ・はんげき）を起こしたワザ（v0.12）: 今の番のワザ（attack_window）か、その中の「ほのおのかべ」
        （attack_window["ret"]。ワザを使ったポケモンは R団のファイヤー）。どちらでもなければ None。"""
        if attack_window is None:
            return None
        keys = (e.get("effect"), e.get("attacker"), e.get("attacker_pokemon_id"))
        if keys == (attack_window["effect"], attack_window["player"], attack_window["pokemon_id"]):
            return attack_window
        if keys == (attack_window.get("copied"), attack_window["player"], attack_window["pokemon_id"]):
            # v0.50: 相手のワザを自分のワザとして使ったワザ（ゆびをふる・ちょうのうりょく）の判定の effect は、使ったワザ（copied。v0.44 の約束）。v0.49 までは、
            # まねたワザで「とうめい」のポケモンにダメージ・効果を与える対戦がなかった
            return attack_window
        ret = attack_window["ret"]
        if ret is not None and keys == (ret["effect"], ret["player"], ret["pokemon_id"]):
            return ret
        return None

    def received(e: dict, pid: int, element: str, *, blocked: str | None = None) -> None:
        """ワザの要素 ``element`` のダメージ・効果を、ポケモン ``pid`` が受けた（v0.9）。はたらいている「とうめい」があれば、その前に
        このワザでの判定があって「受ける」こと。"""
        if attack_window is None or pid not in in_play:
            return
        reception = attack_window["reception"]
        if e.get("retaliation"):
            # v0.12: 「ほのおのかべ」のダメージは R団のファイヤーのワザによるダメージ（「とうめい」の判定は、そのワザで 1 回）
            if attack_window["ret"] is None:
                return
            reception = attack_window["ret"]["reception"]
        if element != DAMAGE_ELEMENT:
            problems.extend(v103_received(e, pid, element))  # v0.103: ［ニュートラルシールド］（ダメージは v103_problems が 0 も含めて確かめる）
        if reception.get(pid) is False:
            problems.append(f"{e['turn']} 番のワザで「とうめい」により受けないと決まったポケモン {pid} が {element} を受けた（{e['kind']}）")
        elif pid not in reception:
            key, blocked_by = evasion(pid, blocked=blocked)
            if key is not None and blocked_by is None:
                problems.append(f"{e['turn']} 番のワザの {element} を、はたらいている「とうめい」のポケモン {pid} が判定（evade_check）なしで受けた")


    def v100_attack_name(key: str | None) -> str | None:
        if key is None:
            return None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        return None if definition is None or index >= len(definition.attacks) else definition.attacks[index].name_ja

    def v100_effect(key: str | None):
        entry = state.effects.attack_entry(*_attack_key(key)) if key is not None else None
        return None if entry is None else entry.effect

    def v100_perish_start(e: dict, key: str) -> None:
        """v0.100: ほろびのうた（``KnockOutIfAsleepAndReceived``）を処理するワザ: ログから組み立てた相手の対戦ポケモンの今のねむりと、前の自分の番（2 つ前の番）のやみのひとみの受け方から、
        「きぜつ」するはずか・止まるはずか（PSG1。止まれば、このワザはログにない）を決める。"""
        effect = v100_effect(key)
        if not isinstance(effect, E.KnockOutIfAsleepAndReceived):
            return
        target = active_of.get(1 - e["player"])
        asleep = exclusive.get(target) == "sleep"
        receipt = v100_night_eyes.get((e["turn"] - 2, target))
        v100_due["perish"] = {"turn": e["turn"], "target": target, "expected": asleep and receipt == "received", "prevented": False, "knocked": False}
        if asleep and receipt == "undetermined":
            problems.append(f"{e['turn']} 番のほろびのうた（相手 {target}）が、前の自分の番のやみのひとみの受け方が決まらない（PSG1。止まるはず）のに処理された")

    def v100_problems(e: dict) -> list[str]:
        """v0.100: スケッチ（``UseLastOpponentAttack``）の切りかえ・何もしない・失敗と、やみのひとみの受け方・ほろびのうたの「きぜつ」を、ログから組み立て直して確かめる。"""
        found: list[str] = []
        kind = e["kind"]
        turn = e.get("turn")
        if kind == "attack" and attack_window is not None:
            key = attack_window["effect"]
            v100_attacks[turn] = [e["player"], key, None]
            v100_due["sketch"] = (turn, attack_window["pokemon_id"]) if isinstance(v100_effect(key), E.UseLastOpponentAttack) else None
            v100_due["perish"] = None
            v100_perish_start(e, key)
        elif kind == "copy_attack" and attack_window is not None:
            if turn in v100_attacks:
                v100_attacks[turn][2] = e["copied"]
            if "used_turn" in e:
                due, v100_due["sketch"] = v100_due["sketch"], None
                record = v100_attacks.get(e["used_turn"])
                if due is None or due[1] != e["pokemon_id"] or e["used_turn"] != turn - 1:
                    found.append(f"{turn} 番の copy_attack（used_turn {e['used_turn']}）が、この番のスケッチのものではない")
                elif record is None or record[0] == e["player"] or record[2] is not None or record[1] != e["copied"]:
                    found.append(f"{turn} 番のスケッチで使ったワザ {e['copied']} が、ログの前の相手の番の宣言したワザ {record}（まねたワザでない）ではない")
                elif v100_entered.get(e["pokemon_id"], turn) >= turn - 1:
                    found.append(f"{turn} 番にスケッチを使ったポケモン {e['pokemon_id']} が、前の相手の番の始めから場にいない（{v100_entered.get(e['pokemon_id'])} 番に場に出た）")
                elif e.get("used_by") is not None and e["used_by"] not in v100_entered:
                    found.append(f"{turn} 番のスケッチの used_by {e['used_by']} が、ログの場のポケモンの番号ではない")
            v100_perish_start(e, e["copied"])
        elif kind == "sketch_none":
            due, v100_due["sketch"] = v100_due["sketch"], None
            if due is None or due[1] != e["pokemon_id"] or turn - 1 in v100_attacks and v100_attacks[turn - 1][0] != e["player"]:
                found.append(f"{turn} 番のスケッチが何もしなかったが、ログの前の相手の番にワザ {v100_attacks.get(turn - 1)} がある（またはスケッチのワザではない）")
            elif v100_entered.get(e["pokemon_id"], turn) >= turn - 1:
                found.append(f"{turn} 番に何もしなかったスケッチのポケモン {e['pokemon_id']} が、前の相手の番の始めから場にいない")
        elif kind == "attack_failed" and e.get("reason") == "not_in_play":
            due, v100_due["sketch"] = v100_due["sketch"], None
            pid = e["pokemon_id"]
            seen = v100_field.get((turn - 1, e["player"]))
            if due is None or due[1] != pid or seen is None or v100_entered.get(pid) != turn or top.get(pid) in seen or v100_face_down.get((turn - 1, e["player"]), 0):
                found.append(f"{turn} 番のスケッチの失敗（ポケモン {pid}・{v100_entered.get(pid)} 番に場に出た）が、前の相手の番に場にいなかったポケモンのものではない")
        elif kind in ("confusion_damage", "attack_failed") and attack_window is not None:
            v100_due["sketch"] = None  # こんらんの「うら」・手順 4 の失敗（ワザの効果を処理しない）
            v100_due["perish"] = None
        if kind in ("special_condition", "special_condition_prevented") and e.get("condition") == "sleep" and attack_window is not None:
            effective = attack_window.get("copied") or attack_window["effect"]
            if v100_attack_name(effective) == "やみのひとみ" and e.get("player") != attack_window["player"]:
                v100_night_eyes[(turn, e["pokemon_id"])] = "undetermined" if attack_window.get("copied") else "received"
        if kind == "effect_prevented" and e.get("element") == "sleep" and attack_window is not None \
                and v100_attack_name(attack_window.get("copied") or attack_window["effect"]) == "やみのひとみ" and e.get("persistent_effect") != AttackBarrier.kind:
            v100_night_eyes.setdefault((turn, e["pokemon_id"]), "undetermined")  # 効果だけを無効にする効果（エフェクトガードなど）
        perish = v100_due["perish"]
        if kind in ("effect_prevented", "attack_evaded") and e.get("element") == E.KNOCK_OUT_ELEMENT:
            if perish is None or e["pokemon_id"] != perish["target"]:
                found.append(f"{turn} 番の「きぜつ」の効果の無効（ポケモン {e['pokemon_id']}）が、ほろびのうたの相手のものではない")
            else:
                perish["prevented"] = True
        if kind == "effect_knock_out":
            if perish is None or not perish["expected"] or perish["prevented"] or e["target_pokemon_id"] != perish["target"]:
                found.append(f"{turn} 番のワザの効果の「きぜつ」（ポケモン {e['target_pokemon_id']}）が、ログから組み立てた、ねむりで前の自分の番にやみのひとみを受けていた相手ではない")
            else:
                perish["knocked"] = True
                effect_knocked.add(e["target_pokemon_id"])
        if kind in ("turn_end", "game_end", "halted"):
            if v100_due["sketch"] is not None:
                found.append(f"{v100_due['sketch'][0]} 番のスケッチ（ポケモン {v100_due['sketch'][1]}）が、切りかえ・何もしない・失敗のどれでもない")
            if perish is not None and perish["expected"] and not perish["prevented"] and not perish["knocked"]:
                found.append(f"{perish['turn']} 番のほろびのうたで、ねむりで前の自分の番にやみのひとみを受けていた相手 {perish['target']} が「きぜつ」していない")
            v100_due["sketch"] = v100_due["perish"] = None
        return found

    def keep_holders(owner: int) -> list[int] | None:
        """v0.101: ログから組み立てた今の場で、プレイヤー ``owner`` の場ではたらいている［KEEP］（``VoidOpponentEnergyDiscardOnGroup``）を持つポケモンの番号（小さい順。場所・
        かがくへんかガスは ``working_continuous``。エンジンの ``energy_discard_void`` を読まない）。おたがいの場の特殊能力を止める期限のある効果（``goop_gases``）がはたらいて
        いれば、ログからは決めない（None。確かめを飛ばす）。"""
        if goop_gases:
            return None
        return sorted(pid for pid in in_play if pokemon_owner.get(pid) == owner and pid not in face_down_pids  # うらのカードの力ははたらかない
                      and working_continuous(pid, E.VoidOpponentEnergyDiscardOnGroup))

    def wr_power_holders(receiver_pid: int, owner: int) -> tuple[list[int], list[int]] | None:
        """v0.102: ログから組み立てた今の場で、ポケモン ``receiver_pid``（持ち主 ``owner``）がダメージを受ける時に、(弱点, 抵抗力) の影響を受けなくする、はたらいている力を持つ
        ポケモンの番号（小さい順）。［グリーンシールド］（``IgnoreWeaknessForOwnType``）は持ち主の場の力で、受けるポケモンの今の色の読み方がその型のタイプのとき、［ニュートラルダメージ］
        （``IgnoreWeaknessResistanceForActives``）はお互いの場の力で、受けるポケモンがバトル場にいるとき（場所・特殊状態・かがくへんかガスは ``working_continuous``。エンジンの
        ``weakness_resistance_ignored`` を読まない）。まきちらせ!ベトベトガスなど（``goop_gases``）がはたらく・色の読み方で答えが変わるなら、ログからは決めない（None）。"""
        if goop_gases or receiver_pid not in in_play:
            return None
        neutral: list[int] = []
        shields: dict = {}
        for pid in in_play:
            if pid in face_down_pids:
                continue  # うらのカードの力ははたらかない
            neutral += [pid for _ in working_continuous(pid, E.IgnoreWeaknessResistanceForActives)]
            if pokemon_owner.get(pid) == owner:
                for _, effect, _ in working_continuous(pid, E.IgnoreWeaknessForOwnType):
                    shields.setdefault(effect.pokemon_type, []).append(pid)
        active = is_active(receiver_pid)
        answers = {tuple(sorted((neutral if active else []) + shields.get(color, []))) for color in type_readings_now(receiver_pid)}
        if len(answers) != 1:
            return None
        return list(answers.pop()), sorted(neutral) if active else []

    def v102_problems(e: dict) -> list[str]:
        """v0.102: ダメージ（``damage``）・こんらんのダメージ（``confusion_damage``）のログの弱点・抵抗力が、ログから組み立てた場ではたらく、影響を受けなくする力
        （``wr_power_holders``）と合うかを確かめる。はたらく力があれば、その段階を当てはめていないこと・書いた力（``weakness_ignored_by_powers``・``resistance_ignored_by_powers``）が
        それと同じこと、力がなければ当てはめていた（ワザを使うポケモンの色が 1 つで、その色が弱点・抵抗力。スタジアム・ワザの説明・2 段階で終えた場合を除く）のに書いていないことが
        ないこと。"""
        kind = e["kind"]
        if kind not in ("damage", "confusion_damage") or (kind == "damage" and attack_window is None):
            return []
        found: list[str] = []
        pid = e.get("pokemon_id", ids.get(e["pokemon"]))
        # v0.119: ワザで与えた期限のある効果（「なぞのこうせん」）の記録は (ワザを使ったポケモンの番号, ワザ) で、特殊能力の記録と分ける（v119_problems が確かめる）
        logged_w = sorted(source[0] for source in e.get("weakness_ignored_by_powers", ()) if "#" not in str(source[1]))
        logged_r = sorted(source[0] for source in e.get("resistance_ignored_by_powers", ()))
        if e.get("ignore_weakness_resistance") or e.get("ignore_defender_effects"):
            if logged_w or logged_r:
                found.append(f"{e['turn']} 番の弱点・抵抗力に関係ないダメージ（ポケモン {pid}）に、影響を受けなかった力 {logged_w}・{logged_r} が書かれている")
            return found
        holders = wr_power_holders(pid, e["player"])
        if holders is None:
            return found
        weak, resist = holders
        if e["weakness"] and weak:
            found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）に、［グリーンシールド］・［ニュートラルダメージ］（ポケモン {weak}）がはたらくのに弱点を当てはめた")
        if e["resistance"] and resist:
            found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）に、［ニュートラルダメージ］（ポケモン {resist}）がはたらくのに抵抗力を当てはめた")
        if logged_w and logged_w != weak:
            found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）の弱点の影響を受けなかった力 {logged_w} が、ログから組み立てたはたらく力 {weak} と違う")
        if logged_r and logged_r != resist:
            found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）の抵抗力の影響を受けなかった力 {logged_r} が、ログから組み立てたはたらく力 {resist} と違う")
        attacker = pid if kind == "confusion_damage" else (None if e.get("retaliation") else attack_window["pokemon_id"])
        if attacker is not None and attacker in in_play and stadium_zone is None and not e.get("stopped_after_step_2"):
            colors = type_readings_now(attacker)
            if weak and not logged_w and len(colors) == 1 and colors[0] is not None and colors[0] is weakness_now(pid):
                found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）で、力（ポケモン {weak}）がなければ当てはめていた弱点を、影響を受けなかった力として書いていない")
            if resist and not logged_r and not e.get("ignore_resistance") and len(colors) == 1 and colors[0] is not None and colors[0] is resistance_now(pid):
                found.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）で、力（ポケモン {resist}）がなければ当てはめていた抵抗力を、影響を受けなかった力として書いていない")
        return found

    def v103_shield(pid: int | None, owner: int | None) -> bool | None:
        """v0.103: ログから組み立てた今の場で、ポケモン ``pid``（持ち主 ``owner``）自身の［ニュートラルシールド］（``EvolvedOpponentAttackImmunity``）がはたらいているか（場所・
        特殊状態・かがくへんかガスは ``working_continuous``。エンジンの ``first_void``・``from_evolved_opponent`` を読まない）。おたがいの場の特殊能力を止める期限のある効果
        （``goop_gases``）・ふしぎなガス・スタンウェーブがはたらく間は、ログからは決めない（None。確かめを飛ばす）。持っていなければ False。"""
        if pid is None or pid not in in_play or pokemon_owner.get(pid) != owner or pid in face_down_pids:
            return False
        if not any(isinstance(state.effects.power_effect(definition.id, power), E.EvolvedOpponentAttackImmunity) for definition, _, power in power_defs(pid)):
            return False
        if goop_gases or v103_strange_gases or any(key[0] == pid and info["kind"] in (PowersStopped.kind, "bench_powers_stopped") for key, info in alive.items()):  # v0.114
            return None
        return bool(working_continuous(pid, E.EvolvedOpponentAttackImmunity))

    def v103_source(e: dict) -> tuple[int, int, bool | None] | None:
        """v0.103: ログ ``e``（ワザの分類のダメージ・効果・その無効）の発生元（使い手, 個体, 今の姿が進化ポケモンか）。返す効果のダメージ（``retaliation``・今の返す効果の
        ``effect``）なら返す側、ほかは今のワザを使ったポケモン（まねたワザも使ったポケモン）。今の姿はログから組み立てた場の ``form_def``（場をはなれていればワザの宣言の時点の
        記録）。ワザの外なら None。"""
        if attack_window is None:
            return None
        ret = attack_window["ret"]
        if ret is not None and e.get("retaliation"):
            source, player = ret["pokemon_id"], ret["player"]
            evolved = evolved_in_play(source) if source in in_play else None
        else:
            source, player = attack_window["pokemon_id"], attack_window["player"]
            evolved = evolved_in_play(source) if source in in_play else attack_window.get("v103_evolved")
        return player, source, evolved

    def v103_received(e: dict, pid: int, element: str) -> list[str]:
        """v0.103: 相手の進化ポケモンのワザの要素 ``element`` を、はたらいている［ニュートラルシールド］のポケモン ``pid`` が受けた（無効にしていない）ログがないか。"""
        found = v103_source(e)
        if found is None or pid not in in_play:
            return []
        player, source, evolved = found
        owner = pokemon_owner.get(pid)
        if owner == player or not evolved or (element == DAMAGE_ELEMENT and e.get("ignore_defender_effects")):
            return []  # 自分のワザ・たねポケモン（記録のない発生元を含む）・受けるポケモン自身の持っている効果を除くワザ（スピードスターなど）
        if v103_shield(pid, owner):
            return [f"{e['turn']} 番の相手の進化ポケモン（{source}）のワザの {element}（{e['kind']}）を、はたらいている［ニュートラルシールド］のポケモン {pid} が受けた"]
        return []

    def v103_problems(e: dict) -> list[str]:
        """v0.103: ［ニュートラルシールド］で無効にしたログ（``damage_prevented``・``effect_prevented`` の ``neutral_shield``）が、ログから組み立てた場の、受けるポケモン自身の
        はたらく力・相手の使い手・今の姿が進化ポケモンの発生元（ワザを使ったポケモンか返す側。ログの ``attacker``・``attacker_pokemon_id`` と照らす）であることと、そうなのに
        ワザのダメージ（0 を含む）を受けたログがないことを確かめる（効果の要素は ``received`` が確かめる）。"""
        kind = e["kind"]
        if kind == "attack" and attack_window is not None:
            # 宣言の時点の今の姿（ワザの途中で場をはなれた発生元の、続く要素の確かめに使う。エンジンが要素の始めに記録するのと別に、ログから求める）
            source = attack_window["pokemon_id"]
            attack_window["v103_evolved"] = evolved_in_play(source) if source in in_play else None
            return []
        found: list[str] = []
        if kind in ("damage_prevented", "effect_prevented") and e.get("persistent_effect") == NEUTRAL_SHIELD_KIND:
            pid, owner = e["pokemon_id"], e["player"]
            source = v103_source(e)
            where = f"{e['turn']} 番の［ニュートラルシールド］で無効にした {kind}（ポケモン {pid}）"
            if source is None:
                return [f"{where} が、ワザ（返す効果を含む）の処理の中にない"]
            if e.get("retaliation"):
                ret = attack_window["ret"]
                if ret is None or ret["damage_seen"] or e.get("effect") != ret["effect"] or e["pokemon_id"] != attack_window["pokemon_id"]:
                    found.append(f"{where}: 返す効果（retaliation）のダメージの前に、その返す効果がない・2 回目・受けたのがワザを使ったポケモンではない")
                else:
                    ret["damage_seen"] = True
            player, source_pid, evolved = source
            if (e.get("attacker"), e.get("attacker_pokemon_id")) != (player, source_pid):
                found.append(f"{where} の発生元 {(e.get('attacker'), e.get('attacker_pokemon_id'))} が、ログから組み立てた発生元 {(player, source_pid)} と違う")
            if player == owner:
                found.append(f"{where} の発生元が、受けるポケモンの持ち主のワザ")
            if evolved is False:
                found.append(f"{where} の発生元 {source_pid} の今の姿が、進化ポケモンではない")
            if top.get(pid) != e.get("source_card") and disguised.get(pid) != e.get("source_card"):
                found.append(f"{where} の力のもと {e.get('source_card')} が、受けるポケモン自身ではない")
            if v103_shield(pid, owner) is False:
                found.append(f"{where} に、ログから組み立てた場ではたらく［ニュートラルシールド］がない")
            return found
        if kind == "damage" and attack_window is not None:
            pid = e.get("pokemon_id", ids.get(e["pokemon"]))
            found.extend(v103_received(e, pid, DAMAGE_ELEMENT))
        return found

    def v104_effect(key: str | None):
        """v0.104: ワザのログの ``effect``（処理したワザ）の登録の実装（なければ None）。"""
        if key is None:
            return None
        entry = state.effects.attack_entry(*_attack_key(key))
        return None if entry is None else entry.effect

    def v104_heal(w: dict, e: dict, effect) -> list[str]:
        """v0.104: 回復のワザの ``attack_heal`` の対象と数を、宣言の時点からログで組み立てたダメージ（このログの前の ``damage``）と、このワザのコインのログから求めた数と照らす
        （エンジンの ``HealCounters``・``TargetHeal``・``OptionalHealSelf`` を読まない）。"""
        per = state.rules.damage_per_counter
        pid, key = e["pokemon_id"], e["effect"]
        have = damage[pid] // per
        where = f"{e['turn']} 番の {key} の attack_heal（ポケモン {pid}・{e['counters']} 個）"
        if isinstance(effect, E.HealBothActivesThenSleep):
            target, expected = pid in (w["pid"], w["opponent"]), min(effect.counters, have)
            if pid == w["opponent"] and w["damage"].get(w["pid"], 0) >= per and w["pid"] not in [h for h, _ in w["healed"]] \
                    and (w["pid"], E.HEAL_ELEMENT) not in w["unreached"]:
                return [f"{where}: 自分（ポケモン {w['pid']}）からとりのぞく前に、相手からとりのぞいた"]
        elif isinstance(effect, E.CoinChooseOwnPokemonHealAll):
            target, expected = pokemon_owner.get(pid) == w["player"] and (w["flips"][key], w["heads"][key]) == (1, 1), have
        elif isinstance(effect, E.CoinsHealSelfTimes):
            target, expected = pid == w["pid"] and w["flips"][key] == effect.coins, min(effect.per * w["heads"][key], have)
        elif isinstance(effect, E.HealAllSelfThenSelfSleep):
            target, expected = pid == w["pid"], have
        elif isinstance(effect, (E.OptionalHealSelf, E.HealSelfWithoutDamage)):
            target, expected = pid == w["pid"], min(effect.counters, have)
        else:
            return []
        found = []
        if not target or e["counters"] != expected or expected <= 0 or e["damage_before"] != damage[pid]:
            found.append(f"{where} が、そのワザでとりのぞくポケモン・ログから組み立てたダメージ {damage[pid]}・コイン（{w['flips'][key]} 枚・「おもて」{w['heads'][key]}）"
                         f"の数 {expected} と合わない")
        if pid in [h for h, _ in w["healed"]] or (pid == w["pid"] and w["declined"]):
            found.append(f"{where}: 1 回のワザで同じポケモンから 2 回とりのぞいた（取り除かなかったあとを含む）")
        if isinstance(effect, E.CoinChooseOwnPokemonHealAll) and w["healed"]:
            found.append(f"{where}: 選んだ 1 匹のほかのポケモンからもとりのぞいた")
        w["healed"].append((pid, e["counters"]))
        return found

    def v104_complete(w: dict) -> list[str]:
        """v0.104: 回復のワザの処理が終わったところ（番の終わり・対戦の終わり）で、宣言の時点の場から決まる回復・取り除くかの決定・特殊状態の回復・ねむりが、受けなかったログ
        （``attack_evaded``・``effect_prevented``・``special_condition_prevented``）のほかは欠けていないかを確かめる。こんらん・手順 4 のコインでワザが失敗したら、何もとりのぞかない。"""
        effect = v104_effect(w["copied"] or w["effect"])
        if not isinstance(effect, V104_HEAL_TYPES):
            return []
        per = state.rules.damage_per_counter
        key = w["copied"] or w["effect"]
        where = f"{w['turn']} 番の {key}（ワザを使ったポケモン {w['pid']}）"
        healed = dict(w["healed"])
        if w["interrupted"]:
            return [f"{where}: 失敗したワザでとりのぞいた・取り除くかを決めた"] if healed or w["declined"] else []
        found = []

        def must_heal(pid: int | None, count: int) -> None:
            if pid is not None and count > 0 and pid not in healed and (pid, E.HEAL_ELEMENT) not in w["unreached"]:
                found.append(f"{where}: ポケモン {pid}（宣言の時点のダメージ {w['damage'].get(pid)}）から、とりのぞいていない（{count} 個のはず）")

        def must_sleep(pid: int | None) -> None:
            if pid is not None and pid not in w["slept"] and (pid, E.SLEEP) not in w["unreached"]:
                found.append(f"{where}: ポケモン {pid} を「ねむり」にしていない（とりのぞけなかったことで省かない）")

        have = w["damage"].get(w["pid"], 0) // per
        if isinstance(effect, E.HealSelfWithoutDamage):
            must_heal(w["pid"], min(effect.counters, have))
        elif isinstance(effect, E.CoinsHealSelfTimes):
            if w["flips"][key] != effect.coins:
                found.append(f"{where}: コインが {w['flips'][key]} 枚（いつも {effect.coins} 枚。とりのぞける数で減らさない）")
            must_heal(w["pid"], min(effect.per * w["heads"][key], have))
        elif isinstance(effect, E.HealAllSelfThenSelfSleep):
            must_heal(w["pid"], have)
            must_sleep(w["pid"])
            had = ({w["status"]} if w["status"] is not None else set()) | ({E.POISON} if w["poisoned"] else set())
            missing = (had & set(effect.cures)) - w["cured"]
            if missing and (w["pid"], E.CURE_ELEMENT) not in w["unreached"]:
                found.append(f"{where}: 宣言の時点の特殊状態 {sorted(missing)} を回復させていない")
            if w["cured"] - set(effect.cures):
                found.append(f"{where}: 説明が書かない特殊状態 {sorted(w['cured'] - set(effect.cures))} を「回復」させた（cured）")
        elif isinstance(effect, E.HealBothActivesThenSleep):
            must_heal(w["pid"], min(effect.counters, have))
            must_heal(w["opponent"], min(effect.counters, w["damage"].get(w["opponent"], 0) // per))
            must_sleep(w["opponent"])
            if w["pid"] in w["slept"]:
                found.append(f"{where}: 自分を「ねむり」にした（相手だけ）")
        elif isinstance(effect, E.OptionalHealSelf):
            decided = (w["pid"] in healed) + len(w["declined"]) + ((w["pid"], E.HEAL_ELEMENT) in w["unreached"])
            if decided != (1 if have > 0 else 0):
                found.append(f"{where}: 宣言の時点のダメージカウンター {have} 個に対して、取り除いた・取り除かなかった・受けなかったログが {decided} 個")
        elif isinstance(effect, E.CoinChooseOwnPokemonHealAll) and (w["flips"][key] != 1 or (w["heads"][key] == 0 and healed)):
            found.append(f"{where}: コイン {w['flips'][key]} 枚・「おもて」{w['heads'][key]} 枚で、とりのぞいたポケモン {sorted(healed)}")
        return found

    def v104_problems(e: dict) -> list[str]:
        """v0.104: 回復のワザ（あまいみつ・ミルクのみ・おひるね・ひとやすみ・かいふく・ねむる・やさしいうた。相手のワザとして使ったものも）の、とりのぞいた対象と数・取り除くかの
        決定・特殊状態の回復・ねむり、フラワーダンスの基本となるダメージを、ログから組み立てた場（宣言の時点のダメージ・特殊状態・今の姿の名前）とこのワザのコインのログから独立に
        確かめる（エンジンの ``HealCounters``・``TargetHeal``・``OptionalHealSelf``・``counted_pokemon`` を読まない）。"""
        nonlocal v104_window
        kind = e["kind"]
        if kind == "attack":
            if attack_window is None:
                return []
            pid, player = attack_window["pokemon_id"], attack_window["player"]
            opponent = active_of.get(1 - player)
            v104_window = {"turn": e["turn"], "player": player, "pid": pid, "opponent": opponent, "effect": attack_window["effect"], "copied": None,
                           "damage": {p: damage.get(p, 0) for p in (pid, opponent) if p is not None}, "status": exclusive.get(pid), "poisoned": pid in poisoned,
                           "flips": Counter(), "heads": Counter(), "healed": [], "declined": [], "unreached": set(), "interrupted": False, "cured": set(),
                           "slept": set(), "counted": False}
            return []
        w = v104_window
        if w is None:
            return []
        if kind in ("turn_end", "game_end", "halted"):
            v104_window = None
            return [] if kind == "halted" else v104_complete(w)
        key = e.get("effect")
        mine = key is not None and key in (w["effect"], w["copied"])
        found: list[str] = []
        if kind == "copy_attack" and key == w["effect"]:
            w["copied"] = e["copied"]
        elif kind in ("confusion_damage", "attack_failed"):
            w["interrupted"] = True
        elif kind == "coin_flip" and e.get("source") == "attack" and mine:
            w["flips"][key] += 1
            w["heads"][key] += e["result"] == "heads"
        elif kind == "esp_redo" and mine:
            w["flips"][key], w["heads"][key] = len(e["redone"]), list(e["redone"]).count("heads")  # やり直したコインだけを使う
        elif kind in ("attack_evaded", "effect_prevented", "flee_effect_skipped") and mine and e.get("element") is not None:
            w["unreached"].add((e["pokemon_id"], e["element"]))
        elif kind == "special_condition_prevented" and mine:
            w["unreached"].add((e["pokemon_id"], e["condition"]))
        elif kind == "attack_heal" and mine:
            found.extend(v104_heal(w, e, v104_effect(key)))
        elif kind == "attack_heal_declined":
            effect = v104_effect(key) if mine else None
            per = state.rules.damage_per_counter
            if not isinstance(effect, E.OptionalHealSelf) or e["pokemon_id"] != w["pid"] or damage[w["pid"]] < per \
                    or e["counters"] != min(effect.counters, damage[w["pid"]] // per) or w["declined"] or w["pid"] in [h for h, _ in w["healed"]]:
                found.append(f"{e['turn']} 番の attack_heal_declined（ポケモン {e['pokemon_id']}）が、ダメージカウンターののっている使い手の、取り除くかを選ぶワザの 1 回の決定ではない")
            w["declined"].append(e["pokemon_id"])
        elif kind == "special_conditions_removed" and mine and e.get("reason") == "cured" and e["pokemon_id"] == w["pid"]:
            w["cured"].update(e["conditions"])
        elif kind == "special_condition" and mine and e.get("condition") == E.SLEEP:
            w["slept"].add(e["pokemon_id"])
        elif kind == "damage" and not e.get("retaliation") and e["player"] != w["player"] and not w["counted"]:
            effect = v104_effect(w["copied"] or w["effect"])
            if isinstance(effect, E.OwnNamedPokemonCountDamage):
                w["counted"] = True
                own = [p for p in in_play if pokemon_owner.get(p) == w["player"]]
                if not any(p in face_down_pids for p in own):
                    count = sum(1 for p in own if form_def(p).name_ja in effect.names)
                    base = e["steps"][0][1] if e.get("steps") else None
                    if base != count * effect.per:
                        found.append(f"{e['turn']} 番の {w['copied'] or w['effect']} の基本となるダメージ {base} が、ログから組み立てた自分の場の {effect.names} の数 {count} × "
                                     f"{effect.per} と違う")
        return found

    def v105_units(pid: int | None) -> int | None:
        """v0.105: ログから組み立てた、ポケモン ``pid`` についている「エネルギー」の個数（基本エネルギーカードは 1 個、特殊エネルギーは登録の実装の出す個数。カードの枚数ではない）。
        個数を変える効果（［おいしげる］・［きせきのかぜ］・［エネエネ］）がはたらきうる場・うらのカードでは None（確かめない）。"""
        if pid is None or pid not in in_play or pid in face_down_pids:
            return None
        if any(working_continuous(holder, (E.DoubleTypeEnergyCards, E.MiraculousWind)) for holder in in_play):
            return None
        cards = energy.get(pid, [])
        if any(uid in converted_units for uid in cards):
            return None
        return sum(len(state.effects.energy_effect(state.printed_def(uid)).units()) if state.printed_def(uid).is_special_energy else 1 for uid in cards)

    def v105_complete(w: dict) -> list[str]:
        """v0.105: 1 回のワザの処理が終わったところで、コイン・分岐・ダメージ・回復・進化・切る回数を、宣言の時点のログから組み立てた場と照らす（エンジンの ``EvolveAttackerFromDeck``・
        ``Drain``・``HealCounters`` を読まない）。こんらん・手順 4 のコインでワザが失敗したら、何もしない。"""
        effect = w["effect"]
        per = state.rules.damage_per_counter
        where = f"{w['turn']} 番の {w['key']}（ワザを使ったポケモン {w['pid']}）"
        did = w["heals"] or w["evolved"] or w["none"] or w["shuffles"] or w["damages"] or w["drains"]
        if w["interrupted"]:
            return [f"{where}: 失敗したワザで処理をした"] if did else []
        found = []
        if isinstance(effect, E.CoinHealAllThenEvolveSelfFromDeck):
            if w["flips"] != 1:
                found.append(f"{where}: コインが {w['flips']} 枚（1 枚のはず。回復と進化で投げ直さない）")
            if w["heads"] == 0:
                if w["heals"] or w["evolved"] or w["none"] or w["shuffles"]:
                    found.append(f"{where}: 「うら」で、回復・進化・山札を見る処理・切る処理をした")
                return found
            have = w["damage"].get(w["pid"], 0) // per
            if have and not w["heals"] and (w["pid"], E.HEAL_ELEMENT) not in w["unreached"] and not w["skipped"]:
                found.append(f"{where}: 「おもて」で、宣言の時点のダメージカウンター {have} 個をとりのぞいていない")
            if not w["skipped"] and len(w["evolved"]) + w["none"] != 1:
                found.append(f"{where}: 「おもて」で、山札から重ねた・選べるカードがなかったログが {len(w['evolved'])} + {w['none']} 個（1 個のはず。0 個を成功にも省略にもしない）")
            if w["shuffles"] > 1 or (w["evolved"] and w["shuffles"] != 1):
                found.append(f"{where}: 山札を {w['shuffles']} 回切った（見たら 1 回だけ。重ねたなら見たので 1 回）")
        elif isinstance(effect, (E.DefenderEnergyUnitsDamageAndFullDrain, E.CoinsPerDefenderEnergyBonusAndFullDrain)):
            units = w["units"]
            if isinstance(effect, E.CoinsPerDefenderEnergyBonusAndFullDrain) and units is not None and w["flips"] != units:
                found.append(f"{where}: コインが {w['flips']} 枚（宣言の時点の相手のエネルギーの個数 {units} 枚のはず）")
            expected = None
            if isinstance(effect, E.DefenderEnergyUnitsDamageAndFullDrain) and units is not None:
                expected = units * effect.per
            elif isinstance(effect, E.CoinsPerDefenderEnergyBonusAndFullDrain):
                expected = w["printed"] + w["heads"] * effect.per
            if expected is not None and any(base != expected for base, _ in w["damages"]):
                found.append(f"{where}: 基本となるダメージ {[b for b, _ in w['damages']]} が、ログから組み立てた {expected} と違う")
            dealt = sum(amount for _, amount in w["damages"])
            if dealt <= 0 and w["drains"]:
                found.append(f"{where}: ダメージを与えなかった（{dealt}）のに、自分からとりのぞいた")
            if dealt > 0 and len(w["drains"]) + w["drain_skipped"] + ((w["pid"], E.HEAL_ELEMENT) in w["unreached"]) != 1:
                found.append(f"{where}: 与えたダメージ {dealt} のぶんの回復（drain_heal）・HP 以上で処理しない・受けなかったログが 1 つではない")
            for dealt_logged, counters in w["drain_records"]:
                if dealt_logged != dealt or counters != dealt // per:
                    found.append(f"{where}: 与えたぶんの回復の与えたダメージ・数 {dealt_logged}・{counters} が、このワザのダメージのログ {dealt} と違う")
        elif isinstance(effect, E.ThreeCoinDamageOrOpponentHeal):
            if w["flips"] != 3:
                found.append(f"{where}: コインが {w['flips']} 枚（3 枚を 1 組として投げる）")
                return found
            heads = w["heads"]
            if heads in (1, 3):
                expected = effect.all_heads if heads == 3 else effect.one_heads
                if w["heals"] or len(w["damages"]) + w["prevented"] + ((w["opponent"], "damage") in w["unreached"]) != 1 \
                        or any(base != expected for base, _ in w["damages"]):
                    found.append(f"{where}: 「おもて」{heads} 枚で、ダメージ {w['damages']}（{expected} の 1 回のはず）・回復 {w['heals']}")
            else:
                if w["damages"] or w["prevented"]:
                    found.append(f"{where}: 「おもて」{heads} 枚（回復の分岐）で、ダメージの要素を処理した（{w['damages']}）")
                have = w["damage"].get(w["opponent"], 0) // per
                expected = have if heads == 0 else min(effect.two_heads, have)
                healed = [(pid, counters) for pid, counters in w["heals"]]
                if expected and healed != [(w["opponent"], expected)] and not (not healed and (w["opponent"], E.HEAL_ELEMENT) in w["unreached"]):
                    found.append(f"{where}: 「おもて」{heads} 枚で、相手の対戦ポケモン {w['opponent']} から {expected} 個のはずが {healed}")
                if not expected and healed:
                    found.append(f"{where}: 「おもて」{heads} 枚で、ダメージカウンターののっていない相手からとりのぞいた（{healed}）")
        return found

    def v105_problems(e: dict) -> list[str]:
        """v0.105: からやぶりしんか・ひざしをあびる・ハイパーリバース・サイコリーフ・プレゼント（相手のワザとして使ったものも）の、コインの枚数と面・分岐・基本となるダメージ・与えたぶんの
        回復・相手からの回復・山札から重ねた進化カード・切る回数を、ログから組み立てた場（宣言の時点のダメージ・相手のエネルギーの個数・いちばん上のカード）とこのワザのログから独立に
        確かめる。"""
        nonlocal v105_window
        kind = e["kind"]
        if kind == "attack":
            v105_window = None
            if attack_window is None:
                return []
            pid, player = attack_window["pokemon_id"], attack_window["player"]
            opponent = active_of.get(1 - player)
            v105_window = {"turn": e["turn"], "player": player, "pid": pid, "opponent": opponent, "key": attack_window["effect"], "effect": v104_effect(attack_window["effect"]),
                           "damage": {p: damage.get(p, 0) for p in (pid, opponent) if p is not None}, "units": v105_units(opponent),
                           "printed": None, "flips": 0, "heads": 0, "heals": [], "evolved": [], "none": 0, "shuffles": 0, "damages": [], "prevented": 0, "drains": [],
                           "drain_records": [], "drain_skipped": False, "unreached": set(), "interrupted": False, "skipped": False}
            card, index = _attack_key(attack_window["effect"])
            v105_window["printed"] = state.definitions[card].attacks[index].damage  # ダメージの目安の数字（ワザを印刷したカード）
            return []
        w = v105_window
        if w is None:
            return []
        if kind in ("turn_end", "game_end", "halted"):
            v105_window = None
            if kind == "halted" or not isinstance(w["effect"], V105_TYPES):
                return []
            return v105_complete(w)
        key = e.get("effect")
        if kind == "copy_attack" and key == w["key"]:
            w["key"], w["effect"] = e["copied"], v104_effect(e["copied"])
            card, index = _attack_key(e["copied"])
            w["printed"] = state.definitions[card].attacks[index].damage
            return []
        if not isinstance(w["effect"], V105_TYPES):
            return []
        found: list[str] = []
        mine = key is not None and key == w["key"]
        effect = w["effect"]
        per = state.rules.damage_per_counter
        if kind in ("confusion_damage", "attack_failed"):
            w["interrupted"] = True
        elif kind == "coin_flip" and e.get("source") == "attack" and mine:
            w["flips"] += 1
            w["heads"] += e["result"] == "heads"
        elif kind == "esp_redo" and mine:
            w["flips"], w["heads"] = len(e["redone"]), list(e["redone"]).count("heads")
        elif kind in ("attack_evaded", "effect_prevented", "flee_effect_skipped") and mine and e.get("element") is not None:
            w["unreached"].add((e["pokemon_id"], e["element"]))
        elif kind == "effect_skipped" and mine and e.get("pokemon_id") == w["pid"]:
            w["skipped"] = True
        elif kind == "damage_prevented" and e.get("pokemon_id") == w["opponent"]:
            w["prevented"] += 1
        elif kind == "damage" and not e.get("retaliation") and ids.get(e["pokemon"]) == w["opponent"] and e["player"] != w["player"]:
            w["damages"].append((e["steps"][0][1] if e.get("steps") else None, e["amount"]))  # damage のログは effect を持たない
        elif kind == "attack_heal" and mine:
            have = damage[e["pokemon_id"]] // per
            if isinstance(effect, E.CoinHealAllThenEvolveSelfFromDeck):
                if e["pokemon_id"] != w["pid"] or e["counters"] != have or w["heads"] != 1 or w["evolved"] or w["none"]:
                    found.append(f"{e['turn']} 番の {w['key']} の attack_heal（ポケモン {e['pokemon_id']}・{e['counters']} 個）が、「おもて」のあと・進化の前に、ワザを使ったポケモンの"
                                 f"すべて（{have} 個）をとりのぞいたものではない")
            elif isinstance(effect, E.ThreeCoinDamageOrOpponentHeal):
                if e["pokemon_id"] != w["opponent"] or w["flips"] != 3 or w["heads"] not in (0, 2) \
                        or e["counters"] != (have if w["heads"] == 0 else min(effect.two_heads, have)):
                    found.append(f"{e['turn']} 番の {w['key']} の attack_heal（ポケモン {e['pokemon_id']}・{e['counters']} 個）が、コインの「おもて」{w['heads']} 枚の分岐の相手の"
                                 f"対戦ポケモンからの回復（のっている {have} 個）と合わない")
            else:
                found.append(f"{e['turn']} 番の {w['key']} に、とりのぞく効果のない分岐の attack_heal がある")
            w["heals"].append((e["pokemon_id"], e["counters"]))
        elif kind == "drain_heal" and mine:
            if e["pokemon_id"] != w["pid"]:
                found.append(f"{e['turn']} 番の {w['key']} の drain_heal が、ワザを使ったポケモン {w['pid']} からではない")
            w["drains"].append(e["counters"])
            w["drain_records"].append((e["dealt"], e["drain_counters"]))
        elif kind == "drain_heal_skipped" and mine:
            w["drain_skipped"] = True
        elif kind == "evolve" and mine:
            uid, before = e["to_card"], top.get(e["pokemon_id"])
            if not isinstance(effect, E.CoinHealAllThenEvolveSelfFromDeck) or e["pokemon_id"] != w["pid"] or w["heads"] != 1 \
                    or state.printed_def(uid).evolves_from != effect.evolves_from or before is None or state.printed_def(before).name_ja != effect.evolves_from:
                found.append(f"{e['turn']} 番の {w['key']} で重ねた進化カード {uid} が、「おもて」のあとに、ワザを使ったポケモン（いちばん上のカードの名前 "
                             f"{None if before is None else state.printed_def(before).name_ja}）を「{getattr(effect, 'evolves_from', None)}」から進化するカードで進化させたものではない")
            w["evolved"].append(uid)
        elif kind == "evolve_from_deck_none" and mine:
            if not isinstance(effect, E.CoinHealAllThenEvolveSelfFromDeck) or e["pokemon_id"] != w["pid"] or w["heads"] != 1 or w["evolved"]:
                found.append(f"{e['turn']} 番の {w['key']} の evolve_from_deck_none が、「おもて」のあとの 1 回の山札をさがす処理ではない")
            w["none"] += 1
        elif kind == "shuffle" and mine and e["player"] == w["player"]:
            if not (w["evolved"] or w["none"]):
                found.append(f"{e['turn']} 番の {w['key']} で、山札をさがす前に山札を切った")
            w["shuffles"] += 1
        return found

    def v106_complete(w: dict) -> list[str]:
        """v0.106: 1 回のワザの処理が終わったところで、コインの枚数と共有・相手と自分への基本となるダメージ・その順番を、宣言の時点のログから組み立てた場（ワザを使ったポケモンの
        ダメージカウンター・ついているエネルギーカードの枚数・相手が取ったサイドの数）と照らす（エンジンの ``PlusOwnCounters``・``PrintedPlusHeadsTable``・
        ``HeadsTimesAttachedEnergyCards``・``prizes_taken`` を読まない）。こんらん・手順 4 のコインでワザが失敗したら、ダメージはない。"""
        effect = w["effect"]
        per = state.rules.damage_per_counter
        where = f"{w['turn']} 番の {w['key']}（ワザを使ったポケモン {w['pid']}）"
        if w["interrupted"]:
            return [f"{where}: 失敗したワザでダメージを与えた"] if w["damages"] or w["selfs"] else []
        found = []
        printed = w["printed"]
        reached = len(w["damages"]) + w["prevented"] + ((w["opponent"], "damage") in w["unreached"])
        if w["opponent"] is not None and reached != 1:
            found.append(f"{where}: 相手へのダメージ・無効・受けなかったログが {reached} 個（1 個のはず）")
        expected = None
        if isinstance(effect, E.DamagePlusOwnCountersThenSelfDamage):
            expected = printed + w["damage"].get(w["pid"], 0) // per * effect.per
        elif isinstance(effect, E.CoinsHeadsTableBonusDamage):
            if w["flips"] != effect.coins:
                found.append(f"{where}: コインが {w['flips']} 枚（{effect.coins} 枚のはず）")
            else:
                expected = printed + effect.bonuses[w["heads"]]
        elif isinstance(effect, E.CappedCoinsPerAttachedEnergyCardsDamage):
            coins = min(w["cards"], effect.max_coins)
            if w["flips"] != coins:
                found.append(f"{where}: コインが {w['flips']} 枚（宣言の時点のエネルギーカード {w['cards']} 枚・上限 {effect.max_coins} 枚から {coins} 枚のはず）")
            expected = w["heads"] * effect.per
        elif isinstance(effect, E.DamagePlusOpponentPrizesTaken):
            expected = printed + w["taken"] * effect.per
        elif isinstance(effect, E.CoinsBonusAndSelfDamagePerHeads):
            if w["flips"] != effect.coins:
                found.append(f"{where}: コインが {w['flips']} 枚（{effect.coins} 枚を 1 組で投げる）")
            expected = printed + w["heads"] * effect.per
        if expected is not None and any(base != expected for base in w["damages"]):
            found.append(f"{where}: 相手への基本となるダメージ {w['damages']} が、ログから組み立てた {expected} と違う")
        if isinstance(effect, (E.DamagePlusOwnCountersThenSelfDamage, E.CoinsBonusAndSelfDamagePerHeads)):
            own = effect.self_damage if isinstance(effect, E.DamagePlusOwnCountersThenSelfDamage) else w["heads"] * effect.self_per
            if len(w["selfs"]) + w["self_prevented"] != 1 or any(base != own for base in w["selfs"]):
                found.append(f"{where}: 自分への基本となるダメージ {w['selfs']}（無効 {w['self_prevented']}）が、{own} の 1 回ではない（相手が受けなくても省かない）")
        elif w["selfs"]:
            found.append(f"{where}: 自分へのダメージのないワザで、自分にダメージを与えた（{w['selfs']}）")
        return found

    def v106_problems(e: dict) -> list[str]:
        """v0.106: いかりのとっしん・れんぞくぎり・ハイドロカッター・おんねん・ローリングニードル・みんなでスパーク・なかまのちから（相手のワザとして使ったものも）の、コインの枚数と共有・
        相手と自分への基本となるダメージ・その順番・数えたポケモンの数を、ログから組み立てた場（宣言の時点のカウンター・エネルギーカードの枚数・取ったサイドの数、ダメージの時点の
        場のポケモンの今の姿の名前）とこのワザのログから独立に確かめる。"""
        nonlocal v106_window
        kind = e["kind"]
        if kind == "attack":
            v106_window = None
            if attack_window is None:
                return []
            pid, player = attack_window["pokemon_id"], attack_window["player"]
            opponent = active_of.get(1 - player)
            v106_window = {"turn": e["turn"], "player": player, "pid": pid, "opponent": opponent, "key": attack_window["effect"], "effect": v104_effect(attack_window["effect"]),
                           "damage": {p: damage.get(p, 0) for p in (pid, opponent) if p is not None}, "cards": len(energy.get(pid, [])),
                           "taken": prizes_taken[1 - player] + trainer_prizes[1 - player], "printed": None, "flips": 0, "heads": 0, "damages": [], "prevented": 0,
                           "selfs": [], "self_prevented": 0, "unreached": set(), "interrupted": False}
            card, index = _attack_key(attack_window["effect"])
            v106_window["printed"] = state.definitions[card].attacks[index].damage
            return []
        w = v106_window
        if w is None:
            return []
        if kind in ("turn_end", "game_end", "halted"):
            v106_window = None
            if kind == "halted" or not isinstance(w["effect"], V106_TYPES):
                return []
            if isinstance(w["effect"], E.DamagePlusPokemonCount) and (w["effect"].scope, w["effect"].names) not in V106_COUNT_SCOPES:
                return []
            return v106_complete(w)
        key = e.get("effect")
        if kind == "copy_attack" and key == w["key"]:
            w["key"], w["effect"] = e["copied"], v104_effect(e["copied"])
            card, index = _attack_key(e["copied"])
            w["printed"] = state.definitions[card].attacks[index].damage
            return []
        if not isinstance(w["effect"], V106_TYPES):
            return []
        found: list[str] = []
        mine = key is not None and key == w["key"]
        effect = w["effect"]
        if kind in ("confusion_damage", "attack_failed"):
            w["interrupted"] = True
        elif kind == "coin_flip" and e.get("source") == "attack" and mine:
            w["flips"] += 1
            w["heads"] += e["result"] == "heads"
        elif kind == "esp_redo" and mine:
            w["flips"], w["heads"] = len(e["redone"]), list(e["redone"]).count("heads")
        elif kind == "attack_evaded" and mine and e.get("element") is not None:
            w["unreached"].add((e["pokemon_id"], e["element"]))
        elif kind == "damage_prevented" and e.get("pokemon_id") == w["opponent"] and e.get("player") != w["player"]:
            w["prevented"] += 1
        elif kind == "damage_prevented" and e.get("pokemon_id") == w["pid"]:
            w["self_prevented"] += 1
        elif kind == "damage" and not e.get("retaliation") and e.get("steps"):
            receiver = ids.get(e["pokemon"])
            base = e["steps"][0][1]
            if receiver == w["opponent"] and e["player"] != w["player"]:
                w["damages"].append(base)  # damage のログは effect を持たない
                if isinstance(effect, E.DamagePlusPokemonCount) and (effect.scope, effect.names) in V106_COUNT_SCOPES:
                    if effect.scope == "both_in_play":
                        scope = [p for p in in_play]
                    else:
                        scope = [p for p in in_play if pokemon_owner.get(p) == w["player"] and p != active_of.get(w["player"])]
                    if not any(p in face_down_pids for p in scope):
                        count = sum(1 for p in scope if form_def(p).name_ja in effect.names)
                        if base != w["printed"] + count * effect.per:
                            found.append(f"{e['turn']} 番の {w['key']} の基本となるダメージ {base} が、ログから組み立てた {effect.scope} の {effect.names} の数 {count} × "
                                         f"{effect.per} + 目安 {w['printed']} と違う")
            elif receiver == w["pid"] and e["player"] == w["player"]:
                if len(w["damages"]) + w["prevented"] + ((w["opponent"], "damage") in w["unreached"]) == 0:
                    found.append(f"{e['turn']} 番の {w['key']} の自分へのダメージが、相手へのダメージの要素より先にある")
                w["selfs"].append(base)
        return found

    def v107_complete(w: dict) -> list[str]:
        """v0.107: 1 回のワザの処理が終わったところで、このワザのログの並び（コイン・失敗・ダメージの要素・特殊状態・防護）を、宣言の時点のログから組み立てた場（ワザを使ったポケモン・
        相手の対戦ポケモン・お互いの控え）と照らす（エンジンの ``FailOnTails``・``Status``・``SelfPersistent``・``void_coin_question`` を読まない）。こんらん・手順 4 のコインで
        ワザが失敗したら、コインもダメージもない。"""
        effect = w["effect"]
        where = f"{w['turn']} 番の {w['key']}（ワザを使ったポケモン {w['pid']}）"
        seq = w["seq"]
        if w["interrupted"]:
            # こんらんの 20 などで HP 以上になったポケモンのきぜつ（ko）は、このワザの要素ではない
            processed = [x for x in seq if x[0] != "ko"]
            return [f"{where}: 失敗したワザ（こんらん・手順 4）で、このワザの要素 {processed} を処理した"] if processed else []
        found: list[str] = []
        coins = [x[1] for x in seq if x[0] == "coin"]
        opp = [i for i, x in enumerate(seq) if x[0] in ("damage", "prevented", "evaded") and x[1] == "opp"]
        statuses = [(x[1], x[2]) for x in seq if x[0] == "status"]
        kos = {x[1] for x in seq if x[0] == "ko"}

        def blocked(pid, condition) -> bool:
            # 効果を受けなかった（無効・「とうめい」・特殊状態にならない・［にげこむ］で入れ替えた）か、このワザで HP 以上になった（処理の対象がない）
            return pid in kos or any(x[0] == "blocked" and x[1] == pid and x[2] in (condition, None) for x in seq)

        if isinstance(effect, V107_FAIL_TYPES):
            if len(coins) != 1:
                return [f"{where}: ワザのコインが {coins}（失敗のコインの 1 枚のはず）"]
            if seq[0][0] != "coin":
                found.append(f"{where}: 失敗のコインより先に {seq[0]} がある")
            if coins[0] == "tails":
                if w["failed"] != 1:
                    found.append(f"{where}: 「うら」なのに、ワザの失敗（attack_failed の reason coin）が {w['failed']} 回")
                left = [x for x in seq if x[0] not in ("coin", "failed")]
                if left:
                    found.append(f"{where}: 「うら」でワザ全体が失敗したのに、{left} が残った")
                return found
            if w["failed"]:
                found.append(f"{where}: 「おもて」なのにワザが失敗した")
            if len(opp) != 1:
                found.append(f"{where}: 相手の対戦ポケモンへのダメージの要素（ダメージ・無効・受けなかった）が {len(opp)} 個（1 個のはず）")
            if isinstance(effect, (E.FailOnTailsDamageThenPoison, E.DamageAndParalyzeOnHeadsElseFail)):
                condition = E.POISON if isinstance(effect, E.FailOnTailsDamageThenPoison) else E.PARALYSIS
                if any(item != (w["opponent"], condition) for item in statuses) or len(statuses) > 1:
                    found.append(f"{where}: 「おもて」の特殊状態 {statuses} が、相手の対戦ポケモン {w['opponent']} の {condition} の 1 つまでではない")
                elif not statuses and not blocked(w["opponent"], condition):
                    found.append(f"{where}: 「おもて」で、受けなかった・HP 以上になった記録がないのに、相手の対戦ポケモンを {condition} にしなかった")
            elif isinstance(effect, E.FailOnTailsSelfDestruct):
                damages = [x for x in seq if x[0] in ("damage", "prevented", "evaded")]
                expected = (["opp", "self"] + ["opp_bench"] * len(w["opp_bench"]) + ["own_bench"] * len(w["own_bench"]))
                if [x[1] for x in damages] != expected:
                    found.append(f"{where}: ダメージの要素の並び {[x[1] for x in damages]} が、相手 → 自分 → 相手の控え全員 → 自分の控え全員（{expected}）ではない")
                elif (damages[1][2] != w["pid"] or sorted(x[2] for x in damages[2:2 + len(w["opp_bench"])]) != sorted(w["opp_bench"])
                      or sorted(x[2] for x in damages[2 + len(w["opp_bench"]):]) != sorted(w["own_bench"])):
                    # 控えの中の順番（ベンチの並び）はログから組み立てた場（集まり）では決めないので、それぞれの控えの全員がちょうど 1 回ずつかを照らす
                    found.append(f"{where}: 自分・控えへのダメージを受けたポケモン {[x[2] for x in damages[1:]]} が、宣言の時点の自分と控え（{w['opp_bench']}・{w['own_bench']}）ではない")
                for x in damages[1:]:
                    if x[0] == "damage" and x[3] != (effect.self_damage if x[1] == "self" else effect.bench_damage):
                        found.append(f"{where}: {x[1]} への基本となるダメージ {x[3]} が {effect.self_damage if x[1] == 'self' else effect.bench_damage} ではない")
                    if x[0] == "damage" and x[1] != "self" and not x[4]:
                        found.append(f"{where}: 控えのポケモン {x[2]} へのダメージに、弱点・抵抗力を計算した（「弱点・抵抗力」に関係なく）")
                if statuses:
                    found.append(f"{where}: とつぜんじばくで特殊状態 {statuses} にした")
            else:
                given = [i for i, x in enumerate(seq) if x[0] in ("barrier", "barrier_skipped")]
                if len(given) != 1 or seq[given[0]][1] != w["pid"]:
                    found.append(f"{where}: 「おもて」の防護 {[seq[i] for i in given]} が、実際にワザを使ったポケモン {w['pid']} への 1 つではない")
                elif opp and given[0] < opp[0]:
                    found.append(f"{where}: 防護を、相手へのダメージの要素より先に与えた")
            return found
        if len(opp) != 1:
            found.append(f"{where}: 相手の対戦ポケモンへのダメージの要素（ダメージ・無効・受けなかった）が {len(opp)} 個（コインのどちらの面でも 1 個のはず）")
        if len(coins) > 1:
            return found + [f"{where}: ワザのコインが {coins}（1 枚まで）"]
        if coins and opp and seq.index(("coin", coins[0])) < opp[0]:
            found.append(f"{where}: コインを、相手へのダメージの要素より先に投げた")
        if w["failed"]:
            found.append(f"{where}: 失敗の書かれていないワザが失敗した")
        if isinstance(effect, E.DamageThenConfuseOpponentOrSelf):
            target = None if not coins else (w["opponent"] if coins[0] == "heads" else w["pid"])
            if any(item != (target, E.CONFUSION) for item in statuses) or len(statuses) > 1:
                found.append(f"{where}: コイン {coins} でこんらんにしたポケモン {statuses} が、{'相手' if coins and coins[0] == 'heads' else '自分'}（{target}）の 1 匹までではない")
            elif coins and not statuses and not blocked(target, E.CONFUSION):
                found.append(f"{where}: コイン {coins} で、受けなかった・HP 以上になった記録がないのに {target} をこんらんにしなかった")
            elif not coins and not (w["opponent"] in kos or blocked(w["opponent"], E.CONFUSION)) and w["pid"] not in kos:
                found.append(f"{where}: 相手と自分のどちらにもこんらんの対象があるのに、コインを投げなかった")
        else:
            condition = None if not coins else (V107_STATUS_PAIR[0] if coins[0] == "heads" else V107_STATUS_PAIR[1])
            if any(item != (w["opponent"], condition) for item in statuses) or len(statuses) > 1:
                found.append(f"{where}: コイン {coins} の特殊状態 {statuses} が、相手の対戦ポケモンの {condition} の 1 つまでではない")
            elif coins and not statuses and not blocked(w["opponent"], condition):
                found.append(f"{where}: コイン {coins} で、受けなかった・HP 以上になった記録がないのに相手を {condition} にしなかった")
        return found

    def v107_problems(e: dict) -> list[str]:
        """v0.107: とげでつつく・とつぜんじばく・ヘッドプレス・からではさむ（v0.33 のパルシェンも）・そらをとぶ・へんずつう・レインボーパウダー（相手のワザとして使ったものも）の、コインの枚数と
        役割（失敗・こんらんの対象・特殊状態）、失敗のあとに残る要素、ダメージの要素の並びと受けたポケモン、特殊状態・防護の対象を、ログから組み立てた場とこのワザのログから独立に確かめる。"""
        nonlocal v107_window
        kind = e["kind"]
        if kind == "attack":
            v107_window = None
            if attack_window is None:
                return []
            pid, player = attack_window["pokemon_id"], attack_window["player"]
            bench = {side: [p for p in in_play if pokemon_owner.get(p) == side and p != active_of.get(side)] for side in (0, 1)}
            v107_window = {"turn": e["turn"], "player": player, "pid": pid, "opponent": active_of.get(1 - player), "key": attack_window["effect"],
                           "effect": v104_effect(attack_window["effect"]), "opp_bench": bench[1 - player], "own_bench": bench[player], "seq": [], "failed": 0,
                           "interrupted": False}
            return []
        w = v107_window
        if w is None:
            return []
        if kind in ("turn_end", "game_end", "halted"):
            v107_window = None
            effect = w["effect"]
            if kind == "halted" or not isinstance(effect, V107_TYPES):
                return []
            if isinstance(effect, E.DamageThenStatusByCoin) and (effect.heads, effect.tails) != V107_STATUS_PAIR:
                return []
            return v107_complete(w)
        key = e.get("effect")
        if kind == "copy_attack" and key == w["key"]:
            w["key"], w["effect"] = e["copied"], v104_effect(e["copied"])
            return []
        if not isinstance(w["effect"], V107_TYPES):
            return []
        mine = key is not None and key == w["key"]
        seq = w["seq"]
        if kind == "confusion_damage" or (kind == "attack_failed" and e.get("reason") != "coin"):
            w["interrupted"] = True
        elif kind == "attack_failed" and mine:
            w["failed"] += 1
            seq.append(("failed",))
        elif kind == "coin_flip" and e.get("source") == "attack" and mine:
            seq.append(("coin", e["result"]))
        elif kind == "esp_redo" and mine:
            # ナツメのESP の投げ直し: 決定の前に投げたコインのかわりに、やり直した結果だけを使う
            w["seq"] = seq = [x for x in seq if x[0] != "coin"] + [("coin", side) for side in e["redone"]]
        elif kind in ("damage", "damage_prevented", "attack_evaded") and not e.get("retaliation") and (kind != "attack_evaded" or e.get("element") == "damage"):
            receiver = e.get("pokemon_id") if kind != "damage" or e.get("target") else ids.get(e["pokemon"])
            target = e.get("target")
            if target is None:
                target = "self" if receiver == w["pid"] else "opp" if receiver == w["opponent"] else "opp_bench" if pokemon_owner.get(receiver) == 1 - w["player"] else "own_bench"
            label = {"opponent_active": "opp", "self": "self", "opponent_bench": "opp_bench", "self_bench": "own_bench"}.get(target, target)
            if kind == "damage":
                seq.append(("damage", label, receiver, e["steps"][0][1] if e.get("steps") else None, bool(e.get("ignore_weakness_resistance"))))
            else:
                seq.append(("prevented" if kind == "damage_prevented" else "evaded", label, receiver))
        elif kind == "special_condition" and mine:
            seq.append(("status", e["pokemon_id"], e["condition"]))
        elif kind in ("effect_prevented", "attack_evaded", "flee_effect_skipped") and mine:
            seq.append(("blocked", e["pokemon_id"], e.get("element")))
        elif kind == "special_condition_prevented" and mine:
            seq.append(("blocked", e["pokemon_id"], e["condition"]))
        elif kind == "flee" and e.get("pokemon_id") == w["opponent"]:
            seq.append(("blocked", w["opponent"], None))  # ［にげこむ］: そのワザの残りの「ダメージ以外の効果」を受けない（かわりに出たポケモンにも移さない）
        elif kind == "persistent_effect_added" and mine and e["persistent_effect"] == AttackBarrier.kind:
            seq.append(("barrier", e["pokemon_id"]))
        elif kind == "persistent_effect_skipped" and mine and e["persistent_effect"] == AttackBarrier.kind:
            seq.append(("barrier_skipped", e["pokemon_id"]))
        elif kind == "knock_out":
            seq.append(("ko", ids.get(e["pokemon"])))
        return []

    def v108_complete(w: dict) -> list[str]:
        """v0.108: 1 回のワザの処理が終わったところで、このワザのログの並び（ダメージの要素・基本となるダメージ・特殊状態・回復・与えた持続する効果・コイン）を、宣言の時点のログから
        組み立てた相手の対戦ポケモンの特殊状態（ねむり・こんらん・どく）と照らす（エンジンの ``OpponentStatusCheck``・``PlusIfResult``・``CureOpponentConditions``・
        ``attack_damage_modifiers`` を読まない）。こんらん・手順 4 のコインでワザが失敗したら、このワザの要素はない。"""
        effect = w["effect"]
        where = f"{w['turn']} 番の {w['key']}（ワザを使ったポケモン {w['pid']}・相手 {w['opponent']}）"
        seq = w["seq"]
        if w["interrupted"]:
            processed = [x for x in seq if x[0] != "ko"]
            return [f"{where}: 失敗したワザ（こんらん・手順 4）で、このワザの要素 {processed} を処理した"] if processed else []
        found: list[str] = []
        opp = w["opponent"]
        kos = {x[1] for x in seq if x[0] == "ko"}
        damages = [(i, x) for i, x in enumerate(seq) if x[0] in ("damage", "prevented", "evaded", "dodged")]
        opp_damage = [(i, x) for i, x in damages if x[1] == opp]
        statuses = [x for x in seq if x[0] == "status"]
        cured = [x for x in seq if x[0] == "cured"]
        given = [(i, x) for i, x in enumerate(seq) if x[0] == "effect"]
        coins = [x[1] for x in seq if x[0] == "coin"]

        def blocked(element) -> bool:
            # 効果を受けなかった（無効・「とうめい」・［にげこむ］で入れ替えた）か、このワザで HP 以上になった（処理の対象がない）
            return opp in kos or any(x[0] == "blocked" and x[1] == opp and x[2] in (element, None) for x in seq)

        attack = state.definitions[_attack_key(w["key"])[0]].attacks[_attack_key(w["key"])[1]]
        with_damage = not isinstance(effect, (E.DealtDamageReductionWithoutDamage, E.StatusByCoinWithoutDamage))
        if not with_damage:
            if damages:
                found.append(f"{where}: ダメージの目安のないワザに、ダメージの要素 {[x for _, x in damages]} がある")
        elif len(opp_damage) != 1 or len(damages) != 1:
            found.append(f"{where}: ダメージの要素 {[x for _, x in damages]} が、相手の対戦ポケモンへの 1 つではない")
        else:
            bonus = 0
            if isinstance(effect, E.PlusIfDefenderPoisonedThenPoison):
                bonus = effect.bonus if w["opp_poisoned"] else 0  # このワザを受ける前からどく（通常・特殊のどちらでも）
            elif isinstance(effect, E.PlusIfDefenderStatusThenCure):
                bonus = effect.bonus if w["opp_exclusive"] in effect.conditions else 0  # 宣言の時点のねむり・こんらん（どく・マヒでは追加しない）
            record = opp_damage[0][1]
            if record[0] == "damage" and record[2] != attack.damage + bonus:
                found.append(f"{where}: 基本となるダメージ {record[2]} が、目安 {attack.damage} + 宣言の時点の相手の状態で決まる追加 {bonus} と違う")
        after = opp_damage[0][0] if opp_damage else -1
        if isinstance(effect, (E.DamageThenDealtDamageReduction, E.DealtDamageReductionWithoutDamage, E.DamageThenReceivedAttackDamageBonus)):
            if isinstance(effect, E.DamageThenReceivedAttackDamageBonus):
                expected = (opp, ReceivedAttackDamageBonus.kind, w["turn"] + effect.start, w["turn"] + effect.end, effect.amount, w["pid"])
                element = PERIOD_KINDS[ReceivedAttackDamageBonus.kind]
            else:
                expected = (opp, DealtAttackDamageReduction.kind, w["turn"] + 1, w["turn"] + 1, effect.amount, w["pid"])
                element = DEALT_DAMAGE_ELEMENT
            if blocked(element):
                if given:
                    found.append(f"{where}: HP 以上・受けなかった相手に、持続する効果 {[x for _, x in given]} を与えた")
            elif [x[1:] for _, x in given] != [expected]:
                found.append(f"{where}: 与えた持続する効果 {[x[1:] for _, x in given]} が、実際にワザを使ったポケモンからの {expected} の 1 つではない")
            elif given[0][0] < after:
                found.append(f"{where}: 持続する効果を、ダメージの要素より先に与えた")
            if statuses or cured:
                found.append(f"{where}: 特殊状態 {statuses}・回復 {cured} がある")
        elif isinstance(effect, E.PlusIfDefenderPoisonedThenPoison):
            if given or cured:
                found.append(f"{where}: 持続する効果 {given}・回復 {cured} がある")
            if blocked(E.POISON):
                if statuses:
                    found.append(f"{where}: HP 以上・受けなかった相手を {statuses} にした")
            elif [(x[1], x[2], x[3]) for x in statuses] != [(opp, E.POISON, 10)]:
                found.append(f"{where}: 特殊状態 {statuses} が、相手の対戦ポケモンの通常のどく（10）の 1 つではない（もうどくの名前で特殊などくにしない）")
            elif seq.index(statuses[0]) < after:
                found.append(f"{where}: どくを、ダメージの要素より先に与えた")
        elif isinstance(effect, E.PlusIfDefenderStatusThenCure):
            if given or statuses:
                found.append(f"{where}: 持続する効果 {given}・特殊状態 {statuses} がある")
            due = w["opp_exclusive"] in effect.conditions and not blocked(E.CURE_ELEMENT)
            if [(x[1], x[2]) for x in cured] != ([(opp, (w["opp_exclusive"],))] if due else []):
                found.append(f"{where}: 回復 {cured} が、宣言の時点の相手の {w['opp_exclusive']}（{effect.conditions} だけを回復させる）と合わない")
            elif cured and seq.index(cured[0]) < after:
                found.append(f"{where}: 回復を、ダメージの要素より先にした")
        else:
            # わるいうた: 1 枚のコインの「おもて」でねむり、「うら」でこんらん（ダメージなし。投げ直さない）
            if given or cured:
                found.append(f"{where}: 持続する効果 {given}・回復 {cured} がある")
            if len(coins) > 1:
                return found + [f"{where}: コインが {coins}（1 枚まで）"]
            condition = None if not coins else (effect.heads if coins[0] == "heads" else effect.tails)
            if any((x[1], x[2]) != (opp, condition) for x in statuses) or len(statuses) > 1:
                found.append(f"{where}: コイン {coins} の特殊状態 {statuses} が、相手の対戦ポケモンの {condition} の 1 つまでではない")
            elif coins and not statuses and not blocked(condition):
                found.append(f"{where}: コイン {coins} で、受けなかった記録がないのに相手を {condition} にしなかった")
        return found

    def v108_problems(e: dict) -> list[str]:
        """v0.108: マイナスイオン・あまえる（使うワザのダメージを減らす効果を与える）・かみくだく（ダメージのあとの受けるダメージの増加）・もうどく・たたきおこす（相手の特殊状態で決まる
        追加と、そのあとのどく・回復）・わるいうた（相手のワザとして使ったものも）の、基本となるダメージ・与えた効果の対象と期間・特殊状態・回復を、宣言の時点のログから組み立てた相手の
        状態と、このワザのログから独立に確かめる。与えた効果のはたらき方（2 段階の -10・8 段階の +20）は ``attack_damage_set_problems``・``continuous_expected`` が確かめる。"""
        nonlocal v108_window
        kind = e["kind"]
        if kind == "attack":
            v108_window = None
            if attack_window is None:
                return []
            pid, player = attack_window["pokemon_id"], attack_window["player"]
            opponent = active_of.get(1 - player)
            v108_window = {"turn": e["turn"], "player": player, "pid": pid, "opponent": opponent, "key": attack_window["effect"],
                           "effect": v104_effect(attack_window["effect"]), "opp_exclusive": exclusive.get(opponent), "opp_poisoned": opponent in poisoned,
                           "seq": [], "interrupted": False}
            return []
        w = v108_window
        if w is None:
            return []
        if kind in ("turn_end", "game_end", "halted"):
            v108_window = None
            effect = w["effect"]
            if kind == "halted" or not isinstance(effect, V108_TYPES):
                return []
            if isinstance(effect, E.StatusByCoinWithoutDamage) and (effect.heads, effect.tails) != V108_DARK_SONG_PAIR:
                return []
            return v108_complete(w)
        key = e.get("effect")
        if kind == "copy_attack" and key == w["key"]:
            w["key"], w["effect"] = e["copied"], v104_effect(e["copied"])
            return []
        if not isinstance(w["effect"], V108_TYPES):
            return []
        mine = key is not None and key == w["key"]
        seq = w["seq"]
        if kind in ("confusion_damage", "attack_failed"):
            w["interrupted"] = True  # こんらん・手順 4 のコインで失敗した（v0.108 の型に失敗のコインはない）
        elif kind == "coin_flip" and e.get("source") == "attack" and mine:
            seq.append(("coin", e["result"]))
        elif kind == "esp_redo" and mine:
            w["seq"] = seq = [x for x in seq if x[0] != "coin"] + [("coin", side) for side in e["redone"]]
        elif kind in ("damage", "damage_prevented", "attack_evaded") and not e.get("retaliation") and (kind != "attack_evaded" or e.get("element") == "damage"):
            receiver = e.get("pokemon_id") if kind != "damage" else e.get("pokemon_id", ids.get(e["pokemon"]))
            seq.append(("damage" if kind == "damage" else "prevented" if kind == "damage_prevented" else "evaded", receiver,
                        e["steps"][0][1] if kind == "damage" and e.get("steps") else None))
        elif not e.get("retaliation") and ((kind in ("damage_guard_check", "timed_damage_guard_check") and not e["received"])
                                           or (kind == "reflect_shield_check" and e["reflected"])):
            # v0.109: 受けるときのコインでそのダメージを受けなかった（ぬるぬる・かわす・ブリンク。同じ形のかげぶんしん・リフレクトシールドも）。ダメージの要素の結果で、ログ damage はない
            # （v0.109 の正式な対戦で、ブリンクの「おもて」で受けなかったたたきおこすを、ダメージの要素がないと誤って報告していた）
            seq.append(("dodged", e["pokemon_id"], None))
        elif kind == "special_condition" and mine:
            seq.append(("status", e["pokemon_id"], e["condition"], e.get("damage")))
        elif kind == "special_conditions_removed" and mine and e["reason"] == "cured":
            seq.append(("cured", e["pokemon_id"], tuple(e["conditions"])))
        elif kind in ("effect_prevented", "attack_evaded", "flee_effect_skipped") and mine:
            seq.append(("blocked", e["pokemon_id"], e.get("element")))
        elif kind == "special_condition_prevented" and mine:
            seq.append(("blocked", e["pokemon_id"], e["condition"]))
        elif kind == "flee" and e.get("pokemon_id") == w["opponent"]:
            seq.append(("blocked", w["opponent"], None))
        elif kind == "persistent_effect_added" and mine:
            seq.append(("effect", e["pokemon_id"], e["persistent_effect"], e["active_turn"], e.get("end_turn"), e.get("amount"), e.get("source_pokemon")))
        elif kind == "knock_out":
            seq.append(("ko", ids.get(e["pokemon"])))
        return []

    def v109_problems(e: dict) -> list[str]:
        """v0.109: 受けるときのコインで防ぐ期限つきの効果（ぬるぬる・かわす・ブリンク）と、相手のタイプで決まる基本となるダメージ（サイコパニック）を、エンジンの登録・計算を読まずに確かめる。

        - 面・投げる人・範囲は、効果を与えたワザ（処理したワザ）の印刷の文面から読む（``V109_GUARD_TEXT_TERMS``）。与えたログは、そのワザを使ったポケモン自身・使ったプレイヤー・次の相手の番
        - コインの判定（``timed_damage_guard_check``）は、ログから組み立てた効果がはたらく番で、直前の ``coin_flip``（``persistent_effect``）が投げる人・結果と合い、範囲のダメージ（返す効果の
          ダメージは返す側のプレイヤー）で、受けたかが面と合う。受けたなら、すぐあとにその量のダメージ。受けなかったなら、そのダメージはない
        - 効果がはたらく番に、範囲の 0 より大きいワザのダメージ（``damage``。受けるポケモンの持っている効果を除くスピードスターなどはのぞく）を受けたなら、すぐ前にそのコインの判定がある
          （使った番・ほかの番・0 のダメージ・特殊能力・どく・こんらんのダメージには判定がない。効果はダメージを受けても消えない（理由 ``damaged`` で消えない））
        - サイコパニック: 相手の対戦ポケモンへのダメージの基本となるダメージ（1 段階）は、ログから組み立てた受けるポケモンの今の色の読み方（``type_readings_now``）がどれも文面のタイプなら文面の数、
          どれも違えば目安の数字（読み方で変わるなら VS1 で止まるはず）"""
        nonlocal v109_due
        found: list[str] = []
        kind = e["kind"]
        due, v109_due = v109_due, None
        if due is not None and due["received"] and not (kind == "damage" and e.get("pokemon_id", ids.get(e.get("pokemon"))) == due["pid"]):
            found.append(f"{due['turn']} 番の受けるときのコインで受けると決まったポケモン {due['pid']} の、すぐあとにダメージ（damage）がない（{kind}）")
        if kind == "persistent_effect_added" and e["persistent_effect"] == V109_GUARD_KIND:
            pid = e["pokemon_id"]
            processed = None if attack_window is None else attack_window.get("copied", attack_window["effect"])
            terms = (e.get("prevent_on"), e.get("flipper"), e.get("scope"))
            if v109_text_terms(e["effect"]) != terms or processed != e["effect"] or attack_window["pokemon_id"] != pid \
                    or e["player"] != attack_window["player"] or e["source_player"] != e["player"] or e["active_turn"] != e["turn"] + 1:
                found.append(f"{e['turn']} 番の受けるときのコインで防ぐ効果（ポケモン {pid}・{terms}）が、そのワザを使ったポケモン自身への、印刷の文面の面・投げる人・範囲・"
                             "次の相手の番の効果ではない")
            if pid in v109_guards:
                found.append(f"{e['turn']} 番に、ポケモン {pid} の受けるときのコインで防ぐ効果を、前の効果が消える前に重ねた")
            v109_guards[pid] = {"created": e["turn"], "active": e["active_turn"], "terms": terms, "owner": e["player"]}
        elif kind == "persistent_effect_removed" and e["persistent_effect"] == V109_GUARD_KIND:
            guard = v109_guards.pop(e["pokemon_id"], None)
            if guard is None or guard["created"] != e["created_turn"] or e["reason"] == "damaged" \
                    or (e["reason"] == "expired" and e["turn"] != guard["active"]):
                found.append(f"{e['turn']} 番に消えた受けるときのコインで防ぐ効果（ポケモン {e['pokemon_id']}・理由 {e['reason']}）が、ログから組み立てた効果・期限と合わない")
        elif kind == "timed_damage_guard_check":
            pid, owner = e["pokemon_id"], e["player"]
            guard = v109_guards.get(pid)
            source = None if attack_window is None else (1 - attack_window["player"] if e.get("retaliation") else attack_window["player"])
            terms = (e.get("prevent_on"), e.get("flipper"), e.get("scope"))
            flipper = None if guard is None else (1 - owner if guard["terms"][1] == "opponent" else owner)
            if guard is None or guard["active"] != e["turn"] or guard["created"] != e["created_turn"] or guard["terms"] != terms or guard["owner"] != owner \
                    or pokemon_owner.get(pid) != owner or source is None or e["attacker"] != source or e["flipped_by"] != flipper or e["amount"] <= 0 \
                    or (guard["terms"][2] == "opponent_attack" and source == owner):
                found.append(f"{e['turn']} 番の受けるときのコインの判定（ポケモン {pid}）が、ログから組み立てたはたらく効果・範囲のダメージ・投げる人のものではない")
            if prior is None or prior["kind"] != "coin_flip" or prior.get("source") != "persistent_effect" or prior["player"] != e["flipped_by"] \
                    or prior.get("pokemon_id") != pid or prior["result"] != e["result"] or e["received"] != (e["result"] != e.get("prevent_on")):
                found.append(f"{e['turn']} 番の受けるときのコインの判定（ポケモン {pid}）の直前のコイン・結果・受けたかが合わない")
            v109_due = {"turn": e["turn"], "pid": pid, "amount": e["amount"], "received": e["received"]}
        elif kind == "damage":
            pid = e.get("pokemon_id", ids.get(e["pokemon"]))
            guard = v109_guards.get(pid)
            source = None if attack_window is None else (1 - e["player"] if e.get("retaliation") else attack_window["player"])
            guarded = guard is not None and guard["active"] == e["turn"] and e["amount"] > 0 and not e.get("ignore_defender_effects") \
                and (guard["terms"][2] == "attack" or source != guard["owner"])
            if guarded and (due is None or due["pid"] != pid or not due["received"] or due["amount"] != e["amount"]):
                found.append(f"{e['turn']} 番に、受けるときのコインで防ぐ効果のはたらくポケモン {pid} が、すぐ前の判定（受けた・同じ量）なしに {e['amount']} ダメージを受けた")
            elif not guarded and due is not None and due["pid"] == pid:
                found.append(f"{e['turn']} 番に、受けるときのコインの判定のあとのポケモン {pid} のダメージが、はたらく効果の範囲の 0 より大きいダメージではない")
            if attack_window is not None and not e.get("retaliation") and (e.get("target") or "opponent_active") == "opponent_active":
                psychic = v109_set_against_type(attack_window.get("copied", attack_window["effect"]))
                if psychic is not None:
                    color, amount, printed = psychic
                    readings = type_readings_now(pid)
                    expected = amount if all(r is color for r in readings) else printed if all(r is not color for r in readings) else None
                    base = e["steps"][0][1] if e.get("steps") else None
                    if expected is None or base != expected:
                        found.append(f"{e['turn']} 番のサイコパニックの基本となるダメージ {base} が、ログから組み立てた受けるポケモン {pid} の色の読み方 {readings} の値 {expected} と違う")
        return found

    def v109_text_terms(key: str | None) -> tuple | None:
        """v0.109: ワザ ``key`` の印刷の文面から読んだ、受けるときのコインで防ぐ効果の (面, 投げる人, 範囲)。その書き方でなければ None（エンジンの登録を読まない）。"""
        if key is None:
            return None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        text = definition.attacks[index].text_ja if definition is not None and 0 <= index < len(definition.attacks) else None
        return V109_GUARD_TEXT_TERMS.get(text)

    def v109_set_against_type(key: str | None) -> tuple | None:
        """v0.109: ワザ ``key`` の印刷の文面が「このワザを受ける相手が「X」ポケモンなら、このワザのダメージはNになる。」なら (X の色, N, 目安の数字)。そうでなければ None。"""
        if key is None:
            return None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        attack = definition.attacks[index] if definition is not None and 0 <= index < len(definition.attacks) else None
        matched = None if attack is None or attack.text_ja is None else V109_SET_AGAINST_TYPE.fullmatch(attack.text_ja)
        if matched is None:
            return None
        color = next(t for t in EnergyType if t.ja == matched.group(1))
        return color, int(matched.group(2)), attack.damage

    def v110_problems(e: dict) -> list[str]:
        """v0.110: 残りHPがなくなっても「きぜつ」しない効果（こらえる・こうてつか）を、エンジンの登録・計算を読まずに確かめる。

        - 期間・範囲・残りHPは、効果を与えたワザ（処理したワザ）の印刷の文面から読む（``V110_SURVIVAL_TEXT_TERMS``）。与えたログは、そのワザを使ったポケモン自身・使ったプレイヤー・与えた番から
          数えた期間で、すぐ前のそのワザの使うときのコイン（ワザの説明のコイン。ESPでやり直したならやり直した面）が「おもて」。ワザを使ったなら、使うときのコインはちょうど 1 回（やり直しを除く）で、
          与えたのは「おもて」のときだけ（こんらん・手順 4 で失敗したワザ、ワザを使ったポケモンが HP 以上で与えなかったワザは除く）
        - 効果はダメージで消えない（理由 ``damaged`` がない）。期限で消えるのは最後の番
        - ``knockout_survived`` は、そのワザ（の枠）のワザのダメージ（``damage``。返す効果のダメージは返す側のプレイヤーが使い手）でちょうど HP 以上になったポケモンで、そのときはたらく範囲の効果の
          すべての与えた番・持ち主・残りHPと合い、ワザの効果で「きぜつ」するポケモン（みちづれ・ほろびのうた）ではない。のっているダメージ・残りHP は本体の組み立て（``damage``）が確かめる
        - 範囲の効果がはたらくポケモンが、そのワザのダメージで HP 以上になったのに、``knockout_survived`` なしに「きぜつ」していない"""
        nonlocal v110_window
        found: list[str] = []
        kind = e["kind"]
        w = v110_window
        if kind == "attack":
            key = f"{_attack_card_id(state, e)}#{e['attack_index']}"
            v110_window = {"turn": e["turn"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "key": key, "terms": v110_text_terms(key),
                           "coins": [], "given": 0, "skipped": False, "interrupted": False, "lethal": {}, "survived": set()}
            return found
        if kind in ("turn_end", "game_end", "halted"):
            if w is not None and w["terms"] is not None and not w["interrupted"] and not w["skipped"] \
                    and (len(w["coins"]) != 1 or w["given"] != (w["coins"] == ["heads"])):
                found.append(f"{w['turn']} 番の「きぜつ」しない効果のワザ {w['key']} の使うときのコイン {w['coins']} と、与えた効果の数 {w['given']} が合わない（1 枚・「おもて」なら 1 つ）")
            v110_window = None
            return found
        if w is not None:
            if kind == "copy_attack":
                w["key"], w["terms"] = e["copied"], v110_text_terms(e["copied"])
            elif kind in ("confusion_damage", "attack_failed"):
                w["interrupted"] = True
            elif kind == "coin_flip" and e.get("source") == "attack" and e["player"] == w["player"]:
                w["coins"].append(e["result"])
            elif kind == "esp_redo":
                count = len(e["redone"])
                if w["coins"][-2 * count:-count] != list(e["original"]) or w["coins"][-count:] != list(e["redone"]):
                    found.append(f"{e['turn']} 番のESPのやり直し（{e['original']} → {e['redone']}）が、そのワザのコインのログと合わない")
                w["coins"] = w["coins"][:-2 * count] + list(e["redone"])
            elif kind == "persistent_effect_skipped" and e.get("persistent_effect") == V110_SURVIVAL_KIND:
                w["skipped"] = True
        if kind == "persistent_effect_added" and e["persistent_effect"] == V110_SURVIVAL_KIND:
            pid = e["pokemon_id"]
            terms = None if w is None else w["terms"]
            if terms is None or w["key"] != e["effect"] or w["pokemon_id"] != pid or e["player"] != w["player"] or e["source_player"] != e["player"] \
                    or w["coins"][-1:] != ["heads"] or (e["active_turn"], e["end_turn"], e.get("scope"), e.get("remaining_hp")) != (
                        e["turn"] + terms[0], e["turn"] + terms[1], terms[2], terms[3]):
                found.append(f"{e['turn']} 番の「きぜつ」しない効果（ポケモン {pid}）が、そのワザを使ったポケモン自身への、使うときのコインの「おもて」の、印刷の文面の期間・範囲・残りHPの"
                             "効果ではない")
            else:
                w["given"] += 1
            v110_effects.setdefault(pid, []).append({"created": e["turn"], "active": e["active_turn"], "end": e["end_turn"], "scope": e.get("scope"),
                                                     "remaining": e.get("remaining_hp"), "owner": e["player"]})
        elif kind == "persistent_effect_removed" and e["persistent_effect"] == V110_SURVIVAL_KIND:
            held = v110_effects.get(e["pokemon_id"], [])
            info = next((x for x in held if x["created"] == e["created_turn"]), None)
            if info is None or e["reason"] == "damaged" or (e["reason"] == "expired" and e["turn"] != info["end"]):
                found.append(f"{e['turn']} 番に消えた「きぜつ」しない効果（ポケモン {e['pokemon_id']}・理由 {e['reason']}）が、ログから組み立てた効果・期限と合わない")
            if info is not None:
                held.remove(info)
        elif kind == "damage" and w is not None:
            pid = e.get("pokemon_id", ids.get(e["pokemon"]))
            hp = max_hp_now(pid) if pid in in_play else None
            if hp is not None and e["total_damage"] - e["amount"] < hp <= e["total_damage"]:
                w["lethal"][pid] = 1 - e["player"] if e.get("retaliation") else w["player"]
        elif kind == "knockout_survived":
            pid = e["pokemon_id"]
            applicable = v110_applicable(pid, e["turn"])
            if w is None or pid not in w["lethal"] or not applicable or sorted(x["created"] for x in applicable) != sorted(e["created_turns"]) \
                    or any(x["remaining"] != e["remaining_hp"] or x["owner"] != e["player"] for x in applicable) or e["attacker"] != w["lethal"][pid] \
                    or pid in destiny_knocked or pid in effect_knocked:
                found.append(f"{e['turn']} 番の「きぜつ」しなかったポケモン {pid} が、そのワザのダメージで HP 以上になった、はたらく範囲の効果を持つポケモンではない（与えた番 {e['created_turns']}）")
            if w is not None:
                w["survived"].add(pid)
        elif kind == "knock_out" and w is not None:
            pid = ids.get(e["pokemon"])
            if pid in w["lethal"] and pid not in w["survived"] and v110_applicable(pid, e["turn"]) and pid not in destiny_knocked and pid not in effect_knocked:
                found.append(f"{e['turn']} 番に、そのワザのダメージで HP 以上になった「きぜつ」しない効果のはたらくポケモン {pid} が、knockout_survived なしにきぜつした")
        return found

    def v110_applicable(pid: int, turn: int) -> list[dict]:
        """v0.110: ログから組み立てた、ポケモン ``pid`` の ``turn`` 番にはたらく「きぜつ」しない効果のうち、今のワザで HP 以上にしたダメージの使い手が範囲に入るもの。"""
        user = None if v110_window is None else v110_window["lethal"].get(pid)
        return [x for x in v110_effects.get(pid, []) if x["active"] <= turn <= x["end"] and user is not None and (x["scope"] == "attack" or user != x["owner"])]

    def v110_text_terms(key: str | None) -> tuple | None:
        """v0.110: ワザ ``key`` の印刷の文面から読んだ、「きぜつ」しない効果の (はたらき始める番, 最後の番, 範囲, 残りHP)。その書き方でなければ None（エンジンの登録を読まない）。"""
        if key is None:
            return None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        text = definition.attacks[index].text_ja if definition is not None and 0 <= index < len(definition.attacks) else None
        return V110_SURVIVAL_TEXT_TERMS.get(text)

    def v111_problems(e: dict) -> list[str]:
        """v0.111: 場のエネルギーカードの枚数で決まるワザ（サイコクラッシュ・シンクロウェーブ）を、エンジンの登録・計算を読まずに確かめる。

        - 「相手の場のポケモンについている「X」エネルギーカードの数×Nのダメージ。」（処理したワザ。相手のワザとして使ったならそのワザ）: 相手の対戦ポケモンへのダメージの基本となるダメージ
          （1 段階）が、ログから組み立てた、ワザを使ったプレイヤーの相手の場（バトル場と控え）のポケモンについている、印刷が「X」の基本エネルギーカードの枚数 × N（控えの防護では除かない。
          0 枚なら 0）。色の決まらないカード（レインボーエネルギーなど）で止まる場面は単体のテストが確かめる
        - 「自分と相手に同じ数のエネルギーカードがついている時だけ、このワザは使える。」: そのワザの宣言（``attack``）・相手のワザとして使った（``copy_attack``）時点で、ログから組み立てた
          実際に使うポケモンと相手の対戦ポケモンについているカードの枚数が同じ（相手の対戦ポケモンがいなければ 0 枚）"""
        found: list[str] = []
        kind = e["kind"]
        if attack_window is None:
            return found
        if kind in ("attack", "copy_attack"):
            key = attack_window["effect"] if kind == "attack" else e["copied"]
            if v111_printed_text(key) == V111_EQUAL_ENERGY_CARDS_TEXT:
                pid, player = attack_window["pokemon_id"], attack_window["player"]
                defender = active_of.get(1 - player)
                own, theirs = len(energy.get(pid, ())), len(energy.get(defender, ())) if defender in in_play else 0
                if own != theirs:
                    found.append(f"{e['turn']} 番に、ポケモン {pid}（{own} 枚）と相手の対戦ポケモン {defender}（{theirs} 枚）のエネルギーカードの枚数が違うのに {key} を使った")
        elif kind == "damage" and not e.get("retaliation") and (e.get("target") or "opponent_active") == "opponent_active":
            key = attack_window.get("copied", attack_window["effect"])
            matched = V111_FIELD_ENERGY_CARDS.fullmatch(v111_printed_text(key) or "")
            if matched is not None:
                color = next(t for t in EnergyType if t.ja == matched.group(1))
                owner = 1 - attack_window["player"]
                cards = sum(1 for pid in in_play if pokemon_owner.get(pid) == owner for uid in energy.get(pid, ())
                            if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is color)
                base = e["steps"][0][1] if e.get("steps") else None
                if base != cards * int(matched.group(2)):
                    found.append(f"{e['turn']} 番の {key} の基本となるダメージ {base} が、ログから組み立てた相手の場の「{color.ja}」の基本エネルギーカード {cards} 枚 × "
                                 f"{matched.group(2)} と違う")
        return found

    def v112_problems(e: dict) -> list[str]:
        """v0.112: 自分のエネルギーの数だけのコインで引くワザ（しょくしゅをつかう）と、コインでマヒか自分のワザの制限のワザ（ふしょくえき）を、エンジンの登録・計算を読まずに確かめる。

        - 「自分についている「X」エネルギーの数だけコインを投げ、「おもて」の数×N枚のカードを、自分の山札から引く。」（処理したワザ）: そのワザのコイン（``coin_flip``。ワザの説明の
          コイン）の枚数が、ログから組み立てた実際に使ったポケモンについている、印刷が「X」の基本エネルギーカードの枚数（ほかの種類のエネルギーカードがついていなければ「X」エネルギーの
          個数と同じ。色の決まらないカードで止まる場面・色を変える効果は単体のテストが確かめる）。コインのあとに、ワザを使ったプレイヤーが 1 回だけ引き（``draw``）、引いた枚数は
          「おもて」の数 × N まで。引いたのは自分のカードで、ログから組み立てた手札にないもの（山札から）。「おもて」の数 × N より少なければ山札がなくなっている（そのプレイヤーが
          そのあと山札にカードをもどさずに引いたら報告する）
        - 「コインを投げて「おもて」なら、相手を「マヒ」状態にする。「うら」なら、次の自分の番、このカードはこのワザを使えない。」: そのワザのコインはちょうど 1 枚（ダメージのあと）で、
          「おもて」なら自分に使えない効果を与えず、「うら」なら相手をマヒにせず、ワザを使ったポケモン自身に、このワザ（同じ位置）を使えない効果を与える（そのポケモンが HP 以上なら
          与えない）"""
        nonlocal v112_window
        found: list[str] = []
        kind = e["kind"]
        w = v112_window
        for player in list(v112_empty_deck):
            if kind == "draw" and e["player"] == player and e["cards"]:
                found.append(f"{e['turn']} 番に、しょくしゅをつかうで山札がなくなったはずのプレイヤー {player} が {len(e['cards'])} 枚引いた")
                v112_empty_deck.discard(player)
            elif "to_deck" in kind and e.get("player", e.get("owner")) == player or kind in ("mulligan", "shuffle_hand_into_deck"):
                v112_empty_deck.discard(player)
        if kind in ("attack", "turn_end", "game_end", "halted") and w is not None:
            found += v112_close(w)
            v112_window = w = None
        if kind == "attack":
            v112_window = {"key": attack_window["effect"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "coins": [], "draws": [], "locks": [],
                           "paralysis": 0, "energy": list(energy.get(ids.get(e["pokemon"]), ()))}
            return found
        if w is None:
            return found
        if kind == "copy_attack":
            w["key"] = e["copied"]
        elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
            w["coins"].append(e["result"])
        elif kind == "draw" and e["player"] == w["player"]:
            w["draws"].append(tuple(e["cards"]))
            w["hand_at_draw"] = list(hand[e["player"]])
        elif kind == "special_condition" and e.get("condition") == "paralysis" and e.get("effect") == w["key"]:
            w["paralysis"] += 1
        elif kind in ("persistent_effect_added", "persistent_effect_skipped") and e.get("persistent_effect") == CannotUseOwnAttack.kind and e.get("effect") == w["key"]:
            w["locks"].append((kind, e.get("pokemon_id"), e.get("target_attack_index")))
        return found

    def v112_close(w: dict) -> list[str]:
        """v0.112: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。"""
        found: list[str] = []
        text = v111_printed_text(w["key"])
        matched = V112_COINS_DRAW.fullmatch(text or "")
        if matched is not None:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            per = int(matched.group(2))
            # 「X」エネルギーの個数: 基本エネルギーカードは印刷の色が「X」なら 1、特殊エネルギーカードは登録の出すエネルギーのうち「X」だけのもの（無色2個エネルギーは 0。色の決まらない
            # カードではエンジンが止まる）。色を変える効果（［エナジーコンバーター］など）は組み立てない（単体のテストが確かめる）
            units = sum((1 if state.printed_def(uid).provides is color else 0) if state.printed_def(uid).is_basic_energy
                        else sum(1 for unit in state.effects.energy_effect(state.printed_def(uid)).units() if unit == frozenset({color}))
                        for uid in w["energy"])
            heads = sum(1 for side in w["coins"] if side == "heads")
            if len(w["coins"]) != units:
                found.append(f"{w['key']} のコイン {len(w['coins'])} 枚が、ログから組み立てた「{color.ja}」エネルギーの個数 {units}（エネルギーカード {len(w['energy'])} 枚）と違う")
            if len(w["draws"]) != 1:
                found.append(f"{w['key']} で引いた回数 {len(w['draws'])} が 1 回ではない")
            else:
                drawn = w["draws"][0]
                if len(drawn) > heads * per:
                    found.append(f"{w['key']} で引いた {len(drawn)} 枚が、「おもて」の数 {heads} × {per} より多い")
                if any(owner.get(uid) != w["player"] or uid in w.get("hand_at_draw", ()) for uid in drawn):
                    found.append(f"{w['key']} で引いたカード {drawn} が、自分の山札のカードではない")
                if len(drawn) < heads * per:
                    v112_empty_deck.add(w["player"])
        if text == V112_PARALYZE_ELSE_LOCK_TEXT:
            if len(w["coins"]) != 1:
                found.append(f"{w['key']} のコインが {len(w['coins'])} 枚（1 枚のはず）")
            else:
                side = w["coins"][0]
                added = [x for x in w["locks"] if x[0] == "persistent_effect_added"]
                if side == "heads" and w["locks"]:
                    found.append(f"{w['key']} の「おもて」で、自分にワザを使えない効果を与えた")
                if side == "tails" and w["paralysis"]:
                    found.append(f"{w['key']} の「うら」で、相手をマヒにした")
                if side == "tails" and (len(w["locks"]) != 1 or (added and (added[0][1] != w["pokemon_id"] or added[0][2] != _attack_key(w["key"])[1]))):
                    found.append(f"{w['key']} の「うら」で、ワザを使ったポケモン {w['pokemon_id']} にこのワザを使えない効果を 1 つ与えていない（{w['locks']}）")
        return found

    def v113_units(cards, color: EnergyType) -> int:
        """v0.113: ログから組み立てた場のポケモンについているカード ``cards`` の「``color``」エネルギーの個数（基本エネルギーカードは印刷の色が「X」なら 1、特殊エネルギーカードは
        登録の出すエネルギーのうち「X」だけのもの。色を変える効果は組み立てない。v0.112 の数え方と同じ）。"""
        return sum((1 if state.printed_def(uid).provides is color else 0) if state.printed_def(uid).is_basic_energy
                   else sum(1 for unit in state.effects.energy_effect(state.printed_def(uid)).units() if unit == frozenset({color}))
                   for uid in cards)

    def v113_typed_card(uid: int, color: EnergyType) -> bool:
        """v0.113: 場の外のカード ``uid`` が「「``color``」エネルギーカード」か（印刷の定義から。基本エネルギーカードは印刷の色、特殊エネルギーカードは出すエネルギーがどれも「X」1 色）。"""
        definition = state.printed_def(uid)
        if definition.category != "energy":
            return False
        if definition.is_basic_energy:
            return definition.provides is color
        units = state.effects.energy_effect(definition).units()
        return bool(units) and all(unit == frozenset({color}) for unit in units)

    def v113_snapshot(w: dict) -> None:
        """v0.113: 処理するワザの時点の、ログから組み立てた場（お互いの場のポケモンの数・自分のベンチの名前・使い手のエネルギー・自分の場のエネルギーカード・ベンチの空き）。"""
        player, pid = w["player"], w["pokemon_id"]
        own = [p for p in in_play if pokemon_owner.get(p) == player]
        w["field"] = len(in_play)
        w["bench"] = [p for p in own if p != active_of.get(player)]
        w["bench_full"] = len(w["bench"]) >= bench_limit_now()
        w["own"] = own
        w["energy_of"] = {p: list(energy.get(p, ())) for p in own}
        w["attacker_energy"] = list(energy.get(pid, ()))

    def v115_snapshot(w: dict) -> None:
        """v0.115: 処理するワザの時点の、ログから組み立てた場（相手の対戦ポケモン・おたがいの控え・場のポケモンのいちばん上のカードのタイプ・ついているカード）。控えの並びは
        組み立てないので、対象は集合で比べる（コインと対象の対応はログ ``pokemon_coin_results`` の並びで確かめる）。"""
        player = w["player"]
        opponent = 1 - player
        w["opp_active"] = active_of.get(opponent)
        w["opp_bench"] = {p for p in in_play if pokemon_owner.get(p) == opponent and p != active_of.get(opponent)}
        w["own_active"] = active_of.get(player)
        w["own_bench"] = {p for p in in_play if pokemon_owner.get(p) == player and p != active_of.get(player)}
        w["energy_of"] = {p: list(energy.get(p, ())) for p in in_play}
        w["field"] = set(in_play)

    def v115_type(pid: int) -> EnergyType | None | str:
        """v0.115: ログから組み立てた場のポケモン ``pid`` の今のタイプ（いちばん上のカードの印刷のタイプ）。うらのカード・色マーカー・色を変えた記録・「ばける」・［せんすい］の記録の
        あるポケモンは組み立てないので ``"unknown"``（確かめない）。"""
        if pid in face_down_pids or pid in shifts or pid in disguised or pid in color_types or any(m["marker"] == "color" for m in marks.get(pid, [])) or pid not in top:
            return "unknown"
        return state.in_play_def(top[pid]).pokemon_type

    def v115_energy_cards(pid: int, cards) -> int:
        """v0.115: ログから組み立てた場のポケモンについている「エネルギーカード」の枚数（印刷の定義がエネルギーのカードと、［エネエネ］でエネルギーとしてついたカード）。"""
        return sum(1 for uid in cards if state.printed_def(uid).category == "energy" or uid in converted_units)

    def v115_problems(e: dict) -> list[str]:
        """v0.115: 場・ベンチへのダメージ、対象ごとのコイン、ダメージの配分のワザを、エンジンの登録・計算を読まずに確かめる（処理したワザの印刷の文面と、ログから組み立てた場・コイン・
        カードの動き・基本となるダメージから）。ESPのやり直しは、やり直した結果だけを使う（``esp_redo`` の前の最初の結果を除く。条件つきで続けて投げるコインは、最初と最後で枚数が
        違いうる）。

        - しょうげきは: コイン 1 枚。「おもて」なら相手の場の全員（ワザの時点）に弱点・抵抗力に関係なく決まった量、そのあと入れ替え（相手の控えがいれば。入れ替えか、HP 以上で入れ替え
          なかったログ）。「うら」ならダメージも入れ替えもない
        - びっくりサンダー: 目安のダメージのあと、面の並びが T・HT・HH のどれか（「うら」のあとに投げない。控えがいなければ投げない）。HH・HT なら相手の控え全員に 2 枚目の面の量、T なら控えへの
          ダメージはない
        - すなあらし: 受けたのは、おたがいの場の、今のタイプ（組み立てられるもの）が説明のタイプでないポケモンだけで、全員。量は決まった数（弱点・抵抗力に関係なく）
        - なぎたおす: コインの対象（ログの並び）は相手の控え → 自分の控えで、ワザの時点のおたがいの控えと同じ。コインの面（ESPのあとの最後の面）がログと同じで、「おもて」の対象だけが受ける
        - サイコスプラッシュ: 受けたのは相手の場のエネルギーカードをつけているポケモン全員で、それぞれの基本となるダメージはその個体のカードの枚数 × 決まった数
        - ばくれつしんか: コイン 1 枚。「おもて」なら相手の場の全員に決まった量、そのあと説明の名前のカードで使い手を進化させるか、選べるカードがないログ。「うら」ならどれもなく、山札を切らない
        - やまくだき: コインの枚数が使い手の「X」の基本エネルギーカードの枚数。基本となるダメージは「おもて」の数 × N、相手の山札の上からトラッシュしたのは「おもて」の数ぶん
        - ぶんなげる: ワザの時点で相手に控えがいれば相手の対戦ポケモンへの基本となるダメージは説明の数で、控え 1 匹にも決まった量。いなければ目安で、控えへのダメージはない
        - ちていいどう: 相手の控えの 1〜最大の異なるポケモンに決まった量。相手の対戦ポケモンへのダメージはない。使い手にワザを使えない効果を 1 つ
        - ウォーターボム・がんせきくだき・ロックブラスト: 配った単位の数が、多いエネルギーの個数（上限まで）・コインの「おもて」の数・使い手からトラッシュしたその色の基本エネルギーカードの
          枚数と同じ。配る先はワザの時点の相手の控え（ロックブラストは相手の場）で、合計がちょうど単位の数。配った先のそれぞれに 1 回だけ、単位の数 × N の基本となるダメージ
        - いしなだれ: 目安のダメージのあと、相手の控え 1 匹にだけ決まった量（相手の対戦ポケモンにもう一度与えない）"""
        nonlocal v115_window
        found: list[str] = []
        kind = e["kind"]
        w = v115_window
        if kind in ("attack", "turn_end", "game_end", "halted") and w is not None:
            found += v115_close(w, log_ended=kind in ("game_end", "halted"))
            v115_window = w = None
        if kind == "attack":
            v115_window = w = {"key": attack_window["effect"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "events": [], "coins": [],
                               "interrupted": False}
            v115_snapshot(w)
            return found
        if w is None:
            return found
        if kind == "copy_attack":
            w.update(key=e["copied"], coins=[], events=[])
            v115_snapshot(w)
        elif kind in ("confusion_damage",) or (kind == "attack_failed" and e.get("reason") in ("attack_check", "confusion", "baby_rule")):
            w["interrupted"] = True
        elif kind in ("secret_plan_revealed", "secret_plan_discarded"):
            w["interrupted"] = True  # うらのカードをおもてにした（受けるポケモンが変わりうる）ワザは確かめない
        elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
            w["coins"].append(e["result"])
        elif kind == "esp_redo" and e.get("effect") == w["key"]:
            first, last = len(e["original"]), len(e["redone"])
            if w["coins"][-(first + last):-last] != list(e["original"]) or w["coins"][-last:] != list(e["redone"]):
                found.append(f"{e['turn']} 番の {w['key']} のESPのやり直し {e['original']} → {e['redone']} が、そのワザのコインと合わない")
            del w["coins"][-(first + last):-last]
        elif kind in ("damage", "damage_prevented", "attack_evaded"):
            pid = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
            if kind != "attack_evaded" or e.get("element") == "damage":
                w["events"].append((kind, e, pid))
        else:
            w["events"].append((kind, e, None))
        return found

    def v115_close(w: dict, *, log_ended: bool) -> list[str]:
        """v0.115: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。"""
        found: list[str] = []
        if w["interrupted"]:
            return found
        key, player, text = w["key"], w["player"], v111_printed_text(w["key"]) or ""
        events = w["events"]
        heads = sum(1 for side in w["coins"] if side == "heads")
        damages = [(x, pid) for k, x, pid in events if k == "damage" and not x.get("retaliation")]
        touched = {pid for k, x, pid in events if k in ("damage", "damage_prevented", "attack_evaded") and not x.get("retaliation")}
        guard_checks = {x.get("pokemon_id") for k, x, _ in events if k in ("damage_guard_check", "timed_damage_guard_check", "reflect_shield_check")}
        touched |= guard_checks

        def base(x):
            return x["steps"][0][1] if x.get("steps") else None

        printed = None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        if definition is not None and 0 <= index < len(definition.attacks):
            printed = definition.attacks[index].damage
        opp_all = ({w["opp_active"]} if w["opp_active"] is not None else set()) | w["opp_bench"]
        bench_damages = [(x, pid) for x, pid in damages if x.get("target") in ("opponent_bench", "self_bench")]
        active_damages = [(x, pid) for x, pid in damages if (x.get("target") or "opponent_active") == "opponent_active"]

        def spread(expected: set, amount: int, what: str) -> None:
            if touched != expected:
                found.append(f"{key} の{what}を受けたポケモン {sorted(touched)} が、ワザの時点の {sorted(expected)} と違う")
            for x, pid in damages:
                if base(x) != amount or not x.get("ignore_weakness_resistance"):
                    found.append(f"{key} のポケモン {pid} への基本となるダメージ {base(x)}（弱点・抵抗力に関係なく: {x.get('ignore_weakness_resistance')}）が {amount} ではない")

        matched = V115_SHOCK_WAVE.fullmatch(text)
        if matched is not None:
            switched = [k for k, _, _ in events if k in ("forced_switch", "forced_switch_skipped")]
            if len(w["coins"]) != 1:
                found.append(f"{key} のコインが {len(w['coins'])} 枚（1 枚のはず）")
            elif w["coins"][0] == "tails":
                if touched or switched:
                    found.append(f"{key} の「うら」で、ダメージ {sorted(touched)}・入れ替え {switched} がある")
            else:
                spread(opp_all, int(matched.group(1)), "ダメージ")
                if not log_ended and w["opp_bench"] and len(switched) != 1:
                    found.append(f"{key} の「おもて」で、相手に控えがいるのに入れ替え（入れ替えなかったログ）が 1 つではない（{switched}）")
        matched = V115_SURPRISE.fullmatch(text)
        if matched is not None:
            coins = w["coins"]
            chain = tuple(coins)
            if w["opp_bench"] and chain not in (("tails",), ("heads", "tails"), ("heads", "heads")):
                found.append(f"{key} のコインの面の並び {chain} が、T・HT・HH のどれでもない（「うら」のあとに投げた・「おもて」のあとに投げなかった）")
            if not w["opp_bench"] and coins:
                found.append(f"{key} で、相手に控えがいないのにコインを投げた（{chain}）")
            if active_damages and base(active_damages[0][0]) != printed or not active_damages and w["opp_active"] not in touched:
                found.append(f"{key} の相手の対戦ポケモンへの基本となるダメージが目安 {printed} ではない（受けなかったなら、無効・受けないログがある）")
            amount = int(matched.group(1)) if chain == ("heads", "heads") else int(matched.group(2)) if chain == ("heads", "tails") else 0
            bench_touched = touched - ({w["opp_active"]} if w["opp_active"] is not None else set())
            if bench_touched != (w["opp_bench"] if amount else set()) or any(base(x) != amount or not x.get("ignore_weakness_resistance") for x, _ in bench_damages):
                found.append(f"{key} の控えへのダメージ {[(pid, base(x)) for x, pid in bench_damages]} が、面の並び {chain} の量 {amount}・相手の控え全員と合わない")
        matched = V115_SANDSTORM.fullmatch(text)
        if matched is not None:
            excluded = next(t for t in EnergyType if t.ja == matched.group(1))
            types = {pid: v115_type(pid) for pid in w["field"]}
            if "unknown" not in types.values():
                spread({pid for pid, t in types.items() if t is not excluded}, int(matched.group(2)), "ダメージ")
        matched = V115_MOW_DOWN.fullmatch(text)
        if matched is not None:
            results = [x for k, x, _ in events if k == "pokemon_coin_results"]
            targets = tuple(results[0]["targets"]) if results else ()
            opp_count = len(w["opp_bench"])
            if len(results) > 1 or (w["opp_bench"] | w["own_bench"]) and not results:
                found.append(f"{key} のコインの対象のログが {len(results)} 個")
            elif results:
                faces = tuple(results[0]["results"])
                if set(targets[:opp_count]) != w["opp_bench"] or set(targets[opp_count:]) != w["own_bench"] or len(targets) != opp_count + len(w["own_bench"]):
                    found.append(f"{key} のコインの対象 {targets} が、相手の控え {sorted(w['opp_bench'])} → 自分の控え {sorted(w['own_bench'])} の順ではない")
                if list(faces) != w["coins"] and not [k for k, _, _ in events if k == "esp_redo_declined"]:
                    found.append(f"{key} の対象ごとの面 {faces} が、そのワザのコイン {w['coins']} と違う")
                expected = {pid for pid, face in zip(targets, faces) if face == "heads"}
                if not log_ended and touched - {w["opp_active"]} != expected:
                    found.append(f"{key} で控えのダメージを受けたポケモン {sorted(touched - {w['opp_active']})} が、「おもて」の対象 {sorted(expected)} と違う（HT と TH を区別する）")
                for x, pid in bench_damages:
                    side = "opponent_bench" if pid in w["opp_bench"] else "self_bench"
                    if base(x) != int(matched.group(1)) or x.get("target") != side or not x.get("ignore_weakness_resistance"):
                        found.append(f"{key} の控え {pid} へのダメージ（{x.get('target')}・{base(x)}）が {side}・{matched.group(1)} ではない")
        matched = V115_PSYCHO_SPLASH.fullmatch(text)
        if matched is not None:
            per = int(matched.group(1))
            expected = {pid for pid in opp_all if v115_energy_cards(pid, w["energy_of"].get(pid, ())) > 0}
            if touched != expected:
                found.append(f"{key} を受けたポケモン {sorted(touched)} が、エネルギーカードをつけている相手のポケモン {sorted(expected)} と違う")
            for x, pid in damages:
                cards = v115_energy_cards(pid, w["energy_of"].get(pid, ()))
                if base(x) != cards * per or not x.get("ignore_weakness_resistance"):
                    found.append(f"{key} のポケモン {pid} への基本となるダメージ {base(x)} が、そのポケモンのエネルギーカード {cards} 枚 × {per} ではない")
        matched = V115_EXPLOSIVE.fullmatch(text)
        if matched is not None:
            evolved = [x for k, x, _ in events if k == "evolve" and x.get("effect") == key]
            none = [k for k, _, _ in events if k == "evolve_from_deck_none"]
            shuffles = [x for k, x, _ in events if k == "shuffle" and x["player"] == player]
            if len(w["coins"]) != 1:
                found.append(f"{key} のコインが {len(w['coins'])} 枚（1 枚のはず）")
            elif w["coins"][0] == "tails":
                if touched or evolved or none or shuffles:
                    found.append(f"{key} の「うら」で、ダメージ・進化・山札を見たログ・切ったログがある")
            else:
                spread(opp_all, int(matched.group(1)), "ダメージ")
                if any(state.printed_def(x["to_card"]).name_ja != matched.group(2) or x["pokemon_id"] != w["pokemon_id"] for x in evolved):
                    found.append(f"{key} で進化させたカード {[x['to_card'] for x in evolved]} が、使い手に重ねた「{matched.group(2)}」ではない")
                if not log_ended and (len(evolved) + len(none) > 1 or len(shuffles) > 1 or (evolved and len(shuffles) != 1)):
                    found.append(f"{key} の進化 {len(evolved)}・選べるカードなし {len(none)}・山札を切った回数 {len(shuffles)} が合わない")
        matched = V115_MOUNTAIN.fullmatch(text)
        if matched is not None:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            cards = [uid for uid in w["energy_of"].get(w["pokemon_id"], ()) if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is color]
            milled = [x for k, x, _ in events if k == "discard_from_deck" and x["player"] == 1 - player]
            if len(w["coins"]) != len(cards):
                found.append(f"{key} のコイン {len(w['coins'])} 枚が、使い手の「{color.ja}」の基本エネルギーカード {len(cards)} 枚と違う")
            if active_damages and base(active_damages[0][0]) != heads * int(matched.group(2)):
                found.append(f"{key} の基本となるダメージ {base(active_damages[0][0])} が「おもて」の数 {heads} × {matched.group(2)} ではない")
            count = sum(len(x["cards"]) for x in milled)
            # v0.256: 山札の不足の規約の記録（必要な数が「おもて」の数）があれば、その処理した数（あるだけ）
            short = [x for k, x, _ in events if k == "convention_applied" and x.get("convention") in TR9_RULES and x.get("required") == heads and x.get("target_owner") == 1 - player]
            if not log_ended and count != (short[0].get("processed") if short else heads):
                found.append(f"{key} で相手の山札の上からトラッシュした {count} 枚が、「おもて」の数 {heads} と違う（ダメージが無効でもトラッシュする）")
            if any(owner.get(uid) != 1 - player for x in milled for uid in x["cards"]):
                found.append(f"{key} でトラッシュしたカードが、相手の山札のカードではない")
        matched = V115_HURL.fullmatch(text)
        if matched is not None:
            if w["opp_bench"]:
                if active_damages and base(active_damages[0][0]) != int(matched.group(1)):
                    found.append(f"{key} の相手に控えがいるときの基本となるダメージ {base(active_damages[0][0])} が {matched.group(1)} ではない")
                bench = touched - {w["opp_active"]}
                if not log_ended and (len(bench) != 1 or not bench <= w["opp_bench"] or any(base(x) != int(matched.group(2)) for x, _ in bench_damages)):
                    found.append(f"{key} の控えへのダメージ {[(pid, base(x)) for x, pid in bench_damages]} が、相手の控え 1 匹に {matched.group(2)} ではない")
            else:
                if active_damages and base(active_damages[0][0]) != printed or bench_damages:
                    found.append(f"{key} の相手に控えがいないときのダメージが、目安 {printed} だけではない")
        matched = V115_EARTH_MOVE.fullmatch(text)
        if matched is not None:
            locks = [x for k, x, _ in events if k == "persistent_effect_added" and x.get("pokemon_id") == w["pokemon_id"]]
            # v0.298（docs/audit-zero-bench-choice-v0.298.md）: 続行規約 PC-UP-TO-ZERO-CHOICE（v0.258。TR11 からの集合）の 0 匹の記録（相手の控えの数、ワザを使ったプレイヤー）が
            # あれば、ダメージを受けた控えは 0 匹。記録がなければ、控えがいるときは今までどおり 1〜最大の数（規約の記録そのものは s2a_problems が集合と照らす）
            zero = [x for k, x, _ in events if k == "convention_applied" and x.get("convention") in TR11_RULES and x.get("code") == "UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE"]
            if zero:
                if len(zero) != 1 or zero[0].get("player") != w["player"] or zero[0].get("available") != len(w["opp_bench"]) or touched or active_damages:
                    found.append(f"{key} の 0 匹を選んだ記録 {[(x.get('player'), x.get('available')) for x in zero]} が、ワザを使ったプレイヤー・相手の控え {len(w['opp_bench'])} 匹と合わないか、"
                                 f"ダメージを受けたポケモン {sorted(touched)} がある")
            elif active_damages or not touched <= w["opp_bench"] or (w["opp_bench"] and not log_ended and not 1 <= len(touched) <= int(matched.group(1))):
                found.append(f"{key} のダメージを受けたポケモン {sorted(touched)} が、相手の控えの 1〜{matched.group(1)} 匹ではない")
            if any(base(x) != int(matched.group(2)) or not x.get("ignore_weakness_resistance") for x, _ in damages):
                found.append(f"{key} の控えへの基本となるダメージが {matched.group(2)}（弱点・抵抗力に関係なく）ではない")
            if not log_ended and len(locks) > 1:
                found.append(f"{key} で使い手にワザを使えない効果を {len(locks)} 回与えた")
        allocated = [x for k, x, _ in events if k == "damage_allocated"]
        allocation = None
        matched = V115_WATER_BOMB.fullmatch(text)
        if matched is not None:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            attack = definition.attacks[index]
            extra = min(max(0, v113_units(w["energy_of"].get(w["pokemon_id"], ()), color) - len(attack.cost)), int(matched.group(3)))
            allocation = (extra if w["opp_bench"] else 0, w["opp_bench"], int(matched.group(2)))
            if active_damages and base(active_damages[0][0]) != printed or not active_damages and w["opp_active"] not in touched:
                found.append(f"{key} の相手の対戦ポケモンへの基本となるダメージが目安 {printed} ではない（受けなかったなら、無効・受けないログがある）")
        matched = V115_ROCK_SMASH.fullmatch(text)
        if matched is not None:
            if len(w["coins"]) != (int(matched.group(1)) if w["opp_bench"] else 0):
                found.append(f"{key} のコイン {len(w['coins'])} 枚が、相手に控えがいるときの {matched.group(1)} 枚・いないときの 0 枚と合わない")
            allocation = (heads if w["opp_bench"] else 0, w["opp_bench"], int(matched.group(2)))
        matched = V115_ROCK_BLAST.fullmatch(text)
        if matched is not None:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            discarded = [x["energy"] for k, x, _ in events if k == "discard_energy" and x.get("pokemon_id") == w["pokemon_id"]]
            if len(discarded) > int(matched.group(2)) or any(not (state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is color)
                                                            or uid not in w["energy_of"].get(w["pokemon_id"], ()) for uid in discarded):
                found.append(f"{key} でトラッシュしたカード {discarded} が、使い手の「{color.ja}」の基本エネルギーカード {matched.group(2)} 枚までではない")
            allocation = (len(discarded), opp_all, int(matched.group(3)))
        if allocation is not None:
            units, targets, per = allocation
            if not log_ended and (len(allocated) != (1 if units else 0)):
                found.append(f"{key} の配分のログが {len(allocated)} 個（単位 {units}）")
            for x in allocated:
                counts = dict(zip(x["targets"], x["counts"]))
                if x["units"] != units or sum(x["counts"]) != units or set(x["targets"]) != targets or x["per"] != per or any(c < 0 for c in x["counts"]):
                    found.append(f"{key} の配分 {counts}（単位 {x['units']}・1 単位 {x['per']}）が、得た単位 {units}・配る先 {sorted(targets)}・1 単位 {per} と合わない（合計はちょうど単位の数）")
                received = Counter(pid for _, pid in damages if pid != (w["opp_active"] if V115_ROCK_BLAST.fullmatch(text) is None else None))
                bench_received = {pid: base(xx) for xx, pid in damages if pid in counts}
                if any(n > 1 for n in received.values()):
                    found.append(f"{key} で同じポケモンに配ったダメージを 2 回以上与えた（{dict(received)}。回数は合算する）")
                for pid, count in counts.items():
                    if count and pid not in touched:
                        found.append(f"{key} で配った先 {pid}（{count} 単位）がダメージを受けていない")
                    if count and pid in bench_received and bench_received[pid] != count * per:
                        found.append(f"{key} の {pid} への基本となるダメージ {bench_received[pid]} が {count} 単位 × {per} ではない")
                    if not count and pid in bench_received:
                        found.append(f"{key} で 0 単位の {pid} にダメージを与えた")
        matched = V115_ROCK_SLIDE.fullmatch(text)
        if matched is not None:
            extra = [(x, pid) for x, pid in damages if pid != w["opp_active"]]
            # v0.287: 相手の対戦ポケモンを選んだ規約の記録（TR38）があれば、相手の対戦ポケモンへの 2 回目のダメージが選んだポケモンへのダメージ（基本 = 説明の数）で、控えは受けない
            chose_active = any(k == "convention_applied" and x.get("convention") in TR38_RULES for k, x, _ in events)
            if chose_active:
                if len(active_damages) > 2 or extra or (len(active_damages) == 2 and base(active_damages[1][0]) != int(matched.group(1))):
                    found.append(f"{key} で相手の対戦ポケモンを選んだ（規約 TR38）のに、ダメージ {[(pid, base(x)) for x, pid in damages]} が、相手の対戦ポケモンへの目安と"
                                 f"別の {matched.group(1)} ではない")
            elif len(active_damages) > 1:
                found.append(f"{key} で相手の対戦ポケモンにダメージを 2 回与えた（SLD1 で止めるはず）")
            if not chose_active and not log_ended and w["opp_bench"] and (len(extra) != 1 or extra[0][1] not in w["opp_bench"] or base(extra[0][0]) != int(matched.group(1))):
                found.append(f"{key} の選んだポケモンへのダメージ {[(pid, base(x)) for x, pid in extra]} が、相手の控え 1 匹に {matched.group(1)} ではない")
        return found

    def v116_snapshot(w: dict) -> None:
        """v0.116: 処理するワザの時点の、ログから組み立てた場（使い手のエネルギーカード・ダメージ、相手の対戦ポケモン・おたがいの控え、相手の対戦ポケモンのエネルギーカード）。"""
        player = w["player"]
        opponent = 1 - player
        w["opp_active"] = active_of.get(opponent)
        w["opp_bench"] = {p for p in in_play if pokemon_owner.get(p) == opponent and p != active_of.get(opponent)}
        w["own_bench"] = {p for p in in_play if pokemon_owner.get(p) == player and p != active_of.get(player)}
        w["opp_all"] = {p for p in in_play if pokemon_owner.get(p) == opponent}
        w["attacker_energy"] = list(energy.get(w["pokemon_id"], ()))
        w["attacker_damage"] = damage[w["pokemon_id"]]
        w["opp_active_energy"] = list(energy.get(w["opp_active"], ()))

    def v116_attached(e: dict) -> list[tuple[int | None, int, bool]]:
        """v0.116: ログ ``e`` で場のポケモンについたエネルギーカード（(場のポケモンの番号, カード, 場のほかのポケモンからのつけ替えか)）。"""
        kind = e["kind"]
        if kind == "attach_energy":
            return [(ids.get(e["target"]), uid, False) for uid in (e["energy"], e.get("energy2")) if uid is not None]
        if kind == "power_attach_energy":
            return [(e["to_pokemon_id"], e["energy"], False)]
        if kind in ("attach_energy_from_deck", "power_attach_from_deck"):
            return [(e["pokemon_id"], e["card"], False)]
        if kind in ("attach_energy_from_discard", "attach_energy_from_hand", "power_attach_from_discard"):
            return [(e["pokemon_id"], uid, False) for uid in e["cards"]]
        if kind in ("attack_attach_energy", "move_energy") or kind == "move_opponent_energy" and e["result"] == "attached":
            return [(e["to_pokemon_id"], e["energy"], True)]
        return []

    def v116_problems(e: dict) -> list[str]:
        """v0.116: エネルギーの付け替え・ついた時の効果・付属カードの回収と退化のワザを、エンジンの登録・計算を読まずに確かめる（処理したワザの印刷の文面と、ログから組み立てた場・コイン・
        カードの動きから）。ログ ``e`` の組み立て直しの前に呼ぶ（ログから組み立てた場は ``e`` の前の場）。

        - しこみどく・エナジーショック: 与えるのはそのワザの中で、相手の対戦ポケモンに 1 つ、はたらく番は次の番、特殊状態は文面のもの。はたらく番に、そのポケモンに手札・山札・トラッシュから
          エネルギーカードがついたら、カードごとに 1 回だけ ``attach_status_triggered`` があり、そのすぐあとにその特殊状態（置きかえ・ならないログを含む）。はたらく番でない・ついていない・
          2 度目のものはない。場のほかのポケモンからのつけ替えで、効果がはたらくポケモンについていない（AT1 で止まるはず）
        - やみのしょくしゅ: 与えるのはそのワザの中で、相手の対戦ポケモンに、はたらく番は次の番。はたらく番の、効果を受けたポケモンの進化は、ワザ・特殊能力の効果だけ
        - バトンタッチ・はらだいこ・エナジーサイクル・エナジーコントロール・げんしのしずく・よびもどす・とりかこむ・さいせい・エナジーさいせい・ツイスター・トランスダメージ・
          クロスアタック: ワザの終わりに ``v116_close``（処理の対象がなくコインを投げなかったワザは、その効果がないことだけを確かめる。p.309）"""
        nonlocal v116_window, v116_trigger_due
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        if v116_trigger_due is not None:
            due = v116_trigger_due
            replaced_first = kind == "special_conditions_removed" and e.get("reason") == "replaced" and e["pokemon_id"] == due["pokemon_id"]
            if not replaced_first:
                v116_trigger_due = None
                if kind not in ("special_condition", "special_condition_prevented") or e["pokemon_id"] != due["pokemon_id"] or e["condition"] != due["condition"] \
                        or e.get("effect") != due["effect"]:
                    found.append(f"{due['turn']} 番の attach_status_triggered（ポケモン {due['pokemon_id']}・{due['condition']}）のすぐあとに、その特殊状態のログがない（{kind}）")
        w = v116_window
        if kind == "persistent_effect_added" and e["persistent_effect"] in ("status_on_energy_attach", "evolution_lock"):
            text = (v111_printed_text(w["key"]) if w is not None else None) or ""
            matched = V116_ATTACH_STATUS.fullmatch(text) if e["persistent_effect"] == "status_on_energy_attach" else V116_DARK_TENTACLE.match(text)
            condition = {"どく": "poison", "マヒ": "paralysis"}.get(next((g for g in matched.groups() if g), None)) if matched is not None and matched.groups() else None
            if w is None or matched is None or e.get("effect") != w["key"] or e["pokemon_id"] != w["opp_active"] or e["active_turn"] != turn + 1 \
                    or e["persistent_effect"] == "status_on_energy_attach" and e.get("condition") != condition:
                found.append(f"{turn} 番の {e['persistent_effect']}（ポケモン {e['pokemon_id']}・{e.get('condition')}）が、そのワザの文面・相手の対戦ポケモン・次の番と合わない")
            if e["persistent_effect"] == "status_on_energy_attach":
                v116_triggers.setdefault(e["pokemon_id"], []).append({"created_turn": turn, "active_turn": e["active_turn"], "condition": e.get("condition"),
                                                                       "effect": e.get("effect")})
            else:
                v116_locks[e["pokemon_id"]] = e["active_turn"]
        elif kind == "persistent_effect_removed" and e["persistent_effect"] == "status_on_energy_attach":
            effects = v116_triggers.get(e["pokemon_id"], [])
            match = next((x for x in effects if x["created_turn"] == e["created_turn"]), None)
            if match is None:
                found.append(f"{turn} 番に消えた status_on_energy_attach（ポケモン {e['pokemon_id']}・{e['created_turn']} 番）が、ログから組み立てた効果にない")
            else:
                effects.remove(match)
        elif kind == "persistent_effect_removed" and e["persistent_effect"] == "evolution_lock":
            v116_locks.pop(e["pokemon_id"], None)
        elif kind == "evolve" and v116_locks.get(e["pokemon_id"]) == turn and "effect" not in e and "power" not in e:
            found.append(f"{turn} 番に、やみのしょくしゅの効果がはたらくポケモン {e['pokemon_id']} を、手札・トレーナーの効果で進化させた（{e.get('trainer_card')}）")
        for pid, uid, moved in v116_attached(e):
            active = [x for x in v116_triggers.get(pid, ()) if x["active_turn"] == turn]
            if active and moved:
                found.append(f"{turn} 番の {kind} で、ついた時に発動する効果がはたらくポケモン {pid} に場のエネルギーカード {uid} をつけ替えた（AT1 で止まるはず）")
            elif active:
                for x in active:
                    v116_expected[(turn, pid, uid, x["condition"], x["created_turn"])] += 1
        if kind == "attach_status_triggered":
            key = (turn, e["pokemon_id"], e["energy"], e["condition"], e["created_turn"])
            v116_actual[key] += 1
            v116_trigger_due = e
            if v116_actual[key] > v116_expected[key]:
                found.append(f"{turn} 番の attach_status_triggered（ポケモン {e['pokemon_id']}・カード {e['energy']}・{e['condition']}）が、ついたカード・はたらく効果のない・2 度目のもの")
        if kind in ("turn_end", "game_end"):
            missing = sorted(k for k, c in v116_expected.items() if k[0] == turn and c > v116_actual[k])
            if missing:
                found.append(f"{turn} 番に、ついた時に発動する効果がはたらくはずのカード {missing} で、attach_status_triggered がない")
        if kind in ("attack", "turn_end", "game_end", "halted") and w is not None:
            found += v116_close(w, log_ended=kind in ("game_end", "halted"))
            v116_window = w = None
        if kind == "attack":
            v116_window = w = {"key": attack_window["effect"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "events": [], "coins": []}
            v116_snapshot(w)
            return found
        if w is None:
            return found
        if kind == "copy_attack":
            w.update(key=e["copied"], coins=[], events=[])
        elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
            w["coins"].append(e["result"])
        elif kind == "esp_redo" and e.get("effect") == w["key"]:
            first, last = len(e["original"]), len(e["redone"])
            del w["coins"][-(first + last):-last]
        else:
            w["events"].append((kind, e))
        return found

    def v117_problems(e: dict) -> list[str]:
        """v0.117: 場の移動・にげる時の反応・条件付きの特殊能力を、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コイン・カードの動きから）。ログ ``e`` の
        組み立て直しの前に呼ぶ（ログから組み立てた場は ``e`` の前の場）。

        - ［CHASE］: ``chase_check`` は、宣言した「にげる」（``retreat``）のあとの反応で、持ち主は、にげたプレイヤーの相手。持つポケモンは「にげる」の時点の相手のバトル場のポケモンで、
          文面が［CHASE］。1 つの「にげる」に 1 回まで。``chase_counters`` はそのすぐあとの「おもて」だけで、にげたポケモンに文面の数（ダメージではない。10 × 数のまま）
        - おいうち: 効果（``pursuit_on_retreat``）は、そのワザの中で相手の対戦ポケモンに、はたらく番は次の番、量は文面の数。はたらく番の、受けたポケモンの「にげる」ごとに、
          効果 1 つにつき 1 回だけ ``pursuit_damage``・``pursuit_skipped``・``pursuit_prevented`` があり、ほかの入れ替え・ほかの番にはない
        - ［ときわたり］: ``time_travel`` は HP 以上の場のポケモンで、持ち主のコイン。「おもて」なら同じポケモンのきぜつはなく、「うら」ならきぜつする（番の終わりまでに）
        - ［でんせつのからだ］: ``legend_body_discard`` は持ち主のバトル場のポケモンで、すぐあとに、書いたカードをその順に ``discard_attached_trainer``（理由 legend_body）。
          ``trainer_effect_blocked`` はバトル場の、［でんせつのからだ］を持つポケモン
        - ［QUICKEN］: 効果で無効にしたのは、効果を与えた番 + 1 の番の、使ったプレイヤーの場の今の姿の「アンノーン」
        - もちさる: 自分を山札にもどしたあと、コイン 1 枚・「おもて」のときだけトラッシュから 1 枚まで・その山札を 1 回切る（ワザの終わりの前）
        - サイキックダメージ: のせた数がそのワザのコインの「おもて」の数（ESPでやり直した結果）。メガフレイム: トラッシュした枚数がコインの「うら」の数か、足りないならトラッシュせず
          ダメージなし。いかく: 効果を与えた相手が場の「たねポケモン」（いちばん上のカードがたねポケモンのカードで、進化していない）"""
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        st = v117
        prev = st["prev"]
        st["prev"] = e
        ctx = st["retreat"]
        if ctx is not None and kind in ("retreat", "attack", "turn_end", "play_trainer", "pokemon_power", "attach_energy", "end_turn_without_attack", "evolve",
                                        "play_basic_to_bench", "game_end", "halted"):
            if kind not in ("game_end", "halted") and ctx["pursuits_seen"] != len(ctx["pursuits_due"]):
                found.append(f"{ctx['turn']} 番の「にげる」（ポケモン {ctx['pid']}）で、おいうちの効果 {len(ctx['pursuits_due'])} つに、そのダメージ・処理しなかったログが {ctx['pursuits_seen']} つ")
            st["retreat"] = ctx = None
        if st["legend_due"] and not (kind == "discard_attached_trainer" and e.get("reason") == "legend_body"):
            found.append(f"{turn} 番の legend_body_discard のあとに、トラッシュしていないカード {st['legend_due']} がある（{kind}）")
            st["legend_due"] = []
        take = st["take_away"]
        if take is not None:
            if kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == take["effect"]:
                take["coins"].append(e["result"])
            elif kind == "attack_discard_to_deck" and e.get("effect") == take["effect"]:
                take["recovered"] += len(e["cards"])
            elif kind == "shuffle" and e.get("effect") == take["effect"]:
                heads = take["coins"] == ["heads"]
                if len(take["coins"]) != 1 or take["recovered"] > (1 if heads else 0) or e["player"] != take["player"]:
                    found.append(f"{take['turn']} 番のもちさる（ポケモン {take['pid']}）の、もどしたあとのコイン {take['coins']}・トラッシュから山札にもどした {take['recovered']} 枚・"
                                 f"切ったプレイヤー {e['player']} が、コイン 1 枚・「おもて」なら 1 枚まで・自分の山札ではない")
                st["take_away"] = take = None
            elif kind in ("attack", "turn_end", "game_end"):
                if kind != "game_end":
                    found.append(f"{take['turn']} 番のもちさる（ポケモン {take['pid']}）で、もどしたあとに山札を切らないまま {kind} になった")
                st["take_away"] = take = None
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v117_close(w, ended=kind in ("game_end", "halted"))
            st["window"] = w = None
        if kind == "attack":
            st["window"] = w = {"key": attack_window["effect"], "player": e["player"], "pid": ids.get(e["pokemon"]), "coins": [], "events": [],
                                "opp_active": active_of.get(1 - e["player"])}
        elif w is not None:
            if kind == "copy_attack":
                w.update(key=e["copied"], coins=[], events=[])
            elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
                w["coins"].append(e["result"])
            elif kind == "esp_redo" and e.get("effect") == w["key"]:
                first, last = len(e["original"]), len(e["redone"])
                del w["coins"][-(first + last):-last]
            else:
                w["events"].append((kind, e))
        if kind == "retreat":
            pid = ids.get(e["old_active"])
            due = [x for x in st["pursuits"].get(pid, ()) if x["active"] == turn]
            st["retreat"] = ctx = {"turn": turn, "player": e["player"], "pid": pid, "opp_active": active_of.get(1 - e["player"]), "chases": set(),
                                   "pursuits_due": due, "pursuits_seen": 0}
        elif kind == "chase_check":
            effect = _power_effect(state, e.get("power"))
            if ctx is None or not isinstance(effect, E.CountersOnOpponentRetreatWhileActive) or e["player"] != 1 - ctx["player"] \
                    or e["pokemon_id"] != ctx["opp_active"] or e["target_pokemon_id"] != ctx["pid"] or e["pokemon_id"] in ctx["chases"] \
                    or prev is None or prev["kind"] != "coin_flip" or prev.get("source") != "power" or prev["player"] != e["player"] or prev["result"] != e["result"]:
                found.append(f"{turn} 番の［CHASE］の判定（ポケモン {e['pokemon_id']}・{e.get('power')}）が、宣言した「にげる」の時点の相手のバトル場のアンノーンC の、"
                             "持ち主のコインのすぐあとの、1 度目の判定ではない")
            if ctx is not None:
                ctx["chases"].add(e["pokemon_id"])
        elif kind in ("chase_counters", "chase_skipped"):
            effect = _power_effect(state, e.get("power"))
            pid = e["target_pokemon_id"]
            if prev is None or prev["kind"] != "chase_check" or prev["result"] != "heads" or prev["pokemon_id"] != e["pokemon_id"] or ctx is None or pid != ctx["pid"] \
                    or not isinstance(effect, E.CountersOnOpponentRetreatWhileActive):
                found.append(f"{turn} 番の {kind}（ポケモン {pid}）が、にげたポケモンへの［CHASE］の「おもて」の判定のすぐあとではない")
            elif kind == "chase_counters" and (e["counters"] != effect.counters or e["amount"] != effect.counters * state.rules.damage_per_counter
                                               or e["damage_before"] != damage[pid] or e["total_damage"] != damage[pid] + e["amount"]):
                found.append(f"{turn} 番の［CHASE］のダメージカウンター {e['counters']} 個・{e['amount']}（ポケモン {pid}）が、文面の {effect.counters} 個（ダメージではない）・"
                             "ログから組み立てたダメージと合わない")
            elif kind == "chase_skipped" and damage[pid] < hp_of(pid):
                found.append(f"{turn} 番に［CHASE］のダメージカウンターをのせなかったポケモン {pid} が、HP 以上ではない")
        elif kind in ("pursuit_damage", "pursuit_skipped", "pursuit_prevented"):
            pid = e["target_pokemon_id"]
            match = None if ctx is None else next((x for x in ctx["pursuits_due"] if x["attack"] == e.get("attack") and not x.get("used")), None)
            if match is None or pid != ctx["pid"] or e["player"] != 1 - ctx["player"]:
                found.append(f"{turn} 番の {kind}（ポケモン {pid}・{e.get('attack')}）が、宣言した「にげる」でベンチにもどったポケモンの、はたらくおいうちの効果のものではない（2 度目）")
            else:
                match["used"] = True
                ctx["pursuits_seen"] += 1
                # 弱点・抵抗力は計算しない。ベンチにもどったポケモンは対戦ポケモンではないので、使い手の側の対戦ポケモンへの増える効果（悪エネルギー・プラスパワーなど）は
                # 当たらない。増えうるのは、受けるポケモンが受けている「いやなおと」（受けるワザのダメージ +。はたらく番）だけ（減る効果は量を数えずに許す）
                bonus = sum(info["amount"] for (effect_pid, _, _), info in alive.items()
                            if effect_pid == pid and info["kind"] == ReceivedAttackDamageBonus.kind and info["active_turn"] <= turn_now <= info["until"])
                if kind == "pursuit_damage" and (e["amount_before"] != match["amount"] or e["damage_before"] != damage[pid] or e["total_damage"] != damage[pid] + e["amount"]
                                                 or e["amount"] < 0 or e["amount"] > e["amount_before"] + bonus or e["amount"] % state.rules.damage_per_counter):
                    found.append(f"{turn} 番のおいうちのダメージ {e['amount']}（もとの量 {e['amount_before']}）が、効果の量 {match['amount']}・ログから組み立てたダメージと合わない")
                if kind == "pursuit_skipped" and damage[pid] < hp_of(pid):
                    found.append(f"{turn} 番においうちのダメージを与えなかったポケモン {pid} が、HP 以上ではない")
        elif kind == "persistent_effect_added" and e.get("persistent_effect") == "pursuit_on_retreat":
            text = v111_printed_text(e.get("effect")) or ""
            matched = V117_PURSUIT.fullmatch(text)
            # v0.279: 相手のワザとして使った「おいうち」（``copy_attack`` の ``copied``）も、今のワザの効果として数える
            if attack_window is None or matched is None or e.get("effect") not in (attack_window["effect"], attack_window.get("copied")) \
                    or e["pokemon_id"] != active_of.get(1 - attack_window["player"]) or e["active_turn"] != turn + 1 or e.get("amount") != int(matched.group(1)):
                found.append(f"{turn} 番のおいうちの効果（ポケモン {e['pokemon_id']}・{e.get('amount')}）が、そのワザの文面・相手の対戦ポケモン・次の番と合わない")
            st["pursuits"].setdefault(e["pokemon_id"], []).append({"created": turn, "active": e["active_turn"], "attack": e.get("effect"), "amount": e.get("amount")})
        elif kind == "persistent_effect_removed" and e.get("persistent_effect") == "pursuit_on_retreat":
            effects = st["pursuits"].get(e["pokemon_id"], [])
            match = next((x for x in effects if x["created"] == e["created_turn"]), None)
            if match is None:
                found.append(f"{turn} 番に消したおいうちの効果（ポケモン {e['pokemon_id']}・{e['created_turn']} 番）が、ログから組み立てた効果にない")
            else:
                effects.remove(match)
        elif kind == "time_travel":
            pid = e["pokemon_id"]
            effect = _power_effect(state, e.get("power"))
            if not isinstance(effect, E.ReturnToDeckOnHeadsInsteadOfKnockOut) or pid not in in_play or pokemon_owner.get(pid) != e["player"] or damage[pid] < hp_of(pid) \
                    or e.get("attacker") == e["player"]:
                found.append(f"{turn} 番の［ときわたり］（ポケモン {pid}）が、相手のワザのダメージで HP 以上になった持ち主のポケモンのものではない")
            (st["tt_heads"] if e["result"] == "heads" else st["tt_tails"]).add(e["pokemon"])  # きぜつのログ（knock_out）は、いちばん上のカードで照らす
        elif kind == "knock_out" and e.get("pokemon") in st["tt_heads"]:
            found.append(f"{turn} 番に［ときわたり］の「おもて」で山札にもどるポケモン（カード {e['pokemon']}）がきぜつした")
        elif kind == "knock_out":
            st["tt_tails"].discard(e.get("pokemon"))
        elif kind == "legend_body_discard":
            pid = e["pokemon_id"]
            if active_of.get(e["player"]) != pid or not isinstance(_power_effect(state, e.get("power")), E.ImmuneToTrainersWhileActive) or not e["cards"]:
                found.append(f"{turn} 番の［でんせつのからだ］のトラッシュ（ポケモン {pid}）が、持ち主のバトル場の［でんせつのからだ］のポケモンのものではない")
            st["legend_due"] = list(e["cards"])
        elif kind == "discard_attached_trainer" and e.get("reason") == "legend_body":
            if not st["legend_due"] or st["legend_due"][0] != e["card"]:
                found.append(f"{turn} 番に［でんせつのからだ］でトラッシュしたカード {e['card']} が、すぐ前の legend_body_discard のカードの順ではない")
            else:
                st["legend_due"].pop(0)
        elif kind == "trainer_effect_blocked":
            if active_of.get(e["player"]) != e["pokemon_id"] or not isinstance(_power_effect(state, e.get("power")), E.ImmuneToTrainersWhileActive):
                found.append(f"{turn} 番にトレーナーの効果を受けなかったポケモン {e['pokemon_id']} が、バトル場の［でんせつのからだ］のポケモンではない")
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "group_attack_immunity":
            st["quickens"].append((e["player"], turn))
        elif kind in ("damage_prevented", "effect_prevented") and e.get("persistent_effect") == "group_attack_immunity":
            pid = e["pokemon_id"]
            owner_ = pokemon_owner.get(pid)
            if (owner_, turn - 1) not in st["quickens"] or form_def(pid).name_group != "アンノーン":
                found.append(f"{turn} 番に［QUICKEN］で無効にしたポケモン {pid} が、前の番に効果を与えたプレイヤーの場の「アンノーン」ではない")
        elif kind == "return_in_play_to_deck" and "effect" in e and isinstance(_effect_of_event(state, e), E.ReturnSelfToDeckThenCoinDiscardCardToDeck):
            st["take_away"] = {"turn": turn, "effect": e["effect"], "player": e["player"], "pid": e["pokemon_id"], "coins": [], "recovered": 0}
        if kind in ("turn_end", "game_end"):
            if kind == "turn_end" and st["tt_tails"]:
                found.append(f"{turn} 番の［ときわたり］の「うら」のポケモン（カード {sorted(st['tt_tails'])}）が、きぜつしていない")
            st["tt_heads"], st["tt_tails"] = set(), set()
        return found

    def v117_close(w: dict, *, ended: bool) -> list[str]:
        """v0.117: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。サイキックダメージ・メガフレイム・いかく。"""
        found: list[str] = []
        key = w["key"]
        effect = _effect_of_key(state, key)
        events = [(k, x) for k, x in w["events"] if x.get("effect") == key]
        if any(k == "confusion_damage" for k, _ in w["events"]) or any(k == "attack_failed" for k, _ in events):
            return found
        heads = sum(1 for side in w["coins"] if side == "heads")
        if isinstance(effect, E.CoinsCountersOnOpponent):
            placed = [x for k, x in events if k == "place_damage_counters"]
            if (heads and placed and sum(x["counters"] for x in placed) != heads) or (not heads and placed) or len(placed) > 1:
                found.append(f"{key} でのせたダメージカウンター {[x['counters'] for x in placed]} が、コイン {w['coins']} の「おもて」の数 {heads} ではない")
        if isinstance(effect, E.CoinsDiscardTailsEnergyThenDamage) and not ended:
            tails = len(w["coins"]) - heads
            discarded = [x for k, x in events if k == "discard_energy"]
            failed = [x for k, x in events if k == "discard_energy_failed"]
            damaged = [x for k, x in events if k in ("damage", "damage_prevented")]
            if len(w["coins"]) != effect.coins or (failed and (discarded or damaged)) or (not failed and len(discarded) != tails) \
                    or any(state.printed_def(x["energy"]).provides is not effect.energy_type or not state.printed_def(x["energy"]).is_basic_energy for x in discarded):
                found.append(f"{key} のコイン {w['coins']}・トラッシュした {len(discarded)} 枚・できなかった {len(failed)}・ダメージ {len(damaged)} が、「うら」の数ぶんの"
                             f"「{effect.energy_type.ja}」エネルギーカード（足りなければダメージなし）ではない")
        if isinstance(effect, E.LockOpponentAttackIfBasic):
            locked = [x for k, x in events if k == "persistent_effect_added"]
            target = w["opp_active"]
            basic = target is not None and form_def(target).is_basic_pokemon and target not in baby_evolved
            if locked and not basic:
                found.append(f"{key} の効果を与えた相手 {target} が、場の「たねポケモン」ではない")
        return found

    def v118_problems(e: dict) -> list[str]:
        """v0.118: 上限なしコイン・攻撃時の能力・回復の配分を、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コインから）。ログ ``e`` の組み立て直しの前に
        呼ぶ（ログから組み立てた場は ``e`` の前の場）。ワザごとの確かめは ``v118_close``（ワザの終わり・番の終わり）。

        - ［XXXXX］: ``group_attack_power`` は、ワザを使ったプレイヤーの場の、文面が［XXXXX］のポケモン（いちばん上のカードの特殊能力）で、ワザを使うポケモンの今の姿の名前が文面の
          名前のグループ・ワザの名前が文面のワザ。同じ番・同じプレイヤーで 1 回まで。そのあと、その特殊能力のコイン（持ち主の。「うら」まで）と ``group_attack_power_coins``
          （「おもて」の数・文面の数 × 「おもて」の数・使い手がワザを使うポケモンなら 2 段階、ほかなら 6 段階）。ダメージの記録の変更（modifiers）はその段階・量で 1 つ（0 なら ない）
        - ［トランスポート］: 宣言のすぐあとの 1 枚までのドロー（_follows_declaration）のあとに、使ったプレイヤーの ``hand_to_deck_top``（ログから組み立てた手札のカード）。
          ［じくうへんかん］: 「おもて」のあとの ``stadium_placed``（from_zone discard）は、使ったプレイヤーのトラッシュのスタジアムカード（場のスタジアムとの置きかえは本体の分岐）"""
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        st = v118
        prev = st["prev"]
        st["prev"] = e
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v118_close(w, ended=kind in ("game_end", "halted"))
            st["window"] = w = None
        transport = st["transport"]
        if transport is not None:
            st["transport"] = None
            if kind != "hand_to_deck_top" or e["player"] != transport["player"] or e.get("power") != transport["power"]:
                found.append(f"{transport['turn']} 番の［トランスポート］（{transport['power']}）で引いたあとに、手札の 1 枚を山札の上に置く処理（hand_to_deck_top）がない（{kind}）")
        if kind == "draw" and prev is not None and prev["kind"] == "pokemon_power":
            # 宣言のすぐあとのドロー（_follows_declaration）。そのすぐあとに山札の上に置く処理を待つ
            defs = [(card, index, power) for card, index, power in power_defs(prev["pokemon_id"]) if power.name_ja == prev["power"]]
            if defs and V118_TRANSPORT in (defs[0][2].text_ja or ""):
                st["transport"] = {"turn": turn, "player": prev["player"], "power": f"{defs[0][0].id}@power{defs[0][1]}"}
        if kind == "hand_to_deck_top":
            if transport is None:
                found.append(f"{turn} 番の hand_to_deck_top（カード {e.get('card')}）が、［トランスポート］で引いたすぐあとではない")
            if owner.get(e["card"]) != e["player"] or e["card"] not in hand[e["player"]]:
                found.append(f"{turn} 番に山札の上に置いたカード {e['card']} が、ログから組み立てたプレイヤー {e['player']} の手札にない")
        if kind == "stadium_placed" and e.get("from_zone") == "discard":
            if prev is None or prev["kind"] != "coin_flip" or prev.get("source") != "power" or prev.get("effect") != e.get("power") or prev["result"] != "heads" \
                    or prev["player"] != e["player"]:
                found.append(f"{turn} 番にトラッシュから出したスタジアム {e['card']} が、［じくうへんかん］の持ち主の「おもて」のすぐあとではない")
            else:
                defs = [power for _, _, power in power_defs(prev["pokemon_id"])]
                if not any(V118_TIME_SHIFT in (power.text_ja or "") for power in defs):
                    found.append(f"{turn} 番にトラッシュからスタジアム {e['card']} を出した特殊能力（ポケモン {prev['pokemon_id']}）の文面が［じくうへんかん］ではない")
            if e["card"] not in discard[e["player"]] or owner.get(e["card"]) != e["player"] or "stadium" not in state.printed_def(e["card"]).trainer_kinds:
                found.append(f"{turn} 番にトラッシュから出したスタジアム {e['card']} が、ログから組み立てたプレイヤー {e['player']} のトラッシュのスタジアムカードではない")
        if kind == "group_attack_power" and any(V119_COMMAND.match(power.text_ja or "") or V122_ANGER.fullmatch(power.text_ja or "")
                                                for _, _, power in power_defs(e["pokemon_id"]) if power.name_ja == e["power"]):
            if attack_window is not None:
                # v0.119: ［めいれい］・v0.122: ［ANGER］（v119_problems・v122_problems が確かめる。ダメージの段階の記録の確かめから除く）
                attack_window["group_power"] = e["power"]
                attack_window.setdefault("group_powers", set()).add(e["power"])
        elif kind == "group_attack_power":
            holder, attacker = e["pokemon_id"], e.get("attacker_pokemon_id")
            powers = [power for _, _, power in power_defs(holder) if power.name_ja == e["power"]]
            matched = V118_X_POWER.fullmatch(powers[0].text_ja or "") if powers else None
            attack_name = None
            if attack_window is not None:
                card_id, index = _attack_key(attack_window["effect"])
                definition = state.definitions.get(card_id)
                attack_name = definition.attacks[index].name_ja if definition is not None and 0 <= index < len(definition.attacks) else None
            if matched is None or w is None or attacker != w["pid"] or pokemon_owner.get(holder) != w["player"] or holder not in in_play \
                    or form_def(attacker).name_group != matched.group(1) or attack_name != matched.group(2) or (turn, w["player"]) in st["x_used"]:
                found.append(f"{turn} 番の［XXXXX］の宣言（ポケモン {holder}・ワザを使うポケモン {attacker}）が、ワザを使ったプレイヤーの場の文面の特殊能力で、今の姿の名前が"
                             f"「アンノーン」のポケモンの「めざめるパワー」の宣言といっしょの、その番の 1 回目ではない")
            st["x_used"].add((turn, e["player"]))
            if attack_window is not None:
                attack_window["group_power"] = e["power"]  # ダメージの段階の記録の確かめ（continuous_damage_problems）から除く
                attack_window.setdefault("group_powers", set()).add(e["power"])  # v0.122: 2 つ以上の力（［ANGER］と［XXXXX］）
            if w is not None:
                w["x"] = {"holder": holder, "card": top.get(holder), "name": e["power"], "per": int(matched.group(3)) if matched else None, "coins": [], "result": None,
                          "step": 2 if holder == attacker else 6}
        if w is None:
            if kind == "attack":
                st["window"] = {"key": attack_window["effect"], "player": e["player"], "pid": ids.get(e["pokemon"]), "coins": [], "events": [],
                                "opp_active": active_of.get(1 - e["player"]), "x": None,
                                "damage": {pid: damage.get(pid, 0) for pid in in_play}, "owners": {pid: pokemon_owner.get(pid) for pid in in_play},
                                "units": {pid: v105_units(pid) for pid in in_play}, "hand_at_draw": None, "deck_empty_at": None}
            return found
        if kind == "copy_attack":
            w.update(key=e["copied"], coins=[], events=[])
        elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
            w["coins"].append((e["player"], e["result"], e.get("until")))
        elif kind == "esp_redo" and e.get("effect") == w["key"]:
            first, last = len(e["original"]), len(e["redone"])
            del w["coins"][-(first + last):-last]
        elif kind == "coin_flip" and e.get("source") == "power" and w["x"] is not None and e.get("pokemon_id") == w["x"]["holder"]:
            w["x"]["coins"].append((e["player"], e["result"], e.get("until")))
        elif kind == "group_attack_power_coins":
            x = w["x"]
            if x is None or e["pokemon_id"] != x["holder"]:
                found.append(f"{turn} 番の［XXXXX］のコインの結果（ポケモン {e['pokemon_id']}）が、そのワザの宣言といっしょの［XXXXX］のものではない")
            else:
                coins = x["coins"]
                heads = sum(1 for _, side, _ in coins if side == "heads")
                owner_ = pokemon_owner.get(x["holder"])
                if not coins or [side for _, side, _ in coins] != ["heads"] * heads + ["tails"] or any(player != owner_ or until != "tails" for player, _, until in coins) \
                        or e["heads"] != heads or x["per"] is None or e["amount"] != heads * x["per"] or e["step"] != x["step"]:
                    found.append(f"{turn} 番の［XXXXX］のコイン {[side for _, side, _ in coins]}・「おもて」の数 {e['heads']}・量 {e['amount']}・段階 {e['step']} が、持ち主の"
                                 f"「うら」が出るまでのコイン・文面の数 × 「おもて」の数・段階 {x['step']}（使い手がワザを使うポケモンなら 2、ほかは 6）と合わない")
                x["result"] = (heads, e["amount"])
        else:
            if kind == "draw" and e["player"] == w["player"]:
                w["hand_at_draw"] = list(hand[e["player"]])
            w["events"].append((kind, e))
        return found

    def v145_poison_problems(e: dict, pending: list[dict]) -> list[str]:
        """v0.145（docs/poison-mist-play-po-v0.145.md 6 章）: PO の続行規約のある集合の対戦の ``poison_damage`` を、ログから組み立てたどく（量・かける数）・［ポイズンミスト］の記録
        （使う前からどく状態だったポケモン・中断・発生源が今の場にいるか）・鋼エネルギーの枚数（``energy_reduction``）から求め直して照らす（エンジンの記録・計算を読まない）。

        - 厳密側の読み方（すべての順番・使う前のどくに当てはめるか・中断した記録が続くか）で量が 1 つに決まれば、規約の記録はない
        - 決まらなければ、状態の集合の規約を、発生源 → 当てはまる相手 → 順番の順に加えて求め直し、決まった量がログの量（鋼エネルギーの前の量）と同じ。規約の記録は、加えた規約のうち
          除くと結果（止まる・量）が変わるものとちょうど同じで、このポケモンの poison_damage の直前に、その順で並ぶ。記録の量・ポケモンが同じ
        - 発生源が場にいるまま中断した記録（#power-lost）で量が変わるなら、ログにあってはならない（止まる）"""
        import itertools

        found: list[str] = []
        pid, turn = e["pokemon_id"], e["turn"]
        mult = v119["mult"].get(pid, 1)
        special = poisoned.get(pid, 10)
        metal = len(e.get("energy_reduction", ()))
        records = list(v119["mists"].values())

        def amounts(mist: int | None, fixed_order: bool) -> list[tuple[int, int]]:
            """当てはめてよい並びごとの (量, 鋼エネルギーの前)。最初は、性質 → ［ポイズンミスト］→ 鋼エネルギーの並び（記録に書く値）。"""
            steps = ([("special", special)] if special != 10 else []) + ([("multiply", mult)] if mult != 1 else []) + ([("mist", mist)] if mist is not None else [])
            out = []
            for order in itertools.permutations(steps + [("metal", metal)]):
                names = [n for n, _ in order]
                if any(n in names and names.index(n) > names.index("metal") for n in ("special", "mist")):
                    continue
                if fixed_order and (any(n in names and "mist" in names and names.index(n) > names.index("mist") for n in ("special", "multiply"))
                                    or ("multiply" in names and names.index("multiply") > names.index("metal"))):
                    continue
                value = before = 10
                for n, a in order:
                    if n == "metal":
                        before, value = value, (max(0, value - 10 * a) if value > 0 and a else value)
                    elif n == "multiply":
                        value = (value // 10) * a * 10 if value > 0 else value
                    else:
                        value = a
                out.append((value, before))
            return out

        def solve(fixed: frozenset) -> tuple:
            unsure = [m for m in records if m["interrupted"] and (m["pid"] in in_play or "source" not in fixed)]
            live = [m for m in records if not m["interrupted"]]
            earlier_options = (True,) if "targets" in fixed else (True, False)
            results = {}
            for earlier in earlier_options:
                for on in ((False, True) if unsure else (False,)):
                    used = [m for m in live + (unsure if on else []) if earlier or pid not in m["before"]]
                    found_amounts = amounts(used[0]["amount"] if used else None, "order" in fixed)
                    if len({v for v, _ in found_amounts}) > 1:
                        return ("halt", "UNRESOLVED_POISON_CHANGE_ORDER")
                    results[(earlier, on)] = (found_amounts[0], sorted(m["pid"] for m in used if not m["interrupted"]))
            if unsure and any(results[(x, False)][0][0] != results[(x, True)][0][0] for x in earlier_options):
                return ("halt", "UNRESOLVED_POISON_MIST_SOURCE")
            if "targets" not in fixed and results[(True, False)][0][0] != results[(False, False)][0][0]:
                return ("halt", "UNRESOLVED_POISON_MIST_EARLIER_POISON")
            return ("amount",) + results[(earlier_options[-1], False)]

        def key(outcome: tuple) -> tuple:
            return outcome[:2] if outcome[0] == "halt" else ("amount", outcome[1])

        questions = (("source", "PC-POISON-MIST-SOURCE-LEFT"), ("targets", "PC-POISON-MIST-TARGETS"), ("order", "PC-POISON-AMOUNT-ORDER"))
        fixed: frozenset = frozenset()
        outcome = solve(fixed)
        expected: list[str] = []
        if outcome[0] == "halt":
            for question, convention in questions:
                if convention not in po_members or (question == "source" and not any(m["interrupted"] and m["pid"] not in in_play for m in records)):
                    continue
                fixed = fixed | {question}
                outcome = solve(fixed)
                if outcome[0] == "amount":
                    break
            if outcome[0] == "amount":
                expected = [c for q, c in questions if q in fixed and key(solve(fixed - {q})) != key(outcome)]
        if outcome[0] == "halt":
            found.append(f"{turn} 番のポケモン {pid} のどくのダメージは、状態の集合の規約でも量が決まらない（{outcome[1]}）のに止まっていない")
            return found
        (value, before), mists = outcome[1], outcome[2]
        if (e["amount"], e.get("amount_before", e["amount"])) != (value, before if metal else value):
            found.append(f"{turn} 番のポケモン {pid} のどくのダメージ {e['amount']}（鋼エネルギーの前 {e.get('amount_before')}）が、ログから組み立てた規約の量 {value}（前 {before}）と違う")
        if e.get("multiplier", 1) != mult or sorted(e.get("poison_mists", ())) != mists:
            found.append(f"{turn} 番のポケモン {pid} のどくのダメージの multiplier {e.get('multiplier')}・poison_mists {e.get('poison_mists')} が、ログから組み立てた {mult}・{mists} と合わない")
        if [x.get("convention") for x in pending] != expected:
            found.append(f"{turn} 番のポケモン {pid} のどくの規約の記録 {[x.get('convention') for x in pending]} が、ログから組み立てた量を決めた規約 {expected} と違う")
        for x in pending:
            if x.get("pokemon_id") != pid or x.get("amount") != e["amount"]:
                found.append(f"{turn} 番のどくの規約の記録 {x.get('convention')} のポケモン・量 {x.get('pokemon_id')}・{x.get('amount')} が、直後のどくのダメージと違う")
            if x.get("convention") == "PC-POISON-MIST-SOURCE-LEFT" and sorted(x.get("ended_mists", ())) != sorted(
                    m["pid"] for m in records if m["interrupted"] and m["pid"] not in in_play):
                found.append(f"{turn} 番の発生源の規約の記録の ended_mists {x.get('ended_mists')} が、場にいない発生源の記録と違う")
        return found

    def v119_poison_expected(pid: int) -> int:
        """v0.119: ログから組み立てた、ポケモン ``pid`` がポケモンチェックの「どく」で受けるダメージ（鋼エネルギーの前）。どくの量（通常 10・特殊などくの量）× ダメージカウンターの数にかける数
        （「どくどくエキス」の文面の数）。はたらいている［ポイズンミスト］（中断していない・使う前からどく状態だった記録に入っていない）があれば、その文面の数。順番・使う前のどく・中断で
        量が変わる場合はエンジンが止める（PO1〜PO3）ので、ここに来るのは決まる場合だけ（決まらない組は v119_problems が報告する）。"""
        base = poisoned.get(pid, 10)
        mult = v119["mult"].get(pid, 1)
        amount = (base // 10) * mult * 10
        live = [m for m in v119["mists"].values() if not m["interrupted"] and pid not in m["before"]]
        return live[0]["amount"] if live else amount

    def v119_power_text(pid: int | None, pattern) -> object | None:
        """v0.119: ログから組み立てた今の場の、ポケモン ``pid`` が今持つ特殊能力のうち、文面が ``pattern``（正規表現・部分の文字列）に当たるものの (PowerKey の文字列, 一致)。"""
        if pid is None or pid not in in_play:
            return None
        for definition, index, power in power_defs(pid):
            text = power.text_ja or ""
            matched = pattern.search(text) if hasattr(pattern, "search") else (pattern if pattern in text else None)
            if matched:
                return f"{definition.id}@power{index}", matched
        return None

    def v119_working(pid: int, pattern) -> bool:
        """v0.119: ポケモン ``pid`` の文面が ``pattern`` の特殊能力が、ログから組み立てた今の場ではたらいているか（ねむり・マヒ・こんらん・かがくへんかガス。場所は文面ごとに呼ぶ側）。"""
        found = v119_power_text(pid, pattern)
        if found is None or pid in exclusive:
            return False
        definition = state.in_play_def(top[pid])
        power = next((pw for i, pw in enumerate(definition.powers) if f"{definition.id}@power{i}" == found[0]), None)
        return power is None or not [g for _, g in working_gases() if g.suppresses(power)]

    def v119_protectors() -> list[int]:
        """v0.119: ログから組み立てた今の場で、［アレルギーほうし］がはたらいているポケモンの番号（場のどこでも）。"""
        return sorted(pid for pid in in_play if v119_working(pid, V119_ALLERGY))

    def v120_below(uid: int | None) -> tuple[int, ...]:
        """v0.120: ログから組み立てた場の、いちばん上のカード ``uid`` の下に重なっているカード（下から順）。場に出なおしたカードの古い記録（番号が違う）は使わない。"""
        found = v120["below"].get(uid)
        return found[1] if found is not None and found[0] == ids.get(uid) else ()

    def v120_attack_keys(pid: int | None) -> set[str]:
        """v0.120: ログから組み立てた場のポケモン ``pid`` の今の姿のカード（「ばける」・［へんしん］を含む。``form_def``）の印刷のワザ（"カード id#位置"）。"""
        if pid is None or pid not in in_play:
            return set()
        definition = form_def(pid)
        return {f"{definition.id}#{index}" for index in range(len(definition.attacks))}

    def v120_payable(pid: int | None, costs) -> bool | None:
        """v0.120: ログから組み立てた場のポケモン ``pid`` についているエネルギーカードで、必要なエネルギーの並び ``costs`` を合わせて払えるか。基本エネルギーカードと無色2個エネルギー
        だけで決める（ほかの特殊エネルギーがついていれば None。確かめない）。"""
        provided: list = []
        for uid in energy.get(pid, []):
            definition = state.card_def(uid)
            if definition.category != "energy":
                continue
            if definition.provides is not None:
                provided.append(definition.provides)
            elif definition.name_ja == V120_DOUBLE_COLORLESS:
                provided += [EnergyType.COLORLESS, EnergyType.COLORLESS]
            else:
                return None
        need = Counter(energy_type for cost in costs for energy_type in cost)
        if copied_card(pid) is not None:
            return len(provided) >= sum(need.values())  # ［へんしん］・［すごいへんしん］（v0.124）: エネルギーカードは、どの色のエネルギーとしても使える
        have = Counter(provided)
        for energy_type, count in need.items():
            if energy_type is EnergyType.COLORLESS:
                continue
            if have[energy_type] < count:
                return False
            have[energy_type] -= count
        return sum(have.values()) >= need[EnergyType.COLORLESS]

    def v120_bench_count(player: int) -> int:
        return sum(1 for q in in_play if pokemon_owner.get(q) == player) - (1 if active_of.get(player) in in_play else 0)

    def v120_close(w: dict, *, ended: bool) -> list[str]:
        """v0.120: 1 回のワザ（``w``）の終わりに、コインで決まる選ぶワザ・たつまき・しんかのほうしの全体を確かめる。"""
        found: list[str] = []
        text = v111_printed_text(w["declared"]) or ""
        if text.startswith(V120_COPY_COIN) and any(part in text for part in (V120_COPY_DEFENDER, *V120_COPY_FIELD)):
            coins = w["coins"].get(w["declared"], [])
            if w["copy"] is not None and coins != ["heads"]:
                found.append(f"{w['turn']} 番のワザ {w['declared']} が、コインの「おもて」1 回（{coins}）のあとでないのにワザを選んで使った")
        twister = V120_TWISTER.fullmatch(v111_printed_text(w["key"]) or "")
        if twister is not None and not w["confused_failed"]:
            coins = w["coins"].get(w["key"], [])
            heads = coins.count("heads")
            discarded = sum(1 for kind, e in w["events"] if kind == "discard_attached_energy" and e.get("effect") == w["key"])
            hit = any(kind == "damage" and e.get("player") == 1 - w["player"] for kind, e in w["events"])
            failed = any(kind == "attack_failed" for kind, _ in w["events"])
            if coins and len(coins) != int(twister.group(1)):
                found.append(f"{w['turn']} 番のたつまき（{w['key']}）のコイン {coins} が、文面の {twister.group(1)} 枚ではない")
            if coins and not heads and (hit or not failed or discarded):
                found.append(f"{w['turn']} 番のたつまき（{w['key']}）がすべて「うら」なのに、失敗していない・ダメージ・トラッシュがある")
            skipped = any(kind in ("knock_out", "effect_prevented", "damage_prevented", "energy_discard_voided", "attack_evaded") for kind, _ in w["events"])
            wanted = _stated_short_processed(w["events"], w["key"], w["player"], heads)  # v0.316: ついているカードが足りず、続行規約であるだけをトラッシュした
            wanted = heads if wanted is None else wanted
            if heads and discarded not in (wanted, 0) or (heads and not discarded and not skipped and w["opp_energy"] >= heads):
                found.append(f"{w['turn']} 番のたつまき（{w['key']}）でトラッシュした相手のエネルギーカード {discarded} 枚が、「おもて」の数 {heads} ではない")
        spore = V120_SPORE.fullmatch(v111_printed_text(w["key"]) or "")
        if spore is not None and not w["confused_failed"]:
            names = set(re.findall(r"「([^」]+)」", spore.group(1)))
            targets = next((tuple(e.get("targets", ())) for kind, e in w["events"] if kind == "evolve_targets" and e.get("effect") == w["key"]), None)
            order = [kind for kind, e in w["events"] if e.get("effect") == w["key"] and kind in ("evolve", "evolve_from_deck_none", "shuffle")]
            evolved = [e for kind, e in w["events"] if kind == "evolve" and e.get("effect") == w["key"]]
            shuffles = order.count("shuffle")
            if targets is not None and (len(set(targets)) != len(targets) or any(pid not in w["spore_candidates"] for pid in targets)):
                found.append(f"{w['turn']} 番のしんかのほうしの選んだポケモン {targets} が、自分の場の「{'」「'.join(sorted(names))}」（{sorted(w['spore_candidates'])}）から重ならずに選んだものではない")
            if len({e["pokemon_id"] for e in evolved}) != len(evolved) or any(e["pokemon_id"] not in (targets or ()) or e.get("source_zone") != "deck" for e in evolved):
                found.append(f"{w['turn']} 番のしんかのほうしの進化 {[e['pokemon_id'] for e in evolved]} が、選んだポケモン {targets} それぞれに山札から 1 回ずつではない")
            # v0.308（docs/audit-spore-zero-v0.308.md）: 選べるポケモンがいるのに 0 匹を選び、続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合。「進化させずに、山札を
            # 切る」）で続けたなら、山札を切る 1 回がある。記録はそのプレイヤーのもので、選べた数が場の候補の数（1 以上）、山札を切るログより前
            zero = [i for i, (kind, e) in enumerate(w["events"]) if kind == "convention_applied" and e.get("convention") in TR11_RULES
                    and e.get("player") == w["player"] and e.get("available") == len(w["spore_candidates"]) >= 1]
            zero_ok = (not targets and not evolved and shuffles == 1 and len(zero) == 1
                       and zero[0] < next(i for i, (kind, e) in enumerate(w["events"]) if kind == "shuffle" and e.get("effect") == w["key"]))
            if shuffles > 1 or (evolved and shuffles != 1) or (not targets and shuffles and not zero_ok) or ("shuffle" in order and "evolve" in order[order.index("shuffle"):]):
                found.append(f"{w['turn']} 番のしんかのほうしの山札を切ったログ {order} が、山札を見たあと・すべての進化のあとの 1 回ではない")
        return found

    # v0.121: 今処理している v0.121 のワザ（印刷の文面で決める）のログの窓と、ロックオンの効果（場の番号 → (はたらく番, 受けた相手の場の番号)）
    v121: dict = {"window": None, "lock_on": {}}
    v121_asleep: set[int] = set()  # v0.121: ログから組み立てた、ねむり状態の場のポケモンの番号（おおいびきの宣言のとき）

    def v121_text_kind(card_id: str, index: int) -> str | None:
        """v0.121: 印刷のワザの文面から、確かめる v0.121 のワザの種類を決める（エンジンの登録を読まない）。"""
        attacks = state.definitions[card_id].attacks if card_id in state.definitions else ()
        text = attacks[index].text_ja if index is not None and index < len(attacks) else None
        return {E.ELECTRIC_BOLT_TEXT.format(coins=2): "bolt", E.SNORE_PRINTED_TEXT: "snore", E.BATTLE_FRENZY_TEXT.format(amount=20): "frenzy",
                E.EERIE_HOWL_TEXT: "howl", E.PROVOKE_TEXT: "provoke", E.LOCK_ON_TEXT.format(target="でんじほう"): "lock_on"}.get(text)

    def v121_close(w: dict) -> list[str]:
        """v0.121: v0.121 のワザの窓のログを、印刷の文面とログから組み立てた場で確かめる。"""
        found: list[str] = []
        where = f"{w['turn']} 番のワザ {w['key']}"
        events = w["events"]
        kinds = [x["kind"] for x in events]
        interrupted = any(x["kind"] == "confusion_damage" or (x["kind"] == "attack_failed" and x.get("reason") in ("baby_rule", "attack_check")) for x in events)
        if w["what"] == "bolt" and not interrupted:
            coins = [x["result"] for x in events if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == w["key"]]
            waived = "attack_failure_waived" in kinds
            failed = any(x["kind"] == "attack_failed" and x.get("reason") == "coin" for x in events)
            lock = w["lock"]  # 宣言のときの、このポケモンの今の番にはたらくロックオンの効果の受けた相手（ワザの中で受けた相手がきぜつして消えても、宣言のときにはたらいていた）
            locked = lock is not None and lock == w["defender"]
            if "tails" in coins and not (failed or (waived and locked)):
                found.append(f"{where}: コインに「うら」があるのに、失敗していない（はたらくロックオンもない）")
            if waived and ("tails" not in coins or not locked or failed):
                found.append(f"{where}: ロックオンで失敗しなかった記録が、「うら」・はたらくロックオン（受けた相手がバトル場のまま）と合わない")
            if failed and any(x["kind"] in ("damage", "special_condition") for x in events):
                found.append(f"{where}: 失敗したのにダメージ・マヒがある")
            if len(coins) not in (0, 2) or (coins and "tails" not in coins and failed):
                found.append(f"{where}: コイン {coins} が、2 枚・すべて「おもて」なら失敗しないでない")
        if w["what"] == "snore" and not interrupted:
            failed = any(x["kind"] == "attack_failed" and x.get("reason") == "not_asleep" for x in events)
            if failed == w["asleep"] or (failed and any(x["kind"] == "damage" for x in events)):
                found.append(f"{where}: おおいびきの失敗（{failed}）が、宣言のときのねむり状態（{w['asleep']}）と合わない（ねむり状態でないときだけ失敗し、ダメージはない）")
        if w["what"] == "frenzy" and not interrupted:
            results = [x for x in events if x["kind"] == "pokemon_coin_results"]
            if len(results) != 1:
                found.append(f"{where}: だいらんとうのコインの結果が 1 回ではない（{len(results)}）")
            else:
                r = results[0]
                targets, owners = tuple(r["targets"]), tuple(r["owners"])
                expected = set(w["in_play"])
                if set(targets) != expected or len(targets) != len(expected) or targets[:1] != (w["defender"],) \
                        or any(pokemon_owner.get(pid) != o for pid, o in zip(targets, owners)) or len(r["results"]) != len(targets):
                    found.append(f"{where}: だいらんとうのコインの対象 {targets} が、おたがいの場のポケモン全員（相手のバトル場から）{sorted(expected)} に 1 枚ずつではない")
                heads = {pid for pid, face in zip(targets, r["results"]) if face == "heads"}
                hit = {x["pokemon_id"] if "pokemon_id" in x else ids.get(x.get("pokemon")) for x in events if x["kind"] == "damage" and x.get("effect") == w["key"]}
                if not hit <= heads:
                    found.append(f"{where}: だいらんとうでダメージを受けたポケモン {sorted(hit)} が、「おもて」のポケモン {sorted(heads)} ではない")
        if w["what"] == "howl" and not interrupted:
            looked = "look_at_hand" in kinds
            if any(x["kind"] == "attack_failed" and x.get("reason") == "opponent_bench_full" for x in events) and looked:
                found.append(f"{where}: ベンチに空きがなくて失敗したのに、相手の手札を見ている")
            placed = [x for x in events if x["kind"] == "attack_bench_from_hand"]
            if len(placed) > 1:
                found.append(f"{where}: ぶきみなとおぼえで出したカードが 2 枚以上")
            for x in events:
                if x["kind"] == "forced_switch" and (not placed or x.get("new_active_pokemon_id") != placed[0]["pokemon_id"]):
                    found.append(f"{where}: ぶきみなとおぼえで入れ替えたポケモン {x.get('new_active_pokemon_id')} が、出したポケモンではない")
        if w["what"] == "provoke" and not interrupted:
            looks = [x for x in events if x["kind"] == "look_at_hand"]
            if [x["player"] for x in looks] != [w["player"], 1 - w["player"]]:
                found.append(f"{where}: ちょうはつで手札を見たプレイヤー {[x['player'] for x in looks]} が、ワザを使ったプレイヤー → 相手ではない")
            for x in events:
                if x["kind"] == "attack_bench_from_hand" and x["chooser"] != 1 - x["player"]:
                    found.append(f"{where}: ちょうはつで出したカード {x['card']} を選んだのが、持ち主の相手ではない")
        return found

    def v122_close(w: dict) -> list[str]:
        """v0.122: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。こんらん・ベイビィのルールなどでワザが起きなかった窓は確かめない。"""
        found: list[str] = []
        events = w["events"]
        kinds = [x["kind"] for x in events]
        if "confusion_damage" in kinds or ("attack_failed" in kinds and w["key"] != "GD3-003#1"):
            return found
        key = w["key"]
        opp_damage = [x for x in events if x["kind"] == "damage" and x.get("target", "opponent_active") == "opponent_active" and not x.get("retaliation")]
        anger = w["anger"]
        if anger is not None and anger.get("amount") is not None and opp_damage:
            mods = [tuple(m) for m in opp_damage[0].get("modifiers", ()) if m[1] == anger["card"]]
            # p.321: 2 段階のあとで 0 以下なら計算はそこで終わる（stopped_after_step_2。6 段階の追加は記録されない）
            skipped = anger["step"] == 6 and opp_damage[0].get("stopped_after_step_2")
            if mods != ([(anger["step"], anger["card"], anger["amount"])] if anger["amount"] and not skipped else []):
                found.append(f"{key} の［ANGER］の記録 {mods} が、段階 {anger['step']}・量 {anger['amount']}（力を持つアンノーンのダメージカウンターの数 × 10）と合わない")
        if anger is not None and anger.get("amount") is None and opp_damage:
            found.append(f"{key} といっしょに使った［ANGER］の、数えたダメージカウンター（group_attack_power_counters）がない")
        if key == "GD3-003#1":
            discarded = [x for x in events if x["kind"] == "discard_energy" and x.get("effect") == key]
            failed = [x for x in events if x["kind"] == "discard_energy_failed" and x.get("effect") == key]
            if w["energy"]:
                if sorted(x["energy"] for x in discarded) != sorted(w["energy"]) or failed:
                    found.append(f"{key} でトラッシュしたカード {[x['energy'] for x in discarded]} が、宣言のときについていたエネルギーカードすべて {w['energy']} ではない")
            elif not failed or failed[0].get("outcome") != "zero" or (opp_damage and dict(opp_damage[0]["steps"]).get("1 基本となる計算") != 0):
                found.append(f"{key} で、ついているエネルギーカードがないのに、ダメージが 0 にならない（{failed}）")
            if discarded and opp_damage and events.index(discarded[-1]) > events.index(opp_damage[0]):
                found.append(f"{key} のトラッシュが、ダメージのあとにある（ワザの効果。ダメージの前）")
        if key == "ES2-029#1":
            own = [x for x in events if x["kind"] == "damage" and x.get("target") == "self"]
            if own and not own[0].get("ignore_weakness_resistance"):
                found.append(f"{key} の自分へのダメージが、「弱点・抵抗力」に関係なくなっていない")
        if key == "PRN-040#0":
            coins = [x["result"] for x in events if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == key]
            redo = [x for x in events if x["kind"] == "esp_redo" and x.get("effect") == key]
            if redo:
                coins = list(redo[-1]["redone"])
            statuses = sorted(x["condition"] for x in events if x["kind"] == "special_condition" and x.get("effect") == key)
            prevented = any(x["kind"] in ("effect_prevented", "attack_evaded", "effect_skipped", "status_prevented") for x in events)
            if len(coins) == 2 and not prevented and statuses:
                heads = coins.count("heads")
                expected = sorted([E.POISON, {0: E.PARALYSIS, 1: E.SLEEP, 2: E.CONFUSION}[heads]])
                if statuses != expected:
                    found.append(f"{key} のコイン {coins} の特殊状態 {statuses} が、どくと「おもて」の数 {heads} の状態 {expected} ではない")
            elif len(coins) not in (0, 2):
                found.append(f"{key} のコインの枚数 {len(coins)} が 2 枚ではない")
        if key == "PRN-045#1":
            added = sorted(x.get("persistent_effect") for x in events if x["kind"] == "persistent_effect_added" and x.get("effect") == key)
            skipped = [x for x in events if x["kind"] == "persistent_effect_skipped" and x.get("effect") == key]
            if not skipped and added != ["cannot_attack_next_own_turn", "cannot_retreat_next_own_turn"]:
                found.append(f"{key} の自分への効果 {added} が、次の自分の番のワザとにげるの禁止の 2 つではない")
        if key == "PRN-039#0":
            allocated = [x for x in events if x["kind"] == "damage_allocated" and x.get("effect") == key]
            for x in allocated:
                if x.get("chooser") != 1 - w["player"] or x.get("units") != 3 or x.get("per") != 10 or set(x.get("targets", ())) != set(w["opp_in_play"]):
                    found.append(f"{key} の配分（選ぶ人 {x.get('chooser')}・単位 {x.get('units')}・配る先 {x.get('targets')}）が、相手プレイヤーが相手の場のポケモン {w['opp_in_play']} に"
                                 " 3 回選ぶ配分ではない")
        dream = [r for r in v122["dream"] if r["turn"] == w["turn"]]
        if dream:
            attacker_top = top.get(w["pid"])
            printed = state.printed_def(attacker_top) if attacker_top in state.cards else None
            below = v120_below(attacker_top) if attacker_top is not None else ()
            qualifies = (printed is not None and printed.category == "pokemon" and printed.evolves_from == "なにかの化石" and len(below) == 1
                         and state.printed_def(below[0]).name_ja == "なにかの化石")
            for x in [x for x in events if x["kind"] == "damage"]:
                bonus = [tuple(m) for m in x.get("modifiers", ()) if m[1] in {r["card"] for r in dream} and m[2] == 10]
                expected = len(dream) if qualifies and x.get("target", "opponent_active") == "opponent_active" and not x.get("retaliation") else 0
                if len(bonus) != expected and not x.get("stopped_after_step_2"):
                    found.append(f"{key} のダメージ（{x.get('target', 'opponent_active')}）の［げんしのゆめ］の追加 {bonus} が、はたらく効果 {len(dream)}・化石から直接進化したか"
                                 f"（{qualifies}）・相手の対戦ポケモンへのダメージかと合わない")
        return found

    def v122_problems(e: dict) -> list[str]:
        """v0.122: v0.122 のワザ・特殊能力を、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コインから）。ログ ``e`` の組み立て直しの前に呼ぶ。

        - ［ANGER］: group_attack_power は、ワザを使ったプレイヤーの場の文面の力で、ワザを使うポケモンの今の姿の名前のグループがアンノーン・ワザが「めざめるパワー」。1 つのワザで 1 匹まで。
          数えたカウンター（group_attack_power_counters）はログから組み立てた力を持つ個体のダメージカウンターの数、量はその 10 倍、段階は使い手自身なら 2・ほかは 6。ダメージの記録の変更も同じ
        - ［つるでひっぱる］: on_retreat の pokemon_power は、成功した「にげる」（retreat）でベンチにもどったポケモン自身の、その番の 1 回目で、相手に控えがいるとき。そのあとの入れ替え（switch）は
          相手の場。控えがいなければ vine_pull_skipped
        - みだれうち: 配分を選ぶのはワザを使ったプレイヤーの相手。3 単位・1 単位 10・配る先は相手の場のポケモン
        - ［げんしのゆめ］: 「おもて」のあとの効果（fossil_attack_bonus）。その番のワザの相手の対戦ポケモンへのダメージにだけ、化石に直接重ねたポケモンなら効果の数だけ +10
        - ［かせきか］: 選ぶのは自分の場の、化石に直接重ねたポケモン（fossilize_target）。そのあとのコインが「おもて」なら、その重なりの進化カードすべてを手札にもどす退化
        - ［WANT］・［かせきのみちびき］: 「おもて」のすぐあとに、使ったプレイヤーのトラッシュのトレーナーカード（WANT）・「なにかの化石」（みちびき）を手札に加える
        - ［UNDO］: もどすのは使ったプレイヤーのバトル場のポケモン
        - 10まんボルト: 宣言のときについていたエネルギーカードすべてをダメージの前にトラッシュ（0 枚なら基本となるダメージ 0）。きりもみアタック: 自分へのダメージは弱点・抵抗力なし。
          いやなかふん: 2 枚のコインの「おもて」の数でどくと、ねむり（1）・こんらん（2）・マヒ（0）。ドリルダイブ: 自分にワザとにげるの禁止"""
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        st = v122
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v122_close(w)
            st["window"] = w = None
        if kind == "attack":
            pokemon_card = e.get("card", e.get("pokemon"))
            pid = ids.get(e["pokemon"])
            player = pokemon_owner.get(pid)
            card_id = state.cards[pokemon_card].card_id if pokemon_card in state.cards else None
            if player is not None and card_id is not None:
                opponent_ids = [q for q in in_play if pokemon_owner.get(q) == 1 - player]
                st["window"] = {"key": f"{card_id}#{e['attack_index']}", "turn": turn, "pid": pid, "player": player, "energy": list(energy.get(pid, ())),
                                "opp_in_play": tuple(sorted(opponent_ids)), "anger": None, "events": []}
        elif w is not None:
            if kind == "copy_attack":
                w["key"] = e["copied"]
            w["events"].append(e)
        if kind == "group_attack_power":
            holder = e["pokemon_id"]
            texts = [power.text_ja or "" for _, _, power in power_defs(holder) if power.name_ja == e["power"]]
            if texts and V122_ANGER.fullmatch(texts[0]):
                attacker = e.get("attacker_pokemon_id")
                attack_name = None
                if w is not None:
                    card_id, index = _attack_key(w["key"])
                    definition = state.definitions.get(card_id)
                    attack_name = definition.attacks[index].name_ja if definition is not None and 0 <= index < len(definition.attacks) else None
                if w is None or attacker != w["pid"] or pokemon_owner.get(holder) != w["player"] or holder not in in_play or form_def(attacker).name_group != "アンノーン" \
                        or attack_name != "めざめるパワー" or w["anger"] is not None:
                    found.append(f"{turn} 番の［ANGER］の宣言（ポケモン {holder}・ワザを使うポケモン {attacker}）が、自分の場のアンノーンの「めざめるパワー」といっしょの、そのワザの 1 つ目ではない")
                if w is not None:
                    w["anger"] = {"holder": holder, "card": e.get("pokemon", top.get(holder)), "step": 2 if holder == attacker else 6, "amount": None}
        if kind == "group_attack_power_counters":
            anger = w["anger"] if w is not None else None
            per = state.rules.damage_per_counter
            if anger is None or e["pokemon_id"] != anger["holder"] or e["counters"] != damage[anger["holder"]] // per or e["amount"] != e["counters"] * 10 \
                    or e["step"] != anger["step"]:
                found.append(f"{turn} 番の［ANGER］のカウンター {e.get('counters')}・量 {e.get('amount')}・段階 {e.get('step')} が、ログから組み立てた力を持つアンノーンのダメージカウンターの数・"
                             "その 10 倍・段階（使い手自身なら 2）と合わない")
            elif anger is not None:
                anger["amount"] = e["amount"]
        if kind == "retreat":
            st["retreat"] = {"turn": turn, "player": e["player"], "card": e["old_active"], "pid": ids.get(e["old_active"])}
        elif kind in ("turn_end", "attack", "play_trainer", "use_pokemon_power", "evolve", "attach_energy"):
            st["retreat"] = None
        if kind == "pokemon_power" and not e.get("on_retreat"):
            texts = [power.text_ja or "" for _, _, power in power_defs(e["pokemon_id"]) if power.name_ja == e["power"]]
            letters_match = V122_BENCH_LETTERS.match(texts[0]) if texts else None
            if letters_match is not None:
                # ［UNDO］・［WANT］: 使ったポケモンが自分のベンチにいて、ほかのベンチのポケモンに文面の文字のアンノーンがそろっている
                player, pid = e["player"], e["pokemon_id"]
                bench = [q for q in in_play if pokemon_owner.get(q) == player and q != active_of.get(player)]
                letters = re.findall(r"[「｢](.)[」｣]", letters_match.group(1))
                missing = [letter for letter in letters if not any(q != pid and form_def(q).name_group == "アンノーン" and form_def(q).name_letter == letter for q in bench)]
                if pid not in bench or missing:
                    found.append(f"{turn} 番の特殊能力 {e['power']}（ポケモン {pid}）が、このポケモンが自分のベンチにいて、ベンチにアンノーン {letters} がそろっているときの使用ではない"
                                 f"（足りない文字 {missing}）")
        if kind == "pokemon_power" and e.get("on_retreat"):
            retreat = st["retreat"]
            pid = e["pokemon_id"]
            opponent = 1 - e["player"]
            opp_bench = [q for q in in_play if pokemon_owner.get(q) == opponent and q != active_of.get(opponent)]
            holder_card = state.cards[top[pid]].card_id if top.get(pid) in state.cards else None
            if retreat is None or retreat["pid"] != pid or retreat["player"] != e["player"] or (turn, pid) in st["vine_used"] or not opp_bench or holder_card != "PRN-039":
                found.append(f"{turn} 番の［つるでひっぱる］（ポケモン {pid}）が、成功した「にげる」でベンチにもどったこのポケモンの、その番の 1 回目・相手に控えがいるときではない")
            st["vine_used"].add((turn, pid))
            st["vine_due"] = {"turn": turn, "player": e["player"]}
        if kind == "vine_pull_skipped":
            opponent = 1 - e["player"]
            if [q for q in in_play if pokemon_owner.get(q) == opponent and q != active_of.get(opponent)]:
                found.append(f"{turn} 番の［つるでひっぱる］が、相手に控えがいるのにはたらかなかった")
        if kind == "switch" and str(e.get("power", "")).startswith("PRN-039@"):
            due = st["vine_due"]
            if due is None or e["player"] != 1 - due["player"]:
                found.append(f"{turn} 番の［つるでひっぱる］の入れ替え（プレイヤー {e['player']} の場）が、はたらいた力のあとの相手の場の入れ替えではない")
            st["vine_due"] = None
        if kind == "trainer_effect_added" and e.get("effect_kind") == "fossil_attack_bonus":
            prev = st["prev"]
            if prev is None or prev["kind"] != "coin_flip" or prev.get("source") != "power" or prev["result"] != "heads" or prev.get("card") != e.get("trainer_card") \
                    or e["expires_turn"] != turn or e["player"] != turn_player:
                found.append(f"{turn} 番の［げんしのゆめ］の効果が、使ったプレイヤーの特殊能力のコインの「おもて」のすぐあとの、その番だけの効果ではない")
            st["dream"].append({"turn": turn, "card": e.get("trainer_card")})
        if kind == "fossilize_target":
            target = e["target_pokemon_id"]
            target_top = top.get(target)
            printed = state.printed_def(target_top) if target_top in state.cards else None
            below = v120_below(target_top) if target_top is not None else ()
            if pokemon_owner.get(target) != e["player"] or printed is None or printed.evolves_from != "なにかの化石" or len(below) != 1 \
                    or state.printed_def(below[0]).name_ja != "なにかの化石":
                found.append(f"{turn} 番の［かせきか］で選んだポケモン {target} が、使ったプレイヤーの場の、なにかの化石に直接重ねたポケモンではない")
            st["fossilize"] = {"turn": turn, "target": target, "card": target_top, "below": below}
        if kind == "devolve" and str(e.get("power", "")).startswith("ES2-028@"):
            due = st["fossilize"]
            prev = st["prev"]
            if due is None or e["pokemon_id"] != due["target"] or e.get("destination") != "hand" or tuple(e.get("removed", ())) != (due["card"],) \
                    or prev is None or prev["kind"] != "coin_flip" or prev["result"] != "heads":
                found.append(f"{turn} 番の［かせきか］の退化（ポケモン {e['pokemon_id']}・はがしたカード {e.get('removed')}）が、選んだポケモンの進化カードすべてを「おもて」で手札にもどす退化ではない")
            st["fossilize"] = None
        if kind == "power_recover_from_discard":
            prev = st["prev"]
            card = e["card"]
            power = str(e.get("power", ""))
            definition = state.printed_def(card) if card in state.cards else None
            ok_card = definition is not None and (definition.category == "trainer" if power.startswith("neo4-064@") else definition.name_ja == "なにかの化石")
            if prev is None or prev["kind"] != "coin_flip" or prev.get("source") != "power" or prev["result"] != "heads" or prev.get("pokemon_id") != e["pokemon_id"] \
                    or not ok_card or card not in discard[e["player"]] or e.get("revealed") != power.startswith("neo4-064@"):
                found.append(f"{turn} 番に特殊能力 {power} でトラッシュから手札に加えたカード {card} が、「おもて」のすぐあとの、使ったプレイヤーのトラッシュの文面のカードではない")
        if kind == "return_in_play_to_hand" and str(e.get("power", "")).startswith("neo2-028@") and e["pokemon_id"] != active_of.get(e["player"]):
            found.append(f"{turn} 番の［UNDO］で手札にもどしたポケモン {e['pokemon_id']} が、使ったプレイヤーのバトル場のポケモンではない")
        st["prev"] = e
        return found

    def v123_close(w: dict) -> list[str]:
        """v0.123: いかりのほのお（印刷の文面が ``V123_RAGE_FLAMES`` のワザ。相手のワザとして使ったときも、使ったポケモンで数える）の 1 回の確かめ（ワザの終わり・番の終わりで）。
        こんらんなどでワザが起きなかった窓は確かめない。

        - トラッシュは、文面の色の基本エネルギーカードを文面の枚数ちょうど。どれも宣言のときに、ワザを使ったポケモンについていたカード（重ならない）。ダメージの前
        - 相手の対戦ポケモンへのダメージの基本となる計算（p.321 の 1 段階）は、ダメージの目安の数字 + 宣言のときのワザを使ったポケモンのダメージカウンターの数 × 文面の数"""
        found: list[str] = []
        card_id, index = _attack_key(w["key"])
        definition = state.definitions.get(card_id)
        attack = definition.attacks[index] if definition is not None and 0 <= index < len(definition.attacks) else None
        match = V123_RAGE_FLAMES.fullmatch(attack.text_ja or "") if attack is not None else None
        events = w["events"]
        kinds = [x["kind"] for x in events]
        if match is None or "confusion_damage" in kinds or "attack_failed" in kinds:
            return found
        color, count, per = match.group(1), int(match.group(2)), int(match.group(3))
        discards = [x for x in events if x["kind"] == "discard_energy" and x.get("effect") == w["key"]]
        cards = [x["energy"] for x in discards]
        printed = [state.printed_def(c) for c in cards if c in state.cards]
        if (len(cards) != count or len(set(cards)) != len(cards) or not set(cards) <= set(w["energy"]) or len(printed) != len(cards)
                or not all(d.category == "energy" and d.is_basic_energy and d.provides is not None and d.provides.ja == color for d in printed)
                or any(x.get("pokemon_id", w["pid"]) != w["pid"] for x in discards)):
            found.append(f"{w['turn']} 番の {w['key']} でトラッシュしたカード {cards} が、宣言のときにワザを使ったポケモン {w['pid']} についていた「{color}」の基本エネルギーカード "
                         f"{count} 枚ではない（ついていたカード {w['energy']}）")
        opp_damage = [x for x in events if x["kind"] == "damage" and x.get("target", "opponent_active") == "opponent_active" and not x.get("retaliation")]
        if opp_damage:
            base = dict(opp_damage[0]["steps"]).get("1 基本となる計算")
            expected = attack.damage + w["counters"] * per
            if base != expected:
                found.append(f"{w['turn']} 番の {w['key']} の基本となるダメージ {base} が、目安 {attack.damage} + ダメージカウンター {w['counters']} 個 × {per} = {expected} ではない")
            if discards and events.index(discards[-1]) > events.index(opp_damage[0]):
                found.append(f"{w['turn']} 番の {w['key']} のトラッシュが、ダメージのあとにある（ワザの効果。ダメージの前）")
        return found

    def v125_close(w: dict) -> list[str]:
        if w["coin"] == "heads" and not w["cured"]:
            return [f"{w['turn']} 番の［てだすけ］（ポケモン {w['pid']}）の「おもて」のあとに、対戦ポケモンの状態の回復がない"]
        if w["coin"] is None:
            return [f"{w['turn']} 番の［てだすけ］（ポケモン {w['pid']}）の宣言のあとに、特殊能力のコインがない"]
        return []

    def v125_problems(e: dict) -> list[str]:
        """v0.125: ［てだすけ］を、エンジンの登録・計算を読まずに確かめる（最新の説明の文面と、ログから組み立てた場・特殊状態から）。ログ ``e`` の組み立て直しの前に呼ぶ。

        - 宣言したポケモンはベンチ（そのプレイヤーの対戦ポケモンではない）。同じ番に同じポケモンが 2 回使わない
        - 宣言の時点で、そのプレイヤーの対戦ポケモンの特殊状態（ログから組み立てたどくと、ねむり・マヒ・こんらん）がちょうど 1 つ（0 個・2 個はエンジンが HH1・HH2 で止める）
        - 宣言のすぐあとに特殊能力のコイン 1 枚。「おもて」なら、その状態だけを回復した記録（理由 cured・その特殊能力）が対戦ポケモンにちょうど 1 つ、「うら」なら回復の記録がない"""
        found: list[str] = []
        kind = e["kind"]
        st = v125
        w = st["window"]
        if w is not None and kind in ("pokemon_power", "attack", "turn_end", "game_end", "halted", "play_trainer", "retreat"):
            found += v125_close(w)
            st["window"] = w = None
        if kind == "turn_end":
            st["used"] = set()
        if kind == "pokemon_power" and e.get("pokemon") in state.cards:
            card_id = state.cards[e["pokemon"]].card_id
            entry = state.effects.power_entry(card_id, e.get("power_index", 0))
            if entry is not None and isinstance(entry.effect, E.CureOneActiveConditionOnHeadsFromBench):
                pid, player = e["pokemon_id"], e["player"]
                active = active_of.get(player)
                names = tuple(name for name in ("poison",) if active in poisoned) + ((exclusive[active],) if active in exclusive else ())
                if pid == active or pokemon_owner.get(pid) != player:
                    found.append(f"{e['turn']} 番の［てだすけ］を、ベンチにいないポケモン {pid} が使った")
                if (e["turn"], pid) in st["used"]:
                    found.append(f"{e['turn']} 番に、ポケモン {pid} が［てだすけ］を 2 回使った")
                if len(names) != 1:
                    found.append(f"{e['turn']} 番の［てだすけ］の宣言のとき、対戦ポケモン {active} の状態 {list(names)} が 1 つではない（HH1・HH2 で止めるはず）")
                st["used"].add((e["turn"], pid))
                st["window"] = {"turn": e["turn"], "pid": pid, "player": player, "key": f"{card_id}@power{e.get('power_index', 0)}", "active": active,
                                "names": names, "coin": None, "cured": False}
            return found
        if w is None:
            return found
        if kind == "coin_flip" and e.get("source") == "power" and e.get("effect") == w["key"]:
            if w["coin"] is not None or e["player"] != w["player"] or e.get("count") != 1:
                found.append(f"{w['turn']} 番の［てだすけ］のコインが 1 枚ではない・使ったプレイヤーのコインではない")
            w["coin"] = e.get("result")
        elif kind == "special_conditions_removed" and e.get("effect") == w["key"]:
            if w["coin"] != "heads" or w["cured"] or e["player"] != w["player"] or e["pokemon_id"] != w["active"] or e.get("reason") != "cured"                     or tuple(e.get("conditions") or ()) != w["names"]:
                found.append(f"{w['turn']} 番の［てだすけ］の回復 {e.get('conditions')}（ポケモン {e['pokemon_id']}）が、「おもて」のあとの対戦ポケモンの状態 {list(w['names'])} の回復と合わない")
            w["cured"] = True
        return found

    def v126_problems(e: dict) -> list[str]:
        """v0.126: おもての山札（フラッシュ）を、エンジンの ``faceup`` を読まずに確かめる。印は flash_face_up で置き（並べたカード）、カードを動かさないログのほかで uid が出たら除き、
        その持ち主の山札を切ったら除く。

        - 切るログ（``shuffle``）の ``face_up_cleared`` は、そのときの印の数（印がなければ書かない）
        - ``face_up_deck_top`` は、印の残る山札のいちばん上（残りの印の最初）のカードの id と残りの枚数（印がなくなれば None と 0）。uid を書かない
        - フラッシュを使い終える（``discard_trainer``）までに、相手 → 使ったプレイヤーの順に 2 回の並べかえがある"""
        found: list[str] = []
        kind = e["kind"]
        marks = v126["marks"]
        if kind == "shuffle":
            cleared = e.get("face_up_cleared")
            if (cleared or 0) != len(marks[e["player"]]) or cleared == 0:
                found.append(f"{e['turn']} 番に切ったプレイヤー {e['player']} の山札の、消したおもての印 {cleared} が、ログから組み立てた {len(marks[e['player']])} 枚と違う")
            marks[e["player"]] = []
        elif kind == "face_up_deck_top":
            rest = marks[e["player"]]
            expected = (state.cards[rest[0]].card_id if rest else None, len(rest))
            if (e.get("card_id"), e.get("face_up_count")) != expected or set(e) - {"kind", "turn", "player", "card_id", "face_up_count"}:
                found.append(f"{e['turn']} 番の face_up_deck_top（プレイヤー {e['player']}）{(e.get('card_id'), e.get('face_up_count'))} が、ログから組み立てたいちばん上のおもてのカード {expected} と違う")
        elif kind == "discard_trainer" and e.get("card") in v126["flash"]:
            # v0.320（docs/audit-flash-chaos-gym-v0.320.md）: 使ったプレイヤーは、錯乱ジムで相手が借りて使ったなら借りたプレイヤー（discard_trainer の player は、カードの持ち主）
            user = v126["flash_user"].pop(e["card"], e["player"])
            if v126["flash"].pop(e["card"]) != [1 - user, user]:
                found.append(f"{e['turn']} 番のフラッシュ（カード {e['card']}）を、相手 → 使ったプレイヤーの順の 2 回の並べかえを終えずに使い終えた")
        elif kind not in _FACE_UP_STILL and (marks[0] or marks[1]):
            named = _card_values(dict(e), set()) | {uid for name in ("cards", "discarded", "energy") if isinstance(e.get(name), (list, tuple)) for uid in e[name] if isinstance(uid, int)}
            for player in (0, 1):
                gone = [uid for uid in marks[player] if uid in named]
                if gone:
                    # v0.293: FU3 の続行規約（TR43）の集合では止めずに引く（見えなかったカードの公開の記録は s2a_problems の 43 が確かめる）
                    if kind == "draw" and (gone != marks[player][:len(gone)] or (len(gone) > 1)) and not tr43_members:
                        found.append(f"{e['turn']} 番に引いたおもてのカード {gone} が、いちばん上の 1 枚ではない（FU3 で止めるはず）")
                    marks[player] = [uid for uid in marks[player] if uid not in named]
        return found

    def v124_problems(e: dict) -> list[str]:
        """v0.124: ［わるいはどう］を、エンジンの登録・計算を読まずに確かめる（印刷の文面とコインの面から）。コインは特殊能力のコイン（``source`` が ``power``）で、1 枚目が「うら」なら 1 枚だけ・
        量 0、「おもて」なら 2 枚・2 枚目が「おもて」なら 20・「うら」なら 10（DARK_PULSE の文面）。量が 0 でなければ、すぐあとのワザのダメージの 6 段階に「［わるいはどう］」がちょうどその量だけ
        増える記録があり、0 なら記録がない。ほかのダメージ（同じワザの 2 つめ）には記録がない（エンジンは DP1 で止める）。"""
        found: list[str] = []
        kind = e["kind"]
        st = v124
        if kind == "coin_flip" and e.get("source") == "power":
            st["coins"].append(e.get("result"))
            return found
        if kind == "convention_applied" and e.get("convention") in TR32_RULES:
            st["voided"] = True  # v0.281: ダメージの要素を無効にしたあとのコイン（続行規約）。結果は使わない（規約の記録の並びは s2a_problems の 33 が確かめる）
            return found
        if kind == "dark_pulse":
            coins = list(e.get("coins") or ())
            expected = 0 if coins[:1] == ["tails"] else (20 if coins[1:2] == ["heads"] else 10) if coins[:1] == ["heads"] else None
            if coins != st["coins"][-len(coins):] or (coins[:1] == ["tails"] and len(coins) != 1) or (coins[:1] == ["heads"] and len(coins) != 2):
                found.append(f"{e['turn']} 番の［わるいはどう］のコイン {coins} が、直前の特殊能力のコインと合わない・枚数が文面と違う")
            if expected != e.get("amount"):
                found.append(f"{e['turn']} 番の［わるいはどう］の量 {e.get('amount')} が、コインの面 {coins} から求めた {expected} と違う")
            st["pending"] = None if st.pop("voided", False) else e.get("amount")
            st["coins"] = []
            return found
        if kind == "damage" and not e.get("retaliation"):
            steps = [tuple(step) for step in (e.get("steps") or ())]
            marked = [i for i, step in enumerate(steps) if str(step[0]) == "6 ［わるいはどう］"]
            pending, st["pending"] = st["pending"], None
            if pending:
                if len(marked) != 1 or steps[marked[0]][1] - steps[marked[0] - 1][1] != pending:
                    found.append(f"{e['turn']} 番のダメージの［わるいはどう］の記録 {[steps[i] for i in marked]} が、追加の量 {pending} と合わない")
            elif marked:
                found.append(f"{e['turn']} 番のダメージに、量の決まった［わるいはどう］のない記録 {[steps[i] for i in marked]} がある")
        if kind in ("turn_end", "attack"):
            st["coins"] = []
        return found

    def v123_problems(e: dict) -> list[str]:
        """v0.123: いかりのほのおを、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場から）。ログ ``e`` の組み立て直しの前に呼ぶ。窓はワザの宣言ごとに開き、
        相手のワザとして使ったとき（copy_attack）は写したワザで確かめる（``v123_close``）。"""
        found: list[str] = []
        kind = e["kind"]
        st = v123
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v123_close(w)
            st["window"] = w = None
        if kind == "attack":
            pokemon_card = e.get("card", e.get("pokemon"))
            pid = ids.get(e["pokemon"])
            if pokemon_card in state.cards and pid is not None and e.get("attack_index") is not None:
                st["window"] = {"key": f"{state.cards[pokemon_card].card_id}#{e['attack_index']}", "turn": e["turn"], "pid": pid, "energy": list(energy.get(pid, ())),
                                "counters": damage.get(pid, 0) // state.rules.damage_per_counter, "events": []}
        elif w is not None:
            if kind == "copy_attack":
                w["key"] = e["copied"]
            w["events"].append(e)
        return found

    def v121_problems(e: dict) -> list[str]:
        """v0.121: v0.121 のワザ・トレーナーを、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コインから）。ログ ``e`` の組み立て直しの前に呼ぶ。

        - でんじほう: コイン 2 枚。「うら」があれば失敗（ダメージもマヒもない）。ただし、同じポケモンにはたらくロックオンの効果（次の自分の番。受けた相手がまだバトル場）があれば、
          失敗しない記録（attack_failure_waived）と、ダメージ・マヒ
        - ロックオン: 効果はワザを使ったポケモン自身・はたらく番は次の自分の番・受けた相手は宣言のときの相手のバトル場のポケモン。受けた相手がバトル場をはなれたら、そのあとはたらかない
        - おおいびき: 宣言のときにねむり状態でないときだけ失敗（ダメージはない）
        - だいらんとう: コインはおたがいの場のポケモン全員に 1 枚ずつ（相手のバトル場から）。ダメージは「おもて」のポケモンだけ
        - ぶきみなとおぼえ: ベンチに空きがなく失敗したら手札を見ない。出すのは 1 枚まで。入れ替えるのは出したポケモン
        - ちょうはつ: 手札を見るのはワザを使ったプレイヤー → 相手。出すカードを選ぶのはカードの持ち主の相手
        - カスミのてあて: とりのぞくのは、使ったプレイヤーの場の、今の名前がラプラスのポケモンから 3 個まで"""
        found: list[str] = []
        kind = e["kind"]
        st = v121
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v121_close(w)
            st["window"] = None
        if kind == "attack":
            pokemon_card = e.get("card", e.get("pokemon"))
            card_id = state.cards[pokemon_card].card_id if pokemon_card in state.cards else None
            what = v121_text_kind(card_id, e.get("attack_index")) if card_id is not None else None
            if what is not None:
                pid = ids.get(e["pokemon"])
                player = pokemon_owner.get(pid)
                st["window"] = {"key": f"{card_id}#{e['attack_index']}", "what": what, "turn": e["turn"], "pokemon_id": pid, "player": player,
                                "defender": active_of.get(1 - player) if player is not None else None, "in_play": tuple(sorted(in_play)),
                                "asleep": pid in v121_asleep, "lock": st["lock_on"].get(pid, {}).get(e["turn"]), "events": []}
        elif st["window"] is not None:
            st["window"]["events"].append(e)
        if kind == "special_condition" and e.get("condition") == E.SLEEP:
            v121_asleep.add(e["pokemon_id"])
        elif kind == "special_condition" and e.get("condition") in (E.PARALYSIS, E.CONFUSION):
            v121_asleep.discard(e["pokemon_id"])  # ねむり・マヒ・こんらんは重ならない（新しい状態にかわる）
        elif kind == "special_conditions_removed" and E.SLEEP in tuple(e.get("conditions") or ()):
            v121_asleep.discard(e["pokemon_id"])
        if kind == "persistent_effect_added" and e.get("persistent_effect") == "next_turn_failure_waiver":
            w = st["window"]
            if w is None or w["what"] != "lock_on" or e["pokemon_id"] != w["pokemon_id"] or e["active_turn"] != e["turn"] + 2 \
                    or e.get("target_pokemon") != w["defender"] or e.get("target_player") != 1 - w["player"]:
                found.append(f"{e['turn']} 番のロックオンの効果（ポケモン {e['pokemon_id']}）が、ワザを使ったポケモン自身・次の自分の番・受けた相手のバトル場のポケモンではない")
            st["lock_on"].setdefault(e["pokemon_id"], {})[e["active_turn"]] = e.get("target_pokemon")  # 同じポケモンに前の番の効果が残っていても、はたらく番で分ける
        if kind == "persistent_effect_removed" and e.get("persistent_effect") == "next_turn_failure_waiver":
            st["lock_on"].get(e["pokemon_id"], {}).pop(e.get("active_turn"), None)
        if kind == "remove_damage_counters" and e.get("trainer_card") is not None and state.cards[e["trainer_card"]].card_id == "PR1-073":
            user = trainer_user(e["trainer_card"])
            name = state.in_play_def(top[e["pokemon_id"]]).name_ja if e["pokemon_id"] in top else None
            if pokemon_owner.get(e["pokemon_id"]) != user or name != "ラプラス" or not 0 <= e["counters"] <= 3:
                found.append(f"{e['turn']} 番のカスミのてあてで、使ったプレイヤーの場のラプラスでないポケモン {e['pokemon_id']} から {e['counters']} 個とりのぞいた")
        return found

    def v120_problems(e: dict) -> list[str]:
        """v0.120: 化石の復活と仮想ワザの供給を、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コインから）。ログ ``e`` の組み立て直しの前に呼ぶ。

        - ワザを選んで自分のワザとして使うワザ（copy_attack の copy_source）: 選んだワザが、文面の範囲（相手の対戦ポケモン・相手の場のポケモン・すぐ下の進化前のカード）の今の姿の
          印刷のワザ。コインを投げる文面は「おもて」1 回のあとだけ。必要なエネルギーを合わせる文面（サイコデュープ）は、両方のワザに必要なエネルギーをワザを使うポケモンのエネルギーで払える
        - 許可で使うワザ（attack の route）: ［ものまね］はバトル場のウソッキー自身の力で、相手の対戦ポケモン（provider）の今の姿のワザ。［げんしのきおく］ははたらく力のポケモン
          （grantors）があり、バトル場の進化ポケモンのすぐ下のカードのワザ。［にんぎょうつかい］はバトル場の文面の名前のポケモンが、はたらく力のスリーパー（grantors・provider・payer が同じ）の
          今のカードのワザを使い、必要なエネルギーをスリーパーが払う。ほかの持ち方は payer を書かない（ワザを使うポケモンが払う）
        - ［なかまのふっかつ］・［かせきのふっかつ］: 同じポケモンが同じ番に 2 回使わない。ねむり・マヒ・こんらん・ベンチに空きがないときは使わない
        - たまごの化石: ベンチに空きがあるときだけ。「うら」なら山札を見ない・出さない・切らない。山札を見た場合だけ 1 回切る。山札から出したなら山札を見ている。出すのは 1 枚まで
        - たねポケモンとしてあつかって出したポケモン: 出した番には進化しない。進化は印刷のカードの名前から（進化カードの「〜から進化」が出したカードの名前）。退化でそのカードがまた
          いちばん上になる（FE1）ログはない（エンジンが止める）
        - たつまき: コインは文面の枚数。すべて「うら」なら失敗（ダメージ・トラッシュなし）。トラッシュしたなら「おもて」の数（足りない場合はエンジンが止める FC1）
        - ちからをあわせる: 相手の対戦ポケモンへのダメージの基本となる計算が、印刷のダメージ +（「おもて」なら）自分のベンチの文面の名前（完全に同じ）の数 × 文面の数
        - しんかのほうし: 選んだポケモンは自分の場の文面の名前（重ならない）。進化は選んだポケモンそれぞれに山札から 1 回まで。山札を切るのは進化のあとの 1 回（選ばなければ切らない）"""
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        st = v120
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v120_close(w, ended=kind in ("game_end", "halted"))
            st["window"] = w = None
        if kind == "attack":
            pid = ids.get(e["pokemon"])
            player = e["player"]
            opp = active_of.get(1 - player)
            key = attack_window["effect"] if attack_window is not None else None
            st["window"] = w = {"key": key, "declared": key, "player": player, "pid": pid, "turn": turn, "coins": {}, "copy": None, "events": [],
                                "confused_failed": False, "opp_energy": sum(1 for uid in energy.get(opp, []) if state.card_def(uid).category == "energy"),
                                "spore_candidates": set()}
            route = e.get("route")
            card = e.get("card")
            attack_costs = [state.definitions[e["card_id"]].attacks[e["attack_index"]].cost] if route in ("prehistoric", "puppet", "mimic") else []
            if route == "mimic":
                if tuple(e.get("grantors", ())) != (pid,) or v119_power_text(pid, V120_MIMIC) is None or not is_active(pid) or pid in exclusive \
                        or e.get("provider") != opp or f"{e['card_id']}#{e['attack_index']}" not in v120_attack_keys(opp) or "payer" in e:
                    found.append(f"{turn} 番の［ものまね］のワザ（ポケモン {pid}・{e['card_id']}#{e['attack_index']}）が、バトル場の力のポケモン自身の、相手の対戦ポケモン {opp} のワザではない")
            elif route == "prehistoric":
                below = v120_below(e["pokemon"])
                grantors = tuple(e.get("grantors", ()))
                if not grantors or any(not v119_working(g, V120_PREHISTORIC) for g in grantors) or not is_active(pid) or not below or card != below[-1] or "payer" in e:
                    found.append(f"{turn} 番の［げんしのきおく］のワザ（ポケモン {pid}・カード {card}）が、はたらく力 {grantors} のある、バトル場の進化ポケモンのすぐ下のカード {below[-1:]} "
                                 "のワザではない")
            elif route == "puppet":
                grantors = tuple(e.get("grantors", ()))
                payer = e.get("payer")
                doll_names = {power[1].group(1) for power in (v119_power_text(g, V120_PUPPET) for g in grantors) if power is not None}
                if not grantors or any(not v119_working(g, V120_PUPPET) or pokemon_owner.get(g) != player for g in grantors) or not is_active(pid) \
                        or form_def(pid).name_ja not in doll_names or payer != e.get("provider") or payer not in grantors or card != top.get(payer):
                    found.append(f"{turn} 番の［にんぎょうつかい］のワザ（ポケモン {pid}・カード {card}・払う {payer}）が、はたらく力のスリーパー {grantors} の今のカードのワザを、バトル場の"
                                 "文面の名前のポケモンが使い、スリーパーが払うものではない")
                if v120_payable(payer, attack_costs) is False:
                    found.append(f"{turn} 番の［にんぎょうつかい］のワザ（ポケモン {pid}）の必要なエネルギーを、払うポケモン {payer} のエネルギーで払えない")
            elif "payer" in e:
                found.append(f"{turn} 番のワザ（ポケモン {pid}・持ち方 {route}）に、［にんぎょうつかい］でない払うポケモン {e['payer']} がある")
            if route in ("prehistoric", "mimic") and v120_payable(pid, attack_costs) is False:
                found.append(f"{turn} 番の許可で使うワザ（ポケモン {pid}・持ち方 {route}）の必要なエネルギーを、ワザを使うポケモンのエネルギーで払えない")
            spore = V120_SPORE.fullmatch(v111_printed_text(key) or "")
            if spore is not None:
                names = set(re.findall(r"「([^」]+)」", spore.group(1)))
                w["spore_candidates"] = {q for q in in_play if pokemon_owner.get(q) == player and form_def(q).name_ja in names}
            work = V120_WORK_TOGETHER.fullmatch(v111_printed_text(key) or "")
            if work is not None:
                names = set(re.findall(r"「([^」]+)」", work.group(1)))
                w["work"] = (int(work.group(2)), sum(1 for q in in_play if pokemon_owner.get(q) == player and not is_active(q) and form_def(q).name_ja in names))
        elif w is not None:
            w["events"].append((kind, e))
            if kind == "coin_flip" and e.get("source") == "attack":
                w["coins"].setdefault(e.get("effect"), []).append(e["result"])
            elif kind == "confused_failed" or (kind == "attack_failed" and e.get("reason") in ("confusion", "attack_check")):
                w["confused_failed"] = True
            elif kind == "copy_attack" and "copy_source" in e:
                text = v111_printed_text(e.get("effect")) or ""
                player = w["player"]
                source = ("defender" if V120_COPY_DEFENDER in text else "opponent_field" if any(part in text for part in V120_COPY_FIELD)
                          else "pre_evolution" if V120_COPY_PRE_EVOLUTION in text else None)
                if source == "defender":
                    candidates = v120_attack_keys(active_of.get(1 - player))
                elif source == "opponent_field":
                    candidates = {key for q in in_play if pokemon_owner.get(q) == 1 - player for key in v120_attack_keys(q)}
                elif source == "pre_evolution":
                    below = v120_below(top.get(w["pid"]))
                    definition = state.in_play_def(below[-1]) if below else None
                    candidates = {f"{definition.id}#{index}" for index in range(len(definition.attacks))} if definition is not None else set()
                else:
                    candidates = set()
                if source != e["copy_source"] or e.get("copied") not in candidates:
                    found.append(f"{turn} 番にワザ {e.get('effect')} で選んだワザ {e.get('copied')}（{e['copy_source']}）が、文面の範囲（{source}）の今の姿のワザ {sorted(candidates)} ではない")
                combined = V120_COMBINED.search(text)
                if combined is not None:
                    own = state.definitions[_attack_key(e["effect"])[0]].attacks[_attack_key(e["effect"])[1]].cost
                    copied_id, copied_index = _attack_key(e.get("copied", ""))
                    copied_def = state.definitions.get(copied_id)
                    if copied_def is not None and 0 <= copied_index < len(copied_def.attacks) and v120_payable(w["pid"], [own, copied_def.attacks[copied_index].cost]) is False:
                        found.append(f"{turn} 番のワザ {e.get('effect')}（{combined.group(1)}）で選んだワザ {e.get('copied')} の必要なエネルギーを、このワザの必要なエネルギーと合わせて払えない")
                w["copy"] = e
                w["key"] = e.get("copied")
                work = V120_WORK_TOGETHER.fullmatch(v111_printed_text(w["key"]) or "")
                if work is not None:
                    names = set(re.findall(r"「([^」]+)」", work.group(1)))
                    w["work"] = (int(work.group(2)), sum(1 for q in in_play if pokemon_owner.get(q) == player and not is_active(q) and form_def(q).name_ja in names))
                spore = V120_SPORE.fullmatch(v111_printed_text(w["key"]) or "")
                if spore is not None:
                    names = set(re.findall(r"「([^」]+)」", spore.group(1)))
                    w["spore_candidates"] = {q for q in in_play if pokemon_owner.get(q) == player and form_def(q).name_ja in names}
            elif kind == "damage" and "work" in w and e.get("player") == 1 - w["player"] and e.get("steps") and not w.get("work_checked"):
                w["work_checked"] = True
                per, count = w["work"]
                coins = w["coins"].get(w["key"], [])
                card_id, index = _attack_key(w["key"])
                printed = state.definitions[card_id].attacks[index].damage or 0
                expected = printed + (per * count if coins == ["heads"] else 0)
                base = dict(tuple(step) for step in e["steps"]).get("1 基本となる計算")
                if len(coins) != 1 or base != expected:
                    found.append(f"{turn} 番のちからをあわせるの基本となるダメージ {base}（コイン {coins}）が、印刷の {printed} + 自分のベンチの文面の名前の数 {count} × {per} と合わない")
        # 復活の特殊能力
        if kind == "pokemon_power" and e.get("pokemon") in state.cards:
            definition = state.in_play_def(e["pokemon"])
            index = e.get("power_index", 0)
            text = definition.powers[index].text_ja if 0 <= index < len(definition.powers) else ""
            if V120_REVIVE.match(text or ""):
                pid = e.get("pokemon_id")
                marker = (turn, pid)
                if marker in st["power_used"] or pid in exclusive or v120_bench_count(e["player"]) >= bench_limit_now() or pokemon_owner.get(pid) != e["player"] \
                        or e["player"] != turn_player:
                    found.append(f"{turn} 番の復活の特殊能力（ポケモン {pid}）が、番ごとに 1 回・ねむり・マヒ・こんらんでない・ベンチに空きがあるときではない")
                st["power_used"].add(marker)
        # たまごの化石
        egg = st["egg"]
        if kind == "play_trainer" and V120_EGG in (state.card_def(e["card"]).trainer_text_ja or ""):
            if v120_bench_count(e["player"]) >= bench_limit_now():
                found.append(f"{turn} 番のたまごの化石（{e['card']}）を、ベンチに空きがないときに使った")
            st["egg"] = egg = {"player": e["player"], "card": e["card"], "coin": None, "looked": False, "shuffles": 0, "placed": [], "turn": turn}
        elif egg is not None:
            if kind == "coin_flip" and e.get("source") == "trainer" and e.get("card") == egg["card"]:
                egg["coin"] = e["result"]
            elif kind == "look_at_deck" and e.get("trainer_card") == egg["card"]:
                if egg["coin"] != "heads":
                    found.append(f"{turn} 番のたまごの化石で、コインの「おもて」のあとでないのに山札を見た")
                egg["looked"] = True
            elif kind == "shuffle" and e.get("player") == egg["player"] and set(e) <= {"kind", "turn", "player"}:
                egg["shuffles"] += 1
            elif kind == "bench_as_basic" and e.get("trainer_card") == egg["card"]:
                egg["placed"].append(e)
                if e.get("zone") == "deck" and not egg["looked"]:
                    found.append(f"{turn} 番のたまごの化石で、山札を見ずに山札のカード {e['card']} を出した")
            elif kind == "discard_trainer" and e.get("card") == egg["card"]:
                if (egg["coin"] != "heads" and (egg["looked"] or egg["placed"] or egg["shuffles"])) or egg["shuffles"] != (1 if egg["looked"] else 0) or len(egg["placed"]) > 1:
                    found.append(f"{egg['turn']} 番のたまごの化石（コイン {egg['coin']}・山札を見た {egg['looked']}・切った {egg['shuffles']} 回・出した {len(egg['placed'])} 枚）が、"
                                 "「おもて」なら 1 枚まで出し、山札を見た場合だけ 1 回切るものではない")
                st["egg"] = None
        # たねポケモンとしてあつかって出したポケモン・進化の重なり
        if kind == "bench_as_basic":
            st["revived"][e["card"]] = (e["to_pokemon_id"], turn)
            st["below"][e["card"]] = (e["to_pokemon_id"], ())
        elif kind == "evolve":
            pid = ids.get(e["from_card"])
            revived = st["revived"].get(e["from_card"])
            if revived is not None and revived[0] == pid:
                if revived[1] == turn:
                    found.append(f"{turn} 番に、この番にたねポケモンとしてあつかって出したポケモン {pid} を進化させた")
                if state.printed_def(e["to_card"]).evolves_from != state.printed_def(e["from_card"]).name_ja:
                    found.append(f"{turn} 番にたねポケモンとしてあつかうポケモン {pid} の上に重ねたカード {e['to_card']} が、印刷のカードの名前から進化するカードではない")
            st["below"][e["to_card"]] = (pid, v120_below(e["from_card"]) + (e["from_card"],))
        elif kind == "devolve":
            pid = e.get("pokemon_id")
            chain = v120_below(e["from_card"])
            revived = st["revived"].get(e["to_card"])
            if revived is not None and revived[0] == pid and chain and chain[0] == e["to_card"]:
                found.append(f"{turn} 番の退化で、たねポケモンとしてあつかったカード {e['to_card']} がまたいちばん上になった（FE1。エンジンが止める）")
            st["below"][e["to_card"]] = (pid, chain[:chain.index(e["to_card"])] if e["to_card"] in chain else ())
        return found

    def v119_problems(e: dict) -> list[str]:
        """v0.119: 受けるダメージの選択・どくとねむり・場の効果を、エンジンの登録・計算を読まずに確かめる（印刷の文面・ログから組み立てた場・コインから）。ログ ``e`` の組み立て直しの前に
        呼ぶ（ログから組み立てた場は ``e`` の前の場）。

        - どく: 「どくどくエキス」のどく（special_condition の multiplier）は文面の数で、そのワザのコインの「おもて」のあと。ポケモンチェックのどくのダメージは v119_poison_expected
          （どくの量 × かける数、はたらく［ポイズンミスト］なら文面の数）で、poison_damage の multiplier・poison_mists がそれと合う。かける数と［ポイズンミスト］が同時に当たる・使う前からの
          どく・中断した記録で量が変わる場合は、ログにあってはならない（エンジンが止める）
        - ［ポイズンミスト］: poison_mist_added は宣言した持ち主のコインの「おもて」のすぐあと（_power_coin_follows）で、文面の数・使った番・消える番（使った番 + 2）・使う前からどく状態
          だったポケモン（ログから組み立てた）。同じポケモンが同じ番に 2 回使わない。中断（poison_mist_interrupted）は使ったポケモンが場にいないときだけ・1 回。消すのは使った番 + 2 の
          番の始め（expired）か、使ったポケモンがねむり・マヒ・こんらんになったとき（status）
        - ねむり: ポケモンチェックのねむりのコインの枚数は、はたらく［ふかいねむり］（場のどこか）があれば文面の数、なければ 1。すべて「おもて」のときだけ回復する
        - 「どくをだす」: 効果を与えたのはそのワザの処理の中で、はたらくのは次の相手の番。secrete_poison は、効果を持つポケモンが相手のワザのダメージ（0 より大きい）を受けたあとの、
          そのワザの中だけ。そのあと、相手の対戦ポケモン（ワザを使ったポケモン）のどく（HP 以上なら secrete_poison_skipped）と、相手の控え全員への弱点・抵抗力に関係ない文面の数の
          ダメージ（secrete_poison の印）
        - 「ガスばくはつ」: 予定（replacement_poison_pending）は、そのワザで相手の対戦ポケモンが HP 以上のとき。きぜつしたら replacement_poison_knocked、しなければ消す。そのプレイヤーが
          次に控えからバトル場に出したポケモン（promote_active のすぐあと）に replacement_poison と、そのワザのどく。勝ち負けが決まれば消す（game_over）
        - ［アレルギーほうし］: はたらく力があるあいだ、ワザ・特殊能力でトラッシュのカードを動かすログ（recover_energy・recover_trainer・attach_energy_from_discard・bench_from_discard・
          put_discard_on_deck_top・each_player_recover・each_player_discard_to_deck・milled_to_hand・power_attach_from_discard・recover_pokemon・return_to_hand・トラッシュからの stadium_placed・
          空でない attack_discard_to_deck）はない。discard_protected の protected_by はログから組み立てたはたらく力
        - いたみわけ: のせたカウンターの数は、ワザを使ったポケモンにのっているダメージカウンターの数（ログから組み立てた。0 ならのせない）
        - ひきずりこむ: 入れ替えはダメージの前（forced_switch の effect）・ワザを使ったプレイヤーが選ぶ。ダメージを受けた今の相手の対戦ポケモンがねむりになる（HP 以上でなければ）
        - ［めいれい］: group_attack_power は、ワザを使ったプレイヤーの場の文面の特殊能力で、ワザを使うポケモンの今の姿の名前が文面の名前のどちらか。相手の対戦ポケモンへのダメージの
          6 段階に文面の数の追加（modifiers）がちょうど 1 つ
        - 「なぞのこうせん」: はたらく番（与えた番 + 1）に、与えたプレイヤーの場の、今のタイプが文面のタイプのポケモンが受けたダメージは弱点なしで、weakness_ignored_by_powers に
          (ワザを使ったポケモンの番号, ワザ) がある。ほかのダメージにはない"""
        found: list[str] = []
        kind = e["kind"]
        turn = e["turn"]
        st = v119
        prev = st["prev"]
        st["prev"] = e
        w = st["window"]
        if w is not None and kind in ("attack", "turn_end", "game_end", "halted"):
            found += v119_close(w, ended=kind in ("game_end", "halted"))
            st["window"] = w = None
        if kind == "attack":
            st["window"] = w = {"key": attack_window["effect"] if attack_window is not None else None, "player": e["player"], "pid": ids.get(e["pokemon"]),
                                "events": [], "counters": damage.get(ids.get(e["pokemon"]), 0) // state.rules.damage_per_counter, "command": None,
                                "opp_active": active_of.get(1 - e["player"]), "coins": []}
        elif w is not None:
            if kind == "copy_attack":
                w.update(key=e["copied"], events=[])
            elif kind == "coin_flip" and e.get("source") == "attack":
                w["coins"].append(e["result"])
            w["events"].append((kind, e))
        # どく
        if kind == "special_condition" and e.get("condition") == "poison":
            mult = e.get("multiplier", 1)
            if mult != 1:
                text = v111_printed_text(e.get("effect")) or ""
                matched = V119_TOXIC.fullmatch(text)
                if matched is None or int(matched.group(1)) != mult or w is None or not w["coins"] or w["coins"][-1] != "heads":
                    found.append(f"{turn} 番のどく（ポケモン {e['pokemon_id']}）のかける数 {mult} が、コインの「おもて」のあとの「どくどくエキス」の文面の数ではない")
            if not e.get("already"):
                for mist in st["mists"].values():
                    mist["before"].discard(e["pokemon_id"])
            st["mult"][e["pokemon_id"]] = mult
        if kind == "special_conditions_removed" and "poison" in e.get("conditions", ()):
            st["mult"].pop(e["pokemon_id"], None)
        if kind == "knock_out":
            gone = ids.get(e.get("pokemon"))
            st["mult"].pop(gone, None)
        pending, st["po_pending"] = st["po_pending"], ([e] + st["po_pending"] if kind == "convention_applied" and e.get("convention") in PO_RULES else [])
        if pending and kind not in ("convention_applied", "poison_damage"):
            found.append(f"{turn} 番の［ポイズンミスト］・どくの量の規約の記録 {[x.get('convention') for x in pending]} のあとに、どくのダメージがない")
        if kind == "poison_damage" and po_members:
            found += v145_poison_problems(e, list(reversed(pending)))
        elif kind == "poison_damage":
            pid = e["pokemon_id"]
            mult = st["mult"].get(pid, 1)
            live = [m for m in st["mists"].values() if pid not in m["before"] and not m["interrupted"]]
            early = [m for m in st["mists"].values() if pid in m["before"]]
            unsure = [m for m in st["mists"].values() if m["interrupted"] and pid not in m["before"]]
            base = (poisoned.get(pid, 10) // 10) * mult * 10
            if (live and (mult != 1 or poisoned.get(pid, 10) not in (10, live[0]["amount"]))) or (early and not live and base != early[0]["amount"]) \
                    or (unsure and not live and base != unsure[0]["amount"]):
                found.append(f"{turn} 番のポケモン {pid} のどくのダメージ（かける数 {mult}・［ポイズンミスト］ {[m['pid'] for m in live]}・使う前から {[m['pid'] for m in early]}・"
                             f"中断 {[m['pid'] for m in unsure]}）は、当てはめ方で量が変わるのに止まっていない")
            if pid in poisoned and v119_poison_expected(pid) != e.get("amount_before", e["amount"]):
                # どくの量（鋼エネルギーの前）。v0.34 からの本体の poison_damage の分岐（量の確かめ）は、その前の damage・poison_damage の分岐に当たって届いていなかったので、ここで確かめる
                found.append(f"{turn} 番のポケモン {pid} のどくのダメージ {e['amount']}（鋼エネルギーの前 {e.get('amount_before', e['amount'])}）が、ログから組み立てたどくの量 "
                             f"{v119_poison_expected(pid)} と違う")
            if e.get("multiplier", 1) != mult or sorted(e.get("poison_mists", ())) != sorted(m["pid"] for m in live):
                found.append(f"{turn} 番のポケモン {pid} のどくのダメージの multiplier {e.get('multiplier')}・poison_mists {e.get('poison_mists')} が、ログから組み立てた {mult}・"
                             f"{sorted(m['pid'] for m in live)} と合わない")
        # ［ポイズンミスト］
        if kind == "poison_mist_added":
            found_power = v119_power_text(e["pokemon_id"], V119_POISON_MIST)
            key = (e["player"], e["pokemon_id"], e["created_turn"])
            if found_power is None or found_power[0] != e.get("power") or int(found_power[1].group(1)) != e.get("amount") or e["created_turn"] != turn \
                    or e.get("expires_turn") != turn + 2 or pokemon_owner.get(e["pokemon_id"]) != e["player"] or e["player"] != turn_player or key in st["mists"] \
                    or sorted(e.get("poisoned_before", ())) != sorted(pid for pid in poisoned if pid in in_play):
                found.append(f"{turn} 番の［ポイズンミスト］の効果（ポケモン {e['pokemon_id']}）が、文面の数・使った番・消える番・使う前からどく状態のポケモンと合わない")
            st["mists"][key] = {"pid": e["pokemon_id"], "amount": e.get("amount"), "before": set(e.get("poisoned_before", ())), "interrupted": False, "turn": turn}
        elif kind == "poison_mist_interrupted":
            mist = st["mists"].get((e["player"], e["pokemon_id"], e["created_turn"]))
            if mist is None or mist["interrupted"] or (e["pokemon_id"] in in_play and v119_power_text(e["pokemon_id"], V119_POISON_MIST) is not None
                                                        and not [g for _, g in working_gases()]):
                found.append(f"{turn} 番の［ポイズンミスト］の中断（ポケモン {e['pokemon_id']}）が、使ったポケモンが場にいない・力が消えたときの 1 回ではない")
            else:
                mist["interrupted"] = True
        elif kind == "poison_mist_removed":
            mist = st["mists"].pop((e["player"], e["pokemon_id"], e["created_turn"]), None)
            if mist is None or (e.get("reason") == "expired" and turn != e["created_turn"] + 2) \
                    or (e.get("reason") == "special_condition" and (prev is None or prev["kind"] != "special_condition" or prev.get("pokemon_id") != e["pokemon_id"]
                                                                    or prev.get("condition") not in ("sleep", "paralysis", "confusion"))) \
                    or e.get("reason") not in ("expired", "special_condition"):
                found.append(f"{turn} 番に消した［ポイズンミスト］の効果（ポケモン {e['pokemon_id']}・{e.get('reason')}）が、使った番 + 2 の番の始め・使ったポケモンの特殊状態と合わない")
        # ねむりのコイン
        if kind == "coin_flip" and e.get("source") == "pokemon_check" and e.get("effect") == "sleep":
            st["sleep_coins"].append(e["result"])
        if kind == "sleep_check":
            coins = st["sleep_coins"]
            st["sleep_coins"] = []
            holders = [pid for pid in in_play if v119_working(pid, V119_DEEP_SLEEP)]
            count = int(v119_power_text(holders[0], V119_DEEP_SLEEP)[1].group(1)) if holders else 1
            recovered = all(side == "heads" for side in coins)
            if len(coins) != count or bool(e.get("recovered")) != recovered or e.get("coins", 1) != count:
                found.append(f"{turn} 番のねむりのコイン {coins}・回復 {e.get('recovered')} が、はたらく［ふかいねむり］ {holders} の枚数 {count}・すべて「おもて」で回復と合わない")
        # 「どくをだす」
        if kind == "persistent_effect_added" and e.get("persistent_effect") == "secrete_poison":
            text = v111_printed_text(e.get("effect")) or ""
            if V119_SECRETE.fullmatch(text) is None or w is None or e["pokemon_id"] != w["pid"]:
                found.append(f"{turn} 番の「どくをだす」の効果（ポケモン {e['pokemon_id']}）が、文面のワザを使ったポケモン自身へのものではない")
            st["secrete"][e["pokemon_id"]] = {"turn": turn, "key": e.get("effect"), "amount": int(V119_SECRETE.fullmatch(text).group(1)) if V119_SECRETE.fullmatch(text) else None}
        if kind == "secrete_poison":
            info = st["secrete"].get(e["pokemon_id"])
            if info is None or turn != info["turn"] + 1 or w is None or e.get("attacker") != w["player"] or w["player"] == pokemon_owner.get(e["pokemon_id"]) \
                    or e.get("received_damage", 0) <= 0:
                found.append(f"{turn} 番の「どくをだす」（ポケモン {e['pokemon_id']}）が、次の相手の番の相手のワザのダメージを受けたあとではない")
            st["secrete_due"] = {"pid": e["pokemon_id"], "key": e.get("effect"), "amount": info["amount"] if info else None, "attacker": e.get("attacker_pokemon_id"),
                                 "player": e.get("attacker"), "bench": sorted(pid for pid in in_play if pokemon_owner.get(pid) == e.get("attacker") and not is_active(pid)),
                                 "hit": [], "poisoned": False, "turn": turn}
        elif st["secrete_due"] is not None:
            due = st["secrete_due"]
            if kind == "special_condition" and e.get("condition") == "poison" and e.get("effect") == due["key"]:
                if e["pokemon_id"] != due["attacker"]:
                    found.append(f"{turn} 番の「どくをだす」のどく（ポケモン {e['pokemon_id']}）が、ワザを使ったポケモン {due['attacker']} ではない")
                due["poisoned"] = True
            elif kind == "damage" and e.get("secrete_poison"):
                pid = e.get("pokemon_id", ids.get(e.get("pokemon")))
                steps = [tuple(step) for step in e.get("steps") or ()]
                if pid not in due["bench"] or pid in due["hit"] or e.get("weakness") or e.get("resistance") or (steps and steps[0][1] != due["amount"]):
                    found.append(f"{turn} 番の「どくをだす」のダメージ（ポケモン {pid}・{steps[:1]}）が、相手の控えへの弱点・抵抗力に関係ない文面の数の 1 回ではない")
                due["hit"].append(pid)
            elif kind not in ("secrete_poison_skipped", "special_condition_prevented", "effect_prevented", "damage_prevented", "knockout_survived"):
                if sorted(due["hit"]) != due["bench"] and kind not in ("damage",):
                    found.append(f"{due['turn']} 番の「どくをだす」のダメージを受けた控え {sorted(due['hit'])} が、相手の控え全員 {due['bench']} ではない")
                st["secrete_due"] = None
        # 「ガスばくはつ」
        if kind == "replacement_poison_pending":
            text = v111_printed_text(e.get("effect")) or ""
            if V119_GAS.fullmatch(text) is None or w is None or e["player"] != 1 - w["player"] or e["pokemon_id"] != w["opp_active"] or e["player"] in st["gas"]:
                found.append(f"{turn} 番の「ガスばくはつ」の予定（ポケモン {e['pokemon_id']}）が、そのワザの相手の対戦ポケモンのものではない")
            st["gas"][e["player"]] = {"pid": e["pokemon_id"], "key": e.get("effect"), "status": "pending", "turn": turn}
        elif kind == "replacement_poison_knocked":
            info = st["gas"].get(e["player"])
            if info is None or info["status"] != "pending" or info["pid"] != e["pokemon_id"]:
                found.append(f"{turn} 番の「ガスばくはつ」のきぜつ（ポケモン {e['pokemon_id']}）が、予定と合わない")
            else:
                info["status"] = "knocked"
        elif kind == "replacement_poison_removed":
            info = st["gas"].pop(e["player"], None)
            if info is None or e.get("reason") not in ("not_knocked_out", "game_over") or (e.get("reason") == "not_knocked_out") != (info["status"] == "pending"):
                found.append(f"{turn} 番に消した「ガスばくはつ」の予定（ポケモン {e['pokemon_id']}・{e.get('reason')}）が、予定の状態と合わない")
        elif kind == "replacement_poison":
            info = st["gas"].pop(e["player"], None)
            if info is None or info["status"] != "knocked" or prev is None or prev["kind"] != "promote_active" or prev["player"] != e["player"] \
                    or e["knocked_pokemon_id"] != info["pid"]:
                found.append(f"{turn} 番の「ガスばくはつ」のどく（ポケモン {e['pokemon_id']}）が、きぜつしたポケモンのかわりに出したポケモンのすぐあとではない")
            st["gas_due"] = {"pid": e["pokemon_id"], "key": e.get("effect")}
        elif kind == "promote_active" and st["gas"].get(e["player"], {}).get("status") == "knocked":
            st["gas_promote_due"] = e["player"]
        elif st.get("gas_promote_due") is not None:
            if kind != "replacement_poison":
                found.append(f"{turn} 番に「ガスばくはつ」できぜつしたポケモンのかわりに出したポケモンに、replacement_poison がない（{kind}）")
            st["gas_promote_due"] = None
        if kind == "replacement_poison":
            st["gas_promote_due"] = None
        # ［アレルギーほうし］
        protectors = v119_protectors()
        if kind == "discard_protected" and ([pid for pid, _ in e.get("protected_by", ())] != protectors or not protectors):
            found.append(f"{turn} 番の discard_protected の力 {e.get('protected_by')} が、ログから組み立てたはたらく［アレルギーほうし］ {protectors} と合わない")
        moved = kind in ("recover_energy", "recover_trainer", "attach_energy_from_discard", "bench_from_discard", "each_player_recover", "milled_to_hand",
                         "power_attach_from_discard", "recover_pokemon", "return_to_hand") and (e.get("effect") is not None or e.get("power") is not None)
        moved = moved or (kind in ("put_discard_on_deck_top", "attack_discard_to_deck", "each_player_discard_to_deck") and e.get("effect") is not None
                          and e.get("cards", (e.get("card"),)) not in ((), [], (None,)))
        moved = moved or (kind == "stadium_placed" and e.get("from_zone") == "discard" and e.get("power") is not None)
        if moved and kind == "bench_from_discard" and e.get("trainer_card") is not None:
            moved = False
        if moved and protectors:
            found.append(f"{turn} 番の {kind}（ワザ・特殊能力でトラッシュのカードを動かした）が、はたらく［アレルギーほうし］ {protectors} のあいだにある")
        # 「なぞのこうせん」の弱点
        if kind == "damage" and attack_window is not None:
            pid = e.get("pokemon_id", ids.get(e.get("pokemon")))
            sources = sorted(tuple(source) for source in e.get("weakness_ignored_by_powers", ()) if "#" in str(source[1]))
            expected = []
            attacker = None if e.get("retaliation") else attack_window.get("pokemon_id")
            attacker_colors = type_readings_now(attacker) if attacker in in_play else ()
            # 弱点を当てはめていたはずの組だけ（与えるポケモンの今の色が受けるポケモンの今の弱点。エンジンも、そのときだけ記録を書く）
            if pid in in_play and attacker_colors and attacker_colors[0] is not None and attacker_colors[0] is weakness_now(pid):
                colors = [c.value for c in type_readings_now(pid) if c is not None]
                for beam in st["beams"]:
                    if beam["player"] == pokemon_owner.get(pid) and turn == beam["turn"] + 1 and beam["type"] is not None and colors \
                            and EnergyType(colors[0]).ja == beam["type"]:
                        expected.append((beam["pid"], beam["key"]))
            if not e.get("ignore_weakness_resistance") and not e.get("ignore_defender_effects") and not e.get("stopped_after_step_2") \
                    and (sources != sorted(expected) or (expected and e.get("weakness"))):
                found.append(f"{turn} 番のダメージ（ポケモン {pid}）の弱点 {e.get('weakness')}・ワザの効果の記録 {sources} が、「なぞのこうせん」の効果 {sorted(expected)} と合わない")
        # ［めいれい］
        if kind == "group_attack_power":
            matched = v119_power_text(e["pokemon_id"], V119_COMMAND)
            if matched is not None:
                names = (matched[1].group(1), matched[1].group(2))
                attacker = e.get("attacker_pokemon_id")
                if w is None or attacker != w["pid"] or pokemon_owner.get(e["pokemon_id"]) != w["player"] or form_def(attacker).name_ja not in names \
                        or e["pokemon_id"] == attacker:
                    found.append(f"{turn} 番の［めいれい］（ポケモン {e['pokemon_id']}・ワザを使うポケモン {attacker}）が、ワザを使ったプレイヤーの場の文面の力で、今の姿の名前が {names} の"
                                 "ポケモンのワザといっしょではない")
                if w is not None:
                    w["command"] = {"card": top.get(e["pokemon_id"]), "amount": int(matched[1].group(3)), "label": f"6 ［{e['power']}］"}
        return found

    def v119_close(w: dict, *, ended: bool) -> list[str]:
        """v0.119: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。こんらんでワザが失敗したら確かめない。いたみわけ・ひきずりこむ・［めいれい］・「ガスばくはつ」の予定。"""
        found: list[str] = []
        key = w["key"]
        text = v111_printed_text(key) or ""
        events = w["events"]
        kinds = [k for k, _ in events]
        if "confusion_damage" in kinds or "attack_failed" in kinds:
            return found
        if text == V119_PAIN_SPLIT:
            placed = [x for k, x in events if k == "place_damage_counters" and x.get("effect") == key]
            prevented = [x for k, x in events if k in ("effect_prevented", "effect_skipped", "attack_evaded")]
            if w["counters"] == 0 and placed:
                found.append(f"{key} で、ダメージカウンターがのっていないのに相手にのせた")
            if w["counters"] > 0 and not prevented and not ended and (len(placed) != 1 or placed[0].get("counters") != w["counters"] or placed[0].get("player") != 1 - w["player"]):
                found.append(f"{key} でのせた {[x.get('counters') for x in placed]} が、ワザを使ったポケモンのカウンターの数 {w['counters']} の相手への 1 回ではない")
        if text == V119_PULL_IN:
            switches = [i for i, (k, x) in enumerate(events) if k in ("forced_switch", "forced_switch_declined") and x.get("effect") == key]
            damages = [i for i, (k, x) in enumerate(events) if k in ("damage", "damage_prevented", "attack_evaded")]
            if switches and damages and switches[0] > damages[0]:
                found.append(f"{key} の入れ替え（のぞむなら）が、ダメージのあとにある")
        command = w["command"]
        if command is not None:
            damages = [x for k, x in events if k == "damage" and (x.get("target") or "opponent_active") == "opponent_active" and not x.get("retaliation")]
            for x in damages[:1]:
                steps = [tuple(step) for step in x.get("steps") or ()]
                if any(str(step[0])[:2] in ("6 ", "7 ", "8 ") for step in steps) or (steps and not str(steps[-1][0])[:2] in ("1 ", "2 ")):
                    added = [steps[i][1] - steps[i - 1][1] for i in range(1, len(steps)) if str(steps[i][0]) == command["label"]]
                    mods = [tuple(m) for m in x.get("modifiers", ()) if m[1] == command["card"]]
                    if added != [command["amount"]] or mods != [(6, command["card"], command["amount"])]:
                        found.append(f"{key} の［めいれい］の追加 {added}・記録 {mods} が、6 段階の文面の数 {command['amount']} と合わない")
        return found

    def v118_close(w: dict, *, ended: bool) -> list[str]:
        """v0.118: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。こんらんでワザが失敗したら、ワザの要素はない（確かめない）。

        - まるもうけ: コインは「うら」が出るまで（「おもて」の並びと最後の「うら」1 枚）。そのあとワザを使ったプレイヤーが 1 回だけ引き、引いた枚数は「おもて」の数まで（少なければ
          山札がなくなった。そのプレイヤーがそのあと山札にカードをもどさずに引いたら報告する。v0.112 と同じ）
        - スミでっぽう: 基本となるダメージは、目安に、ついている「エネルギー」の個数（色を問わない。無色2個エネルギーは 2 個）からワザに必要な数を引いた数（文面の上限まで）× 文面の量
        - しめつづける: ダメージのあとのコインはちょうど 1 枚（相手がきぜつしたなら投げない）。「おもて」なら相手の対戦ポケモンがマヒ・「にげる」エネルギーの効果なし、「うら」なら
          マヒなし・相手の対戦ポケモンに次の番だけはたらく「にげる」エネルギーを文面の数ふやす効果（retreat_cost_increase）
        - わるわるMAX: コインの枚数は、ログから組み立てた相手の場のポケモン全員についている「エネルギー」の個数。基本となるダメージは「おもて」の数 × 文面の量（0 枚なら 0。失敗ではない）
        - ふしぎなかおり: コインはワザを使ったプレイヤー → 相手の順に、自分の場にダメージカウンターがあるプレイヤーだけ 1 枚ずつ。とりのぞくのは「おもて」を出したプレイヤーの場だけ、
          合計が文面の数まで・1 匹からはのっている数まで。ワザを使ったプレイヤーのぶんが先。「おもて」でとりのぞけるのに、とりのぞいた・受けなかったログがなければ報告する（HZ1）
        - ごくらくかふん: コインは 1 枚（控えがいなく、自分にもカウンターがなければ投げない）。「おもて」なら、とりのぞくのは自分の場の、控え 1 匹（文面の数まで）とワザを使った
          ポケモン（文面の数まで）だけ（控え → 自分の順）。「うら」ならとりのぞかない
        - エアロウイング: のぞむならの答えのログ（optional_coin_chosen・optional_coin_declined）がちょうど 1 つ。投げないならコインなし・基本となるダメージは目安。投げるならコイン
          1 枚で、「おもて」なら基本となるダメージは文面の数、「うら」ならワザの失敗（ダメージなし）"""
        found: list[str] = []
        key = w["key"]
        text = v111_printed_text(key) or ""
        events = w["events"]
        kinds = [k for k, _ in events]
        if "confusion_damage" in kinds:
            return found
        coins = w["coins"]
        sides = [side for _, side, _ in coins]
        heads = sides.count("heads")
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        printed = definition.attacks[index] if definition is not None and 0 <= index < len(definition.attacks) else None
        opp = 1 - w["player"]
        base_steps = [dict(x["steps"]).get("1 基本となる計算") for k, x in events if k == "damage" and x.get("pokemon") is not None
                      and ids.get(x["pokemon"]) == w["opp_active"]]
        x = w["x"]
        if x is not None:
            damages = [ev for k, ev in events if k == "damage" and ids.get(ev.get("pokemon")) == w["opp_active"]]
            mods = [tuple(m) for ev in damages for m in ev.get("modifiers", ()) if m[1] == x["card"] and m[0] == x["step"]]
            label = f"{x['step']} ［{x['name']}］"
            if x["result"] is None and not ended and "attack_failed" not in kinds:
                found.append(f"{key} といっしょに使った［XXXXX］の、コインの結果（group_attack_power_coins）がない")
            elif x["result"] is not None and damages:
                # v0.122: p.321 の 2 段階のあとで 0 以下なら計算はそこで終わる（stopped_after_step_2。6 段階の追加は記録されない。なきごえを受けた個体のワザ。A122 対 C121 で初めて起こった）
                amount = 0 if x["step"] == 6 and damages[0].get("stopped_after_step_2") else x["result"][1]
                steps = [tuple(step) for step in damages[0].get("steps") or ()]
                added = [steps[i][1] - steps[i - 1][1] for i in range(1, len(steps)) if str(steps[i][0]) == label]
                if mods != ([(x["step"], x["card"], amount)] if amount else []) or added != ([amount] if amount else []):
                    found.append(f"{key} のダメージの記録の変更 {mods}・段階の記録の追加 {added} が、［XXXXX］の段階 {x['step']}・量 {amount} と合わない")
        if V118_WINDFALL.fullmatch(text):
            draws = [ev for k, ev in events if k == "draw" and ev["player"] == w["player"]]
            if sides != ["heads"] * heads + ["tails"] or any(player != w["player"] or until != "tails" for player, _, until in coins):
                found.append(f"{key} のコイン {sides} が、ワザを使ったプレイヤーの「うら」が出るまでのコイン（「おもて」の並びと最後の「うら」）ではない")
            if len(draws) != 1 and not ended:
                found.append(f"{key} で引いた回数 {len(draws)} が 1 回ではない")
            elif draws:
                drawn = tuple(draws[0]["cards"])
                if len(drawn) > heads or any(owner.get(uid) != w["player"] or uid in (w["hand_at_draw"] or ()) for uid in drawn):
                    found.append(f"{key} で引いた {len(drawn)} 枚 {drawn} が、「おもて」の数 {heads} より多い・自分の山札のカードではない")
                if len(drawn) < heads:
                    v112_empty_deck.add(w["player"])
        matched = V118_INK.fullmatch(text)
        if matched is not None and printed is not None and w["units"].get(w["pid"]) is not None and base_steps:
            per, cap = int(matched.group(1)), int(matched.group(2))
            extra = min(cap, max(0, w["units"][w["pid"]] - len(printed.cost)))
            expected = (printed.damage or 0) + per * extra
            if base_steps[0] != expected:
                found.append(f"{key} の基本となるダメージ {base_steps[0]} が、目安 {printed.damage} + 多い「エネルギー」{extra} 個 × {per}（個数 {w['units'][w['pid']]}・必要な数 "
                             f"{len(printed.cost)}・上限 {cap}）と違う")
        matched = V118_CONSTRICT.fullmatch(text)
        if matched is not None and not ended:
            target = w["opp_active"]
            paralyzed = [ev for k, ev in events if k == "special_condition" and ev.get("condition") == "paralysis" and ev.get("effect") == key]
            increases = [ev for k, ev in events if k == "persistent_effect_added" and ev.get("persistent_effect") == "retreat_cost_increase"]
            knocked = any(k == "knock_out" and ev.get("pokemon") is not None and ids.get(ev["pokemon"]) == target for k, ev in events)
            if len(coins) > 1 or (not coins and not knocked) or any(player != w["player"] for player, _, _ in coins):
                found.append(f"{key} のコイン {sides} が、ワザを使ったプレイヤーの 1 枚ではない")
            elif coins and sides[0] == "heads" and increases:
                found.append(f"{key} の「おもて」で、「にげる」エネルギーをふやす効果を与えた")
            elif coins and sides[0] == "tails" and (paralyzed or len(increases) > 1 or (not increases and "effect_prevented" not in kinds)
                                                   or any(ev["pokemon_id"] != target or ev.get("amount") != int(matched.group(1)) or ev["active_turn"] != ev["turn"] + 1
                                                          or ev.get("effect") != key for ev in increases)):
                found.append(f"{key} の「うら」の効果 {[(ev['pokemon_id'], ev.get('amount'), ev['active_turn']) for ev in increases]}・マヒ {len(paralyzed)} が、相手の対戦ポケモン"
                             f" {target} への、次の番の「にげる」エネルギー +{matched.group(1)}（マヒなし）ではない")
        matched = V118_DARK_MAX.fullmatch(text)
        if matched is not None and "attack_failed" not in kinds:
            units = [w["units"].get(pid) for pid, owner_ in w["owners"].items() if owner_ == opp]
            if None not in units and len(coins) != sum(units):
                found.append(f"{key} のコイン {len(coins)} 枚が、ログから組み立てた相手の場のポケモン全員の「エネルギー」の個数 {sum(units)}（{units}）と違う")
            if base_steps and base_steps[0] != heads * int(matched.group(1)):
                found.append(f"{key} の基本となるダメージ {base_steps[0]} が、「おもて」の数 {heads} × {matched.group(1)} と違う")
        heals = [ev for k, ev in events if k == "attack_heal" and ev.get("effect") == key]
        matched = V118_AROMA.fullmatch(text)
        if matched is not None and not ended:
            limit = int(matched.group(1))
            per = state.rules.damage_per_counter
            hurt = {player: any(d >= per for pid, d in w["damage"].items() if w["owners"][pid] == player) for player in (w["player"], opp)}
            flippers = [player for player in (w["player"], opp) if hurt[player]]
            if [player for player, _, _ in coins] != flippers:
                found.append(f"{key} のコインを投げたプレイヤー {[player for player, _, _ in coins]} が、自分の場にダメージカウンターのあるプレイヤー（ワザを使ったプレイヤー → 相手）"
                             f" {flippers} と違う")
            result = {player: side for player, side, _ in coins}
            order = [ev["player"] for ev in heals]
            if order != sorted(order, key=lambda player: player != w["player"]):
                found.append(f"{key} でとりのぞいた順 {order} が、ワザを使ったプレイヤーのぶん → 相手のぶんではない")
            prevented = {ev.get("player") for k, ev in events if k == "effect_prevented"}
            for player in (w["player"], opp):
                mine = [ev for ev in heals if ev["player"] == player]
                total = sum(ev["counters"] for ev in mine)
                if result.get(player) != "heads" and mine:
                    found.append(f"{key} で、「おもて」を出していないプレイヤー {player} の場からとりのぞいた")
                if total > limit or any(ev["counters"] * per > w["damage"].get(ev["pokemon_id"], 0) or w["owners"].get(ev["pokemon_id"]) != player for ev in mine) \
                        or len({ev["pokemon_id"] for ev in mine}) != len(mine):
                    found.append(f"{key} でプレイヤー {player} の場からとりのぞいた {[(ev['pokemon_id'], ev['counters']) for ev in mine]} が、合計 {limit} つまで・のっている数まで"
                                 "・自分の場のポケモンごとに 1 回ではない")
                # v0.312（docs/audit-aroma-zero-v0.312.md）: 続行規約 PC-UP-TO-ZERO-CHOICE@1（v0.258。TR11 からの集合）で 0 個の組を選んだ記録。選べた数は、0 個でない組の数
                zero = [ev for k, ev in events if k == "convention_applied" and ev.get("convention") in TR11_RULES and ev.get("scene") == "UNRESOLVED_HEAL_UP_TO_ZERO"
                        and ev.get("player") == player]
                caps = [d // per for pid, d in w["damage"].items() if w["owners"][pid] == player]
                if zero and (len(zero) != 1 or mine or result.get(player) != "heads" or zero[0].get("available") != _heal_allocations(caps, limit)):
                    found.append(f"{key} でプレイヤー {player} が 0 個を選んだ規約の記録（選べた数 {[ev.get('available') for ev in zero]}）が、コイン・とりのぞいたダメージカウンター・"
                                 f"0 個でない組の数 {_heal_allocations(caps, limit)} と合わない")
                if result.get(player) == "heads" and not mine and player not in prevented and not zero:
                    found.append(f"{key} で「おもて」を出したプレイヤー {player} が、とりのぞけるのに 1 つもとりのぞいていない（HZ1 の 0 個の組を選んだ）")
        matched = V118_BLISS.fullmatch(text)
        if matched is not None and not ended:
            bench_cap, self_cap = int(matched.group(1)), int(matched.group(2))
            per = state.rules.damage_per_counter
            bench = [pid for pid, owner_ in w["owners"].items() if owner_ == w["player"] and pid != w["pid"]]
            healable = bool(bench) or w["damage"].get(w["pid"], 0) >= per
            if len(coins) != (1 if healable else 0) or any(player != w["player"] for player, _, _ in coins):
                found.append(f"{key} のコイン {sides} が、ワザを使ったプレイヤーの 1 枚（控えがいなく、自分にもカウンターがなければ 0 枚）ではない")
            targets = [ev["pokemon_id"] for ev in heals]
            others = [pid for pid in targets if pid != w["pid"]]
            if (sides[:1] != ["heads"] and heals) or len(others) > 1 or any(pid not in bench for pid in others) or len(set(targets)) != len(targets) \
                    or (w["pid"] in targets and targets[-1] != w["pid"]) \
                    or any(ev["counters"] > (self_cap if ev["pokemon_id"] == w["pid"] else bench_cap) or ev["counters"] * per > w["damage"].get(ev["pokemon_id"], 0)
                           or ev["player"] != w["player"] for ev in heals):
                found.append(f"{key} でとりのぞいた {[(ev['pokemon_id'], ev['counters']) for ev in heals]}（コイン {sides}）が、「おもて」のときの、控え 1 匹から {bench_cap} つまで → "
                             f"自分から {self_cap} つまでではない")
        matched = V118_AERO.fullmatch(text)
        if matched is not None and not ended:
            answers = [k for k in kinds if k in ("optional_coin_chosen", "optional_coin_declined")]
            failed = [ev for k, ev in events if k == "attack_failed"]
            if len(answers) != 1:
                found.append(f"{key} の、のぞむならコインを投げるかの答え {answers} が 1 つではない")
            elif answers[0] == "optional_coin_declined" and (coins or (base_steps and base_steps[0] != (printed.damage if printed else None))):
                found.append(f"{key} で投げないと答えたのに、コイン {sides}・基本となるダメージ {base_steps} が目安と違う")
            elif answers[0] == "optional_coin_chosen":
                if len(coins) != 1:
                    found.append(f"{key} で投げると答えたのに、コインが {len(coins)} 枚")
                elif sides[0] == "heads" and (failed or (base_steps and base_steps[0] != int(matched.group(1)))):
                    found.append(f"{key} の「おもて」の基本となるダメージ {base_steps} が、文面の「{matched.group(1)}」ではない")
                elif sides[0] == "tails" and (not failed or failed[0].get("reason") != "coin" or base_steps):
                    found.append(f"{key} の「うら」で、ワザが失敗していない（ダメージ {base_steps}）")
        return found

    def v116_close(w: dict, *, log_ended: bool) -> list[str]:
        """v0.116: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。"""
        found: list[str] = []
        key, player, pid, text = w["key"], w["player"], w["pokemon_id"], v111_printed_text(w["key"]) or ""
        events = [(k, x) for k, x in w["events"] if x.get("effect") == key]
        mine = [(k, x) for k, x in w["events"]]
        coins = w["coins"]
        heads = sum(1 for side in coins if side == "heads")
        failed = [x for k, x in events if k == "attack_failed"]
        interrupted = any(k == "confusion_damage" for k, _ in mine) or any(x.get("reason") in ("attack_check", "confusion", "baby_rule") for x in failed)
        if interrupted:
            return found
        moves = [x for k, x in events if k == "move_opponent_energy"]
        shuffles = [x for k, x in mine if k == "shuffle"]
        matched = V116_BATON.fullmatch(text)
        if matched is not None:
            wanted = next(t for t in EnergyType if t.ja == matched.group(1))
            attached = [x for k, x in events if k == "attack_attach_energy"]
            evaded = [x["energy"] for k, x in events if k == "discard_energy" and x.get("reason") == "evaded"]
            switches = [x for k, x in events if k == "switch"]
            skipped = [x for k, x in events if k == "effect_skipped" and x.get("element") == "baton_pass"]
            targets = {x["to_pokemon_id"] for x in attached}
            if switches:
                target = switches[0]["new_active_pokemon_id"]
                if target not in w["own_bench"] or v115_type(target) not in (wanted, "unknown") or targets - {target} or len(switches) > 1:
                    found.append(f"{key} で入れ替えた控え {target}（付け替えた先 {sorted(targets)}）が、ワザの時点の自分の「{wanted.ja}」の控えの 1 匹ではない")
                if [x["energy"] for x in attached] + evaded != w["attacker_energy"] and sorted([x["energy"] for x in attached] + evaded) != sorted(w["attacker_energy"]):
                    found.append(f"{key} で付け替えた（受けずにトラッシュした）カード {[x['energy'] for x in attached]}・{evaded} が、使い手のエネルギーカード {w['attacker_energy']} のすべてではない")
            elif skipped and skipped[0].get("reason") == "no_target":
                types = {p: v115_type(p) for p in w["own_bench"]}
                if any(t is wanted for t in types.values()) or attached:
                    found.append(f"{key} で選べる控えがないとしたが、ワザの時点の自分の控え {types} に「{wanted.ja}」がいる（付け替え {len(attached)}）")
        matched = V116_BELLY.fullmatch(text)
        if matched is not None:
            placed = [x for k, x in events if k == "place_damage_counters"]
            attaches = [x for k, x in events if k == "attach_energy_from_deck"]
            none = [x for k, x in events if k in ("attach_energy_from_deck_none", "effect_skipped")]
            if len(placed) != 1 or placed[0]["pokemon_id"] != pid or placed[0]["counters"] != int(matched.group(1)):
                found.append(f"{key} で自分にのせたダメージカウンター {[(x['pokemon_id'], x['counters']) for x in placed]} が、使い手に {matched.group(1)} 個ではない")
            if not log_ended and (len(attaches) not in (0, int(matched.group(2))) or any(x["pokemon_id"] != pid for x in attaches) or not attaches and not none):
                found.append(f"{key} で山札からつけた {len(attaches)} 枚が、使い手に {matched.group(2)} 枚（つけないならそのログ）ではない")
            if not log_ended and attaches and len([x for x in shuffles if x["player"] == player]) != 1:
                found.append(f"{key} で山札からつけたあとに、山札を切ったのが 1 回ではない")
        matched = V116_CYCLE.fullmatch(text)
        if matched is not None:
            if not w["opp_bench"]:
                if coins or moves or not failed:
                    found.append(f"{key} で、相手に控えがいないのに失敗しなかった（コイン {coins}・付け替え {len(moves)}）")
            elif len(coins) > 1 or (not coins or coins[0] == "tails") and moves or len(moves) > 1 or any(
                    x["pokemon_id"] != w["opp_active"] or x["to_pokemon_id"] not in w["opp_bench"] for x in moves):
                found.append(f"{key} のコイン {coins}・付け替え {[(x['pokemon_id'], x['to_pokemon_id']) for x in moves]} が、「おもて」で相手の対戦ポケモンから控え 1 匹へではない")
        matched = V116_CONTROL.fullmatch(text)
        if matched is not None and (not coins or coins[0] == "tails" and (moves or not failed) or len(moves) > 1 or any(
                not state.printed_def(x["energy"]).is_basic_energy or x["pokemon_id"] not in w["opp_all"] or x["to_pokemon_id"] not in w["opp_all"] for x in moves)):
            found.append(f"{key} のコイン {coins}・付け替え {[(x['energy'], x['pokemon_id'], x['to_pokemon_id']) for x in moves]} が、「うら」の失敗・相手の場の基本エネルギーカード 1 枚と合わない")
        matched = V116_PRIMAL.fullmatch(text)
        if matched is not None:
            devolved = [x for k, x in events if k == "devolve"]
            if len(coins) > 1 or (not coins or coins[0] == "tails") and devolved or len(devolved) > 1 or any(
                    x["player"] != 1 - player or x["destination"] != "deck" or len(x["removed"]) != 1 or x["pokemon_id"] not in w["opp_all"] for x in devolved):
                found.append(f"{key} のコイン {coins}・退化 {[(x['pokemon_id'], x['removed'], x['destination']) for x in devolved]} が、「おもて」で相手の進化ポケモンの 1 枚を相手の山札にではない")
            if not log_ended and len([x for x in shuffles if x["player"] == 1 - player]) != len(devolved):
                found.append(f"{key} で相手の山札にもどした {len(devolved)} 回と、相手の山札を切った回数が違う")
        matched = V116_CALL_BACK.fullmatch(text)
        if matched is not None:
            benched = [x for k, x in events if k == "bench_from_discard"]
            full = len(w["opp_bench"]) >= bench_limit_now()
            if full and (benched or not failed or failed[0].get("reason") != "opponent_bench_full"):
                found.append(f"{key} で、相手のベンチに空きがないのに失敗しなかった（出したカード {[x['card'] for x in benched]}）")
            if len(benched) > 1 or any(x["player"] != 1 - player or x.get("counters") != int(matched.group(1)) for x in benched):
                found.append(f"{key} で出したカード {[(x['card'], x['player'], x.get('counters')) for x in benched]} が、相手のベンチにカウンター {matched.group(1)} 個の 1 枚ではない")
        matched = V116_SURROUND.fullmatch(text)
        if matched is not None:
            slept = [x for k, x in events if k == "special_condition" and x["condition"] == "sleep"]
            locked = [x for k, x in events if k == "persistent_effect_added" and x["persistent_effect"] == CannotRetreat.kind]
            if len(coins) > 1 or not coins and (slept or locked) or coins == ["heads"] and locked or coins == ["tails"] and slept or any(
                    x["pokemon_id"] != w["opp_active"] for x in slept + locked):
                found.append(f"{key} のコイン {coins} と、ねむり {len(slept)}・にげられない効果 {len(locked)} が合わない（「おもて」はねむり、「うら」はにげられない効果だけ）")
        matched = V116_REGENERATE.fullmatch(text)
        if matched is not None:
            devolved = [x for k, x in events if k == "devolve"]
            discarded = [x["energy"] for k, x in events if k == "discard_energy"]
            healed = [x for k, x in events if k == "remove_all_damage_counters"]
            if len(devolved) > 1 or any(x["pokemon_id"] != pid or x["destination"] != "discard" or not (
                    state.printed_def(x["to_card"]).is_basic_pokemon or state.printed_def(x["to_card"]).is_baby_pokemon) for x in devolved):
                found.append(f"{key} の退化 {[(x['pokemon_id'], x['to_card'], x['destination']) for x in devolved]} が、使い手をたねポケモンにもどしてトラッシュではない")
            if not log_ended and sorted(discarded) != sorted(w["attacker_energy"]):
                found.append(f"{key} でトラッシュしたカード {discarded} が、使い手のエネルギーカード {w['attacker_energy']} のすべてではない")
            if w["attacker_damage"] and (len(healed) != 1 or healed[0]["pokemon_id"] != pid):
                found.append(f"{key} で使い手のダメージカウンター（{w['attacker_damage']}）をすべてとりのぞいたログが 1 つではない")
        matched = V116_RECYCLE.fullmatch(text)
        if matched is not None:
            recovered = [uid for k, x in events if k == "recover_energy" for uid in x["cards"]]
            if len(recovered) > 1 or any(not state.printed_def(uid).is_special_energy or owner.get(uid) != player for uid in recovered):
                found.append(f"{key} で手札に加えたカード {recovered} が、自分のトラッシュの特殊エネルギーカード 1 枚ではない")
        matched = V116_TWISTER.fullmatch(text)
        if matched is not None:
            returned = [x for k, x in events if k == "attached_cards_to_hand"]
            if len(returned) > 1 or returned and coins != ["heads"] or any(x["pokemon_id"] != w["opp_active"] for x in returned):
                found.append(f"{key} のコイン {coins} と、手札にもどしたログ {len(returned)} が合わない（「おもて」のとき、相手の対戦ポケモンについているカード）")
            for x in returned:
                if sorted(x["energy"]) != sorted(w["opp_active_energy"]):
                    found.append(f"{key} で手札にもどしたエネルギーカード {x['energy']} が、相手の対戦ポケモンのエネルギーカード {w['opp_active_energy']} のすべてではない")
        matched = V116_TRANS.fullmatch(text)
        if matched is not None:
            discarded = [x["energy"] for k, x in events if k == "discard_energy"]
            healed = [x for k, x in events if k == "attack_heal"]
            placed = [x for k, x in events if k == "place_damage_counters"]
            if sorted(discarded) != sorted(w["attacker_energy"]):
                found.append(f"{key} でトラッシュしたカード {discarded} が、使い手のエネルギーカード {w['attacker_energy']} のすべてではない")
            counters = w["attacker_damage"] // state.rules.damage_per_counter
            if not log_ended and counters and (len(healed) != 1 or healed[0]["pokemon_id"] != pid or healed[0]["counters"] != counters or len(placed) != 1
                                               or placed[0]["pokemon_id"] != w["opp_active"] or placed[0]["counters"] != counters):
                found.append(f"{key} でのせかえた数（とりのぞく {[(x['pokemon_id'], x['counters']) for x in healed]}・のせる {[(x['pokemon_id'], x['counters']) for x in placed]}）が、"
                             f"使い手のダメージカウンターすべて（{counters}）を相手の対戦ポケモンにではない")
        matched = V116_CROSS.fullmatch(text)
        if matched is not None:
            confused = [x for k, x in events if k == "special_condition" and x["condition"] == "confusion"]
            damages = [x for k, x in events if k == "damage" and not x.get("retaliation")]
            if len(coins) != int(matched.group(1)) or confused and heads < int(matched.group(3)) or any(
                    x.get("steps") and x["steps"][0][1] != heads * int(matched.group(2)) for x in damages):
                found.append(f"{key} のコイン {coins} と、基本となるダメージ {[x.get('steps', ((None, None),))[0][1] for x in damages]}・こんらん {len(confused)} が合わない")
        return found

    def v114_problems(e: dict) -> list[str]:
        """v0.114: ベイビィポケモンのルール（GR-2000-P314-BABY-RULE・CR-BABY-RULE-COIN・CR-BABY-RULE-COIN-STEP）を、エンジンの判定を読まずにログから組み立てた場で確かめる。

        - ワザの宣言（``attack``）の時点で、相手のバトル場のポケモン（ログから組み立てた ``active_of``・``top``）のいちばん上のカードがベイビィポケモンカード（うらのカードでない）なら、
          そのワザで、ワザの要素のログ（ダメージ・説明のコイン・効果）より前に、ワザを使ったプレイヤーのコイン（``coin_flip`` の ``source`` が ``baby_rule``）が 1 枚あり、すぐあとに
          同じ面の ``baby_rule_coin``（そのベイビィ・使ったポケモン）がある。ベイビィでなければ、そのワザにこのコインはない
        - 「うら」なら、すぐあとに ``attack_failed``（``reason`` が ``baby_rule``）があり、そのあと番の終わりまで、そのワザのダメージ・説明のコイン・効果のログはない"""
        nonlocal v114_due
        kind = e["kind"]
        found: list[str] = []
        due = v114_due
        if kind in ("attack", "turn_end", "game_end", "halted") and due is not None and due["stage"] == "coin":
            found.append(f"{due['turn']} 番のワザ（ポケモン {due['pokemon_id']}）で、相手のバトル場のベイビィポケモン {due['baby']} のルールのコインがない")
        if kind in ("attack", "turn_end", "game_end", "halted"):
            v114_due = due = None
        if kind == "attack":
            defender = active_of.get(1 - e["player"])
            card = top.get(defender) if defender is not None else None
            # v0.124: 変身して同じカードとしてあつかうベイビィポケモンも、ベイビィポケモンのルールの対象（BX1 の中心。今の姿 form_def で見る。ログの baby は場のいちばん上のカード）
            if card is not None and defender not in face_down_pids and form_def(defender).is_baby_pokemon:
                v114_due = {"stage": "coin", "turn": e["turn"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "baby": defender, "baby_card": card}
            else:
                v114_due = {"stage": "none", "turn": e["turn"]}
            return found
        if due is None:
            return found
        if kind == "convention_applied" and e.get("convention") in TR41_RULES and due["stage"] in ("coin", "none"):
            # v0.291（TR41）: 変わり身の術の入れ替えをコインの前に聞いた。すぐあとの入れ替えで出たポケモンで、ルールのコインがあるかを決め直す
            due["ninja_first"] = True
            return found
        if due.pop("ninja_first", False) and kind == "ninja_trick" and due["stage"] in ("coin", "none"):
            new = e.get("new_pokemon_id")
            card = top.get(new)
            if card is not None and new not in face_down_pids and form_def(new).is_baby_pokemon:
                due.update(stage="coin", baby=new, baby_card=card)
            else:
                due.update(stage="none")
                for k in ("baby", "baby_card"):
                    due.pop(k, None)
            return found
        if kind == "coin_flip" and e.get("source") == "baby_rule":
            if due["stage"] != "coin" or e["player"] != due["player"] or e.get("pokemon_id") != due["baby"]:
                found.append(f"{e['turn']} 番のベイビィポケモンのルールのコインが、相手のバトル場のベイビィポケモンへのワザの宣言のあとの 1 枚ではない")
            due.update(stage="result", result=e["result"])
        elif kind == "baby_rule_coin":
            if due.get("stage") != "result" or e["heads"] != (due.get("result") == "heads") or e["baby_pokemon_id"] != due["baby"] or e["baby"] != due["baby_card"] \
                    or e["pokemon_id"] != due["pokemon_id"]:
                found.append(f"{e['turn']} 番の baby_rule_coin が、直前のルールのコイン・相手のバトル場のベイビィポケモン・ワザを使ったポケモンと合わない")
            due.update(stage="failed" if not e["heads"] else "done")
        elif due["stage"] == "coin" and (kind in ("damage", "confusion_check", "attack_check", "copy_attack", "special_condition")
                                         or (kind == "coin_flip" and e.get("source") in ("attack", "confusion", "attack_check", "stadium"))):
            found.append(f"{e['turn']} 番のワザの要素（{kind}）が、相手のバトル場のベイビィポケモンのルールのコインより前にある")
            due["stage"] = "done"
        elif due["stage"] == "failed":
            if kind != "attack_failed" or e.get("reason") != "baby_rule":
                found.append(f"{e['turn']} 番のベイビィポケモンのルールのコインの「うら」のすぐあとが、ワザの失敗（baby_rule）ではない（{kind}）")
            due["stage"] = "after_failure"
        elif due["stage"] == "after_failure" and (kind in ("damage", "special_condition", "place_damage_counters", "copy_attack")
                                                  or (kind == "coin_flip" and e.get("source") == "attack")):
            found.append(f"{e['turn']} 番のルールのコインで失敗したワザのあとに、そのワザの処理（{kind}）がある")
        elif due["stage"] == "none" and kind == "coin_flip" and e.get("source") == "baby_rule":
            found.append(f"{e['turn']} 番の相手のバトル場がベイビィポケモンでないワザに、ベイビィポケモンのルールのコインがある")
        return found

    def v113_problems(e: dict) -> list[str]:
        """v0.113: 可変枚数のコインと、山札の検索・つける・場全体のトラッシュのワザを、エンジンの登録・計算を読まずに確かめる（処理したワザの印刷の文面と、ログから組み立てた場・コイン・
        カードの動き・ダメージの基本となるダメージから）。ESPのやり直しは、やり直した結果だけを使う（``esp_redo`` の前の同じ枚数の最初の結果を除く）。

        - みんなでおどる: コインの枚数がお互いの場のポケモンの数。見せて手札に加えたカード（``reveal_from_deck``）は「おもて」の数以下で、自分の山札の基本エネルギーカード。山札を 1 回切る
        - ゆうでん: 目安のダメージのあとに、決まった枚数のコイン。つけたカード（``attach_energy_from_deck``・受けなかった ``deck_energy_evaded``）は「おもて」の数ちょうど（つけない理由
          ``no_candidates``・``no_target``・``no_heads`` のときは 0）で、その色の基本エネルギーカード。つけた先は自分の場のポケモン（色マーカー・色を変えた記録のないものは印刷のタイプが
          その色）。山札を 1 回切る
        - ギガボルト: ダメージの前に 1 枚。「おもて」なら基本となるダメージは目安 + 追加でマヒなし、「うら」なら目安でマヒにする（相手が HP 以上・受けないなら与えないことがある）
        - なかまをよぶ: ベンチに空きがなければワザの失敗（``bench_full``）で、出さない・切らない。空きがあれば、出したのは名前の合うたねポケモン 1 枚か、出さない（``bench_from_deck_none``）。
          どちらも 1 回切る
        - むれでつつく: コインの枚数が自分のベンチの名前の合うポケモンの数（うらのカードがあれば確かめない）。基本となるダメージは目安 + 「おもて」の数 × N
        - ダークフレイム: ダメージの前に使い手から「X」の基本エネルギーカード 1 枚をトラッシュ（できなければ ``attack_failed`` の ``discard`` で、ダメージもつけるのもない）。つけたカードは
          ダメージのあとで、自分のトラッシュの「Y」エネルギーカード 1 枚まで。基本となるダメージは目安
        - くろいキバ（同じ書き方の既存のワザも）: コインの枚数が使い手の「X」エネルギーの個数。基本となるダメージは目安 + 「おもて」の数 × N
        - ファイヤーラッシュ: トラッシュしたカードは自分の場のポケモンの「X」の基本エネルギーカードで、そのあとのコインの枚数がその枚数。基本となるダメージは「おもて」の数 × N
        - だいぎゃくてん？: コインの枚数がお互いの場のポケモンの数。相手への基本となるダメージは「おもて」の数 × N、そのあとの自分への基本となるダメージは「うら」の数 × M"""
        nonlocal v113_window
        found: list[str] = []
        kind = e["kind"]
        w = v113_window
        if kind in ("attack", "turn_end", "game_end", "halted") and w is not None:
            found += v113_close(w, log_ended=kind in ("game_end", "halted"))
            v113_window = w = None
        if kind == "attack":
            v113_window = w = {"key": attack_window["effect"], "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "events": [], "coins": [],
                               "interrupted": False}
            v113_snapshot(w)
            return found
        if w is None:
            return found
        if kind == "copy_attack":
            w.update(key=e["copied"], coins=[], events=[])  # 相手のワザとして使うワザ（ちょうのうりょくなど）自身のコイン・ログは数えない
            v113_snapshot(w)
        elif kind in ("confusion_damage",) or (kind == "attack_failed" and e.get("reason") in ("attack_check", "confusion", "baby_rule")):  # v0.114: baby_rule
            w["interrupted"] = True
        elif kind == "coin_flip" and e.get("source") == "attack" and e.get("effect") == w["key"]:
            w["coins"].append(e["result"])
            w["events"].append(("coin", e["result"]))
        elif kind == "esp_redo" and e.get("effect") == w["key"]:
            count = len(e["original"])
            if w["coins"][-2 * count:-count] != list(e["original"]) or w["coins"][-count:] != list(e["redone"]):
                found.append(f"{e['turn']} 番の {w['key']} のESPのやり直し {e['original']} → {e['redone']} が、そのワザのコインと合わない")
            del w["coins"][-2 * count:-count]
        else:
            w["events"].append((kind, e))
        return found

    def v113_close(w: dict, *, log_ended: bool) -> list[str]:
        """v0.113: 1 つのワザの確かめ（ワザの終わり・番の終わりで）。"""
        found: list[str] = []
        if w["interrupted"]:
            return found
        key, player, text = w["key"], w["player"], v111_printed_text(w["key"]) or ""
        heads = sum(1 for side in w["coins"] if side == "heads")
        tails = len(w["coins"]) - heads
        events = w["events"]
        damages = [(i, x) for i, (k, x) in enumerate(events) if k == "damage" and not x.get("retaliation")]
        opponent = [x for _, x in damages if (x.get("target") or "opponent_active") == "opponent_active"]
        own = [x for _, x in damages if x.get("target") == "self"]
        first_coin = next((i for i, (k, _) in enumerate(events) if k == "coin"), None)
        shuffles = [x for k, x in events if k == "shuffle" and x["player"] == player]
        kinds_seen = [k for k, _ in events]
        failed = [x.get("reason") for k, x in events if k == "attack_failed"]

        def base(x):
            return x["steps"][0][1] if x.get("steps") else None

        printed = None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        if definition is not None and 0 <= index < len(definition.attacks):
            printed = definition.attacks[index].damage
        if text == V113_SQUAREDANCE_TEXT:
            revealed = [x["card"] for k, x in events if k == "reveal_from_deck" and x["player"] == player]
            if len(w["coins"]) != w["field"]:
                found.append(f"{key} のコイン {len(w['coins'])} 枚が、ログから組み立てたお互いの場のポケモンの数 {w['field']} と違う")
            if len(revealed) > heads or any(not state.printed_def(uid).is_basic_energy or owner.get(uid) != player for uid in revealed):
                found.append(f"{key} で見せて手札に加えたカード {revealed} が、「おもて」の数 {heads} 以下の自分の基本エネルギーカードではない")
            if not log_ended and len(shuffles) != 1:
                found.append(f"{key} で山札を切った回数 {len(shuffles)} が 1 回ではない")
        matched = V113_ATTRACT.fullmatch(text)
        if matched is not None:
            color = next(t for t in EnergyType if t.ja == matched.group(2))
            attached = [(x["pokemon_id"], x["card"]) for k, x in events if k in ("attach_energy_from_deck", "deck_energy_evaded") and x["player"] == player]
            reasons = [x["reason"] for k, x in events if k == "attach_energy_from_deck_none"]
            # v0.300（docs/audit-prevented-guide-damage-v0.300.md）: 目安のダメージの処理は、相手のバトルポケモンへのダメージ（damage）か、それを防いだ・受けなかった出来事
            # （damage_prevented・ダメージの attack_evaded）。どれかが 1 つ、コインより前にある（直す前は damage だけを数え、防がれた場面を指摘した）
            guide = [i for i, (k, x) in enumerate(events)
                     if ((k == "damage" and not x.get("retaliation")) or k == "damage_prevented" or (k == "attack_evaded" and x.get("element") == "damage"))
                     and (x.get("target") or "opponent_active") == "opponent_active"]
            if len(guide) != 1 or first_coin is not None and guide[0] > first_coin:
                found.append(f"{key} で、目安のダメージがコインの前にない")
            if reasons == ["no_target"]:
                if w["coins"]:
                    found.append(f"{key} で、つけられるポケモンがいないのにコインを投げた")
            elif len(w["coins"]) != int(matched.group(1)):
                found.append(f"{key} のコイン {len(w['coins'])} 枚が、説明の {matched.group(1)} 枚と違う")
            expected = 0 if reasons and reasons[0] in ("no_candidates", "no_target", "no_heads") else heads
            short = _stated_short_processed(events, key, player, heads)  # v0.316: 山札に足りず、続行規約であるだけをつけた
            expected = expected if short is None else short
            if not log_ended and (len(attached) != expected or (reasons == ["no_heads"] and heads)):
                found.append(f"{key} でつけたカード {len(attached)} 枚（理由 {reasons}）が、「おもて」の数 {heads} と合わない")
            for pid, uid in attached:
                definition = state.printed_def(uid)
                if not (definition.is_basic_energy and definition.provides is color) or owner.get(uid) != player or pokemon_owner.get(pid) != player:
                    found.append(f"{key} でつけたカード {uid}・つけた先 {pid} が、自分の山札の「{color.ja}」の基本エネルギーカード・自分の場のポケモンではない")
                elif pid in top and pid not in shifts and not any(m["marker"] == "color" for m in marks.get(pid, [])) and pid not in face_down_pids \
                        and state.in_play_def(top[pid]).pokemon_type is not color:
                    found.append(f"{key} でつけた先 {pid} が「{color.ja}」ポケモンではない")
            if not log_ended and len(shuffles) != 1:
                found.append(f"{key} で山札を切った回数 {len(shuffles)} が 1 回ではない")
        matched = V113_COIN_BONUS_ELSE_PARALYZE.fullmatch(text)
        if matched is not None and opponent:
            paralyzed = [x for k, x in events if k == "special_condition" and x.get("condition") == "paralysis" and x.get("effect") == key]
            if len(w["coins"]) != 1 or first_coin is None or first_coin > damages[0][0]:
                found.append(f"{key} のコインが、ダメージの前の 1 枚ではない（{w['coins']}）")
            elif w["coins"][0] == "heads" and (base(opponent[0]) != printed + int(matched.group(1)) or paralyzed):
                found.append(f"{key} の「おもて」で、基本となるダメージ {base(opponent[0])} が目安 + {matched.group(1)} でない・マヒにした")
            elif w["coins"][0] == "tails" and base(opponent[0]) != printed:
                found.append(f"{key} の「うら」で、基本となるダメージ {base(opponent[0])} が目安 {printed} でない")
        matched = V113_CALL_OR_FAIL.fullmatch(text)
        if matched is not None:
            benched = [x["card"] for k, x in events if k == "bench_from_deck" and x["player"] == player]
            if w["bench_full"]:
                if failed != ["bench_full"] or benched or shuffles:
                    found.append(f"{key} で、ベンチに空きがないのにワザの失敗（bench_full）でない・出した・切った（{failed}・{benched}・{len(shuffles)}）")
            elif failed or len(benched) + kinds_seen.count("bench_from_deck_none") != 1 or any(
                    # v0.114: 説明の「ベイビィポケモン」（いっしょにあそぼ）は名前ではなく、ベイビィポケモンのカード
                    not state.printed_def(uid).is_baby_pokemon if matched.group(1) == "ベイビィポケモン"
                    else state.printed_def(uid).name_ja != matched.group(1) or not state.printed_def(uid).is_basic_pokemon for uid in benched) or (not log_ended and len(shuffles) != 1):
                found.append(f"{key} で出したカード {benched}（失敗 {failed}・切った回数 {len(shuffles)}）が、名前の合うたねポケモン 1 枚か出さないではない")
        matched = V113_BENCH_NAMED_COINS.fullmatch(text)
        if matched is not None and opponent and not any(p in face_down_pids for p in w["bench"]):
            named = sum(1 for p in w["bench"] if p in top and state.in_play_def(disguised.get(p, top[p])).name_ja == matched.group(1))
            if len(w["coins"]) != named or base(opponent[0]) != printed + heads * int(matched.group(2)):
                found.append(f"{key} のコイン {len(w['coins'])} 枚・基本となるダメージ {base(opponent[0])} が、自分のベンチの「{matched.group(1)}」{named} 匹・「おもて」の数 {heads} と合わない")
        matched = V113_DISCARD_THEN_ATTACH.fullmatch(text)
        if matched is not None:
            color, attach = (next(t for t in EnergyType if t.ja == matched.group(i)) for i in (1, 2))
            discarded = [(i, x) for i, (k, x) in enumerate(events) if k == "discard_energy"]
            attached = [(i, x) for i, (k, x) in enumerate(events) if k == "attach_energy_from_discard"]
            if failed == ["discard"]:
                if discarded or damages or attached or any(state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is color for uid in w["attacker_energy"]):
                    found.append(f"{key} でトラッシュできずに失敗したのに、使い手に「{color.ja}」の基本エネルギーカードがある・ダメージ・つけたカードがある")
            elif not log_ended:
                if len(discarded) != 1 or not damages or discarded[0][0] > damages[0][0] or discarded[0][1]["pokemon_id"] != w["pokemon_id"] or not (
                        state.printed_def(discarded[0][1]["energy"]).is_basic_energy and state.printed_def(discarded[0][1]["energy"]).provides is color):
                    found.append(f"{key} のトラッシュ {[x['energy'] for _, x in discarded]} が、ダメージの前に使い手の「{color.ja}」の基本エネルギーカード 1 枚ではない")
                if opponent and base(opponent[0]) != printed:
                    found.append(f"{key} の基本となるダメージ {base(opponent[0])} が目安 {printed} ではない")
                cards = [uid for _, x in attached for uid in x["cards"]]
                if len(cards) > 1 or any(not v113_typed_card(uid, attach) or owner.get(uid) != player for uid in cards) or (attached and damages and attached[0][0] < damages[-1][0]):
                    found.append(f"{key} でつけたカード {cards} が、ダメージのあとの自分のトラッシュの「{attach.ja}」エネルギーカード 1 枚までではない")
        matched = V113_OWN_TYPED_COINS_BONUS.fullmatch(text)
        if matched is not None and opponent:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            units = v113_units(w["attacker_energy"], color)
            if len(w["coins"]) != units or base(opponent[0]) != printed + heads * int(matched.group(2)):
                found.append(f"{key} のコイン {len(w['coins'])} 枚・基本となるダメージ {base(opponent[0])} が、使い手の「{color.ja}」エネルギーの個数 {units}・「おもて」の数 {heads} と合わない")
        matched = V113_FIELD_DISCARD_COINS.fullmatch(text)
        if matched is not None and not log_ended:
            color = next(t for t in EnergyType if t.ja == matched.group(1))
            discarded = [x for k, x in events if k == "discard_energy"]
            if any(pokemon_owner.get(x["pokemon_id"]) != player or x["energy"] not in w["energy_of"].get(x["pokemon_id"], ()) or not (
                    state.printed_def(x["energy"]).is_basic_energy and state.printed_def(x["energy"]).provides is color) for x in discarded):
                found.append(f"{key} でトラッシュしたカード {[x['energy'] for x in discarded]} が、自分の場のポケモンの「{color.ja}」の基本エネルギーカードではない")
            if len(w["coins"]) != len(discarded) or (opponent and base(opponent[0]) != heads * int(matched.group(2))):
                found.append(f"{key} のコイン {len(w['coins'])} 枚・基本となるダメージ {[base(x) for x in opponent]} が、トラッシュした {len(discarded)} 枚・「おもて」の数 {heads} と合わない")
        matched = V113_FIELD_COINS_HEADS_TAILS.fullmatch(text)
        if matched is not None and not log_ended:
            if len(w["coins"]) != w["field"]:
                found.append(f"{key} のコイン {len(w['coins'])} 枚が、ログから組み立てたお互いの場のポケモンの数 {w['field']} と違う")
            if opponent and base(opponent[0]) != heads * int(matched.group(1)):
                found.append(f"{key} の相手への基本となるダメージ {base(opponent[0])} が「おもて」の数 {heads} × {matched.group(1)} と違う")
            order = [x.get("target") or "opponent_active" for _, x in damages]
            if len(own) != 1 or base(own[0]) != tails * int(matched.group(2)) or (opponent and order.index("self") < order.index("opponent_active")):
                found.append(f"{key} の自分への基本となるダメージ {[base(x) for x in own]} が、相手へのダメージのあとの「うら」の数 {tails} × {matched.group(2)} 1 回ではない")
        return found

    def v111_printed_text(key: str | None) -> str | None:
        """v0.111: ワザ ``key`` の印刷の文面（読めなければ None。エンジンの登録を読まない）。"""
        if key is None:
            return None
        card_id, index = _attack_key(key)
        definition = state.definitions.get(card_id)
        return definition.attacks[index].text_ja if definition is not None and 0 <= index < len(definition.attacks) else None

    def v101_problems(e: dict) -> list[str]:
        """v0.101: ［KEEP］でなくなったトラッシュの効果（``energy_discard_voided``）が、ログから組み立てた場ではたらく［KEEP］の持ち主の場の「アンノーン」への、相手が使った
        ワザ・特殊能力・トレーナーの効果のものであることと、その場合に相手の効果でトラッシュしたログ（ワザ・トレーナー・［だつりょくえき］・つけかえで受けずにトラッシュ）が
        ないことを確かめる。"""
        found: list[str] = []
        kind = e["kind"]
        if kind == "energy_discard_voided":
            pid, owner = e["pokemon_id"], e["player"]
            holders = keep_holders(owner)
            if pokemon_owner.get(pid) != owner or e["by_player"] != 1 - owner or e["cause"] not in ("attack", "power", "trainer"):
                found.append(f"{e['turn']} 番の［KEEP］でなくなった効果（ポケモン {pid}）が、持ち主の相手が使ったワザ・特殊能力・トレーナーの効果ではない")
            elif pid in face_down_pids or form_def(pid).name_group != "アンノーン":
                found.append(f"{e['turn']} 番の［KEEP］でなくなった効果（ポケモン {pid}）の対象が、今の姿が「アンノーン」のポケモンではない")
            elif holders is not None and [source[0] for source in e["powers"]] != holders:
                found.append(f"{e['turn']} 番の［KEEP］でなくなった効果の力 {e['powers']} が、ログから組み立てた持ち主の場のはたらく［KEEP］ {holders} と違う")
            if pid not in in_play or tuple(e["energy"]) == ():
                found.append(f"{e['turn']} 番の［KEEP］でなくなった効果（ポケモン {pid}）に、トラッシュされずに残るエネルギーカードがない")
            return found
        if kind == "discard_attached_energy":
            pid, by = e["pokemon_id"], e["attacker"]
        elif kind == "trainer_discard_energy":
            pid, by = e["pokemon_id"], e["user"]
        elif kind == "energy_drain_discard":
            pid, by = e["attacker_pokemon_id"], e["player"]
        elif kind == "move_opponent_energy" and e["result"] == "evaded":
            pid, by = e["pokemon_id"], e["attacker"]
        else:
            return found
        owner = pokemon_owner.get(pid)
        if owner is None or by == owner or pid in face_down_pids:
            return found
        holders = keep_holders(owner)
        if holders and form_def(pid).name_group == "アンノーン":
            found.append(f"{e['turn']} 番に、はたらく［KEEP］ {holders} のある場の「アンノーン」（ポケモン {pid}）のエネルギーカードを、相手の効果でトラッシュした（{kind}）")
        return found

    def window_damaged(window: dict) -> bool:
        """今のワザ（attack_window）に、すでにダメージの要素（damage・damage_prevented・ダメージの attack_evaded）があったか（v0.42）。"""
        return bool(window.get("any_damage"))

    face_down_pids: set[int] = set()  # v0.67: ログから組み立てた、うらのカードの場のポケモン

    def in_play_now(uid: int) -> bool:
        """v0.137: カード ``uid`` が今、場のポケモンのカード（いちばん上・重なり）か。``ids`` は場をはなれても消さないので（場の番号の記録）、``uid in ids`` は「一度でも場に出た」
        になる。場から山札にもどしたカードを、あとで山札から出す（山札にもどすワザのあとの［INCREASE］など）ときに、場にあると読み違えないため。"""
        return ids.get(uid) in in_play

    def enter(uid: int) -> None:
        nonlocal next_id
        v100_entered[next_id] = current_turn  # v0.100
        if current_turn >= 1 and turn_player is not None and owner[uid] != turn_player:
            v100_field.setdefault((current_turn, owner[uid]), set()).add(uid)  # v0.100: 番でないプレイヤーのポケモンがその番に場に出た（ポケモンの笛など）
        ids[uid] = next_id
        energy[next_id] = []
        in_play.add(next_id)
        pokemon_owner[next_id] = owner[uid]
        top[next_id] = uid
        next_id += 1

    def from_hand(e: dict, player: int, uid: int) -> None:
        """手札から出たカード（v0.6）。ログから組み立てた手札になければ報告する。"""
        if uid in hand[player]:
            hand[player].remove(uid)
        else:
            problems.append(f"{e['turn']} 番の {e['kind']} のカード {uid} が、ログから組み立てたプレイヤー {player} の手札にない")

    def leave_locks_of(pid: int, turn: int) -> list[dict]:
        """v0.93: ログから組み立てた、ポケモン ``pid`` が番 ``turn`` に受けている、はたらいている「バトル場をはなれられない」効果（期間の中。くいつくは発生源がバトル場にいて、
        はなれた印がない）。``pid`` がバトル場にいなければ空。"""
        if pid is None or active_of.get(pokemon_owner.get(pid)) != pid:
            return []
        return [info for (effect_pid, _, _), info in alive.items()
                if effect_pid == pid and info["kind"] == PeriodLeaveLock.kind and info["active_turn"] <= turn <= info["until"]
                and (not info["while_source_active"] or (not info.get("source_left") and active_of.get(info["source_player"]) == info["source_pokemon"]
                                                         and info["source_pokemon"] in in_play))]

    def leaving_pokemon(e: dict) -> int | None:
        """v0.93: ログ ``e`` でバトル場からはなれる場のポケモンの番号（バトル場からでなければ None。``LEAVE_EVENTS``）。"""
        kind = e["kind"]
        if kind == "retreat":
            pid = ids.get(e["old_active"])
        elif kind in ("switch", "forced_switch", "trainer_hand_to_active"):
            pid = e.get("old_active_pokemon_id")
        elif kind in LEAVE_EVENTS:
            pid = e.get("pokemon_id")
        else:
            return None
        return pid if pid is not None and active_of.get(pokemon_owner.get(pid)) == pid else None

    # v0.130: カードの持ち主は、対戦開始時の持ち主（デッキリストの並びの uid の付け方から求める。エンジンの所有者の値を読まない）から始め、交換のログ（cards_exchanged）で組み立て直す
    initial_owner = initial_owners(state)
    owner = dict(initial_owner)
    turn_now = 0  # v0.46: 今処理しているイベントの番（continuous_expected が持続する効果のはたらく番を見る）
    declared = None  # 直前の特殊能力の宣言（番・プレイヤー・ポケモン）。移動のログはその直後に続く（v0.5）
    vanish_pending = None  # v0.98: ［VANISH］でついているカードをトラッシュしたポケモン（(特殊能力, 場のポケモンの番号)。すぐあとに手札にもどす）
    last_damage = None  # v0.65: 直前のログ damage（［ベンチガード］の確かめ）
    duel_winner = {}  # v0.66: カスミの勝負のカード → 直前のじゃんけん（duel_janken）で勝ったプレイヤー（あいこなら None）
    for e in log:
        kind = e["kind"]
        turn_now = e["turn"]
        if kind == "damage":
            last_damage = e
        # v0.124: ［すごいへんしん］の記録と、処理のあいだ固定した変身の姿（処理のはじめのログで固定し直し、V124_FORM_RELEASES で解除する）
        for pid in list(super_of):
            if pid not in in_play:
                super_of.pop(pid)
                super_left.discard(pid)
            elif not is_active(pid):
                super_left.add(pid)
        form_start = (kind in ("attack", "stadium_used")
                  or (kind == "pokemon_power" and not ({"entry", "forced", "trigger", "on_retreat"} & set(e)))
                  or (kind == "play_trainer" and "via" not in e and e["player"] == turn_player))
        if form_start or kind in V124_FORM_RELEASES:
            frozen_forms = None
        if form_start:
            frozen_forms = {pid: live_copy(pid) for pid in in_play if pid not in disguised and transform_holder(pid)}
        if kind == "super_transform":
            super_of[e["pokemon_id"]] = (e["source_pokemon_id"], e["card"])
            super_left.discard(e["pokemon_id"])
        elif kind == "super_transform_reverted":
            super_of.pop(e["pokemon_id"], None)
            super_left.discard(e["pokemon_id"])
        if each_due is not None:
            # v0.96: ［LAUGH］・［TELL］の 2 回目は 1 回目のすぐあと（同じ特殊能力・逆のプレイヤー）
            due, each_due = each_due, None
            if kind != due["kind"] or e.get("power") != due["power"] or (e["player"], e.get("shuffled_by"), e.get("owner")) != (
                    1 - due["player"], 1 - due["shuffled_by"] if kind == "shuffle" else None, 1 - due["owner"] if kind == "look_at_hand" else None):
                problems.append(f"{due['turn']} 番の {due['power']} の 1 回目の {due['kind']} のすぐあとに、相手の 2 回目がない（{kind}）")
        elif kind == "shuffle" and "shuffled_by" in e:
            # v0.96: ［LAUGH］。1 回目は使ったプレイヤー（番のプレイヤー）が相手の山札を切る。すぐあとの 2 回目は相手が、使ったプレイヤーの山札を切る（each_due）
            if not isinstance(_power_effect(state, e.get("power")), E.CoinEachPlayerShufflesOpponentDeck) or e["shuffled_by"] != turn_player                     or e["player"] != 1 - turn_player:
                problems.append(f"{e['turn']} 番に山札の持ち主でないプレイヤー {e['shuffled_by']} が切った山札（プレイヤー {e['player']}）が、［LAUGH］の 1 回目ではない")
            each_due = e
        if kind == "duel_janken":
            # v0.66: カスミの勝負のじゃんけん。使っている最中のそのカードで、両方の手と勝ったプレイヤー（あいこなら None）が手の組と合う
            from kyuura_engine.effects import JANKEN_HANDS, janken_winner
            result = janken_winner(*(JANKEN_HANDS.index(h) for h in e["hands"]))
            expected = None if result is None else (e["player"] if result == 0 else e["opponent"])
            if not isinstance(_trainer_effect_of(state, e["trainer_card"]), RockPaperScissorsRefreshHand) or e["winner"] != expected \
                    or e["opponent"] != 1 - e["player"]:
                problems.append(f"{e['turn']} 番のカスミの勝負のじゃんけん {e['hands']} の勝ち負け {e['winner']} が、手の組と合わない")
            duel_winner[e["trainer_card"]] = e["winner"]
        if kind == "color_effect_added" and e["color_effect"] == "pokemon_type":
            # v0.88: ［せんすい］の色の記録（番の終わり・ねむり・マヒ・こんらん・対象がいなくなったログ color_effect_removed で消える）
            color_types[e["target"]] = {"color": EnergyType(e["color"]), "source_card": e["source_card"], "power_index": int(e["power"].rpartition("@power")[2])}
        elif kind == "color_effect_removed" and e["color_effect"] == "pokemon_type":
            color_types.pop(e["target"], None)
        problems.extend(marker_event_problems(e))  # v0.90
        # v0.93（docs/active-leave-locks-v0.93.md 11 章）: 「バトル場をはなれられない」効果を受けたポケモンは、きぜつ（例外を書いた効果）のほかではバトル場をはなれない。起こらなかった
        # 部分のログ（leave_prevented）は、はたらいている効果を受けたバトル場のポケモンのもの。くいつくの発生源がはなれた印は、発生源がバトル場をはなれたあと
        leaving = leaving_pokemon(e)
        if leaving is not None and leave_locks_of(leaving, e["turn"]):
            problems.append(f"{e['turn']} 番に、バトル場をはなれられないポケモン {leaving} がバトル場をはなれた（{kind}）")
        if kind == "knock_out":
            knocked_pid = ids.get(e["pokemon"])
            if any(not info.get("knockout_exception") for info in leave_locks_of(knocked_pid, e["turn"])):
                problems.append(f"{e['turn']} 番に、きぜつの例外を書いていないバトル場をはなれられない効果を受けたポケモン {knocked_pid} がきぜつした（AL1 で止めるはず）")
        if kind == "leave_prevented" and (e["cause"] not in LEAVE_CAUSES or not leave_locks_of(e["pokemon_id"], e["turn"])
                                          or pokemon_owner.get(e["pokemon_id"]) != e["player"]):
            problems.append(f"{e['turn']} 番の leave_prevented（ポケモン {e['pokemon_id']}・{e['cause']}）が、はたらいているバトル場をはなれられない効果を受けたバトル場のポケモンのものではない")
        if kind == "persistent_effect_source_left":
            marked = alive.get((e["pokemon_id"], e["created_turn"], e["persistent_effect"]))
            if marked is None or marked["kind"] != PeriodLeaveLock.kind or not marked["while_source_active"] or SOURCE_LEAVES_ACTIVE in marked["ends_on"] \
                    or marked.get("source_left") or marked["source_pokemon"] != e["source_pokemon"] \
                    or (active_of.get(marked["source_player"]) == marked["source_pokemon"] and marked["source_pokemon"] in in_play):
                problems.append(f"{e['turn']} 番に、発生源がはなれた印（ポケモン {e['pokemon_id']}）を、発生源がバトル場にいる・印を付ける効果でないものに付けた")
            else:
                marked["source_left"] = True
        if kind == "trainer_effect_added" and e["effect_kind"] in FIELD_POWER_SUPPRESSION_KINDS:  # v0.91: オールクリアのワザを使っているあいだ。v0.92: やみのはどう
            goop_gases[e["trainer_card"]] = e["expires_turn"]
        elif kind == "trainer_effect_removed" and e.get("effect_kind") in FIELD_POWER_SUPPRESSION_KINDS:
            goop_gases.pop(e.get("trainer_card"), None)
        if kind == "trainer_effect_added" and e["effect_kind"] == E.OPPONENT_POWER_SUPPRESSION:  # v0.103: ふしぎなガス（［ニュートラルシールド］の確かめを飛ばす）
            v103_strange_gases[e["trainer_card"]] = e["expires_turn"]
        elif kind == "trainer_effect_removed" and e.get("effect_kind") == E.OPPONENT_POWER_SUPPRESSION:
            v103_strange_gases.pop(e.get("trainer_card"), None)
        prior = previous  # 1 つ前のイベント（v0.11。「こんじょう」の宣言・コイン・結果の順番）
        if prior is not None and prior["kind"] == "attack" and kind != "once_attack_recorded":
            # v0.44: 場に出てから 1 度しか使えないワザの宣言のすぐあとには、その記録（once_attack_recorded）がある
            once_entry = state.effects.attack_entry(_attack_card_id(state, prior), prior["attack_index"])
            if once_entry is not None and once_entry.effect.once_after_entering_play:
                problems.append(f"{prior['turn']} 番の 1 度だけ使えるワザの宣言（ポケモン {ids.get(prior['pokemon'])}）のすぐあとに、その記録がない（{kind}）")
        if both_due is not None:
            if kind == "shuffle" and e.get("effect") == both_due[0]["effect"] and e["player"] == both_due[0]["player"]:
                both_due.pop(0)
                both_shuffling = bool(both_due)
                if not both_due:
                    both_due = None
            elif not both_shuffling and (kind in ("coin_flip", "evade_check", "attack_evaded", "effect_prevented")
                                         or (kind == "persistent_effect_removed" and e["reason"] == "return_in_play_to_deck")
                                         or (kind == "return_in_play_to_deck" and e.get("effect") == both_due[0]["effect"])):
                pass
            else:
                problems.append(f"{both_due[0]['turn']} 番の {both_due[0]['effect']} で山札にもどしたあと、もどしたプレイヤー {[d['player'] for d in both_due]} の"
                                f"山札を切る処理（shuffle）がないまま {kind} になった")
                both_due, both_shuffling = None, False
        if search_due is not None:
            # v0.38: でんれい。もどしたあと、持続する効果を消したログ・同じワザのかわりの対戦ポケモンを出すログ（promote_active）のあと、同じワザの
            # 山札をさがすログ（reveal_from_deck・reveal_from_deck_none）が続き、そのすぐあとに山札を切る（途中で切らない）
            same = e.get("effect") == search_due["effect"] and e.get("player") == search_due["player"]
            if kind == "persistent_effect_removed" and e["reason"] == "return_in_play_to_deck" and e["pokemon_id"] == search_due["pokemon_id"]:
                pass
            elif kind == "promote_active" and same:
                pass
            elif kind in ("reveal_from_deck", "reveal_from_deck_none") and same:
                search_due, shuffle_due = None, e
            else:
                problems.append(f"{search_due['turn']} 番の {search_due['kind']} のあとに、同じワザの山札をさがす処理がないまま {kind} になった")
                search_due = None
        elif shuffle_due is not None and not (
            # v0.36: 山札にもどしたポケモン（return_in_play_to_deck）の持続する効果を消したログは、もどしたあと・山札を切る前
            shuffle_due["kind"] == "return_in_play_to_deck" and kind == "persistent_effect_removed" and e["reason"] == "return_in_play_to_deck"
            and e["pokemon_id"] == shuffle_due["pokemon_id"]
        ) and not (
            # v0.42: つきのちから。山札から重ねた進化（evolve）の手順（特殊状態・持続する効果・にげるの失敗の記録を消す）のあと、山札を切る
            shuffle_due["kind"] == "evolve" and kind in ("special_conditions_removed", "persistent_effect_removed", "retreat_failure_cleared", "marker_removed")
            and e.get("reason") == "evolve" and e["pokemon_id"] == shuffle_due["pokemon_id"]
        ) and not (
            # v0.40: むれでおそうは、好きなだけ出したあと（同じワザの bench_from_deck が続いたあと）に 1 回だけ切る
            shuffle_due["kind"] == "bench_from_deck" and kind == "bench_from_deck" and e.get("effect") == shuffle_due.get("effect")
            and e["player"] == shuffle_due["player"] and "effect" in e and _benches_any_from_deck(state, e["effect"])
        ) and not (
            # v0.43: てしたをよぶは、最大 2 枚を続けて出したあと（同じ特殊能力の bench_from_deck が続いたあと）に 1 回だけ切る
            shuffle_due["kind"] == "bench_from_deck" and kind == "bench_from_deck" and "power" in e and e["power"] == shuffle_due.get("power")
            and e["player"] == shuffle_due["player"]
        ) and not (
            # v0.85: せいでんきは、何枚もつけたあと（同じワザの attach_energy_from_deck が続いたあと）に 1 回だけ切る
            shuffle_due.get("kind") == "attach_energy_from_deck" and kind == "attach_energy_from_deck" and id(shuffle_due) in static_attaches
            and e["player"] == shuffle_due["player"] and e["pokemon_id"] == shuffle_due["pokemon_id"]
        ) and not (
            # v0.113: ゆうでんは、つけるカードをすべてつけたあと（同じワザの attach_energy_from_deck・deck_energy_evaded が続いたあと。つける先は違ってよい）に 1 回だけ切る
            shuffle_due.get("kind") in ("attach_energy_from_deck", "deck_energy_evaded") and kind in ("attach_energy_from_deck", "deck_energy_evaded")
            and id(shuffle_due) in v113_attaches and e["player"] == shuffle_due["player"] and e.get("effect") == shuffle_due.get("effect")
        ) and not (
            # v0.116: 山札からつけたカードに、ついた時に発動するワザの持続効果（しこみどく・エナジーショック）がはたらく（特殊状態をつけたあとに山札を切る）
            shuffle_due.get("kind") == "attach_energy_from_deck" and kind in ("attach_energy_from_deck", "attach_status_triggered", "special_condition", "special_conditions_removed")
            and e.get("pokemon_id") == shuffle_due["pokemon_id"] and e["player"] == shuffle_due["player"]
            and isinstance(_effect_of_event(state, shuffle_due), E.SelfCountersThenAttachBasicEnergyFromDeck)
        ) and shuffle_due is not e:
            due_event, shuffle_due = shuffle_due, None
            if kind != "shuffle" and due_event["kind"] == "attach_energy_from_deck_none" and due_event.get("reason") == "no_candidates" \
                    and isinstance(_effect_of_event(state, due_event), ChooseBenchThenAttachFromDeck):
                # v0.318（docs/audit-warm-up-empty-deck-v0.318.md）: あたためるは「山札を見た場合は」切る（山札が 0 枚なら見ないので切らない。v0.82）。ログは山札の枚数を持たないので、切らなかった
                # なら山札は 0 枚のはずとして覚え、そのあと山札にカードがもどらないのに引いたら指摘する
                empty_decks[due_event["player"]] = due_event["turn"]
            elif kind != "shuffle" or e["player"] != due_event["player"]:
                problems.append(f"{due_event['turn']} 番の {due_event['kind']} のすぐあとに、プレイヤー {due_event['player']} の山札を切る処理（shuffle）がない")
        if empty_decks:  # v0.318: 山札が 0 枚のはずのプレイヤー
            if kind == "draw" and e["cards"] and e["player"] in empty_decks:
                problems.append(f"{empty_decks.pop(e['player'])} 番のあたためるで山札を切らなかった（山札が 0 枚のはずの）プレイヤー {e['player']} が、{e['turn']} 番に山札から引いた")
            elif kind == "shuffle" or "to_deck" in kind or "deck_top" in kind or kind == "sudden_death_started":
                empty_decks.clear()  # 山札にカードがもどりうる・新しい対戦（どちらの山札かは分けない）
        if check_due is not None and kind == "convention_applied" and e.get("convention") in TR41_RULES:
            # v0.291（TR41）: 変わり身の術の入れ替えをコインの前に聞いた。規約の記録から手順 4 のコインまでの入れ替えの答え・入れ替えのログは、宣言とコインのあいだにある
            # （記録と答えの形は規則 41 が確かめる）
            ninja_first = True
        if kind == "coin_flip" and e.get("source") == "attack_check":
            ninja_first = False
        if check_due is not None and not (kind == "coin_flip" and e["source"] == "attack_check") and not ninja_first:
            due_check, check_due = check_due, None
            if kind != "attack_check" or (e["pokemon_id"], e["created_turn"]) != due_check[:2] or prior is None \
                    or prior["kind"] != "coin_flip" or prior["source"] != "attack_check" or prior["result"] != e["result"] \
                    or prior["player"] != e["player"] or e["succeeded"] != (e["result"] == "heads"):
                problems.append(f"{e['turn']} 番のワザの宣言（ポケモン {due_check[0]}）のすぐあとに、手順 4 のコイン（coin_flip・attack_check）がない（{kind}）")
            elif not e["succeeded"]:
                check_failed = e
            if kind == "attack_check" and due_check[2]:
                used_due = (due_check[0], due_check[1])  # 「1回できえる」効果は、すぐあとに消える（理由 used）
        elif used_due is not None:
            due_used, used_due = used_due, None
            if kind != "persistent_effect_removed" or e["reason"] != "used" or (e["pokemon_id"], e["created_turn"]) != due_used:
                problems.append(f"{e['turn']} 番の手順 4 のコインのあとに、「1回できえる」効果（ポケモン {due_used[0]}）を消したログがない（{kind}）")
        elif kind == "attack_check":
            problems.append(f"{e['turn']} 番の手順 4 のコイン（ポケモン {e['pokemon_id']}）が、ワザの宣言のすぐあとにない・はたらいている効果がない")
        elif check_failed is not None and kind != "attack_check" and not (kind == "persistent_effect_removed" and e["reason"] == "used"):
            failed, check_failed = check_failed, None
            if kind != "attack_failed" or e.get("reason") != "attack_check" or e["pokemon_id"] != failed["pokemon_id"]:
                problems.append(f"{failed['turn']} 番の手順 4 のコインが「うら」（ポケモン {failed['pokemon_id']}）なのに、そのあとに attack_failed がない（{kind}）")
        if kind == "persistent_effect_removed" and e["reason"] == "used":
            info = alive.get((e["pokemon_id"], e["created_turn"], AttackCoinCheck.kind))
            if prior is None or prior["kind"] != "attack_check" or prior["pokemon_id"] != e["pokemon_id"] or info is None \
                    or info["kind"] != AttackCoinCheck.kind or not info.get("single_use"):
                problems.append(f"{e['turn']} 番に「1回できえる」でない効果・手順 4 のコインのあとでない効果（ポケモン {e['pokemon_id']}）を「使った」で消した")
        if kind not in DECLARED_FOLLOWERS:
            # v0.42: 宣言のすぐあとに、その特殊能力の処理の最初のログ（コイン・入れ替え・手札のトラッシュ・ダメージカウンターをとりのぞく処理）がある
            if declared is not None and not _follows_declaration(state, declared_key, declared[1], declared[2], e):
                problems.append(
                    f"{declared[0]} 番の特殊能力の宣言（ポケモン {declared[2]}）のすぐあとに、その処理（move_energy・power_attach_energy・"
                    "move_damage_counter・v0.42 の特殊能力の処理）がない"
                )
            declared = None
        if draw_due is not None:
            due_draw, draw_due = draw_due, None
            if kind != "draw" or e["player"] != due_draw[0] or len(e["cards"]) > due_draw[1]:
                problems.append(f"{due_draw[2]} 番の {due_draw[3]} のすぐあとに、プレイヤー {due_draw[0]} が {due_draw[1]} 枚まで引く処理（draw）がない（{kind}）")
            elif due_draw[4:] == ("exact",) and len(e["cards"]) != due_draw[1]:
                problems.append(f"{due_draw[2]} 番の {due_draw[3]} のすぐあとに引いた枚数 {len(e['cards'])} が、もどした枚数 {due_draw[1]} と違う（v0.99。［HELP］）")
        answers_entry = kind == "entry_power_declined" or (kind == "pokemon_power" and "entry" in e)
        # v0.43: 場に出たときの特殊能力の使う機会には、その機会のあと（進化・手札から場に出したあと）に 1 回だけ答える。v0.86 から、同じ時点のほかの反応（［れんさしんか］・
        # 別のポケモンの使う機会。順番は番のプレイヤーが決める）のあとに答えることがあるので、答えを待つ機会を番号ごとに持ち、ワザ・番の終わりまでにすべて答えたことを確かめる
        entry_answer_ok = False
        if answers_entry:
            due_entry = entry_due.pop(e["pokemon_id"], None)
            entry_answer_ok = due_entry is not None and e["turn"] == due_entry[0]
            if not entry_answer_ok:
                problems.append(f"{e['turn']} 番の場に出たときの特殊能力の答え（ポケモン {e['pokemon_id']}）が、使う機会（その特殊能力を持つカードの進化・手札から場に出したあと）にない")
        elif kind in ("attack", "turn_end") and entry_due:
            for pid, (turn, key) in sorted(entry_due.items()):
                problems.append(f"{turn} 番の進化・場に出したポケモン {pid} の場に出たときの特殊能力 {key} を使うかの答えが、{kind} の前にない")
            entry_due.clear()
        if kind != "move_energy":
            moving = None
        if condition_due is not None:
            due_coin, condition_due = condition_due, None
            if kind != "special_condition" or e["pokemon_id"] != due_coin[1] or e.get("effect") != due_coin[0]["effect"]:
                problems.append(f"{due_coin[0]['turn']} 番の特殊能力のコインのあと、置きかえたポケモン {due_coin[1]} が、その特殊能力の特殊状態にならない（{kind}）")
        if previous is not None and previous["kind"] == "coin_flip" and previous["source"] == "power" and kind == "special_conditions_removed" \
                and isinstance(_power_effect(state, previous.get("effect")), CoinConditionOnEitherActive):
            condition_due = (previous, e["pokemon_id"])
        power_knock_out = False
        if kind == "promote_active":
            promoted_now = ids.get(e["pokemon"])  # v0.319: 今、交代で出たポケモン（続く［まきびし］のあいだだけ覚える）
        elif kind not in ("spikes_damage", "knock_out"):
            promoted_now = None
        if power_ko_due is not None:
            due_pid, power_ko_due = power_ko_due, None
            if kind == "knock_out" and ids.get(e["pokemon"]) == due_pid and e.get("timing") == "power":
                power_knock_out = True
            else:
                problems.append(f"{e['turn']} 番の特殊能力の処理で HP 以上になったポケモン {due_pid} が、すぐあとにきぜつしていない（{kind}）")
        if confusion_due is not None:
            due_pid, due_key = confusion_due
            if kind == "special_conditions_removed" and e["pokemon_id"] == due_pid and e["reason"] == "replaced":
                pass
            else:
                confusion_due = None
                if not (kind == "special_condition" and e["pokemon_id"] == due_pid and e["condition"] == "confusion" and e.get("effect") == due_key):
                    problems.append(f"{e['turn']} 番の「ぼうぎょかふん」の「おもて」のあとに、ダメージを与えたポケモン {due_pid} のこんらんがない（{kind}）")
        # v0.12: 「ふしちょう」。きぜつ（knock_out）のあと、サイド（take_prize）のあとに答え（post_knockout_power_declined・
        # post_knockout_power_declared）が 1 つ。対戦が終わるなら答えはない。宣言のすぐあとに、そのカードの return_to_hand
        if rebirth_answered is not None:
            answered, rebirth_answered = rebirth_answered, None
            if answered["kind"] == "post_knockout_power_declared" and not (
                kind == "return_to_hand" and e["card"] == answered["card"] and e["player"] == answered["player"] and e["power"] == answered["power"]
            ):
                problems.append(f"{answered['turn']} 番の「ふしちょう」の宣言（カード {answered['card']}）のすぐあとに、そのカードの return_to_hand がない（{kind}）")
        if kind == "return_to_hand" and (previous is None or previous["kind"] != "post_knockout_power_declared"):
            problems.append(f"{e['turn']} 番にトラッシュから手札に加えた {e['card']} の直前に、「ふしちょう」の宣言がない（使わなかった・宣言のない回収）")
        if batch_answered and kind in ("take_prize", "knock_out", "game_end"):
            problems.append(f"{e['turn']} 番の「ふしちょう」の答えのあとに {kind} がある（答えは、サイドを取り、対戦が続くと決まったあと。正規化した順番）")
        if kind in ("post_knockout_power_declined", "post_knockout_power_declared"):
            match = next((r for r in rebirth_pending if r["card"] == e["card"]), None)
            if match is None:
                problems.append(f"{e['turn']} 番の「ふしちょう」の答え（カード {e['card']}）が、直前のきぜつの処理の中にない")
            else:
                rebirth_pending.remove(match)
                if match["blocked"] is not None:
                    problems.append(f"{e['turn']} 番に、使えない「ふしちょう」（カード {e['card']}。{match['blocked']}）を使うかを決めた（P13〜P18）")
                if (e["player"], e["power"]) != (match["player"], match["power"]):
                    problems.append(f"{e['turn']} 番の「ふしちょう」の答え（カード {e['card']}）のプレイヤー・特殊能力が、きぜつしたカードの持ち主・特殊能力と違う")
            rebirth_answered = e
            batch_answered = True
        elif kind == "discard_protected" and e.get("card") is not None:
            # v0.119: ［アレルギーほうし］で、きぜつしたカードの「ふしちょう」（トラッシュから手札に加える）は、サイド・勝ち負けのあとの窓で機会を出さない（答えを待つ記録から除く。
            # はたらくかはその窓の場で決める。力は v119_problems が照らす）
            match = next((r for r in rebirth_pending if r["card"] == e["card"] and r["power"] == e.get("power")), None)
            if match is None or match["blocked"] is not None or not v119_protectors():
                problems.append(f"{e['turn']} 番の discard_protected（カード {e['card']}）が、直前のきぜつの使える「ふしちょう」の機会ではない")
            else:
                rebirth_pending.remove(match)
        elif rebirth_pending and kind not in ("knock_out", "persistent_effect_removed", "take_prize") and not (
                kind == "return_to_hand" or (kind == "convention_applied" and e.get("convention") in TR35_RULES)):  # v0.284: 2 つめからの答えの前（TR35）
            if kind != "game_end":
                for r in rebirth_pending:
                    if r["blocked"] is None:
                        problems.append(f"{r['turn']} 番にきぜつした「ふしちょう」を使えるカード {r['card']} に、使うかの答えがないまま {kind} になった（P1・P2）")
            rebirth_pending = []
        if batch_answered and kind in ("promote_active", "turn_end", "pokemon_check", "turn_start"):
            batch_answered = False
        # v0.9: ワザを受けるときに自動的にはたらく特殊能力（ゴーストの「とうめい」）
        if previous is not None and previous["kind"] == "coin_flip" and previous["source"] == "power" and not _power_coin_follows(state, previous, e):
            # v0.9 の「とうめい」の判定・v0.11 の「こんじょう」の結果・v0.42 の「ぼうぎょかふん」の結果・ヒーリング・かおりのわなの「おもて」の処理
            problems.append(
                f"{previous['turn']} 番の特殊能力のコイン（{previous['effect']}）のすぐあとに、その結果（「とうめい」の判定 evade_check・"
                "「こんじょう」の ko_prevented・ko_prevention_failed・v0.42 の特殊能力の結果）がない"
            )
        # v0.11: 「こんじょう」の宣言のすぐあとに持ち主のコイン 1 枚（p.311 の手順。G13・G17）。使わなかったらコインはない（G11）
        if prior is not None and prior["kind"] == "ko_prevention_declared" and not (
            kind == "coin_flip" and e["source"] == "power" and e["player"] == prior["player"] and e["pokemon_id"] == prior["pokemon_id"]
            and e["effect"] == prior["power"]
        ):
            problems.append(f"{prior['turn']} 番の「こんじょう」の宣言（ポケモン {prior['pokemon_id']}）のすぐあとに、持ち主の「こんじょう」のコインがない（{kind}）")
        if prior is not None and prior["kind"] == "ko_prevention_declined" and kind == "coin_flip":
            problems.append(f"{prior['turn']} 番に「こんじょう」を使わなかった（ポケモン {prior['pokemon_id']}）のに、コインを投げた（G11）")
        if expect is not None:
            pid, element, reaches = expect
            expect = None
            if not reaches:
                follows = kind == "attack_evaded" and e["pokemon_id"] == pid and e["element"] == element
            elif element == DAMAGE_ELEMENT:
                follows = kind == "damage" and e.get("pokemon_id", ids.get(e["pokemon"])) == pid and e["amount"] > 0
            elif element == FORCED_SWITCH_ELEMENT:
                follows = kind == "forced_switch" and e["old_active_pokemon_id"] == pid
            elif element == ENERGY_DISCARD_ELEMENT:  # v0.31: 相手のエネルギーカードのトラッシュ（スーパーデストロイ・メラメラ）
                # v0.101: ［KEEP］でトラッシュの効果がなくなった（受けたあと、トラッシュしない）
                follows = kind in ("discard_attached_energy", "energy_discard_voided") and e["pokemon_id"] == pid
            elif element == ATTACK_LOCK_ELEMENT:  # v0.31: 次の相手の番にワザを使えなくする効果（しっぽをふる）
                follows = kind == "persistent_effect_added" and e["pokemon_id"] == pid
            elif element == ENERGY_ATTACH_ELEMENT:  # v0.31: 控えポケモンにエネルギーをつける（エナジーボム）
                follows = kind == "attack_attach_energy" and e["to_pokemon_id"] == pid
            elif element in (REDUCED_DAMAGE_ELEMENT, ATTACK_CHECK_ELEMENT, RETREAT_LOCK_ELEMENT):
                # v0.34: 与えるダメージがへる状態にする効果（なきつく）。v0.36: すなかけ・えんまくなど・アイスバーン・わしづかみ
                follows = kind == "persistent_effect_added" and e["pokemon_id"] == pid
            elif element in (DEALT_DAMAGE_ELEMENT, PERIOD_KINDS[ReceivedAttackDamageBonus.kind]):
                # v0.108: 使うワザのダメージを減らす効果（マイナスイオン・あまえる）・受けるワザのダメージを増やす効果（かみくだく。v0.92 のいやなおとと同じ）
                follows = kind == "persistent_effect_added" and e["pokemon_id"] == pid
            elif element == CURE_ELEMENT and kind == "special_conditions_removed":
                follows = e["pokemon_id"] == pid and e["reason"] == "cured"  # v0.108: 相手の特殊状態の回復（たたきおこす）
            elif element == RETURN_IN_PLAY_TO_DECK_ELEMENT:  # v0.36: 自分を山札にもどす（くもがくれガス）
                follows = kind == "return_in_play_to_deck" and e["pokemon_id"] == pid
            elif element == HEAL_ELEMENT:  # v0.41: ワザでダメージカウンターをとりのぞく（とりのぞくカウンターがあるポケモンだけで判定する）
                follows = kind == "attack_heal" and e["pokemon_id"] == pid
            elif element == COUNTERS_ELEMENT:  # v0.41: ダメージカウンターをのせる・取り替える（受けなければ CX1 で止まる）
                follows = (kind == "place_damage_counters" and e["pokemon_id"] == pid) or (kind == "swap_damage_counters" and e["opponent_pokemon_id"] == pid)
            elif element == EVOLVE_ELEMENT:  # v0.42: 山札の進化カードを重ねる（つきのちから）
                follows = kind == "evolve" and e["pokemon_id"] == pid
            elif element == RETURN_IN_PLAY_TO_HAND_ELEMENT:  # v0.42: 自分の場のポケモンを手札にもどす（ようせいのきせき）
                follows = kind == "return_in_play_to_hand" and e["pokemon_id"] == pid
            elif element == DEVOLVE_ELEMENT:  # v0.50: 進化カードをはがして手札にもどす（たいかビーム。自分・相手のポケモン）
                follows = kind == "devolve" and e["pokemon_id"] == pid and "effect" in e
            elif kind == "special_conditions_removed" and e["pokemon_id"] == pid and e["reason"] == "replaced":
                follows, expect = True, (pid, element, reaches)  # 置きかえてから、その特殊状態になる
            else:
                # v0.46: 効果を受けたが、めんえきで特殊状態にならない（special_condition_prevented）も受けたことになる
                follows = kind in ("special_condition", "special_condition_prevented") and e["pokemon_id"] == pid and e["condition"] == element
            if not follows:
                problems.append(
                    f"{e['turn']} 番の「とうめい」の判定（ポケモン {pid}・{element}・{'受ける' if reaches else '受けない'}）のすぐあとが {kind}"
                )
        # v0.10: ダメージを受けたときに自動的にはたらく特殊能力（カイリキーの「はんげき」）。ワザのダメージを受けたときにはたらいて
        # いたら（due）、そのワザのダメージの要素のあと、ダメージ以外の効果・きぜつの前に、counterattack（か counterattack_skipped）がある
        if attack_window is not None:
            due = attack_window["due"]
            if kind in ("damage", "damage_prevented") or (kind == "attack_evaded" and e["element"] == DAMAGE_ELEMENT):
                attack_window["any_damage"] = True  # v0.42: エネループのもどす処理はダメージの要素より前
            if kind == "damage" and e["amount"] > 0 and not e.get("retaliation"):
                # v0.42: このワザのダメージ（0 より大きい）を受けたポケモン（「ぼうぎょかふん」がはたらく理由）
                attack_window.setdefault("damaged", set()).add(e.get("pokemon_id", ids.get(e["pokemon"])))
            if kind == "damage":
                pid = e.get("pokemon_id", ids.get(e["pokemon"]))
                source = attack_window
                if e.get("retaliation"):
                    # v0.12: 「ほのおのかべ」のダメージ（R団のファイヤーのワザによるダメージ。ワザを使ったポケモンへ）
                    source = attack_window["ret"]
                    if source is None or source["damage_seen"]:
                        problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のダメージ（ポケモン {pid}）の前に、その「ほのおのかべ」・「こうらがえし」（retaliation）がない・2 回目")
                        source = attack_window
                    else:
                        source["damage_seen"] = True
                        if (pid, e["player"], e.get("effect")) != (attack_window["pokemon_id"], attack_window["player"], source["effect"]):
                            problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のダメージを受けたのが、ダメージを与えた相手の対戦ポケモン {attack_window['pokemon_id']} ではない（{pid}。W14）")
                        problems.extend(retaliation_damage_problems(e, source))
                elif attack_window["ret_seen"]:
                    problems.append(f"{e['turn']} 番のワザで、「ほのおのかべ」・「こうらがえし」のあとにワザのダメージの要素（ポケモン {pid}）がある（ダメージの処理のあとに与えるはず。p.89・W21）")
                if attack_window["counter_seen"]:
                    problems.append(f"{e['turn']} 番のワザで、「はんげき」のあとにダメージの要素（ポケモン {pid}）がある（ダメージの処理のあとに与えるはず。p.89）")
                if e["amount"] > 0 and pid in in_play and pokemon_owner.get(pid) != source["player"]:
                    key, amount, blocked_by = counter_power(pid)
                    if key is not None and blocked_by is None:
                        due.append((pid, key, amount))
                    if guts_power(pid)[0] is not None:
                        # v0.11: 「こんじょう」を持つポケモンが、相手のワザのダメージを受けたときのねむり・マヒ・こんらん（None なら使える。G29）
                        attack_window["ko_able"][pid] = exclusive.get(pid)
                    info = None if e.get("retaliation") else active_retaliation(pid, e["turn"])
                    if info is not None:
                        # v0.12: 「ほのおのかべ」がはたらく（W11・W13）。v0.13: 受けたダメージ（このログの最終ダメージ）も覚えておく
                        # （「こうらがえし」の返すダメージの基本となるダメージ。S9・S10）
                        attack_window["ret_due"].append((pid, info, e["amount"]))
            elif attack_window["ret_due"] and (
                kind in COUNTER_BARRIERS or (kind == "special_conditions_removed" and e["reason"] == "replaced")
                or (kind == "coin_flip" and e["source"] == "attack" and attack_window["counter_after_coin"]
                    # v0.102: はたらく返す効果自身のコイン（カウンター・クロスカウンターの「はたらくときのコイン」。持つポケモンと効果のワザが同じ）は、返すダメージの前の手順で、
                    # ワザのダメージ以外の効果の前に来てよい（v0.101 までは、ダメージのあとにコインのあるワザ（あやしいひかりなど）を受けた局で誤って見つけていた）
                    and (e.get("pokemon_id"), e.get("effect")) != (attack_window["ret_due"][0][0], attack_window["ret_due"][0][1]["effect"]))
            ):
                problems.append(f"{e['turn']} 番のワザで、はたらいた「ほのおのかべ」・「こうらがえし」（ポケモン {[d[0] for d in attack_window['ret_due']]}）より先に {kind} がある（p.89・W21）")
                attack_window["ret_due"].clear()
            elif due and (
                kind in COUNTER_BARRIERS or (kind == "special_conditions_removed" and e["reason"] == "replaced")
                or (kind == "coin_flip" and e["source"] == "attack" and attack_window["counter_after_coin"])
            ):
                problems.append(f"{e['turn']} 番のワザで、はたらいた「はんげき」（ポケモン {[d[0] for d in due]}）より先に {kind} がある（p.89）")
                due.clear()
            # v0.243〜v0.245（docs/c18-one-side-win-v0.243.md・c18-no-win-v0.244.md・both-win-v0.245.md）: 「はんげき」できぜつしたポケモンのほかにポケモンがきぜつしても、
            # 勝ちの条件によらず C18 で止めず同じきぜつの処理で扱う（v0.244 までは、勝者 1 人でない終局（双方が勝ちの条件を満たす）を止めるはずの場合として見つけた）
            if kind == "drain_heal" and attack_window["counter_ko"] == e["pokemon_id"]:
                problems.append(f"{e['turn']} 番に、「はんげき」できぜつしたポケモン {e['pokemon_id']} のダメージカウンターをとりのぞいた（C16）")
            if kind == "drain_heal_skipped" and (e["pokemon_id"] not in in_play or damage[e["pokemon_id"]] < max_hp_now(e["pokemon_id"])):
                problems.append(f"{e['turn']} 番に、きぜつしていないポケモン {e['pokemon_id']} のとりのぞく効果を処理しなかった")
        if kind == "attack":
            for (effect_pid, _, _), info in alive.items():
                # v0.35: 「あわあわ」（自分）・「ドわすれ」（相手が選んだワザ）で、はたらく番に使えないワザを使っていない
                if (effect_pid == ids.get(e["pokemon"]) and info["kind"] in (CannotUseOwnAttack.kind, CannotUseAttack.kind)
                        and info["active_turn"] == e["turn"] and info["target_attack_index"] == e["attack_index"]
                        and info["target_attack_card"] == _attack_card_id(state, e)):  # v0.49: ワザは (印刷したカード, 位置) で識別する
                    problems.append(f"{e['turn']} 番に、ポケモン {effect_pid} が使えないワザ（{e['attack_index']} 番目。{info['kind']}）を使った")
            # v0.36: はたらいている手順 4 のコインの効果（すなかけ・えんまくなど）。宣言のすぐあとにコインがあるはず
            due_checks = [(effect_pid, created, bool(info.get("single_use"))) for (effect_pid, created, _), info in alive.items()
                          if effect_pid == ids.get(e["pokemon"]) and ((info["kind"] == AttackCoinCheck.kind
                          and (info["active_turn"] <= e["turn"] if info.get("lasting") else info["active_turn"] == e["turn"]))
                          # v0.93: 期間を明示した手順 4 のコイン（かぶりつく。はたらき始める番から最後の番まで）
                          or (info["kind"] == PeriodAttackCoinCheck.kind and info["active_turn"] <= e["turn"] <= info["until"]))]
            if len(due_checks) > 1:
                problems.append(f"{e['turn']} 番のワザを使うポケモン {ids.get(e['pokemon'])} に、手順 4 のコインの効果が 2 つ以上ある")
            check_due = due_checks[0] if due_checks else None
            attack_window = {
                "player": e["player"], "pokemon_id": ids.get(e["pokemon"]), "reception": {},
                "effect": f"{_attack_card_id(state, e)}#{e['attack_index']}",
                # v0.10: はたらいた「はんげき」（場のポケモンの番号, PowerKey, 量）・「はんげき」のログがあったか・「はんげき」で
                # きぜつしたポケモン・効果のコインより前に「はんげき」があるはずか（ダメージのあとのコインが効果を決めるワザ）
                "due": [], "counter_seen": False, "counter_ko": None,
                # v0.11: 「こんじょう」を持つポケモンが相手のワザのダメージを受けたときの特殊状態（ko_able）・決定のあったポケモン（ko_offer）・
                # その結果（declined・declared・heads・tails）・このワザのあとにきぜつしたポケモン（knocked）
                "ko_able": {}, "ko_offer": None, "ko_result": None, "knocked": set(),
                # v0.12: はたらいた「ほのおのかべ」（(場のポケモンの番号, 効果)）・処理中の「ほのおのかべ」（ワザを使ったのは R団のファイヤー）
                "ret_due": [], "ret": None, "ret_seen": False,
                "counter_after_coin": state.effects.attack_entry(_attack_card_id(state, e), e["attack_index"]) is not None
                and state.effects.attack_entry(_attack_card_id(state, e), e["attack_index"]).effect.implementation_id in EFFECT_COIN_AFTER_DAMAGE,
                # v0.46: ワザが使われた時（宣言）にねむり・マヒ・こんらん状態だった場のポケモン（［くつろぐかおり］の「ワザが使われた時、すでに」）
                "status_at_attack": frozenset(exclusive),
            }
        elif kind == "attack_power":
            # v0.88: ワザといっしょに使った特殊能力（［すいりょくはつでん］）。そのワザの宣言のすぐあとにあり、ワザを使ったポケモンが持ち、ワザの説明が名前を挙げるワザ
            effect = _power_effect(state, f"{state.cards[e['card']].card_id}@power{e['power_index']}")
            if attack_window is None or previous is None or previous["kind"] not in ("attack", "once_attack_recorded") or attack_window["pokemon_id"] != e["pokemon_id"] \
                    or not isinstance(effect, E.ExtraEnergyDamageWithAttack) or attack_window["effect"] != e["effect"]:
                problems.append(f"{e['turn']} 番のワザといっしょに使った特殊能力 {e['power']} が、そのワザの宣言のすぐあとの、そのポケモンの特殊能力ではない")
            else:
                attack_window["attack_power"] = (f"［{e['power']}］", effect.per)
        elif kind in ("turn_end", "game_end", "halted"):
            if attack_window is not None and attack_window["ko_offer"] is not None:
                pid, result = attack_window["ko_offer"], attack_window["ko_result"]
                if result == "declared":
                    problems.append(f"{e['turn']} 番の「こんじょう」の宣言（ポケモン {pid}）のあとに結果（ko_prevented・ko_prevention_failed）がない")
                elif result in ("tails", "declined") and pid not in attack_window["knocked"]:
                    problems.append(
                        f"{e['turn']} 番に「こんじょう」が{'「うら」' if result == 'tails' else 'ないまま（使わなかった）'}のポケモン {pid} がきぜつしていない（G11・G19・G34）"
                    )
            attack_window = None
        elif kind == "evade_check":
            pid = e["pokemon_id"]
            source = source_of(e)  # v0.12: 「ほのおのかべ」のダメージ（R団のファイヤーのワザ）の判定もある
            if source is None:
                problems.append(f"{e['turn']} 番の「とうめい」の判定（ポケモン {pid}）が、ワザ（{e['effect']}）の処理の中にない")
            elif pid in source["reception"]:
                problems.append(f"{e['turn']} 番のワザで、ポケモン {pid} の「とうめい」の判定が 2 回以上（1 つのワザにつき 1 回。T4）")
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid:
                problems.append(f"{e['turn']} 番の「とうめい」の判定（ポケモン {pid}）が、判定したプレイヤーの場のポケモンではない（T33）")
            else:
                key, blocked_by = evasion(pid)
                if key is None:
                    problems.append(f"{e['turn']} 番の「とうめい」の判定のポケモン {pid} が、いちばん上のカードに「とうめい」を持っていない")
                elif key != e["power"]:
                    problems.append(f"{e['turn']} 番の「とうめい」の判定の特殊能力 {e['power']} が、ポケモン {pid} の {key} と違う")
                elif blocked_by is not None:
                    problems.append(f"{e['turn']} 番に、{blocked_by} で力が消えている「とうめい」（ポケモン {pid}）の判定がある")
            coin = previous or {}
            if (coin.get("kind"), coin.get("source"), coin.get("player"), coin.get("pokemon_id"), coin.get("effect"), coin.get("result")) != (
                "coin_flip", "power", e["player"], pid, e["power"], e["result"]
            ):
                problems.append(f"{e['turn']} 番の「とうめい」の判定（ポケモン {pid}）の直前に、ゴースト側のプレイヤーの同じ結果のコインがない")
            if e["evaded"] != (e["result"] == "heads") or e["element"] not in ATTACK_ELEMENTS:
                problems.append(f"{e['turn']} 番の「とうめい」の判定（ポケモン {pid}）の結果 {e['result']}・{e['evaded']}・{e['element']} が合わない")
            if source is not None:
                source["reception"].setdefault(pid, not e["evaded"])
            expect = (pid, e["element"], not e["evaded"])
        elif kind == "attack_evaded":
            pid = e["pokemon_id"]
            ret = None if attack_window is None else attack_window["ret"]
            source = ret if ret is not None and e["effect"] == ret["effect"] and pid == attack_window["pokemon_id"] else attack_window
            if source is None or source["reception"].get(pid) is not False or e["effect"] not in (source["effect"], source.get("copied")):
                problems.append(f"{e['turn']} 番のポケモン {pid} の受けなかった要素 {e['element']} の前に、そのワザの「おもて」の判定がない")
            if source is not None and source is ret:
                ret["damage_seen"] = True  # 「ほのおのかべ」のダメージの要素を受けなかった（W19）
            if e["element"] == DAMAGE_ELEMENT and not e.get("amount", 0) > 0:
                problems.append(f"{e['turn']} 番のポケモン {pid} の受けなかったダメージが {e.get('amount')}（0 より大きいはず。T21）")
        elif kind == "damage" and e["amount"] > 0 and not e.get("ignore_defender_effects"):
            # v0.60: 「スピードスター」のダメージは、相手の持っている「とうめい」の影響を受けない（判定がない）
            received(e, e.get("pokemon_id", ids.get(e["pokemon"])), DAMAGE_ELEMENT)
        elif kind == "special_condition" and attack_window is not None and e.get("effect") == attack_window["effect"]:
            received(e, e["pokemon_id"], e["condition"], blocked=replaced.get(e["pokemon_id"]))
        elif kind == "forced_switch":
            received(e, e["old_active_pokemon_id"], FORCED_SWITCH_ELEMENT)
        elif kind == "special_condition_prevented" and attack_window is not None and e.get("effect") == attack_window["effect"]:
            received(e, e["pokemon_id"], e["condition"], blocked=replaced.get(e["pokemon_id"]))  # v0.46: 効果を受けて、めんえきで特殊状態にならない
        elif kind == "discard_attached_energy":  # v0.31
            received(e, e["pokemon_id"], ENERGY_DISCARD_ELEMENT)
        elif kind == "energy_discard_voided" and e["cause"] == "attack":
            received(e, e["pokemon_id"], ENERGY_DISCARD_ELEMENT)  # v0.101: ［KEEP］でトラッシュの効果がなくなった（要素は受けた）
        elif kind == "attack_attach_energy":
            received(e, e["to_pokemon_id"], ENERGY_ATTACH_ELEMENT)
        elif kind == "special_conditions_removed" and attack_window is not None and e.get("effect") == attack_window["effect"]:
            # v0.72: めざめのキッス（ワザの効果でねむりから回復させる。相手のポケモンへの効果）。v0.108: たたきおこす（ねむり・こんらんから回復させる）は回復の要素
            cure_entry = state.effects.attack_entry(*_attack_key(e["effect"]))
            received(e, e["pokemon_id"], CURE_ELEMENT if cure_entry is not None and isinstance(cure_entry.effect, E.PlusIfDefenderStatusThenCure) else WAKE_ELEMENT)
        elif kind == "persistent_effect_added" and e["persistent_effect"] in (CannotAttack.kind, CannotUseAttack.kind, CannotAttackWhileSourceActive.kind):
            received(e, e["pokemon_id"], ATTACK_LOCK_ELEMENT)  # v0.35: 「ドわすれ」も相手の対戦ポケモンが受ける効果。v0.40: 「すごむ」も
        elif kind == "persistent_effect_added" and e["persistent_effect"] in REDUCED_DAMAGE_KINDS:
            received(e, e["pokemon_id"], REDUCED_DAMAGE_ELEMENT)  # v0.34（v0.76: なきごえも）
        elif kind == "persistent_effect_added" and e["persistent_effect"] == AttackCoinCheck.kind:
            received(e, e["pokemon_id"], ATTACK_CHECK_ELEMENT)  # v0.36
        elif kind == "move_opponent_energy":
            received(e, e["pokemon_id"], ENERGY_MOVE_ELEMENT)  # v0.45: はがすのは相手の対戦ポケモンへの効果、つけるのは控えへの効果
            if e["result"] == "attached":
                received(e, e["to_pokemon_id"], ENERGY_ATTACH_ELEMENT)
        elif kind == "persistent_effect_added" and e["persistent_effect"] == CannotRetreat.kind:
            received(e, e["pokemon_id"], RETREAT_LOCK_ELEMENT)  # v0.36
        elif kind == "persistent_effect_added" and e["persistent_effect"] in PERIOD_KINDS:
            received(e, e["pokemon_id"], PERIOD_KINDS[e["persistent_effect"]])  # v0.92: クモのす・くろいまなざし・にらみつける（ヨーギラス）・いやなおと
        elif kind == "return_in_play_to_deck":
            received(e, e["pokemon_id"], RETURN_IN_PLAY_TO_DECK_ELEMENT)  # v0.36
        elif kind == "attack_heal":
            received(e, e["pokemon_id"], HEAL_ELEMENT)  # v0.41: ワザでダメージカウンターをとりのぞく効果（自分・控え・相手のポケモン）
        elif kind == "place_damage_counters":
            received(e, e["pokemon_id"], COUNTERS_ELEMENT)  # v0.41: ダメージカウンターをのせる効果（ダメージシフト）
        elif kind == "swap_damage_counters":
            received(e, e["opponent_pokemon_id"], COUNTERS_ELEMENT)  # v0.41: ダメージカウンターを取り替える効果（チェンジダメージ）
        elif kind == "evolve" and "effect" in e:
            received(e, e["pokemon_id"], EVOLVE_ELEMENT)  # v0.42: つきのちから（自分の場のポケモンへの効果）
        elif kind == "return_in_play_to_hand" and "effect" in e:
            received(e, e["pokemon_id"], RETURN_IN_PLAY_TO_HAND_ELEMENT)  # v0.42: ようせいのきせき
        elif kind == "devolve" and "effect" in e:
            received(e, e["pokemon_id"], DEVOLVE_ELEMENT)  # v0.50: たいかビーム（自分・相手の場のポケモンへの効果）
        if kind == "copy_attack" and attack_window is not None:
            attack_window["copied"] = e["copied"]  # v0.44: 相手のワザを自分のワザとして使った（そのワザの効果のログの effect は copied）
        problems.extend(v100_problems(e))  # v0.100: スケッチ・やみのひとみ・ほろびのうた
        problems.extend(v101_problems(e))  # v0.101: ［KEEP］
        problems.extend(v102_problems(e))  # v0.102: ［グリーンシールド］・［ニュートラルダメージ］
        problems.extend(v103_problems(e))  # v0.103: ［ニュートラルシールド］
        problems.extend(v104_problems(e))  # v0.104: 回復のワザ・フラワーダンス
        problems.extend(v105_problems(e))  # v0.105: 回復のあとの山札からの進化・与えたぶんの回復・プレゼント
        problems.extend(v106_problems(e))  # v0.106: 数とコインの組み合わせ（カウンター・表・カードの枚数・取ったサイド・同じコインの自分へのダメージ・名前の数）
        problems.extend(v107_problems(e))  # v0.107: 失敗のコインで決まるどく・マヒ・じばく・防護と、ダメージのあとのコインで決まるこんらんの対象・(マヒ, どく)
        problems.extend(v108_problems(e))  # v0.108: 使うワザのダメージを減らす効果・かみくだく・状態を参照する追加（もうどく・たたきおこす）・わるいうた
        problems.extend(v109_problems(e))  # v0.109: 受けるときのコインで防ぐ期限つきの効果（ぬるぬる・かわす・ブリンク）・サイコパニック
        problems.extend(v110_problems(e))  # v0.110: 残りHPがなくなっても「きぜつ」しない効果（こらえる・こうてつか）
        problems.extend(v111_problems(e))  # v0.111: 場のエネルギーカードの枚数で決まるワザ（サイコクラッシュ・シンクロウェーブ）
        problems.extend(v112_problems(e))  # v0.112: 自分のエネルギーの数だけのコインで引くワザ・コインでマヒか自分のワザの制限のワザ
        problems.extend(v113_problems(e))  # v0.113: 可変枚数のコインと、山札の検索・つける・場全体のトラッシュのワザ
        problems.extend(v114_problems(e))  # v0.114: ベイビィポケモンのルールのコイン
        problems.extend(v115_problems(e))  # v0.115: 場・ベンチへのダメージ、対象ごとのコイン、ダメージの配分
        problems.extend(v116_problems(e))  # v0.116: エネルギーの付け替え・ついた時の効果・付属カードの回収と退化
        problems.extend(v117_problems(e))  # v0.117: 場の移動・にげる時の反応・条件付きの特殊能力
        problems.extend(v118_problems(e))  # v0.118: 上限なしコイン・攻撃時の能力・回復の配分
        problems.extend(v119_problems(e))  # v0.119: 受けるダメージの選択・どくとねむり・場の効果
        problems.extend(v120_problems(e))  # v0.120: 化石の復活と仮想ワザの供給
        problems.extend(v121_problems(e))  # v0.121: 手札からの登場とワザの使用条件
        problems.extend(v122_problems(e))  # v0.122: アンノーンの併用・化石の進化履歴・退却時の反応
        problems.extend(v123_problems(e))  # v0.123: いかりのほのお
        problems.extend(v124_problems(e))  # v0.124: わるいはどう
        problems.extend(v125_problems(e))  # v0.125: てだすけ
        problems.extend(v126_problems(e))  # v0.126: おもての山札（フラッシュ）
        if kind in ("damage", "confusion_damage"):
            # v0.90: のろいマーカーののっているポケモンが弱点の計算をしたワザのダメージは「×4」（ログの weakness_multiplier）。ほかは書かない。こんらんの 20 は、のろいマーカーと
            # 自分の弱点が当てはまるならコインの前に止まる（UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS）ので、弱点の計算をしたこんらんのダメージはない
            receiver_pid = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
            cursed = any(m["marker"] == "curse" for m in marks.get(receiver_pid, []))
            if kind == "damage" and e.get("weakness_multiplier") != (4 if e.get("weakness") and cursed else None):
                problems.append(f"{e['turn']} 番のダメージ（ポケモン {receiver_pid}）の弱点の数 {e.get('weakness_multiplier')} が、のろいマーカー（{cursed}）・弱点（{e.get('weakness')}）と合わない")
            if kind == "confusion_damage" and cursed and e.get("weakness") and e.get("as_attack_damage"):
                # v0.263: 続行規約（PC-CONFUSION-DAMAGE-AS-ATTACK）で計算したこんらんのダメージは、ワザのダメージと同じ「×4」
                if e.get("weakness_multiplier") != 4:
                    problems.append(f"{e['turn']} 番のこんらんのダメージ（ポケモン {receiver_pid}。規約で計算）の弱点の数 {e.get('weakness_multiplier')} が「×4」でない")
            elif kind == "confusion_damage" and cursed and e.get("weakness"):
                problems.append(f"{e['turn']} 番のこんらんのダメージ（ポケモン {receiver_pid}）に、のろいマーカーと自分の弱点が当てはまっている（止まるはず）")
        if kind == "damage" and attack_window is not None and not e.get("retaliation"):
            problems.extend(attack_damage_set_problems(e))  # v0.27
        if kind == "damage" and attack_window is not None:
            problems.extend(zero_damage_below_problems(e))  # v0.45
            problems.extend(continuous_damage_problems(e))  # v0.46
            problems.extend(fin_slap_problems(e))  # v0.99
        if kind in ("damage", "bench_guard") and attack_window is not None and not e.get("retaliation") and e["player"] != attack_window["player"]:
            # v0.99: 相手のワザのダメージの要素で受けたダメージ（ベンチガードのサイドンがかわりに受けた 10 も）を、のせた時の場所で分けて数える
            receiver_pid = e["pokemon_id"] if "pokemon_id" in e else ids.get(e["pokemon"])
            places = received_places.setdefault((e["turn"], receiver_pid, top.get(receiver_pid)), [0, 0])
            places[0 if is_active(receiver_pid) else 1] += e["amount"]
        if kind == "confusion_damage" and attack_window is not None and not e.get("as_attack_damage"):  # v0.263: 続行規約で計算したものは、力を当てはめている
            # v0.46: こんらんの 20 に当てはまりうる常にはたらく特殊能力（くつろぐかおり・きょうぼう・なぞのかべ・ふしぎなバリアー）がはたらいていれば、コインの前に
            # 止まる（UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS）ので、こんらんのダメージはない
            found = continuous_expected(e["pokemon_id"], e["pokemon_id"], attack_window["status_at_attack"])
            if [x for x in found if x[1].count("［")]:
                problems.append(f"{e['turn']} 番のこんらんのダメージ（ポケモン {e['pokemon_id']}）に当てはまりうる常にはたらく特殊能力 {[x[1] for x in found]} がはたらいている")
        if kind == "special_condition" and replaced.get(e["pokemon_id"]) is None and working_continuous(e["pokemon_id"], SpecialConditionImmunity):
            # v0.46: はたらいている［めんえき］のポケモンは、特殊状態にならない（付ける前の、置きかえる前のねむり・マヒ・こんらんで使えないときを除く）
            problems.append(f"{e['turn']} 番に、はたらいている特殊状態にならない特殊能力を持つポケモン {e['pokemon_id']} が {e['condition']} 状態になった")
        if kind == "special_conditions_removed" and e["reason"] == "replaced":
            replaced[e["pokemon_id"]] = exclusive.get(e["pokemon_id"])
        elif kind == "special_condition":
            replaced.pop(e["pokemon_id"], None)
        # v0.132: 手札から使ったトレーナー（play_trainer。source_zone なし）のすぐあとの［ちえくらべ］の機会。ログから組み立てた今の場で、使ったプレイヤーの相手のポケモンに、はたらいている
        # ［ちえくらべ］（場所・特殊状態・かがくへんかガスをログから求める。エンジンの continuous_powers とは別）があれば、すぐあとはその持ち主の答え。なければ答えはない
        if previous is not None and previous["kind"] == "play_trainer" and "source_zone" not in previous:
            holders = [pid for pid in sorted(in_play) if pokemon_owner.get(pid) == 1 - previous["player"]
                       and working_continuous(pid, E.BlockOpponentHandTrainerOnHeads)]
            if holders and (kind != "trainer_reaction_answered" or e["card"] != previous["card"] or e["pokemon_id"] not in holders
                            or e["player"] != 1 - previous["player"] or e["trainer_player"] != previous["player"]):
                problems.append(f"{previous['turn']} 番に手札から使ったトレーナー {previous['card']} のすぐあとに、相手のはたらいている［ちえくらべ］（ポケモン {holders}）の持ち主の答えがない（{kind}）")
            elif not holders and kind == "trainer_reaction_answered":
                problems.append(f"{e['turn']} 番の［ちえくらべ］の答えが、ログから組み立てた場ではたらく［ちえくらべ］のない使用（トレーナー {previous['card']}）にある")
        elif kind == "trainer_reaction_answered":
            problems.append(f"{e['turn']} 番の［ちえくらべ］の答えが、手札から使ったトレーナーのすぐあとではない")
        previous = e

        if kind == "turn_start":
            turn_player = e["player"]
            current_turn = e["turn"]  # v0.48
            # v0.100: 番の始めに、番でないプレイヤーの場にいたおもてのポケモンのカードと、うらのカードの数
            v100_field[(current_turn, 1 - turn_player)] = {top[pid] for pid in in_play if pokemon_owner.get(pid) == 1 - turn_player and pid not in face_down_pids}
            v100_face_down[(current_turn, 1 - turn_player)] = sum(1 for pid in in_play if pokemon_owner.get(pid) == 1 - turn_player and pid in face_down_pids)
            attached_this_turn = power_attached_this_turn = 0
            if any(char_due.values()):
                problems.append(f"{e['turn']} 番の前のポケモンチェックで、くろこげマーカーの「うら」のポケモン {[pid for pid, due in char_due.items() if due]} がダメージを受けていない")
            char_due.clear()  # v0.91: くろこげマーカーのコインは、そのポケモンチェックの中だけ
        if kind == "draw":
            hand[e["player"]].extend(e["cards"])
        elif kind == "mulligan":
            if sorted(e["revealed_hand"]) != sorted(hand[e["player"]]):
                problems.append(f"プレイヤー {e['player']} の切り直しで見せた手札が、ログから組み立てた手札と違う")
            hand[e["player"]] = []
        elif kind == "play_trainer":
            # v0.46: はたらいている［アレルギーかふん］（場のどこでも。ねむり・マヒ・こんらん・かがくへんかガスで消える）があれば、誰もトレーナーカードを使えない
            locked = [pid for pid in sorted(in_play) if working_continuous(pid, PreventTrainerUse)]
            if locked:
                problems.append(f"{e['turn']} 番に、はたらいているトレーナーカードを使えなくする特殊能力（ポケモン {locked}）があるのに、トレーナー {e['card']} を使った")
            # v0.47: 期限のあるトレーナーの使用の禁止（ずつう・こうしゅうは。与えた番の次の番から、消える番まで）を受けているプレイヤーは使えない
            banned = [key for key, info in trainer_locks_log.items() if key[0] == e["player"] and info["turn"] < e["turn"] <= key[1]]
            if banned:
                problems.append(f"{e['turn']} 番に、トレーナーの使用を禁止されている（{banned}）プレイヤー {e['player']} が、トレーナー {e['card']} を使った")
            if e.get("source_zone") == "discard":
                # v0.58: ナツメのサイキックコントロールで、相手（持ち主）のトラッシュのトレーナーカードを使う。外側のカード（via）を使っている最中のプレイヤーが使い、
                # カードは持ち主のトラッシュから出る（手札を通らない）
                card_owner = e.get("owner")
                if card_owner != owner.get(e["card"]) or card_owner == e["player"] or using_trainer.get(e["player"]) != e.get("via") \
                        or e["card"] not in discard[card_owner]:
                    problems.append(f"{e['turn']} 番に外側のトレーナー {e.get('via')} の効果で使ったカード {e['card']} が、使っている最中のプレイヤーの相手のトラッシュのカードではない")
                else:
                    discard[card_owner].remove(e["card"])
                outer_trainers.setdefault(e["player"], []).append(e.get("via"))
            else:
                from_hand(e, e["player"], e["card"])
            using_trainer[e["player"]] = e["card"]
        if kind == "place_starting_pokemon":
            for uid in (e["active"], *e["bench"]):
                from_hand(e, e["player"], uid)
                enter(uid)
            active_of[e["player"]] = ids[e["active"]]  # v0.46
        elif kind == "play_to_bench":
            from_hand(e, e["player"], e["card"])
            enter(e["card"])
            key = entry_opportunity(e["card"], from_hand=True)
            if key is not None:
                entry_due[ids[e["card"]]] = (e["turn"], key)  # v0.86: 手札から場に出したたねポケモンの使う機会（エンテイの［おたけび］）
        elif kind == "evolve":
            shifts.pop(e["pokemon_id"], None)  # v0.48: 進化したら［へんしょく］の記録は消える（別のポケモン。p.310）
            if state.in_play_def(e["from_card"]).is_baby_pokemon:
                baby_evolved.add(e["pokemon_id"])  # v0.114: ベイビィポケモンから進化した
            # v0.47: はたらいている［げんしのちから］（場のどこでも。ねむり・マヒ・こんらん・かがくへんかガスで消える）があれば、どの方法でも進化できない。重ねる前の場で求める
            preventing = [pid for pid in sorted(in_play) if working_continuous(pid, PreventEvolution)]
            if preventing:
                problems.append(f"{e['turn']} 番に、はたらいている進化できなくする特殊能力（ポケモン {preventing}）があるのに、ポケモン {e['pokemon_id']} が進化した")
            # v0.25: 通常の進化は「○○○○から進化」の名前が進化前のカードの名前（p.309・p.324）。trainer_card のある進化（ポケモン育て屋さん）は、
            # 使っている最中の 1 進化を飛ばして進化させるトレーナーの効果で、たねポケモンに系統の合う 2 進化カードを重ねた（p.259）
            below, upper, via = state.in_play_def(e["from_card"]), state.in_play_def(e["to_card"]), e.get("trainer_card")
            if via is None:
                # v0.114: たねポケモンカードを、進化先（印刷の名前）にその名前のあるベイビィポケモンに重ねる進化（GR-2000-P310-BABY-EVOLUTION）
                baby = below.is_baby_pokemon and upper.is_basic_pokemon and upper.name_ja in below.evolves_to
                if not baby and upper.evolves_from != below.name_ja:
                    problems.append(f"{e['turn']} 番の進化（{e['from_card']} → {e['to_card']}）で、{upper.name_ja} の進化元 {upper.evolves_from!r} が {below.name_ja} ではない")
            else:
                entry = state.effects.trainer_entry(state.cards[via].card_id) if via in state.cards else None
                if (entry is None or not entry.effect.skips_stage1_evolution or using_trainer.get(e["player"]) != via
                        or not below.is_basic_pokemon or skipped_stage1_basic(upper) != below.name_ja):
                    problems.append(
                        f"{e['turn']} 番の 1 進化を飛ばした進化（{e['from_card']} → {e['to_card']}、trainer_card {via!r}）が、使っている最中の"
                        "トレーナーの効果で、たねポケモンに系統の合う 2 進化カードを重ねたものではない"
                    )
            if e.get("source_zone") == "deck":
                # v0.42: ワザ（つきのちから）で、ワザを使ったプレイヤーの山札の進化カードを、手札を通さずに重ねた（山札は組み立て直さないので、持ち主・手札・
                # トラッシュ・場にないことで確かめる）。すぐあとに（進化の手順のログのあと）山札を切る
                uid = e["to_card"]
                if "power" in e:
                    # v0.44: ［うか］（特殊能力）。直前に持ち主の「おもて」のコイン（そのあいだに決定がある）。重ねるのは説明の名前のカード
                    effect = _power_effect(state, e["power"])
                    valid = isinstance(effect, CoinEvolveSelfFromDeck) and state.printed_def(uid).name_ja == effect.name \
                        and e["power"].partition("@power")[0] == state.cards[e["from_card"]].card_id
                    if isinstance(effect, (EvolveFromDeckByAttachedEnergyColor, EvolveFromDeckOnOtherEvolution)):
                        # v0.86: ［エナジーしんか］・［れんさしんか］。その特殊能力を持つポケモン自身を、山札の、そのポケモンの名前から進化するカードで進化させる
                        valid = e["power"].partition("@power")[0] == state.cards[e["from_card"]].card_id \
                            and state.printed_def(uid).evolves_from == state.printed_def(e["from_card"]).name_ja
                else:
                    # v0.44: たきのぼりしんか（EvolveSelfFromDeck。ワザを使ったポケモン自身を、説明の名前から進化するカードで進化させる）
                    # v0.84: しんかのうた（EachPlayerEvolutionSong）は、おたがいのプレイヤーが自分のポケモンを自分の山札のカードで進化させる
                    # v0.120: しんかのほうし（EvolveChosenNamedFromDeck。選んだ自分のポケモンごとに、山札のそのポケモンから進化するカードを重ねる）
                    valid = _same_attack(attack_window, e) and (
                        (e["player"] == attack_window["player"] and isinstance(_effect_of_event(state, e), (EvolveFromDeckOnHeads, EvolveSelfFromDeck,
                                                                                                           E.CoinHealAllThenEvolveSelfFromDeck,
                                                                                                           E.CoinSpreadDamageThenEvolveNamedFromDeck,
                                                                                                           E.EvolveChosenNamedFromDeck)))
                        or isinstance(_effect_of_event(state, e), EachPlayerEvolutionSong))
                if not valid or owner.get(uid) != e["player"] \
                        or uid in hand[e["player"]] or uid in discard[e["player"]] or in_play_now(uid) or pokemon_owner.get(e["pokemon_id"]) != e["player"]:
                    problems.append(f"{e['turn']} 番に山札から重ねた進化カード {uid} が、そのワザ（山札から進化させるワザ）の処理・山札のカードではない")
                if "power" in e or not isinstance(_effect_of_event(state, e), E.EvolveChosenNamedFromDeck):
                    shuffle_due = e  # v0.120: しんかのほうしは、選んだポケモンをすべて処理したあとに 1 回だけ切る（v120_problems）
            else:
                from_hand(e, e["player"], e["to_card"])
            ids[e["to_card"]] = e["pokemon_id"]
            top[e["pokemon_id"]] = e["to_card"]
            before = evolve_turns.get(e["pokemon_id"], [])
            if e["turn"] in devolve_turns.get(e["pokemon_id"], ()):
                # v0.50: 退化した番に、そのポケモンを進化させられるかは決まらない（DV2。エンジンが止める）
                problems.append(f"{e['turn']} 番に、その番に退化した場のポケモン {e['pokemon_id']} を進化させた（DV2）")
            elif before and before[-1] == e["turn"] and (e["pokemon_id"], e["turn"]) not in permitted:
                # v0.44: 同じ番の 2 回目の進化は、その前にトレーナー「サカキ」の許可（evolution_permission）があるときだけ
                problems.append(f"{e['turn']} 番に場のポケモン {e['pokemon_id']} を同じ番に 2 回進化させた（サカキの許可がない）")
            evolve_turns.setdefault(e["pokemon_id"], []).append(e["turn"])
            key = entry_opportunity(e["to_card"], from_hand="source_zone" not in e, on_bench=not is_active(e["pokemon_id"]))
            if key is not None:
                entry_due[e["pokemon_id"]] = (e["turn"], key)  # v0.43: 場に出たときの特殊能力の使う機会
        elif kind == "devolve":
            if state.in_play_def(e["to_card"]).is_baby_pokemon:
                baby_evolved.discard(e["pokemon_id"])  # v0.114: 退化してベイビィポケモンにもどった
            # v0.50: 退化（ミュウの「たいかビーム」・退化スプレー。docs/mew-devolution-spray-v0.50.md）。はがしたカード（上から順）が、ログから組み立てた重なりの上から
            # 続くカードで、持ち主の手札（たいかビーム）・トラッシュ（退化スプレー）に置く。たいかビームはワザの処理の中で 1 枚、退化スプレーは使っている最中のその
            # トレーナーで、使ったプレイヤーの場のポケモン
            pid = e["pokemon_id"]
            removed_cards = list(e.get("removed") or ())
            via = e.get("trainer_card")
            if e.get("power") is not None:
                # v0.122: ［かせきか］（特殊能力。選んだ自分の場のポケモンの進化カードすべてを持ち主の手札に。選んだポケモン・コインは v122_problems が確かめる）
                source_ok = isinstance(_power_effect(state, e["power"]), E.ChooseFossilEvolvedThenCoinDevolveAll) and e["destination"] == "hand"                     and e["by_player"] == e["player"] == turn_player
            elif via is None:
                devolver = _effect_of_event(state, e) if attack_window is not None and _same_attack(attack_window, e) else None
                source_ok = attack_window is not None and _same_attack(attack_window, e) and e["by_player"] == attack_window["player"] and (
                    isinstance(devolver, DevolveChosenPokemon) and e["destination"] == "hand" and len(removed_cards) == 1
                    # v0.116: げんしのしずく（相手の場の進化ポケモンの 1 枚を相手の山札に）・さいせい（ワザを使ったポケモンの進化カードすべてを自分のトラッシュに）
                    or isinstance(devolver, E.CoinDevolveOpponentEvolvedToDeck) and e["destination"] == "deck" and len(removed_cards) == 1 and e["player"] != e["by_player"]
                    or isinstance(devolver, E.HealAllThenRegressToBasic) and e["destination"] == "discard" and e["player"] == e["by_player"]
                    and pid == attack_window["pokemon_id"])
            else:
                trainer_entry = state.effects.trainer_entry(state.cards[via].card_id) if via in state.cards else None
                # v0.130: 錯乱ジムの「うら」で相手が借りて使った退化スプレー（借りたプレイヤーが、相手の番に自分の場のポケモンを退化させる。v0.57 の既存の処理）。ログから組み立てた
                # 使っているプレイヤーが借りたプレイヤーで、カードの持ち主がその相手のときだけ、番のプレイヤーでなくてよい（docs/trade-please-ownership-v0.130.md 10.3 節）
                borrowed_by = e["by_player"] if owner.get(via) == 1 - e["by_player"] and using_trainer.get(e["by_player"]) == via else None
                source_ok = using_trainer.get(e["by_player"]) == via and e["by_player"] == e["player"] and e["by_player"] in (turn_player, borrowed_by) \
                    and trainer_entry is not None and (isinstance(trainer_entry.effect, DevolveOwnPokemon) and e["destination"] == "discard"
                                                       # v0.80: 退化スプレーHYPER（1 枚を持ち主の手札に）
                                                       or isinstance(trainer_entry.effect, DevolveOneToHandWithBan) and e["destination"] == "hand"
                                                       and len(removed_cards) == 1)
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or not removed_cards or removed_cards[0] != top.get(pid) \
                    or e["from_card"] != removed_cards[0] or any(ids.get(uid) != pid or owner.get(uid) != e["player"] for uid in removed_cards) \
                    or ids.get(e["to_card"]) != pid or e["to_card"] in removed_cards or disguised.get(pid) is not None or not source_ok:
                problems.append(f"{e['turn']} 番の退化（ポケモン {pid}・はがしたカード {removed_cards}）が、ログから組み立てた重なり・ワザ・トレーナーと合わない")
            for uid in removed_cards:
                ids.pop(uid, None)
                if e["destination"] != "deck":  # v0.116: 山札にもどしたカード（山札は組み立て直さない）
                    (hand if e["destination"] == "hand" else discard)[e["player"]].append(uid)
            top[pid] = e["to_card"]
            shifts.pop(pid, None)  # 退化したら［へんしょく］の記録は消える（別のポケモン。p.324）
            once_used.difference_update({used for used in once_used if used[0] == pid and used[1] in removed_cards})
            devolve_turns.setdefault(pid, []).append(e["turn"])
            if via is not None:
                trainer_devolved.add((pid, e["turn"]))
            elif e.get("power") is not None:
                power_devolved.add((pid, e["turn"]))
        elif kind == "devolve_declined":
            # v0.50: 退化スプレーで 0 枚を選んだ（はがさない）。使っている最中のそのトレーナー
            if using_trainer.get(e["player"]) != e.get("trainer_card") or e["pokemon_id"] not in in_play or pokemon_owner.get(e["pokemon_id"]) != e["player"]:
                problems.append(f"{e['turn']} 番の退化スプレーの 0 枚（ポケモン {e['pokemon_id']}）が、使っている最中のトレーナー・自分の場のポケモンと合わない")
        elif kind == "bench_from_discard":
            # v0.51: トラッシュのたねポケモンのカードを、同じ uid のまま持ち主のベンチに出した（よみがえらせる・元気のかけら・ポケモンの笛。
            # docs/discard-to-bench-v0.51.md）。カードは持ち主（player）のトラッシュ（ログから組み立てた）にあり、トラッシュにある間のカードの定義がたねポケモン、
            # 持ち主のベンチに空きがあった。出どころは、今のワザ（よみがえらせる。選んだのはワザを使ったプレイヤー）か、使っている最中のトレーナー（元気のかけらは使った
            # プレイヤー自身の、ポケモンの笛は相手のトラッシュ）。場のポケモンの番号は次の番号（新しい番号。前に場にいたときのものは引き継がない）
            uid = e["card"]
            via = e.get("trainer_card")
            effect = None
            if via is None:
                effect = _effect_of_event(state, e) if attack_window is not None and _same_attack(attack_window, e) else None
                source_ok = isinstance(effect, BenchBasicFromEitherDiscard) and e["by_player"] == attack_window["player"] and "counters" not in e \
                    or isinstance(effect, E.BenchBabyOrBasicFromOpponentDiscardOrFail) and e["by_player"] == attack_window["player"] \
                    and e["player"] == 1 - e["by_player"] and "counters" in e \
                    or isinstance(effect, BenchBabyOrBasicFromOwnDiscardAttack) and e["by_player"] == attack_window["player"] \
                    and e["player"] == e["by_player"] and "counters" not in e
                # v0.116: よびもどす。v0.301（docs/audit-welcome-fire-v0.301.md）: むかえび（v0.84。自分のトラッシュから自分のベンチへ、カウンターをのせない）
            else:
                trainer_entry = state.effects.trainer_entry(state.cards[via].card_id) if via in state.cards else None
                effect = None if trainer_entry is None else trainer_entry.effect
                source_ok = using_trainer.get(e["by_player"]) == via and e["by_player"] == turn_player and (
                    (isinstance(effect, BenchBasicFromOwnDiscardWithCounters) and e["player"] == e["by_player"] and "counters" in e)
                    or (isinstance(effect, BenchBasicFromOpponentDiscard) and e["player"] == 1 - e["by_player"] and "counters" not in e)
                    # v0.71: ポケモンジム第1弾の元気のかけら（自分のトラッシュから、カウンターをのせずに出す。のせるのはすぐあとの trainer_place_damage_counters）
                    or (isinstance(effect, BenchBasicFromOwnDiscardThenCounters) and e["player"] == e["by_player"] and "counters" not in e)
                    # v0.73: 元気のかたまり（自分のトラッシュから、カウンターをのせずに出す。使うための条件のエネルギーカードのトラッシュのあと）
                    or (isinstance(effect, DiscardEnergyThenBenchBasicFromDiscard) and e["player"] == e["by_player"] and "counters" not in e))
            bench_count = sum(1 for pid in in_play if pokemon_owner.get(pid) == e["player"]) - (1 if active_of.get(e["player"]) in in_play else 0)
            call_back = isinstance(effect, E.BenchBabyOrBasicFromOpponentDiscardOrFail)  # v0.116: よびもどすはベイビィポケモンのカードも選べる
            baby_ok = call_back or isinstance(effect, BenchBabyOrBasicFromOwnDiscardAttack)  # v0.301: むかえびも
            if not source_ok or owner.get(uid) != e["player"] or uid not in discard[e["player"]] \
                    or not (state.printed_def(uid).is_basic_pokemon or baby_ok and state.printed_def(uid).is_baby_pokemon) \
                    or bench_count >= bench_limit_now() or (e["from_zone"], e["to_zone"]) != ("discard", "bench"):
                problems.append(f"{e['turn']} 番にトラッシュからベンチに出したカード {uid}（持ち主 {e['player']}）が、持ち主のトラッシュのたねポケモン・その効果の処理と合わない")
            if uid in discard[e["player"]]:
                discard[e["player"]].remove(uid)
            enter(uid)
            pid = ids[uid]
            if pid != e["to_pokemon_id"]:
                problems.append(f"{e['turn']} 番にトラッシュからベンチに出したポケモンの番号 {e['to_pokemon_id']} が、ログから組み立てた {pid} と違う")
            discard_entered[pid] = e["turn"]
            if "counters" in e and call_back:
                # v0.116: よびもどす。説明の数のダメージカウンターをのせた状態で出す
                if e["counters"] != effect.counters or e["damage"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番によびもどすで出したポケモン {pid} のダメージカウンター {e['counters']}・ダメージ {e['damage']} が、説明の {effect.counters} 個ではない")
                damage[pid] = e["damage"]
            elif "counters" in e:
                # 元気のかけら: カードの HP（トラッシュにある間の定義）の半分（切り捨て。ダメージカウンターの単位）をのせた状態で出す
                per = state.rules.damage_per_counter
                hp = state.printed_def(uid).hp
                if e["counters"] != hp // per // 2 or e["damage"] != e["counters"] * per:
                    problems.append(f"{e['turn']} 番に元気のかけらで出したポケモン {pid} のダメージカウンター {e['counters']} が、HP {hp} の半分（切り捨て）ではない")
                damage[pid] = e["damage"]
            if via is None:
                attack_window["discard_entered"] = pid
            elif isinstance(effect, BenchBasicFromOwnDiscardThenCounters):
                revive_then_counters = (pid, via, e["turn"])
        elif kind == "trainer_place_damage_counters":
            # v0.71: ポケモンジム第1弾の元気のかけら（GD1-017）。同じトレーナーでトラッシュからベンチに出したポケモンに、出したあとの今有効な最大HPの半分（切り捨て）の
            # ダメージカウンター（ダメージではない）。出したすぐあと・1 回だけ
            pid = e["pokemon_id"]
            per = state.rules.damage_per_counter
            if revive_then_counters != (pid, e.get("trainer_card"), e["turn"]) or prior is None or prior["kind"] != "bench_from_discard" \
                    or e["damage_before"] != damage[pid] or e["counters"] != max_hp_now(pid) // per // 2 or e["counters"] <= 0 \
                    or e["amount"] != e["counters"] * per or pokemon_owner.get(pid) != e["player"]:
                problems.append(f"{e['turn']} 番の trainer_place_damage_counters（ポケモン {pid}）が、元気のかけらで出したすぐあとに HP の半分（切り捨て）をのせる処理と合わない")
            revive_then_counters = None
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の trainer_place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind in ("bench_from_discard_none", "bench_from_discard_declined"):
            # v0.51: よみがえらせるで出せるカードがなかった（ワザの処理の中）・元気のかけら・ポケモンの笛で 0 枚を選んだ（使っている最中のトレーナー）
            if kind == "bench_from_discard_none":
                source_ok = attack_window is not None and _same_attack(attack_window, e) and isinstance(_effect_of_event(state, e), BenchBasicFromEitherDiscard) \
                    and e["player"] == attack_window["player"] and not any(
                        uid for p_index in (0, 1) for uid in discard[p_index]
                        if state.printed_def(uid).is_basic_pokemon
                        and sum(1 for pid in in_play if pokemon_owner.get(pid) == p_index) - (1 if active_of.get(p_index) in in_play else 0) < bench_limit_now())
                # v0.116: よびもどす（相手のトラッシュのベイビィ・たねポケモン。相手のベンチに空きがあり、出せるカードがない）
                source_ok = source_ok or (attack_window is not None and _same_attack(attack_window, e)
                                          and isinstance(_effect_of_event(state, e), E.BenchBabyOrBasicFromOpponentDiscardOrFail)
                                          and e["player"] == attack_window["player"]
                                          and not any(state.printed_def(uid).is_basic_pokemon or state.printed_def(uid).is_baby_pokemon
                                                      for uid in discard[1 - e["player"]]))
                # v0.84: むかえび（自分のトラッシュのベイビィ・たねポケモン。出せるカードがない）
                source_ok = source_ok or (attack_window is not None and _same_attack(attack_window, e)
                                          and isinstance(_effect_of_event(state, e), BenchBabyOrBasicFromOwnDiscardAttack)
                                          and e["player"] == attack_window["player"]
                                          and not any(state.printed_def(uid).is_basic_pokemon or state.printed_def(uid).is_baby_pokemon  # v0.301: ベイビィも出せる
                                                      for uid in discard[e["player"]]))
            else:
                via = e.get("trainer_card")
                trainer_entry = state.effects.trainer_entry(state.cards[via].card_id) if via in state.cards else None
                source_ok = trainer_entry is not None and isinstance(trainer_entry.effect, (BenchBasicFromOwnDiscardWithCounters, BenchBasicFromOpponentDiscard)) \
                    and using_trainer.get(e["by_player"]) == via and e["by_player"] == turn_player
            if not source_ok:
                problems.append(f"{e['turn']} 番の {kind} が、出せるカードのない「よみがえらせる」・使っている最中の元気のかけら・ポケモンの笛の処理と合わない")
        elif kind in ("counterattack", "counterattack_skipped"):
            # v0.10: 「はんげき」のダメージ（ワザを使ったポケモンへ。ワザによるダメージではない）
            target = e["attacker_pokemon_id"]
            if source_of(e) is None:
                # v0.12: 「ほのおのかべ」のダメージ（R団のファイヤーのワザ）を受けたポケモンの「はんげき」は、R団のファイヤーに与える
                problems.append(f"{e['turn']} 番の「はんげき」（ポケモン {e['pokemon_id']}）が、ダメージを与えたワザの処理の中にない（与える相手はワザを使ったポケモン）")
            amount = None
            if attack_window is not None:
                attack_window["counter_seen"] = True
                if not attack_window["due"]:
                    problems.append(f"{e['turn']} 番の「はんげき」（ポケモン {e['pokemon_id']}）が、はたらく理由（相手のワザのダメージを、はたらいている「はんげき」で受けた）なしにある")
                else:
                    pid, key, amount = attack_window["due"].pop(0)
                    if (e["pokemon_id"], e["power"]) != (pid, key) or ids.get(e["pokemon"]) != pid or e["player"] != pokemon_owner.get(pid):
                        problems.append(f"{e['turn']} 番の「はんげき」が、ダメージを受けたポケモン {pid} の {key} ではない（{e['pokemon_id']}・{e['power']}）")
            if target not in in_play:
                problems.append(f"{e['turn']} 番の「はんげき」を与える相手 {target} が場にいない")
                continue
            hp = max_hp_now(target)
            if kind == "counterattack_skipped":
                if e["reason"] != "knocked_out" or damage[target] < hp:
                    problems.append(f"{e['turn']} 番に、きぜつしていない相手 {target}（ダメージ {damage[target]}）に「はんげき」を与えなかった（{e['reason']}）")
                continue
            if damage[target] >= hp:
                problems.append(f"{e['turn']} 番に、すでに HP 以上のダメージの相手 {target} に「はんげき」を与えた（対象がいない。C15）")
            if amount is not None:
                # v0.46: 受けるポケモン（ワザを使ったポケモン）の、受けるダメージを変える常にはたらく特殊能力（ふしぎなバリアー・なぞのかべ）を当てはめた量
                problems.extend(received_power_problems(e, target, e["pokemon_id"], amount))
            damage[target] += e["amount"]
            if damage[target] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の counterattack のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[target]} と違う")
            if e["knocked_out"] != (damage[target] >= hp):
                problems.append(f"{e['turn']} 番の「はんげき」のきぜつの印 {e['knocked_out']} が、ログから組み立てたダメージ {damage[target]} と合わない")
            if damage[target] >= hp and attack_window is not None:
                attack_window["counter_ko"] = target
        elif kind in ("retaliation", "retaliation_skipped"):
            # v0.12: 「ほのおのかべ」（相手のワザによるダメージを受けたとき、ダメージを与えた相手の対戦ポケモンに 10。R団のファイヤーのワザ）
            holder, target = e["pokemon_id"], e["attacker_pokemon_id"]
            if attack_window is None or (e["trigger"], e["attacker"], target) != (
                attack_window["effect"], attack_window["player"], attack_window["pokemon_id"]
            ):
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」（ポケモン {holder}）が、ダメージを与えたワザの処理の中にない（W14）")
                continue
            if not attack_window["ret_due"] or attack_window["ret_due"][0][0] != holder:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」（ポケモン {holder}）が、はたらく理由（相手のワザのダメージを、効果がはたらいているポケモンが受けた）なしにある（W4・W11・W13）")
                info, received_damage = active_retaliation(holder, e["turn"]), None
            else:
                _, info, received_damage = attack_window["ret_due"].pop(0)
            if info is None or pokemon_owner.get(holder) != e["player"] or ids.get(e["pokemon"]) != holder or info["source_card"] != e["source_card"]:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」（ポケモン {holder}）に、今の番にはたらく効果（ログの persistent_effect_added）がない（W4・W5）")
            elif e["effect"] != info["effect"]:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のワザ {e['effect']} が、効果を与えたワザ {info['effect']} と違う")
            if target not in in_play:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」を与える相手 {target} が場にいない")
                continue
            hp = max_hp_now(target)
            entry = state.effects.attack_entry(*_attack_key(e["effect"]))
            terms = getattr(entry.effect, "retaliation_terms", None) if entry is not None else None
            # v0.45: 倍数とはたらくときのコインのある効果（クロスカウンター）は 4 つの値（v0.44 までの効果は 2 つ）
            basis, fixed, multiplier, on_heads = (tuple(terms()) + (1, False))[:4] if terms is not None else (None, None, 1, False)
            scaled = multiplier != 1 or on_heads
            coin = prior or {}
            heads_coin = (coin.get("kind"), coin.get("source"), coin.get("player"), coin.get("pokemon_id"), coin.get("effect")) == (
                "coin_flip", "attack", e["player"], holder, e["effect"])
            if kind == "retaliation_skipped":
                if e["reason"] == RETALIATION_COIN_TAILS:
                    # v0.45: クロスカウンターのコインが「うら」（与えない）。直前に効果を持つポケモンの持ち主の「うら」のコインがある
                    if not on_heads or not heads_coin or coin.get("result") != "tails" or e.get("received_damage") != received_damage \
                            or damage[target] >= hp:
                        problems.append(f"{e['turn']} 番のクロスカウンターの「うら」（ポケモン {holder}）の直前に持ち主の「うら」のコインがない・受けたダメージが合わない")
                elif e["reason"] != "knocked_out" or damage[target] < hp:
                    problems.append(f"{e['turn']} 番に、きぜつしていない相手 {target}（ダメージ {damage[target]}）に「ほのおのかべ」・「こうらがえし」を与えなかった（{e['reason']}）")
                elif coin.get("kind") == "coin_flip" and coin.get("effect") == e["effect"] and coin.get("pokemon_id") == holder:
                    problems.append(f"{e['turn']} 番に、すでに HP 以上の相手 {target} への返す効果のコインを投げた（C15）")
                continue
            if damage[target] >= hp:
                problems.append(f"{e['turn']} 番に、すでに HP 以上のダメージの相手 {target} に「ほのおのかべ」・「こうらがえし」を与えた（対象がいない。W23）")
            expected_kind = RETALIATION_RECEIVED_SCALED_KIND if scaled else RETALIATION_KINDS.get(basis)
            if info is not None and basis is not None and info["kind"] != expected_kind:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」の効果の種類 {info['kind']} が、ワザ {e['effect']} の登録と違う")
            if on_heads and (not heads_coin or coin.get("result") != "heads" or e.get("coin") != "heads"):
                problems.append(f"{e['turn']} 番のクロスカウンター（ポケモン {holder}）の直前に、持ち主の「おもて」のコインがない（LD-PMCG5-054-ATK0）")
            if scaled:
                # v0.45: 基本となるダメージは、受けたダメージ（きっかけのダメージのログの最終ダメージ）の multiplier 倍
                if (e.get("basis"), e.get("received_damage"), e.get("multiplier")) != (basis, received_damage, multiplier) \
                        or received_damage is None or e["amount"] != received_damage * multiplier:
                    problems.append(f"{e['turn']} 番のクロスカウンターの量 {e['amount']}（{e.get('received_damage')}・{e.get('multiplier')}）が、受けたダメージ"
                                    f" {received_damage} の {multiplier} 倍と違う")
            elif basis == RETALIATION_FIXED:
                if e["amount"] != fixed or "basis" in e or "received_damage" in e:
                    problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」の量 {e['amount']} が、ワザ {e['effect']} の登録と違う（W14）")
            elif basis == RETALIATION_RECEIVED:
                # v0.13: 「こうらがえし」。基本となるダメージは、きっかけのダメージのログの最終ダメージ（受けたダメージ）と同じ（S9・S10）
                if (e.get("basis"), e.get("received_damage")) != (basis, received_damage) or e["amount"] != received_damage \
                        or "multiplier" in e or "coin" in e:
                    problems.append(
                        f"{e['turn']} 番の「こうらがえし」の量 {e['amount']}（{e.get('basis')}・{e.get('received_damage')}）が、受けたダメージ"
                        f" {received_damage} と違う（S9・S10）"
                    )
            else:
                problems.append(f"{e['turn']} 番の「ほのおのかべ」・「こうらがえし」のワザ {e['effect']} に、ダメージを返す効果が登録されていない（W14）")
            attack_window["ret"] = {
                "effect": e["effect"], "player": e["player"], "pokemon_id": holder, "reception": {}, "amount": e["amount"], "damage_seen": False,
            }
            attack_window["ret_seen"] = True
        elif kind == "persistent_effect_skipped":
            # v0.12: ワザを使ったポケモンが相手の「はんげき」で HP 以上になったので、自分に与える持続する効果を与えなかった
            pid = e["pokemon_id"]
            if attack_window is None or pid != attack_window["pokemon_id"] or pid not in in_play or damage[pid] < max_hp_now(pid):
                problems.append(f"{e['turn']} 番に、きぜつしていないポケモン {pid} の持続する効果（{e['persistent_effect']}）を与えなかった")
        elif kind == "energy_returned_to_hand":
            # v0.82: 場からトラッシュに置かれたエネルギーカードを、持ち主の手札にもどす（リサイクルエネルギー・エコロジム）。すぐ前に同じカードをトラッシュに置いた
            # （ログから組み立てたトラッシュにある）・理由と原因が合う（リサイクルエネルギーは登録の実装、エコロジムは相手が使ったワザ・特殊能力・トレーナー）
            reasons = tuple(e["reasons"])
            definition = state.printed_def(e["card"])
            recycle = definition.is_special_energy and getattr(state.effects.energy_effect(definition), "returns_from_play", False)
            ecogym_ok = e["cause"] in ("attack", "power", "trainer") and e.get("by_player") not in (None, e["player"]) and e.get("stadium_card") is not None
            if e["card"] not in discard[e["player"]] or owner.get(e["card"]) != e["player"] or not reasons \
                    or not set(reasons) <= {"recycle_energy", "ecogym"} or ("recycle_energy" in reasons) != recycle or ("ecogym" in reasons and not ecogym_ok):
                problems.append(f"{e['turn']} 番に手札にもどしたエネルギーカード {e['card']} が、ログから組み立てたトラッシュにない・理由 {reasons}（{e['cause']}）が合わない")
            else:
                discard[e["player"]].remove(e["card"])
                hand[e["player"]].append(e["card"])
        elif kind == "return_to_hand":
            # v0.12: 「ふしちょう」でトラッシュから手札に加えたカード（きぜつしたポケモンのカード 1 枚だけ。P22〜P24）
            if e["card"] not in discard[e["player"]] or owner.get(e["card"]) != e["player"] or state.printed_def(e["card"]).category != "pokemon":
                problems.append(f"{e['turn']} 番に手札に加えたカード {e['card']} が、ログから組み立てたプレイヤー {e['player']} のトラッシュのポケモンのカードにない")
            else:
                discard[e["player"]].remove(e["card"])
                hand[e["player"]].append(e["card"])
        elif kind in ("ko_prevention_declined", "ko_prevention_declared", "ko_prevented", "ko_prevention_failed"):
            # v0.11: 相手のワザによるダメージで「きぜつ」するときに使える特殊能力（サカキのカイリキーの「こんじょう」）
            pid = e["pokemon_id"]
            if attack_window is None:
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）が、相手のワザのあとのきぜつの判定の中にない（G3・G7）")
                continue
            by_attacker = e["player"] == attack_window["player"]  # v0.12: 「ほのおのかべ」のダメージで HP 以上になったワザを使ったポケモン
            if pid not in in_play or ids.get(e["pokemon"]) != pid or pokemon_owner.get(pid) != e["player"] or (
                by_attacker and (pid != attack_window["pokemon_id"] or attack_window["ret"] is None)
            ):
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）が、相手のワザ（「ほのおのかべ」・「こうらがえし」を含む）のダメージを受けた場のポケモンではない（G4・G15）")
                continue
            gkey, geffect, gpower = guts_power(pid)
            hp = max_hp_now(pid)
            if gkey is None or gkey != e["power"]:
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind} の特殊能力 {e['power']} が、ポケモン {pid} のいちばん上のカードの「こんじょう」ではない")
                continue
            if kind in ("ko_prevention_declined", "ko_prevention_declared"):
                if attack_window["ko_offer"] is not None:
                    problems.append(f"{e['turn']} 番のワザで、「こんじょう」を使うかの決定が 2 回以上（ポケモン {attack_window['ko_offer']}・{pid}。G14）")
                if attack_window["knocked"]:
                    problems.append(f"{e['turn']} 番のワザで、きぜつの処理（ポケモン {sorted(attack_window['knocked'])}）のあとに「こんじょう」の {kind} がある（G32）")
                attack_window["ko_offer"] = pid
                attack_window["ko_result"] = "declined" if kind == "ko_prevention_declined" else "declared"
                if pid not in attack_window["ko_able"]:
                    problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）の前に、そのワザのダメージを受けたログがない（G3〜G7）")
                elif attack_window["ko_able"][pid] is not None:
                    problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）: ダメージを受けるとき {attack_window['ko_able'][pid]} 状態だった（使えない。G25〜G27）")
                gases = [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(gpower)]
                if gases:
                    problems.append(f"{e['turn']} 番に、はたらいている「かがくへんかガス」（ポケモン {gases}）に消されている「こんじょう」（ポケモン {pid}）の {kind} がある（G31）")
                if damage[pid] < hp:
                    problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）: ログから組み立てたダメージ {damage[pid]} が HP {hp} 未満（G2）")
                if e["total_damage"] != damage[pid]:
                    problems.append(f"{e['turn']} 番の {kind} のダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            coin = prior or {}
            if attack_window["ko_offer"] != pid or attack_window["ko_result"] != "declared":
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）の前に、そのワザでの宣言（ko_prevention_declared）がない")
            attack_window["ko_result"] = "heads" if kind == "ko_prevented" else "tails"
            if (coin.get("kind"), coin.get("source"), coin.get("player"), coin.get("pokemon_id"), coin.get("effect"), coin.get("result")) != (
                "coin_flip", "power", e["player"], pid, e["power"], e["result"]
            ) or e["result"] != attack_window["ko_result"]:
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）の直前に、持ち主の同じ結果のコインがない・結果が合わない（G15・G17〜G19）")
            if damage[pid] < hp:
                problems.append(f"{e['turn']} 番の「こんじょう」の {kind}（ポケモン {pid}）: ログから組み立てたダメージ {damage[pid]} が HP {hp} 未満")
            if kind == "ko_prevented":
                if e["damage_before"] != damage[pid]:
                    problems.append(f"{e['turn']} 番の ko_prevented の前のダメージ {e['damage_before']} が、ログから組み立てた {damage[pid]} と違う")
                damage[pid] = e["total_damage"]
                if e["total_damage"] != hp - geffect.remaining_hp or e.get("remaining_hp") != geffect.remaining_hp:
                    problems.append(f"{e['turn']} 番の「こんじょう」の「おもて」のあとのダメージ {e['total_damage']} が、残り HP {geffect.remaining_hp}（ダメージ {hp - geffect.remaining_hp}）ではない（G18・G20）")
            elif e["total_damage"] != damage[pid]:
                problems.append(f"{e['turn']} 番の ko_prevention_failed のダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う（「うら」はダメージを変えない。G19）")
        elif kind == "drain_heal_declined":
            # v0.72: きゅうけつ（「取りのぞいてよい」）で取りのぞかなかった。登録の実装が DamageAndOptionalFullDrain で、与えたぶんのカウンターの数・取りのぞけるカウンターがあったこと
            # （なければ決定を出さない）を確かめる。ダメージは変えない
            per = state.rules.damage_per_counter
            entry = state.effects.attack_entry(*_attack_key(e["effect"]))
            if entry is None or not isinstance(entry.effect, DamageAndOptionalFullDrain) or e["dealt"] <= 0 or e["drain_counters"] != e["dealt"] // per \
                    or damage[e["pokemon_id"]] // per <= 0:
                problems.append(f"{e['turn']} 番の drain_heal_declined（ワザ {e['effect']}・与えたダメージ {e['dealt']}）が、取りのぞいてよいワザの決定の答えと合わない")
        elif kind == "tool_heal":
            # v0.81: きのみ・おうごんのみ（ポケモンチェックの 1。ついているどうぐの登録の数だけとりのぞく。のっている数がその数以上）
            pid = e["pokemon_id"]
            per = state.rules.damage_per_counter
            effect = _trainer_effect_of(state, e["card"])
            if e["card"] not in tools_on.get(pid, ()) or not isinstance(effect, CounterBerry) or e["counters"] != effect.counters \
                    or damage[pid] < effect.counters * per:
                problems.append(f"{e['turn']} 番の tool_heal（ポケモン {pid}・カード {e['card']}）が、ついているきのみの処理と合わない")
            damage[pid] -= e["counters"] * per
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の tool_heal のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "focus_band":
            # v0.81: きあいのハチマキ（きぜつの判定の窓。持ち主のコインのすぐあと。「おもて」なら残りHP 10）
            pid = e["pokemon_id"]
            if e["card"] not in tools_on.get(pid, ()) or not isinstance(_trainer_effect_of(state, e["card"]), FocusBand) or damage[pid] < hp_of(pid) \
                    or prior is None or (prior["kind"], prior.get("source"), prior.get("card"), prior.get("result")) != ("coin_flip", "trainer", e["card"], e["result"]) \
                    or e["survived"] != (e["result"] == "heads"):
                problems.append(f"{e['turn']} 番の focus_band（ポケモン {pid}）が、HP 以上のポケモンについているきあいのハチマキのすぐ前のコインと合わない")
            if e["survived"]:
                damage[pid] = hp_of(pid) - 10
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の focus_band のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "knockout_survived":
            # v0.110: こらえる・こうてつか（きぜつの判定の窓。コインも決定もない）。HP 以上のポケモンを、ログから組み立てた今有効な最大HP − 残りHP にする（効果・範囲・期間は v110_problems）
            pid = e["pokemon_id"]
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid or damage[pid] < hp_of(pid) or e["damage_before"] != damage[pid]:
                problems.append(f"{e['turn']} 番の knockout_survived（ポケモン {pid}）の前のダメージ {e['damage_before']} が、ログから組み立てた HP 以上の場のポケモンのダメージ {damage[pid]} と合わない")
            damage[pid] = max(0, hp_of(pid) - e["remaining_hp"])
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の knockout_survived のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]}（残りHP {e['remaining_hp']}）と違う")
        elif kind == "counter_claw":
            # v0.81: はんげきのツメ（持ち主のコインのすぐあと）
            if e["card"] not in tools_on.get(e["pokemon_id"], ()) or not isinstance(_trainer_effect_of(state, e["card"]), CounterClaw) \
                    or prior is None or (prior["kind"], prior.get("source"), prior.get("card"), prior.get("result")) != ("coin_flip", "trainer", e["card"], e["result"]):
                problems.append(f"{e['turn']} 番の counter_claw（ポケモン {e['pokemon_id']}）が、ついているはんげきのツメのすぐ前のコインと合わない")
        elif kind == "tool_damage_counters":
            # v0.81: はんげきのツメの「おもて」（相手の対戦ポケモンにダメージカウンター。ダメージではない）
            target = e["target_pokemon_id"]
            per = state.rules.damage_per_counter
            if prior is None or prior["kind"] != "counter_claw" or prior["result"] != "heads" or prior["card"] != e["card"] or target not in in_play \
                    or active_of.get(e["target_player"]) != target:
                problems.append(f"{e['turn']} 番の tool_damage_counters（ポケモン {target}）が、すぐ前の「おもて」のはんげきのツメの相手の対戦ポケモンではない")
            damage[target] += e["counters"] * per
            if damage[target] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の tool_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[target]} と違う")
        elif kind == "tool_move_energy":
            # v0.81: 学習装置（きぜつする対戦ポケモンの基本エネルギーカードを、学習装置をつけたポケモンへ）
            source, holder = e["source_pokemon_id"], e["pokemon_id"]
            if e["card"] not in tools_on.get(holder, ()) or not isinstance(_trainer_effect_of(state, e["card"]), ExpAll) or e["energy"] not in energy.get(source, []) \
                    or not state.printed_def(e["energy"]).is_basic_energy or damage[source] < hp_of(source):
                problems.append(f"{e['turn']} 番の tool_move_energy（{source} → {holder}）が、学習装置のつけ替えと合わない")
            else:
                energy[source].remove(e["energy"])
                energy.setdefault(holder, []).append(e["energy"])
        elif kind == "exp_all_declined":
            if e["card"] not in tools_on.get(e["pokemon_id"], ()) or not isinstance(_trainer_effect_of(state, e["card"]), ExpAll):
                problems.append(f"{e['turn']} 番の exp_all_declined（ポケモン {e['pokemon_id']}）が、ついている学習装置の決定ではない")
        elif kind == "attach_trainer":
            if is_pokemon_tool_card(state, e["card"]):
                if tools_on.get(e["pokemon_id"]):
                    problems.append(f"{e['turn']} 番に、ポケモンのどうぐのついているポケモン {e['pokemon_id']} に、ポケモンのどうぐ {e['card']} をつけた")
                tools_on.setdefault(e["pokemon_id"], []).append(e["card"])
        elif kind in ("darkness_energy_damage", "darkness_energy_counters"):
            # v0.78: ポケモンチェックの悪エネルギー（ダメージ・ダメージカウンター）。ついている悪エネルギーのカードで、ダメージは 10 から鋼エネルギー（NIP1X-010）の数 × 10 を
            # 引いた数（0 より小さくしない）、ダメージカウンターは 1 個
            pid = e["pokemon_id"]
            per = state.rules.damage_per_counter
            card = state.card_def(e["energy"])
            effect = state.effects.energy_effect(card) if card.is_special_energy else None
            if e["energy"] not in energy.get(pid, ()) or effect is None or not effect.pokemon_check_penalty:
                problems.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）のカード {e['energy']} が、そのポケモンについている悪エネルギーではない")
            if kind == "darkness_energy_damage":
                reducers = tuple(e.get("energy_reduction", ()))
                if any(uid not in energy.get(pid, ()) for uid in reducers) or e["amount"] != max(0, 10 - per * len(reducers)) \
                        or e.get("amount_before", 10) != 10:
                    problems.append(f"{e['turn']} 番の悪エネルギーのダメージ {e['amount']}（ポケモン {pid}）が、ついている鋼エネルギー {reducers} と合わない")
                damage[pid] += e["amount"]
            else:
                damage[pid] += e["counters"] * per
                if e["counters"] != 1:
                    problems.append(f"{e['turn']} 番の悪エネルギーのダメージカウンター {e['counters']}（ポケモン {pid}）が 1 個ではない")
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の {kind} のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "conductivity":
            # v0.86: ［かんでん］。相手プレイヤーが手札からエネルギーカードをつけたポケモンに、特殊能力のダメージ（弱点・抵抗力を計算しない。受けるダメージを変える特殊能力・
            # 鋼エネルギーは amount_before・received_modifiers）。発生源は相手の場の、はたらいている［かんでん］を持つポケモン
            pid, holder = e["target_pokemon_id"], e["pokemon_id"]
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, DamageOnOpponentHandEnergyAttach) or pokemon_owner.get(pid) != e["target_player"] or pokemon_owner.get(holder) != e["player"] \
                    or e["player"] == e["target_player"] or e["energy"] not in energy.get(pid, ()) or e.get("amount_before", e["amount"]) != effect.amount:
                problems.append(f"{e['turn']} 番の［かんでん］（ポケモン {holder} → {pid}）が、相手の場のポケモンにつけたエネルギーカードへの反応と合わない")
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の［かんでん］のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind in ("damage", "poison_damage", "confusion_damage", "drain_heal", "remove_damage_counters", "remove_all_damage_counters"):
            pid = e["pokemon_id"] if "pokemon_id" in e else ids[e["pokemon"]]
            if kind == "drain_heal":
                # v0.32: とりのぞく数は登録の実装で決まる（メガドレインは与えたダメージの半分の切り上げ、やどりぎのタネは決まった数、きゅうけつは与えたぶん）。
                # 実際にとりのぞくのは、のっている数まで
                per = state.rules.damage_per_counter
                entry = state.effects.attack_entry(*_attack_key(e["effect"]))
                effect = entry.effect if entry is not None else None
                # v0.86: ダークドレインは、相手の場のポケモンに実際に与えたダメージの合計ぶん（drain_heal の dealt）
                # v0.105: ハイパーリバース・サイコリーフも与えたぶん（v105_problems が与えたダメージ・受ける判定も照らす）
                expected = (e["dealt"] // per if isinstance(effect, (DamageAndFullDrain, DamageAndOptionalFullDrain, CoinPerOpponentPokemonDamageThenHealDealt,
                                                                     E.DefenderEnergyUnitsDamageAndFullDrain, E.CoinsPerDefenderEnergyBonusAndFullDrain)) else (e["dealt"] // per + 1) // 2 if isinstance(effect, (DamageAndDrain, DamageDrainThenPoison))
                            else effect.counters if isinstance(effect, DamageAndRemoveCounters) else None)
                if expected is None or e["drain_counters"] != expected or e["dealt"] <= 0 \
                        or e["counters"] != min(e["drain_counters"], damage[pid] // per) or e["amount"] != e["counters"] * per:
                    problems.append(f"{e['turn']} 番の drain_heal（ワザ {e['effect']}・与えたダメージ {e['dealt']}）のとりのぞく数 {e['drain_counters']}・{e['counters']} が"
                                    f"登録の実装 {type(effect).__name__} と合わない（ログのダメージ {damage[pid]}）")
            if kind in ("drain_heal", "remove_all_damage_counters"):
                damage[pid] -= e["amount"]
            elif kind == "remove_damage_counters":
                damage[pid] -= e["counters"] * state.rules.damage_per_counter
            else:
                damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の {kind} のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "attach_energy":
            from_hand(e, e["player"], e["energy"])
            energy[ids[e["target"]]].append(e["energy"])
            attached_this_turn += 1
            if "energy2" in e:
                # v0.59: カツラの効果で、手札の「炎」エネルギーカード 2 枚を 1 回の通常の操作でつけた（この番の枚数の上限が 1 枚多い）
                from_hand(e, e["player"], e["energy2"])
                energy[ids[e["target"]]].append(e["energy2"])
                attached_this_turn += 1
                blaine_turns.add(e["turn"])
                if attached_this_turn != 2 or "trainer_card" not in e:
                    problems.append(f"{e['turn']} 番のカツラの 2 枚のつけかたが、この番の最初の通常の操作ではない・カツラのカードがない")
            if attached_this_turn > state.rules.energy_attachments_per_turn + (1 if e["turn"] in blaine_turns else 0):
                problems.append(f"{e['turn']} 番に手札からエネルギーをつける通常の操作が {attached_this_turn} 枚")
            if attached_this_turn == (2 if "energy2" in e else 1) and power_attached_this_turn:
                # v0.6 の R13（原典で決められない。エンジンは UNRESOLVED_ATTACH_AFTER_POWER_ATTACH で止める）
                problems.append(f"{e['turn']} 番に、特殊能力で手札からつけたあとで通常の操作でつけた（R13 は止めるはず）")
        elif kind == "pokemon_power":
            declared = (e["turn"], e["player"], e["pokemon_id"])
            power_card = e.get("card", top.get(e["pokemon_id"]))  # v0.49: のせたカードの特殊能力ならそのカード（ログの card）
            declared_key = f"{state.cards[power_card].card_id}@power{e['power_index']}" if power_card is not None else None
            # v0.137: 場に出たときの特殊能力の答え（記録した使う機会に当たったもの）は、番でない持ち主のものでもよい（v0.96。相手のエリカの香水でベンチに出させられた
            # アンノーン[E] の［ENGAGE］は、持ち主が相手の番に答える）
            outside_turn_entry = "entry" in e and entry_answer_ok
            if (e["player"] != turn_player and not outside_turn_entry) or pokemon_owner.get(e["pokemon_id"]) != e["player"] or e["pokemon_id"] not in in_play:
                problems.append(f"{e['turn']} 番の特殊能力の宣言（ポケモン {e['pokemon_id']}）が、番のプレイヤーの場のポケモンではない")
                continue
            # v0.8: 宣言した時点の場で、宣言しない特殊能力でないこと・はたらいているかがくへんかガスに消されていないこと
            definition = state.in_play_def(power_card)
            if power_card != top[e["pokemon_id"]] and disguised.get(e["pokemon_id"]) != power_card:
                problems.append(f"{e['turn']} 番の特殊能力の宣言のカード {power_card}（ポケモン {e['pokemon_id']}）が、いちばん上のカードでも「ばける」でのせたカードでもない")
            power = definition.powers[e["power_index"]] if 0 <= e["power_index"] < len(definition.powers) else None
            if power is None or power.name_ja != e["power"]:
                problems.append(f"{e['turn']} 番の特殊能力の宣言 {e['power']!r} が、ポケモン {e['pokemon_id']} のいちばん上のカードの特殊能力ではない")
                continue
            effect = state.effects.power_effect(definition.id, power)
            # v0.86: かならずはたらく反応の特殊能力（［いなびかり］。TriggeredPower の forced）も、ログ pokemon_power の forced（宣言ではない）
            forced = isinstance(effect, (EntryPower, TriggeredPower)) and effect.forced
            if forced != bool(e.get("forced")):
                # v0.85: かならずはたらく場に出たときの特殊能力（［あばれんぼう］）は、ログ pokemon_power の forced（使う機会の答えではない）
                problems.append(f"{e['turn']} 番の特殊能力「{power.name_ja}」の宣言の forced {e.get('forced')!r} が、かならずはたらく特殊能力かと合わない")
            if effect is not None and not effect.declared and not forced:
                problems.append(f"{e['turn']} 番に、常にはたらいていて宣言しない特殊能力「{power.name_ja}」の宣言がある")
            if ("entry" in e) != isinstance(effect, EntryPower):
                # v0.43: 場に出たときの特殊能力は、使う機会の答えとしてだけ宣言する（番の中の宣言（UsePokemonPower）では使えない）
                problems.append(f"{e['turn']} 番の特殊能力「{power.name_ja}」の宣言の entry {e.get('entry')!r} が、場に出たときの特殊能力かと合わない")
            gases = [pid for pid, gas in working_gases() if gas.suppresses(power)]
            if gases:
                problems.append(f"{e['turn']} 番に、はたらいている「かがくへんかガス」（ポケモン {gases}）に消されている特殊能力「{power.name_ja}」を使った")
            continue
        elif kind == "entry_power_declined":
            # v0.43: 場に出たときの特殊能力を使わなかった（使う機会の答え。番のプレイヤーの場のポケモン）
            definition = state.in_play_def(top[e["pokemon_id"]]) if e["pokemon_id"] in top else None
            power = definition.powers[e["power_index"]] if definition is not None and 0 <= e["power_index"] < len(definition.powers) else None
            if power is None or power.name_ja != e["power"] or not isinstance(state.effects.power_effect(definition.id, power), EntryPower) \
                    or e["player"] != turn_player or pokemon_owner.get(e["pokemon_id"]) != e["player"]:
                problems.append(f"{e['turn']} 番の entry_power_declined（ポケモン {e['pokemon_id']}）が、番のプレイヤーの場に出たときの特殊能力ではない")
        elif kind == "power_damage":
            # v0.43: こっそりかみつく。相手の場のポケモン 1 匹に、特殊能力によるダメージ（ワザによるダメージの計算をしない。登録の量）。HP 以上になったら、すぐあとに
            # timing power のきぜつ
            effect = _power_effect(state, e["power"])
            target = e["target_pokemon_id"]
            # v0.114: ［わんぱくパンチ］（コインの「おもて」で相手の対戦ポケモンに登録の量。ログから組み立てた相手のバトル場のポケモン）
            bratty = isinstance(effect, E.CoinDamageOpponentActiveThenEndTurn) and active_of.get(1 - e["player"]) == target
            if not (isinstance(effect, DamageOpponentPokemonOnEntry) or bratty) or target not in in_play \
                    or pokemon_owner.get(target) != 1 - e["player"] or e["target_player"] != 1 - e["player"] or pokemon_owner.get(e["pokemon_id"]) != e["player"]:
                problems.append(f"{e['turn']} 番の power_damage（{e['power']} → ポケモン {target}）が、場に出たときに相手の場のポケモンにダメージを与える特殊能力の処理と合わない")
            else:
                problems.extend(received_power_problems(e, target, e["pokemon_id"], effect.amount))  # v0.46
                damage[target] += e["amount"]
                if damage[target] != e["total_damage"] or (damage[target] >= max_hp_now(target)) != e["knocked_out"]:
                    problems.append(f"{e['turn']} 番の power_damage のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[target]} と違う")
                if damage[target] >= max_hp_now(target):
                    power_ko_due = target
        elif kind in ("recover_pokemon", "recover_pokemon_none"):
            # v0.43: つりあげる。自分のトラッシュのポケモンのカード（同じカードは 1 回まで・最大 3 枚）を見せて手札に加える。加えるものがないのは、トラッシュに
            # ポケモンのカードがないときだけ
            effect = _power_effect(state, e["power"])
            player = e["player"]
            cards = tuple(e.get("cards", ()))
            if not isinstance(effect, RecoverPokemonFromDiscardOnEntry) or pokemon_owner.get(e["pokemon_id"]) != player:
                problems.append(f"{e['turn']} 番の {kind} の特殊能力 {e['power']} が、トラッシュのポケモンのカードを手札に加える特殊能力ではない")
            elif kind == "recover_pokemon_none":
                if any(state.printed_def(uid).category == "pokemon" for uid in discard[player]):
                    problems.append(f"{e['turn']} 番の recover_pokemon_none のとき、ログから組み立てたトラッシュにポケモンのカードがある")
            elif not 1 <= len(cards) <= effect.max_cards or len(set(cards)) != len(cards) or any(
                    uid not in discard[player] or owner.get(uid) != player or state.printed_def(uid).category != "pokemon" for uid in cards):
                problems.append(f"{e['turn']} 番に手札に加えたカード {cards} が、ログから組み立てたトラッシュのポケモンのカード（最大 {effect.max_cards} 枚）ではない")
            else:
                for uid in cards:
                    discard[player].remove(uid)
                    hand[player].append(uid)
        elif kind == "special_condition_prevented" and "persistent_effect" in e:
            # v0.84: 「きらめきタッチ」の効果（持続する効果）で特殊状態にならなかった。バトル場のポケモンで、その時点で同じポケモンに効果がある（与えたログがあり、
            # そのあとに消したログがない）
            if not is_active(e["pokemon_id"]) or e["condition"] not in ("poison", "sleep", "paralysis", "confusion") \
                    or pokemon_owner.get(e["pokemon_id"]) != e["player"] or not _persistent_effect_live(state, e):
                problems.append(f"{e['turn']} 番の special_condition_prevented（ポケモン {e['pokemon_id']}・{e['persistent_effect']}）が、効果のあるバトル場のポケモンではない")
        elif kind == "special_condition_prevented":
            # v0.46: ［めんえき］で特殊状態にならなかった（状態は変わらない）。バトル場のポケモンで、その時点ではたらいている特殊能力
            powers = [key for key, _, _ in working_continuous(e["pokemon_id"], SpecialConditionImmunity)]
            if not is_active(e["pokemon_id"]) or e["power"] not in powers or e["condition"] not in ("poison", "sleep", "paralysis", "confusion") \
                    or pokemon_owner.get(e["pokemon_id"]) != e["player"]:
                problems.append(f"{e['turn']} 番の special_condition_prevented（ポケモン {e['pokemon_id']}・{e['power']}）が、はたらいている［めんえき］を持つバトル場のポケモンではない")
        elif kind == "attach_energy_from_hand":
            # v0.46: せいちょう。コインの「おもて」のあと、ワザを使ったプレイヤーの手札の、登録のタイプの基本エネルギーカード（1〜最大枚数）をワザを使ったポケモンにつける
            # （手札からつける通常の操作・特殊能力でつけた枚数には数えない）
            effect = _effect_of_event(state, e) if attack_window is not None else None
            cards = tuple(e["cards"])
            heads = prior is not None and prior["kind"] == "coin_flip" and prior["source"] == "attack" and prior["result"] == "heads"
            if isinstance(effect, E.ChooseOwnTypeThenAttachFromHand):
                # v0.105: やさしいキマワリ（neo4-004。v0.83 の登録）の「ひざしをかえす」。コインはなく、選んだ自分の場の「草」ポケモン（ワザを使ったポケモンでなくてもよい）に、手札の「草」の
                # 基本エネルギーカードを 1〜最大枚数（0 枚は HC7 で止まる）。v0.104 までの対戦では使われず、この確かめがせいちょうの形だけだった（監査の欠け。エンジンは変えていない）
                pid = e["pokemon_id"]
                if e["player"] != attack_window["player"] or pid not in in_play or pokemon_owner.get(pid) != e["player"] or not 1 <= len(cards) <= effect.max_cards \
                        or len(set(cards)) != len(cards) or effect.energy_type not in type_readings_now(pid) \
                        or any(not state.printed_def(uid).is_basic_energy or state.printed_def(uid).provides is not effect.energy_type for uid in cards):
                    problems.append(f"{e['turn']} 番の attach_energy_from_hand（{cards}）が、選んだ自分の場の「{effect.energy_type.ja}」ポケモンに手札の基本エネルギーカードをつけるワザの処理と合わない")
            elif not isinstance(effect, AttachEnergyFromHandOnHeads) or e["pokemon_id"] != attack_window["pokemon_id"] or e["player"] != attack_window["player"] \
                    or not heads or not 1 <= len(cards) <= effect.max_cards or len(set(cards)) != len(cards) \
                    or any(not state.printed_def(uid).is_basic_energy or state.printed_def(uid).provides is not effect.energy_type for uid in cards):
                problems.append(f"{e['turn']} 番の attach_energy_from_hand（{cards}）が、コインの「おもて」のあとに手札の基本エネルギーカードをつけるワザの処理と合わない")
            for uid in cards:
                from_hand(e, e["player"], uid)
                energy.setdefault(e["pokemon_id"], []).append(uid)
        elif kind == "special_condition":
            # v0.8: ねむり・マヒ・こんらんは重複しない（ほかのものは、その前に special_conditions_removed（replaced）で消える）
            if e["condition"] in ("sleep", "paralysis", "confusion") and not e.get("already"):
                if e["pokemon_id"] in exclusive:
                    problems.append(f"{e['turn']} 番に、{exclusive[e['pokemon_id']]} のポケモン {e['pokemon_id']} が、それを消さずに {e['condition']} になった")
                exclusive[e["pokemon_id"]] = e["condition"]
            if e["condition"] == "poison":
                problems.extend(_poison_problems(state, e, poisoned.get(e["pokemon_id"])))
                poisoned[e["pokemon_id"]] = e.get("damage")
        elif kind == "special_conditions_removed":
            if exclusive.get(e["pokemon_id"]) in e["conditions"]:
                del exclusive[e["pokemon_id"]]
            if "poison" in e["conditions"]:
                poisoned.pop(e["pokemon_id"], None)
        elif kind == "char_check":
            # v0.91: ポケモンチェックのくろこげマーカーのコイン。くろこげマーカーののっている場のポケモン 1 匹に 1 枚、持ち主が投げ（直前の coin_flip）、結果が「うら」ならダメージを受ける
            pid = e["pokemon_id"]
            flip = prior  # 1 つ前のイベント
            if not any(m["marker"] == "char" for m in marks.get(pid, [])) or pokemon_owner.get(pid) != e["player"] or pid in char_due \
                    or flip is None or flip["kind"] != "coin_flip" or flip.get("source") != "pokemon_check" or flip.get("effect") != "char" \
                    or flip["player"] != e["player"] or flip["result"] != e["result"] or e["damaged"] != (e["result"] == "tails"):
                problems.append(f"{e['turn']} 番のくろこげマーカーのコイン（ポケモン {pid}）が、のっているポケモンの持ち主のコインと合わない")
            char_due[pid] = e["damaged"]
        elif kind == "char_damage":
            # v0.91: くろこげマーカーの「うら」の 20（弱点・抵抗力・特殊能力・その他の効果に関係なく。鋼エネルギーも当てはめない）
            pid = e["pokemon_id"]
            if char_due.pop(pid, None) is not True or e["amount"] != 20:
                problems.append(f"{e['turn']} 番のくろこげマーカーのダメージ {e['amount']}（ポケモン {pid}）が、「うら」のコインの 20 と合わない")
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の char_damage のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "poison_damage":
            # v0.34: ポケモンチェックのどくのダメージは、そのポケモンのどくの量（通常 10・特殊などくはその量。p.322・p.323）
            # v0.119: この分岐は、前の damage・poison_damage の分岐に当たって届かない（v0.34 から）。量の確かめは v119_problems がする
            # 盤面を直接作ったテスト（build_test_state）は、どく状態にしたログがないので、ログで組み立てたどくだけを確かめる
            if e["pokemon_id"] in poisoned and v119_poison_expected(e["pokemon_id"]) != e.get("amount_before", e["amount"]):  # v0.78: 鋼エネルギー（NIP1X-010）で減らす前の量
                # v0.119: ダメージカウンターの数を倍にするどく・［ポイズンミスト］も、ログから組み立てた量（v119_poison_expected）
                problems.append(f"{e['turn']} 番のポケモン {e['pokemon_id']} のどくのダメージ {e['amount']} が、ログから組み立てたどくの量 {v119_poison_expected(e['pokemon_id'])} と違う")
        elif kind == "energy_conversion":
            # v0.59: ［エネエネ］できぜつしたマルマインのカード（直前のきぜつの to_energy）を、使ったプレイヤーの場のほかのポケモンにエネルギーとしてつける
            kept = pending_conversion.pop(e["card"], None)
            target = e["target_pokemon_id"]
            if kept != (e["player"], e["pokemon_id"]) or target not in in_play or pokemon_owner.get(target) != e["target_player"] \
                    or e["target_player"] != e["player"] or e.get("units") != 2:
                problems.append(f"{e['turn']} 番の［エネエネ］のつけかた（カード {e['card']} → ポケモン {target}）が、ログから組み立てた直前のきぜつ・場と合わない")
            else:
                energy[target].append(e["card"])
                converted_units[e["card"]] = e["units"]
        elif kind == "move_energy":
            # v0.5: 特殊能力（エナジートランス）で、同じ uid のエネルギーを移動元から移動先へ（トラッシュには置かない）
            effect = _power_effect(state, e.get("power"))
            continuing = moving is not None and moving[:4] == (e["turn"], e["player"], e["pokemon_id"], e.get("power"))
            if declared != (e["turn"], e["player"], e["pokemon_id"]) and not continuing:
                problems.append(f"{e['turn']} 番のエネルギーの移動 {e['energy']} の直前に、同じポケモンの特殊能力の宣言（pokemon_power）がない")
            declared = None  # 1 回の宣言で 1 枚（v0.5 のエナジートランス）
            if isinstance(effect, (TakeEnergiesToSelf, ChargeBenchEnergyToSelf, GatherTypeEnergyCardsToSelf)):
                # v0.43: ようぶんきゅうしゅう（最大 2 枚）・エナジーチャージ（好きなだけ）は 1 回の宣言で何枚も（続けて move_energy）
                moving = (e["turn"], e["player"], e["pokemon_id"], e.get("power"), moving[4] + 1 if continuing else 1)
                if isinstance(effect, (TakeEnergiesToSelf, GatherTypeEnergyCardsToSelf)) and moving[4] > effect.max_cards:
                    problems.append(f"{e['turn']} 番のようぶんきゅうしゅう（ポケモン {e['pokemon_id']}）で、1 回に {moving[4]} 枚つけかえた")
            source, target = e["from_pokemon_id"], e["to_pokemon_id"]
            if isinstance(effect, E.MoveEnergyAmongNamed) and source in top and target in top and (
                    form_def(source).name_ja not in effect.names or form_def(target).name_ja not in effect.names):
                # v0.88: ［でんじりょく］は、今の姿の名前が登録の名前のどれかと同じポケモンのあいだ
                problems.append(f"{e['turn']} 番の［でんじりょく］のつけ替え {e['energy']}（{source} → {target}）が、名前の合うポケモンのあいだではない")
            if isinstance(effect, (TakeEnergyToSelf, TakeEnergiesToSelf, ChargeBenchEnergyToSelf, GatherTypeEnergyCardsToSelf)) and (
                    target != e["pokemon_id"] or not state.printed_def(e["energy"]).is_basic_energy or state.printed_def(e["energy"]).provides is not effect.energy_type):
                # v0.43: つける先は特殊能力を使ったポケモン（このカード）。つけかえるのは登録のタイプの基本エネルギーカード
                problems.append(f"{e['turn']} 番のエネルギーの移動 {e['energy']}（{source} → {target}）が、特殊能力 {e.get('power')} のつけかえ（このカードに・"
                                "登録のタイプの基本エネルギーカード）ではない")
            if pokemon_owner.get(source) != e["player"] or pokemon_owner.get(target) != e["player"] or owner.get(e["energy"]) != e["player"]:
                problems.append(f"{e['turn']} 番のエネルギーの移動 {e['energy']}（{source} → {target}）が、自分の場のポケモンのあいだではない")
            if source == target or source not in in_play or target not in in_play or e["energy"] not in energy.get(source, []):
                problems.append(f"{e['turn']} 番のエネルギーの移動 {e['energy']}（{source} → {target}）が、ログから組み立てた場と合わない")
            else:
                energy[source].remove(e["energy"])
                energy[target].append(e["energy"])
        elif kind == "power_attach_energy":
            # v0.6: 特殊能力（あまごい）で、手札の同じ uid のエネルギーカードを自分の場のポケモンへ
            if declared != (e["turn"], e["player"], e["pokemon_id"]):
                problems.append(f"{e['turn']} 番の手札からのエネルギー {e['energy']} の直前に、同じポケモンの特殊能力の宣言（pokemon_power）がない")
            declared = None  # 1 回の宣言で 1 枚（v0.6 のあまごい。実装上の仮定）
            target = e["to_pokemon_id"]
            power_attached_this_turn += 1
            if pokemon_owner.get(target) != e["player"] or owner.get(e["energy"]) != e["player"] or target not in in_play:
                problems.append(f"{e['turn']} 番の手札からのエネルギー {e['energy']}（→ {target}）が、自分のカードを自分の場のポケモンにつけていない")
                continue
            from_hand(e, e["player"], e["energy"])
            energy[target].append(e["energy"])
            card_id, _, index = e["power"].partition("@power")
            entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
            effect = None if entry is None else entry.effect
            if effect is None or not hasattr(effect, "energy_type"):
                problems.append(f"{e['turn']} 番の手札からのエネルギー {e['energy']} の特殊能力 {e['power']} が、手札からつける特殊能力として登録されていない")
            else:
                if state.printed_def(e["energy"]).provides is not effect.energy_type:
                    problems.append(f"{e['turn']} 番の手札からのエネルギー {e['energy']} が「{effect.energy_type.ja}」エネルギーではない")
                if effect.pokemon_type not in type_readings_now(target):  # v0.49: 今の姿・今有効な色
                    problems.append(f"{e['turn']} 番の手札からのエネルギー {e['energy']} のつける先 {target} が「{effect.pokemon_type.ja}」ポケモンではない")
        elif kind == "move_damage_counter":
            # v0.7: 特殊能力（ダメージスワップ）で、自分の場のポケモンのダメージカウンターを、自分の場の別のポケモンへ（1 回に 1 個）
            if declared != (e["turn"], e["player"], e["pokemon_id"]):
                problems.append(f"{e['turn']} 番のダメージカウンターの移動の直前に、同じポケモンの特殊能力の宣言（pokemon_power）がない")
            declared = None  # 1 回の宣言で 1 個（v0.7 のダメージスワップ。実装上の仮定）
            source, target, count = e["from_pokemon_id"], e["to_pokemon_id"], e["count"]
            card_id, _, index = e["power"].partition("@power")
            entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
            # v0.42: へんなこうどう（MoveDamageCounterToSelf。移動先は使ったポケモン）・のろい（MoveOpponentDamageCounter。相手の場のポケモンのあいだ。
            # ログの owner は相手。説明に「きぜつ」しない範囲の条件がないので、移動先が HP 以上になってよい（すぐあとにきぜつ））
            # v0.98: ［BEAR］（MoveGroupCounterToSelf。移動先は使ったポケモン。移動元は自分の場の今の姿の名前のグループのポケモン。使う前のこのカードの残りHPは 10 でない）
            movers = (MoveDamageCounter, MoveDamageCounterToSelf, MoveOpponentDamageCounter, E.MoveGroupCounterToSelf)
            effect = None if entry is None else entry.effect
            if not isinstance(effect, movers) or state.cards[top[e["pokemon_id"]]].card_id != card_id:
                problems.append(f"{e['turn']} 番のダメージカウンターの移動の特殊能力 {e['power']} が、使ったポケモンのダメージカウンターを移す特殊能力ではない")
            if count != 1:
                problems.append(f"{e['turn']} 番のダメージカウンターの移動が 1 回に {count} 個（1 個のはず）")
            side = e.get("owner", e["player"])
            if isinstance(effect, E.MoveGroupCounterToSelf) and source in in_play and target in in_play and (
                    form_def(source).name_group != effect.group or max_hp_now(target) - damage[target] == effect.remaining_hp):
                problems.append(f"{e['turn']} 番の［BEAR］の移動（{source} → {target}）が、移動元が「{effect.group}」でない・このカードの残りHPが {effect.remaining_hp} のときのもの")
            if isinstance(effect, MoveOpponentDamageCounter) != (side != e["player"]) or (
                    isinstance(effect, (MoveDamageCounterToSelf, E.MoveGroupCounterToSelf)) and target != e["pokemon_id"]):
                problems.append(f"{e['turn']} 番のダメージカウンターの移動（{source} → {target}・owner {e.get('owner')}）が、特殊能力 {e['power']} の移す場所と合わない")
            if pokemon_owner.get(source) != side or pokemon_owner.get(target) != side:
                problems.append(f"{e['turn']} 番のダメージカウンターの移動（{source} → {target}）が、{'自分' if side == e['player'] else '相手'}の場のポケモンのあいだではない")
            if source == target or source not in in_play or target not in in_play:
                problems.append(f"{e['turn']} 番のダメージカウンターの移動（{source} → {target}）が、ログから組み立てた場と合わない")
                continue
            amount = count * state.rules.damage_per_counter
            if damage[source] < amount:
                problems.append(f"{e['turn']} 番のダメージカウンターの移動元 {source} に、ログから組み立てたダメージ {damage[source]} しかない")
            damage[source] -= amount
            damage[target] += amount
            if (damage[source], damage[target]) != (e["from_total_damage"], e["to_total_damage"]):
                problems.append(
                    f"{e['turn']} 番のダメージカウンターの移動のあとのダメージ {(e['from_total_damage'], e['to_total_damage'])} が、ログから"
                    f"組み立てた {(damage[source], damage[target])} と違う"
                )
            if damage[target] >= max_hp_now(target):
                if isinstance(effect, MoveOpponentDamageCounter):
                    power_ko_due = target  # v0.42: のろいのあとの「きぜつ」（すぐあとに timing power のきぜつ）
                else:
                    problems.append(f"{e['turn']} 番のダメージカウンターの移動で、移動先 {target} がきぜつするダメージ {damage[target]} になった")
        elif kind == "discard_energy":
            # v0.7: ワザ（じこさいせい）で、ワザを使ったポケモンについているエネルギーカードをトラッシュ
            pid = e["pokemon_id"]
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["energy"] not in energy.get(pid, []):
                problems.append(f"{e['turn']} 番のエネルギーのトラッシュ {e['energy']} が、ログから組み立てたポケモン {pid} のエネルギーにない")
            else:
                energy[pid].remove(e["energy"])
                discard[e["player"]].append(e["energy"])
        elif kind == "recover_energy":
            # v0.9: ワザ（エナジーへんかん）で、ワザを使ったプレイヤーのトラッシュのエネルギーカードを手札に加える
            if attack_window is None or e["pokemon_id"] != attack_window["pokemon_id"] or e["player"] != attack_window["player"]:
                problems.append(f"{e['turn']} 番のトラッシュから手札に加えたエネルギー {e['cards']} が、そのポケモンのワザの処理の中にない")
            for uid in e["cards"]:
                if uid not in discard[e["player"]] or state.printed_def(uid).category != "energy":
                    problems.append(f"{e['turn']} 番に手札に加えたカード {uid} が、ログから組み立てたプレイヤー {e['player']} のトラッシュのエネルギーカードにない")
                    continue
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind in ("retreat", "retreat_failed"):
            pid = e["pokemon_id"] if kind == "retreat_failed" else ids[e["old_active"]]
            # v0.46: トラッシュしたエネルギーの数は、印刷の数に、ログから組み立てた場ではたらく［ねんちゃくえき］（相手のバトル場。決まって増やす）・［にげるサポート］
            # （自分のベンチ。少なくできる）を当てはめた範囲（最後に 0 で下限）。少なくしてから 0 で止める読み方と答えが変わる数は CP2 で止まる
            printed = form_def(pid).retreat_cost  # v0.49: 今の姿のカードのにげるエネルギー
            increases = sorted((hpid, key, eff.amount) for hpid in in_play if pokemon_owner.get(hpid) != e["player"]
                               for key, eff, _ in working_continuous(hpid, IncreaseOpponentActiveRetreatCost))
            reductions = sorted((hpid, key, eff.amount) for hpid in in_play if pokemon_owner.get(hpid) == e["player"]
                                for key, eff, _ in working_continuous(hpid, ReduceOwnActiveRetreatCost))
            # v0.57: 場のスタジアム（ロケット団の特訓ジムは決まって + 1、ハナダシティジムは「カスミのポケモン」なら決まって − 1）。ログから組み立てた場のスタジアムと、
            # にげるポケモンの今の姿の名前で求める（エンジンの ``retreat_cost`` とは別に）
            stadium_terms: list[tuple[int, int]] = []
            if stadium_zone is not None:
                stadium_effect = _trainer_effect_of(state, stadium_zone[0])
                if isinstance(stadium_effect, ActiveRetreatIncreaseStadium):
                    stadium_terms.append((stadium_zone[0], stadium_effect.amount))
                elif isinstance(stadium_effect, OwnerRetreatReductionStadium) and form_def(pid).name_ja.startswith(f"{stadium_effect.owner}の"):
                    stadium_terms.append((stadium_zone[0], -stadium_effect.amount))
                elif isinstance(stadium_effect, BasicRetreatIncreaseStadium) and form_def(pid).stage == "basic":
                    stadium_terms.append((stadium_zone[0], stadium_effect.amount))  # v0.81: でこぼこジム（今の姿の段階が「たね」）
            # v0.90: ログから組み立てたベトベトマーカー（のっていれば決まって 1 増やす。［ねんちゃくえき］と同じ増やす数）
            marker_terms = (("sticky", 1),) if any(m["marker"] == "sticky" for m in marks.get(pid, [])) else ()
            # v0.118: ログから組み立てた、はたらく番のしめつづけるの効果（retreat_cost_increase。(ワザ, 量)。決まって増やす）
            effect_terms = tuple(sorted((info["effect"], info["amount"]) for (effect_pid, _, _), info in alive.items()
                                        if effect_pid == pid and info["kind"] == "retreat_cost_increase" and info["active_turn"] == e["turn"]))
            plus = sum(x[2] for x in increases) + sum(a for _, a in stadium_terms if a > 0) + sum(a for _, a in marker_terms) + sum(a for _, a in effect_terms)
            forced = -sum(a for _, a in stadium_terms if a < 0)
            optional = sum(x[2] for x in reductions)
            maximum = max(0, printed + plus - forced)
            minimum = max(0, printed + plus - forced - optional)
            first_max = max(0, printed - forced) + plus
            first_min = max(0, printed - forced - optional) + plus
            floor_first = first_min
            # v0.58: トラッシュしたエネルギーの個数（無色2個エネルギーは 1 枚で 2 個。カードの枚数ではない）。登録の特殊エネルギーの実装で数える
            # v0.59: ［エネエネ］でエネルギーとしてついていたカードは、ログの energy_conversion の個数
            # v0.111: ログから組み立てた場で［きせきのかぜ］（v0.84。どちらかのバトル場で、はたらいているもの）があれば、場の特殊エネルギーカードは「無色」1 個（v0.111 の P111 対 L85 の
            # 正式な対戦で、無色2個エネルギー 1 枚でにげるエネルギー 1 を払った正しい「にげる」を、2 個と数えて誤って報告していた）
            wind = any(working_continuous(active_of.get(side), E.MiraculousWind) for side in (0, 1))
            count = sum(converted_units[u] if u in converted_units else
                        (1 if wind else len(state.effects.energy_effect(state.printed_def(u)).units())) if state.printed_def(u).is_special_energy else 1
                        for u in e["discarded"])
            # v0.302（docs/audit-retreat-wild-growth-v0.302.md）: ログから組み立てた場で、にげるプレイヤーの場の［おいしげる］（v0.85。DoubleTypeEnergyCards）がはたらいていて、
            # にげるポケモンの今の色がその色なら、その色の基本エネルギーカードは 1 枚で 2 個。色が決まらない（VS1・CE1・CE2）・特殊エネルギー（レインボー RB1・ミラクル MEC1）・
            # ［エネエネ］のカード（BZ2）がからめば、エンジンは数が変わるときに止めるので、ここでは確かめない（v0.105 の v105_units と同じ扱い）
            growth = {eff.energy_type for holder in in_play if pokemon_owner.get(holder) == e["player"]
                      for _, eff, _ in working_continuous(holder, E.DoubleTypeEnergyCards)}
            growth_unsure = False
            if growth:
                readings_now = type_readings_now(pid)
                growth_unsure = len(readings_now) != 1 or any(state.printed_def(u).is_special_energy or u in converted_units for u in e["discarded"])
                if not growth_unsure:
                    count += sum(1 for u in e["discarded"] if state.printed_def(u).provides in growth and state.printed_def(u).provides in readings_now)
            last_ok, first_ok = minimum <= count <= maximum, first_min <= count <= first_max
            if growth_unsure:
                last_ok = first_ok = True
            # v0.81: ふうせんのみ（ログから組み立てたついているどうぐ）。「すべてなくなる」を当てはめる読み方（エンジンの ``RetreatCost.readings``）のどれでも正しい数（CP2 で
            # 止める数は宣言しない）
            zeroed = tuple(c for c in tools_on.get(pid, ()) if isinstance(_trainer_effect_of(state, c), BalloonBerry))
            # v0.96: 自分のベンチのはたらいている［ZOOM］（ログから組み立てた場）。にげるポケモンの今の姿の名前のグループが説明の「アンノーン」のときだけ。ふうせんのみと同じ
            # 「すべてなくなる」の読み方（BB1・トラッシュはふうせんのみだけ）
            power_zeroed = sorted((hpid, key) for hpid in in_play if pokemon_owner.get(hpid) == e["player"] and hpid != pid
                                  for key, eff, _ in working_continuous(hpid, E.ZeroGroupRetreatCostFromBench) if form_def(pid).name_group == eff.group)
            if zeroed or power_zeroed:
                readings = RetreatCost(printed, tuple(increases), tuple(reductions), tuple((c, a) for c, a in stadium_terms if a > 0),
                                       tuple((c, -a) for c, a in stadium_terms if a < 0), zeroed, marker_terms, tuple(power_zeroed), effect_terms)
                last_ok = first_ok = all(low <= count <= high for low, high in readings.readings)
                minimum, maximum = readings.minimum, readings.maximum
            if tuple(e.get("retreat_cost_zeroed", ())) != zeroed:
                problems.append(f"{e['turn']} 番の{kind}のふうせんのみの記録 {e.get('retreat_cost_zeroed')} が、ログから組み立てたついているふうせんのみ {zeroed} と違う")
            if sorted(tuple(x) for x in e.get("retreat_cost_power_zeroed", ())) != power_zeroed:
                problems.append(f"{e['turn']} 番の{kind}の［ZOOM］の記録 {e.get('retreat_cost_power_zeroed')} が、ログから組み立てたはたらいている［ZOOM］ {power_zeroed} と違う")
            if not is_active(pid) or not last_ok or not first_ok:
                problems.append(f"{e['turn']} 番の{kind}（ポケモン {pid}）でトラッシュした {count} 個が、にげるエネルギーの範囲 {minimum}〜{maximum}"
                                f"（印刷 {printed}・増やす {increases}・少なくできる {reductions}。CP2 の下限 {floor_first}）にない")
            if tuple(tuple(x) for x in e.get("retreat_cost_markers", ())) != marker_terms:
                problems.append(f"{e['turn']} 番の{kind}のマーカーのにげるエネルギーの記録 {e.get('retreat_cost_markers')} が、ログから組み立てた {marker_terms} と違う")
            if tuple(sorted(tuple(x) for x in e.get("retreat_cost_effects", ()))) != effect_terms:
                problems.append(f"{e['turn']} 番の{kind}のワザの効果のにげるエネルギーの記録 {e.get('retreat_cost_effects')} が、ログから組み立てた {effect_terms} と違う")
            if tuple(tuple(x) for x in e.get("retreat_cost_stadium", ())) != tuple(stadium_terms):
                problems.append(f"{e['turn']} 番の{kind}のスタジアムのにげるエネルギーの記録 {e.get('retreat_cost_stadium')} が、ログから組み立てた {stadium_terms} と違う")
            if increases or reductions or stadium_terms or zeroed or marker_terms or power_zeroed or effect_terms:
                if (tuple(e.get("retreat_cost", ())), e.get("retreat_cost_printed"), sorted(tuple(x) for x in e.get("retreat_cost_increases", ())),
                        sorted(tuple(x) for x in e.get("retreat_cost_reductions", ()))) != ((minimum, maximum), printed, increases, reductions):
                    problems.append(f"{e['turn']} 番の{kind}のにげるエネルギーの記録が、ログから組み立てた範囲 {minimum}〜{maximum}・{increases}・{reductions} と違う")
            elif any(field in e for field in ("retreat_cost", "retreat_cost_printed", "retreat_cost_increases", "retreat_cost_reductions")):
                problems.append(f"{e['turn']} 番の{kind}に、はたらく特殊能力がないのに、にげるエネルギーの記録がある")
            if kind == "retreat":
                active_of[e["player"]] = ids[e["new_active"]]
                if pid in shifts:
                    shifts[pid]["returned"] = True  # v0.48: ［へんしょく］を使ってからベンチにもどった
            for (effect_pid, _, _), info in alive.items():
                # v0.36: 「アイスバーン」・「わしづかみ」を受けたポケモンは、はたらく番に「にげる」を宣言しない（エネルギーのトラッシュ・コインの前に拒否）
                if effect_pid == pid and info["kind"] == CannotRetreat.kind and info["active_turn"] == e["turn"]:
                    problems.append(f"{e['turn']} 番に、「にげる」ことができないポケモン {pid} が「にげる」を宣言した（{kind}）")
                # v0.92: クモのす・くろいまなざし（期間の中。くろいまなざしは発生源がバトル場にいる間）。v0.93: かぶりつくも同じ種類（発生源がはなれたら消える）。
                # 「バトル場をはなれられない」効果の retreat は、ループの先頭の LEAVE_EVENTS の確かめ（retreat_failed はバトル場をはなれていないが、宣言は拒否するはず）
                if kind == "retreat_failed" and effect_pid == pid and info["kind"] == PeriodLeaveLock.kind and info in leave_locks_of(pid, e["turn"]):
                    problems.append(f"{e['turn']} 番に、バトル場をはなれられないポケモン {pid} が「にげる」を宣言した（retreat_failed）")
                if effect_pid == pid and info["kind"] == PeriodRetreatLock.kind and info["active_turn"] <= e["turn"] <= info["until"] \
                        and (not info["while_source_active"] or (active_of.get(info["source_player"]) == info["source_pokemon"] and info["source_pokemon"] in in_play)):
                    problems.append(f"{e['turn']} 番に、「にげる」ことができないポケモン {pid} が「にげる」を宣言した（{kind}。期間を明示した効果）")
            for uid in e["discarded"]:
                energy[pid].remove(uid)
                discard[e["player"]].append(uid)
        elif kind == "discard_hand":
            # v0.19: トレーナー（オーキドはかせ）の効果で、手札をすべてトラッシュする。使っているカードは手札から出ている（p.310）
            if sorted(e["cards"]) != sorted(hand[e["player"]]):
                problems.append(f"{e['turn']} 番にトラッシュした手札 {e['cards']} が、ログから組み立てたプレイヤー {e['player']} の手札と違う")
            discard[e["player"]].extend(e["cards"])
            hand[e["player"]] = []
        elif kind == "discard_from_hand":
            # v0.22: トレーナー（パソコン通信）の使うための条件で、手札から選んだカードをトラッシュする（手札の並びの順。使っているカードは
            # 手札から出ている。p.310）
            if len(set(e["cards"])) != len(e["cards"]):
                problems.append(f"{e['turn']} 番にトラッシュした手札 {e['cards']} に同じカードが 2 回ある")
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
                discard[e["player"]].append(uid)
            if "power" in e and isinstance(_power_effect(state, e["power"]), DiscardTypeEnergyFromHand):
                # v0.85: ［どしゃぶり］。手札の「水」の基本エネルギーカードを 1 枚トラッシュした（引かない）
                definition = state.printed_def(e["cards"][0]) if len(e["cards"]) == 1 else None
                if definition is None or not definition.is_basic_energy or definition.provides is not _power_effect(state, e["power"]).energy_type:
                    problems.append(f"{e['turn']} 番の［どしゃぶり］でトラッシュした手札 {e['cards']} が、「水」エネルギーカード 1 枚ではない")
            elif "power" in e:
                # v0.42: 特殊能力（ぶっしつこうかん）で手札を 1 枚トラッシュした。すぐあとに 1 枚まで引く（トレーナーを使うためのトラッシュではない）
                if len(e["cards"]) != 1 or not isinstance(_power_effect(state, e["power"]), DiscardThenDraw):
                    problems.append(f"{e['turn']} 番の特殊能力 {e['power']} でトラッシュした手札 {e['cards']} が、1 枚トラッシュする特殊能力の処理と合わない")
                draw_due = (e["player"], 1, e["turn"], "discard_from_hand（特殊能力）")
            else:
                trainer_discarded[e["player"]] = tuple(e["cards"])
        elif kind == "retrieve_energy":
            # v0.23: トレーナー（エネルギー回収）の効果で、自分のトラッシュの基本エネルギーカード（最大 2 枚）を手札に加える。このカードを使う
            # ためにトラッシュしたカードは選べない（p.257）
            # v0.73: 超エネルギー回収（SuperEnergyRetrieval）は最大 4 枚。最大の枚数は使っている最中のトレーナーの登録（retrieve）で決める
            retriever = _trainer_effect_of(state, using_trainer[e["player"]]) if using_trainer.get(e["player"]) is not None else None
            limit = retriever.retrieve if isinstance(retriever, DiscardFromHandThenRetrieveEnergy) else 2
            if not 1 <= len(e["cards"]) <= limit or len(set(e["cards"])) != len(e["cards"]):
                problems.append(f"{e['turn']} 番にトラッシュから手札に加えた基本エネルギーカード {e['cards']} の枚数・重複が合わない")
            for uid in e["cards"]:
                if uid not in discard[e["player"]] or owner.get(uid) != e["player"] or not state.printed_def(uid).is_basic_energy:
                    problems.append(f"{e['turn']} 番に手札に加えたカード {uid} が、ログから組み立てたプレイヤー {e['player']} のトラッシュの基本エネルギーカードにない")
                    continue
                if uid in trainer_discarded[e["player"]]:
                    problems.append(f"{e['turn']} 番に、このカードを使うためにトラッシュしたカード {uid} を手札に加えた（p.257）")
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind == "return_to_deck":
            # v0.24: トレーナー（ポケモン交換おじさん）の使うための条件で、手札のたねポケモン・進化カードを相手に見せてから山札にもどす（p.259）
            uid = e["card"]
            # v0.80: エネルギー増幅装置は、手札のエネルギーカード（基本・特殊）を見せて山札にもどす
            amplifier = isinstance(_trainer_effect_of(state, using_trainer[e["player"]]), ReturnHandEnergyThenCoinSearchBasicEnergy) \
                if using_trainer.get(e["player"]) is not None else False
            if owner.get(uid) != e["player"] or not (state.printed_def(uid).is_basic_pokemon or state.printed_def(uid).is_evolution_pokemon
                                                     or amplifier and state.printed_def(uid).category == "energy"):
                problems.append(f"{e['turn']} 番に山札にもどしたカード {uid} が、プレイヤー {e['player']} のたねポケモン・進化カードではない")
            from_hand(e, e["player"], uid)
        elif kind == "reveal_from_deck":
            # v0.24: トレーナー（ポケモン交換おじさん）の効果で、山札のたねポケモン・進化カードを相手に見せてから手札に加える（p.259。山札に
            # もどしたカードを選んでもよい）
            uid = e["card"]
            definition = state.printed_def(uid)
            # v0.44: おつかい（SearchTrainerOnHeads）はトレーナーカード、てじな（ReturnHandThenRevealBasicEnergy）は基本エネルギーカードを見せて手札に加える
            revealer = _effect_of_event(state, e) if "effect" in e else None
            trainer_effect = None if revealer is not None or "power" in e or using_trainer.get(e["player"]) is None \
                else _trainer_effect_of(state, using_trainer[e["player"]])
            if isinstance(trainer_effect, (SearchDeckTrainer, SearchNamedFromDeckOrDiscard)):
                kind_ok = trainer_effect.target.matches(definition)  # v0.53: 説明の種類のカード（モンスターボール・ボスのやりかた など）。v0.73: 化石の発掘
            elif isinstance(trainer_effect, (CoinsSearchBasicEnergyPerHeads, ReturnHandEnergyThenCoinSearchBasicEnergy)):
                kind_ok = definition.is_basic_energy  # v0.80: エネルギーアーク・エネルギー増幅装置
            elif isinstance(trainer_effect, LookTopTakeTrainerThenShuffleLock):
                kind_ok = definition.category == "trainer"  # v0.80: ポケモンギア（見た 7 枚のうちのトレーナーカード）
            elif isinstance(trainer_effect, RevealDeckTopTakeSameNamed):
                kind_ok = True  # v0.80: スロットゲーム（見せた 3 枚のうちの同じ名前のカード。並びは reveal_deck_top と照らさない）
            elif isinstance(trainer_effect, LookTopTakePokemonThenShuffle):
                kind_ok = definition.is_basic_pokemon or definition.is_evolution_pokemon  # v0.73: マスターボール（見た 7 枚のうちのポケモンのカード）
            elif isinstance(revealer, (SearchTrainerOnHeads, SearchTrainerRequiredOnHeads)):
                kind_ok = definition.category == "trainer"  # v0.79: ひらめく（SearchTrainerRequiredOnHeads。ちょうど 1 枚）も
            elif isinstance(revealer, (ReturnHandThenRevealBasicEnergy, RevealBasicEnergyFromDeck, EachPlayerLookTopTakeBasicEnergy, E.CoinsPerPokemonInPlaySearchBasicEnergy)):
                kind_ok = definition.is_basic_energy  # v0.72: おつきみ（RevealBasicEnergyFromDeck）も基本エネルギーカード。v0.113: みんなでおどるも
            elif isinstance(revealer, RevealNamedPokemonFromDeckAny):
                kind_ok = definition.category == "pokemon" and definition.name_ja in revealer.names  # v0.75: くらげのむれ（名前の完全一致）
            elif "power" in e and isinstance(_power_effect(state, e["power"]), E.SearchDeckWithBenchLettersToHand):
                kind_ok = _power_effect(state, e["power"]).target.matches(definition)  # v0.97: ［FIND］はトレーナーカード、［JOIN］はたねポケモン・進化カード
            else:
                kind_ok = definition.is_basic_pokemon or definition.is_evolution_pokemon
            if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or not kind_ok:
                problems.append(f"{e['turn']} 番に山札から見せて手札に加えたカード {uid} が、プレイヤー {e['player']} の山札のたねポケモン・進化カード"
                                "（おつかいならトレーナー、てじな・おつきみなら基本エネルギーカード）ではない")
            if "power" in e:
                # v0.43: しんかのひかり。山札の進化カードを見せて手札に加え、すぐあとに山札を切る。v0.97: ［FIND］・［JOIN］も 1 枚を見せて手札に加え、すぐあとに山札を切る
                # （カードの種類は上の kind_ok で確かめた）
                searched = isinstance(_power_effect(state, e["power"]), E.SearchDeckWithBenchLettersToHand)
                if not searched and (not isinstance(_power_effect(state, e["power"]), SearchEvolutionCardToHand) or not state.printed_def(uid).is_evolution_pokemon):
                    problems.append(f"{e['turn']} 番に特殊能力 {e['power']} で山札から見せて手札に加えたカード {uid} が、しんかのひかりの進化カードではない")
                shuffle_due = e
            hand[e["player"]].append(uid)
        elif kind == "search_deck":
            # v0.22: トレーナー（パソコン通信）の効果で、自分の山札から選び出したカードを手札に加える（「カードを引く」ではない。p.260・p.312）
            uid = e["card"]
            if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]]:
                problems.append(f"{e['turn']} 番に山札から手札に加えたカード {uid} が、プレイヤー {e['player']} の山札のカードではない（持ち主・手札・トラッシュ）")
            if "power" in e:
                # v0.44: ［ボスをよぶ］。山札の説明の名前のトレーナーカードを手札に加え、すぐあとに山札を切る
                effect = _power_effect(state, e["power"])
                if not isinstance(effect, SearchNamedTrainerOnEntry) or state.printed_def(uid).name_ja != effect.name or state.printed_def(uid).category != "trainer":
                    problems.append(f"{e['turn']} 番に特殊能力 {e['power']} で山札から手札に加えたカード {uid} が、説明の名前のトレーナーカードではない")
                shuffle_due = e
            hand[e["player"]].append(uid)
        elif kind == "evolution_permission":
            # v0.44: トレーナー「サカキ」。使っている最中のそのトレーナーの効果で、使ったプレイヤー（番のプレイヤー）の場の、説明の名前の持ち主のポケモンに許可を与える
            pid = e["pokemon_id"]
            entry = state.effects.trainer_entry(state.cards[e["trainer"]].card_id) if e.get("trainer") in state.cards else None
            effect = None if entry is None else entry.effect
            if not isinstance(effect, EvolutionPermissionForOwnerPokemon) or using_trainer.get(e["player"]) != e["trainer"] or e["player"] != turn_player \
                    or pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid \
                    or not state.in_play_def(e["pokemon"]).name_ja.startswith(f"{effect.owner}の") or e["turn"] <= 2 or prior is not None and prior["kind"] == "evolution_permission":
                problems.append(f"{e['turn']} 番のサカキの許可（ポケモン {pid}）が、使っている最中のサカキの効果・自分の場のサカキのポケモンのものではない")
            permitted.add((pid, e["turn"]))
        elif kind == "once_attack_recorded":
            # v0.44: 場に出てから 1 度しか使えないワザ。ワザの宣言（attack）のすぐあとに、そのポケモン・そのワザの記録。同じ場のポケモンの同じカードのワザは 1 回だけ
            pid = e["pokemon_id"]
            entry = state.effects.attack_entry(_attack_card_id(state, e), e["attack_index"]) if e["pokemon"] in state.cards else None
            if prior is None or prior["kind"] != "attack" or prior["pokemon"] != e["pokemon"] or prior["attack_index"] != e["attack_index"] \
                    or prior["player"] != e["player"] or entry is None or not entry.effect.once_after_entering_play or ids.get(e["pokemon"]) != pid:
                problems.append(f"{e['turn']} 番の 1 度だけ使えるワザの記録（ポケモン {pid}）が、そのワザの宣言のすぐあとにない")
            if (pid, e["pokemon"], e["attack_index"]) in once_used:
                problems.append(f"{e['turn']} 番に、場のポケモン {pid} が 1 度しか使えないワザ {e['attack_index']} をもう一度使った")
            once_used.add((pid, e["pokemon"], e["attack_index"]))
        elif kind == "hand_to_deck" and "trainer_card" in e:
            # v0.53: エリカのお付き（使うための条件）・メンテナンス。使っている最中のそのトレーナーで、手札のカードを見せずに山札にもどす（山札は組み立て直さない）
            # v0.54: にせオーキドはかせ・にせオーキドの逆襲（相手の手札）・ギャンブラー・ナツメの眼（両方）。もどすのは手札のすべて
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] \
                    or not (isinstance(trainer_effect, (SearchDeckTrainer, ReturnHandToDeckThenDraw)) and e["player"] == user
                            # v0.80: ウツギはかせ（手札のすべて）・クルミ（引いたあとの手札から 2 枚）
                            or isinstance(trainer_effect, ReturnHandDrawThenHandLock) and e["player"] == user and sorted(e["cards"]) == sorted(hand[user])
                            or isinstance(trainer_effect, DrawThenReturnHandCardsToDeck) and e["player"] == user and len(e["cards"]) == trainer_effect.count
                            or isinstance(trainer_effect, RockPaperScissorsRefreshHand) and duel_winner.get(e["trainer_card"]) == e["player"]
                            and sorted(e["cards"]) == sorted(hand[e["player"]])  # v0.66: カスミの勝負（じゃんけんに勝ったプレイヤーの手札のすべて）
                            or isinstance(trainer_effect, ReturnHandsToDeckTrainer) and not trainer_effect.reveal
                            and e["player"] in {"self": (user,), "opponent": (1 - user,), "both": (0, 1)}[trainer_effect.who]
                            and sorted(e["cards"]) == sorted(hand[e["player"]])):
                problems.append(f"{e['turn']} 番に手札から山札にもどしたカード {e['cards']} が、使っている最中のトレーナーの処理のものではない")
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
        elif kind == "look_at_hand" and "trainer_card" not in e:
            # v0.95: ワザ（さぐる・とうし・ポルターガイスト・おどす）・特殊能力（［みやぶる］）で、使ったプレイヤーが相手の手札をすべて見る（カードは動かない。1 回見るだけ）
            if "power" in e and isinstance(_power_effect(state, e["power"]), E.CoinEachPlayerLooksOpponentHand):
                # v0.96: ［TELL］。1 回目は使ったプレイヤー（番のプレイヤー）、すぐあとの 2 回目は相手（each_due）
                valid = e["player"] == turn_player or (prior is not None and prior["kind"] == "look_at_hand" and prior.get("power") == e["power"])
                if e["player"] == turn_player:
                    each_due = e
            elif "power" in e:
                valid = isinstance(_power_effect(state, e["power"]), CoinLookOpponentHandMayReturnTrainer) and e["player"] == turn_player
            elif isinstance(_effect_of_event(state, e), E.EachPlayerBenchesOpponentHandBasics):
                # v0.121: ちょうはつ。ワザを使ったプレイヤーが相手の手札を見て、すぐあとに相手がワザを使ったプレイヤーの手札を見る
                valid = _same_attack(attack_window, e) and (e["player"] == attack_window["player"] or (
                    prior is not None and prior["kind"] == "look_at_hand" and prior.get("effect") == e["effect"] and prior["player"] == attack_window["player"]))
            else:
                valid = _same_attack(attack_window, e) and e["player"] == attack_window["player"] and isinstance(
                    _effect_of_event(state, e), (LookOpponentHandAttack, DamageTimesLookedHandTrainers, CoinLookOpponentHandTrainerToDeck,
                                                 E.BenchOpponentHandBasicThenSwitchOrFail))  # v0.121: ぶきみなとおぼえ
            if not valid or e["owner"] != 1 - e["player"] or sorted(e["cards"]) != sorted(hand[e["owner"]]):
                problems.append(f"{e['turn']} 番に見た相手の手札 {e['cards']} が、そのワザ・特殊能力で見た、ログから組み立てた相手の手札ではない")
        elif kind == "opponent_hand_to_deck" and "trainer_card" not in e:
            # v0.95: おどす・［みやぶる］で、見た相手の手札のトレーナーカードを 1 枚、相手の山札にもどす（山札は組み立て直さない）
            if "power" in e:
                valid = isinstance(_power_effect(state, e["power"]), CoinLookOpponentHandMayReturnTrainer) and e["looker"] == turn_player
            else:
                valid = _same_attack(attack_window, e) and e["looker"] == attack_window["player"] and isinstance(_effect_of_event(state, e), CoinLookOpponentHandTrainerToDeck)
            if not valid or e["player"] != 1 - e["looker"] or state.printed_def(e["card"]).category != "trainer" or e["card"] not in hand[e["player"]]:
                problems.append(f"{e['turn']} 番に相手の山札にもどしたカード {e['card']} が、そのワザ・特殊能力で見た相手の手札のトレーナーカードではない")
            from_hand(e, e["player"], e["card"])
        elif kind == "milled_to_hand" and "trainer_card" not in e:
            # v0.95: やまくずし。すぐ前に同じワザで自分の山札の上からトラッシュしたカード（discard_from_deck）のうち、その色の基本エネルギーカードのすべてを手札に加える
            effect = _effect_of_event(state, e)
            milled = prior["cards"] if prior is not None and prior["kind"] == "discard_from_deck" and prior.get("effect") == e["effect"] and prior["player"] == e["player"] else None
            expected = None if milled is None or not isinstance(effect, DamageThenMillReturnTypeEnergy) else tuple(
                uid for uid in milled if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is effect.energy_type)
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or tuple(e["cards"]) != expected \
                    or any(uid not in discard[e["player"]] for uid in e["cards"]):
                problems.append(f"{e['turn']} 番にやまくずしで手札に加えたカード {e['cards']} が、すぐ前にトラッシュしたカードのその色の基本エネルギーカードのすべてではない")
            else:
                for uid in e["cards"]:
                    discard[e["player"]].remove(uid)
                    hand[e["player"]].append(uid)
        elif kind == "attached_trainer_to_deck":
            # v0.95: とりさる。相手の場のポケモンについているトレーナーカードを 1 枚、相手の山札にもどす（ポケモンは動かない。山札は組み立て直さない）
            pid = e["pokemon_id"]
            if not _same_attack(attack_window, e) or e["chooser"] != attack_window["player"] or e["player"] != 1 - e["chooser"] \
                    or not isinstance(_effect_of_event(state, e), ReturnOpponentAttachedTrainerToDeck) or owner.get(e["card"]) != e["player"] \
                    or state.printed_def(e["card"]).category != "trainer" or pid not in in_play or pokemon_owner.get(pid) != e["player"] \
                    or e["card"] in hand[e["player"]] or e["card"] in discard[e["player"]]:
                problems.append(f"{e['turn']} 番に相手の山札にもどしたついているトレーナー {e['card']}（ポケモン {pid}）が、とりさるの処理のものではない")
            if e["card"] in tools_on.get(pid, ()):
                tools_on[pid].remove(e["card"])
        elif kind == "deck_top_returned":
            # v0.95: もやす。すぐ前に見た相手の山札の一番上がトレーナーカードでないので、動かさない
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or e["owner"] != 1 - e["player"] \
                    or not isinstance(_effect_of_event(state, e), OpponentDeckTopDiscardIfTrainer) or prior is None or prior["kind"] != "look_at_card" \
                    or prior.get("effect") != e["effect"] or state.printed_def(prior["card"]).category == "trainer":
                problems.append(f"{e['turn']} 番の deck_top_returned が、もやすで見たトレーナーカードでないカードのものではない")
        elif kind == "shuffle_declined":
            # v0.95: ［わるぢえ］の「のぞむなら、その山札をよく切る」で、切らなかった（並び・乱数は変わらない）
            if not isinstance(_power_effect(state, e["power"]), CoinPeekOpponentDeckTopMayShuffle) or e["player"] != turn_player or e["owner"] != 1 - e["player"]:
                problems.append(f"{e['turn']} 番の shuffle_declined が、［わるぢえ］の処理のものではない")
        elif kind == "discard_from_deck" and e.get("attacker") is not None and isinstance(_effect_of_event(state, e), OpponentDeckTopDiscardIfTrainer):
            # v0.95: もやす。すぐ前に見た相手の山札の一番上のトレーナーカードを、相手のトラッシュに置く
            (uid,) = e["cards"] if len(e["cards"]) == 1 else (None,)
            if not _same_attack(attack_window, e) or e["attacker"] != attack_window["player"] or e["player"] != 1 - e["attacker"] or prior is None \
                    or prior["kind"] != "look_at_card" or prior["card"] != uid or state.printed_def(uid).category != "trainer" \
                    or owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]]:
                problems.append(f"{e['turn']} 番にもやすでトラッシュしたカード {e['cards']} が、すぐ前に見た相手の山札の一番上のトレーナーカードではない")
            else:
                discard[e["player"]].append(uid)
        elif kind in ("look_at_deck_top", "look_at_deck_top_none", "look_at_deck_top_declined") and "stadium_card" in e:
            # v0.80: ラジオとう（場のスタジアムを、自分の番に使ったプレイヤーが自分の山札の上を見る。順番を変えない）
            if not isinstance(_trainer_effect_of(state, e["stadium_card"]), LookDeckTopStadium) or e["player"] != e["owner"] \
                    or kind == "look_at_deck_top" and not 1 <= e["count"] <= 2:
                problems.append(f"{e['turn']} 番の {kind} が、ラジオとうの処理のものではない")
        elif kind == "look_at_deck_top" and "trainer_card" in e and isinstance(_trainer_effect_of(state, e["trainer_card"]), FlashTrainer):
            # v0.126: フラッシュ。先に相手プレイヤー、そのあと使ったプレイヤーが、それぞれ自分の山札の上からちょうど 5 枚を見る（見るのは自分の山札だけ）
            user = trainer_user(e["trainer_card"])
            done = v126["flash"].setdefault(e["trainer_card"], [])
            v126["flash_user"][e["trainer_card"]] = user  # v0.320
            arranger = (1 - user) if not done else user
            if using_trainer.get(user) != e["trainer_card"] or len(done) >= 2 or e["player"] != arranger or e["owner"] != arranger or e["count"] != 5 \
                    or len(e["cards"]) != 5 or len(set(e["cards"])) != 5 \
                    or any(owner.get(uid) != arranger or uid in hand[arranger] or uid in discard[arranger] for uid in e["cards"]):
                problems.append(f"{e['turn']} 番のフラッシュで見たカード {e['cards']}（プレイヤー {e['player']}・山札 {e['owner']}）が、"
                                f"{'相手' if not done else '使ったプレイヤー'}（プレイヤー {arranger}）の自分の山札の上の 5 枚ではない")
            arrange_due = e
            v126["pending_look"] = e
        elif kind == "flash_face_up":
            # v0.126: フラッシュの並べかえのすぐあと。おもてにしたのは並べたカード（すぐ前の arrange_deck_top）で、公開するのはいちばん上のカードの id だけ
            look = v126["pending_look"]
            if prior is None or prior["kind"] != "arrange_deck_top" or look is None or prior.get("trainer_card") != e.get("trainer_card") \
                    or prior["owner"] != e["owner"] or e["player"] != e["owner"] or e["count"] != 5 or len(prior["cards"]) != 5 \
                    or e.get("top_card_id") != state.cards[prior["cards"][0]].card_id or set(e) - {"kind", "turn", "player", "owner", "count", "top_card_id", "trainer_card"}:
                problems.append(f"{e['turn']} 番の flash_face_up（プレイヤー {e['owner']}）が、すぐ前に並べたカードのいちばん上だけの公開ではない")
            else:
                v126["flash"].setdefault(e["trainer_card"], []).append(e["owner"])
                v126["marks"][e["owner"]] = list(prior["cards"])
            v126["pending_look"] = None
        elif kind in ("look_at_hand", "exchange_selected", "cards_exchanged") and isinstance(_trainer_effect_of(state, e.get("trainer_card")), E.SwapPleaseTrainer):
            # v0.130: とりかえっこプリーズ。使ったプレイヤーが相手の手札を見て選び、相手が使ったプレイヤーの手札を見て選ぶ。交換が成立したら、2 枚を受け取ったプレイヤーの手札に移し、
            # 組み立て直した持ち主を受け取ったプレイヤーにする（交換のログの所有者の値を、組み立て直した値と照らす）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"]:
                problems.append(f"{e['turn']} 番の {kind} が、使っている最中のとりかえっこプリーズの処理のものではない")
            elif kind == "look_at_hand":
                if (e["player"], e["owner"]) not in ((user, 1 - user), (1 - user, user)) or sorted(e["cards"]) != sorted(hand[e["owner"]]):
                    problems.append(f"{e['turn']} 番にとりかえっこプリーズで見た手札 {e['cards']}（プレイヤー {e['owner']}）が、ログから組み立てた手札と違う")
            elif kind == "exchange_selected":
                if ((e["stage"], e["player"], e["owner"]) not in (("take", user, 1 - user), ("give", 1 - user, user)) or e["card"] not in hand[e["owner"]]
                        or owner.get(e["card"]) != e["owner"] or e["card_id"] != state.cards[e["card"]].card_id):
                    problems.append(f"{e['turn']} 番にとりかえっこプリーズで選んだカード {e['card']} が、見た相手の手札のカードではない")
            else:
                given, taken = e["given_card"], e["taken_card"]
                expected_ownership = ((given, user, 1 - user, initial_owner.get(given)), (taken, 1 - user, user, initial_owner.get(taken)))
                if ((e["player"], e["opponent"]) != (user, 1 - user) or owner.get(given) != user or owner.get(taken) != 1 - user
                        or tuple(tuple(x) for x in e["ownership"]) != expected_ownership):
                    problems.append(f"{e['turn']} 番の交換 {e.get('exchange')} の所有者の変更 {e['ownership']} が、組み立て直した持ち主 {expected_ownership} と合わない")
                from_hand(e, user, given)
                from_hand(e, 1 - user, taken)
                hand[1 - user].append(given)
                hand[user].append(taken)
                owner[given], owner[taken] = 1 - user, user
        elif kind in ("reveal_hand", "revealed_hand_to_deck", "look_at_hand", "trainer_draw_declined", "trainer_discard_declined", "look_at_deck_top_declined") \
                or kind in ("look_at_deck_top", "look_at_deck_top_none") and "trainer_card" in e:
            # v0.54: 使っている最中のトレーナー（ミニスカート・スパイ作戦・エリカ・スパイ作戦／カツラのギャンブル・ポケモン図鑑）の処理
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            user = trainer_user(e["trainer_card"])
            expected = {"reveal_hand": (ReturnHandsToDeckTrainer, SearchDeckTrainer), "revealed_hand_to_deck": ReturnHandsToDeckTrainer,
                        "look_at_hand": (DiscardFromHandThenDrawTrainer, OpponentHandTrainerToDeck, LookOpponentHandThenBenchBasics,  # v0.55・v0.56（エリカの香水）
                                         LookOpponentHandReturnOneThenMayDraw),  # v0.80: ロケット団の暗躍
                        "trainer_draw_declined": (EachPlayerMayDraw, LookOpponentHandReturnOneThenMayDraw), "trainer_discard_declined": DiscardFromHandThenDrawTrainer}.get(
                kind, (ArrangeOwnDeckTopTrainer, LookTopTakeRestDiscardTrainer, LookTopTakePokemonThenShuffle, ShuffleThenArrangeDeckTop, LookTopTakeTrainerThenShuffleLock)
                if kind == "look_at_deck_top" else ArrangeOwnDeckTopTrainer)  # v0.80: 新ポケモン図鑑HANDY808・ポケモンギア
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(trainer_effect, expected):
                problems.append(f"{e['turn']} 番の {kind} が、使っている最中のトレーナーの処理のものではない")
            elif kind == "reveal_hand" and sorted(e["cards"]) != sorted(hand[e["player"]]):
                problems.append(f"{e['turn']} 番にプレイヤー {e['player']} が見せた手札 {e['cards']} が、ログから組み立てた手札と違う")
            elif kind == "look_at_hand" and (e["player"] != user or e["owner"] != 1 - user or sorted(e["cards"]) != sorted(hand[e["owner"]])):
                problems.append(f"{e['turn']} 番に見た相手の手札 {e['cards']} が、ログから組み立てた相手の手札と違う")
            elif kind == "revealed_hand_to_deck":
                if any(state.printed_def(uid).category != "trainer" for uid in e["cards"]) \
                        or sorted(e["cards"]) != sorted(uid for uid in hand[e["player"]] if state.printed_def(uid).category == "trainer"):
                    problems.append(f"{e['turn']} 番に見せた手札から山札にもどしたカード {e['cards']} が、手札のトレーナーカードのすべてではない")
                for uid in e["cards"]:
                    from_hand(e, e["player"], uid)
            elif kind in ("look_at_deck_top", "look_at_deck_top_none", "look_at_deck_top_declined") and (e["player"] != user or e["owner"] != user):
                problems.append(f"{e['turn']} 番の {kind} が、使ったプレイヤーの自分の山札ではない")
            elif kind == "look_at_deck_top" and isinstance(trainer_effect, (ShuffleThenArrangeDeckTop, LookTopTakeTrainerThenShuffleLock)):
                # v0.80: 新ポケモン図鑑HANDY808（切ったあと上のちょうど look 枚を見て並べかえる）・ポケモンギア（上のちょうど look 枚を見る）
                if e["count"] != trainer_effect.look or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番の {trainer_effect.implementation_id} で見たカード {e['cards']} が、自分の山札の上の {trainer_effect.look} 枚ではない")
                if isinstance(trainer_effect, ShuffleThenArrangeDeckTop):
                    arrange_due = e
            elif kind == "look_at_deck_top" and isinstance(trainer_effect, LookTopTakePokemonThenShuffle):
                # v0.73: マスターボール。自分の山札の上のちょうど look 枚を見る（そのあとポケモンのカード 1 枚を見せて手札に加えるか、選ばずに終わり、山札を切る）
                if e["count"] != trainer_effect.look or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番のマスターボールで見たカード {e['cards']} が、自分の山札の上の {trainer_effect.look} 枚ではない")
            elif kind == "look_at_deck_top" and isinstance(trainer_effect, LookTopTakeRestDiscardTrainer):
                # v0.55: カスミのいかり。自分の山札の上のちょうど look 枚を見る（そのあと手札に加えるカード・トラッシュするカードに分ける）
                if e["count"] != trainer_effect.look or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番のカスミのいかりで見たカード {e['cards']} が、自分の山札の上の {trainer_effect.look} 枚ではない")
                looked_due = e
            elif kind == "look_at_deck_top":
                if not 1 <= e["count"] <= trainer_effect.max_cards or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番のポケモン図鑑で見たカード {e['cards']} が、自分の山札の上の {trainer_effect.max_cards} 枚までではない")
                arrange_due = e
        elif kind == "hand_to_deck" and "power" in e:
            # v0.96: ［ENGAGE］。それぞれのプレイヤーが、自分の手札をすべて見せずに山札にもどす → すぐあとに切る → 4 枚まで引く（引けるだけ。p.312）
            # v0.99: ［HELP］。使ったプレイヤーの手札をすべて見せずに山札にもどす → すぐあとに切る → もどした枚数をちょうど引く
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, (E.EachPlayerMayReturnHandThenDrawOnEntry, E.ReturnHandThenDrawSameWithBenchLetters)) or not e["cards"]                     or sorted(e["cards"]) != sorted(hand[e["player"]]):
                problems.append(f"{e['turn']} 番に［ENGAGE］・［HELP］で山札にもどしたカード {e['cards']} が、ログから組み立てたプレイヤー {e['player']} の手札のすべてではない")
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
            if isinstance(effect, E.EachPlayerMayReturnHandThenDrawOnEntry):
                shuffle_due, exchange_due = e, (e["player"], effect.draw, e["turn"])
            elif isinstance(effect, E.ReturnHandThenDrawSameWithBenchLetters):
                shuffle_due, exchange_due = e, (e["player"], len(e["cards"]), e["turn"], "exact")
        elif kind == "hand_to_deck_top":
            # v0.118: ［トランスポート］。使ったプレイヤーの手札の 1 枚を、見せずに山札の上に置く（切らない。山札は組み立て直さない。直前のドローとの並びは v118_problems）
            if not isinstance(_power_effect(state, e.get("power")), E.DrawThenPutHandCardOnDeckTop):
                problems.append(f"{e['turn']} 番の hand_to_deck_top（カード {e.get('card')}）が、［トランスポート］の処理のものではない")
            from_hand(e, e["player"], e["card"])
        elif kind == "hand_return_declined":
            # v0.96: ［ENGAGE］で手札をもどさなかった（手札・山札は変わらない）
            if not isinstance(_power_effect(state, e.get("power")), E.EachPlayerMayReturnHandThenDrawOnEntry):
                problems.append(f"{e['turn']} 番の hand_return_declined が、［ENGAGE］の処理のものではない")
        elif kind == "hand_to_deck" and isinstance(_effect_of_event(state, e), LookOpponentHandCardToDeck):
            # v0.47: おどろかす。見た相手の手札の 1 枚（直前の look_at_card）を、相手が山札にもどし（見せない）、すぐあとに相手の山札を切る
            if not _same_attack(attack_window, e) or e["player"] != 1 - attack_window["player"] or prior is None or prior["kind"] != "look_at_card" \
                    or tuple(e["cards"]) != (prior["card"],) or prior["owner"] != e["player"]:
                problems.append(f"{e['turn']} 番のおどろかすで山札にもどしたカード {e['cards']} が、直前に見た相手の手札のカードではない")
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
            shuffle_due = e
        elif kind == "hand_to_deck":
            # v0.44: てじな・ラッキーたまご。ワザを使ったプレイヤーの手札のカードを、見せずに山札にもどす（cards は手札の並びの順。山札は組み立て直さない）
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] \
                    or not isinstance(_effect_of_event(state, e), (ReturnHandThenRevealBasicEnergy, CoinDrawOrReturnHandToDeck, ShuffleHandIntoDeckThenDraw)) \
                    or not e["cards"] or len(set(e["cards"])) != len(e["cards"]):
                problems.append(f"{e['turn']} 番に手札から山札にもどしたカード {e['cards']} が、そのワザ（てじな・ラッキーたまご）の処理のものではない")
            hand_before = list(hand[e["player"]])
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
            effect = _effect_of_event(state, e)
            if isinstance(effect, ShuffleHandIntoDeckThenDraw):
                # v0.46: サイコエクスチェンジ。手札をすべてもどす → すぐあとに切る → count 枚まで引く
                if sorted(e["cards"]) != sorted(hand_before):
                    problems.append(f"{e['turn']} 番のサイコエクスチェンジで山札にもどしたカード {e['cards']} が、ログから組み立てた手札 {hand_before} と違う（すべてもどす）")
                shuffle_due, exchange_due = e, (e["player"], effect.count, e["turn"])
            if isinstance(effect, CoinDrawOrReturnHandToDeck):
                # v0.305（docs/audit-lucky-egg-short-v0.305.md）: 手札が説明の枚数より少なく、続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）の記録がすぐ前に
                # あれば、もどすのは手札のあるだけ（記録のプレイヤー・発生元・必要な数が説明と、選べる数・処理する数がログから組み立てた手札の枚数ともどした枚数と同じ）
                short = prior is not None and prior["kind"] == "convention_applied" and prior.get("convention") in TR10_RULES \
                    and prior.get("player") == e["player"] and prior.get("target_owner") == e["player"] and prior.get("source") == e.get("effect") \
                    and prior.get("required") == effect.count and prior.get("available") == len(hand_before) == prior.get("processed") == len(e["cards"])
                if len(e["cards"]) != effect.count and not short:
                    problems.append(f"{e['turn']} 番のラッキーたまごで山札にもどしたカードが {len(e['cards'])} 枚（説明は {effect.count} 枚）")
                shuffle_due = e
        elif kind == "move_opponent_energy":
            # v0.45: じりょくせん。相手の対戦ポケモンの基本エネルギーカード（同じ uid）を、相手の控えポケモンにつける。つける控えが「とうめい」で受けなければ
            # 持ち主のトラッシュ（CR-TRANSPARENCY-ENERGY-BOMB と同じ読み方）
            source, target, uid = e["pokemon_id"], e["to_pokemon_id"], e["energy"]
            mover = _effect_of_event(state, e) if attack_window is not None else None
            control = isinstance(mover, E.FailOnTailsMoveOpponentFieldEnergy)  # v0.116: エナジーコントロール（はがしたポケモンにつけてもよい）
            card_ok = state.printed_def(uid).category == "energy" if isinstance(mover, E.CoinMoveOpponentEnergyCardToBenchOrFail) else state.printed_def(uid).is_basic_energy
            if not _same_attack(attack_window, e) or e["attacker"] != attack_window["player"] or e["player"] == e["attacker"] \
                    or not isinstance(mover, (DamageThenMoveOpponentEnergyToBench, E.CoinMoveOpponentEnergyCardToBenchOrFail, E.FailOnTailsMoveOpponentFieldEnergy)) \
                    or uid not in energy.get(source, ()) or not card_ok or owner.get(uid) != e["player"] or pokemon_owner.get(target) != e["player"] \
                    or target == source and not control or target not in in_play or e["result"] not in ("attached", "evaded"):
                problems.append(f"{e['turn']} 番のじりょくせんのエネルギー {uid}（{source} → {target}）が、そのワザの処理のものではない")
            else:
                energy[source].remove(uid)
                if e["result"] == "attached":
                    energy[target].append(uid)
                else:
                    discard[e["player"]].append(uid)
                    if attack_window["reception"].get(target) is not False:
                        problems.append(f"{e['turn']} 番のじりょくせんで、「とうめい」で受けないと決まっていない控え {target} のかわりにトラッシュした")
        elif kind == "attached_cards_to_hand":
            # v0.116: ツイスター。相手の対戦ポケモンについているエネルギーカード・トレーナーカードをすべて、カードごとの持ち主の手札にもどす（トラッシュを通さない）
            pid = e["pokemon_id"]
            cards = (*e["energy"], *e["trainers"])
            if not _same_attack(attack_window, e) or e["by_player"] != attack_window["player"] or e["player"] == e["by_player"] \
                    or not isinstance(_effect_of_event(state, e), E.DamageThenCoinReturnAttachedCardsToHand) or pid not in in_play \
                    or pokemon_owner.get(pid) != e["player"] or any(uid not in energy.get(pid, ()) for uid in e["energy"]) \
                    or tuple(e["owners"]) != tuple(owner.get(uid) for uid in cards) or any(state.printed_def(uid).category != "trainer" for uid in e["trainers"]):
                problems.append(f"{e['turn']} 番に手札にもどしたついているカード {cards}（ポケモン {pid}）が、ツイスターの処理・ログから組み立てた場と合わない")
            for uid in e["energy"]:
                if uid in energy.get(pid, ()):
                    energy[pid].remove(uid)
                converted_units.pop(uid, None)
                hand[owner[uid]].append(uid)
            for uid in e["trainers"]:
                if uid in tools_on.get(pid, ()):
                    tools_on[pid].remove(uid)
                hand[owner[uid]].append(uid)
        elif kind == "take_deck_top":
            # v0.45: てつだうふり。相手の山札の一番上のカードを、トレーナーなら相手のトラッシュ、それ以外なら相手の手札へ（カードを引くことではない。山札は組み立て
            # 直さない）。見たのはワザを使ったプレイヤー
            uid = e["card"]
            expected = "discard" if state.printed_def(uid).category == "trainer" else "hand"
            if not _same_attack(attack_window, e) or e["looker"] != attack_window["player"] or e["player"] == e["looker"] \
                    or not isinstance(_effect_of_event(state, e), CoinOpponentDeckTopDiscardTrainerElseHand) or owner.get(uid) != e["player"] \
                    or e["destination"] != expected:
                problems.append(f"{e['turn']} 番のてつだうふりのカード {uid}（{e['destination']}）が、そのワザの処理のものではない")
            (discard if e["destination"] == "discard" else hand)[e["player"]].append(uid)
        elif kind == "put_discard_on_deck_top" and "trainer_card" in e:
            # v0.53: リサイクル。使っている最中のそのトレーナーで、自分のトラッシュのカードを自分の山札の上にのせる（切らない。山札は組み立て直さない）
            uid = e["card"]
            if using_trainer.get(e["player"]) != e["trainer_card"] or e["chooser"] != e["player"] or owner.get(uid) != e["player"] \
                    or uid not in discard[e["player"]] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), TakeFromDiscardTrainer):
                problems.append(f"{e['turn']} 番に山札の上にのせたカード {uid} が、リサイクルを使ったプレイヤーのトラッシュのカードではない")
            else:
                discard[e["player"]].remove(uid)
        elif kind == "discard_to_deck":
            # v0.53: 夜の廃品回収。自分のトラッシュのカードを見せて山札にもどす（このあと切る。山札は組み立て直さない）
            # v0.80: エネルギーチャージ（自分のトラッシュのエネルギーカード）・タイムカプセル（それぞれのプレイヤーが自分のトラッシュから）
            capsule = isinstance(_trainer_effect_of(state, e["trainer_card"]), EachPlayerReturnDiscardToDeckThenHandLock) \
                and using_trainer.get(trainer_user(e["trainer_card"])) == e["trainer_card"]
            for uid in e["cards"]:
                if (using_trainer.get(e["player"]) != e["trainer_card"] and not capsule) or owner.get(uid) != e["player"] or uid not in discard[e["player"]]:
                    problems.append(f"{e['turn']} 番に山札にもどしたカード {uid} が、使ったプレイヤーのトラッシュのカードではない")
                else:
                    discard[e["player"]].remove(uid)
        elif kind in ("each_player_recover", "each_player_discard_to_deck"):
            # v0.83: おたがいのプレイヤーが選ぶワザ（ふしぎなはばたき・あかりでてらす・すくいあげる）。そのプレイヤー自身のトラッシュの、ワザの登録の種類のカードを、手札に加える・
            # 山札にもどす（山札は組み立て直さない。このあと、もどしたプレイヤーの山札を切る）
            effect = _effect_of_event(state, e)
            to_hand = kind == "each_player_recover"
            ok = isinstance(effect, EachPlayerRecoverFromDiscard) and (effect.destination == "hand") == to_hand and len(e["cards"]) <= effect.max_cards
            for uid in e["cards"]:
                if not ok or owner.get(uid) != e["player"] or uid not in discard[e["player"]] or (
                        effect.category == "pokemon" and state.printed_def(uid).category != "pokemon"):
                    problems.append(f"{e['turn']} 番に{'手札に加えた' if to_hand else '山札にもどした'}カード {uid} が、プレイヤー {e['player']} のトラッシュの選べるカードではない")
                else:
                    discard[e["player"]].remove(uid)
                    if to_hand:
                        hand[e["player"]].append(uid)
        elif kind == "milled_to_hand":
            # v0.73: 熱血!。すぐ前に同じトレーナーで山札の上からトラッシュしたカード（deck_top_to_discard）のうち、その色の基本エネルギーカードのすべてを手札に加える
            # （前からトラッシュにあったカードは加えない）
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            user = trainer_user(e["trainer_card"])
            milled = prior["cards"] if prior is not None and prior["kind"] == "deck_top_to_discard" and prior.get("trainer_card") == e["trainer_card"] else None
            expected = None if milled is None or not isinstance(trainer_effect, DiscardDeckTopThenReturnTypeEnergy) else tuple(
                uid for uid in milled if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides is trainer_effect.energy_type)
            if using_trainer.get(user) != e["trainer_card"] or e["player"] != user or tuple(e["cards"]) != expected \
                    or any(uid not in discard[user] for uid in e["cards"]):
                problems.append(f"{e['turn']} 番に熱血!で手札に加えたカード {e['cards']} が、すぐ前にトラッシュしたカードのその色の基本エネルギーカードのすべてではない")
            else:
                for uid in e["cards"]:
                    discard[user].remove(uid)
                    hand[user].append(uid)
        elif kind == "power_recover_from_discard":
            # v0.122: ［WANT］・［かせきのみちびき］。使ったプレイヤーのトラッシュのカードを手札に加える（カードの種類・コインは v122_problems が確かめる）
            uid = e["card"]
            if owner.get(uid) != e["player"] or uid not in discard[e["player"]]:
                problems.append(f"{e['turn']} 番に特殊能力でトラッシュから手札に加えたカード {uid} が、使ったプレイヤーのトラッシュにない")
            else:
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind == "retrieve_trainer":
            # v0.53: ダウジングマシーン。自分のトラッシュのトレーナーカードを手札に加える（使うための条件ですてたカードも選べる。使っている最中のこのカードは選べない）
            uid = e["card"]
            rod = isinstance(_trainer_effect_of(state, e["trainer_card"]), CoinTakeEvolutionOrBasicFromDiscard)  # v0.80: すごいつりざお（進化カード・たねポケモン）
            # v0.121: ボロのつりざお。すぐ前の 2 枚のコインがどちらも「おもて」ならポケモンのカード（ベイビィ・たね・進化カード）、どちらも「うら」ならトレーナーカード
            old_rod = isinstance(_trainer_effect_of(state, e["trainer_card"]), E.CoinsTakePokemonOrTrainerFromDiscard)
            rod_coins = [x["result"] for x in _trainer_coins_since_play(state, e)] if old_rod else []
            wanted = ("pokemon" if rod_coins == ["heads", "heads"] else "trainer" if rod_coins == ["tails", "tails"] else None) if old_rod else None
            if using_trainer.get(e["player"]) != e["trainer_card"] or uid == e["trainer_card"] or owner.get(uid) != e["player"] \
                    or uid not in discard[e["player"]] or (state.printed_def(uid).category != wanted if old_rod
                                                           else state.printed_def(uid).category != "trainer" if not rod
                                                           else not (state.printed_def(uid).is_basic_pokemon or state.printed_def(uid).is_evolution_pokemon)):
                problems.append(f"{e['turn']} 番に手札に加えたカード {uid} が、使ったプレイヤーのトラッシュのトレーナーカードではない")
            else:
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind == "deck_top_to_discard" and "power" in e:
            # v0.86: エンテイの［おたけび］で、自分の山札の上から 5 枚をトラッシュした（山札は組み立て直さないので、持ち主・手札とトラッシュにないことで確かめる）。そのあとに
            # つける「炎」エネルギーカードは、このトラッシュしたカードの中だけ（power_attach_from_discard で確かめる）
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, DiscardDeckTopAttachTypeEnergyThenEndTurn) or e["player"] != turn_player \
                    or len(e["cards"]) != tr9_mill_count(prior, e, getattr(effect, "count", None)):  # v0.256: 山札の不足の規約の記録があれば、あるだけ
                problems.append(f"{e['turn']} 番の特殊能力 {e['power']} による山札のトラッシュ {e['cards']} が、［おたけび］の処理と合わない")
            for uid in e["cards"]:
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]]:
                    problems.append(f"{e['turn']} 番に［おたけび］で山札からトラッシュしたカード {uid} が、プレイヤー {e['player']} の山札のカードではない")
                    continue
                discard[e["player"]].append(uid)
            howl_milled[e["player"]] = (e["power"], set(e["cards"]))
        elif kind in ("trainer_discard_energy", "trainer_return_energy", "trainer_move_energy", "looked_to_hand", "looked_to_discard", "discard_pile_to_deck",
                      "deck_top_to_discard", "opponent_hand_to_deck", "trainer_switch_skipped"):
            # v0.55: すぐに使い終わるトレーナー。使っている最中のそのトレーナーの処理で、場のエネルギーカード・山札の上のカード・トラッシュ・相手の手札を動かす
            # （山札は組み立て直さない）。並び・数・側は instant_trainer_problems が確かめる
            user = trainer_user(e["trainer_card"])
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or trainer_effect is None:
                problems.append(f"{e['turn']} 番の {kind} が、使っている最中のトレーナーの処理のものではない")
            elif kind in ("trainer_discard_energy", "trainer_return_energy"):
                pid = e["pokemon_id"]
                if pid not in in_play or pokemon_owner.get(pid) != e["player"] or any(uid not in energy.get(pid, []) for uid in e["cards"]) or not e["cards"] \
                        or any(owner.get(uid) != e["player"] or state.printed_def(uid).category != "energy" for uid in e["cards"]) \
                        or (kind == "trainer_return_energy" and not isinstance(trainer_effect, CoinsUntilTailsReturnOpponentActiveEnergyThenEndTurn)
                            and (e["player"] != user or any(not state.printed_def(uid).is_basic_energy for uid in e["cards"]))) \
                        or (kind == "trainer_return_energy" and isinstance(trainer_effect, CoinsUntilTailsReturnOpponentActiveEnergyThenEndTurn)
                            and (e["player"] != 1 - user or e.get("user") != user)):  # v0.127: 怪電波マシーンは相手のカード（特殊エネルギーも）を相手の手札に
                    problems.append(f"{e['turn']} 番に {kind} で動かしたカード {e['cards']} が、ログから組み立てたポケモン {pid} のエネルギーカードではない")
                else:
                    for uid in e["cards"]:
                        energy[pid].remove(uid)
                    (discard if kind == "trainer_discard_energy" else hand)[e["player"]].extend(e["cards"])
            elif kind == "trainer_move_energy":
                source, target = e["from_pokemon_id"], e["to_pokemon_id"]
                if source == target or e["player"] != user or any(pokemon_owner.get(pid) != user or pid not in in_play for pid in (source, target)) \
                        or tuple(energy.get(source, [])) != tuple(e["cards"]):
                    problems.append(f"{e['turn']} 番のナツメのつけなおし {e['cards']}（{source} → {target}）が、ログから組み立てた移動元のエネルギーカードのすべてではない")
                else:
                    energy[source] = []
                    energy[target].extend(e["cards"])
            elif kind in ("looked_to_hand", "looked_to_discard"):
                if looked_due is None or e["player"] != user or any(uid not in looked_due["cards"] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番の {kind} のカード {e['cards']} が、すぐ前にカスミのいかりで見たカードではない")
                (hand if kind == "looked_to_hand" else discard)[e["player"]].extend(e["cards"])
                if kind == "looked_to_discard":
                    looked_due = None
            elif kind == "discard_pile_to_deck":
                if e["player"] != user or sorted(e["cards"]) != sorted(discard[user]):
                    problems.append(f"{e['turn']} 番のトラッシュ交換で山札にもどしたカード {e['cards']} が、ログから組み立てたトラッシュのすべてではない")
                discard[user] = []
            elif kind == "deck_top_to_discard":
                if e["player"] != user or any(owner.get(uid) != user or uid in hand[user] or uid in discard[user] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番のトラッシュ交換で山札の上からトラッシュしたカード {e['cards']} が、自分の山札のカードではない")
                discard[user].extend(e["cards"])
            elif kind == "opponent_hand_to_deck":
                any_card = isinstance(_trainer_effect_of(state, e["trainer_card"]), LookOpponentHandReturnOneThenMayDraw)  # v0.80: ロケット団の暗躍（好きなカード）
                if e["player"] != 1 - user or e["looker"] != user or (state.printed_def(e["card"]).category != "trainer" and not any_card):
                    problems.append(f"{e['turn']} 番に相手の山札にもどさせたカード {e['card']} が、相手の手札のトレーナーカードではない")
                from_hand(e, e["player"], e["card"])
        elif kind == "prize_revealed":
            # v0.80: カードめくりゲーム。使っている最中のそのトレーナーで、相手のうらのサイドを 1 枚おもてにする（そのまま）
            user = trainer_user(e["trainer_card"])
            uid = e["card"]
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), GuessOpponentPrizeKind) \
                    or e["player"] != 1 - user or owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] \
                    or ids.get(uid) in in_play or uid in face_up_log:
                problems.append(f"{e['turn']} 番にカードめくりゲームでおもてにしたカード {uid} が、相手のうらのサイドのカードではない")
            face_up_log.add(uid)
        elif kind == "prizes_to_deck":
            # v0.80: にせオーキドの発明。相手のサイドをすべて山札にもどす（おもてのサイドの記録も除く。サイドを取ることではない）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), LookOpponentPrizesMayRedeal) \
                    or e["player"] != 1 - user or e["looker"] != user or len(e["cards"]) != e["count"]:
                problems.append(f"{e['turn']} 番ににせオーキドの発明で山札にもどしたサイド {e['cards']} が、そのトレーナーの処理ではない")
            face_up_log.difference_update(e["cards"])
        elif kind == "prizes_revealed":
            # v0.63: ロケット団参上!。使っている最中のそのトレーナーで、お互いのサイドのカード（そのときサイドにある裏のカード）をおもてにする
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), RevealAllPrizesTrainer) \
                    or any(owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or ids.get(uid) in in_play or uid in face_up_log
                           for uid in e["cards"]) or len(e["cards"]) != len(e["positions"]):
                problems.append(f"{e['turn']} 番にロケット団参上!でおもてにしたカード {e['cards']} が、プレイヤー {e['player']} の裏のサイドのカードではない")
            face_up_log.update(e["cards"])
        elif kind == "set_aside_hand":
            # v0.63: くすぐりマシーンの「おもて」。使ったプレイヤーの相手の手札をすべて、手札とは別の場所に置く（ログから組み立てた手札のすべて）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), CoinSetAsideOpponentHandElseEndTurn) \
                    or e["player"] != 1 - user or e["user"] != user or sorted(e["cards"]) != sorted(hand[e["player"]]) or e["count"] != len(e["cards"]) \
                    or e["return_turn"] != e["turn"] + 1:
                problems.append(f"{e['turn']} 番にくすぐりマシーンで置いたカード {e['cards']} が、相手の手札のすべてではない（もどす番 {e['return_turn']}）")
            hand[e["player"]] = []
            if e["cards"]:
                set_aside_log[("hand_set_aside", e["player"], e["trainer_card"])] = {"cards": tuple(e["cards"]), "return_turn": e["return_turn"]}
        elif kind == "face_down_bench":
            # v0.63: たたきつけろ!挑戦状。使っている最中のそのトレーナーで、選ぶプレイヤーの山札のたねポケモンをうらにしてベンチに出す（場のポケモンにはしない）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), ChallengeBenchFromDecks) \
                    or any(owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or ids.get(uid) in in_play
                           or not state.printed_def(uid).is_basic_pokemon for uid in e["cards"]) or not e["cards"] or e["count"] != len(e["cards"]):
                problems.append(f"{e['turn']} 番に挑戦状でうらにして出したカード {e['cards']} が、プレイヤー {e['player']} の山札のたねポケモンではない")
            set_aside_log[("face_down_bench", e["player"], e["trainer_card"])] = {"cards": tuple(e["cards"]), "return_turn": None}
        elif kind == "face_down_revealed":
            # v0.63: うらにして出したカードを、置いた順に表にして場のポケモンにする（新しい場のポケモンの番号）
            group = set_aside_log.pop(("face_down_bench", e["player"], e["trainer_card"]), None)
            if group is None or group["cards"] != tuple(e["cards"]) or len(e["pokemon_ids"]) != len(e["cards"]):
                problems.append(f"{e['turn']} 番に表にしたカード {e['cards']} が、うらにして出したカード {group} ではない")
            for uid, pid in zip(e["cards"], e["pokemon_ids"]):
                enter(uid)
                if ids[uid] != pid:
                    problems.append(f"{e['turn']} 番に表にしたカード {uid} の場のポケモンの番号 {pid} が、ログの順番の番号 {ids[uid]} と違う")
        elif kind == "quiz_card_set":
            # v0.63: カツラのクイズ その3。使ったプレイヤーの手札のワザを持つポケモンのカードを、おもてを下にして置く（手札から出る）
            user = trainer_user(e["trainer_card"])
            quiz = _trainer_effect_of(state, e["trainer_card"])
            # v0.80: カツラのクイズ その2（手札のどのカードでも）・ポケモン性格判定（進化カード）
            accepted = (state.printed_def(e["card"]).category == "pokemon" and bool(state.printed_def(e["card"]).attacks)) if isinstance(quiz, BlainesQuiz) \
                else isinstance(quiz, SetAsideGuessKindQuiz) and (quiz.kinds != "personality" or state.printed_def(e["card"]).is_evolution_pokemon)
            if isinstance(quiz, BlainesHeightQuiz):
                # v0.129: その1。手札の「ポケモン」のカードで、図鑑番号がちょうど 1 つあり、その種族の参照値がある（ないカードは選ぶと止めるので置かない）
                dex = state.printed_def(e["card"]).dex
                accepted = state.printed_def(e["card"]).category == "pokemon" and len(dex) == 1 and dex[0] in load_species_heights().by_dex
            if using_trainer.get(user) != e["trainer_card"] or e["player"] != user or not accepted:
                problems.append(f"{e['turn']} 番にクイズで置いたカード {e['card']} が、使ったプレイヤーの手札のワザを持つポケモンのカードではない")
            from_hand(e, e["player"], e["card"])
            set_aside_log[("quiz_card", e["player"], e["trainer_card"])] = {"cards": (e["card"],), "return_turn": None}
        elif kind == "quiz_reveal":
            # v0.63: 置いたカードをおもてにした（正解は答えの名前と置いたカードの名前が同じ）。答え（quiz_answer）はすぐ前
            group = set_aside_log.get(("quiz_card", e["player"], e["trainer_card"]))
            answered = prior if prior is not None and prior["kind"] == "quiz_answer" else None
            if group is None or group["cards"] != (e["card"],) or answered is None or answered["player"] != 1 - e["player"] \
                    or e["correct"] != (answered["answer"] == state.printed_def(e["card"]).name_ja) or e["name"] != state.printed_def(e["card"]).name_ja:
                problems.append(f"{e['turn']} 番のクイズの表にしたカード {e['card']}・正解 {e['correct']} が、置いたカード・すぐ前の答えと合わない")
        elif kind == "set_aside_returned":
            # v0.63: 置いておいたカードを持ち主の手札にもどす（くすぐりマシーンはもどす番の番の終わり、クイズは答えのあと）
            key = ("hand_set_aside" if e["reason"] == "expired" else "quiz_card", e["player"], e["trainer_card"])
            group = set_aside_log.pop(key, None)
            if group is None or group["cards"] != tuple(e["cards"]) or (e["reason"] == "expired" and group["return_turn"] != e["turn"]) \
                    or (e["reason"] == "quiz") != ("cards" in e.get("face_up", ())):
                problems.append(f"{e['turn']} 番に手札にもどしたカード {e['cards']}（{e['reason']}）が、置いておいたカード {group} ではない")
            hand[e["player"]].extend(e["cards"])
        elif kind == "trainer_bench_from_hand":
            # v0.56: エリカの香水。使っている最中のそのトレーナーで、使ったプレイヤーが選んだ相手（持ち主）の手札のたねポケモンを、持ち主のベンチに出す（新しい場のポケモン）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), LookOpponentHandThenBenchBasics) \
                    or e["chooser"] != user or e["player"] != 1 - user or not state.printed_def(e["card"]).is_basic_pokemon or owner.get(e["card"]) != e["player"]:
                problems.append(f"{e['turn']} 番にエリカの香水でベンチに出させたカード {e['card']} が、相手の手札のたねポケモンではない")
            from_hand(e, e["player"], e["card"])
            enter(e["card"])
            if ids[e["card"]] != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番にベンチに出させたカード {e['card']} の場のポケモンの番号 {e['pokemon_id']} が、ログの順番の番号 {ids[e['card']]} と違う")
            key = entry_opportunity(e["card"], from_hand=True)
            if key is not None:
                entry_due[e["pokemon_id"]] = (e["turn"], key)  # v0.86: 相手のトレーナーで手札から場に出させられたたねポケモンの使う機会
        elif kind == "attack_bench_from_hand":
            # v0.121: ぶきみなとおぼえ・ちょうはつ。ワザの処理の中で、選ぶプレイヤー（ぶきみなとおぼえはワザを使ったプレイヤー。ちょうはつはカードの持ち主の相手）が、持ち主の手札の
            # ベイビィ・たねポケモンのカードを、持ち主のベンチに出す（新しい場のポケモン）。場に出たときの特殊能力を持つカードは選ぶと止める（出さない）
            effect = _effect_of_event(state, e)
            ok = _same_attack(attack_window, e) and e.get("attacker") == attack_window["player"] and e["chooser"] == 1 - e["player"] \
                and isinstance(effect, (E.BenchOpponentHandBasicThenSwitchOrFail, E.EachPlayerBenchesOpponentHandBasics)) \
                and (isinstance(effect, E.EachPlayerBenchesOpponentHandBasics) or e["chooser"] == attack_window["player"]) \
                and state.printed_def(e["card"]).is_baby_or_basic_pokemon and owner.get(e["card"]) == e["player"] \
                and entry_opportunity(e["card"], from_hand=True) is None
            if not ok:
                problems.append(f"{e['turn']} 番にワザで相手の手札からベンチに出したカード {e['card']} が、そのワザの処理の相手の手札のベイビィ・たねポケモンではない")
            from_hand(e, e["player"], e["card"])
            enter(e["card"])
            if ids[e["card"]] != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番にベンチに出したカード {e['card']} の場のポケモンの番号 {e['pokemon_id']} が、ログの順番の番号 {ids[e['card']]} と違う")
        elif kind == "trainer_hand_to_active":
            # v0.56: トレーナー「マチス」。バトル場のポケモンをベンチにもどし、手札のたねポケモンを直接バトル場に出す（新しい場のポケモン）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), BenchActiveThenHandBasicToActive) \
                    or e["player"] != user or active_of.get(user) != e["old_active_pokemon_id"] or not state.printed_def(e["card"]).is_basic_pokemon:
                problems.append(f"{e['turn']} 番にマチスでバトル場に出したカード {e['card']} が、使ったプレイヤーの手札のたねポケモン（もとのバトル場 {e['old_active_pokemon_id']}）ではない")
            from_hand(e, e["player"], e["card"])
            enter(e["card"])
            active_of[e["player"]] = ids[e["card"]]
            if ids[e["card"]] != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番にバトル場に出したカード {e['card']} の場のポケモンの番号 {e['pokemon_id']} が、ログの順番の番号 {ids[e['card']]} と違う")
            key = entry_opportunity(e["card"], from_hand=True, on_bench=False)
            if key is not None:
                entry_due[e["pokemon_id"]] = (e["turn"], key)  # v0.86: マチスで手札からバトル場に出したたねポケモンの使う機会
        elif kind == "hand_positions_to_deck":
            # v0.56: ロケット団のワナ。おもてを見ないで選んだ相手の手札の位置のカードを、相手（持ち主）の山札にもどす（このあと切る。山札は組み立て直さない）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), CoinReturnOpponentHandPositions) \
                    or e["chooser"] != user or e["player"] != 1 - user or not 1 <= len(e["cards"]) <= 3 or len(e["positions"]) != len(e["cards"]) \
                    or any(not 0 <= i < len(hand[e["player"]]) for i in e["positions"]) or any(uid not in hand[e["player"]] for uid in e["cards"]):
                problems.append(f"{e['turn']} 番にロケット団のワナでもどしたカード {e['cards']}（位置 {e['positions']}）が、ログから組み立てた相手の手札のその位置のカードではない")
            for uid in e["cards"]:
                from_hand(e, e["player"], uid)
        elif kind == "swap_prize_with_hand":
            # v0.56: カスミのわがまま。見たサイドの位置のカードと手札のカードを入れかえる（サイドの枚数は変わらない）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), LookPrizeAskSwapElseDraw) \
                    or e["player"] != user or owner.get(e["to_hand"]) != user or e["to_hand"] in hand[user] or e["to_hand"] in discard[user]:
                problems.append(f"{e['turn']} 番のカスミのわがままの入れかえ（{e['to_prize']} ↔ {e['to_hand']}）が、使っている最中のその処理の自分のサイドと手札ではない")
            if ("to_hand" in e.get("face_up", ())) != (e["to_hand"] in face_up_log):
                problems.append(f"{e['turn']} 番のカスミのわがままで手札に来たサイド {e['to_hand']} のおもての印が、ログから組み立てたおもてのサイドと合わない")  # v0.63
            face_up_log.discard(e["to_hand"])
            from_hand(e, e["player"], e["to_prize"])
            hand[e["player"]].append(e["to_hand"])
            if e["to_prize"] in taken_cards:
                # v0.57 で直した v0.56 の監査の漏れ: 前に取ったサイドのカードを、カスミのわがままでサイドにもどした（また取れる。同じカードの 2 回目の取得ではない）
                taken_cards.remove(e["to_prize"])
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "attack_power_suppression":
            # v0.91: ポリゴンの「オールクリア」（ワザを使っているあいだの特殊能力の抑止）。そのワザの処理の中で、ワザを使ったプレイヤーに、消える番は与えた番。``trainer_card`` は
            # ワザを使ったポケモンのカード。ワザの処理のあと（reason attack_end）に消す
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or e["expires_turn"] != e["turn"] \
                    or not getattr(_effect_of_event(state, e), "suppresses_powers_while_used", False) or (e["player"], e["trainer_card"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番のオールクリアの特殊能力の抑止が、そのワザの処理の中の、その番だけのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"])] = e
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "attack_field_power_suppression":
            # v0.92: ナツメのゲンガーの「やみのはどう」（おたがいの場の特殊能力を、次の相手の番の終わりまで止める）。そのワザの処理の中で、ワザを使ったプレイヤーに、登録のワザの位置で、
            # 消える番は与えた番 + 1。``trainer_card``・``pokemon_id`` はワザを使ったポケモン（実際の実行者）
            # v0.114: ブビィの「モクモク」（次の自分の番の終わりまで）も同じ種類。消える番は登録のワザの ``field_effect_terms``（やみのはどうは + 1、モクモクは + 2）。期限が
            # 次の自分の番なので、同じカードで期限の違う効果が重なりうる（記録は (プレイヤー, カード, 消える番) で持つ）
            field_effect = _effect_of_event(state, e)
            terms = field_effect.field_effect_terms() if isinstance(field_effect, E.DamageThenFieldPowerSuppression) else None
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or terms is None or e["expires_turn"] != e["turn"] + terms[1] \
                    or e.get("pokemon_id") != attack_window["pokemon_id"] or (e["player"], e["trainer_card"], e["expires_turn"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番の「やみのはどう」の効果が、そのワザの処理の中の、ワザを使ったポケモンの、次の相手の番の終わりまでのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"], e["expires_turn"])] = e
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "attack_field_weakness_immunity":
            # v0.119: ヒトデマンの「なぞのこうせん」（自分の場の文面のタイプのポケモンが、次の相手の番に弱点の影響を受けない）。そのワザの処理の中で、ワザを使ったプレイヤーに、消える番は
            # 与えた番 + 1。``trainer_card``・``pokemon_id`` はワザを使ったポケモン。文面は印刷の日本語で照らす（エンジンの登録を読まない）
            text = state.definitions[e["card_id"]].attacks[e["attack_index"]].text_ja if e.get("card_id") in state.definitions else None
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or e["expires_turn"] != e["turn"] + 1 or V119_BEAM.fullmatch(text or "") is None \
                    or e.get("pokemon_id") != attack_window["pokemon_id"] or (e["player"], e["trainer_card"], e["expires_turn"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番の「なぞのこうせん」の効果が、そのワザの処理の中の、ワザを使ったポケモンの、次の相手の番の終わりまでのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"], e["expires_turn"])] = e
            v119["beams"].append({"player": e["player"], "turn": e["turn"], "pid": e.get("pokemon_id"), "key": e.get("effect"),
                                  "type": V119_BEAM.fullmatch(text or "").group(1) if V119_BEAM.fullmatch(text or "") else None})
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "opponent_power_suppression":
            # v0.87: ドガースの「ふしぎなガス」（ワザで与えた効果。相手の場の特殊能力を、次の相手の番の終わりまで止める）。そのワザの処理の中で、ワザを使ったプレイヤーに、
            # 登録のワザの位置で、消える番は与えた番 + 1。``trainer_card`` はワザを使ったポケモンのカード
            if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or e["expires_turn"] != e["turn"] + 1 \
                    or not isinstance(_effect_of_event(state, e), E.DamageThenSuppressOpponentPowersOnHeads) or (e["player"], e["trainer_card"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番の「ふしぎなガス」の効果が、そのワザの処理の中の、次の相手の番の終わりまでのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"])] = e
        elif kind == "trainer_effect_added" and e.get("effect_kind") in ("quicken_used", "group_attack_immunity"):
            # v0.117: ［QUICKEN］（特殊能力で与えた記録。``trainer_card`` は使ったポケモンのいちばん上のカード）。使った番の番のプレイヤーで、使った記録は使った番の終わりまで、「おもて」の効果は
            # 与えた番 + 1 の終わりまで。同じ番に、同じプレイヤーのほかの個体の使った記録はない（「この番に、すでに自分の場のほかのアンノーン「Q」の…」）
            quicken = _power_effect(state, e.get("power"))
            expires = e["turn"] + (0 if e["effect_kind"] == "quicken_used" else 1)
            others = [x for key, x in trainer_effects_log.items() if x.get("effect_kind") == "quicken_used" and x["player"] == e["player"] and x["turn"] == e["turn"]
                      and x.get("pokemon_id") != e.get("pokemon_id")]
            if not isinstance(quicken, E.CoinGroupAttackImmunityNextTurn) or e["player"] != turn_player or e["expires_turn"] != expires \
                    or (e["player"], e["trainer_card"], e["expires_turn"]) in trainer_effects_log or (e["effect_kind"] == "quicken_used" and others):
                problems.append(f"{e['turn']} 番の［QUICKEN］の記録 {e['effect_kind']}（ポケモン {e.get('pokemon_id')}・{e['expires_turn']} 番まで）が、使ったプレイヤーの番の、"
                                "文面の期間のものではない（同じ番のほかのアンノーンQ の使用のあと）")
            trainer_effects_log[(e["player"], e["trainer_card"], e["expires_turn"])] = e
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "group_attack_power_used":
            # v0.118: ［XXXXX］の使った記録（特殊能力で与えた記録。``trainer_card`` は使ったポケモンのいちばん上のカード）。そのワザの宣言といっしょの group_attack_power のすぐあとで、
            # 使った番の終わりまで
            if prior is None or prior["kind"] != "group_attack_power" or prior.get("pokemon_id") != e.get("pokemon_id") or e["player"] != turn_player                     or e["expires_turn"] != e["turn"] or not isinstance(_power_effect(state, e.get("power")), E.CoinsUntilTailsBonusToGroupAttack)                     or (e["player"], e["trainer_card"], e["expires_turn"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番の［XXXXX］の使った記録（ポケモン {e.get('pokemon_id')}・{e['expires_turn']} 番まで）が、宣言のすぐあとの、その番の終わりまでのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"], e["expires_turn"])] = e
        elif kind == "trainer_effect_added" and e.get("effect_kind") == "fossil_attack_bonus":
            # v0.122: ［げんしのゆめ］の「おもて」の効果（特殊能力で与えた記録。``trainer_card`` は使ったポケモンのいちばん上のカード）。使った番の終わりまで（コインは v122_problems が確かめる）
            if e["player"] != turn_player or e["expires_turn"] != e["turn"] or not isinstance(_power_effect(state, e.get("power")), E.CoinFossilAttackBonusThisTurn)                     or (e["player"], e["trainer_card"], e["expires_turn"]) in trainer_effects_log:
                problems.append(f"{e['turn']} 番の［げんしのゆめ］の効果（ポケモン {e.get('pokemon_id')}・{e['expires_turn']} 番まで）が、使ったプレイヤーの番の、その番の終わりまでのものではない")
            trainer_effects_log[(e["player"], e["trainer_card"], e["expires_turn"])] = e
        elif kind in ("request_answered", "trainer_effect_added"):
            # v0.56: 相手の答え（マチスの交渉・カスミのわがまま）・期限のある効果を与えた（カスミ・キョウ・見えない壁）。使っている最中のそのトレーナーの処理
            user = trainer_user(e["trainer_card"])
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            expected = (AskOpponentEachTakePrizeElseDraw, LookPrizeAskSwapElseDraw, ChallengeBenchFromDecks, E.SwapPleaseTrainer) if kind == "request_answered" \
                else (TrainerTurnEffectTrainer, DevolveOneToHandWithBan)  # v0.80: 退化スプレーHYPER（その番だけ、退化させたポケモンを進化させない）
            if kind == "request_answered" and isinstance(trainer_effect, LookOpponentPrizesMayRedeal):
                # v0.80: にせオーキドの発明（置きなおすかを決めるのは使ったプレイヤー）
                if using_trainer.get(user) != e["trainer_card"] or e["player"] != user:
                    problems.append(f"{e['turn']} 番の {kind} が、使っている最中のトレーナーの処理のものではない")
            elif kind == "trainer_effect_added" and isinstance(trainer_effect, DevolveOneToHandWithBan):
                here = next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)
                devolved = next((x for x in reversed(log[:here]) if x["kind"] in ("devolve", "play_trainer")), None)  # 退化で消した特殊状態・効果のログはあいだにある
                if using_trainer.get(user) != e["trainer_card"] or e["player"] != user or e["effect_kind"] != "evolution_ban" or e["expires_turn"] != e["turn"] \
                        or devolved is None or devolved["kind"] != "devolve" or devolved.get("trainer_card") != e["trainer_card"] or devolved["pokemon_id"] != e.get("pokemon_id"):
                    problems.append(f"{e['turn']} 番の退化スプレーHYPER の期限のある効果が、そのトレーナーで退化させたすぐあとの、その番の終わりまでのものではない")
                trainer_effects_log[(e["player"], e["trainer_card"])] = e
            elif using_trainer.get(user) != e["trainer_card"] or not isinstance(trainer_effect, expected) \
                    or e["player"] != (1 - user if kind == "request_answered" else user):
                problems.append(f"{e['turn']} 番の {kind} が、使っている最中のトレーナーの処理のものではない")
            elif kind == "trainer_effect_added":
                terms = trainer_effect.turn_effect_terms()
                if e["effect_kind"] != terms[0] or e["expires_turn"] != e["turn"] + terms[1] or (e["player"], e["trainer_card"]) in trainer_effects_log:
                    problems.append(f"{e['turn']} 番に与えた期限のある効果 {e['effect_kind']}（{e['expires_turn']} 番まで）が、登録の実装 {terms} と合わない")
                trainer_effects_log[(e["player"], e["trainer_card"])] = e
        elif kind == "trainer_effect_removed":
            # v0.114: おたがいの場の特殊能力を止める効果は (プレイヤー, カード, 消える番) で持つ（上）。ほかの効果は (プレイヤー, カード)
            info = trainer_effects_log.pop((e["player"], e["trainer_card"], e["expires_turn"]), None) or trainer_effects_log.pop((e["player"], e["trainer_card"]), None)
            reason = "attack_end" if e.get("effect_kind") == "attack_power_suppression" else "expired"  # v0.91: ワザを使っているあいだの抑止はワザの処理のあとに消す
            if info is None or e["reason"] != reason or e["turn"] != e["expires_turn"] or e["created_turn"] != info["turn"] or e["effect_kind"] != info["effect_kind"]:
                problems.append(f"{e['turn']} 番に消した期限のある効果（プレイヤー {e['player']}・カード {e['trainer_card']}）が、与えた効果の期限と合わない")
        elif kind == "trainer_turn_end":
            # v0.56: ロケット団員の「うら」。使い終えたそのトレーナーをトラッシュしたすぐあとに、番の終わりに進む
            if prior is None or prior["kind"] != "discard_trainer" or prior["card"] != e["trainer_card"] or e["player"] != turn_player \
                    or not getattr(_trainer_effect_of(state, e["trainer_card"]), "may_end_turn", False):
                problems.append(f"{e['turn']} 番のトレーナーの効果による番の終わりが、番を終えるトレーナーを使い終えたすぐあとではない")
        elif kind == "trainer_take_none":
            # v0.80: タイムカプセルは、それぞれのプレイヤーが自分のトラッシュから選ぶ（相手プレイヤーの選ばなかったログもある）
            capsule = isinstance(_trainer_effect_of(state, e["trainer_card"]), EachPlayerReturnDiscardToDeckThenHandLock) \
                and using_trainer.get(trainer_user(e["trainer_card"])) == e["trainer_card"]
            if using_trainer.get(e["player"]) != e["trainer_card"] and not capsule:
                problems.append(f"{e['turn']} 番の選ばずに終わったログ（カード {e['trainer_card']}）が、使っている最中のトレーナーのものではない")
        elif kind == "put_discard_on_deck_top":
            # v0.44: わるいいたずら。相手（カードの持ち主）のトラッシュのカードを、その山札の上にのせる（切らない）。選んだのはワザを使ったプレイヤー
            uid = e["card"]
            if not _same_attack(attack_window, e) or e["chooser"] != attack_window["player"] \
                    or e["player"] == e["chooser"] or not isinstance(_effect_of_event(state, e), CoinPutOpponentDiscardOnDeckTop) \
                    or owner.get(uid) != e["player"] or uid not in discard[e["player"]]:
                problems.append(f"{e['turn']} 番に山札の上にのせたカード {uid} が、ワザを使ったプレイヤーの相手のトラッシュのカードではない")
            else:
                discard[e["player"]].remove(uid)
        elif kind == "stadium_placed":
            # v0.57: 使っている最中のスタジアムカード（play_trainer のすぐあと）を、トラッシュせずに両方の場の境界線上に出す。前のスタジアムはすぐあとに持ち主のトラッシュ
            card = e["card"]
            entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
            if e.get("from_zone") == "discard":
                # v0.118: ［じくうへんかん］。持ち主のトラッシュのスタジアムカードを、トレーナーとして使わずに直接場に出す（どれを・誰のコインのあとかは v118_problems）
                if entry is None or not entry.effect.is_stadium or owner.get(card) != e["player"] or card not in discard[e["player"]] \
                        or e.get("replaces") != (None if stadium_zone is None else stadium_zone[0]):
                    problems.append(f"{e['turn']} 番にトラッシュから出したスタジアム {card} が、持ち主のトラッシュのスタジアムカード（前のスタジアム {stadium_zone}）ではない")
                elif card in discard[e["player"]]:
                    discard[e["player"]].remove(card)
            elif using_trainer.get(e["player"]) != card or entry is None or not entry.effect.is_stadium or prior is None \
                    or not _follows_presentation(log, e, card) or owner.get(card) != e["player"] \
                    or e.get("replaces") != (None if stadium_zone is None else stadium_zone[0]):
                problems.append(f"{e['turn']} 番に場に出したスタジアム {card} が、使っている最中のスタジアムカード（前のスタジアム {stadium_zone}）ではない")
            if e.get("from_zone") != "discard":
                using_trainer[e["player"]] = None
            stadium_due = stadium_zone
            stadium_zone = (card, e["player"])
            if stadium_due is not None:
                after = log[next(i for i in range(len(log) - 1, -1, -1) if log[i] is e) + 1:]
                follow = after[0] if after else None
                if follow is None or follow["kind"] != "stadium_discarded" or follow["card"] != stadium_due[0] or follow["player"] != stadium_due[1] \
                        or follow.get("reason") != "replaced" or follow.get("by_card") != card:
                    problems.append(f"{e['turn']} 番にスタジアム {card} を出したあとに、前のスタジアム {stadium_due[0]} を持ち主のトラッシュにすてたログがない")
                else:
                    discard[stadium_due[1]].append(stadium_due[0])
        elif kind == "stadium_discarded" and e.get("reason") == "attack":
            # v0.58: ワザの効果で場のスタジアムをトラッシュする（タケシのゴローンの「ばくれつ」）。そのワザ（effect）の宣言のあと、場のスタジアムを持ち主のトラッシュに
            last_attack = next((x for x in reversed(log[:next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)]) if x["kind"] == "attack"), None)
            if stadium_zone is None or stadium_zone != (e["card"], e["player"]) or last_attack is None or last_attack["turn"] != e["turn"] \
                    or e.get("by_card") != last_attack.get("pokemon"):
                problems.append(f"{e['turn']} 番にワザの効果でトラッシュしたスタジアム {e['card']} が、ログから組み立てた場のスタジアム {stadium_zone} ではない")
            else:
                discard[e["player"]].append(e["card"])
                stadium_zone = None
        elif kind == "stadium_discarded":
            if prior is None or prior["kind"] != "stadium_placed" or prior.get("replaces") != e["card"] or owner.get(e["card"]) != e["player"]:
                problems.append(f"{e['turn']} 番にトラッシュしたスタジアム {e['card']} が、新しいスタジアムに入れかわった前のスタジアムではない")
        elif kind == "trainer_blocked":
            # v0.132: ［ちえくらべ］の「おもて」で使えなかった、使っている最中の手札から出したカードを、持ち主の山札の上に置く（トラッシュしない。山札は組み立て直さない。並びは v132_problems）
            if using_trainer.get(e["player"]) != e["card"] or owner.get(e["card"]) != e["player"] or outer_trainers.get(e["player"]):
                problems.append(f"{e['turn']} 番に山札の上に置いた使えなかったトレーナー {e['card']} が、そのプレイヤーが手札から使っている最中のカードではない")
            using_trainer[e["player"]] = None
        elif kind == "chaos_answered" and e["accepted"]:
            # v0.57: 錯乱ジムのコインの「うら」で、相手プレイヤーが借りて使う（使っている最中のカードを使うプレイヤーが借りたプレイヤーになる。持ち主は変わらない）
            if using_trainer.get(e["owner"]) != e["card"] or e["player"] != 1 - e["owner"]:
                problems.append(f"{e['turn']} 番に借りて使ったトレーナー {e['card']} が、相手の使っている最中のトレーナーではない")
            using_trainer[e["owner"]] = None
            using_trainer[e["player"]] = e["card"]
        elif kind in ("stadium_used", "stadium_attack_coin", "chaos_check", "chaos_answered", "chaos_not_borrowable"):
            card = e["stadium_card"] if "stadium_card" in e else e.get("card")
            if kind in ("stadium_used", "stadium_attack_coin", "chaos_check") and (stadium_zone is None or stadium_zone[0] != card):
                problems.append(f"{e['turn']} 番の {kind} のスタジアム {card} が、ログから組み立てた場のスタジアム {stadium_zone} ではない")
            if kind in ("stadium_used", "stadium_attack_coin") and e["player"] != turn_player:
                problems.append(f"{e['turn']} 番の {kind} が、番のプレイヤーの操作ではない")
        elif kind == "discard_to_hand_suppressed":
            # v0.74: ポケモンタワーで「トラッシュからカードを取り出して手札に加える」効果が消えた。場のスタジアムがポケモンタワーのとき
            if stadium_zone is None or stadium_zone[0] != e["stadium_card"] or not tower_in_play():
                problems.append(f"{e['turn']} 番の discard_to_hand_suppressed のスタジアム {e['stadium_card']} が、ログから組み立てた場のポケモンタワー（{stadium_zone}）ではない")
        elif kind == "stadium_retrieve_energy":
            # v0.74: エネルギースタジアムの「おもて」。番のプレイヤーのトラッシュの基本エネルギーカードを手札へ（直前のこのスタジアムのコインが「おもて」）
            uid = e["card"]
            effect = None if stadium_zone is None else _trainer_effect_of(state, stadium_zone[0])
            coin = next((x for x in reversed(log[:next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)]) if x["kind"] == "coin_flip"), None)
            if not isinstance(effect, CoinRetrieveBasicEnergyStadium) or stadium_zone[0] != e["stadium_card"] or e["player"] != turn_player \
                    or uid not in discard[e["player"]] or not state.printed_def(uid).is_basic_energy or coin is None or coin["source"] != "stadium" \
                    or coin.get("card") != e["stadium_card"] or coin["result"] != "heads":
                problems.append(f"{e['turn']} 番にエネルギースタジアムで手札に加えたカード {uid} が、「おもて」のあとの番のプレイヤーのトラッシュの基本エネルギーカードではない")
            else:
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind == "trainer_bench_from_deck":
            # v0.80: ポケモンマーチ。使っている最中のそのトレーナーで、それぞれのプレイヤーが自分の山札のたねポケモンを手札を通さずにベンチへ（山札は組み立て直さない）
            uid = e["card"]
            # v0.96: 遺跡の石版。使ったプレイヤーの山札の「アンノーン」（名前のグループ）のたねポケモン 1 枚。すぐあとに同じプレイヤーの山札を切る
            ruin_wall = _trainer_effect_of(state, e["trainer_card"])
            if isinstance(ruin_wall, E.BenchNameGroupFromDeckTrainer):
                if using_trainer.get(e["player"]) != e["trainer_card"] or state.printed_def(uid).name_group != ruin_wall.group:
                    problems.append(f"{e['turn']} 番に遺跡の石版でベンチに出したカード {uid} が、使っている最中のそのトレーナーの「{ruin_wall.group}」ではない")
                shuffle_due = e
            if not isinstance(ruin_wall, (EachPlayerMayBenchBasicFromDeck, E.BenchNameGroupFromDeckTrainer)) or owner.get(uid) != e["player"] \
                    or uid in hand[e["player"]] or uid in discard[e["player"]] or ids.get(uid) in in_play or not state.printed_def(uid).is_basic_pokemon:
                problems.append(f"{e['turn']} 番にポケモンマーチでベンチに出したカード {uid} が、プレイヤー {e['player']} の山札のたねポケモンではない")
            enter(uid)
            if ids[uid] != e["to_pokemon_id"]:
                problems.append(f"{e['turn']} 番にベンチに出したポケモンの番号 {e['to_pokemon_id']} が、ログから組み立てた {ids[uid]} と違う")
        elif kind == "stadium_bench_from_deck":
            # v0.74: キョウの忍者ジムの「おもて」。番のプレイヤーの山札の「キョウのたねポケモン」を手札を通さずにベンチへ。すぐあとに同じプレイヤーの山札を切る
            uid = e["card"]
            effect = None if stadium_zone is None else _trainer_effect_of(state, stadium_zone[0])
            definition = state.printed_def(uid)
            if not isinstance(effect, CoinBenchOwnerBasicFromDeckStadium) or stadium_zone[0] != e["stadium_card"] or e["player"] != turn_player \
                    or owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or ids.get(uid) in in_play \
                    or not definition.is_basic_pokemon or not definition.name_ja.startswith(f"{effect.owner}の"):
                # 場にいないこと（ids は場をはなれたカードも残す。セキチクシティジム・くもがくれガスで山札にもどったカードも、また山札から出せる）
                problems.append(f"{e['turn']} 番にキョウの忍者ジムでベンチに出したカード {uid} が、番のプレイヤーの山札の「キョウのたねポケモン」ではない")
            enter(uid)
            if ids[uid] != e["to_pokemon_id"]:
                problems.append(f"{e['turn']} 番にベンチに出したポケモンの番号 {e['to_pokemon_id']} が、ログから組み立てた {ids[uid]} と違う")
            after = log[next(i for i in range(len(log) - 1, -1, -1) if log[i] is e) + 1:]
            if not after or after[0]["kind"] != "shuffle" or after[0]["player"] != e["player"] or after[0].get("stadium_card") != e["stadium_card"]:
                problems.append(f"{e['turn']} 番にキョウの忍者ジムでベンチに出したあとに、山札を切ったログがない")
        elif kind in ("stadium_discard_energy", "stadium_return_energy"):
            # v0.57: タマムシシティジム（エネルギーカードをトラッシュ）・ヤマブキシティジム（基本エネルギーカードを手札に）。番のプレイヤーの場のポケモンから
            pid = e["pokemon_id"]
            if stadium_zone is None or stadium_zone[0] != e["stadium_card"] or e["player"] != turn_player or pokemon_owner.get(pid) != e["player"] \
                    or e["card"] not in energy.get(pid, []):
                problems.append(f"{e['turn']} 番の {kind}（{e['card']}）が、場のスタジアム・番のプレイヤーのポケモン {pid} のエネルギーカードではない")
            else:
                energy[pid].remove(e["card"])
                (discard if kind == "stadium_discard_energy" else hand)[e["player"]].append(e["card"])
                if kind == "stadium_return_energy" and not state.printed_def(e["card"]).is_basic_energy:
                    problems.append(f"{e['turn']} 番にヤマブキシティジムで手札に加えたカード {e['card']} が、基本エネルギーカードではない")
        elif kind == "energy_drain_discard":
            # v0.68: ［だつりょくえき］の「おもて」。直前の判定（energy_drain_check）が同じ特殊能力・「おもて」で、ダメージを与えたポケモンのエネルギーカードを、その持ち主の
            # トラッシュに置く（あいだにワザの途中の決定がある）
            pid = e["attacker_pokemon_id"]
            check = next((x for x in reversed(log[:next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)]) if x["kind"] == "energy_drain_check"), None)
            if check is None or check["power"] != e["power"] or check["result"] != "heads" or check["attacker_pokemon_id"] != pid \
                    or e["card"] not in energy.get(pid, []):
                problems.append(f"{e['turn']} 番の［だつりょくえき］でトラッシュしたカード {e['card']} が、「おもて」の判定のあとの、ダメージを与えたポケモン {pid} の"
                                "エネルギーカードではない")
            else:
                energy[pid].remove(e["card"])
                discard[owner[e["card"]]].append(e["card"])
        elif kind in ("energy_heal", "energy_damage"):
            # v0.58: 特殊エネルギーを手札から出してつけたときの効果（きずぐすり配合エネルギーの回復・レインボーエネルギーの 10）。つけたログ（attach_energy・
            # power_attach_energy・attach_energy_from_hand）のすぐあとで、そのカードの登録の実装と量が合う
            pid = e["pokemon_id"]
            effect = state.effects.energy_effect(state.printed_def(e["energy"])) if e["energy"] in state.cards else None
            # v0.116: 同じカードがついたことで、ついた時に発動するワザの持続効果（しこみどく・エナジーショック）も同じ時点の反応としてはたらき、番のプレイヤーがそれを先に処理した
            # （GR-2000-P325-SAME-TIMING）なら、つけたログとこの効果のあいだに、そのポケモン・そのカードの attach_status_triggered と特殊状態のログだけがある
            back = prior
            if prior is not None and prior["kind"] in ("special_condition", "special_condition_prevented", "special_conditions_removed"):
                at = next(i for i in range(len(log) - 1, -1, -1) if log[i] is e) - 1
                passed = False
                while at >= 0 and (log[at]["kind"] in ("special_condition", "special_condition_prevented", "special_conditions_removed") and log[at].get("pokemon_id") == pid
                                   or log[at]["kind"] == "attach_status_triggered" and log[at]["pokemon_id"] == pid and log[at]["energy"] == e["energy"]):
                    passed = passed or log[at]["kind"] == "attach_status_triggered"
                    at -= 1
                if passed and at >= 0:
                    back = log[at]
            attached = back is not None and back["kind"] in ("attach_energy", "power_attach_energy", "attach_energy_from_hand") \
                and back.get("energy", back.get("card")) == e["energy"]
            if kind == "energy_heal":
                ok = isinstance(effect, HealOnAttachEnergy) and 0 < e["counters"] <= effect.counters and e["damage_before"] == damage[pid]
                damage[pid] -= e["counters"] * state.rules.damage_per_counter
            else:
                ok = isinstance(effect, RainbowEnergy) and e["amount"] == effect.amount
                damage[pid] += e["amount"]
            if not ok or not attached or damage[pid] != e["total_damage"] or damage[pid] < 0:
                problems.append(f"{e['turn']} 番の {kind}（ポケモン {pid}・カード {e['energy']}）が、手札からつけたすぐあとの登録の特殊エネルギーの効果・ログから組み立てた"
                                f"ダメージ {damage[pid]} と合わない")
        elif kind == "stadium_damage":
            # v0.57: ロケット団の爆発ジム（手札からベンチに出したたねポケモンへの 20。持ち主のコインの「うら」のすぐあと）
            pid = e["pokemon_id"]
            if stadium_zone is None or stadium_zone[0] != e.get("stadium_card", stadium_zone[0]) or prior is None or prior["kind"] != "coin_flip" \
                    or prior.get("result") != "tails" or prior.get("player") != e["player"]:
                problems.append(f"{e['turn']} 番の爆発ジムのダメージ（ポケモン {pid}）が、場のスタジアムの持ち主のコインの「うら」のすぐあとではない")
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の stadium_damage のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind in ("spikes_damage", "hot_plate_damage", "shock_blast_damage"):
            # v0.87: ［まきびし］・［ヒートプレート］・［ショックボム］の特殊能力のダメージ（ワザのダメージではない。量はログの amount）。発生源はその特殊能力を持つ場のポケモン
            pid = e["target_pokemon_id"]
            if pid not in in_play or pokemon_owner.get(e["pokemon_id"]) != e["player"] or e["pokemon_id"] not in in_play:
                problems.append(f"{e['turn']} 番の {kind}（発生源 {e['pokemon_id']}・受けるポケモン {pid}）が、場のポケモンのものではない")
            if kind == "spikes_damage" and (turn_player != e["target_player"] or e["target_player"] == e["player"] or active_of.get(e["target_player"]) != pid):
                problems.append(f"{e['turn']} 番の［まきびし］が、相手の番にその相手のバトル場に出たポケモンへのものではない")
            if kind == "shock_blast_damage" and active_of.get(e["target_player"]) != pid:
                problems.append(f"{e['turn']} 番の［ショックボム］のダメージが、対戦ポケモンへのものではない")
            if kind == "hot_plate_damage" and active_of.get(e["player"]) != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番の［ヒートプレート］の発生源 {e['pokemon_id']} が、バトル場にいない")
            if using_trainer.get(turn_player) is not None:
                # v0.114: 使っている最中のトレーナーの入れ替え・ベンチに出す効果への反応のダメージ（ポケモンいれかえのあとの［まきびし］）。HP 以上になったら、トレーナーを使い終えたあとに
                # きぜつする（timing trainer）。v0.113 までの組では、このきぜつが起こらなかった（HP 30 のベイビィポケモンから進化した HP 40 のピカチュウで起こった）
                trainer_damaged.add((pid, e["turn"]))
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の {kind} のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "magma_pool":
            # v0.87: ［やけのこり］。ベンチにもどったこのカードの「炎」エネルギーカード 1 枚を、新しい対戦ポケモンにつけ替える（同じ uid のカードを動かすだけ）
            pid, to = e["pokemon_id"], e["to_pokemon_id"]
            if e["card"] not in energy.get(pid, []) or active_of.get(e["player"]) != to or pokemon_owner.get(pid) != e["player"] or active_of.get(e["player"]) == pid:
                problems.append(f"{e['turn']} 番の［やけのこり］のつけ替え（{e['card']}: {pid} → {to}）が、ベンチのこのカードのエネルギーから新しい対戦ポケモンへのものではない")
            else:
                energy[pid].remove(e["card"])
                energy.setdefault(to, []).append(e["card"])
        elif kind in ("sinkhole_damage", "knock_out_power_damage", "trainer_damage", "chase_counters", "pursuit_damage"):
            # v0.61: ［おとしあな］・［ファイナルビーム］のダメージ（特殊能力のダメージ）とバトル場は穴だらけ!のダメージ（トレーナーのダメージ）。どれもワザのダメージ
            # ではない（弱点・抵抗力を計算しない。量はログの amount）
            pid = e["pokemon_id"] if kind == "trainer_damage" else e["target_pokemon_id"]
            if kind == "trainer_damage":
                trainer_damaged.add((pid, e["turn"]))
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の {kind} のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "bench_guard":
            # v0.65: ［ベンチガード］でタケシのサイドンがかわりに受けた 10（ワザのダメージの要素の一部。すぐ前のログ damage の bench_guard に、このサイドンと量がある）
            pid = e["pokemon_id"]
            source = last_damage
            if source is None or (pid, e["amount"]) not in tuple(source.get("bench_guard", ())) or source.get("pokemon_id") != e["from_pokemon_id"]:
                problems.append(f"{e['turn']} 番の［ベンチガード］（ポケモン {pid}）が、すぐ前の控えポケモンへのダメージのログの bench_guard と合わない")
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の bench_guard のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "stadium_heal":
            # v0.80: いやしの野原（自分の番に使ったプレイヤーの対戦ポケモンから、「おもて」ならダメージカウンターを 2 個まで）
            pid = e["pokemon_id"]
            damage[pid] -= e["counters"] * state.rules.damage_per_counter
            effect = None if stadium_zone is None else _trainer_effect_of(state, stadium_zone[0])
            if not isinstance(effect, CoinHealOwnActiveStadium) or stadium_zone[0] != e["stadium_card"] or e["player"] != turn_player \
                    or active_of.get(e["player"]) != pid or not 0 < e["counters"] <= effect.counters or damage[pid] != e["total_damage"] or damage[pid] < 0:
                problems.append(f"{e['turn']} 番のいやしの野原のとりのぞき（ポケモン {pid}）が、場のスタジアム・ログから組み立てたダメージ {damage[pid]} と合わない")
        elif kind == "evolution_heal":
            # v0.57: トキワシティジム（進化したサカキのポケモンから、のぞむならダメージカウンターを 2 つ）
            pid = e["pokemon_id"]
            damage[pid] -= e["count"] * state.rules.damage_per_counter
            if stadium_zone is None or stadium_zone[0] != e["stadium_card"] or damage[pid] != e["total_damage"] or damage[pid] < 0:
                problems.append(f"{e['turn']} 番のトキワシティジムのとりのぞき（ポケモン {pid}）が、場のスタジアム・ログから組み立てたダメージ {damage[pid]} と合わない")
        elif kind == "discard_trainer":
            egg_looked.pop(e["player"], None)  # v0.120
            here = next(i for i in range(len(log) - 1, -1, -1) if log[i] is e)
            start = next((i for i in range(here, -1, -1) if log[i]["kind"] == "play_trainer" and log[i]["card"] == e["card"]), None)
            if start is not None:
                # v0.57: 錯乱ジム（コイン・相手への問いと答え）・リムーブ禁止ジムの追加の条件（スタジアムのトラッシュ）は、カードの効果の前のスタジアムの処理なので、
                # 1 回ぶんのトレーナーの並びの確かめからは除く。相手が借りて使ったら、使ったプレイヤーは借りたプレイヤー。使わなかった（借りなかった・借りられなかった）
                # カードは、効果の並びを確かめない（持ち主のトラッシュにすてただけ）
                start, sequence = _without_stadium_steps(log[start:here + 1])
                if sequence is not None:
                    problems.extend(search_retrieval_problems(state, sequence))
                    problems.extend(hand_deck_problems(state, sequence))
                    problems.extend(instant_trainer_problems(state, sequence))
                start = None
            if start is not None:
                problems.extend(search_retrieval_problems(state, log[start:here + 1]))  # v0.53
                problems.extend(hand_deck_problems(state, log[start:here + 1]))  # v0.54
                problems.extend(instant_trainer_problems(state, log[start:here + 1]))  # v0.55
            discard[e["player"]].append(e["card"])
            trainer_discarded[e["player"]] = ()
            using_trainer[e["player"]] = None
            for p_index in (0, 1):
                if using_trainer.get(p_index) == e["card"]:
                    using_trainer[p_index] = None  # v0.57: 錯乱ジムで借りて使ったカードも、持ち主のトラッシュにすてる
            for p_index, stack in outer_trainers.items():
                # v0.58: 内側のカードを使い終えたら、外側のカード（サイキックコントロール）を使い終える。外側のカードのすてるログは内側のすぐあと
                if stack and stack[-1] == e["card"]:
                    stack.pop()
                elif stack and using_trainer.get(p_index) is None and owner.get(e["card"]) != p_index:
                    using_trainer[p_index] = stack[-1]
        elif kind == "secret_plan_placed":
            # v0.67: マチスの秘策。使っている最中のマチスの秘策（play_trainer のあと）の効果で、手札のカードをうらにしてベンチに出す（新しい場のポケモン）
            card = e["card"]
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            if using_trainer.get(e["player"]) != e["trainer_card"] or not isinstance(trainer_effect, PlaceFaceDownOnBench) or owner.get(card) != e["player"]:
                problems.append(f"{e['turn']} 番にうらにして出したカード {card} が、使っている最中のマチスの秘策の効果ではない")
            from_hand(e, e["player"], card)
            enter(card)
            face_down_pids.add(ids[card])
            if ids[card] != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番にうらにして出したカード {card} の場のポケモンの番号 {e['pokemon_id']} が、ログの順番の番号 {ids[card]} と違う")
        elif kind == "secret_plan_revealed":
            # v0.67: うらのカードをおもてにした。おもてにするのはうらのカードだけ（同じ場のポケモン。番号・ついているカードは変えない）
            pid = e["pokemon_id"]
            if pid not in face_down_pids or pid not in in_play or top.get(pid) != e["card"] or state.cards[e["card"]].card_id != e["card_id"] \
                    or e["cause"] not in SECRET_PLAN_CAUSES:
                problems.append(f"{e['turn']} 番におもてにした場のポケモン {pid}（カード {e['card']}・理由 {e['cause']}）が、ログから組み立てたうらのカードではない")
            face_down_pids.discard(pid)
            if damage.get(pid, 0):
                problems.append(f"{e['turn']} 番におもてにしたうらのカード {pid} に、おもてにする前にダメージ {damage[pid]} がのっている")
        elif kind == "secret_plan_discarded":
            # v0.67: おもてにしたカードがたねポケモンでなかった。そのカードとついているすべてのカードをトラッシュ（きぜつではない。直前のログは同じポケモンの secret_plan_revealed）
            pid = e["pokemon_id"]
            if prior is None or prior["kind"] != "secret_plan_revealed" or prior["pokemon_id"] != pid or state.printed_def(prior["card"]).is_basic_pokemon \
                    or pokemon_owner.get(pid) != e["player"]:
                problems.append(f"{e['turn']} 番にトラッシュしたうらのカード {pid} が、すぐ前におもてにした、たねポケモンでないカードではない")
            if sorted(e["energy"]) != sorted(energy.get(pid, [])) or tuple(e["cards"]) != (top.get(pid), *e["energy"], *e["trainers"]):
                problems.append(f"{e['turn']} 番にトラッシュしたうらのカード {pid} のカード {e['cards']} が、ログの組み立てと違う")
            in_play.discard(pid)
            exclusive.pop(pid, None)
            poisoned.pop(pid, None)
            energy[pid] = []
            damage[pid] = 0
            discard[e["player"]].extend((top.get(pid), *e["energy"]))
            for uid in e["trainers"]:
                discard[owner[uid]].append(uid)
            if active_of.get(e["player"]) == pid:
                active_of[e["player"]] = None
        elif kind == "bench_as_basic":
            # v0.120: ［なかまのふっかつ］・［かせきのふっかつ］・たまごの化石。持ち主の山札・手札の進化カードを、進化元を重ねずにベンチに出す（場ではたねポケモンとしてあつかう）。
            # 出せるカードは、印刷の文面の名前（「カブト」）・「なにかの化石」から進化する進化カード（エンジンの登録の名前を読まず、説明の文から決める）
            uid, zone = e["card"], e["zone"]
            definition = state.printed_def(uid)
            power = e.get("power")
            if power is not None:
                printed = state.definitions[power.partition("@power")[0]].powers[int(power.partition("@power")[2])].text_ja
                fits = definition.is_evolution_pokemon and zone == "deck" and (
                    ("「なにかの化石」を進化させる「進化カード」" in printed and definition.evolves_from == "なにかの化石")
                    or ("「カブト」を1枚選び出し" in printed and definition.name_ja == "カブト"))
                fits = fits and pokemon_owner.get(e["pokemon_id"]) == e["player"] and e["player"] == turn_player
            else:
                trainer = e.get("trainer_card")
                fits = (trainer is not None and using_trainer.get(e["player"]) == trainer and definition.is_evolution_pokemon and definition.evolves_from == "なにかの化石"
                        and "「なにかの化石」を進化させる「進化カード」" in (state.card_def(trainer).trainer_text_ja or ""))
            if zone == "hand":
                from_hand(e, e["player"], uid)
            elif uid in hand[e["player"]] or uid in discard[e["player"]]:
                fits = False
            if not fits or owner.get(uid) != e["player"] or in_play_now(uid):
                problems.append(f"{e['turn']} 番にたねポケモンとしてあつかって出したカード {uid}（{zone}）が、その効果で出せるカードではない")
            enter(uid)
            if ids[uid] != e["to_pokemon_id"]:
                problems.append(f"{e['turn']} 番にたねポケモンとしてあつかって出したカード {uid} の場のポケモンの番号 {e['to_pokemon_id']} が、ログの順番の番号 {ids[uid]} と違う")
            if power is not None or egg_looked.get(e["player"]):
                shuffle_due = e  # 特殊能力は「その後、その山札をよく切る」、たまごの化石は「山札を見た場合は」
        elif kind == "revive_none":
            if e.get("reason") == "no_card" and (e.get("power") is not None or egg_looked.get(e["player"])):
                shuffle_due = e  # 山札を見たが、出せるカードがなかった（山札を切る）
        elif kind == "look_at_deck" and e.get("trainer_card") is not None:
            egg_looked[e["player"]] = True  # v0.120: たまごの化石で山札を見た
        elif kind == "play_trainer_as_pokemon":
            # v0.47: なにかの化石・ピッピ人形。使っている最中のこのカード（play_trainer のすぐあと）を、トラッシュせずにベンチにポケモンとして出す
            card = e["card"]
            entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
            if using_trainer.get(e["player"]) != card or entry is None or not isinstance(entry.effect, PlayAsPokemon) or prior is None \
                    or not _follows_presentation(log, e, card) or owner.get(card) != e["player"]:
                problems.append(f"{e['turn']} 番にポケモンとして場に出したカード {card} が、使っている最中のポケモンとして場に出せるトレーナーカードではない")
            using_trainer[e["player"]] = None
            enter(card)
            if ids[card] != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番にポケモンとして場に出したカード {card} の場のポケモンの番号 {e['pokemon_id']} が、ログの順番の番号 {ids[card]} と違う")
        elif kind == "discard_from_play":
            # v0.47: なにかの化石・ピッピ人形（進化カードがのっていない）を、自分の番に、ついているカードといっしょにトラッシュする（きぜつではない）
            pid = e["pokemon_id"]
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid or e["player"] != turn_player \
                    or state.in_play_def(e["pokemon"]).play_role is None or v120_below(e["pokemon"]):  # v0.122: 進化しているかは今の重なり（［かせきか］で進化カードをすべてはがした化石は進化していない）
                problems.append(f"{e['turn']} 番にトラッシュした場のポケモン {pid} が、自分の番の、すてられる場での役割のカード（進化していない）ではない")
            if sorted(e["energy"]) != sorted(energy.get(pid, [])) or e["damage"] != damage[pid] \
                    or tuple(e["cards"]) != (e["pokemon"], *e["energy"], *e["trainers"]):
                problems.append(f"{e['turn']} 番にトラッシュした場のポケモン {pid} のカード {e['cards']}・ダメージ {e['damage']} が、ログの組み立てと違う")
            in_play.discard(pid)
            exclusive.pop(pid, None)
            poisoned.pop(pid, None)
            energy[pid] = []
            damage[pid] = 0
            discard[e["player"]].extend((e["pokemon"], *e["energy"]))
            for uid in e["trainers"]:
                discard[owner[uid]].append(uid)
            if active_of.get(e["player"]) == pid:
                active_of[e["player"]] = None
        elif kind == "trainer_lock_added" and e.get("origin") == "trainer":
            # v0.56: ロケット団の実験の「うら」。使っている最中のそのトレーナーのコインの「うら」のすぐあとに、使ったプレイヤー自身に、与えた番 + 2 の番の終わりまでの禁止
            user = trainer_user(e["trainer_card"])
            trainer_effect = _trainer_effect_of(state, e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not getattr(trainer_effect, "tails_self_lock", False) or e["player"] != user \
                    or e["source_player"] != user or e["expires_turn"] != e["turn"] + 2 or prior is None or prior["kind"] != "coin_flip" \
                    or prior.get("card") != e["trainer_card"] or prior.get("result") != "tails" or (e["player"], e["expires_turn"], "trainer") in trainer_locks_log:
                problems.append(f"{e['turn']} 番のトレーナーの効果の禁止（プレイヤー {e['player']}・{e['expires_turn']} 番まで）が、ロケット団の実験の「うら」の処理ではない")
            trainer_locks_log[(e["player"], e["expires_turn"], "trainer")] = e
        elif kind == "trainer_lock_added" and e.get("origin") == HAND_TRAINER_LOCK:
            # v0.80: ウツギはかせ・タイムカプセル・ポケモンギア。使っている最中のそのトレーナーで、使ったプレイヤー自身に、次の相手の番の終わりまで手札から出して使うことの禁止
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), HAND_LOCK_TRAINERS) \
                    or e["player"] != user or e["source_player"] != user or e["expires_turn"] != e["turn"] + (1 if user == turn_player else 2) \
                    or (e["player"], e["expires_turn"], HAND_TRAINER_LOCK) in trainer_locks_log:
                problems.append(f"{e['turn']} 番の手札から出して使うことの禁止（プレイヤー {e['player']}・{e['expires_turn']} 番まで）が、そのトレーナーの処理ではない")
            trainer_locks_log[(e["player"], e["expires_turn"], HAND_TRAINER_LOCK)] = e
        elif kind == "trainer_lock_added" and e.get("origin") == ATTACK_HAND_TRAINER_LOCK:
            # v0.86: わるいモココの「こうしゅうは」。ワザを使ったプレイヤーの相手に、次の相手の番の終わりまで手札から出して使うことだけの禁止（同じ番に 2 つは与えない）
            if not _same_attack(attack_window, e) or e["source_player"] != attack_window["player"] or e["player"] != 1 - e["source_player"] \
                    or not isinstance(_effect_of_event(state, e), DamageThenLockOpponentHandTrainersOnHeads) \
                    or e["expires_turn"] != e["turn"] + 1 or (e["player"], e["expires_turn"], ATTACK_HAND_TRAINER_LOCK) in trainer_locks_log:
                problems.append(f"{e['turn']} 番の手札から出して使うことの禁止（プレイヤー {e['player']}・{e['expires_turn']} 番まで）が、こうしゅうはの処理のものではない")
            trainer_locks_log[(e["player"], e["expires_turn"], ATTACK_HAND_TRAINER_LOCK)] = e
        elif kind == "trainer_lock_added":
            # v0.47: ずつう・こうしゅうは。ワザを使ったプレイヤーの相手に、次の相手の番の終わりまでの使用の禁止を与える（同じ番に 2 つは与えない）
            if not _same_attack(attack_window, e) or e["source_player"] != attack_window["player"] or e["player"] != 1 - e["source_player"] \
                    or not isinstance(_effect_of_event(state, e), (LockOpponentTrainersNextTurn, DamageThenLockOpponentTrainersOnHeads)) \
                    or e["expires_turn"] != e["turn"] + 1 or (e["player"], e["expires_turn"], "attack") in trainer_locks_log:
                problems.append(f"{e['turn']} 番のトレーナーの使用の禁止（プレイヤー {e['player']}・{e['expires_turn']} 番まで）が、そのワザの処理のものではない")
            trainer_locks_log[(e["player"], e["expires_turn"], "attack")] = e
        elif kind == "trainer_lock_removed":
            info = trainer_locks_log.pop((e["player"], e["expires_turn"], e.get("origin", "attack")), None)
            if info is None or e["reason"] != "expired" or e["turn"] != e["expires_turn"] or e["created_turn"] != info["turn"] \
                    or e["source_player"] != info["source_player"] or e["effect"] != info["effect"]:
                problems.append(f"{e['turn']} 番に消したトレーナーの使用の禁止（プレイヤー {e['player']}・{e['expires_turn']} 番まで）が、与えた禁止の期限と合わない")
        elif kind == "look_at_card":
            # v0.47: ［スパイ］（使ったプレイヤーの番。どちらかの山札の一番上・どちらかのサイド・相手の手札）・おどろかす（相手の手札）。カードは動かない
            zone, holder, card = e["zone"], e["owner"], e["card"]
            if "trainer_card" in e:
                # v0.56: カスミのわがまま（使っている最中のそのトレーナーで、自分のサイドの位置を見る）
                valid = using_trainer.get(e["player"]) == e["trainer_card"] and isinstance(_trainer_effect_of(state, e["trainer_card"]), LookPrizeAskSwapElseDraw) \
                    and zone == "prize" and holder == e["player"]
            elif "power" in e and isinstance(_power_effect(state, e["power"]), E.LookOwnPrizeCard):
                # v0.96: ［SEARCH］（自分のサイドの位置。サイドは動かない）
                valid = e["player"] == turn_player and holder == e["player"] and zone == "prize"
            elif "power" in e and isinstance(_power_effect(state, e["power"]), CoinPeekOpponentDeckTopMayShuffle):
                # v0.95: ［わるぢえ］（相手の山札の一番上）
                valid = e["player"] == turn_player and holder == 1 - e["player"] and zone == "deck" and e["position"] == 0
            elif "power" in e:
                valid = isinstance(_power_effect(state, e["power"]), PeekCard) and e["player"] == turn_player and (zone != "hand" or holder != e["player"]) \
                    and (zone != "deck" or e["position"] == 0)
            elif isinstance(_effect_of_event(state, e), OpponentDeckTopDiscardIfTrainer):
                # v0.95: もやす（相手の山札の一番上）
                valid = _same_attack(attack_window, e) and e["player"] == attack_window["player"] and holder == 1 - e["player"] and zone == "deck" and e["position"] == 0
            else:
                valid = _same_attack(attack_window, e) and e["player"] == attack_window["player"] and holder == 1 - e["player"] and zone == "hand" \
                    and isinstance(_effect_of_event(state, e), LookOpponentHandCardToDeck)
            where = hand[holder] if zone == "hand" else None
            if not valid or owner.get(card) != holder or (where is not None and card not in where) \
                    or (where is None and (card in hand[holder] or card in discard[holder])):
                problems.append(f"{e['turn']} 番に見たカード {card}（プレイヤー {holder} の {zone}）が、その特殊能力・ワザで見られるカードではない")
        elif kind in ("look_at_deck_top", "look_at_deck_top_none") and "power" in e:
            # v0.96: ［OBSERVE］。使ったプレイヤーが相手の山札の上からちょうど count 枚を見る（並び・乱数は変えない。山札が足りなければ使う前に止まるので、見ない場合はない）
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, E.LookOpponentDeckTopKeepOrder) or kind != "look_at_deck_top" or e["player"] != turn_player or e["owner"] != 1 - e["player"] \
                    or e["count"] != effect.count or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                    or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                problems.append(f"{e['turn']} 番の {kind} が、相手の山札の上からちょうど {getattr(effect, 'count', None)} 枚を見る［OBSERVE］の処理ではない")
        elif kind in ("look_at_deck_top", "look_at_deck_top_none"):
            # v0.47: みらいよち。ワザを使ったプレイヤーが、自分または相手の山札の上から見る（相手には見せない）
            effect = _effect_of_event(state, e)
            if isinstance(effect, (LookTopTakeOneThenShuffle, EachPlayerLookTopTakeBasicEnergy)) and kind == "look_at_deck_top":
                # v0.83: フラッシュサーチ（ワザを使ったプレイヤーが自分の山札の上を見て 1 枚を手札に加える）・みずかき（おたがいのプレイヤーが、それぞれ自分の山札の
                # 上を見る）。見るのは山札の上から ``look`` 枚（山札が足りなければ LT1 で止まるので、いつもちょうど ``look`` 枚）
                each = isinstance(effect, EachPlayerLookTopTakeBasicEnergy)
                if not _same_attack(attack_window, e) or e["owner"] != e["player"] or (not each and e["player"] != attack_window["player"]) \
                        or e["count"] != effect.look or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番の {kind} が、山札の上から {getattr(effect, 'look', None)} 枚を見るワザの処理ではない")
            elif isinstance(effect, OpponentDeckTopDiscardIfTrainer) and kind == "look_at_deck_top_none":
                # v0.95: もやす（相手の山札が 0 枚で、見るカードがない）
                if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or e["owner"] != 1 - e["player"]:
                    problems.append(f"{e['turn']} 番の {kind} が、もやすの処理ではない")
            elif isinstance(effect, ArrangeDeckTopExactlyEffect):
                # v0.95: ネイティオのみらいよち（ちょうど count 枚。山札が足りなければ LT1 で止まるので、見ない場合はない）
                if not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or kind != "look_at_deck_top" or e["count"] != effect.count \
                        or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番の {kind} が、山札の上からちょうど {effect.count} 枚を見るみらいよちの処理ではない")
                arrange_due = e
            elif not _same_attack(attack_window, e) or e["player"] != attack_window["player"] or not isinstance(effect, ArrangeDeckTopEffect) \
                    or e["owner"] not in (0, 1):
                problems.append(f"{e['turn']} 番の {kind} が、山札の上を見て並べかえるワザの処理ではない")
            elif kind == "look_at_deck_top":
                if not 1 <= e["count"] <= effect.max_cards or len(e["cards"]) != e["count"] or len(set(e["cards"])) != e["count"] \
                        or any(owner.get(uid) != e["owner"] or uid in hand[e["owner"]] or uid in discard[e["owner"]] for uid in e["cards"]):
                    problems.append(f"{e['turn']} 番のみらいよちで見たカード {e['cards']}（{e['count']} 枚）が、プレイヤー {e['owner']} の山札の上の {effect.max_cards} 枚までではない")
                arrange_due = e
        elif kind == "arrange_deck_top":
            if arrange_due is None or prior is not arrange_due or (e["player"], e["owner"], e.get("effect"), e.get("trainer_card"), e["count"]) \
                    != (arrange_due["player"], arrange_due["owner"], arrange_due.get("effect"), arrange_due.get("trainer_card"), arrange_due["count"]) \
                    or sorted(e["cards"]) != sorted(arrange_due["cards"]):
                problems.append(f"{e['turn']} 番のみらいよちでもどした並び {e['cards']} が、すぐ前に見たカードの並べかえではない")
            arrange_due = None
        elif kind == "swap_prize_with_deck_top":
            # v0.47: ［わるふざけ］。自分のサイドの位置と山札の一番上を入れかえる（どちらも見ない）
            if not isinstance(_power_effect(state, e["power"]), SwapPrizeWithDeckTop) or e["player"] != turn_player \
                    or not 0 <= e["prize_position"] < _audit_prize_count(state) - prizes_taken[e["player"]]:
                problems.append(f"{e['turn']} 番のサイドと山札の一番上の入れかえ（位置 {e['prize_position']}）が、その特殊能力の処理ではない")
            if "face_up_card" in e:
                if e["face_up_card"] not in face_up_log:
                    problems.append(f"{e['turn']} 番に山札の一番上と入れかえたおもてのサイド {e['face_up_card']} が、ログから組み立てたおもてのサイドにない")  # v0.63
                face_up_log.discard(e["face_up_card"])
        elif kind == "discard_attached_trainer":
            discard[owner[e["card"]]].append(e["card"])
            if e["card"] in tools_on.get(e.get("pokemon_id"), ()):
                tools_on[e["pokemon_id"]].remove(e["card"])  # v0.81: 使い終えた・「にげる」でトラッシュしたどうぐ
        elif kind == "return_attached_trainer":
            # v0.66: お上品攻撃。有効期限の番の終わりに、つけたプレイヤー（持ち主）の手札にもどす（ついているトレーナーの行き先が手札の実装だけ）
            if getattr(_trainer_effect_of(state, e["card"]), "expiry_destination", None) != EXPIRE_TO_HAND or owner[e["card"]] != e["player"] \
                    or e.get("reason") != "end_of_turn":
                problems.append(f"{e['turn']} 番に手札にもどしたついているトレーナー {e['card']} が、行き先が手札のトレーナーの有効期限の処理ではない")
            hand[e["player"]].append(e["card"])
        elif kind == "disguise":
            # v0.49: 「ばける」。宣言（pokemon_power）と手札の進化カードを選ぶ決定のあと、使ったポケモンの上に手札の進化カードをのせる（進化ではない。番号・いちばん上の
            # カードは変わらない）
            pid = e["pokemon_id"]
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, Shapeshift) or pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["player"] != turn_player \
                    or ids.get(e["pokemon"]) != pid or pid in disguised or not state.printed_def(e["card"]).is_evolution_pokemon \
                    or e["power"].partition("@")[0] != state.cards[top[pid]].card_id:
                problems.append(f"{e['turn']} 番の disguise（ポケモン {pid}・カード {e['card']}）が、番のプレイヤーの「ばける」の処理ではない")
            from_hand(e, e["player"], e["card"])
            disguised[pid] = e["card"]
        elif kind == "disguise_removed":
            # v0.49: 「ばける」でのせたカードをトラッシュして元にもどした（自分の番の操作・ねむり・マヒ・こんらんになった）
            pid = e["pokemon_id"]
            if disguised.get(pid) != e["card"] or e["reason"] not in ("revert", "special_condition") \
                    or (e["reason"] == "revert" and e["player"] != turn_player):
                problems.append(f"{e['turn']} 番の disguise_removed（ポケモン {pid}・カード {e['card']}）が、ログから組み立てたのせたカード {disguised.get(pid)} と合わない")
            disguised.pop(pid, None)
            discard[e["player"]].append(e["card"])
        elif kind == "recall":
            # v0.49: 「思い出させる」。使っている最中のそのトレーナーの効果で、番のプレイヤーの対戦ポケモン（進化していて、進化前のカードにワザがある）の記録
            if using_trainer.get(e["player"]) != e["card"] or e["player"] != turn_player or active_of.get(e["player"]) != e["pokemon_id"] \
                    or ids.get(e["pokemon"]) != e["pokemon_id"]:
                problems.append(f"{e['turn']} 番の recall（ポケモン {e['pokemon_id']}）が、使っている最中の「思い出させる」・番のプレイヤーの対戦ポケモンのものではない")
        elif kind == "type_shift":
            # v0.48: ［へんしょく］。宣言のすぐあと（色を選ぶ決定のあと）に、使ったポケモンの色を変えた記録。前の記録があれば previous_color・previous_turn
            pid = e["pokemon_id"]
            keys = [] if pid not in top else [f"{definition.id}@power{index}" for definition, index, power in power_defs(pid)
                                               if isinstance(state.effects.power_effect(definition.id, power), ShiftColor)]  # v0.49: 今持つ特殊能力
            if e["power"] not in keys or pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["player"] != turn_player:
                problems.append(f"{e['turn']} 番の type_shift（ポケモン {pid}）が、番のプレイヤーの場のポケモンの［へんしょく］の処理ではない")
            old = shifts.get(pid)
            if (None if old is None else (old["color"].value, old["turn"])) != ((e["previous_color"], e["previous_turn"]) if "previous_color" in e else None):
                problems.append(f"{e['turn']} 番の type_shift（ポケモン {pid}）の前の記録 {e.get('previous_color')} が、ログから組み立てた {old} と違う")
            if EnergyType(e["color"]) not in COLORS:
                problems.append(f"{e['turn']} 番の type_shift の色 {e['color']} が色ではない")
            shifts[pid] = {"color": EnergyType(e["color"]), "turn": e["turn"], "source_card": top.get(pid), "returned": False}
        elif kind == "energy_burn":
            # v0.31: 特殊能力（エナジーバーン）。ついているエネルギーのタイプだけが変わる（カードは動かない）。直前に同じポケモンの宣言
            if declared != (e["turn"], e["player"], e["pokemon_id"]):
                problems.append(f"{e['turn']} 番の energy_burn の直前に、同じポケモンの特殊能力の宣言（pokemon_power）がない")
            declared = None
            card_id, _, index = e["power"].partition("@power")
            entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
            if entry is None or not isinstance(entry.effect, ConvertAttachedEnergy) or e["pokemon_id"] not in top \
                    or state.cards[top[e["pokemon_id"]]].card_id != card_id:
                problems.append(f"{e['turn']} 番の energy_burn の特殊能力 {e['power']} が、使ったポケモンのエネルギーのタイプを変える特殊能力ではない")
            if sorted(e["energies"]) != sorted(energy.get(e["pokemon_id"], [])):
                problems.append(f"{e['turn']} 番の energy_burn のエネルギー {e['energies']} が、ログから組み立てた {energy.get(e['pokemon_id'])} と違う")
        elif kind == "power_heal":
            # v0.31: 特殊能力のダメージカウンターをとりのぞく処理。宣言する（しぜんになおる。直前に同じポケモンの宣言）か、炎エネルギーカードを
            # つけたとき（ほのおでかいふく。trigger はつけたカードで、このポケモンについている炎の基本エネルギーカード）
            pid = e["pokemon_id"]
            card_id, _, index = e["power"].partition("@power")
            entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
            if "trigger" in e:
                if entry is None or not isinstance(entry.effect, HealOnEnergyAttach) or e["trigger"] not in energy.get(pid, []) \
                        or state.printed_def(e["trigger"]).provides is not entry.effect.energy_type:
                    problems.append(f"{e['turn']} 番の power_heal（ポケモン {pid}）が、ついた {e['trigger']} でとりのぞく特殊能力の処理ではない")
                if pid in exclusive:
                    problems.append(f"{e['turn']} 番に、{exclusive[pid]} のポケモン {pid} の「ほのおでかいふく」がはたらいた")
            elif entry is not None and isinstance(entry.effect, HealOwnPokemonOnHeads):
                # v0.42: ヒーリング。直前に使ったプレイヤーの「おもて」のコイン（その特殊能力）があり、とりのぞくのは自分の場のポケモン（使ったポケモン
                # user_pokemon_id は場にいる）から、登録の数まで
                coin = prior or {}
                user = e.get("user_pokemon_id")
                if (coin.get("kind"), coin.get("source"), coin.get("effect"), coin.get("result"), coin.get("player")) != (
                        "coin_flip", "power", e["power"], "heads", e["player"]) or user not in in_play or pokemon_owner.get(user) != e["player"] \
                        or pokemon_owner.get(pid) != e["player"] or state.cards[top[user]].card_id != card_id \
                        or e["counters"] != min(entry.effect.counters, damage[pid] // state.rules.damage_per_counter):
                    problems.append(f"{e['turn']} 番の power_heal（ポケモン {pid}）が、「おもて」のあとの自分の場のポケモンのヒーリングの処理と合わない")
            else:
                if declared != (e["turn"], e["player"], pid):
                    problems.append(f"{e['turn']} 番の power_heal の直前に、同じポケモンの特殊能力の宣言（pokemon_power）がない")
                declared = None
                if entry is None or not isinstance(entry.effect, RemoveOwnCounterOncePerTurn):
                    problems.append(f"{e['turn']} 番の power_heal の特殊能力 {e['power']} が、宣言してとりのぞく特殊能力ではない")
            if e["amount"] <= 0 or e["amount"] != e["counters"] * state.rules.damage_per_counter or e["damage_before"] != damage[pid]:
                problems.append(f"{e['turn']} 番の power_heal の量 {e['amount']}・前のダメージ {e['damage_before']} が合わない（ログ {damage[pid]}）")
            damage[pid] -= e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の power_heal のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "tag_team_heal":
            # v0.84: ［たすけだす］。手札から進化させたベンチのこのカードの宣言のすぐあとに、自分の対戦ポケモンのカウンターを登録の数まで（のっている数まで。0 個もある）
            pid = e["pokemon_id"]
            effect = _power_effect(state, e["power"])
            if not isinstance(effect, HealActiveThenSwitchOnBenchEntry) or active_of.get(e["player"]) != pid or pokemon_owner.get(pid) != e["player"] \
                    or e["damage_before"] != damage[pid] or e["counters"] != min(effect.counters, damage[pid] // state.rules.damage_per_counter) \
                    or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                problems.append(f"{e['turn']} 番の tag_team_heal（ポケモン {pid}）が、自分の対戦ポケモンから登録の数までとりのぞく処理と合わない（ログ {damage.get(pid)}）")
            damage[pid] -= e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の tag_team_heal のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "bench_from_deck" and "power" in e:
            # v0.43: てしたをよぶ（場に出たときの特殊能力）。自分の山札のたねポケモンを、手札を通さずにベンチに出す（最大 2 枚。続けて出し、そのあとに山札を切る）
            effect = _power_effect(state, e["power"])
            uid = e["card"]
            definition = state.printed_def(uid)
            # v0.87: ［マグネット］・［ぶんれつ］（山札の名前の合うたねポケモン 1 枚。そのあとに山札を切る）
            named = isinstance(effect, (E.CoinBenchNamedFromDeck, E.BenchNamedFromDeckOnAttackDamage))
            # v0.97: ［INCREASE］（山札の、印刷の定義の名前のグループが説明の「アンノーン」のたねポケモン 1 枚。そのあとに山札を切る）
            grouped = isinstance(effect, E.BenchNameGroupFromDeckOnEntry) and definition.name_group == effect.group
            if not (isinstance(effect, BenchBasicsFromDeckOnEntry) or (named and definition.name_ja == effect.name) or grouped) \
                    or pokemon_owner.get(e["pokemon_id"]) != e["player"] or owner.get(uid) != e["player"] \
                    or uid in hand[e["player"]] or uid in discard[e["player"]] or in_play_now(uid) or not definition.is_basic_pokemon:
                problems.append(f"{e['turn']} 番に特殊能力 {e['power']} でベンチに出したカード {uid} が、プレイヤー {e['player']} の山札のたねポケモンではない")
            benched = (shuffle_due["count"] + 1) if shuffle_due is not None and shuffle_due.get("power") == e["power"] and "count" in shuffle_due else 1
            if isinstance(effect, BenchBasicsFromDeckOnEntry) and benched > effect.max_cards:
                problems.append(f"{e['turn']} 番のてしたをよぶで、1 回に {benched} 枚ベンチに出した")
            if isinstance(effect, E.BenchNameGroupFromDeckOnEntry) and benched > 1:
                problems.append(f"{e['turn']} 番の特殊能力 {e['power']} で、1 回に {benched} 枚ベンチに出した")  # v0.97: ［INCREASE］はちょうど 1 枚
            enter(uid)
            if ids[uid] != e["to_pokemon_id"]:
                problems.append(f"{e['turn']} 番にベンチに出したポケモンの番号 {e['to_pokemon_id']} が、ログから組み立てた {ids[uid]} と違う")
            shuffle_due = {**e, "count": benched}
        elif kind in ("bench_from_deck", "bench_from_deck_none"):
            # v0.32: ワザ（なかまをよぶ・ふえる）で、ワザを使ったプレイヤーの山札の、説明の名前のたねポケモンを、手札を通さずにベンチに出す（山札は組み立て
            # 直さないので、持ち主・手札・トラッシュ・場にないことで確かめる）。どちらのあとにも同じプレイヤーの山札を切る（shuffle）
            # v0.34: たすけをよぶは名前でなくタイプで選ぶ（登録の ``pokemon_type``）
            # v0.45: タケシのイシツブテのたすけをよぶは「(owner)のポケモン」（名前が「(owner)の」で始まるたねポケモン。登録の ``owner``）
            entry = state.effects.attack_entry(*_attack_key(e["effect"]))
            names = getattr(entry.effect, "names", None) if entry is not None else None
            pokemon_type = getattr(entry.effect, "pokemon_type", None) if entry is not None else None
            owner_name = entry.effect.owner if entry is not None and isinstance(entry.effect, PutOwnerBasicFromDeckOntoBenchOnHeads) else None
            babies = entry is not None and isinstance(entry.effect, E.PutBabyFromDeckOntoBenchOrFail)  # v0.114: いっしょにあそぼ（山札のベイビィポケモン）
            if attack_window is None or e["player"] != attack_window["player"] or e["pokemon_id"] != attack_window["pokemon_id"] \
                    or ([names, pokemon_type, owner_name].count(None) != 2 and not babies):
                problems.append(f"{e['turn']} 番の {kind} が、山札からベンチに出すワザ（登録の名前・タイプ）の処理の中にない")
            if kind == "bench_from_deck":
                uid = e["card"]
                definition = state.printed_def(uid)
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or in_play_now(uid) \
                        or not (definition.is_baby_pokemon if babies else definition.is_basic_pokemon) or (names is not None and definition.name_ja not in names) \
                        or (pokemon_type is not None and definition.pokemon_type is not pokemon_type) \
                        or (owner_name is not None and not definition.name_ja.startswith(f"{owner_name}の")):
                    problems.append(f"{e['turn']} 番にベンチに出したカード {uid} が、プレイヤー {e['player']} の山札の、名前 {names}・タイプ {pokemon_type} の"
                                    "たねポケモンではない")
                enter(uid)
                if ids[uid] != e["to_pokemon_id"]:
                    problems.append(f"{e['turn']} 番にベンチに出したポケモンの番号 {e['to_pokemon_id']} が、ログから組み立てた {ids[uid]} と違う")
            shuffle_due = e
        elif kind == "attack_heal":
            # v0.31: ワザ（ぼーっとする）で、ワザを使ったポケモンのダメージカウンターをとりのぞく。v0.41: 自分の場のポケモン全員（かいふくりんぷん・
            # ダメージシフト）・お互いの場のポケモン全員（みんなでかいふく）からとりのぞくワザもある（とりのぞいてよいポケモンは登録の実装で決める）。
            # とりのぞくのはのっている数まで・1 つ以上（GR-2000-P320-RECOVERY）
            pid = e["pokemon_id"]
            effect = _effect_of_event(state, e) if attack_window is not None else None
            if isinstance(effect, HealAllPokemonBothSides):
                allowed = pid in in_play
            elif isinstance(effect, HealChosenOpponentThenDraw):
                # v0.42: よいおこない。相手の場のポケモン 1 匹から、選んだ数（1 つ以上）。すぐあとに、ワザを使ったプレイヤーがとりのぞいた数まで引く
                allowed = pid in in_play and pokemon_owner.get(pid) != attack_window["player"] and e.get("attacker") == attack_window["player"]
                draw_due = (attack_window["player"], e["counters"], e["turn"], "よいおこないの attack_heal")
            elif isinstance(effect, (CoinsHealOwnPokemon, MoveOwnCountersToOpponent, HealOwnPokemonWithoutDamage)):
                allowed = pid in in_play and pokemon_owner.get(pid) == attack_window["player"]
            elif isinstance(effect, (HealChosenBenchByEnergy, CoinWashChosenBench)):
                # v0.83: いやしのみず・あらいながす。自分の控えポケモン 1 匹
                allowed = pid in in_play and pokemon_owner.get(pid) == attack_window["player"] and pid != attack_window["pokemon_id"]
            elif isinstance(effect, CoinChosenSideHealAttack):
                # v0.85: あまいかおり。コインで決めたどちらかの場のポケモン 1 匹（自分の場ならワザを使ったポケモンも）
                allowed = pid in in_play and e.get("attacker") == attack_window["player"]
            elif isinstance(effect, CoinChooseEitherPokemonHeal):
                # v0.89: きずをなめる。おたがいの場のポケモンから選んだ 1 匹（自分の場ならワザを使ったポケモンも）。相手のポケモンなら ``attacker`` つき
                allowed = pid in in_play and (pokemon_owner.get(pid) == attack_window["player"] or e.get("attacker") == attack_window["player"])
            elif isinstance(effect, E.CoinChooseOwnPokemonHealAll):
                # v0.104: あまいみつ。自分の場から選んだ 1 匹（ワザを使ったポケモンも。数は v104_problems）
                allowed = pid in in_play and pokemon_owner.get(pid) == attack_window["player"] and "attacker" not in e
            elif isinstance(effect, E.HealBothActivesThenSleep):
                # v0.104: やさしいうた。ワザを使ったポケモンと相手の対戦ポケモン（相手のポケモンなら ``attacker`` つき）
                allowed = pid == attack_window["pokemon_id"] or (pid == active_of.get(1 - attack_window["player"]) and e.get("attacker") == attack_window["player"])
            elif isinstance(effect, E.ThreeCoinDamageOrOpponentHeal):
                # v0.105: プレゼント。相手の対戦ポケモンだけ（``attacker`` つき。数とコインは v105_problems）
                allowed = pid == active_of.get(1 - attack_window["player"]) and e.get("attacker") == attack_window["player"]
            elif isinstance(effect, DamageSleepThenHealBothBench):
                # v0.83: ヒプノシャワー。おたがいの控えポケモン全員（バトル場のポケモンは除く）
                allowed = pid in in_play and pid != attack_window["pokemon_id"] and pid != active_of.get(1 - attack_window["player"])
            elif isinstance(effect, E.EachPlayerCoinHealOwnField):
                # v0.118: ふしぎなかおり。「おもて」を出したプレイヤーの場のポケモン（相手のポケモンなら ``attacker`` つき。コイン・合計・順は v118_problems）
                allowed = pid in in_play and (("attacker" not in e and pokemon_owner.get(pid) == attack_window["player"])
                                              or (e.get("attacker") == attack_window["player"] and pokemon_owner.get(pid) == 1 - attack_window["player"]))
            elif isinstance(effect, E.CoinHealChosenBenchAndSelf):
                # v0.118: ごくらくかふん。自分の控え 1 匹とワザを使ったポケモン（数・順は v118_problems）
                allowed = pid in in_play and pokemon_owner.get(pid) == attack_window["player"] and "attacker" not in e
            else:
                allowed = attack_window is not None and pid == attack_window["pokemon_id"]
            per = state.rules.damage_per_counter
            if not allowed or e["damage_before"] != damage[pid] or e["player"] != pokemon_owner.get(pid) or e["amount"] != e["counters"] * per \
                    or e["amount"] > damage[pid]:
                problems.append(f"{e['turn']} 番の attack_heal（ポケモン {pid}）が、そのワザでとりのぞけるポケモンでない・前のダメージ・数が合わない")
            if isinstance(effect, MoveOwnCountersToOpponent):
                if e["counters"] != 1:
                    problems.append(f"{e['turn']} 番のダメージシフトでとりのぞいた数 {e['counters']} が 1 つではない")
                attack_window["shifted"] = attack_window.get("shifted", 0) + e["counters"]
            if isinstance(effect, E.DiscardAllEnergyThenMoveAllSelfCountersToOpponent):
                if e["counters"] * per != damage[pid]:
                    problems.append(f"{e['turn']} 番のトランスダメージでとりのぞいた数 {e['counters']} が、のっているダメージカウンターすべてではない（ログ {damage[pid]}）")
                attack_window["shifted"] = e["counters"]  # v0.116: のっているすべて
            damage[pid] -= e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の attack_heal のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "place_damage_counters":
            # v0.41: ワザ（ダメージシフト）で、とりのぞいたダメージカウンターをすべて相手の対戦ポケモンにのせる（ダメージではない。GR-2000-P320-COUNTER-MOVE）
            pid = e["pokemon_id"]
            effect = _effect_of_event(state, e) if attack_window is not None else None
            if isinstance(effect, PlaceCountersOnDamagedOpponentPokemon):
                # v0.48: ダメージぞうふく。相手の場の、ダメージカウンターがのっているポケモンに登録の数ずつ（ダメージではない。最大HPで上限をつけない）
                if pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["player"] == attack_window["player"] or e["damage_before"] != damage[pid] \
                        or damage[pid] <= 0 or e["counters"] != effect.counters or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、ダメージカウンターがのっている相手のポケモンに {effect.counters} 個のせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if isinstance(effect, E.PlaceCountersOnChosenOpponentPokemon):
                # v0.114: なげキッス。相手の場の選んだポケモン 1 匹に登録の数（ダメージではない。最大HPで上限をつけない）
                if pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["player"] == attack_window["player"] or e["damage_before"] != damage[pid] \
                        or e["counters"] != effect.counters or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、相手の場の選んだポケモンに {effect.counters} 個のせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if isinstance(effect, BenchBasicFromEitherDiscard):
                # v0.51: よみがえらせる。同じワザでトラッシュからベンチに出したポケモンに、出したあとの今有効な最大HPの半分（切り捨て）（ダメージではない）
                per = state.rules.damage_per_counter
                if pid != attack_window.get("discard_entered") or e["damage_before"] != damage[pid] or e["counters"] != max_hp_now(pid) // per // 2 \
                        or e["counters"] <= 0 or e["amount"] != e["counters"] * per or pokemon_owner.get(pid) != e["player"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、よみがえらせるで出したポケモンに HP の半分（切り捨て）をのせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if isinstance(effect, E.CoinsCountersOnOpponent):
                # v0.117: サイキックダメージ。相手の対戦ポケモンに「おもて」の数（1〜コインの枚数。0 ならログはない）。数とコインの照らし合わせは v117_problems
                if pid != active_of.get(1 - attack_window["player"]) or e["player"] != 1 - attack_window["player"] or e["damage_before"] != damage[pid] \
                        or not 1 <= e["counters"] <= effect.coins or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、サイキックダメージで相手の対戦ポケモンにのせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if isinstance(effect, E.SelfCountersThenAttachBasicEnergyFromDeck):
                # v0.116: はらだいこ。ワザを使ったポケモン自身に説明の数（ダメージではない）
                if pid != attack_window["pokemon_id"] or e["player"] != attack_window["player"] or e["damage_before"] != damage[pid] \
                        or e["counters"] != effect.counters or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、はらだいこで自分に {effect.counters} 個のせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if isinstance(effect, PlaceCountersToRemainingHpOnHeads):
                # v0.42: ライフダウン。相手の対戦ポケモンの残り HP が登録の数になるまで（ダメージではない）
                hp = hp_of(pid)
                if pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["player"] == attack_window["player"] or e["damage_before"] != damage[pid] \
                        or e["total_damage"] != hp - effect.remaining or e["amount"] != e["counters"] * state.rules.damage_per_counter or e["counters"] <= 0:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、残り HP を {effect.remaining} にするライフダウンの処理と合わない")
                damage[pid] += e["amount"]
                continue
            if v111_printed_text(attack_window.get("copied") or attack_window["effect"]) == V119_PAIN_SPLIT:
                # v0.119: いたみわけ（ワザを使ったポケモンにのっているダメージカウンターと同じ数を、相手の対戦ポケモンにのせる。数は v119_close も確かめる）
                own = attack_window["pokemon_id"]
                if pid not in in_play or not is_active(pid) or pokemon_owner.get(pid) != e["player"] or e["player"] == attack_window["player"] \
                        or e["damage_before"] != damage[pid] or e["counters"] != damage.get(own, 0) // state.rules.damage_per_counter \
                        or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                    problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、ワザを使ったポケモンのカウンターと同じ数を相手の対戦ポケモンにのせる処理と合わない")
                damage[pid] += e["amount"]
                if damage[pid] != e["total_damage"]:
                    problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
                continue
            if not isinstance(effect, (MoveOwnCountersToOpponent, E.DiscardAllEnergyThenMoveAllSelfCountersToOpponent)) or pid not in in_play \
                    or pokemon_owner.get(pid) != e["player"] or e["player"] == attack_window["player"] or e["damage_before"] != damage[pid] \
                    or e["counters"] != attack_window.get("shifted", 0) or e["amount"] != e["counters"] * state.rules.damage_per_counter:
                problems.append(f"{e['turn']} 番の place_damage_counters（ポケモン {pid}）が、そのワザでとりのぞいた数を相手のポケモンにのせる処理と合わない")
            damage[pid] += e["amount"]
            if damage[pid] != e["total_damage"]:
                problems.append(f"{e['turn']} 番の place_damage_counters のあとのダメージ {e['total_damage']} が、ログから組み立てた {damage[pid]} と違う")
        elif kind == "swap_damage_counters":
            # v0.41: ワザ（チェンジダメージ）で、ワザを使ったポケモンと相手の対戦ポケモンのダメージカウンターを、取り替える前の双方の数で取り替える
            own, other = e["pokemon_id"], e["opponent_pokemon_id"]
            effect = _effect_of_event(state, e) if attack_window is not None else None
            if not isinstance(effect, SwapCountersOnHeads) or own != attack_window["pokemon_id"] or pokemon_owner.get(other) != e["opponent"] \
                    or e["opponent"] == e["player"] or (e["damage_before"], e["opponent_damage_before"]) != (damage[own], damage[other]) \
                    or (e["total_damage"], e["opponent_total_damage"]) != (damage[other], damage[own]) or damage[own] == damage[other]:
                problems.append(f"{e['turn']} 番の swap_damage_counters（{own}・{other}）が、取り替える前の双方の数と合わない（ログ {damage[own]}・{damage[other]}）")
            damage[own], damage[other] = e["total_damage"], e["opponent_total_damage"]
        elif kind in ("attach_energy_from_deck", "attach_energy_from_deck_none", "deck_energy_evaded"):
            # v0.41: ワザ（ひなたぼっこ）で、ワザを使ったプレイヤーの山札の基本エネルギーカードを、ワザを使ったポケモンにつける（手札を通さない）。
            # つけた・つけなかった・選べるものがなかった、のどれでも、すぐあとに山札を切る
            # v0.75: もえあがる・しおまねき（山札を切らない）もワザを使ったポケモンにつける。エナジーサポートは自分の控えポケモンにつける（「とうめい」で受けなければ
            # deck_energy_evaded。カードは持ち主のトラッシュ）
            pid = e["pokemon_id"]
            effect = _effect_of_event(state, e) if attack_window is not None else None
            # v0.82: あたためる（ChooseBenchThenAttachFromDeck）も自分の控えポケモンにつける（控え → カードの順に選ぶ）
            to_bench = isinstance(effect, (AttachEnergyFromDeckToBench, ChooseBenchThenAttachFromDeck)) and kind != "attach_energy_from_deck_none"
            # v0.113: ゆうでん（DamageThenCoinsAttachTypedEnergyFromDeck）は、自分の場のポケモン（バトル場・ベンチ）に好きなようにつける（「とうめい」で受けなければ deck_energy_evaded）。
            # つけなかった（attach_energy_from_deck_none）のはワザを使ったポケモンのログ
            distribute = isinstance(effect, E.DamageThenCoinsAttachTypedEnergyFromDeck)
            if not isinstance(effect, (AttachEnergyFromDeckToSelf, AttachEnergyFromDeckToSelfExactly, CoinAttachEnergyFromDeckToSelf, AttachEnergyFromDeckToBench,
                                       ChooseBenchThenAttachFromDeck, AttachFromDeckUpToNamedCount, E.DamageThenCoinsAttachTypedEnergyFromDeck,
                                       E.SelfCountersThenAttachBasicEnergyFromDeck)) \
                    or not distribute and ((kind == "deck_energy_evaded") != (to_bench and kind == "deck_energy_evaded") or (pid == attack_window["pokemon_id"]) == to_bench) \
                    or e["player"] != attack_window["player"] \
                    or (to_bench or distribute and kind != "attach_energy_from_deck_none") and (pokemon_owner.get(pid) != e["player"] or pid not in in_play) \
                    or distribute and kind == "attach_energy_from_deck_none" and pid != attack_window["pokemon_id"]:
                problems.append(f"{e['turn']} 番の {kind}（ポケモン {pid}）が、山札からエネルギーをつけるワザの処理の中にない")
            elif kind == "attach_energy_from_deck":
                uid = e["card"]
                definition = state.printed_def(uid)
                wanted = getattr(effect, "energy_type", None)  # v0.116: はらだいこは色を問わない基本エネルギーカード
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or not definition.is_basic_energy \
                        or wanted is not None and definition.provides is not wanted:
                    problems.append(f"{e['turn']} 番に山札からつけたカード {uid} が、プレイヤー {e['player']} の山札の「{wanted.ja if wanted else '基本'}」エネルギーカードではない")
                energy.setdefault(pid, []).append(uid)
            elif kind == "deck_energy_evaded":
                uid = e["card"]  # v0.75: 山札のカードを、持ち主のトラッシュに置いた
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or not state.printed_def(uid).is_basic_energy:
                    problems.append(f"{e['turn']} 番に山札からトラッシュに置いたカード {uid} が、プレイヤー {e['player']} の山札の基本エネルギーカードではない")
                discard[e["player"]].append(uid)
            if isinstance(effect, (AttachFromDeckUpToNamedCount, E.SelfCountersThenAttachBasicEnergyFromDeck)) and kind == "attach_energy_from_deck":
                static_attaches.add(id(e))  # v0.85: せいでんきは何枚もつけてから 1 回だけ切る（続くつけるログのあいだは待ち、最後のあとに shuffle を求める）
                shuffle_due = e
            elif isinstance(effect, E.DamageThenCoinsAttachTypedEnergyFromDeck) and kind != "attach_energy_from_deck_none":
                v113_attaches.add(id(e))  # v0.113: ゆうでんも何枚もつけてから 1 回だけ切る
                shuffle_due = e
            elif not isinstance(effect, CoinAttachEnergyFromDeckToSelf):
                shuffle_due = e  # v0.75: しおまねきは山札を切らない（説明に「よく切る」がない）
        elif kind == "evolve_from_deck_none":
            # v0.42: つきのちから（「おもて」）で、山札に重ねられる進化カードがなかった。すぐあとに山札を切る
            if "power" in e:
                # v0.44: ［うか］（「おもて」）で、山札に重ねられるカードがなかった。直前に持ち主の「おもて」のコイン。すぐあとに山札を切る
                chain = isinstance(_power_effect(state, e["power"]), EvolveFromDeckOnOtherEvolution)
                if chain:
                    # v0.86: ［れんさしんか］（コインがない）。直前にこの特殊能力の宣言（そのあいだに決定がある）
                    if prior is None or prior["kind"] != "pokemon_power" or prior.get("pokemon_id") != e["pokemon_id"]:
                        problems.append(f"{e['turn']} 番の evolve_from_deck_none（特殊能力 {e['power']}）が、［れんさしんか］の宣言のすぐあとにない")
                elif not isinstance(_power_effect(state, e["power"]), (CoinEvolveSelfFromDeck, EvolveFromDeckByAttachedEnergyColor)) or prior is None \
                        or prior["kind"] != "coin_flip" or prior.get("effect") != e["power"] or prior["result"] != "heads":
                    problems.append(f"{e['turn']} 番の evolve_from_deck_none（特殊能力 {e['power']}）が、［うか］の「おもて」のすぐあとにない")
            elif not _same_attack(attack_window, e) or not isinstance(_effect_of_event(state, e), (EvolveFromDeckOnHeads, EvolveSelfFromDeck,
                                                                                                    EachPlayerEvolutionSong, E.CoinHealAllThenEvolveSelfFromDeck,
                                                                                                    E.EvolveChosenNamedFromDeck)):  # v0.120
                problems.append(f"{e['turn']} 番の evolve_from_deck_none が、山札から進化させるワザの処理の中にない")
            if "power" in e or not isinstance(_effect_of_event(state, e), (E.CoinHealAllThenEvolveSelfFromDeck, E.EvolveChosenNamedFromDeck)):
                shuffle_due = e
            # v0.105: からやぶりしんか・ひざしをあびるは「山札を見た場合は」切る（山札が 0 枚なら切らない）。ログは山札の枚数を持たないので、切るかはここでは求めない（切る回数は
            # v105_problems、山札の枚数との対応は tools/existing_effect_games.py の v105_replay_problems が照らす）
        elif kind == "return_energy_to_hand":
            # v0.42: ワザ（エネループ）で、ワザを使ったポケモンについているエネルギーカードを手札にもどす（ダメージの要素より前）
            pid = e["pokemon_id"]
            if attack_window is None or pid != attack_window["pokemon_id"] or e["player"] != attack_window["player"] \
                    or e["energy"] not in energy.get(pid, []) or window_damaged(attack_window):
                problems.append(f"{e['turn']} 番に手札にもどしたエネルギー {e['energy']} が、ワザを使ったポケモンについていた・ダメージの要素より前のものではない")
            else:
                energy[pid].remove(e["energy"])
                hand[e["player"]].append(e["energy"])
        elif kind == "return_in_play_to_hand":
            # v0.42: 特殊能力（おくびょう。ついているカードをトラッシュしたすぐあと）・ワザ（ようせいのきせき）で、自分の場のポケモンを手札にもどす（きぜつでは
            # ない。重なったカードとついているカードもいっしょに手札へ）
            pid = e["pokemon_id"]
            if "power" in e and isinstance(_power_effect(state, e["power"]), E.CoinReturnOpponentPokemonToHandOnEntry):
                # v0.87: ［やみのちから］（「おもて」のコインのあと。そのあいだに決定がある）。相手の場のポケモンを持ち主の手札へ
                valid = prior is not None and prior["kind"] == "coin_flip" and prior.get("effect") == e["power"] and prior["result"] == "heads" \
                    and prior["player"] == 1 - e["player"]
            elif "power" in e and isinstance(_power_effect(state, e["power"]), E.CoinReturnOtherGroupToHandOnEntry):
                # v0.98: ［VANISH］（ついているカードをトラッシュしたすぐあと。リサイクルエネルギーが手札にもどったログがそのあいだにあってよい）
                valid = vanish_pending == (e["power"], pid) and prior is not None and prior["kind"] in ("discard_attached_cards", "energy_returned_to_hand")
                vanish_pending = None
            elif "power" in e and isinstance(_power_effect(state, e["power"]), E.ReturnActiveToHandWithBenchLetters):
                # v0.122: ［UNDO］（宣言のすぐあと。使ったプレイヤーのバトル場のポケモンと、重なったカード・ついているカードのすべて。ベンチの文字は v122_problems が確かめる）
                valid = prior is not None and prior["kind"] == "pokemon_power" and prior["player"] == e["player"] and active_of.get(e["player"]) == pid
            elif "power" in e:
                valid = prior is not None and prior["kind"] == "discard_attached_cards" and prior.get("power") == e["power"] and prior["pokemon_id"] == pid \
                    and isinstance(_power_effect(state, e["power"]), ReturnSelfToHand)
            elif "stadium_card" in e:
                # v0.57: せまいジムが場に出た時、ベンチが上限より多いプレイヤーが控えポケモン 1 匹を手札へ（場に出したすぐあとから）
                valid = stadium_zone is not None and stadium_zone[0] == e["stadium_card"] and active_of.get(e["player"]) != pid \
                    and sum(1 for q in in_play if pokemon_owner.get(q) == e["player"]) - (1 if active_of.get(e["player"]) in in_play else 0) > bench_limit_now()
            elif "trainer_card" in e:
                # v0.56: ロケット団員（2 枚とも「おもて」）。使っている最中のそのトレーナーで、相手（持ち主）の控えポケモンを持ち主の手札へ
                user = trainer_user(e["trainer_card"])
                trainer_effect = _trainer_effect_of(state, e["trainer_card"])
                valid = using_trainer.get(user) == e["trainer_card"] and isinstance(trainer_effect, CoinsReturnOpponentBenchElseEndTurn) \
                    and e["player"] == 1 - user and active_of.get(e["player"]) != pid
                # v0.73: スーパーポケモン回収（「おもて」のとき、使ったプレイヤーの自分の場のポケモン。ログの zone はもどす前の場所）
                valid = valid or (using_trainer.get(user) == e["trainer_card"] and isinstance(trainer_effect, CoinReturnOwnPokemonWithAttachedToHand)
                                  and e["player"] == user and e.get("zone") == ("active" if active_of.get(e["player"]) == pid else "bench"))
            elif _same_attack(attack_window, e) and isinstance(_effect_of_event(state, e), DamageThenReturnOpponentToHand):
                # v0.62: ハリケーン（相手の対戦ポケモンを持ち主の手札へ。ダメージの要素のあと・きぜつしていないとき）
                valid = e["player"] == 1 - attack_window["player"] and active_of.get(e["player"]) == pid and window_damaged(attack_window)
            elif _same_attack(attack_window, e) and isinstance(_effect_of_event(state, e), E.DamageThenReturnSelfAndEnergyToHand):
                # v0.117: ぱっときえる（ワザを使ったポケモン自身とエネルギーカード。ついているトレーナーカードはない（あれば VH1 で止まる））
                valid = e["player"] == attack_window["player"] and pid == attack_window["pokemon_id"] and not e["trainers"] \
                    and all(state.printed_def(uid).category == "energy" for uid in e["energy"])
            elif _same_attack(attack_window, e) and isinstance(_effect_of_event(state, e), CoinReturnOpponentToHandElseForceSwitch):
                # v0.94: すくいなげ（コインの「おもて」で、相手の対戦ポケモンを持ち主の手札へ。ダメージの要素はない。docs/switch-return-attacks-v0.94.md 8 章）
                valid = e["player"] == 1 - attack_window["player"] and active_of.get(e["player"]) == pid
            else:
                # v0.44: スターブーメラン（DamageThenReturnSelfToHandOnHeads。ワザを使ったポケモン自身）
                valid = _same_attack(attack_window, e) and e["player"] == attack_window["player"] \
                    and isinstance(_effect_of_event(state, e), (ReturnOwnPokemonToHandOnHeads, DamageThenReturnSelfToHandOnHeads, DamageThenBubbleJump))
            if not valid or pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid:
                problems.append(f"{e['turn']} 番に手札にもどしたポケモン {pid} が、その特殊能力・ワザの処理のものではない")
            if sorted(e["energy"]) != sorted(energy.get(pid, [])) or e["damage"] != damage[pid]:
                problems.append(f"{e['turn']} 番に手札にもどしたポケモン {pid} のエネルギー {e['energy']}・ダメージ {e['damage']} がログの組み立てと違う")
            if sorted(e["cards"]) != sorted([*e["evolution_stack"], e["pokemon"], *(() if "disguise" not in e else (e["disguise"],)), *e["energy"], *e["trainers"]]) \
                    or any(owner.get(uid) != e["player"] for uid in e["cards"]) or e.get("disguise") != disguised.get(pid):
                problems.append(f"{e['turn']} 番に手札にもどしたカード {e['cards']} が、そのポケモンのカード・ついているカードと合わない")
            disguised.pop(pid, None)  # v0.49
            in_play.discard(pid)
            exclusive.pop(pid, None)
            poisoned.pop(pid, None)
            energy[pid] = []
            damage[pid] = 0
            hand[e["player"]].extend(e["cards"])
        elif kind in ("power_confusion", "power_confusion_skipped"):
            # v0.42: 「ぼうぎょかふん」（バトル場で相手のワザのダメージを受けたときに自動的にはたらく。特殊状態でもはたらく。かがくへんかガスは止める）。
            # 直前に持ち主の「ぼうぎょかふん」のコイン。「おもて」なら、すぐあとにダメージを与えたポケモン（ワザを使ったポケモン）をこんらんにする
            holder = e["pokemon_id"]
            effect = _power_effect(state, e["power"])
            if attack_window is None or (e["attacker"], e["attacker_pokemon_id"], e["effect"]) != (
                    attack_window["player"], attack_window["pokemon_id"], attack_window["effect"]) or holder not in in_play \
                    or pokemon_owner.get(holder) != e["player"] or e["player"] == e["attacker"] or not isinstance(effect, ConfuseDamageSourceOnHeads) \
                    or e["power"] not in [f"{d.id}@power{i}" for d, i, _ in power_defs(holder)] or holder not in attack_window.get("damaged", set()):
                problems.append(f"{e['turn']} 番の {kind}（ポケモン {holder}）が、相手のワザのダメージを受けた「ぼうぎょかふん」のポケモンの処理ではない")
            power = next((pw for definition, index, pw in power_defs(holder) if f"{definition.id}@power{index}" == e["power"]), None) if holder in top else None
            if power is not None and [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(power)]:
                problems.append(f"{e['turn']} 番に、かがくへんかガスに消されている「ぼうぎょかふん」（ポケモン {holder}）がはたらいた")
            target = e["attacker_pokemon_id"]
            if kind == "power_confusion_skipped":
                if e["reason"] != "knocked_out" or target not in in_play or damage[target] < max_hp_now(target):
                    problems.append(f"{e['turn']} 番に、きぜつしていない相手 {target} に「ぼうぎょかふん」がはたらかなかった（{e['reason']}）")
            else:
                coin = prior or {}
                if (coin.get("kind"), coin.get("source"), coin.get("player"), coin.get("effect"), coin.get("result")) != (
                        "coin_flip", "power", e["player"], e["power"], e["result"]) or e["confused"] != (e["result"] == "heads"):
                    problems.append(f"{e['turn']} 番の「ぼうぎょかふん」（ポケモン {holder}）の直前に、持ち主の同じ結果のコインがない・結果が合わない")
                if e["confused"]:
                    confusion_due = (target, e["power"])
        elif kind == "discard_attached_energy":
            # v0.31: ワザ（スーパーデストロイ・メラメラ）で、相手のポケモンについているエネルギーカードを持ち主のトラッシュへ
            pid = e["pokemon_id"]
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or e["energy"] not in energy.get(pid, []) \
                    or attack_window is None or e["attacker"] != attack_window["player"] or e["player"] == attack_window["player"]:
                problems.append(f"{e['turn']} 番の相手のエネルギーのトラッシュ {e['energy']} が、ログから組み立てた相手のポケモン {pid} のエネルギーにない")
            else:
                energy[pid].remove(e["energy"])
                discard[e["player"]].append(e["energy"])
        elif kind == "recover_trainer":
            # v0.31: ワザ（ゴミあさり）で、ワザを使ったプレイヤーのトラッシュのトレーナーカード 1 枚を手札に加える
            uid = e["card"]
            if uid not in discard[e["player"]] or state.printed_def(uid).category != "trainer":
                problems.append(f"{e['turn']} 番に手札に加えたカード {uid} が、ログから組み立てたプレイヤー {e['player']} のトラッシュのトレーナーカードにない")
            else:
                discard[e["player"]].remove(uid)
                hand[e["player"]].append(uid)
        elif kind == "attach_energy_from_discard":
            # v0.31: ワザ（たいでん）で、ワザを使ったプレイヤーのトラッシュの基本エネルギーカードを、ワザを使ったポケモンにつける
            pid = e["pokemon_id"]
            if not 1 <= len(e["cards"]) <= 2 or attack_window is None or pid != attack_window["pokemon_id"]:
                problems.append(f"{e['turn']} 番のトラッシュからつけたエネルギー {e['cards']} の枚数・ポケモンが合わない")
            # v0.75: エネルギーきゅうしゅう（AttachDiscardEnergyCardsToSelf）は「エネルギーカード」（特殊エネルギーも）
            any_energy = isinstance(_effect_of_event(state, e) if attack_window is not None else None, AttachDiscardEnergyCardsToSelf)
            # v0.113: ダークフレイム（DiscardEnergyThenDamageThenAttachFromDiscard）は「「悪」エネルギーカード」（場の外のカードとしての色。悪エネルギーは特殊エネルギーカードのまま。
            # 色は v113_problems が確かめる）
            typed = isinstance(_effect_of_event(state, e) if attack_window is not None else None, E.DiscardEnergyThenDamageThenAttachFromDiscard)
            for uid in e["cards"]:
                definition = state.printed_def(uid)
                if uid not in discard[e["player"]] or not (definition.category == "energy" if any_energy or typed else definition.is_basic_energy):
                    problems.append(f"{e['turn']} 番につけたカード {uid} が、ログから組み立てたプレイヤー {e['player']} のトラッシュの基本エネルギーカードにない")
                    continue
                discard[e["player"]].remove(uid)
                energy.setdefault(pid, []).append(uid)
        elif kind == "attack_attach_energy":
            # v0.31: ワザ（エナジーボム）で、ワザを使ったポケモンのエネルギーカードを、自分の控えポケモンにつける（同じカード）
            source, target = e["pokemon_id"], e["to_pokemon_id"]
            if source == target or target not in in_play or pokemon_owner.get(target) != e["player"] or e["energy"] not in energy.get(source, []):
                problems.append(f"{e['turn']} 番の控えにつけたエネルギー {e['energy']}（{source} → {target}）が、ログから組み立てた場と合わない")
            else:
                energy[source].remove(e["energy"])
                energy[target].append(e["energy"])
        elif kind == "discard_from_deck":
            # v0.31: ワザ（やまやき・マグマふんしゅつ）で、山札の上からカードをトラッシュする（山札は組み立て直さないので、持ち主・手札とトラッシュに
            # ないことで確かめる）
            for uid in e["cards"]:
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]]:
                    problems.append(f"{e['turn']} 番に山札からトラッシュしたカード {uid} が、プレイヤー {e['player']} の山札のカードではない")
                    continue
                discard[e["player"]].append(uid)
        elif kind == "power_discard_deck":
            # v0.85: ［あばれんぼう］で、相手か自分の山札の上から 5 枚をトラッシュした（山札は組み立て直さないので、持ち主・手札とトラッシュにないことで確かめる）
            for uid in e["cards"]:
                if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]]:
                    problems.append(f"{e['turn']} 番に［あばれんぼう］で山札からトラッシュしたカード {uid} が、プレイヤー {e['player']} の山札のカードではない")
                    continue
                discard[e["player"]].append(uid)
        elif kind == "power_attach_from_deck":
            # v0.85: ［ファイヤーブースト］で、山札の「炎」の基本エネルギーカードを特殊能力を使ったポケモンにつけた（手札を通さない）
            uid, pid = e["card"], e["pokemon_id"]
            definition = state.printed_def(uid)
            if owner.get(uid) != e["player"] or uid in hand[e["player"]] or uid in discard[e["player"]] or not definition.is_basic_energy or pid not in in_play:
                problems.append(f"{e['turn']} 番に［ファイヤーブースト］でつけたカード {uid} が、プレイヤー {e['player']} の山札の基本エネルギーカードではない")
            attach_effect = _power_effect(state, e.get("power"))
            if isinstance(attach_effect, E.CoinAttachEnergyFromDeckToOwnPokemon) and pid in in_play and (
                    not attach_effect.energy.matches(definition) or pokemon_owner.get(pid) != e["player"]
                    or (attach_effect.group is not None and form_def(pid).name_group != attach_effect.group)):
                # v0.98: ［YIELD］（山札の「超」の基本エネルギーカードを自分の場のアンノーンに）・［GIVE］（山札の基本エネルギーカードを自分の場のポケモンに）
                problems.append(f"{e['turn']} 番に特殊能力 {e['power']} でつけたカード {uid}・つける先 {pid} が、その特殊能力のカード・つける先ではない")
            energy.setdefault(pid, []).append(uid)
        elif kind == "power_attach_from_discard":
            # v0.85: ［ファイヤーリチャージ］で、トラッシュの「炎」の基本エネルギーカードを自分の場の「炎」ポケモンにつけた
            # v0.86: ［おたけび］なら、すぐ前に同じ特殊能力でトラッシュしたカード（今回トラッシュした 5 枚）の中のカードだけ（前からトラッシュにあったカードは使わない）
            pid = e["pokemon_id"]
            if isinstance(_power_effect(state, e.get("power")), DiscardDeckTopAttachTypeEnergyThenEndTurn):
                milled = howl_milled.get(e["player"])
                if milled is None or milled[0] != e["power"] or not set(e["cards"]) <= milled[1]:
                    problems.append(f"{e['turn']} 番に［おたけび］でつけたカード {e['cards']} が、すぐ前にこの特殊能力でトラッシュしたカードではない")
            for uid in e["cards"]:
                if uid not in discard[e["player"]] or not state.printed_def(uid).is_basic_energy or pokemon_owner.get(pid) != e["player"]:
                    problems.append(f"{e['turn']} 番に［ファイヤーリチャージ］でつけたカード {uid} が、プレイヤー {e['player']} のトラッシュの基本エネルギーカードではない")
                    continue
                discard[e["player"]].remove(uid)
                energy.setdefault(pid, []).append(uid)
        elif kind == "attack_discard_to_deck":
            # v0.85: ぎゃくりゅうで、トラッシュの「水」エネルギーカードをすべて山札にもどした（山札は組み立て直さない）
            for uid in e["cards"]:
                if uid not in discard[e["player"]]:
                    problems.append(f"{e['turn']} 番にトラッシュから山札にもどしたカード {uid} が、ログから組み立てたプレイヤー {e['player']} のトラッシュにない")
                    continue
                discard[e["player"]].remove(uid)
        elif kind == "miracle_energy_discarded":
            # v0.85: ミラクルエネルギーを、つけているポケモンから持ち主のトラッシュに置いた（つけた番の終わり・つけているポケモンが「ひかる」「やさしい」でなくなった）
            pid = e["pokemon_id"]
            if e["card"] not in energy.get(pid, []) or state.printed_def(e["card"]).name_ja != "ミラクルエネルギー":
                problems.append(f"{e['turn']} 番にトラッシュしたミラクルエネルギー {e['card']} が、ログから組み立てたポケモン {pid} についていない")
            else:
                energy[pid].remove(e["card"])
                discard[owner[e["card"]]].append(e["card"])
        elif kind == "destiny_bond":
            # v0.31: 「みちづれ」の効果のポケモンがきぜつしたので、相手の対戦ポケモンもきぜつする（ダメージではない）
            if e["pokemon_id"] in in_play and damage[e["pokemon_id"]] < max_hp_now(e["pokemon_id"]):
                problems.append(f"{e['turn']} 番の「みちづれ」（ポケモン {e['pokemon_id']}）が、きぜつしていないポケモンの効果ではたらいた")
            destiny_knocked.add(e["target_pokemon_id"])
        elif kind == "return_in_play_to_deck":
            # v0.36: ワザ（くもがくれガス）で、ワザを使ったポケモンと、ついているすべてのカードを持ち主の山札にもどす（きぜつではない。山札は組み立て
            # 直さないので、持ち主・場にあったことで確かめる）。すぐあとに（持続する効果を消したログのあと）同じプレイヤーの山札を切る
            pid = e["pokemon_id"]
            # v0.40: わるいカイリキーの「つまみだす」は、相手の対戦ポケモンを持ち主（相手）の山札にもどす（登録の実装 ReturnOpponentActiveToDeck）。
            # v0.48: ナツメのゲンガーの「やみのこえ」も同じ。相手を山札にもどすワザは、登録の実装の相手への効果の要素（opponent_effect_elements）で決める
            if "stadium_card" in e:
                # v0.57: セキチクシティジム（場のスタジアムの効果。番のプレイヤーの「キョウのポケモン」）
                card = e["stadium_card"]
                stadium_entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
                both = False
                invalid = stadium_entry is None or not isinstance(stadium_entry.effect, CoinReturnOwnerPokemonStadium) or e["player"] != turn_player
            elif "trainer_card" in e:
                # v0.52: フジろうじん（使っている最中のトレーナー。使ったプレイヤーの控えポケモン）
                card = e["trainer_card"]
                trainer_entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
                both = False
                invalid = using_trainer.get(e["player"]) != card or trainer_entry is None or not isinstance(trainer_entry.effect, ReturnBenchedPokemonToDeck) \
                    or active_of.get(e["player"]) == pid
            elif "power" in e:
                # v0.60: カスミのギャラドスの［はんこう］（p.309 の手順 4。ワザを使おうとした自分のポケモン）
                card_id, _, index = e["power"].partition("@power")
                power_entry = state.effects.power_entry(card_id, int(index)) if index.isdigit() else None
                both = False
                if power_entry is not None and isinstance(power_entry.effect, ReturnToDeckOnHeadsAfterDamage):
                    # v0.86: ［はしりさる］（すぐ前のログ bolt_check の、「おもて」でもどるポケモン）
                    invalid = prior is None or prior["kind"] != "bolt_check" or prior["pokemon_id"] != pid or prior["power"] != e["power"] or not prior["returned"]
                elif power_entry is not None and isinstance(power_entry.effect, E.ReturnToDeckOnHeadsInsteadOfKnockOut):
                    # v0.117: ［ときわたり］（すぐ前のログ time_travel の、「おもて」のポケモン）
                    invalid = prior is None or prior["kind"] != "time_travel" or prior["pokemon_id"] != pid or prior["power"] != e["power"] or prior["result"] != "heads"
                elif power_entry is not None and isinstance(power_entry.effect, ReturnToDeckAtRemainingHp):
                    # v0.61: ［ずらかる］（すぐ前のログ scram の、残りHPがちょうど「10」のポケモン）
                    invalid = prior is None or prior["kind"] != "scram" or prior["pokemon_id"] != pid or prior["power"] != e["power"]
                else:
                    invalid = power_entry is None or not isinstance(power_entry.effect, FailAndReturnOnAttack) or attack_window is None \
                        or pid != attack_window["pokemon_id"] or e["player"] != attack_window["player"]
            else:
                entry = state.effects.attack_entry(*_attack_key(e["effect"]))
                opponent_return = entry is not None and RETURN_IN_PLAY_TO_DECK_ELEMENT in getattr(entry.effect, "opponent_effect_elements", ())
                # v0.52: つれさる（ReturnBothActivesToDeck）は、ワザを使ったポケモンと相手の対戦ポケモンの両方をもどす
                both = entry is not None and getattr(entry.effect, "returns_both_actives", False)
                attacker_side = attack_window is not None and pid == attack_window["pokemon_id"] and e["player"] == attack_window["player"]
                opponent_side = attack_window is not None and e["player"] != attack_window["player"]
                invalid = attack_window is None or (both and not (attacker_side or opponent_side)) \
                    or (not both and not opponent_return and not attacker_side) or (not both and opponent_return and not opponent_side)
                if entry is not None and isinstance(entry.effect, ReturnOwnBenchToDeckAttack):
                    # v0.84: やまにかえす（ワザを使ったプレイヤーの控えポケモン）
                    invalid = attack_window is None or e["player"] != attack_window["player"] or active_of.get(e["player"]) == pid
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid or invalid:
                problems.append(f"{e['turn']} 番に山札にもどしたポケモン {pid} が、そのワザを使ったポケモン（つまみだすなら相手のポケモン）・フジろうじんで選んだ控えポケモンではない")
            if sorted(e["energy"]) != sorted(energy.get(pid, [])) or e["damage"] != damage[pid]:
                problems.append(f"{e['turn']} 番に山札にもどしたポケモン {pid} のエネルギー {e['energy']}・ダメージ {e['damage']} がログの組み立てと違う")
            if sorted(e["cards"]) != sorted([*e["evolution_stack"], e["pokemon"], *(() if "disguise" not in e else (e["disguise"],)), *e["energy"], *e["trainers"]]) \
                    or any(owner.get(uid) != e["player"] for uid in e["cards"]) or e.get("disguise") != disguised.get(pid):
                problems.append(f"{e['turn']} 番に山札にもどしたカード {e['cards']} が、そのポケモンのカード・ついているカードと合わない")
            disguised.pop(pid, None)  # v0.49
            in_play.discard(pid)
            exclusive.pop(pid, None)
            poisoned.pop(pid, None)
            energy[pid] = []
            damage[pid] = 0
            if "effect" in e and isinstance(state.effects.attack_effect(*_attack_entry_args(state, e["effect"])), E.ReturnSelfToDeckThenCoinDiscardCardToDeck):
                pass  # v0.117: もちさる（もどしたあと、コイン・トラッシュから 1 枚・山札を切るまでを v117_problems が確かめる）
            elif "effect" in e and _returns_without_shuffle(state, e["effect"]):
                search_due = e  # v0.38: でんれい（山札をさがしたあとに切る）
            elif both:
                both_due = [*(both_due or []), e]  # v0.52: つれさる（もどした側の山札を、もどした順に切る）
            else:
                shuffle_due = e
        elif kind == "return_basic_to_hand":
            # v0.52: ポケモン回収（使っている最中のトレーナー）。使ったプレイヤーの場のポケモンの、重なりのいちばん下のカードを手札に、進化カード（「ばける」で
            # のせたカードを含む）・エネルギーカードをトラッシュに。ダメージカウンターはなくなる。トレーナーがついていたら SU1 で止まるので、ついていない
            pid = e["pokemon_id"]
            card = e["trainer_card"]
            trainer_entry = state.effects.trainer_entry(state.cards[card].card_id) if card in state.cards else None
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or ids.get(e["pokemon"]) != pid or using_trainer.get(e["player"]) != card \
                    or trainer_entry is None or not isinstance(trainer_entry.effect, ReturnOwnPokemonBasicToHand) \
                    or e["zone"] != ("active" if active_of.get(e["player"]) == pid else "bench"):
                problems.append(f"{e['turn']} 番に手札にもどしたポケモン {pid} が、ポケモン回収で選んだ自分の場のポケモンではない")
            if sorted(e["energy"]) != sorted(energy.get(pid, [])) or e["damage"] != damage[pid] or e.get("disguise") != disguised.get(pid):
                problems.append(f"{e['turn']} 番に手札にもどしたポケモン {pid} のエネルギー {e['energy']}・ダメージ {e['damage']} がログの組み立てと違う")
            stack = (e["card"], *e["evolution_cards"])
            if e["pokemon"] not in stack or (e.get("disguise") is not None and stack[-1] != e["disguise"]) \
                    or tuple(e["discarded"]) != (*e["evolution_cards"], *e["energy"]) or any(owner.get(uid) != e["player"] for uid in (*stack, *e["energy"])):
                problems.append(f"{e['turn']} 番に手札にもどしたカード {e['card']}・トラッシュしたカード {e['discarded']} が、そのポケモンのカードと合わない")
            disguised.pop(pid, None)
            in_play.discard(pid)
            exclusive.pop(pid, None)
            poisoned.pop(pid, None)
            energy[pid] = []
            damage[pid] = 0
            hand[e["player"]].append(e["card"])
            discard[e["player"]].extend(e["discarded"])
            if active_of.get(e["player"]) == pid:
                active_of[e["player"]] = None
        elif kind == "discard_attached_cards":
            # v0.38: ワザ（ケーシィの「いなくなる」）で、ワザを使ったポケモンについているエネルギー・トレーナーを持ち主のトラッシュへ（ダメージカウンターを
            # とりのぞいたあと・山札にもどす前）
            pid = e["pokemon_id"]
            # v0.42: 特殊能力（おくびょう）は、ダメージカウンターをすべてとりのぞいたすぐあとに、使ったポケモンについているカードをトラッシュする
            by_power = "power" in e and prior is not None and prior["kind"] == "remove_all_damage_counters" and prior.get("power") == e["power"] \
                and prior["pokemon_id"] == pid
            # v0.98: ［VANISH］は、「おもて」のコインのあと（そのあいだに決定がある）、使ったポケモン以外の自分の場の今の姿の名前のグループのポケモンについているカードをトラッシュする
            # （ダメージカウンターはそのまま。そのあと手札にもどすときになくなる）
            vanish_effect = _power_effect(state, e.get("power"))
            by_vanish = isinstance(vanish_effect, E.CoinReturnOtherGroupToHandOnEntry) and prior is not None and prior["kind"] == "coin_flip" \
                and prior.get("effect") == e["power"] and prior["result"] == "heads" and prior["player"] == e["player"] and prior.get("pokemon_id") != pid \
                and pid in in_play and form_def(pid).name_group == vanish_effect.group
            if by_vanish:
                vanish_pending = (e["power"], pid)
            if pid not in in_play or pokemon_owner.get(pid) != e["player"] or (not by_power and not by_vanish and (attack_window is None or pid != attack_window["pokemon_id"])) \
                    or sorted(e["energy"]) != sorted(energy.get(pid, [])) or (damage[pid] != 0 and not by_vanish) \
                    or any(owner.get(uid) != e["player"] for uid in (*e["energy"], *e["trainers"])):
                problems.append(f"{e['turn']} 番のついているカードのトラッシュ（ポケモン {pid}）が、ログから組み立てたワザを使ったポケモンのカードと合わない")
            else:
                energy[pid] = []
                discard[e["player"]].extend((*e["energy"], *e["trainers"]))
        elif kind == "knock_out":
            pid = ids[e["pokemon"]]
            # v0.319（docs/audit-promotion-spikes-ko-v0.319.md）: きぜつのあとの交代で出たポケモンが、［まきびし］で HP 以上になったきぜつ（timing power。v0.87）
            promotion_spikes = e.get("timing") == "power" and prior is not None and prior["kind"] == "spikes_damage" and prior.get("knocked_out") is True \
                and prior.get("target_pokemon_id") == pid and promoted_now == pid
            tools_on.pop(pid, None)  # v0.81: ついていたどうぐもトラッシュした
            if pid not in in_play:
                problems.append(f"場にいないポケモン {pid} がきぜつした")
            # v0.59: ［エネエネ］のきぜつは HP によらない。v0.122: ［かせきか］で退化して最大HPが下がったポケモンも、特殊能力の処理のあとのきぜつ
            if (e.get("timing") == "power") != (power_knock_out or "to_energy" in e or promotion_spikes or ((pid, e["turn"]) in power_devolved and e.get("timing") == "power")):
                problems.append(f"{e['turn']} 番のきぜつ（ポケモン {pid}・timing {e.get('timing')}）が、特殊能力の処理のすぐあとのきぜつと合わない")
            # v0.61: バトル場は穴だらけ!（使い終えたあと）でダメージを受けたポケモン（どちらのプレイヤーのポケモンでもよい）のきぜつも
            devolved_ko = (pid, e["turn"]) in trainer_devolved and e["player"] == turn_player
            if e.get("timing") == "trainer" and (not (devolved_ko or (pid, e["turn"]) in trainer_damaged) or using_trainer.get(turn_player) is not None):
                # v0.50: トレーナー（退化スプレー）を使い終えたあと（トラッシュしたあと）の、その番に退化した自分のポケモンのきぜつ
                problems.append(f"{e['turn']} 番のきぜつ（ポケモン {pid}・timing trainer）が、使い終えたトレーナーで退化した自分のポケモンのきぜつではない")
            if attack_window is not None and pid in in_play:
                # v0.11: 「こんじょう」の「おもて」のポケモンはきぜつしない。使えたのに決定がないまま、きぜつしない（使うかは持ち主が決める）
                attack_window["knocked"].add(pid)
                if attack_window["ko_offer"] == pid and attack_window["ko_result"] == "heads":
                    problems.append(f"{e['turn']} 番に「こんじょう」が「おもて」のポケモン {pid} がきぜつした（G18・G33）")
                if attack_window["ko_offer"] != pid and attack_window["ko_able"].get(pid, "なし") is None:
                    gkey, _, gpower = guts_power(pid)
                    if gkey is not None and not [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(gpower)]:
                        problems.append(
                            f"{e['turn']} 番に「こんじょう」を使えるポケモン {pid} が、使うかの決定（ko_prevention_declined・ko_prevention_declared）"
                            "がないまま、きぜつした（G10・A4）"
                        )
            # v0.48: 「きょだいか」の効果があればその最大HP（きぜつのログは効果を消すログより前）。［ガスのからだ］の分は足さない（同じきぜつの判定で、それを消していた
            # かがくへんかガスの持ち主が先にきぜつのログに出ると、ログから組み立てた場ではガスがなくなる。エンジンはきぜつの判定の前の場で最大HPを求める）
            fixed_hp = lasting_value(pid, MaxHpSet.kind, "amount") if pid in top else None
            # v0.49: 今の姿（「ばける」・［へんしん］）の HP。きぜつのログの順番で［へんしん］の相手が先に場をはなれることがあるので、いちばん上のカードの HP との小さいほう
            # v0.114: 同時のきぜつ（``simultaneous``）は、そのまとまりの最初のきぜつのログの時点の今の姿の HP（エンジンはきぜつの判定の前の場で求める。［へんしん］のメタモンが写した
            # HP 40 のピカチュウと同時にきぜつし、相手が先にログに出ると、メタモン自身の HP 50 で比べていた。v0.114 の L114 対 D49 で初めて起こった）
            if e.get("simultaneous") and (prior is None or prior["kind"] != "knock_out" or not prior.get("simultaneous")):
                ko_batch_hp.clear()
                ko_batch_hp.update({p: form_def(p).hp for p in in_play if p in top})
            form_hp = ko_batch_hp.get(pid) if e.get("simultaneous") and pid in ko_batch_hp else (form_def(pid).hp if pid in top else 10 ** 6)
            hp_floor = fixed_hp if fixed_hp is not None else min(state.in_play_def(e["pokemon"]).hp, form_hp)
            if damage[pid] < hp_floor and pid not in destiny_knocked and pid not in effect_knocked and "to_energy" not in e:
                problems.append(f"場のポケモン {pid} が、ログから組み立てたダメージ {damage[pid]}（HP 未満）できぜつした")
            destiny_knocked.discard(pid)
            rkey, rpower = rebirth_power(e["pokemon"])
            if rkey is not None and pid in in_play:
                # v0.12: 「ふしちょう」を使えるか（きぜつするときのねむり・マヒ・こんらん（P13〜P17）・はたらいているかがくへんかガス（P18））
                gases = [gas_pid for gas_pid, gas in working_gases() if gas.suppresses(rpower) and gas_pid != pid]
                blocked = f"{exclusive[pid]} 状態" if pid in exclusive else f"かがくへんかガス（ポケモン {gases}）" if gases else None
                if blocked is None and tower_in_play():
                    blocked = "ポケモンタワー"  # v0.74: 効果が消えるので、使う機会を出さない（答えがないのが正しい）
                rebirth_pending.append({"card": e["pokemon"], "player": e["player"], "power": rkey, "turn": e["turn"], "blocked": blocked})
            in_play.discard(pid)
            exclusive.pop(pid, None)
            # v0.47: いちばん上がなにかの化石・ピッピ人形（場での役割のあるカード。進化カードがのっていない）の「きぜつ」はカウントされない（counted False。相手は
            # サイドを取らない）。ほかのきぜつは今までどおり（counted を書かない）
            counted = state.in_play_def(e["pokemon"]).play_role is None
            if e.get("counted", True) != counted or ("counted" in e and counted):
                problems.append(f"{e['turn']} 番のきぜつ（ポケモン {pid}）の counted {e.get('counted')!r} が、いちばん上のカードの場での役割と合わない")
            if counted:
                knocked[e["player"]] += 1
            if e.get("disguise") != disguised.get(pid):
                problems.append(f"{e['turn']} 番のきぜつ（ポケモン {pid}）の「ばける」でのせたカード {e.get('disguise')} が、ログから組み立てた {disguised.get(pid)} と違う")
            disguised.pop(pid, None)
            # v0.59: ［エネエネ］のきぜつ（``to_energy``）は、いちばん上のカードをトラッシュせず、すぐあとの energy_conversion でエネルギーとしてつける
            if "to_energy" in e and e["to_energy"] != e["pokemon"]:
                problems.append(f"{e['turn']} 番のきぜつ（ポケモン {pid}）の to_energy {e['to_energy']} が、いちばん上のカードではない")
            kept = e.get("to_energy")
            if kept is not None:
                pending_conversion[kept] = (e["player"], pid)
            discard[e["player"]].extend([*e.get("evolution_stack", ()), *(() if kept is not None else (e["pokemon"],)),
                                         *(() if "disguise" not in e else (e["disguise"],)), *e["discarded_energy"]])
            if sorted(e["discarded_energy"]) != sorted(energy.get(pid, [])):
                problems.append(f"きぜつしたポケモン {pid} のトラッシュしたエネルギー {e['discarded_energy']} がログの組み立てと違う")
            for uid in e.get("discarded_trainers", ()):
                discard[owner[uid]].append(uid)
        elif kind == "take_prize":
            if ("card" in e.get("face_up", ())) != (e["card"] in face_up_log):
                problems.append(f"{e['turn']} 番に取ったサイド {e['card']} のおもての印が、ログから組み立てたおもてのサイドと合わない")  # v0.63
            face_up_log.discard(e["card"])
            prizes_taken[e["player"]] += 1
            taken_cards.append(e["card"])
            hand[e["player"]].append(e["card"])
        elif kind == "trainer_take_prize":
            # v0.56: マチスの交渉。きぜつではなく、使っている最中のそのトレーナーの効果で、お互いに自分のサイドを 1 枚ずつ取る（使ったプレイヤーから）
            user = trainer_user(e["trainer_card"])
            if using_trainer.get(user) != e["trainer_card"] or not isinstance(_trainer_effect_of(state, e["trainer_card"]), AskOpponentEachTakePrizeElseDraw) \
                    or owner.get(e["card"]) != e["player"] or e["card"] in hand[e["player"]] or e["card"] in discard[e["player"]]:
                problems.append(f"{e['turn']} 番にトレーナーで取ったサイド {e['card']} が、使っている最中のマチスの交渉で取った自分のサイドではない")
            if ("card" in e.get("face_up", ())) != (e["card"] in face_up_log):
                problems.append(f"{e['turn']} 番にトレーナーで取ったサイド {e['card']} のおもての印が、ログから組み立てたおもてのサイドと合わない")  # v0.63
            face_up_log.discard(e["card"])
            trainer_prizes[e["player"]] += 1
            taken_cards.append(e["card"])
            hand[e["player"]].append(e["card"])
        elif kind == "persistent_effect_added":
            effect_key = (e["pokemon_id"], e["turn"], e["persistent_effect"])
            added[effect_key] = added.get(effect_key, 0) + 1
            # v0.12: はたらく番は次の相手の番（与えた番 + 1）。その番の終わりまで残り、そのあとは残らない。v0.27 の「つるぎのまい」は
            # 次の自分の番（与えた番 + 2）
            alive[effect_key] = {
                "kind": e["persistent_effect"], "active_turn": e["active_turn"], "effect": e["effect"], "source_card": e["source_card"],
                "target_attack_index": e.get("target_attack_index"),  # v0.35: 「あわあわ」・「ドわすれ」の使えなくなるワザの位置
                # v0.49: 使えなくなるワザを印刷したカードの id（「あわあわ」は効果を与えたワザのカード、「ドわすれ」はログの target_attack_card か受けたポケモンのカード）
                "target_attack_card": (_attack_key(e["effect"])[0] if e["persistent_effect"] == CannotUseOwnAttack.kind
                                       else e.get("target_attack_card") or state.in_play_def(e["pokemon"]).id),
                "single_use": e.get("single_use"),  # v0.36: 「すなかけ」（PMCG1-051）の「効果は1回できえる」
                "lasting": e.get("lasting", False),  # v0.45: 「スミをかける」の「それ以後」（期限で消えない。場をはなれる・進化で消える）
                "color": e.get("color"), "amount": e.get("amount"),  # v0.48: テクスチャー1・2 の色、きょだいかの最大HP
                # v0.34: 「次の自分の番の始めに消える」効果（なきつく）は、はたらく番の次の番の始めに消える（はたらく番の終わりではない）
                # v0.45: 期限のない効果は期限で消えない。v0.48: テクスチャー1・2・きょだいかも期限がない（ベンチにもどる・場をはなれる・進化で消える）
                "until": (float("inf") if e.get("lasting") or e["persistent_effect"] in LASTING_KINDS else
                          e["active_turn"] + 1 if e["persistent_effect"] == ReducedDamageToSource.kind else e["active_turn"]),
            }
            if e["persistent_effect"] in PERIOD_KINDS:
                # v0.92: 期間を明示した効果。最後の番（end_turn。null は期限なし）まで。発生源・発生源がバトル場にいる間だけか・明記された消える契機
                info = alive[effect_key]
                info.update(until=float("inf") if e.get("end_turn") is None else e["end_turn"], source_pokemon=e.get("source_pokemon"),
                            source_player=e["source_player"], while_source_active=e.get("while_source_active", False), ends_on=tuple(e.get("ends_on", ())),
                            knockout_exception=e.get("knockout_exception", False), source_left=False)  # v0.93
            if e["persistent_effect"] == V110_SURVIVAL_KIND:
                # v0.110: 「きぜつ」しない効果（こらえる・こうてつか）は最後の番（end_turn）まで。期間が印刷の文面と合うかは v110_problems が確かめる
                alive[effect_key]["until"] = e["end_turn"]
            if e.get("lasting") and (e["persistent_effect"] != AttackCoinCheck.kind or e.get("single_use")):
                problems.append(f"{e['turn']} 番の期限のない持続する効果（ポケモン {e['pokemon_id']}）が、手順 4 のコインの「1回できえる」でない効果ではない")
            # v0.35: 「きあいだめ」（next_turn_attack_damage_multiplier）・「あわあわ」（cannot_use_own_attack）も次の自分の番
            # v0.78: 「メタルスラッシュ」（cannot_attack_next_own_turn）も次の自分の番
            # v0.86: 「スタンウェーブ」（powers_stopped。与えた番から、効果を与えたプレイヤーの次の番の終わりまで）も次の自分の番
            # v0.121: 「ロックオン」（next_turn_failure_waiver。ワザを使ったポケモン自身。次の自分の番）も次の自分の番
            offset = (NextTurnAttackDamage.turns_until_active
                      if e["persistent_effect"] in (*NEXT_TURN_DAMAGE_KINDS.values(), CannotUseOwnAttack.kind, CannotAttackNextOwnTurn.kind, PowersStopped.kind,
                                                    "next_turn_failure_waiver", "cannot_retreat_next_own_turn")  # v0.122: ドリルダイブのにげるの禁止も次の自分の番
                      else 0 if e["persistent_effect"] in (*LASTING_KINDS, "bench_powers_stopped") else 1)  # v0.114: じっとみる（与えた番だけ）
            if e["persistent_effect"] == "bench_powers_stopped" and (not isinstance(_power_effect(state, e["effect"]), E.StopOpponentBenchPowersThisTurn)
                                                                     or pokemon_owner.get(e["pokemon_id"]) != 1 - e["source_player"]
                                                                     or active_of.get(pokemon_owner.get(e["pokemon_id"])) == e["pokemon_id"]):
                # v0.114: ［じっとみる］（特殊能力の効果）。使ったプレイヤーの相手のベンチのポケモンに
                problems.append(f"{e['turn']} 番の［じっとみる］の効果（ポケモン {e['pokemon_id']}）が、相手のベンチのポケモンへの特殊能力の効果ではない")
            if e["persistent_effect"] == V110_SURVIVAL_KIND:
                # v0.110: はたらき始める番は印刷の文面から読む（こらえるは与えた番 + 1、こうてつかは与えた番。読めなければ合わないものとして下で報告する）
                survival_terms = v110_text_terms(e["effect"])
                offset = survival_terms[0] if survival_terms is not None else e["active_turn"] - e["turn"] + 1
            if e["persistent_effect"] in PERIOD_KINDS:
                # v0.92: 期間は登録のワザの ``period_terms``（始まり・終わりの番の数・発生源の条件・消える契機）。発生源はそのワザを使ったポケモン
                entry = state.effects.attack_entry(*_attack_key(e["effect"]))
                # v0.93: 2 つの効果を与えるワザ（かぶりつく）は ``period_terms_list``。効果の種類で選ぶ。はなれられない効果はきぜつの例外（6 つめ）も照らす
                options = (() if entry is None else entry.effect.period_terms_list() if hasattr(entry.effect, "period_terms_list")
                           else (entry.effect.period_terms(),) if hasattr(entry.effect, "period_terms") else ())
                terms = next((t for t in options if t[0].kind == e["persistent_effect"]), None)
                offset = e["active_turn"] - e["turn"]
                end = None if e.get("end_turn") is None else e["end_turn"] - e["turn"]
                if terms is None or terms[1:5] != (offset, end, e.get("while_source_active", False), tuple(e.get("ends_on", ()))) \
                        or (e["persistent_effect"] == PeriodLeaveLock.kind and terms[5] != e.get("knockout_exception", False)) \
                        or (e["persistent_effect"] in PERIOD_AMOUNT_KINDS and terms[5] != e.get("amount")) \
                        or attack_window is None or e.get("source_pokemon") != attack_window["pokemon_id"] or e["source_player"] != attack_window["player"]:
                    problems.append(f"{e['turn']} 番の期間を明示した持続する効果 {e['persistent_effect']}（ポケモン {e['pokemon_id']}）が、そのワザを使ったポケモンの登録の期間・消える契機と合わない")
            if e["active_turn"] != e["turn"] + offset:
                problems.append(
                    f"{e['turn']} 番の持続する効果（ポケモン {e['pokemon_id']}）のはたらく番 {e['active_turn']} が、"
                    f"{'次の相手の番' if offset == 1 else '与えた番' if offset == 0 else '次の自分の番'}ではない"
                )
            if e["persistent_effect"] in V048_LASTING_KINDS:
                # v0.48: テクスチャー1（相手の対戦ポケモン）・テクスチャー2・きょだいか（ワザを使ったポケモン）。色は無色以外、最大HPは登録の数。同じ種類の前の効果は
                # すぐ前に理由 replaced で消した（受けているポケモンに同じ種類の効果は 1 つ）
                entry = state.effects.attack_entry(*_attack_key(e["effect"]))
                effect = None if entry is None else entry.effect
                expected = getattr(effect, "color_terms", lambda: None)() or getattr(effect, "max_hp_terms", lambda: None)()
                value = e.get("color") if e["persistent_effect"] != MaxHpSet.kind else e.get("amount")
                # v0.111: 2 つの効果を与えるワザ（v0.88 のテクスチャーマジック。``color_terms`` は (WeaknessChange, ResistanceChange)）は、どちらの種類でもよい（最初の種類だけと照らして、
                # 自分の抵抗力を変えた正しい効果を誤って報告していた。v0.111 の P111 対 R88 の正式な対戦で、初めて抵抗力を変える答えを選んだ）
                kinds = set() if expected is None else {term.kind for term in expected if isinstance(term, type)}
                if expected is None or e["persistent_effect"] not in kinds or (e["persistent_effect"] == MaxHpSet.kind and value != expected[1]) \
                        or (e["persistent_effect"] != MaxHpSet.kind and (value is None or EnergyType(value) is EnergyType.COLORLESS)):
                    problems.append(f"{e['turn']} 番の期限のない効果 {e['persistent_effect']}（ポケモン {e['pokemon_id']}・{value}）が、登録のワザ {e['effect']} の効果と合わない")
                on_opponent = e["persistent_effect"] == WeaknessChange.kind
                if (pokemon_owner.get(e["pokemon_id"]) != e["source_player"]) != on_opponent or e["source_player"] != turn_player:
                    problems.append(f"{e['turn']} 番の期限のない効果 {e['persistent_effect']} を受けたポケモン {e['pokemon_id']} の持ち主が合わない")
                if len([1 for (pid, _, _), info in alive.items() if pid == e["pokemon_id"] and info["kind"] == e["persistent_effect"]]) > 1:
                    problems.append(f"{e['turn']} 番に、ポケモン {e['pokemon_id']} の同じ種類の期限のない効果 {e['persistent_effect']} を消さずに重ねた")
            if e["persistent_effect"] == TailsDamageGuard.kind:
                # v0.60: かげぶんしん。登録のワザの効果・ワザを使ったポケモン自身・同じ種類は 1 つ（前の効果はすぐ前に理由 replaced で消した）
                entry = state.effects.attack_entry(*_attack_key(e["effect"]))
                if entry is None or getattr(entry.effect, "guard_terms", lambda: None)() is not TailsDamageGuard \
                        or attack_window is None or e["pokemon_id"] != attack_window["pokemon_id"] or pokemon_owner.get(e["pokemon_id"]) != e["source_player"]:
                    problems.append(f"{e['turn']} 番のかげぶんしんの効果（ポケモン {e['pokemon_id']}）が、そのワザを使ったポケモン自身への登録の効果ではない")
                if len([1 for (pid, _, _), info in alive.items() if pid == e["pokemon_id"] and info["kind"] == TailsDamageGuard.kind]) > 1:
                    problems.append(f"{e['turn']} 番に、ポケモン {e['pokemon_id']} のかげぶんしんの効果を消さずに重ねた")
        elif kind == "damage_guard_check":
            # v0.60: かげぶんしんのコイン。受けるポケモンにはたらいている効果・相手のワザ・コインは相手プレイヤー（ワザを使ったプレイヤー）が直前に投げた
            guard = alive.get((e["pokemon_id"], e["created_turn"], TailsDamageGuard.kind))
            if guard is None or guard["kind"] != TailsDamageGuard.kind or e["flipped_by"] != 1 - e["player"] or pokemon_owner.get(e["pokemon_id"]) != e["player"] \
                    or attack_window is None or attack_window["player"] == e["player"] or e["amount"] <= 0:
                problems.append(f"{e['turn']} 番のかげぶんしんのコイン（ポケモン {e['pokemon_id']}）が、はたらいている効果・相手のワザのダメージのものではない")
            if prior is None or prior["kind"] != "coin_flip" or prior["player"] != e["flipped_by"] or prior["result"] != e["result"] \
                    or e["received"] != (e["result"] == "heads"):
                problems.append(f"{e['turn']} 番のかげぶんしんの判定（ポケモン {e['pokemon_id']}）の直前のコイン・結果が合わない")
        elif kind == "persistent_effect_removed":
            removed[(e["pokemon_id"], e["created_turn"], e["persistent_effect"])] += 1
            if e["reason"] == "damaged" and (e["persistent_effect"] != TailsDamageGuard.kind or prior is None
                                             or (prior["attacker_pokemon_id"] if prior["kind"] == "counterattack" else prior.get("pokemon_id", ids.get(prior.get("pokemon")))) != e["pokemon_id"]
                                             or not prior.get("amount", 0)):
                problems.append(f"{e['turn']} 番に、ダメージを受けて消えた持続する効果（ポケモン {e['pokemon_id']}）が、ダメージのすぐあとのかげぶんしんではない")
            info = alive.pop((e["pokemon_id"], e["created_turn"], e["persistent_effect"]), None)
            if e["reason"] == "source_left_active" and (info is None or SOURCE_LEAVES_ACTIVE not in info.get("ends_on", ())
                                                       or (active_of.get(info["source_player"]) == info["source_pokemon"] and info["source_pokemon"] in in_play)):
                # v0.92: 説明が「このカード…がバトル場をはなれたとき、この効果は消える」と書く効果だけが、発生源がバトル場をはなれたあとに、この理由で消える
                problems.append(f"{e['turn']} 番に、発生源がはなれて消えた持続する効果（ポケモン {e['pokemon_id']}）が、発生源のはなれたときに消える効果ではない・発生源がバトル場にいる")
            if e["reason"] == "entered_active" and (e["persistent_effect"] != "bench_powers_stopped" or active_of.get(e["player"]) != e["pokemon_id"]):
                # v0.114: 「そのポケモンがバトル場に出てきたとき、この効果は消える」（じっとみる）。バトル場に出たすぐあとに消える
                problems.append(f"{e['turn']} 番に、バトル場に出て消えた持続する効果（ポケモン {e['pokemon_id']}）が、［じっとみる］の効果・バトル場に出たポケモンではない")
            if info is not None and e["reason"] == "expired" and e["turn"] != info["until"]:
                problems.append(f"{e['turn']} 番に、はたらく番 {info['active_turn']} の持続する効果（ポケモン {e['pokemon_id']}）が期限で消えた（早すぎる・遅すぎる）")
            if info is not None and e["reason"] == "expired" and info["until"] != info["active_turn"] and info["kind"] not in PERIOD_KINDS \
                    and info["kind"] != V110_SURVIVAL_KIND and (prior is None or prior["kind"] not in ("turn_start", "persistent_effect_removed")):
                problems.append(f"{e['turn']} 番に、番の始めに消える持続する効果（ポケモン {e['pokemon_id']}）が、番の始め（turn_start のすぐあと）以外で消えた")
        if arrange_due is not None and kind != "arrange_deck_top" and prior is arrange_due:
            problems.append(f"{arrange_due['turn']} 番のみらいよちで見たカードのすぐあとに、その並べかえ（arrange_deck_top）がない（{kind}）")
            arrange_due = None
        if kind == "turn_end":
            for (locked_player, expires, _origin), info in trainer_locks_log.items():
                if expires <= e["turn"]:
                    problems.append(f"{e['turn']} 番の終わり（turn_end）に、{expires} 番までのトレーナーの使用の禁止（プレイヤー {locked_player}）が残っている")
            for (pid, created, _), info in alive.items():
                if info["until"] <= e["turn"]:
                    problems.append(f"{e['turn']} 番の終わり（turn_end）に、はたらく番 {info['active_turn']} の持続する効果（ポケモン {pid}・{created} 番）が残っている")
                if SOURCE_LEAVES_ACTIVE in info.get("ends_on", ()) and (active_of.get(info["source_player"]) != info["source_pokemon"]
                                                                         or info["source_pokemon"] not in in_play):
                    # v0.92: 発生源がバトル場をはなれたら消える効果（くろいまなざし・ヨーギラスのにらみつける）が、はなれたあとも残っている
                    problems.append(f"{e['turn']} 番の終わり（turn_end）に、発生源 {info['source_pokemon']} がバトル場をはなれた持続する効果（ポケモン {pid}・{created} 番）が残っている")
        # v0.46: バトル場のポケモン（常にはたらく特殊能力の場所の条件）。にげるは retreat の処理で、場をはなれたら in_play からなくなる
        if kind == "promote_active":
            active_of[e["player"]] = ids.get(e["pokemon"])
        elif kind in ("switch", "forced_switch"):
            active_of[e["player"]] = e["new_active_pokemon_id"]
            if e.get("old_active_pokemon_id") in shifts:
                shifts[e["old_active_pokemon_id"]]["returned"] = True  # v0.48: ［へんしょく］を使ってからベンチにもどった
        elif kind == "shuffle" and exchange_due is not None and e["player"] == exchange_due[0]:
            # v0.46: サイコエクスチェンジ。手札を山札にもどして切ったすぐあとに、count 枚まで引く（v0.99: ［HELP］はちょうど count 枚）
            draw_due, exchange_due = (exchange_due[0], exchange_due[1], exchange_due[2], "サイコエクスチェンジの shuffle", *exchange_due[3:]), None
        elif kind == "shuffle" and isinstance(_power_effect(state, e.get("power")), E.ReturnHandThenDrawSameWithBenchLetters):
            # v0.99: ［HELP］で手札が 0 枚（もどすカードがない）。山札を切り、すぐあとに 0 枚引く（v0.54 の HD2 の読み方）
            if hand[e["player"]] or prior is None or prior["kind"] != "pokemon_power" or prior["player"] != e["player"]:
                problems.append(f"{e['turn']} 番の［HELP］の shuffle が、宣言のすぐあとの手札 0 枚のプレイヤーのものではない")
            draw_due = (e["player"], 0, e["turn"], "［HELP］の shuffle", "exact")

    if declared is not None and not (state.decision is not None and state.decision.resume == "power"
                                     and (state.decision.context_value("use") or (None, None))[1] == declared[2]):
        # v0.42: 宣言のあと、その特殊能力の決定（ぶっしつこうかんのトラッシュする手札）を待っているなら、処理はまだない
        problems.append(f"{declared[0]} 番の特殊能力の宣言（ポケモン {declared[2]}）のあとに、その処理がない（ログの最後）")
    if draw_due is not None:
        problems.append(f"{draw_due[2]} 番の {draw_due[3]} のあとに、引く処理がない（ログの最後）")
    if power_ko_due is not None:
        problems.append(f"特殊能力の処理で HP 以上になったポケモン {power_ko_due} が、きぜつしていない（ログの最後）")
    if entry_due and state.decision is None:
        # v0.86: 答えを待つ使う機会が残るのは、その機会か同じ時点のほかの反応の決定を待っているときだけ
        problems.append(f"場に出たときの特殊能力の使う機会 {sorted(entry_due)} の答えも、決定もない（ログの最後）")
    if condition_due is not None:
        problems.append(f"特殊能力のコインのあと、置きかえたポケモン {condition_due[1]} の特殊状態がない（ログの最後）")
    if confusion_due is not None:
        problems.append(f"「ぼうぎょかふん」の「おもて」のあとに、ポケモン {confusion_due[0]} のこんらんがない（ログの最後）")
    if expect is not None:
        problems.append(f"「とうめい」の判定（ポケモン {expect[0]}）のあとに、その要素の処理がない（ログの最後）")
    if attack_window is not None and attack_window["due"]:
        problems.append(f"はたらいた「はんげき」（ポケモン {[d[0] for d in attack_window['due']]}）がない（ログの最後。決定の前に与えるはず）")
    if attack_window is not None and attack_window["ret_due"]:
        problems.append(f"はたらいた「ほのおのかべ」・「こうらがえし」（ポケモン {[d[0] for d in attack_window['ret_due']]}）がない（ログの最後。決定の前に与えるはず）")
    if rebirth_answered is not None and rebirth_answered["kind"] == "post_knockout_power_declared":
        problems.append(f"「ふしちょう」の宣言（カード {rebirth_answered['card']}）のあとに、手札に加えた記録がない（ログの最後）")
    d = state.decision
    for r in rebirth_pending:
        waiting = d is not None and d.resume == "post_knockout" and r["card"] in d.options  # v0.284: 順番の決定は 2 枚以上
        waiting_prize = d is not None and d.kind == "take_prize" and (r["player"], r["card"]) in [
            (c[0], c[1]) for c in d.context_value("post_knockout", ())
        ]
        if r["blocked"] is None and not (waiting or waiting_prize or state.phase in TERMINAL):
            problems.append(f"きぜつした「ふしちょう」を使えるカード {r['card']} の答えも、それを待つ決定もない（ログの最後）")
        if r["blocked"] is not None and (waiting or waiting_prize):
            problems.append(f"使えない「ふしちょう」（カード {r['card']}。{r['blocked']}）を使うかの決定を出している")
    for (pid, created, _), info in alive.items():
        if pid not in in_play:
            problems.append(f"場をはなれたポケモン {pid} の持続する効果（{created} 番）を消したログがない（p.322）")
    for p_index, p in enumerate(state.players):
        for pokemon in p.in_play():
            pid = pokemon.pokemon_id
            if pid not in in_play:
                problems.append(f"場のポケモン {pid} がログでは場にいない")
                continue
            if pokemon.damage != damage[pid]:
                problems.append(f"場のポケモン {pid} のダメージ {pokemon.damage} が、ログから組み立てた {damage[pid]} と違う")
            if sorted(pokemon.energy) != sorted(energy[pid]):
                problems.append(f"場のポケモン {pid} のエネルギー {pokemon.energy} が、ログから組み立てた {energy[pid]} と違う")
            if ids.get(pokemon.card) != pid:
                problems.append(f"場のポケモン {pid} のいちばん上のカード {pokemon.card} が、ログの進化と対応しない")
            if pid in discard_entered and pokemon.played_turn != discard_entered[pid]:
                problems.append(f"トラッシュから出した場のポケモン {pid} の場に出た番 {pokemon.played_turn} が、ログの {discard_entered[pid]} 番と違う")  # v0.51
            state_exclusive = pokemon.conditions.exclusive
            if (None if state_exclusive is None else state_exclusive.name) != exclusive.get(pid):
                problems.append(f"場のポケモン {pid} のねむり・マヒ・こんらん {state_exclusive!r} が、ログから組み立てた {exclusive.get(pid)!r} と違う")
            # v0.48: ［へんしょく］の記録と、今有効な最大HP・弱点・抵抗力・色の読み方が、ログから組み立てた値と同じ（エンジンの問い合わせ effects.max_hp など）
            # v0.90: のっているマーカー・カウンター（種類と色。のせた順）が、ログから組み立てたものと同じ。進化・退化のあとに残っていない
            if pid in marker_clear_due and marks.get(pid):
                problems.append(f"進化・退化したポケモン {pid} に、マーカー・カウンター {marks[pid]} が残っている（ログの最後。p.310・p.324）")
            state_marks = [(m.kind, None if m.color is None else m.color.value) for m in pokemon.markers]
            if state_marks != [(m["marker"], m["color"]) for m in marks.get(pid, [])]:
                problems.append(f"場のポケモン {pid} のマーカー・カウンター {state_marks} が、ログから組み立てた {marks.get(pid, [])} と違う")
            shift, logged = pokemon.type_shift, shifts.get(pid)
            if (None if shift is None else (shift.color, shift.turn, shift.source_card, shift.returned_to_bench)) != (
                    None if logged is None else (logged["color"], logged["turn"], logged["source_card"], logged["returned"])):
                problems.append(f"場のポケモン {pid} の［へんしょく］の記録 {shift} が、ログから組み立てた {logged} と違う")
            if state.is_face_down(pokemon) != (pid in face_down_pids):
                problems.append(f"場のポケモン {pid} がうらのカードか（{state.is_face_down(pokemon)}）が、ログから組み立てた値と違う")  # v0.67
            if state.is_face_down(pokemon):
                continue  # v0.67: うらのカードの最大HP・弱点・抵抗力・色は決まらない（FD1）
            from kyuura_engine.effects import max_hp, resistance_of, type_readings, weakness_of
            if (max_hp(state, pokemon), weakness_of(state, pokemon), resistance_of(state, pokemon)[0]) != (max_hp_now(pid), weakness_now(pid), resistance_now(pid)):
                problems.append(f"場のポケモン {pid} の今有効な最大HP・弱点・抵抗力 {(max_hp(state, pokemon), weakness_of(state, pokemon), resistance_of(state, pokemon)[0])} が、"
                                f"ログから組み立てた {(max_hp_now(pid), weakness_now(pid), resistance_now(pid))} と違う")
            if type_readings(state, pokemon) != type_readings_now(pid):
                problems.append(f"場のポケモン {pid} の色の読み方 {type_readings(state, pokemon)} が、ログから組み立てた {type_readings_now(pid)} と違う")
        if p_index == 0:
            # v0.63: おもてのサイド・一時的に置いておくカードが、ログから組み立てたものと同じ
            if face_up_log != set(state.face_up_prizes):
                problems.append(f"おもてのサイド {sorted(state.face_up_prizes)} が、ログから組み立てた {sorted(face_up_log)} と違う")
            logged = {key: value["cards"] for key, value in set_aside_log.items()}
            actual = {(g.kind, g.owner, g.trainer_card): g.cards for g in state.set_aside}
            if logged != actual:
                problems.append(f"置いておくカード {actual} が、ログから組み立てた {logged} と違う")
        if sorted(p.hand) != sorted(hand[p_index]):
            problems.append(f"プレイヤー {p_index} の手札 {sorted(p.hand)} が、ログから組み立てた {sorted(hand[p_index])} と違う")
        if sorted(p.discard) != sorted(discard[p_index]):
            problems.append(f"プレイヤー {p_index} のトラッシュ {sorted(p.discard)} が、ログから組み立てた {sorted(discard[p_index])} と違う")
        if starts and len(p.prizes) != _audit_prize_count(state) - prizes_taken[p_index] - trainer_prizes[p_index]:  # v0.134: 今の区間の枚数
            problems.append(f"プレイヤー {p_index} のサイド {len(p.prizes)} 枚が、取ったサイドの数 {prizes_taken[p_index]} + {trainer_prizes[p_index]} と合わない")
        if prizes_taken[p_index] > min(knocked[1 - p_index], _audit_prize_count(state)):
            problems.append(f"プレイヤー {p_index} が、相手のきぜつ {knocked[1 - p_index]} 回より多くサイドを取った")
        if state.phase in TERMINAL and state.phase is not Phase.HALTED \
                and prizes_taken[p_index] != min(knocked[1 - p_index], _audit_prize_count(state) - trainer_prizes[p_index]):
            problems.append(f"プレイヤー {p_index} の取ったサイド {prizes_taken[p_index]} 枚が、相手のきぜつ {knocked[1 - p_index]} 回と合わない")
    if {pokemon.pokemon_id for p in state.players for pokemon in p.in_play()} != in_play:
        problems.append("ログから組み立てた場のポケモンが状態と違う")
    if len(set(taken_cards)) != len(taken_cards) and _retaken_without_return(log):
        problems.append("同じサイドのカードを 2 回取った")
    # v0.47: 状態の期限のあるトレーナーの使用の禁止が、ログで与えてまだ消していない禁止と同じ
    if {(lock.player, lock.expires_turn, lock.origin) for lock in state.trainer_locks} != set(trainer_locks_log):
        problems.append(f"状態のトレーナーの使用の禁止 {state.trainer_locks} が、ログから組み立てた {sorted(trainer_locks_log)} と違う")
    # v0.56: 状態の期限のあるトレーナーの効果が、ログで与えてまだ消していない効果と同じ
    # v0.114: おたがいの場の特殊能力を止める効果の記録は (プレイヤー, カード, 消える番) で持つ（モクモクを続けて使うと、同じカードの効果が 2 つある）。状態と照らすのは (プレイヤー, カード)
    if {(e.player, e.source_card) for e in state.trainer_effects} != {key[:2] for key in trainer_effects_log}:
        problems.append(f"状態の期限のあるトレーナーの効果 {state.trainer_effects} が、ログから組み立てた {sorted(trainer_effects_log)} と違う")
    if arrange_due is not None and not (state.decision is not None and state.decision.kind == "arrange_deck_top"):
        problems.append(f"{arrange_due['turn']} 番のみらいよちで見たカードの並べかえも、その決定もない（ログの最後）")
    for p in state.players:
        for pokemon in p.in_play():
            # v0.44: 状態の 1 度だけ使えるワザの記録・サカキの許可が、ログの記録と同じ
            recorded = {(card, index) for pid, card, index in once_used if pid == pokemon.pokemon_id}
            if set(pokemon.attacks_used_once) != recorded:
                problems.append(f"場のポケモン {pokemon.pokemon_id} の 1 度だけ使えるワザの記録 {pokemon.attacks_used_once} が、ログの記録 {sorted(recorded)} と違う")
            if pokemon.evolution_permission_turn is not None and (pokemon.pokemon_id, pokemon.evolution_permission_turn) not in permitted:
                problems.append(f"場のポケモン {pokemon.pokemon_id} のサカキの許可（{pokemon.evolution_permission_turn} 番）が、ログにない")
    for pid, evolved in evolve_turns.items():
        # v0.44: サカキの許可のある番は、同じ番に 2 回進化できる（進化した時点で許可があったことは evolve の分岐が確かめる）
        if (len(evolved) > 2 and not devolve_turns.get(pid)) or evolved != sorted(evolved) or any(turn <= 2 for turn in evolved) \
                or any(a == b and (pid, a) not in permitted for a, b in zip(evolved, evolved[1:])):
            problems.append(f"場のポケモン {pid} の進化の番 {evolved} が正しくない")
    for key, count in removed.items():
        if count > added.get(key, 0):
            problems.append(f"持続する効果 {key} を、与えた回数より多く消した")
    # v0.13: 状態の効果の種類（「ほのおのかべ」の retaliation・「こうらがえし」の retaliation_received_damage など）が、ログで与えた効果の種類と同じ
    for p in state.players:
        for pokemon in p.in_play():
            for effect in pokemon.persistent_effects:
                if (pokemon.pokemon_id, effect.created_turn, effect.kind) in alive:
                    continue
                # v0.92: 鍵に種類を加えたので、同じポケモン・同じ番にログで与えた、種類の違う効果を探す
                logged = [info["kind"] for (pid, created, _), info in alive.items() if (pid, created) == (pokemon.pokemon_id, effect.created_turn)]
                if logged:
                    problems.append(f"持続する効果 {(pokemon.pokemon_id, effect.created_turn)} の種類 {effect.kind} が、ログで与えた {'・'.join(logged)} と違う")
    remaining = {(pokemon.pokemon_id, e.created_turn, e.kind) for p in state.players for pokemon in p.in_play() for e in pokemon.persistent_effects}
    for key, count in added.items():
        if count != 1:
            problems.append(f"持続する効果 {key} を {count} 回与えた")
        alive = removed[key] == 0
        if alive and key[0] in in_play and key not in remaining:
            problems.append(f"持続する効果 {key} が、消したログがないのに状態にない")
        if not alive and key in remaining:
            problems.append(f"持続する効果 {key} が、消したあとも状態に残っている")
    problems.extend(coin_gated_effect_problems(state, log))  # v0.76
    problems.extend(v127_problems(state))  # v0.127: ドライアップ・怪電波マシーン・途中停止
    problems.extend(s2a_problems(state))  # v0.143: S2a の続行規約を当てた記録（エンジンの記録を信じず、ログから組み立てて照らす）
    problems.extend(v129_problems(state))  # v0.129: カツラのクイズ その1
    problems.extend(v130_problems(state))  # v0.130: とりかえっこプリーズと、対戦の中の所有者
    problems.extend(segment_problems(state))  # v0.134: サドン・デスの延長戦の区間（区間の始まり・前の区間の記録・最初のデッキ・サイドの枚数）
    problems.extend(v133_problems(state))  # v0.133: ひかるバンギラスの 2 つのワザ（宣言の前の数との照らしは、やり直しの状態を渡す監査だけ）
    return problems


V127_MOLTRES, V127_TWM = ("ES2-005", "QSG-055"), "neo4-108"


def _v127_final_heads(window: list[dict]) -> int | None:
    """v0.127: ワザ・トレーナーの「うら」が出るまでのコインの、最後の並びの「おもて」の数（ナツメのESPのやり直し ``esp_redo`` があればやり直した並び、``esp_redo_declined`` なら最初の並び）。
    コインがなければ None。"""
    heads = None
    for e in window:
        if e["kind"] == "coin_flip" and e.get("until") == "tails" and e["result"] == "tails":
            heads = e["count"] - 1
        elif e["kind"] == "esp_redo" and e.get("redone"):
            heads = len(e["redone"]) - 1
        elif e["kind"] == "esp_redo_declined" and e.get("original"):
            heads = len(e["original"]) - 1
    return heads


# ---------------------------------------------------------------- v0.143: S2a の続行規約（docs/play-policy-s2a-v0.143.md 6 章）
# 監査が独立に持つ表（エンジンの conventions の登録を読まない）。規約 ID → (版, 場面, 書いてよい項目)。化石・人形のカードの一覧も監査が独立に持つ（エンジンの登録の型を読まない）
S2A_SET = ("CS-KYUURA-PLAY-S2A", 1)
S2A_RULES = {
    "PC-SETUP-MULLIGAN-COUNT": (1, {"UNRESOLVED_MULLIGAN_COMPENSATION#initial-setup", "UNRESOLVED_MULLIGAN_COMPENSATION#sudden-death-segment"},
                                {"rounds_both", "rounds_single", "player"}),
    "PC-SETUP-PLAY-AS-POKEMON": (1, {"UNRESOLVED_PLAY_AS_POKEMON_SETUP#initial-setup", "UNRESOLVED_PLAY_AS_POKEMON_SETUP#sudden-death-segment",
                                     "UNRESOLVED_PLAY_AS_POKEMON_SETUP#setup-placement"}, {"players"}),
    "PC-CHECK-SIDE-ORDER": (1, {"UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER", "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER"}, {"order"}),
    "PC-COIN-COUNT-SHORT": (1, {"UNRESOLVED_DRY_UP_WATER_ENERGY_SHORT", "UNRESOLVED_THOUGHT_WAVE_MACHINE_ENERGY_SHORT"},
                            {"element", "heads", "available", "processed", "source", "player", "target_owner", "target"}),
    "PC-CHECK-KO-POINT": (1, {"UNRESOLVED_POKEMON_CHECK_MID_KNOCKOUT"}, {"pokemon_ids"}),
}
# v0.145（docs/poison-mist-play-po-v0.145.md）: PO の続行規約の記録（規約 → (版, 場面, 項目)）。量の確かめは v145_poison_problems（log_problems の中）、記録の場所は s2a_problems
PO_RULES = {
    "PC-POISON-AMOUNT-ORDER": (1, {"UNRESOLVED_POISON_CHANGE_ORDER"}, {"pokemon_id", "amount", "poison_mists"}),
    "PC-POISON-MIST-TARGETS": (1, {"UNRESOLVED_POISON_MIST_EARLIER_POISON"}, {"pokemon_id", "amount", "poison_mists"}),
    "PC-POISON-MIST-SOURCE-LEFT": (1, {"UNRESOLVED_POISON_MIST_SOURCE#source-left"}, {"pokemon_id", "amount", "ended_mists"}),
}
# v0.195（docs/play-convention-tr4-v0.195.md）: エネルギー回収の 0 枚の答えの続行規約の記録（規約 → (版, 場面, 項目)）。エネルギー回収の版の一覧も監査が独立に持つ
TR4_RULES = {
    "PC-ENERGY-RETRIEVAL-ZERO": (1, {"UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE"}, {"player", "available"}),
}
TR4_ENERGY_RETRIEVAL_CARDS = frozenset({"PMCG1-076", "GD1-014", "GD4-014", "GD6-014", "QSG-047"})
TR4_NOT_PLAIN_USE = frozenset({"chaos_check", "chaos_answered", "trainer_reaction_answered"})
# v0.196（docs/play-convention-tr6-v0.196.md）: エナジーへんかんの 0 枚の答えの続行規約の記録（規約 → (版, 場面, 項目)）。エナジーへんかんのワザ（カード#ワザの位置）の一覧も監査が独立に持つ
TR6_RULES = {
    "PC-ENERGY-CONVERSION-ZERO": (1, {"UNRESOLVED_RECOVER_ZERO_ENERGY"}, {"player", "available"}),
}
TR6_ENERGY_CONVERSION_EFFECTS = frozenset({"PMCG3-029#1"})
# v0.197（docs/play-convention-tr7-v0.197.md）: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約の記録（規約 → (版, 場面, 項目)）と、記録の要素
TR7_RULES = {
    "PC-T19B-NULLIFIED-STATUS-COIN": (1, {"UNRESOLVED_EVADED_EFFECT_COIN"}, {"player", "target_owner", "pokemon_id", "element"}),
}
TR7_STATUS_ELEMENTS = frozenset({"confusion", "poison", "paralysis"})
# v0.198（docs/play-convention-tr8-v0.198.md）: ラッキースタジアムの別の個体の同じ番の使用の続行規約の記録（規約 → (版, 場面, 項目)）
TR8_RULES = {
    "PC-LUCKY-STADIUM-REPLACEMENT": (1, {"UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT#lucky-once-stated-replacement"}, {"player", "card", "used_cards"}),
}
# v0.256（docs/play-convention-tr9-v0.256.md）: 山札の上から決まった枚数をトラッシュする効果で山札が足りないときの続行規約の記録（規約 → (版, 場面, 項目)）と、
# すぐあとの山札のトラッシュの出来事の種類
TR9_RULES = {
    "PC-DISCARD-DECK-SHORT": (1, {"UNRESOLVED_DISCARD_DECK_SHORT"}, {"player", "target_owner", "source", "required", "available", "processed"}),
}
TR9_MILL_KINDS = frozenset({"deck_top_to_discard", "power_discard_deck", "discard_from_deck"})
# v0.257（docs/play-convention-tr10-v0.257.md）: 決まった数に選べるものが足りないときの続行規約の記録（規約 → (版, 場面, 項目)）
TR10_GROUPED_KINDS = frozenset({"hand_to_deck", "trainer_discard_energy", "recover_energy"})  # すぐあとの出来事が、処理したカードをまとめて書く種類
TR10_RULES = {
    "PC-STATED-CARDS-SHORT": (1, {"UNRESOLVED_STATED_CARDS_SHORT#public-counts", "UNRESOLVED_STATED_CARDS_SHORT#deck-contents"},
                              {"player", "target_owner", "source", "required", "available", "processed"}),
}
# v0.258（docs/play-convention-tr11-v0.258.md）: 「最大 N」「好きなだけ」で 0 を選べる続行規約の記録（規約 → (版, 場面, 項目)）
TR11_RULES = {
    "PC-UP-TO-ZERO-CHOICE": (1, {"UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE", "UNRESOLVED_DISCARD_ANY_NUMBER_ZERO", "UNRESOLVED_ATTACH_FROM_DISCARD_ZERO",
                                 "UNRESOLVED_DISCARD_UP_TO_ZERO", "UNRESOLVED_HEAL_UP_TO_ZERO", "UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE",
                                 "UNRESOLVED_POKEDEX_UP_TO_ZERO", "UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE", "UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE",
                                 "UNRESOLVED_TRAINER_UP_TO_ZERO_CHOICE"}, {"player", "available"}),
}
# 0 を選んだ記録のすぐあとに来てはいけない出来事（選んだカード・ポケモンを処理した出来事。0 を選んだのに処理していれば、記録と処理が合わない）
TR11_PROCESSING_KINDS = frozenset({"discard_energy", "attach_energy_from_discard", "attach_energy_from_deck", "attach_energy_from_hand", "discard_from_hand",
                                   "retrieve_energy", "retrieve_trainer", "hand_to_deck", "attack_heal", "look_at_deck_top", "evolve", "return_to_hand"})
# v0.259（docs/play-convention-tr12-v0.259.md）: 特殊能力で選ぶカードが 0 枚になるとき（PW3）の続行規約の記録（規約 → (版, 場面, 項目)）
TR12_RULES = {
    "PC-POWER-ZERO-CARDS": (1, {"UNRESOLVED_POWER_ZERO_CARDS"}, {"player", "pokemon_id", "available"}),
}
# 0 枚の記録のすぐあとに来てはいけない出来事（選んだカードを処理した出来事）
TR12_PROCESSING_KINDS = frozenset({"move_energy", "bench_from_deck", "power_attach_from_deck", "reveal_from_deck", "search_deck"})
# v0.260（docs/play-convention-tr13-v0.260.md）: ［でんせつのからだ］のポケモンを対象にするトレーナー（LB1）の続行規約の記録（規約 → (版, 場面, 項目)）
TR13_RULES = {
    "PC-LEGEND-BODY-TRAINER-TARGET": (1, {"UNRESOLVED_LEGEND_BODY_TRAINER_TARGET"}, {"player", "pokemon_id", "card"}),
}
# v0.261（docs/play-convention-tr14-v0.261.md）: ワザの効果でバトル場のポケモンをもどすときのきぜつの順番（RD9）の続行規約の記録（規約 → (版, 場面, 項目)）
TR14_RULES = {
    "PC-LEAVE-KNOCKOUT-ORDER": (1, {"UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT"}, {"player", "source", "target_owner", "pokemon_id", "pokemon_ids"}),
}
# v0.262（docs/play-convention-tr15-v0.262.md）: 無色がまざるワザの多いエネルギーの数え方（HC4）の続行規約の記録（規約 → (版, 場面, 項目)）
TR15_RULES = {
    "PC-EXTRA-ENERGY-COLORLESS": (1, {"UNRESOLVED_EXTRA_ENERGY_COLORLESS"}, {"player", "source", "pokemon_id", "amount"}),
}
# v0.263（docs/play-convention-tr16-v0.263.md）: こんらんの 20 ダメージをワザによるダメージとして扱う（A11）続行規約の記録（規約 → (版, 場面, 項目)）
TR16_RULES = {
    "PC-CONFUSION-DAMAGE-AS-ATTACK": (1, {"UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS"}, {"player", "source", "pokemon_id", "amount"}),
}
# v0.264（docs/play-convention-tr17-v0.264.md）: 色マーカーののっていないポケモンを選んだ「ハイパーテクスチャー」（HX1）の続行規約の記録（規約 → (版, 場面, 項目)）
TR17_RULES = {
    "PC-HYPER-TEXTURE-UNMARKED": (1, {"UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET"}, {"player", "source", "target_owner", "pokemon_id"}),
}
# v0.265（docs/play-convention-tr18-v0.265.md）: 「相手のポケモンにのっているダメージカウンター」を相手の対戦ポケモンだけで数える（CD4）続行規約の記録（規約 → (版, 場面, 項目)）
TR18_RULES = {
    "PC-OPPONENT-POKEMON-COUNTERS-ACTIVE": (1, {"UNRESOLVED_OPPONENT_POKEMON_COUNTERS"}, {"player", "source", "pokemon_id", "amount"}),
}
# v0.266（docs/play-convention-tr19-v0.266.md）: 「オウムがえし」で出すワザに必要なエネルギーを求めない（MM2）続行規約の記録（規約 → (版, 場面, 項目)）
TR19_RULES = {
    "PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED": (1, {"UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS"}, {"player", "source", "pokemon_id"}),
}
# v0.267（docs/play-convention-tr20-v0.267.md）: 説明が弱点・抵抗力について書いていない控えへのダメージに弱点・抵抗力を計算しない（JS1）続行規約の記録（規約 → (版, 場面, 項目)）
TR20_RULES = {
    "PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED": (1, {"UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE"}, {"player", "source", "pokemon_ids"}),
}
# v0.268（docs/play-convention-tr21-v0.268.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決めるこの要素のコインを説明どおり投げる（HC3）続行規約の記録（規約 → (版, 場面, 項目)）
TR21_RULES = {
    "PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED": (1, {"UNRESOLVED_PREVENTED_EFFECT_COIN"}, {"player", "source", "target_owner", "pokemon_id"}),
}
# v0.269（docs/play-convention-tr22-v0.269.md）: ダメージを受けないポケモンへのダメージの量だけを決めるコインを説明どおり投げる（v0.4b）続行規約の記録（規約 → (版, 場面, 項目)）
TR22_RULES = {
    "PC-PREVENTED-COIN-DAMAGE-FLIPPED": (1, {"UNRESOLVED_PREVENTED_COIN_DAMAGE"}, {"player", "source", "pokemon_ids"}),
}
# v0.270（docs/play-convention-tr23-v0.270.md）: 「とうめい」で受けないと決まったあとの効果を決めるコインを説明どおり投げる（T19b）続行規約の記録（規約 → (版, 場面, 項目)）
TR23_RULES = {
    "PC-EVADED-EFFECT-COIN-FLIPPED": (1, {"UNRESOLVED_EVADED_EFFECT_COIN"}, {"player", "target_owner", "pokemon_id", "element"}),
}
TR23_ELEMENTS = frozenset({"confusion", "poison", "paralysis", "sleep", "retreat_lock"})
# v0.271（docs/play-convention-tr24-v0.271.md）: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザで何もしない（PG1）続行規約の記録（規約 → (版, 場面, 項目)）
TR24_RULES = {
    "PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED": (1, {"UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE"}, {"player", "source", "target_owner", "pokemon_id", "element"}),
}
TR24_EFFECTS = {"weakness": "weakness_change", "resistance": "resistance_change"}  # かえるもの → 与えないはずの持続する効果の種類
# v0.272（docs/play-convention-tr25-v0.272.md）: 同じ力（［わるいはどう］）が 2 匹以上ではたらきうるときに 1 つだけはたらく（DF1）続行規約の記録（規約 → (版, 場面, 項目)）
TR25_RULES = {
    "PC-SELF-EXCLUDING-POWER-ONE-WORKS": (1, {"UNRESOLVED_SELF_EXCLUDING_POWER_COPIES"}, {"player", "source", "pokemon_ids", "pokemon_id"}),
}
# v0.273（docs/play-convention-tr26-v0.273.md）: ワザの処理が終わって変身がもどったポケモンのきぜつを、そのワザのきぜつといっしょに判定する（TK1）続行規約の記録
TR26_RULES = {
    "PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER": (1, {"UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING"}, {"player", "source", "pokemon_id", "target_owner"}),
}
# v0.274（docs/play-convention-tr27-v0.274.md）: 「ダメージを与えた後、…」の効果を、ダメージを与えなかったときも与える（Z23）続行規約の記録
TR27_RULES = {
    "PC-EFFECT-AFTER-NO-DAMAGE-APPLIES": (1, {"UNRESOLVED_EFFECT_AFTER_NO_DAMAGE"}, {"player", "source", "pokemon_id", "target_owner", "element"}),
}
TR27_ELEMENTS = frozenset({"poison", "sleep", "paralysis", "confusion", "forced_switch", "self_switch", "return_in_play_to_deck"})
# v0.275（docs/play-convention-tr28-v0.275.md）: ［へんしん］のメタモンについている基本エネルギーカードを、数える・トラッシュするときもどの色としても扱う（TE1）続行規約の記録
TR28_RULES = {
    "PC-TRANSFORM-ENERGY-ANY-COLOR": (1, {"UNRESOLVED_TRANSFORM_ENERGY_COUNT"}, {"player", "source", "pokemon_id", "target_owner", "element", "energy_type"}),
}
TR28_ELEMENTS = frozenset({"extra_energy_damage", "discard_own_energy"})
TR28_COLORS = frozenset({"grass", "fire", "water", "lightning", "psychic", "fighting"})  # 色の範囲のどの読み方（8 色・6 色）にも入っている色
# v0.276（docs/play-convention-tr29-v0.276.md）: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないときにコインを投げて結果を使わない（DR13）続行規約の記録
TR29_RULES = {
    "PC-ENERGY-DRAIN-NO-ENERGY-COIN": (1, {"UNRESOLVED_ENERGY_DRAIN_NO_ENERGY"}, {"player", "source", "pokemon_id", "target_owner", "target"}),
}
# v0.277（docs/play-convention-tr30-v0.277.md）: ワザの効果でトラッシュする悪エネルギーの「+10」をそのワザのダメージに当てはめる（DK1）続行規約の記録
TR30_RULES = {
    "PC-DISCARDED-ENERGY-BONUS-APPLIES": (1, {"UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS"}, {"player", "source", "pokemon_id", "target", "card", "amount"}),
}
# v0.278（docs/play-convention-tr31-v0.278.md）: 受けたダメージと効果を与えるワザ（オニスズメの「オウムがえし」）の続行規約 2 件（OM1・OM2）の記録
TR31_RULES = {
    "PC-MIRROR-MOVE-REFLECT-ONCE": (1, {"UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT"}, {"player", "source", "pokemon_id", "element"}),
    "PC-MIRROR-MOVE-ATTACK-ONLY": (1, {"UNRESOLVED_MIRROR_MOVE_NON_ATTACK"}, {"player", "source", "pokemon_id"}),
}
# v0.281（docs/play-convention-tr32-v0.281.md）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたときにコインを投げて結果を使わない（DP1 の 1 つの経路）続行規約の記録
TR32_RULES = {
    "PC-DARK-PULSE-VOIDED-COIN-FLIPPED": (1, {"UNRESOLVED_DARK_PULSE_TIMING"}, {"player", "source", "pokemon_id", "target_owner", "target"}),
}
# v0.282（docs/play-convention-tr33-v0.282.md）: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を、写したポケモンが持つ続行規約の記録
TR33_RULES = {
    "PC-COPIED-SELF-ATTACK-LOCK-HELD": (1, {"UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK"}, {"player", "source", "pokemon_id", "copied"}),
}
# v0.283（docs/play-convention-tr34-v0.283.md）: 1 つのワザで 2 匹以上の「とうめい」のコインを、バトル場 → ベンチの並びの順に投げる続行規約（T27）の記録
TR34_RULES = {
    "PC-TRANSPARENCY-COIN-BOARD-ORDER": (1, {"UNRESOLVED_TRANSPARENCY_COIN_ORDER"}, {"player", "source", "target_owner", "target", "pokemon_ids"}),
}
# v0.284（docs/play-convention-tr35-v0.284.md）: きぜつしたときに使える特殊能力（ふしちょう）の候補が 2 つ以上あるとき、持ち主が順番を選ぶ続行規約（P32）の記録
TR35_RULES = {
    "PC-POST-KNOCKOUT-POWERS-OWNER-ORDER": (1, {"UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER"}, {"player", "cards"}),
}
# v0.285（docs/play-convention-tr36-v0.285.md）: 1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主が順番を選ぶ続行規約（C34・C35）の記録
TR36_RULES = {
    "PC-DAMAGE-TRIGGERS-OWNER-ORDER": (1, {"UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS"}, {"player", "source", "pokemon_ids"}),
}
# v0.287（docs/play-convention-tr38-v0.287.md）: 「いしなだれ」で相手の対戦ポケモンも選べ、別のダメージとして受ける続行規約（TR38）
TR38_RULES = {
    "PC-CHOSEN-ACTIVE-EXTRA-DAMAGE": (1, {"UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE"}, {"player", "source", "pokemon_id"}),
}
# v0.289（docs/play-convention-tr39-v0.289.md）: こんらん状態のポケモンが手順 4 でワザを失敗したら、こんらんのコインは投げない続行規約（TR39）
TR39_RULES = {
    "PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN": (1, {"UNRESOLVED_ATTACK_CHECK_CONFUSION"}, {"player", "source", "pokemon_id"}),
}
# v0.290（docs/play-convention-tr40-v0.290.md）: 時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザで、はがすのをワザの効果として扱う続行規約（TR40）
TR40_RULES = {
    "PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT": (1, {"UNRESOLVED_DISCARD_ENERGY_TIMING"}, {"player", "source", "pokemon_id"}),
}
# v0.291（docs/play-convention-tr41-v0.291.md）: 変わり身の術の入れ替えを、ワザの要素より先に投げるコインの前に聞く続行規約（TR41）
TR41_RULES = {
    "PC-NINJA-TRICK-BEFORE-ATTACK-COINS": (1, {"UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER"}, {"player", "source", "pokemon_id"}),
}
# v0.292（docs/play-convention-tr42-v0.292.md）: 変わり身の術がついたポケモンを山札・手札にもどすとき、変わり身の術もいっしょにもどす続行規約（TR42）
TR42_RULES = {
    "PC-NINJA-TRICK-RETURNS-WITH-POKEMON": (1, {"UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON"}, {"player", "pokemon_id", "cards"}),
}
# v0.293（docs/play-convention-tr43-v0.293.md）: フラッシュでおもてにした山札のカードを見えないまま手札へ移すとき、相手にも見えるものとして進める続行規約（TR43）
TR43_RULES = {
    "PC-FACE-UP-DECK-TAKE-SHOWN": (1, {"UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#draw", "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#decision-halt",
                                       "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE#quiz-precheck"}, {"player", "cards"}),
}
# v0.294（docs/play-convention-tr44-v0.294.md）: きあいのハチマキのコインを、相手のワザのダメージで残りHPがなくなった時点で投げる続行規約（TR44）
TR44_RULES = {
    "PC-FOCUS-BAND-COIN-AT-HP-ZERO": (1, {"UNRESOLVED_FOCUS_BAND_TIMING"}, {"player", "pokemon_id"}),
}
FOCUS_BAND_CARDS = frozenset({"neo1-088"})  # きあいのハチマキ（印刷の文面から。エンジンの登録を読まない）
# v0.295（docs/play-convention-tr45-v0.295.md）: ［ときわたり］のコインを、相手のワザのダメージで残りHPがなくなった時点で投げる続行規約（TR45）
TR45_RULES = {
    "PC-TIME-TRAVEL-COIN-AT-HP-ZERO": (1, {"UNRESOLVED_TIME_TRAVEL_TIMING"}, {"player", "pokemon_id"}),
}
# v0.323（docs/play-convention-tr46-v0.323.md）: 写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつは、相手のきぜつと同時に判定する。きぜつのあとの交代で出して変身したポケモンのきぜつは、出したすぐあとに判定する続行規約（TR46）
TR46_RULES = {
    "PC-TRANSFORM-CHANGE-KNOCKOUT": (1, {"UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING"}, {"player", "source", "pokemon_id", "target_owner", "element"}),
}
# v0.324（docs/play-convention-tr47-v0.324.md）: 「やみのはどう」・「モクモク」の効果の間に場に出た・進化したポケモンの特殊能力も止まる続行規約（TR47）
TR47_RULES = {
    "PC-FIELD-SUPPRESSION-NEW-POKEMON": (1, {"UNRESOLVED_DARK_WAVE_NEW_POKEMON"}, {"player", "card", "element"}),
}
NINJA_TRICK_CARDS = frozenset({"PMCG6-083"})  # キョウ秘伝,変わり身の術（バトル場をはなれた時にトラッシュするトレーナー。印刷の文面から。エンジンの登録を読まない）
S2A_PLAY_AS_CARDS = frozenset({"PMCG1-091", "PMCG3-046"})  # ピッピ人形・なにかの化石（ポケモンとして場に出せるトレーナー）
S2A_SHORT_ELEMENTS = {"UNRESOLVED_DRY_UP_WATER_ENERGY_SHORT": "discard_water_energy_cards", "UNRESOLVED_THOUGHT_WAVE_MACHINE_ENERGY_SHORT": "return_energy_cards_to_hand"}


def _attack_end_revert(e: dict) -> bool:
    """v0.273・v0.323: ワザの処理の終わりに変身がもどったポケモンの規約の記録（TR26 の規約と、TR46 の規約の element を書かない記録）か。"""
    return e["kind"] == "convention_applied" and (e.get("convention") in TR26_RULES or e.get("convention") in TR46_RULES and "element" not in e)


def tr9_mill_count(prior, e, required):
    """v0.256: 山札の上からトラッシュするはずの枚数。すぐ前の出来事が、この山札（``e`` の player）の不足の規約の記録で、必要な数が ``required`` なら、その記録の処理した数（あるだけ）。
    なければ ``required``（v0.255 までと同じ）。記録そのものの形・場所は ``s2a_problems`` が確かめる。"""
    if prior is not None and prior.get("kind") == "convention_applied" and prior.get("convention") in TR9_RULES and prior.get("required") == required \
            and prior.get("target_owner") == e.get("player"):
        return prior.get("processed")
    return required


def _s2a_short_count(window: list[dict], heads: int | None, element: str, problems: list[str], turn) -> int | None:
    """v0.143: ドライアップ・怪電波マシーンの窓で、処理するはずの数。PC-COIN-COUNT-SHORT の記録があれば、その記録が最後の「おもて」の数 H と、処理できる数 N < H を書き、処理した数が N
    （min(H, N)）であることを確かめて N。記録がなければ H（v0.127 と同じ）。"""
    applied = [w for w in window if w["kind"] == "convention_applied" and w.get("convention") == "PC-COIN-COUNT-SHORT"]
    if not applied:
        return heads
    if len(applied) > 1:
        problems.append(f"{turn} 番の 1 回の使用に、枚数の不足の規約の記録が {len(applied)} つある")
    a = applied[0]
    if a.get("element") != element or a.get("heads") != heads or not (type(a.get("available")) is int and 0 <= a["available"] < (heads or 0)) \
            or a.get("processed") != a.get("available"):
        problems.append(f"{turn} 番の枚数の不足の規約の記録 {dict(a)!r} が、要素 {element}・最後の「おもて」の数 {heads} より少ない対象の数を、あるだけ処理した記録ではない")
    return a.get("processed")


def _s2a_rounds(players: list[int]) -> tuple[list[tuple[int, ...]], str | None]:
    """v0.143: 準備の切り直しのログ（``mulligan`` のプレイヤーの並び）を回に分ける。両方の回は (0, 1) の 2 つ続き（配る順）で、片方だけの回のあとは同じ 1 人だけが続く。"""
    rounds: list[tuple[int, ...]] = []
    i = 0
    while i < len(players):
        if not any(len(r) == 1 for r in rounds) and players[i:i + 2] == [0, 1]:
            rounds.append((0, 1))
            i += 2
            continue
        if any(len(r) == 1 and r[0] != players[i] for r in rounds):
            return rounds, f"片方だけの回のあとに、別のプレイヤーの切り直し {players}"
        rounds.append((players[i],))
        i += 1
    return rounds, None


def _s2a_basic(state, uid: int) -> bool:
    definition = state.printed_def(uid)
    return definition.category == "pokemon" and definition.is_baby_or_basic_pokemon


def s2a_problems(state) -> list[str]:
    """v0.143（docs/play-policy-s2a-v0.143.md 6 章）: 続行規約を当てた記録（``convention_applied``）を、ログから組み立てて照らす（エンジンの記録・登録を信じない）。

    - どの記録も、状態の規約集合の規約で、監査の表の規約・版・場面・項目だけ（秘密の情報の項目がない）
    - 準備（区間ごと）: 切り直しを回に分け、片方だけの回の数 m・両方の回の数 k を数える。k ≥ 1・m ≥ 1 なら、切り直しの補償の規約の記録がちょうど 1 つ（k・m・補償を受けるプレイヤー）
      あるか、その区間が UNRESOLVED_MULLIGAN_COMPENSATION で止まっている。補償の引く権利（``mulligan_draw``）は補償を受けるプレイヤーだけで m 回まで（準備を終えたら m 回）。
      化石・人形（監査の一覧）があり、たね・ベイビィのない手札の切り直しの前には、化石・人形の規約の記録（そのプレイヤーを含む）がある。逆に、その記録のあとの切り直しの手札は
      そうした手札。最初のポケモンに化石・人形はない
    - ポケモンチェック（``pokemon_check`` から次の番の始まりまで）: 両方のプレイヤーのくろこげマーカーのコイン・両方のねむりのコインの前に、両側のコインの規約の記録（順番は番を
      終えたプレイヤー → 相手）があり、コインはその順。片方だけなら記録がない。きぜつ判定の規約の記録は、1 の処理のあとでダメージの前にあり、書いたポケモンはそのチェックの中で
      きぜつする
    - 枚数の不足の規約は ``v127_problems`` が窓の中で確かめる（あるだけ処理した数）。ここでは記録の場所（ワザ・トレーナーの使用の中）だけ"""
    problems: list[str] = []
    identity = getattr(state, "conventions", None)
    members = {(m, v) for m, v, _ in getattr(identity, "members", ())}
    logs = [list(r.log) for r in getattr(state, "segments", ())] + [list(state.log)]
    halts = [getattr(r.result, "halt_code", None) if hasattr(r, "result") else None for r in getattr(state, "segments", ())] + [state.halt.code if state.halt else None]
    for index, log in enumerate(logs):
        where = "最初の対戦" if index == 0 else f"延長戦の区間 {index}"
        case = "initial-setup" if index == 0 else "sudden-death-segment"
        # 1. 記録の形
        for e in log:
            if e["kind"] != "convention_applied":
                continue
            rule = (S2A_RULES.get(e.get("convention")) or PO_RULES.get(e.get("convention")) or TR4_RULES.get(e.get("convention"))
                    or TR6_RULES.get(e.get("convention")) or TR7_RULES.get(e.get("convention"))
                    or TR8_RULES.get(e.get("convention")) or TR9_RULES.get(e.get("convention"))
                    or TR10_RULES.get(e.get("convention")) or TR11_RULES.get(e.get("convention"))
                    or TR12_RULES.get(e.get("convention"))
                    or TR13_RULES.get(e.get("convention")) or TR14_RULES.get(e.get("convention")) or TR15_RULES.get(e.get("convention"))
                    or TR16_RULES.get(e.get("convention")) or TR17_RULES.get(e.get("convention")) or TR18_RULES.get(e.get("convention")) or TR19_RULES.get(e.get("convention")) or TR20_RULES.get(e.get("convention")) or TR21_RULES.get(e.get("convention")) or TR22_RULES.get(e.get("convention")) or TR23_RULES.get(e.get("convention")) or TR24_RULES.get(e.get("convention")) or TR25_RULES.get(e.get("convention")) or TR26_RULES.get(e.get("convention")) or TR27_RULES.get(e.get("convention")) or TR28_RULES.get(e.get("convention")) or TR29_RULES.get(e.get("convention")) or TR30_RULES.get(e.get("convention")) or TR31_RULES.get(e.get("convention")) or TR32_RULES.get(e.get("convention")) or TR33_RULES.get(e.get("convention")) or TR34_RULES.get(e.get("convention")) or TR35_RULES.get(e.get("convention")) or TR36_RULES.get(e.get("convention")) or TR38_RULES.get(e.get("convention")) or TR39_RULES.get(e.get("convention")) or TR40_RULES.get(e.get("convention")) or TR41_RULES.get(e.get("convention")) or TR42_RULES.get(e.get("convention")) or TR43_RULES.get(e.get("convention")) or TR44_RULES.get(e.get("convention")) or TR45_RULES.get(e.get("convention")) or TR46_RULES.get(e.get("convention")) or TR47_RULES.get(e.get("convention")))  # v0.295: TR45。v0.294: TR44。v0.293: TR43。v0.267: TR20。v0.266: TR19。v0.265: TR18。v0.264: TR17。v0.263: TR16。v0.261: TR14。v0.262: TR15。v0.145: PO・v0.195〜v0.198: TR4・TR6・TR7・TR8・v0.256: TR9・v0.257: TR10・v0.258: TR11・v0.259: TR12・v0.260: TR13 の規約
            if rule is None or e.get("version") != rule[0] or (e.get("convention"), e.get("version")) not in members:
                problems.append(f"{where} の {e['turn']} 番の規約の記録 {e.get('convention')}@{e.get('version')} が、状態の規約集合の S2a・PO・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・TR25・TR26・TR27・TR28・TR29・TR30・TR31・TR32・TR33・TR34・TR35・TR36・TR38・TR39・TR40・TR41・TR42・TR43・TR44・TR45・TR46・TR47 の規約ではない")
                continue
            if e.get("scene") not in rule[1] or e.get("code") != str(e.get("scene")).split("#")[0]:
                problems.append(f"{where} の {e['turn']} 番の規約の記録の場面 {e.get('scene')}・コード {e.get('code')} が、規約 {e['convention']} の場面ではない")
            extra = set(e) - {"kind", "turn", "convention", "version", "scene", "code"} - rule[2]
            if extra:
                problems.append(f"{where} の {e['turn']} 番の規約の記録に、決めていない項目 {sorted(extra)} がある（秘密の情報を書かない）")
            if "#" in str(e.get("scene")) and e.get("convention") not in PO_RULES and e.get("convention") not in TR8_RULES and e.get("convention") not in TR10_RULES \
                    and e.get("convention") not in TR43_RULES \
                    and not str(e["scene"]).endswith(("#" + case, "#setup-placement")):  # v0.198: TR8・v0.257: TR10・v0.293: TR43 の事例は区間の事例ではない（RS1・FC1・FU3 の事例）
                problems.append(f"{where} の規約の記録の場面 {e['scene']} が、この区間の事例 {case} ではない")
        # 2. 準備
        placed = next((i for i, e in enumerate(log) if e["kind"] == "place_starting_pokemon"), len(log))
        setup = log[:placed]
        mulligans = [e for e in setup if e["kind"] == "mulligan"]
        rounds, error = _s2a_rounds([e["player"] for e in mulligans])
        if error:
            problems.append(f"{where} の切り直しの並び: {error}")
        both, single = sum(1 for r in rounds if len(r) == 2), [r[0] for r in rounds if len(r) == 1]
        counted = [(i, e) for i, e in enumerate(log) if e["kind"] == "convention_applied" and e.get("convention") == "PC-SETUP-MULLIGAN-COUNT"]
        last_mulligan = max((i for i, e in enumerate(setup) if e["kind"] == "mulligan"), default=-1)
        if both and single:
            halted = halts[index] == "UNRESOLVED_MULLIGAN_COMPENSATION" and not counted
            if not halted and ([(c.get("rounds_both"), c.get("rounds_single"), c.get("player")) for _, c in counted] != [(both, len(single), 1 - single[0])]
                               or not last_mulligan < counted[0][0] < placed):
                problems.append(f"{where} の切り直し（両方 {both} 回 → 片方だけ {len(single)} 回）に、補償の規約の記録がちょうど 1 つ・切り直しのあとにない {[dict(c) for _, c in counted]}")
        elif counted:
            problems.append(f"{where} の切り直し（両方 {both} 回・片方だけ {len(single)} 回）に、補償の規約の記録がある（両方 → 片方の並びだけ）")
        draws = [e for e in log if e["kind"] == "mulligan_draw"]
        receiver = 1 - single[0] if single else None
        if any(d["player"] != receiver for d in draws) or len(draws) > len(single)                 or (any(e["kind"] == "janken" for e in log) and not (both and single and not counted) and len(draws) != len(single)):
            problems.append(f"{where} の補償の引く権利 {[(d['player'], d['count']) for d in draws]} が、片方だけの回 {len(single)} 回の相手 {receiver} のものではない")
        # 化石・人形の規約の記録は、その回の切り直しの直前（記録の位置 → 次の記録までの切り直しが、その回の切り直し）。位置で数える（同じ中身の記録を取り違えない）
        covered: dict[int, bool] = {}
        pending: set[int] = set()
        for i, e in enumerate(setup):
            if e["kind"] == "convention_applied" and e.get("convention") == "PC-SETUP-PLAY-AS-POKEMON":
                if pending:
                    problems.append(f"{where} の化石・人形の規約の記録 {sorted(pending)} のあとに、そのプレイヤーの切り直しがない")
                pending = set(e.get("players", ()))
            elif e["kind"] == "mulligan":
                covered[i] = e["player"] in pending
                pending.discard(e["player"])
        if pending:
            problems.append(f"{where} の化石・人形の規約の記録 {sorted(pending)} のあとに、そのプレイヤーの切り直しがない")
        for i, e in enumerate(setup):
            if e["kind"] != "mulligan":
                continue
            hand = list(e["revealed_hand"])
            fossil = any(state.cards[uid].card_id in S2A_PLAY_AS_CARDS for uid in hand)
            if any(_s2a_basic(state, uid) for uid in hand):
                problems.append(f"{where} の切り直しで見せた手札（プレイヤー {e['player']}）に、たね・ベイビィがある")
            if fossil and not covered[i]:
                problems.append(f"{where} の化石・人形のある手札の切り直し（プレイヤー {e['player']}）の前に、化石・人形の規約の記録がない")
            if covered[i] and not fossil:
                problems.append(f"{where} の化石・人形の規約の記録のあとの切り直し（プレイヤー {e['player']}）の手札に、化石・人形がない")
        for e in log:
            if e["kind"] == "place_starting_pokemon" and any(state.cards[uid].card_id in S2A_PLAY_AS_CARDS for uid in (e["active"], *e["bench"])):
                problems.append(f"{where} の最初のポケモンに、化石・人形 {e['active']}・{e['bench']} がある")
        # 3. ポケモンチェック
        turn_player = None
        windows: list[tuple[int, list[dict]]] = []
        current = None
        for e in log:
            if e["kind"] in ("turn_start", "turn_end"):
                turn_player = e["player"]  # ポケモンチェックの直前の番を終えたプレイヤー（turn_end。盤面を直接作った状態のログにも残る）
                current = None
            elif e["kind"] == "pokemon_check":
                current = (turn_player, [])
                windows.append(current)
            elif current is not None:
                current[1].append(e)
        inside = {id(x) for _, w in windows for x in w}
        for e in log:
            if e["kind"] == "convention_applied" and e.get("convention") in ("PC-CHECK-SIDE-ORDER", "PC-CHECK-KO-POINT") and id(e) not in inside:
                problems.append(f"{where} の {e['turn']} 番のポケモンチェックの規約の記録が、ポケモンチェックの中にない")
        for player, window in windows:
            order = (player, 1 - player) if player is not None else None
            for kind, effect, code in (("char_check", "char", "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER"), ("sleep_check", "sleep", "UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER")):
                checks = [x for x in window if x["kind"] == kind]
                owners = [x["player"] for x in checks]
                marks = [(k, x) for k, x in enumerate(window) if x["kind"] == "convention_applied" and x.get("scene") == code]
                first_coin = next((k for k, x in enumerate(window) if x["kind"] == "coin_flip" and x.get("source") == "pokemon_check" and x.get("effect") == effect), None)
                if len(set(owners)) > 1:
                    if len(marks) != 1 or tuple(marks[0][1].get("order", ())) != order or first_coin is None or marks[0][0] > first_coin:
                        problems.append(f"{where} の両方のプレイヤーの {kind} の前に、番を終えたプレイヤーからの規約の記録がない {[dict(m) for _, m in marks]}")
                    if owners != sorted(owners, key=lambda o: order.index(o)):
                        problems.append(f"{where} の両方のプレイヤーの {kind} が、番を終えたプレイヤー → 相手の順ではない {owners}")
                elif marks:
                    problems.append(f"{where} の片方だけの {kind} に、両側のコインの規約の記録がある")
            for j, mark in ((k, x) for k, x in enumerate(window) if x["kind"] == "convention_applied" and x.get("convention") == "PC-CHECK-KO-POINT"):
                damage = [k for k, x in enumerate(window) if x["kind"] in ("darkness_energy_damage", "darkness_energy_counters", "char_damage", "poison_damage")]
                if any(k < j for k in damage) or any(x["kind"] == "char_check" for x in window[j:]):
                    problems.append(f"{where} の {mark['turn']} 番のきぜつ判定の規約の記録が、くろこげマーカーのコインのあと・ダメージの前にない")
                cards = {x["pokemon_id"]: x["pokemon"] for x in window if "pokemon_id" in x and "pokemon" in x}
                knocked = {x["pokemon"] for x in window if x["kind"] == "knock_out"}
                for pid in mark.get("pokemon_ids", ()):
                    if cards.get(pid) not in knocked:
                        problems.append(f"{where} の {mark['turn']} 番のきぜつ判定の規約の記録のポケモン {pid} が、そのポケモンチェックできぜつしていない")
        # 5. v0.145: PO の規約の記録は、ポケモンチェックの中の、同じポケモン・同じ量の poison_damage の直前（あいだは同じポケモンの PO の記録だけ）。同じ規約は 1 つ
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in PO_RULES:
                continue
            j = i
            while j < len(log) and log[j]["kind"] == "convention_applied" and log[j].get("convention") in PO_RULES and log[j].get("pokemon_id") == e.get("pokemon_id"):
                j += 1
            run = [x.get("convention") for x in log[i:j]]
            target = log[j] if j < len(log) else None
            if (target is None or target["kind"] != "poison_damage" or target.get("pokemon_id") != e.get("pokemon_id") or target.get("amount") != e.get("amount")
                    or id(e) not in inside or len(set(run)) != len(run)):
                problems.append(f"{where} の {e['turn']} 番のどくの量の規約の記録 {e.get('convention')}（ポケモン {e.get('pokemon_id')}）が、ポケモンチェックの中の同じポケモンの"
                                f"どくのダメージの直前にない")
        # 6. v0.195: エネルギー回収の 0 枚の規約の記録は、手札から使ったエネルギー回収（監査の一覧の版）の費用の discard_from_hand の直後で、すぐあとに同じカードの
        # discard_trainer がある（あいだに retrieve_energy・錯乱ジム・［ちえくらべ］・スタジアムの追加の条件の出来事がない）。記録のプレイヤーは使ったプレイヤー、available は 1 以上
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR4_RULES:
                continue
            start = max((k for k in range(i) if log[k]["kind"] == "play_trainer"), default=None)
            played = log[start] if start is not None else None
            between = log[start + 1:i] if start is not None else []
            after = log[i + 1] if i + 1 < len(log) else None
            if (played is None or state.cards[played["card"]].card_id not in TR4_ENERGY_RETRIEVAL_CARDS or "via" in played or "source_zone" in played
                    or played.get("player") != e.get("player") or [x["kind"] for x in between] != ["discard_from_hand"] or "stadium_card" in between[0]
                    or between[0].get("player") != e.get("player") or any(x["kind"] in TR4_NOT_PLAIN_USE for x in between)
                    or after is None or after["kind"] != "discard_trainer" or after.get("card") != played["card"] or after.get("player") != e.get("player")
                    or not isinstance(e.get("available"), int) or isinstance(e.get("available"), bool) or e["available"] < 1):
                problems.append(f"{where} の {e['turn']} 番のエネルギー回収の 0 枚の規約の記録が、手札から使ったエネルギー回収の費用のトラッシュと使い終えるあいだにない"
                                f"（プレイヤー {e.get('player')}・選べた数 {e.get('available')}）")
        # 7. v0.196: エナジーへんかんの 0 枚の規約の記録は、同じプレイヤーのワザ（attack）のあと・同じ番の中で、あいだに recover_energy がなく、すぐあとが同じプレイヤーの
        # エナジーへんかん（監査の一覧のワザ）の自分へのダメージ。available は 1 以上
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR6_RULES:
                continue
            start = max((k for k in range(i) if log[k]["kind"] == "attack"), default=None)
            between = log[start + 1:i] if start is not None else []
            after = log[i + 1] if i + 1 < len(log) else None
            if (start is None or log[start].get("player") != e.get("player") or log[start].get("turn") != e.get("turn")
                    or any(x["kind"] in ("recover_energy", "turn_end", "turn_start") for x in between)
                    or after is None or after["kind"] != "damage" or after.get("target") != "self" or after.get("player") != e.get("player")
                    or after.get("effect") not in TR6_ENERGY_CONVERSION_EFFECTS
                    or not isinstance(e.get("available"), int) or isinstance(e.get("available"), bool) or e["available"] < 1):
                problems.append(f"{where} の {e['turn']} 番のエナジーへんかんの 0 枚の規約の記録が、同じプレイヤーのワザとエナジーへんかんの自分へのダメージのあいだにない"
                                f"（プレイヤー {e.get('player')}・選べた数 {e.get('available')}）")
        # 8. v0.197: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインの規約の記録は、同じプレイヤーのワザ（attack）のあと・同じ番の中で、そのワザのダメージの要素の
        # 「とうめい」の「おもて」（evade_check・attack_evaded。受けたプレイヤーは target_owner・ポケモンは pokemon_id）のあと。すぐあとが同じプレイヤーのワザのコイン 1 枚（同じワザ）、
        # その「おもて」のすぐあとはその要素の受けない記録（attack_evaded）、「うら」なら特殊状態の記録がない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR7_RULES:
                continue
            start = max((k for k in range(i) if log[k]["kind"] == "attack"), default=None)
            between = log[start + 1:i] if start is not None else []
            coin = log[i + 1] if i + 1 < len(log) else None
            evade = next((x for x in between if x["kind"] == "evade_check"), None)
            effect = None if evade is None else evade.get("effect")
            evaded = [x for x in between if x["kind"] == "attack_evaded" and x.get("pokemon_id") == e.get("pokemon_id") and x.get("element") == "damage"]
            ok = (start is not None and log[start].get("player") == e.get("player") and log[start].get("turn") == e.get("turn")
                  and not any(x["kind"] in ("turn_end", "turn_start") for x in between)
                  and evade is not None and evade.get("result") == "heads" and evade.get("element") == "damage" and evade.get("player") == e.get("target_owner")
                  and evade.get("pokemon_id") == e.get("pokemon_id") and evade.get("attacker") == e.get("player") and len(evaded) == 1
                  and e.get("element") in TR7_STATUS_ELEMENTS and e.get("target_owner") == 1 - e.get("player")
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "attack" and coin.get("player") == e.get("player")
                  and coin.get("effect") == effect and coin.get("count") == 1)
            if ok:
                rest = log[i + 2] if i + 2 < len(log) else None
                if coin.get("result") == "heads":
                    ok = rest is not None and rest["kind"] == "attack_evaded" and rest.get("element") == e.get("element") and rest.get("pokemon_id") == e.get("pokemon_id")
                else:
                    ok = rest is None or rest["kind"] not in ("special_condition", "poison", "attack_evaded")
            if not ok:
                problems.append(f"{where} の {e['turn']} 番の「とうめい」のあとの特殊状態のワザのコインの規約の記録が、同じプレイヤーのワザの「とうめい」の「おもて」とワザのコインの"
                                f"あいだにない（プレイヤー {e.get('player')}・ポケモン {e.get('pokemon_id')}・要素 {e.get('element')}）")
        # 9. v0.198: ラッキースタジアムの別の個体の同じ番の使用の規約の記録は、同じプレイヤーの同じカードの stadium_used のすぐあと、すぐあとが使ったプレイヤーのスタジアムのコイン 1 枚。
        # カードは「自分の番ごとに1回」のラッキースタジアム（CoinDrawStadium・once_stated）で、used_cards は、この番の前の同じプレイヤーの同じ名前の別のカードの stadium_used の版
        # （card_id。記録の順。1 件以上・すべて同じ型）。uid は書かない
        from kyuura_engine.effects import CoinDrawStadium

        def _lucky_once(uid):
            entry = state.effects.trainer_entry(state.cards[uid].card_id) if uid in state.cards else None
            return entry is not None and isinstance(entry.effect, CoinDrawStadium) and entry.effect.once_stated

        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR8_RULES:
                continue
            used = log[i - 1] if i >= 1 else None
            coin = log[i + 1] if i + 1 < len(log) else None
            start = max((k for k in range(i) if log[k]["kind"] == "turn_start"), default=0)
            card = e.get("card")
            ok = (used is not None and used["kind"] == "stadium_used" and used.get("player") == e.get("player") and used.get("card") == card
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "stadium" and coin.get("player") == e.get("player")
                  and coin.get("count") == 1 and type(card) is int and _lucky_once(card))
            if ok:
                name = state.card_def(card).name_ja
                earlier = [x.get("card") for x in log[start:i - 1] if x["kind"] == "stadium_used" and x.get("player") == e.get("player")
                           and x.get("card") in state.cards and x.get("card") != card and state.card_def(x.get("card")).name_ja == name]
                ids = [state.cards[x].card_id for x in earlier]
                ok = (bool(earlier) and all(_lucky_once(x) for x in earlier) and list(e.get("used_cards") or ()) == ids
                      and all(isinstance(v, str) for v in e.get("used_cards") or ()) and not any(x.get("card") == card for x in log[start:i - 1] if x["kind"] == "stadium_used"
                                                                                                and x.get("player") == e.get("player")))
            if not ok:
                problems.append(f"{where} の {e['turn']} 番のラッキースタジアムの別の個体の使用の規約の記録が、同じプレイヤーのその個体の使用とスタジアムのコインのあいだにないか、"
                                f"この番の同じ名前の使用の版と合わない（プレイヤー {e.get('player')}・カード {card}・使った版 {e.get('used_cards')}）")
        # 10. v0.256: 山札の不足の規約の記録は、山札の上からトラッシュする出来事（deck_top_to_discard・power_discard_deck・discard_from_deck）のすぐ前。そのトラッシュは記録の
        # 山札の持ち主（target_owner）の山札で、枚数は処理した数（= 山札の枚数 < 必要な数）。発生元（source）は、トレーナーならそのカードの版、特殊能力・ワザならその出来事の
        # power・effect。使ったプレイヤー（player）は、トレーナーと自分の山札のワザ・［おたけび］なら山札の持ち主、相手の山札のワザなら attacker、［あばれんぼう］なら user
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR9_RULES:
                continue
            mill = log[i + 1] if i + 1 < len(log) else None
            counts = (e.get("required"), e.get("available"), e.get("processed"))
            ok = (mill is not None and mill["kind"] in TR9_MILL_KINDS and mill.get("player") == e.get("target_owner") and e.get("player") in (0, 1)
                  and all(type(v) is int for v in counts) and 0 <= counts[1] < counts[0] and counts[1] == counts[2] == len(mill.get("cards", ())))
            if ok and mill["kind"] == "deck_top_to_discard":
                source = state.cards[mill["trainer_card"]].card_id if "trainer_card" in mill and mill["trainer_card"] in state.cards else mill.get("power")
                ok = e.get("source") == source and e.get("player") == mill.get("player")
            elif ok and mill["kind"] == "power_discard_deck":
                ok = e.get("source") == mill.get("power") and e.get("player") == mill.get("user")
            elif ok:
                ok = e.get("source") == mill.get("effect") and e.get("player") == mill.get("attacker", mill.get("player"))
            if not ok:
                problems.append(f"{where} の {e['turn']} 番の山札の不足の規約の記録が、その山札の上から、あるだけ（処理した数）をトラッシュする出来事のすぐ前にない"
                                f"（プレイヤー {e.get('player')}・山札の持ち主 {e.get('target_owner')}・発生元 {e.get('source')}・必要 {counts[0]}・山札 {counts[1]}・処理 {counts[2]}）")
        # 12. v0.258: 「最大 N」「好きなだけ」で 0 を選べる規約の記録（TR11）。決めたプレイヤーと、選べたものの数（0 以上の整数）。すぐあとに、選んだカード・ポケモンを処理した
        # 出来事が来ない（0 を選んだ記録なので）。v0.259: 選べるものの数を決めるプレイヤーだけが見る決定（山札・手札から選ぶ）の記録には、選べたものの数がない（あれば整数）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR11_RULES:
                continue
            following = log[i + 1] if i + 1 < len(log) else None
            if e.get("player") not in (0, 1) or ("available" in e and (type(e["available"]) is not int or e["available"] < 0)) \
                    or (following is not None and following["kind"] in TR11_PROCESSING_KINDS and not _other_players_heal(e, following)):
                problems.append(f"{where} の {i} 番の 0 を選んだ規約の記録 {e.get('code')}（プレイヤー {e.get('player')!r}・選べた数 {e.get('available')!r}）が、決定の形・あとの処理と合わない")
        # 13. v0.259: 特殊能力で選ぶカードが 0 枚になるときの規約の記録（TR12）。使ったプレイヤー・場のポケモンの番号と、公開の決定なら選べたものの数。同じ番に、そのポケモンの
        # 特殊能力の宣言がある。すぐあとに、選んだカードを処理した出来事が来ない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR12_RULES:
                continue
            following = log[i + 1] if i + 1 < len(log) else None
            declared = any(p["kind"] == "pokemon_power" and p.get("turn") == e.get("turn") and p.get("player") == e.get("player")
                           and p.get("pokemon_id") == e.get("pokemon_id") for p in log[:i])
            if e.get("player") not in (0, 1) or type(e.get("pokemon_id")) is not int or not declared \
                    or ("available" in e and (type(e["available"]) is not int or e["available"] < 0)) \
                    or (following is not None and following["kind"] in TR12_PROCESSING_KINDS):
                problems.append(f"{where} の {i} 番の特殊能力の 0 枚の規約の記録（プレイヤー {e.get('player')!r}・ポケモン {e.get('pokemon_id')!r}・選べた数 {e.get('available')!r}）が、"
                                "特殊能力の宣言・あとの処理と合わない")
        # 14. v0.260: ［でんせつのからだ］のポケモンを対象にするトレーナーの規約の記録（TR13）。使ったプレイヤー・効果を受けないポケモンの場の番号・トレーナーのカード。同じ番に、
        # そのカードを使った記録がある。すぐあとに、同じポケモン・同じカードの ``trainer_effect_blocked`` がある。そのカードは、そのあとでポケモンにつかずにトラッシュされる
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR13_RULES:
                continue
            following = log[i + 1] if i + 1 < len(log) else None
            played = any(p["kind"] == "play_trainer" and p.get("turn") == e.get("turn") and p.get("card") == e.get("card") for p in log[:i])
            blocked = (following is not None and following["kind"] == "trainer_effect_blocked" and following.get("pokemon_id") == e.get("pokemon_id")
                       and following.get("trainer_card") == e.get("card"))
            ending = next((x["kind"] for x in log[i + 1:] if x["kind"] not in ("convention_applied", "trainer_effect_blocked")), None)
            if e.get("player") not in (0, 1) or type(e.get("pokemon_id")) is not int or type(e.get("card")) is not int or not played or not blocked \
                    or ending != "discard_trainer":
                problems.append(f"{where} の {i} 番の［でんせつのからだ］の規約の記録（プレイヤー {e.get('player')!r}・ポケモン {e.get('pokemon_id')!r}・カード {e.get('card')!r}）が、"
                                "トレーナーを使った記録・効果を受けなかった記録・カードのトラッシュと合わない")
        # 22. v0.268: 効果を受けない相手の対戦ポケモンへの効果だけを決めるこの要素のコインを説明どおり投げる規約の記録（TR21）。ワザを使ったプレイヤー・処理しているワザ
        # （「版#位置」）・受ける側のプレイヤー（相手）・相手の対戦ポケモンの場の番号。同じ番に、そのプレイヤーのワザの宣言が前にある。すぐあとが同じプレイヤーのそのワザの
        # コイン 1 枚。コインのすぐあとが効果を受けなかった記録（effect_prevented）なら、そのポケモンの記録。記録のあとの同じ番に、そのワザがそのポケモンを特殊状態にした
        # 記録・持続する効果を与えた記録はない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR21_RULES:
                continue
            player, source, owner, pid = e.get("player"), e.get("source"), e.get("target_owner"), e.get("pokemon_id")
            coin = log[i + 1] if i + 1 < len(log) else None
            ok = (player in (0, 1) and type(source) is str and "#" in source and owner == 1 - player and type(pid) is int
                  and any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "attack" and coin.get("player") == player
                  and coin.get("effect") == source and coin.get("count") == 1 and coin.get("turn") == e.get("turn"))
            if ok:
                rest = log[i + 2] if i + 2 < len(log) else None
                if rest is not None and rest["kind"] == "effect_prevented" and rest.get("effect") == source:
                    # v0.315（docs/audit-prevented-tails-v0.315.md）: 「うら」なら別の特殊状態にするワザ（きけんなはりなど）は、「うら」のその特殊状態も防がれる
                    ok = _prevented_side_matches(state, source, coin.get("result"), rest.get("element")) and rest.get("pokemon_id") == pid and rest.get("player") == owner
                for x in log[i + 2:]:
                    if x.get("turn") != e.get("turn"):
                        break
                    if (x["kind"] in ("special_condition", "persistent_effect_added") and x.get("pokemon_id") == pid
                            and source in (x.get("effect"), x.get("attack"))):
                        ok = False
            if not ok:
                problems.append(f"{where} の {i} 番の効果を受けない相手へのコインを説明どおり投げる規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}）が、"
                                "ワザの宣言・すぐあとのコイン・そのあとの記録と合わない")
        # 30. v0.276: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないときにコインを投げて結果を使わない規約の記録（TR29）。特殊能力の持ち主・
        # 特殊能力（「版@power位置」）・その特殊能力を持つポケモンの場の番号・ダメージを与えたポケモンの持ち主と場の番号。同じ番に、ワザの宣言が前にある。すぐあとが、
        # 持ち主のその特殊能力のコイン 1 枚（そのポケモン）で、その次が同じ結果の判定の記録（energy_drain_check。ダメージを与えたポケモンが同じ）。判定のすぐあとは、
        # その特殊能力のトラッシュの記録（energy_drain_discard）ではない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR29_RULES:
                continue
            player, source, pid, owner, target = (e.get(k) for k in ("player", "source", "pokemon_id", "target_owner", "target"))
            coin, check, rest = (log[i + k] if i + k < len(log) else None for k in (1, 2, 3))
            ok = (player in (0, 1) and owner in (0, 1) and type(source) is str and "@power" in source and type(pid) is int and type(target) is int and pid != target
                  and any(x["kind"] == "attack" and x.get("turn") == e.get("turn") for x in log[:i])
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "power" and coin.get("player") == player
                  and coin.get("effect") == source and coin.get("count") == 1 and coin.get("pokemon_id") == pid and coin.get("turn") == e.get("turn")
                  and check is not None and check["kind"] == "energy_drain_check" and check.get("power") == source and check.get("player") == player
                  and check.get("pokemon_id") == pid and check.get("attacker_pokemon_id") == target and check.get("result") == coin.get("result")
                  and not (rest is not None and rest["kind"] == "energy_drain_discard"))
            if not ok:
                problems.append(f"{where} の {i} 番のエネルギーカードのない相手への［だつりょくえき］のコインを投げる規約の記録（持ち主 {player!r}・特殊能力 {source!r}・"
                                f"ポケモン {pid!r}・ダメージを与えたポケモン {owner!r}/{target!r}）が、ワザの宣言・すぐあとのコイン・判定の記録と合わない")
        # 31. v0.277: ワザの効果でトラッシュする悪エネルギーの「+10」をそのワザのダメージに当てはめる規約の記録（TR30）。ワザを使ったプレイヤー・ワザ（「版#位置」）・
        # ワザを使ったポケモンの場の番号・ダメージを受ける相手の対戦ポケモンの場の番号・トラッシュするカード・加える数。同じ番に、そのプレイヤーのワザの宣言が前にある。
        # すぐあと（同じカードのほかの変更効果の記録をはさんでもよい）が、そのワザでそのポケモンからそのカードをトラッシュした記録（discard_energy）。そのあと番の終わりまでの、
        # 相手のポケモンが受けた最初のダメージの記録には、そのカードの、その数の変更効果が入っている
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR30_RULES:
                continue
            player, source, pid, target, card, amount = (e.get(k) for k in ("player", "source", "pokemon_id", "target", "card", "amount"))
            j = i + 1
            while j < len(log) and log[j]["kind"] == "convention_applied" and all(log[j].get(k) == e.get(k) for k in ("convention", "player", "source", "pokemon_id", "target", "card", "turn")):
                j += 1
            discard = log[j] if j < len(log) else None
            ok = (player in (0, 1) and type(source) is str and "#" in source and type(pid) is int and type(target) is int and pid != target and type(card) is int
                  and type(amount) is int and amount != 0 and amount % 10 == 0
                  and any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
                  and not any(x["kind"] == "convention_applied" and all(x.get(k) == e.get(k) for k in ("convention", "card", "amount", "turn")) for x in log[:i])
                  and discard is not None and discard["kind"] == "discard_energy" and discard.get("player") == player and discard.get("effect") == source
                  and discard.get("pokemon_id") == pid and discard.get("energy") == card and discard.get("turn") == e.get("turn"))
            if ok:
                for x in log[j + 1:]:
                    if x["kind"] == "turn_end":
                        break
                    if x["kind"] == "damage" and x.get("player") == 1 - player:
                        ok = any(len(m) == 3 and m[1] == card and m[2] == amount for m in x.get("modifiers", ()))
                        break
            if not ok:
                problems.append(f"{where} の {i} 番のトラッシュするエネルギーカードの変更効果を当てはめる規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"相手 {target!r}・カード {card!r}・数 {amount!r}）が、ワザの宣言・すぐあとのトラッシュ・そのあとのダメージの記録と合わない")
        # 41. v0.291: 変わり身の術の入れ替えをコインの前に聞いた規約の記録（TR41）。変わり身の術の持ち主・ワザ（「版#位置」）・持ち主のバトル場のポケモンの場の番号。同じ番に、相手の
        # プレイヤーの同じワザの宣言があり、宣言から記録までに、コイン・番の終わり・同じワザの同じ規約の記録がない。すぐあとの出来事は（あれば）同じ持ち主・同じポケモン・同じワザの
        # 入れ替えの答え（ninja_trick・ninja_trick_declined）で、そのあと番の終わりまでに、同じワザの入れ替えの答えはもうない。記録が最後なら、待っている決定が変わり身の術の決定
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR41_RULES:
                continue
            player, source, pid = e.get("player"), e.get("source"), e.get("pokemon_id")
            ok = player in (0, 1) and type(source) is str and "#" in source and type(pid) is int
            declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None) if ok else None
            if declared is None:
                ok = False
            else:
                a = log[declared]
                card = a.get("card_id") or (state.cards[a["pokemon"]].card_id if a.get("pokemon") in state.cards else None)
                answer = lambda x: x["kind"] in ("ninja_trick", "ninja_trick_declined") and x.get("effect") == source
                ok = (a.get("player") == 1 - player and f"{card}#{a.get('attack_index')}" == source
                      and not any(x["kind"] in ("coin_flip", "turn_end") or (x["kind"] == "convention_applied" and x.get("convention") in TR41_RULES)
                                  for x in log[declared + 1:i]))
                if ok and i + 1 < len(log):
                    nxt = log[i + 1]
                    ok = answer(nxt) and nxt.get("player") == player and nxt.get("pokemon_id") == pid
                    if ok:
                        for x in log[i + 2:]:
                            if x["kind"] == "turn_end":
                                break
                            if answer(x):
                                ok = False
                                break
                elif ok:
                    d = state.decision
                    ok = d is not None and d.kind == "ninja_trick" and d.player == player and d.context_value("before_coins") == 1
            if not ok:
                problems.append(f"{where} の {i} 番の変わり身の術の入れ替えをコインの前に聞いた規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}）が、"
                                f"ワザの宣言・入れ替えの答えと合わない")
        # 45. v0.295: ［ときわたり］のコインを、残りHPがなくなった時点で投げた規約の記録（TR45）。［ときわたり］のポケモンの持ち主・場の番号。同じ番のワザの宣言のあとで、
        # すぐあとの出来事が、持ち主のコイン 1 枚（source power・同じポケモン）で、その次が同じポケモンの time_travel（結果がコインと同じ。「おもて」ならすぐあとに同じポケモンを
        # 山札にもどす）。記録の前（同じ番の宣言から）に、同じポケモンの time_travel・きぜつがない。記録のあと、この番に同じポケモンの time_travel はない（投げ直さない）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR45_RULES:
                continue
            player, pid = e.get("player"), e.get("pokemon_id")
            declared = max((j for j in range(i) if log[j]["kind"] == "attack"), default=None)
            coin = log[i + 1] if i + 1 < len(log) else None
            travel = log[i + 2] if i + 2 < len(log) else None
            ok = (player in (0, 1) and type(pid) is int and declared is not None and log[declared].get("turn") == e.get("turn")
                  and log[declared].get("player") == 1 - player
                  and not any(x["kind"] in ("turn_end", "knock_out") or (x["kind"] == "time_travel" and x.get("pokemon_id") == pid) for x in log[declared + 1:i])
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "power" and coin.get("player") == player and coin.get("pokemon_id") == pid
                  and travel is not None and travel["kind"] == "time_travel" and travel.get("player") == player and travel.get("pokemon_id") == pid
                  and travel.get("power") == coin.get("effect") and travel.get("result") == coin.get("result")
                  and not any(x["kind"] == "time_travel" and x.get("pokemon_id") == pid and x.get("turn") == e.get("turn") for x in log[i + 3:]))
            if ok and travel.get("result") == "heads":
                nxt = log[i + 3] if i + 3 < len(log) else None
                ok = nxt is not None and nxt["kind"] == "return_in_play_to_deck" and nxt.get("pokemon_id") == pid and nxt.get("player") == player
            if not ok:
                problems.append(f"{where} の {i} 番の［ときわたり］のコインを残りHPがなくなった時点で投げた規約の記録（プレイヤー {player!r}・ポケモン {pid!r}）が、"
                                f"すぐあとの［ときわたり］のコイン・time_travel と合わない")
        # 44. v0.294: きあいのハチマキのコインを、残りHPがなくなった時点で投げた規約の記録（TR44）。ハチマキのポケモンの持ち主・場の番号。同じ番のワザの宣言のあとで、
        # すぐあとの出来事が、持ち主のコイン 1 枚（source trainer・ハチマキのカード・同じポケモン）で、その次が同じポケモンの focus_band（結果がコインと同じ。「おもて」なら
        # すぐあとにハチマキをトラッシュする）。記録の前（同じ番の宣言から）に、同じポケモンの focus_band がない（このワザで投げ直さない）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR44_RULES:
                continue
            player, pid = e.get("player"), e.get("pokemon_id")
            declared = max((j for j in range(i) if log[j]["kind"] == "attack"), default=None)
            coin = log[i + 1] if i + 1 < len(log) else None
            band = log[i + 2] if i + 2 < len(log) else None
            ok = (player in (0, 1) and type(pid) is int and declared is not None and log[declared].get("turn") == e.get("turn")
                  and not any(x["kind"] in ("turn_end", "knock_out") or (x["kind"] == "focus_band" and x.get("pokemon_id") == pid) for x in log[declared + 1:i])
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "trainer" and coin.get("player") == player
                  and coin.get("pokemon_id") == pid and coin.get("card") in state.cards and state.cards[coin["card"]].card_id in FOCUS_BAND_CARDS
                  and band is not None and band["kind"] == "focus_band" and band.get("player") == player and band.get("pokemon_id") == pid
                  and band.get("card") == coin.get("card") and band.get("result") == coin.get("result") and band.get("survived") == (coin.get("result") == "heads"))
            if ok and band.get("survived"):
                nxt = log[i + 3] if i + 3 < len(log) else None
                ok = nxt is not None and nxt["kind"] == "discard_attached_trainer" and nxt.get("card") == coin.get("card")
            if not ok:
                problems.append(f"{where} の {i} 番のきあいのハチマキのコインを残りHPがなくなった時点で投げた規約の記録（プレイヤー {player!r}・ポケモン {pid!r}）が、"
                                f"すぐあとのハチマキのコイン・focus_band と合わない")
        # 43. v0.293: 見えないまま手札へ移したおもてのカードを公開した規約の記録（TR43）。山札の持ち主・移したカードの uid。すぐあとの出来事が、同じ番・同じ持ち主の
        # face_up_deck_taken で、カード・カードの id（印刷の版）が同じ。記録のカードは、ログから組み立てたおもての山札のカード（arrange_deck_top のすぐあとの flash_face_up で置き、
        # 山札を切ったら消す）のうち、そのとき上におもてのカードが残ったまま山札をはなれた（いちばん上として見えていなかった）カードで、まだ記録していないもの。
        # 逆向き: 引く（draw）・山札から選んで手札に加える（search_deck）ログで、そうして山札をはなれたおもてのカードは、あとにこの規約の記録がある（規約の集合にこの規約がなければ、
        # エンジンは FU3 で止める）。face_up_deck_taken は、すぐ前にこの規約の記録がある
        marks43: dict[int, list[int]] = {0: [], 1: []}
        hidden43: dict[int, dict[int, str]] = {0: {}, 1: {}}  # 持ち主 → 見えないまま山札をはなれたカード → 動かしたログの種類
        soft43: dict[int, set[int]] = {0: set(), 1: set()}  # 記録にあってもよいが、なくてもよいカード
        prior43 = None
        for i, e in enumerate(log):
            kind = e["kind"]
            if kind == "flash_face_up" and prior43 is not None and prior43["kind"] == "arrange_deck_top" and prior43.get("owner") == e.get("owner") and e.get("owner") in (0, 1):
                marks43[e["owner"]] = list(prior43["cards"])
            elif kind == "shuffle" and e.get("player") in (0, 1):
                marks43[e["player"]] = []
            elif kind == "convention_applied" and e.get("convention") in TR43_RULES:
                player, cards = e.get("player"), e.get("cards")
                nxt = log[i + 1] if i + 1 < len(log) else None
                ok = (player in (0, 1) and isinstance(cards, (list, tuple)) and len(cards) > 0 and all(type(c) is int and c in state.cards for c in cards)
                      and len(set(cards)) == len(cards) and all(c in hidden43[player] or c in soft43[player] for c in cards)
                      and nxt is not None and nxt["kind"] == "face_up_deck_taken" and nxt.get("player") == player and nxt.get("turn") == e.get("turn")
                      and tuple(nxt.get("cards") or ()) == tuple(cards) and tuple(nxt.get("card_ids") or ()) == tuple(state.cards[c].card_id for c in cards)
                      and set(nxt) == {"kind", "turn", "player", "cards", "card_ids"})
                if not ok:
                    problems.append(f"{where} の {i} 番の見えないまま手札へ移したおもてのカードを公開する規約の記録（プレイヤー {player!r}・カード {cards!r}）が、"
                                    f"ログから組み立てた見えないまま山札をはなれたおもてのカード・すぐあとの face_up_deck_taken と合わない")
                else:
                    for c in cards:
                        hidden43[player].pop(c, None)
                        soft43[player].discard(c)
            elif kind == "face_up_deck_taken":
                if prior43 is None or prior43["kind"] != "convention_applied" or prior43.get("convention") not in TR43_RULES:
                    problems.append(f"{where} の {i} 番の face_up_deck_taken の前に、見えないまま手札へ移したおもてのカードを公開する規約の記録がない")
            elif kind not in _FACE_UP_STILL and (marks43[0] or marks43[1]):
                named = _card_values(dict(e), set()) | {uid for name in ("cards", "discarded", "energy") if isinstance(e.get(name), (list, tuple)) for uid in e[name] if isinstance(uid, int)}
                for owner43 in (0, 1):
                    gone = [uid for uid in marks43[owner43] if uid in named]
                    if not gone:
                        continue
                    top = marks43[owner43][0]
                    for uid in gone:
                        if uid != top:
                            hidden43[owner43][uid] = kind
                        elif len(gone) > 1:
                            soft43[owner43].add(uid)  # いちばん上でも、同じログで下のおもてのカードといっしょに動いた（エンジンはコマンドの始めのいちばん上だけを見えていたとする）
                    marks43[owner43] = [uid for uid in marks43[owner43] if uid not in named]
            prior43 = e
        for owner43 in (0, 1):
            missed = sorted(uid for uid, kind in hidden43[owner43].items() if kind in ("draw", "search_deck"))
            if missed:
                problems.append(f"{where} のプレイヤー {owner43} の山札の、見えないまま引いた・取ったおもてのカード {missed} に、公開する規約の記録がない")
        # 42. v0.292: 変わり身の術をポケモンといっしょにもどした規約の記録（TR42）。ポケモンの持ち主・場の番号・いっしょにもどす変わり身の術のカード。すぐあとの出来事が、同じ持ち主の
        # 同じポケモンを山札・手札にもどす記録（return_in_play_to_deck・return_in_play_to_hand）で、そのついていたトレーナーカードのうちの変わり身の術が、記録のカードとちょうど同じ。
        # 逆向き: 変わり身の術がついたまま山札・手札にもどす記録は、すぐ前にこの規約の記録がある（規約の集合にこの規約がなければ、そもそも起こらない）
        tricks_of = lambda x: tuple(c for c in x.get("trainers", ()) if c in state.cards and state.cards[c].card_id in NINJA_TRICK_CARDS)
        for i, e in enumerate(log):
            if e["kind"] in ("return_in_play_to_deck", "return_in_play_to_hand") and tricks_of(e):
                prev = log[i - 1] if i > 0 else None
                if prev is None or prev["kind"] != "convention_applied" or prev.get("convention") not in TR42_RULES:
                    problems.append(f"{where} の {i} 番の、変わり身の術 {list(tricks_of(e))} がついたポケモン {e.get('pokemon_id')!r} を山札・手札にもどす記録の前に、"
                                    f"変わり身の術もいっしょにもどす規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR42_RULES:
                continue
            player, pid, cards = e.get("player"), e.get("pokemon_id"), e.get("cards")
            nxt = log[i + 1] if i + 1 < len(log) else None
            ok = (player in (0, 1) and type(pid) is int and isinstance(cards, (list, tuple)) and len(cards) > 0 and all(type(c) is int for c in cards)
                  and nxt is not None and nxt["kind"] in ("return_in_play_to_deck", "return_in_play_to_hand") and nxt.get("player") == player
                  and nxt.get("pokemon_id") == pid and nxt.get("turn") == e.get("turn") and tuple(cards) == tricks_of(nxt))
            if not ok:
                problems.append(f"{where} の {i} 番の変わり身の術をいっしょにもどす規約の記録（プレイヤー {player!r}・ポケモン {pid!r}・カード {cards!r}）が、"
                                f"すぐあとの山札・手札にもどす記録と合わない")
        # 40. v0.290: 時点の決まらない「はがす」ワザが、ワザの要素の前のコインで失敗した規約の記録（TR40）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ポケモンの場の番号。同じ番に、
        # 同じプレイヤーの同じワザの宣言があり、宣言から記録までに、同じポケモンのワザの失敗（attack_failed の reason baby_rule・attack_check・power、またはこんらんの「うら」の
        # confusion_check）があり、番の終わり・同じワザの同じ規約の記録・このワザではがした記録（discard_energy・return_energy_to_hand）がない。記録のあとから番の終わりまでに、
        # このワザではがした記録がない。逆向き（記録のない失敗）は、エンジンの止める処理と盤面のテストが見る
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR40_RULES:
                continue
            player, source, pid = e.get("player"), e.get("source"), e.get("pokemon_id")
            ok = player in (0, 1) and type(source) is str and "#" in source and type(pid) is int
            declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None) if ok else None
            if declared is None:
                ok = False
            else:
                a = log[declared]
                card = a.get("card_id") or (state.cards[a["pokemon"]].card_id if a.get("pokemon") in state.cards else None)
                between = log[declared + 1:i]
                failed = any((x["kind"] == "attack_failed" and x.get("reason") in ("baby_rule", "attack_check", "power") and x.get("pokemon_id") == pid
                              and x.get("player") == player and x.get("effect") == source)
                             or (x["kind"] == "confusion_check" and x.get("action") == "attack" and x.get("succeeded") is False and x.get("pokemon_id") == pid
                                 and x.get("player") == player)
                             for x in between)
                removed = lambda x: x["kind"] in ("discard_energy", "return_energy_to_hand") and x.get("effect") == source
                ok = (a.get("player", player) == player and f"{card}#{a.get('attack_index')}" == source and failed
                      and not any(x["kind"] == "turn_end" or removed(x)
                                  or (x["kind"] == "convention_applied" and x.get("convention") in TR40_RULES and x.get("source") == source) for x in between))
                if ok:
                    for x in log[i + 1:]:
                        if x["kind"] == "turn_end":
                            break
                        if removed(x):
                            ok = False
                            break
            if not ok:
                problems.append(f"{where} の {i} 番の「はがす」ワザの失敗の規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}）が、"
                                f"ワザの宣言・ワザの失敗・はがした記録と合わない")
        # 39. v0.289: こんらん状態のポケモンが手順 4 でワザを失敗した規約の記録（TR39）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ポケモンの場の番号。すぐ前が、同じポケモンの
        # 手順 4 の失敗（attack_failed の reason attack_check）で、その前の同じ番に、同じプレイヤーの同じワザの宣言がある。記録のあとから番の終わりまでに、こんらんのコイン・
        # こんらんのダメージがない（ワザの要素がないことは、1 回のワザの窓の確かめ（v0.36）が見る）。逆向き（記録のないこんらんのポケモンの手順 4 の失敗）は、エンジンの止める処理と盤面のテストが見る
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR39_RULES:
                continue
            player, source, pid = e.get("player"), e.get("source"), e.get("pokemon_id")
            prior = log[i - 1] if i > 0 else None
            ok = (player in (0, 1) and type(source) is str and "#" in source and type(pid) is int and prior is not None
                  and prior["kind"] == "attack_failed" and prior.get("reason") == "attack_check" and prior.get("pokemon_id") == pid
                  and prior.get("player") == player and prior.get("effect") == source and prior.get("turn") == e.get("turn"))
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None)
                if declared is None:
                    ok = False
                else:
                    a = log[declared]
                    card = a.get("card_id") or (state.cards[a["pokemon"]].card_id if a.get("pokemon") in state.cards else None)
                    ok = a.get("player", player) == player and f"{card}#{a.get('attack_index')}" == source
            if ok:
                for x in log[i + 1:]:
                    if x["kind"] == "turn_end":
                        break
                    if x["kind"] in ("confusion_check", "confusion_damage") or (x["kind"] == "coin_flip" and x.get("source") == "confusion"):
                        ok = False
                        break
            if not ok:
                problems.append(f"{where} の {i} 番のこんらんのポケモンの手順 4 の失敗の規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}）が、"
                                f"手順 4 の失敗・ワザの宣言・そのあとのこんらんのコインの記録と合わない")
        # 38. v0.287: 「いしなだれ」で相手の対戦ポケモンを選んだ規約の記録（TR38）。ワザを使ったプレイヤー・ワザ（「版#位置」）・選んだポケモンの場の番号。同じ番にワザの宣言があり、
        # 宣言のワザ（写したワザなら写す記録のワザ）が記録のワザで、宣言から記録までに、番の終わり・同じワザの同じ規約の記録がない。記録のすぐあとから次の番の終わりまでに、相手の
        # 番号のないダメージ（バトル場）の記録か、効果を受けなかった記録（effect_prevented）がある。逆向き（記録のない選択）は、選ぶ要素の確かめと盤面のテストが見る
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR38_RULES:
                continue
            player, source, target = e.get("player"), e.get("source"), e.get("pokemon_id")
            ok = player in (0, 1) and type(source) is str and "#" in source and type(target) is int
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None)
                between = [] if declared is None else log[declared + 1:i]
                keys = set()
                if declared is not None:
                    a = log[declared]
                    card = a.get("card_id") or (state.cards[a["pokemon"]].card_id if a.get("pokemon") in state.cards else None)
                    keys = {f"{card}#{a.get('attack_index')}"} | {x.get("copied") for x in between if x["kind"] == "copy_attack"}
                    ok = a.get("player", player) == player
                after = []
                for x in log[i + 1:]:
                    if x["kind"] == "turn_end":
                        break
                    after.append(x)
                ok = (ok and declared is not None and source in keys
                      and not any(x["kind"] == "turn_end" or (x["kind"] == "convention_applied" and x.get("convention") in TR38_RULES and x.get("source") == source)
                                  for x in between)
                      and any((x["kind"] == "damage" and x.get("player") == 1 - player and x.get("pokemon_id") is None) or x["kind"] == "effect_prevented"
                              for x in after))
            if not ok:
                problems.append(f"{where} の {i} 番の「いしなだれ」で相手の対戦ポケモンを選んだ規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {target!r}）が、"
                                f"ワザの宣言・そのあとのダメージの記録と合わない")
        # 37. v0.285: 1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主が順番を選ぶ規約の記録（TR36）。持ち主・ワザ（「版#位置」）・効果を持つポケモンの
        # 場の番号（2 匹以上・重なりなし）。同じ番にワザの宣言があり、宣言のワザ（写したワザなら写す記録のワザ）が記録のワザで、宣言から記録までに、番の終わり・同じワザの
        # 同じ規約の記録がなく、効果を持つポケモンのどれもが持ち主のダメージの記録（バトル場のポケモンは番号を書かないので、番号のないダメージの記録 1 つまで）を持つ。
        # 逆向き（記録のない 2 つ以上の効果）は、エンジンの止める処理（``kernel.fire_pending``）と盤面のテストが見る（効果ごとのログの形が違うので、ここでは数えない）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR36_RULES:
                continue
            player, source, holders = e.get("player"), e.get("source"), e.get("pokemon_ids")
            ok = (player in (0, 1) and type(source) is str and "#" in source and isinstance(holders, (list, tuple)) and len(holders) >= 2
                  and all(type(p) is int for p in holders) and len(set(holders)) == len(holders))
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None)
                between = [] if declared is None else log[declared + 1:i]
                if declared is not None:
                    a = log[declared]
                    card = a.get("card_id") or (state.cards[a["pokemon"]].card_id if a.get("pokemon") in state.cards else None)
                    keys = {f"{card}#{a.get('attack_index')}"} | {x.get("copied") for x in between if x["kind"] == "copy_attack"}
                damaged = [x for x in between if x["kind"] == "damage" and x.get("player") == player]
                named = {x.get("pokemon_id") for x in damaged if x.get("pokemon_id") is not None}
                unnamed = sum(1 for x in damaged if x.get("pokemon_id") is None)
                ok = (declared is not None and source in keys
                      and not any(x["kind"] == "turn_end" or (x["kind"] == "convention_applied" and x.get("convention") in TR36_RULES and x.get("source") == source)
                                  for x in between)
                      and sum(1 for p in holders if p not in named) <= min(1, unnamed))
            if not ok:
                problems.append(f"{where} の {i} 番の「ダメージを受けたとき」の効果の順番を持ち主が選ぶ規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {holders!r}）が、"
                                f"ワザの宣言・そのワザのダメージの記録と合わない")
        # 36. v0.284: きぜつしたときに使える特殊能力（ふしちょう）の候補が 2 つ以上あるとき、持ち主が順番を選ぶ規約の記録（TR35）。持ち主・候補のカード（2 枚以上・重なりなし）。
        # 記録の前は、同じ番のきぜつ（どのカードも、その持ち主のきぜつ）・取ったサイド・きぜつの片づけの記録だけで、記録のあとは、どのカードにもちょうど 1 つ、その持ち主の
        # 答え（使った・使わなかった。使ったらすぐあとに手札に加えた記録）が、続けて並ぶ（対戦が終わるか、答えを待つ決定のときは、残りがあってよい）。
        # 逆向き: 同じきぜつの処理で 2 つめからの答えの前には、この規約の記録がある
        answers_kinds = ("post_knockout_power_declined", "post_knockout_power_declared")
        for i, e in enumerate(log):
            if e["kind"] in answers_kinds:
                start = max((j for j in range(i) if log[j]["kind"] == "knock_out"), default=-1)
                earlier = [x for x in log[start + 1:i] if x["kind"] in answers_kinds]
                if earlier and not any(x["kind"] == "convention_applied" and x.get("convention") in TR35_RULES and e.get("card") in (x.get("cards") or ())
                                       for x in log[start + 1:i]):
                    problems.append(f"{where} の {i} 番の 2 つめからの「ふしちょう」の答え（カード {e.get('card')!r}）の前に、順番を持ち主が選ぶ規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR35_RULES:
                continue
            player, cards = e.get("player"), e.get("cards")
            ok = (player in (0, 1) and isinstance(cards, (list, tuple)) and len(cards) >= 2 and all(type(c) is int for c in cards) and len(set(cards)) == len(cards))
            if ok:
                j = i - 1
                knocked = set()
                while j >= 0 and log[j]["kind"] in ("knock_out", "take_prize", "persistent_effect_removed", "persistent_effect_source_left", "energy_returned_to_hand",
                                                    "color_effect_removed", "poison_mist_interrupted"):
                    if log[j]["kind"] == "knock_out" and log[j].get("player") == player:
                        knocked.add(log[j].get("pokemon"))
                    j -= 1
                ok = set(cards) <= knocked and all(log[k].get("turn") == e.get("turn") for k in range(j + 1, i))
            if ok:
                rest, k = list(cards), i + 1
                while k < len(log) and log[k]["kind"] in answers_kinds and rest:
                    x = log[k]
                    if x.get("card") not in rest or x.get("player") != player:
                        ok = False
                        break
                    rest.remove(x["card"])
                    k += 1
                    if x["kind"] == "post_knockout_power_declared":
                        ok = k < len(log) and log[k]["kind"] == "return_to_hand" and log[k].get("card") == x["card"]
                        k += 1
                        if not ok:
                            break
                waiting = state.decision is not None and state.decision.resume == "post_knockout" and set(state.decision.options) == set(rest) and k == len(log)
                ok = ok and (not rest or waiting or state.phase in TERMINAL)
            if not ok:
                problems.append(f"{where} の {i} 番のきぜつしたときの特殊能力の順番を持ち主が選ぶ規約の記録（プレイヤー {player!r}・カード {cards!r}）が、直前のきぜつ・"
                                f"すぐあとの答えの記録と合わない")
        # 35. v0.283: 2 匹以上の「とうめい」のコインを、バトル場 → ベンチの並びの順に投げる規約の記録（TR34）。ワザを使ったプレイヤー・ワザ（「版#位置」）・受けるポケモンの
        # 持ち主と場の番号・このワザで先にコインを投げたポケモンの場の番号（1 つ以上・重なりなし・受けるポケモンを含まない）。同じ番に、そのプレイヤーのそのワザの宣言があり、
        # 宣言から記録までに、先に投げたポケモンのどれにも、そのワザ・その持ち主の「とうめい」の判定の記録（evade_check）がちょうど 1 つあり、受けるポケモンの判定・同じ
        # 規約の同じ受けるポケモンの記録・番の終わりがない。すぐあとが、受けるポケモンの持ち主の特殊能力のコイン（受けるポケモン）で、その次が同じ結果の判定の記録。
        # 逆向き: 同じワザで 2 匹目からの判定の記録の 2 つ前には、この規約の記録がある（並びの順は、エンジンの状態の確かめと盤面のテストが見る）
        for i, e in enumerate(log):
            if e["kind"] == "evade_check":
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn")), default=None)
                between = [] if declared is None else log[declared + 1:i]
                others = {x.get("pokemon_id") for x in between if x["kind"] == "evade_check" and x.get("effect") == e.get("effect")} - {e.get("pokemon_id")}
                record = log[i - 2] if i >= 2 else {}
                if others and not (record.get("kind") == "convention_applied" and record.get("convention") in TR34_RULES and record.get("target") == e.get("pokemon_id")):
                    problems.append(f"{where} の {i} 番の 2 匹目からの「とうめい」の判定（ポケモン {e.get('pokemon_id')!r}）の前に、並びの順に投げる規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR34_RULES:
                continue
            player, source, owner, target, earlier = (e.get(k) for k in ("player", "source", "target_owner", "target", "pokemon_ids"))
            ok = (player in (0, 1) and owner in (0, 1) and type(source) is str and "#" in source and type(target) is int
                  and isinstance(earlier, (list, tuple)) and len(earlier) >= 1 and all(type(p) is int for p in earlier) and len(set(earlier)) == len(earlier)
                  and target not in earlier)
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                between = [] if declared is None else log[declared + 1:i]
                checks = [x for x in between if x["kind"] == "evade_check" and x.get("effect") == source]
                ok = (declared is not None and sorted(x.get("pokemon_id") for x in checks) == sorted(earlier)
                      and all(x.get("player") == owner for x in checks)
                      and not any(x["kind"] == "turn_end" or (x["kind"] == "convention_applied" and x.get("convention") in TR34_RULES and x.get("target") == target)
                                  for x in between))
            if ok:
                coin, check = (log[i + 1] if i + 1 < len(log) else {}), (log[i + 2] if i + 2 < len(log) else {})
                ok = (coin.get("kind") == "coin_flip" and coin.get("source") == "power" and coin.get("player") == owner and coin.get("pokemon_id") == target
                      and check.get("kind") == "evade_check" and check.get("pokemon_id") == target and check.get("effect") == source and check.get("result") == coin.get("result"))
            if not ok:
                problems.append(f"{where} の {i} 番の「とうめい」のコインを並びの順に投げる規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {owner!r}/{target!r}・"
                                f"先に投げたポケモン {earlier!r}）が、ワザの宣言・先の判定の記録・すぐあとのコインと判定の記録と合わない")
        # 34. v0.282: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を、写したポケモンが持つ規約の記録（TR33）。ワザを使ったプレイヤー・宣言したワザ
        # （「版#位置」）・ワザを使ったポケモンの場の番号・写したワザ（「版#位置」）。同じ番に、そのプレイヤーのそのワザの宣言があり、宣言から記録までに、そのポケモンの
        # その写したワザの写す記録（copy_attack）があり、同じ規約の記録・番の終わりがない。すぐあとが、そのプレイヤーの写したワザのコイン・そのポケモンへの「使えない」の
        # 効果を与えた記録（その写したワザ）・効果を与えなかった記録のどれか。逆向き: 写したワザで「使えない」の効果を与えた記録には、同じワザの中に、この規約の記録がある
        for i, e in enumerate(log):
            if e["kind"] == "persistent_effect_added" and e.get("persistent_effect") == "cannot_use_own_attack":
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == e.get("player")),
                               default=None)
                between = [] if declared is None else log[declared + 1:i]
                if any(x["kind"] == "copy_attack" and x.get("pokemon_id") == e.get("pokemon_id") and x.get("copied") == e.get("effect") for x in between) and not any(
                        x["kind"] == "convention_applied" and x.get("convention") in TR33_RULES and x.get("copied") == e.get("effect") for x in between):
                    problems.append(f"{where} の {i} 番の写したワザの「使えない」の効果（{e.get('effect')!r}）に、写したポケモンが持つ規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR33_RULES:
                continue
            player, source, pid, copied = (e.get(k) for k in ("player", "source", "pokemon_id", "copied"))
            ok = player in (0, 1) and type(source) is str and "#" in source and type(copied) is str and "#" in copied and copied != source and type(pid) is int
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                between = [] if declared is None else log[declared + 1:i]
                ok = (declared is not None
                      and any(x["kind"] == "copy_attack" and x.get("player") == player and x.get("pokemon_id") == pid and x.get("effect") == source and x.get("copied") == copied
                              for x in between)
                      and not any(x["kind"] == "turn_end" or (x["kind"] == "convention_applied" and x.get("convention") in TR33_RULES) for x in between))
            if ok:
                after = log[i + 1] if i + 1 < len(log) else {}
                ok = after.get("turn") == e.get("turn") and (
                    (after.get("kind") == "coin_flip" and after.get("player") == player and after.get("source") == "attack" and after.get("effect") == copied
                     and after.get("pokemon_id") == pid)
                    or (after.get("kind") in ("persistent_effect_added", "persistent_effect_skipped") and after.get("persistent_effect") == "cannot_use_own_attack"
                        and after.get("pokemon_id") == pid and after.get("effect") == copied))
            if not ok:
                problems.append(f"{where} の {i} 番の写したワザの「使えない」を写したポケモンが持つ規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"写したワザ {copied!r}）が、ワザの宣言・写す記録・すぐあとのコイン・効果の記録と合わない")
        # 33. v0.281: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたときにコインを投げて結果を使わない規約の記録（TR32）。ワザを使ったプレイヤー・ワザ
        # （「版#位置」）・力の持ち主のポケモンの場の番号・ダメージを受けなかったポケモンの持ち主（相手）と場の番号。すぐ前が、同じ番の、そのワザ・そのポケモンのダメージを
        # 無効にした記録（damage_prevented）。同じ番に、そのプレイヤーのワザの宣言が前にあり、宣言から記録までに同じ規約の記録がない。すぐあとが、そのプレイヤーの特殊能力の
        # コイン（持ち主のポケモン。同じ力が 1 つだけはたらく規約の記録（TR25）をはさんでもよい）で、次のワザの宣言・番の終わりまでに、その持ち主・そのワザ・そのポケモンへの
        # ［わるいはどう］の結果の記録（dark_pulse）がちょうど 1 つあり、6 段階に「［わるいはどう］」のあるダメージの記録がない（結果を使わない）
        for i, e in enumerate(log):
            if e["kind"] == "dark_pulse":
                # 逆向き: ダメージを無効にした記録のすぐあとの［わるいはどう］の結果の記録（コインと TR25 の記録をはさむ）には、この規約の記録がある
                j = i - 1
                while j >= 0 and (log[j]["kind"] == "coin_flip" or (log[j]["kind"] == "convention_applied" and log[j].get("convention") in TR25_RULES)):
                    j -= 1
                if j >= 0 and log[j]["kind"] == "damage_prevented":
                    problems.append(f"{where} の {i} 番の［わるいはどう］の結果の記録が、ダメージを無効にした記録のすぐあとにあり、コインを投げて結果を使わない規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR32_RULES:
                continue
            player, source, pid, owner, target = (e.get(k) for k in ("player", "source", "pokemon_id", "target_owner", "target"))
            ok = (player in (0, 1) and owner in (0, 1) and owner != player and type(source) is str and "#" in source and type(pid) is int and type(target) is int
                  and pid != target)
            if ok:
                prior = log[i - 1] if i else {}
                ok = (prior.get("kind") == "damage_prevented" and prior.get("turn") == e.get("turn") and prior.get("pokemon_id") == target
                      and prior.get("player") == owner and prior.get("effect") == source and not prior.get("retaliation"))
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "convention_applied" and x.get("convention") in TR32_RULES for x in log[declared + 1:i])
            if ok:
                k = i + 1
                if k < len(log) and log[k]["kind"] == "convention_applied" and log[k].get("convention") in TR25_RULES:
                    k += 1
                coin = log[k] if k < len(log) else {}
                ok = (coin.get("kind") == "coin_flip" and coin.get("source") == "power" and coin.get("player") == player and coin.get("pokemon_id") == pid
                      and coin.get("turn") == e.get("turn"))
            if ok:
                end = next((j for j in range(i + 1, len(log)) if log[j]["kind"] in ("attack", "turn_end")), len(log))
                pulses = [x for x in log[i + 1:end] if x["kind"] == "dark_pulse"]
                ok = (len(pulses) == 1 and pulses[0].get("pokemon_id") == pid and pulses[0].get("player") == player and pulses[0].get("effect") == source
                      and pulses[0].get("target_pokemon_id") == target
                      and not any(x["kind"] == "damage" and any(str(step[0]) == "6 ［わるいはどう］" for step in (x.get("steps") or ())) for x in log[i + 1:end]))
            if not ok:
                problems.append(f"{where} の {i} 番の無効になったダメージの［わるいはどう］のコインを投げる規約の記録（プレイヤー {player!r}・ワザ {source!r}・持ち主 {pid!r}・"
                                f"受けなかったポケモン {owner!r}/{target!r}）が、無効の記録・ワザの宣言・すぐあとのコイン・結果の記録と合わない")
        # 32. v0.278: 受けたダメージと効果を与えるワザの続行規約の記録（TR31）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ワザを使ったポケモンの場の番号（受けた続く効果を
        # 与える規約は、与える特殊状態 element（ねむり・こんらん）も）。同じ番に、そのプレイヤーのワザの宣言が前にあり、同じ番に同じ規約の記録が前にない。
        # 受けた続く効果を与える規約（OM1）: すぐあとが、そのワザ・そのポケモンの与えるものの記録（reflect_received）で、その効果の種類に element が入っている。
        # 相手のワザで受けたものだけを与える規約（OM2）: すぐあとが、そのワザ・そのポケモンの与えるものの記録（reflect_received）・与えるものがない記録（mirror_move_none）か、
        # 同じワザ・同じポケモンの OM1 の規約の記録
        for i, e in enumerate(log):
            if e["kind"] == "reflect_received" and any(kind in ("sleep", "confusion") for kind in e.get("effects", ())):
                # 逆向き: ねむり・こんらんを与える記録の直前は、同じワザ・同じポケモンの、その特殊状態の OM1 の規約の記録（規約なしに続く効果を与えない）
                prior = log[i - 1] if i else None
                if not (prior is not None and prior["kind"] == "convention_applied" and prior.get("convention") == "PC-MIRROR-MOVE-REFLECT-ONCE"
                        and prior.get("source") == e.get("effect") and prior.get("pokemon_id") == e.get("pokemon_id") and prior.get("element") in e.get("effects", ())
                        and len([kind for kind in e.get("effects", ()) if kind in ("sleep", "confusion", "paralysis")]) == 1):
                    problems.append(f"{where} の {i} 番の与えるものの記録（効果 {e.get('effects')!r}）の直前に、受けた続く効果を与える規約の記録がない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR31_RULES:
                continue
            player, source, pid, element = (e.get(k) for k in ("player", "source", "pokemon_id", "element"))
            once = e["convention"] == "PC-MIRROR-MOVE-REFLECT-ONCE"
            after = log[i + 1] if i + 1 < len(log) else None
            same = after is not None and all(after.get(k) == v for k, v in (("turn", e.get("turn")), ("player", player), ("pokemon_id", pid)))
            ok = (player in (0, 1) and type(source) is str and "#" in source and type(pid) is int
                  and any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
                  and not any(x["kind"] == "convention_applied" and all(x.get(k) == e.get(k) for k in ("convention", "turn")) for x in log[:i])
                  and same)
            if ok and once:
                ok = element in ("sleep", "confusion") and after["kind"] == "reflect_received" and after.get("effect") == source and element in after.get("effects", ())
            elif ok:
                ok = ((after["kind"] in ("reflect_received", "mirror_move_none") and after.get("effect") == source)
                      or (after["kind"] == "convention_applied" and after.get("convention") == "PC-MIRROR-MOVE-REFLECT-ONCE" and after.get("source") == source))
            if not ok:
                problems.append(f"{where} の {i} 番の受けたダメージと効果を与えるワザの規約の記録（{e.get('convention')}・プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"特殊状態 {element!r}）が、ワザの宣言・すぐあとの与えるものの記録と合わない")
        # 29. v0.275: ［へんしん］のメタモンについている基本エネルギーカードを、数える・トラッシュするときもどの色としても扱う規約の記録（TR28）。ワザを使ったプレイヤー・
        # ワザ（「版#位置」）・数える・選ぶポケモンの場の番号とその持ち主（ワザを使ったプレイヤー）・要素の種類・聞いた色。同じ番に、そのプレイヤーのワザの宣言があり
        # （ワザの位置が同じか、宣言から記録までに相手のワザを自分のワザとして使う記録 copy_attack がある）、宣言から記録までに、番の終わり・同じ内容の同じ規約の記録が
        # ない（同じワザの同じ要素は 1 回）。数えた数・選べるものは、この規則では確かめない（決定の形はエンジンの状態の確かめが見る）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR28_RULES:
                continue
            player, source, pid, owner, element, color = (e.get(k) for k in ("player", "source", "pokemon_id", "target_owner", "element", "energy_type"))
            ok = (player in (0, 1) and owner == player and type(source) is str and "#" in source and type(pid) is int and element in TR28_ELEMENTS
                  and color in TR28_COLORS)
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                between = [] if declared is None else log[declared + 1:i]
                ok = (declared is not None
                      and (str(log[declared].get("attack_index")) == source.rsplit("#", 1)[1] or any(x["kind"] == "copy_attack" for x in between))
                      and not any(x["kind"] == "turn_end"
                                  or (x["kind"] == "convention_applied" and x.get("convention") in TR28_RULES
                                      and all(x.get(k) == e.get(k) for k in ("source", "pokemon_id", "element", "energy_type")))
                                  for x in between))
            if not ok:
                problems.append(f"{where} の {i} 番の［へんしん］のエネルギーをどの色としても扱う規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"持ち主 {owner!r}・要素 {element!r}・色 {color!r}）が、ワザの宣言・そのあとの記録と合わない")
        # 28. v0.274: 「ダメージを与えた後、…」の効果を、ダメージを与えなかったときも与える規約の記録（TR27）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ダメージを
        # 受けなかったポケモンの場の番号とその持ち主・あとの効果の種類。同じ番に、そのプレイヤーのそのワザ（位置）の宣言があり、宣言から記録までに、番の終わり・きぜつの
        # 記録・そのポケモンへのワザのダメージの記録（量が 1 以上）がない。あとの効果の結果（効果を受けない・その要素のコインなどで起こらないこともある）は、この規則では
        # 確かめない。1 つのワザに「ダメージを与えた後」の効果の要素が 2 つあれば、記録も 2 つになる
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR27_RULES:
                continue
            player, source, pid, owner, element = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("target_owner"), e.get("element")
            ok = player in (0, 1) and owner in (0, 1) and type(source) is str and "#" in source and type(pid) is int and element in TR27_ELEMENTS
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = (declared is not None and str(log[declared].get("attack_index")) == source.rsplit("#", 1)[1]
                      and not any(x["kind"] in ("turn_end", "knock_out")
                                  or (x["kind"] == "damage" and x.get("pokemon_id") == pid and type(x.get("amount")) is int and x["amount"] > 0)
                                  for x in log[declared + 1:i]))
            if not ok:
                problems.append(f"{where} の {i} 番の「ダメージを与えた後」の効果を与える規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"持ち主 {owner!r}・効果 {element!r}）が、ワザの宣言・そのあとの記録と合わない")
        # 47. v0.324: やみのはどう・モクモクの効果の間に、特殊能力を持つポケモンを場に出した・進化させた規約の記録（TR47）。カードの持ち主・カード・経路。その番に効果がはたらいていて（前の
        # trainer_effect_added。消える番まで）、カードが特殊能力を持ち、すぐあとが、同じプレイヤーがそのカードを場に出す（enter）・そのカードに進化させる（evolve）記録
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR47_RULES:
                continue
            player, card, how = e.get("player"), e.get("card"), e.get("element")
            following = log[i + 1] if i + 1 < len(log) else {}
            entered = {following.get(k) for k in ("card", "to_card")} | set(following.get("cards") or ()) if following.get("kind") != "convention_applied" else set()
            ok = (player in (0, 1) and card in state.cards and state.cards[card].owner == player and bool(state.in_play_def(card).powers) and how in ("enter", "evolve")
                  and any(x["kind"] == "trainer_effect_added" and x.get("effect_kind") == "attack_field_power_suppression" and x["turn"] <= e["turn"] <= x["expires_turn"] for x in log[:i])
                  and card in entered and following.get("player") == player and (following["kind"] == "evolve") == (how == "evolve"))
            if not ok:
                problems.append(f"{where} の {i} 番の、場の特殊能力を止める効果の間に出たポケモンの規約の記録（プレイヤー {player!r}・カード {card!r}・経路 {how!r}）が、効果・場に出す記録と合わない")
        # 46. v0.323: 変身の姿が変わって HP がのっているダメージ以下になったポケモンのきぜつの規約の記録（TR46）のうち、element を書く 2 つの経路。
        # source_knocked_out: 同じ番に、番のプレイヤー（記録の player）のワザの宣言があり、記録（続けて 2 つ以上のことがある）のすぐあとに、同時のきぜつ（simultaneous）が、記録の数より多く続き、
        # 記録の持ち主のポケモンのきぜつをふくむ。promoted: 前の出来事（［まきびし］などの反応を除く）が、記録の持ち主の交代（promote_active）で、すぐあとが、そのポケモンだけの
        # きぜつ（timing transform。同時ではない）。timing transform のきぜつは、この記録のすぐあとだけにある
        for i, e in enumerate(log):
            if e["kind"] == "knock_out" and e.get("timing") == "transform" and not (i and log[i - 1].get("element") == "promoted" and log[i - 1].get("convention") in TR46_RULES):
                problems.append(f"{where} の {i} 番の、交代で出して変身したポケモンのきぜつが、その規約の記録のすぐあとにない")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR46_RULES or "element" not in e:
                continue
            player, pid, owner, element = e.get("player"), e.get("pokemon_id"), e.get("target_owner"), e.get("element")
            ok = player in (0, 1) and owner in (0, 1) and type(pid) is int and "source" not in e
            if ok and element == "source_knocked_out":
                same = lambda x: x["kind"] == "convention_applied" and x.get("convention") in TR46_RULES and x.get("element") == element
                first = i
                while first and same(log[first - 1]):
                    first -= 1
                end = i + 1
                while end < len(log) and same(log[end]):
                    end += 1
                batch = log[first:end]
                gone = []
                for x in log[end:]:
                    if x["kind"] != "knock_out" or not x.get("simultaneous"):
                        break
                    gone.append(x)
                ok = (any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:first])
                      and len({x.get("pokemon_id") for x in batch}) == len(batch) < len(gone)
                      and all(sum(k["player"] == side for k in gone) >= sum(x.get("target_owner") == side for x in batch) for side in (0, 1)))
            elif ok and element == "promoted":
                j = i - 1
                while j >= 0 and log[j]["kind"] in ("spikes_damage", "special_condition", "replacement_poison_removed"):
                    j -= 1
                following = log[i + 1] if i + 1 < len(log) else {}
                ok = (player == owner and j >= 0 and log[j]["kind"] == "promote_active" and log[j]["player"] == owner and following.get("kind") == "knock_out"
                      and following.get("player") == owner and following.get("pokemon") == log[j]["pokemon"] and following.get("timing") == "transform"
                      and not following.get("simultaneous"))
            else:
                ok = False
            if not ok:
                problems.append(f"{where} の {i} 番の変身の姿が変わったポケモンのきぜつの規約の記録（プレイヤー {player!r}・ポケモン {pid!r}・持ち主 {owner!r}・経路 {element!r}）が、"
                                "ワザ・交代・きぜつの記録と合わない")
        # 27. v0.273: ワザの処理が終わって変身がもどったポケモンのきぜつを、そのワザのきぜつといっしょに判定する規約の記録（TR26）。ワザを使ったプレイヤー・ワザ（「版#位置」）・
        # もどったポケモンの場の番号とその持ち主。同じ番に、そのプレイヤーのそのワザ（位置）の宣言があり、宣言から記録までに、番の終わり・きぜつの記録・同じポケモンの同じ規約の
        # 記録がない（きぜつの判定の前に 1 匹につき 1 度）。きぜつの判定の結果（こんじょうなどで「きぜつ」しないこともある）は、この規則では確かめない
        for i, e in enumerate(log):
            if not _attack_end_revert(e):  # v0.323: TR46 の規約の、同じ箇所の記録（element を書かない）も
                continue
            player, source, pid, owner = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("target_owner")
            ok = player in (0, 1) and owner in (0, 1) and type(source) is str and "#" in source and type(pid) is int
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = (declared is not None and str(log[declared].get("attack_index")) == source.rsplit("#", 1)[1]
                      and not any(x["kind"] in ("turn_end", "knock_out") or (_attack_end_revert(x) and x.get("pokemon_id") == pid)
                                  for x in log[declared + 1:i]))
            if not ok:
                problems.append(f"{where} の {i} 番の変身がもどったポケモンのきぜつをいっしょに判定する規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・"
                                f"持ち主 {owner!r}）が、ワザの宣言・そのあとの記録と合わない")
        # 26. v0.272: 同じ力（［わるいはどう］）が 2 匹以上ではたらきうるときに 1 つだけはたらく規約の記録（TR25）。ワザを使ったプレイヤー・ワザ（「版#位置」）・候補のポケモンの
        # 場の番号（2 匹以上・重ならない）・コインの記録に書いた持ち主（候補の 1 匹）。同じ番に、そのプレイヤーのワザの宣言があり、宣言から記録までに同じ規約の記録がない。
        # すぐあとが、そのプレイヤーの特殊能力のコイン（その持ち主）。記録から次のワザの宣言・番の終わりまでに、［わるいはどう］の結果の記録がちょうど 1 つ（1 匹ぶん）で、
        # 持ち主・ワザが記録と同じ
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR25_RULES:
                continue
            player, source, pids, pid = e.get("player"), e.get("source"), e.get("pokemon_ids"), e.get("pokemon_id")
            ok = (player in (0, 1) and type(source) is str and "#" in source and isinstance(pids, (list, tuple)) and len(pids) >= 2
                  and all(type(x) is int for x in pids) and len(set(pids)) == len(pids) and type(pid) is int and pid in pids)
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "convention_applied" and x.get("convention") in TR25_RULES for x in log[declared + 1:i])
            if ok:
                coin = log[i + 1] if i + 1 < len(log) else {}
                ok = coin.get("kind") == "coin_flip" and coin.get("source") == "power" and coin.get("player") == player and coin.get("pokemon_id") == pid
            if ok:
                end = next((j for j in range(i + 1, len(log)) if log[j]["kind"] in ("attack", "turn_end")), len(log))
                pulses = [x for x in log[i + 1:end] if x["kind"] == "dark_pulse"]
                ok = len(pulses) == 1 and pulses[0].get("pokemon_id") == pid and pulses[0].get("player") == player and pulses[0].get("effect") == source
            if not ok:
                problems.append(f"{where} の {i} 番の同じ力が 1 つだけはたらく規約の記録（プレイヤー {player!r}・ワザ {source!r}・候補 {pids!r}・持ち主 {pid!r}）が、"
                                "ワザの宣言・すぐあとのコイン・［わるいはどう］の結果の記録と合わない")
        # 25. v0.271: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザで何もしない規約の記録（TR24）。ワザを使ったプレイヤー・ワザ（「版#位置」）・そのポケモンの
        # 持ち主と場の番号・かえるもの（weakness なら持ち主は相手、resistance なら自分）。同じ番に、そのプレイヤーのワザの宣言があり、宣言から記録までに、同じかえるものの
        # 同じ規約の記録がない。その番のそのあとに、同じワザによる、そのポケモンのその持続する効果を与えた記録がない（何もしない）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR24_RULES:
                continue
            player, source, owner, pid, change = e.get("player"), e.get("source"), e.get("target_owner"), e.get("pokemon_id"), e.get("element")
            ok = (player in (0, 1) and type(pid) is int and type(source) is str and "#" in source and change in TR24_EFFECTS
                  and owner == (1 - player if change == "weakness" else player))
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "convention_applied" and x.get("convention") in TR24_RULES and x.get("element") == change
                                                      for x in log[declared + 1:i])
            if ok:
                rest = [x for x in log[i + 1:] if x.get("turn") == e.get("turn")]
                ok = not any(x["kind"] == "persistent_effect_added" and x.get("persistent_effect") == TR24_EFFECTS[change] and x.get("pokemon_id") == pid
                             and x.get("attack") == source for x in rest)
            if not ok:
                problems.append(f"{where} の {i} 番の弱点・抵抗力のないポケモンの規約の記録（プレイヤー {player!r}・ワザ {source!r}・持ち主 {owner!r}・ポケモン {pid!r}・"
                                f"かえるもの {change!r}）が、ワザの宣言・あとの処理と合わない")
        # 24. v0.270: 「とうめい」で受けないと決まったあとの効果を決めるコインを説明どおり投げる規約の記録（TR23）。同じプレイヤーのワザ（attack）のあと・同じ番の中で、そのワザの
        # ダメージの要素の「とうめい」の「おもて」（evade_check・attack_evaded。受けたプレイヤーは target_owner・ポケモンは pokemon_id）のあと。すぐあとが同じプレイヤーの
        # そのワザのコイン（1 枚以上。続けて並ぶ）。コインのあとの同じ番に、そのポケモンの特殊状態の記録・持続する効果を与えた記録はない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR23_RULES:
                continue
            start = max((k for k in range(i) if log[k]["kind"] == "attack"), default=None)
            between = log[start + 1:i] if start is not None else []
            coin = log[i + 1] if i + 1 < len(log) else None
            evade = next((x for x in between if x["kind"] == "evade_check"), None)
            effect = None if evade is None else evade.get("effect")
            evaded = [x for x in between if x["kind"] == "attack_evaded" and x.get("pokemon_id") == e.get("pokemon_id") and x.get("element") == "damage"]
            ok = (start is not None and log[start].get("player") == e.get("player") and log[start].get("turn") == e.get("turn")
                  and not any(x["kind"] in ("turn_end", "turn_start") for x in between)
                  and evade is not None and evade.get("result") == "heads" and evade.get("element") == "damage" and evade.get("player") == e.get("target_owner")
                  and evade.get("pokemon_id") == e.get("pokemon_id") and evade.get("attacker") == e.get("player") and len(evaded) == 1
                  and e.get("element") in TR23_ELEMENTS and e.get("player") in (0, 1) and e.get("target_owner") == 1 - e.get("player")
                  and coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "attack" and coin.get("player") == e.get("player")
                  and coin.get("effect") == effect)
            if ok:
                for x in log[i + 2:]:
                    if x.get("turn") != e.get("turn"):
                        break
                    if x["kind"] in ("special_condition", "poison", "persistent_effect_added") and x.get("pokemon_id") == e.get("pokemon_id"):
                        ok = False
            if not ok:
                problems.append(f"{where} の {e['turn']} 番の「とうめい」のあとの効果を決めるコインの規約の記録が、同じプレイヤーのワザの「とうめい」の「おもて」・ワザのコイン・"
                                f"そのあとの記録と合わない（プレイヤー {e.get('player')}・ポケモン {e.get('pokemon_id')}・要素 {e.get('element')}）")
        # 23. v0.269: ダメージを受けないポケモンへのダメージの量だけを決めるコインを説明どおり投げる規約の記録（TR22）。ワザを使ったプレイヤー・処理しているワザ
        # （「版#位置」）・ダメージを受けないポケモンの場の番号（1 匹以上・重なりなし）。同じ番に、そのプレイヤーのワザの宣言が前にある。すぐあとが、そのワザの
        # コイン（投げるプレイヤーと枚数は説明どおり）。記録のあとの同じ番の、場の番号のあるそのポケモンへのそのワザのダメージの記録に、0 より大きいダメージはない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR22_RULES:
                continue
            player, source, pids = e.get("player"), e.get("source"), e.get("pokemon_ids")
            ok = (player in (0, 1) and type(source) is str and "#" in source and type(pids) is list and bool(pids) and all(type(x) is int for x in pids)
                  and len(set(pids)) == len(pids)
                  and any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i]))
            if ok:
                coin = log[i + 1] if i + 1 < len(log) else None
                ok = (coin is not None and coin["kind"] == "coin_flip" and coin.get("source") == "attack" and coin.get("player") in (0, 1)
                      and coin.get("effect") == source and coin.get("turn") == e.get("turn"))
                for x in log[i + 2:]:
                    if x.get("turn") != e.get("turn"):
                        break
                    if x["kind"] == "damage" and x.get("pokemon_id") in pids and x.get("effect") == source and (x.get("amount") or 0) > 0:
                        ok = False
            if not ok:
                problems.append(f"{where} の {i} 番のダメージを受けないポケモンへのコインを説明どおり投げる規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pids!r}）が、"
                                "ワザの宣言・そのあとのコイン・ダメージの記録と合わない")
        # 21. v0.267: 控えへのダメージに弱点・抵抗力を計算しない規約の記録（TR20）。ワザを使ったプレイヤー・処理しているワザ（「版#位置」）・受ける控えのポケモンの場の番号
        # （1 匹以上・重なりなし）。同じ番に、そのプレイヤーのワザの宣言が前にある。記録のあとの同じ番の、その控えのポケモンへのワザのダメージの記録は、弱点・抵抗力を
        # 計算していない
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR20_RULES:
                continue
            player, source, pids = e.get("player"), e.get("source"), e.get("pokemon_ids")
            ok = (player in (0, 1) and type(source) is str and "#" in source and type(pids) is list and bool(pids) and all(type(x) is int for x in pids)
                  and len(set(pids)) == len(pids))
            if ok:
                ok = any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
            if ok:
                for x in log[i + 1:]:
                    if x.get("turn") != e.get("turn"):
                        break
                    if x["kind"] == "damage" and x.get("pokemon_id") in pids and x.get("effect") == source and (x.get("weakness") or x.get("resistance")):
                        ok = False
            if not ok:
                problems.append(f"{where} の {i} 番の控えへのダメージに弱点・抵抗力を計算しない規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pids!r}）が、"
                                "ワザの宣言・そのあとのダメージの記録と合わない")
        # 20. v0.266: 「オウムがえし」で出すワザに必要なエネルギーを求めない規約の記録（TR19）。ワザを使ったプレイヤー・宣言したワザ（「版#位置」）・ワザを使ったポケモンの
        # 場の番号。同じ番に、そのプレイヤーのワザの宣言がある。すぐあとに、同じプレイヤー・同じポケモン・同じ宣言したワザの、受けたワザに切りかえた記録（``copy_attack``。
        # 受けた番 ``received_turn`` は前の番）がある（1 つのワザに 1 回）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR19_RULES:
                continue
            player, source, pid = e.get("player"), e.get("source"), e.get("pokemon_id")
            ok = player in (0, 1) and type(pid) is int and type(source) is str and "#" in source
            if ok:
                following = log[i + 1] if i + 1 < len(log) else None
                ok = (any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
                      and following is not None and following["kind"] == "copy_attack" and following.get("turn") == e.get("turn")
                      and following.get("player") == player and following.get("pokemon_id") == pid and following.get("effect") == source
                      and following.get("received_turn") == e.get("turn") - 1)
            if not ok:
                problems.append(f"{where} の {i} 番の出すワザのエネルギーを求めない規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}）が、"
                                "ワザの宣言・受けたワザに切りかえた記録と合わない")
        # 19. v0.265: 「相手のポケモンにのっているダメージカウンター」を相手の対戦ポケモンだけで数える規約の記録（TR18）。ワザを使ったプレイヤー・ワザ（「版#位置」）・相手の
        # 対戦ポケモンの場の番号・数えたダメージカウンターの数（0 以上）。同じ番に、そのプレイヤーのワザの宣言があり、宣言から記録までにダメージの記録・同じ規約の記録がない
        # （ダメージの計算のとき。1 つのワザに 1 回）。その番のそのあとの、同じワザによるそのポケモンへの最初のダメージの記録の基本となるダメージ（``steps`` の最初の値）は、
        # 数えた数から決まる値（10 の倍数で、数えた数 × 10 以上）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR18_RULES:
                continue
            player, source, pid, amount = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("amount")
            ok = player in (0, 1) and type(pid) is int and type(source) is str and "#" in source and type(amount) is int and amount >= 0
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "damage" or (x["kind"] == "convention_applied" and x.get("convention") in TR18_RULES)
                                                      for x in log[declared + 1:i])
            if ok:
                dealt = next((x for x in log[i + 1:] if x.get("turn") == e.get("turn") and x["kind"] == "damage" and x.get("player") == 1 - player and x.get("steps")), None)
                if dealt is not None:
                    base = dealt["steps"][0][1]
                    ok = type(base) is int and base % 10 == 0 and base >= amount * 10
            if not ok:
                problems.append(f"{where} の {i} 番の相手の対戦ポケモンのダメージカウンターの規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・数 {amount!r}）が、"
                                "ワザの宣言・ダメージの計算と合わない")
        # 18. v0.264: 色マーカーののっていないポケモンを選んだ「ハイパーテクスチャー」の規約の記録（TR17）。ワザを使ったプレイヤー・ワザ（「版#位置」）・選んだポケモンの持ち主と
        # 場の番号。同じ番に、そのプレイヤーのワザの宣言があり、宣言から記録までに同じ規約の記録がない（1 つのワザに 1 回）。その番のそのあとに、同じワザによる、そのポケモンの
        # 色マーカーの取りのぞき・のせる記録と、色を選んだ記録がない（何もしない）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR17_RULES:
                continue
            player, source, owner, pid = e.get("player"), e.get("source"), e.get("target_owner"), e.get("pokemon_id")
            ok = player in (0, 1) and owner in (0, 1) and type(pid) is int and type(source) is str and "#" in source
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "convention_applied" and x.get("convention") in TR17_RULES for x in log[declared + 1:i])
            if ok:
                rest = [x for x in log[i + 1:] if x.get("turn") == e.get("turn")]
                ok = not any((x["kind"] in ("marker_removed", "marker_added") and x.get("marker") == "color" and x.get("pokemon_id") == pid and x.get("effect") == source)
                             or (x["kind"] == "attack_color_chosen" and x.get("effect") == source) for x in rest)
            if not ok:
                problems.append(f"{where} の {i} 番の色マーカーののっていないポケモンの規約の記録（プレイヤー {player!r}・ワザ {source!r}・持ち主 {owner!r}・ポケモン {pid!r}）が、"
                                "ワザの宣言・あとの処理と合わない")
        # 17. v0.263: こんらんの 20 ダメージをワザによるダメージとして扱う規約の記録（TR16）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ワザを使ったポケモンの場の番号・与えた
        # ダメージ（0 以上）。記録の前の、いちばん近いこんらんのダメージの記録が、同じ番・同じプレイヤー・同じポケモン・同じワザ・同じ量で、規約で計算した印（as_attack_damage）を持つ。
        # 印のあるこんらんのダメージの記録 1 つに、規約の記録が 1 つ（印だけ・記録だけはない）
        marked = [j for j, x in enumerate(log) if x["kind"] == "confusion_damage" and x.get("as_attack_damage")]
        claimed: list[int] = []
        for i, e in enumerate(log):
            if e["kind"] == "confusion_damage" and "as_attack_damage" in e and e["as_attack_damage"] is not True:
                problems.append(f"{where} の {i} 番のこんらんのダメージの記録の印 as_attack_damage が {e['as_attack_damage']!r}（書くなら True）")
            if e["kind"] != "convention_applied" or e.get("convention") not in TR16_RULES:
                continue
            player, source, pid, amount = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("amount")
            ok = player in (0, 1) and type(pid) is int and type(source) is str and "#" in source and type(amount) is int and amount >= 0
            if ok:
                before = max((j for j in range(i) if log[j]["kind"] == "confusion_damage"), default=None)
                hit = log[before] if before is not None else {}
                ok = (before in marked and before not in claimed and hit.get("turn") == e.get("turn") and hit.get("player") == player and hit.get("pokemon_id") == pid
                      and hit.get("effect") == source and hit.get("amount") == amount)
                if ok:
                    claimed.append(before)
            if not ok:
                problems.append(f"{where} の {i} 番のこんらんのダメージの規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・ダメージ {amount!r}）が、"
                                "こんらんのダメージの記録と合わない")
        for j in marked:
            if j not in claimed:
                problems.append(f"{where} の {j} 番のこんらんのダメージの記録に、規約で計算した印があるのに、規約の記録がない")
        # 16. v0.262: 無色がまざるワザの多いエネルギーの数え方の規約の記録（TR15）。ワザを使ったプレイヤー・ワザ（「版#位置」）・ワザを使ったポケモンの場の番号・数えた多い
        # エネルギーの数（0 以上）。同じ番に、そのプレイヤーのワザの宣言があり、宣言から記録までにダメージの記録がない（ダメージの計算のとき。1 つのワザに 1 回）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR15_RULES:
                continue
            player, source, pid, amount = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("amount")
            ok = player in (0, 1) and type(pid) is int and type(source) is str and "#" in source and type(amount) is int and amount >= 0
            if ok:
                declared = max((j for j in range(i) if log[j]["kind"] == "attack" and log[j].get("turn") == e.get("turn") and log[j].get("player") == player), default=None)
                ok = declared is not None and not any(x["kind"] == "damage" or (x["kind"] == "convention_applied" and x.get("convention") in TR15_RULES)
                                                      for x in log[declared + 1:i])
            if not ok:
                problems.append(f"{where} の {i} 番の多いエネルギーの数え方の規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・数 {amount!r}）が、"
                                "ワザの宣言・ダメージの計算と合わない")
        # 15. v0.261: ワザの効果でバトル場のポケモンをもどすときのきぜつの順番の規約の記録（TR14）。ワザを使ったプレイヤー・ワザ（「版#位置」）・もどすポケモンの持ち主と場の番号・
        # 同じワザで HP 以上のポケモンの場の番号（1 匹以上。もどすポケモンは入らない）。同じ番に、そのプレイヤーのワザの宣言がある。すぐあとに、同じポケモンを同じワザの効果で
        # 山札・手札にもどす記録がある。同じ番のそのあとのきぜつの処理より前に、バトル場に出す記録がない（きぜつの処理が先）
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR14_RULES:
                continue
            player, source, pid, ids = e.get("player"), e.get("source"), e.get("pokemon_id"), e.get("pokemon_ids")
            ok = (player in (0, 1) and e.get("target_owner") in (0, 1) and type(pid) is int and type(source) is str and "#" in source
                  and isinstance(ids, (list, tuple)) and len(ids) >= 1 and all(type(v) is int for v in ids) and pid not in ids)
            if ok:
                following = log[i + 1] if i + 1 < len(log) else None
                ok = (any(x["kind"] == "attack" and x.get("turn") == e.get("turn") and x.get("player") == player for x in log[:i])
                      and following is not None and following["kind"] in ("return_in_play_to_deck", "return_in_play_to_hand")
                      and following.get("player") == e.get("target_owner") and following.get("pokemon_id") == pid and following.get("effect") == source)
            if ok:
                for x in log[i + 1:]:
                    if x.get("turn") != e.get("turn") or x["kind"] == "knock_out":
                        break
                    if x["kind"] == "promote_active":
                        ok = False
                        break
            if not ok:
                problems.append(f"{where} の {i} 番のきぜつの順番の規約の記録（プレイヤー {player!r}・ワザ {source!r}・ポケモン {pid!r}・HP 以上 {ids!r}）が、"
                                "ワザの宣言・もどす記録・きぜつの処理とバトル場に出す順番と合わない")
        # 11. v0.257: 決まった数に選べるものが足りないときの規約の記録。数は 0 ≦ 選べる数 = 処理する数 < 必要な数。発生元（source）は、同じ番にそのプレイヤーが使った
        # トレーナーの版か、そのプレイヤーのワザ（「版#位置」。同じ番にワザの宣言がある）。すぐあとの出来事が、カードをまとめて書く種類（手札を山札にもどす・トレーナーで
        # はがす・トラッシュから手札に加える）なら、その枚数は処理する数。山札から見せて手札に加える出来事なら、続く枚数が処理する数
        for i, e in enumerate(log):
            if e["kind"] != "convention_applied" or e.get("convention") not in TR10_RULES:
                continue
            counts = (e.get("required"), e.get("available"), e.get("processed"))
            player, source = e.get("player"), e.get("source")
            ok = (player in (0, 1) and e.get("target_owner") in (0, 1) and all(type(v) is int for v in counts) and 0 <= counts[1] < counts[0]
                  and counts[1] == counts[2] and type(source) is str)
            if ok:
                earlier = [x for x in log[:i] if x.get("turn") == e.get("turn") and x.get("player") == player]
                if "#" in source:
                    ok = any(x["kind"] == "attack" for x in earlier)
                else:
                    ok = any(x["kind"] == "play_trainer" and x.get("card") in state.cards and state.cards[x["card"]].card_id == source for x in earlier)
            following = log[i + 1] if i + 1 < len(log) else None
            if ok and following is not None and following["kind"] in TR10_GROUPED_KINDS:
                ok = len(following.get("cards", ())) == counts[2] and following.get("player") == e.get("target_owner")
            elif ok and following is not None and following["kind"] == "reveal_from_deck":
                run = 0
                while i + 1 + run < len(log) and log[i + 1 + run]["kind"] == "reveal_from_deck" and log[i + 1 + run].get("player") == e.get("target_owner"):
                    run += 1
                ok = run == counts[2]
            if not ok:
                problems.append(f"{where} の {e['turn']} 番の決まった数の不足の規約の記録が、使ったトレーナー・ワザの、あるだけ（処理する数）の処理の前にない"
                                f"（プレイヤー {player}・領域の持ち主 {e.get('target_owner')}・発生元 {source}・必要 {counts[0]}・選べる {counts[1]}・処理 {counts[2]}）")
        # 4. 枚数の不足の規約の記録の場所（ワザ・トレーナーの使用のあと、番の終わりの前）
        last_use = None
        for e in log:
            if e["kind"] in ("attack", "play_trainer"):
                last_use = e
            elif e["kind"] in ("turn_end", "pokemon_check"):
                last_use = None
            elif e["kind"] == "convention_applied" and e.get("convention") == "PC-COIN-COUNT-SHORT" and (
                    last_use is None or S2A_SHORT_ELEMENTS.get(e.get("code")) != e.get("element") or e.get("player") != last_use.get("player")):
                problems.append(f"{where} の {e['turn']} 番の枚数の不足の規約の記録が、ドライアップ・怪電波マシーンを使ったプレイヤーの使用の中にない")
    return problems


V129_QUIZ = ("GD5-016",)


def v129_problems(state) -> list[str]:
    """v0.129（docs/blaines-quiz-heights-v0.129.md 7 章）: カツラのクイズ その1を、ログから組み立てて照らす（エンジンの不変条件とは別に、ログと身長の参照値の写しだけから）。

    - 使ってからトラッシュするまでの並びが、置く（``quiz_card_set``。置いたカードは使ったプレイヤーだけが見る）→ 名前（``quiz_name_hint``。置いたカードの印刷の名前だけ）→ 答え
      （``quiz_height_answer``。相手プレイヤーの 1 以上の整数 cm）→ 表にする（``quiz_height_reveal``）→ 引く（正解なら相手プレイヤー、正解でないなら使ったプレイヤー。山札の
      残りが足りなければ引けるだけ。2 枚まで）→ 手札にもどす（``set_aside_returned``。全員に見せる）→ トラッシュ。答えの前に、置いたカードの id・図鑑番号・身長のログがない
    - 正解は、答えの cm と、置いたカードの全国図鑑番号（ちょうど 1 つ）の参照値が同じこと。表にしたログの図鑑番号・身長・名前が置いたカードのもの"""
    heights = load_species_heights().by_dex
    log = list(state.log)
    problems: list[str] = []
    for i, e in enumerate(log):
        if e["kind"] != "play_trainer" or state.cards[e["card"]].card_id not in V129_QUIZ:
            continue
        window = []
        for later in log[i + 1:]:
            window.append(later)
            if later["kind"] in ("discard_trainer", "halted", "game_end", "trainer_blocked") or (later["kind"] == "play_trainer" and later["card"] != e["card"]):
                break
        window, blocked = _without_reaction_steps(window)  # v0.132: 相手の［ちえくらべ］の答え・コイン・判定（効果の前の段階）
        if blocked:
            continue  # v0.132: 「おもて」で使えず山札の上（効果を処理していない。並びは v132_problems）
        # 錯乱ジム（v0.57）: 使う前のスタジアムのコイン・問いの答え。相手が借りて使えば、借りたプレイヤーが「あなた」（使ったプレイヤー）
        lead = 0
        while lead < len(window) and (window[lead]["kind"] in ("chaos_check", "chaos_answered")
                                      or (window[lead]["kind"] == "coin_flip" and window[lead].get("source") == "stadium")):
            lead += 1
        borrowed = [w for w in window[:lead] if w["kind"] == "chaos_answered" and w.get("accepted")]
        user = borrowed[-1]["player"] if borrowed else e["player"]
        window = window[lead:]
        kinds = [w["kind"] for w in window]
        if not window or window[-1]["kind"] != "discard_trainer" or window[-1].get("card") != e["card"]:
            waiting = state.trainer_in_use is not None and state.trainer_in_use.card == e["card"]
            if waiting and kinds in ([], ["quiz_card_set", "quiz_name_hint"]):
                continue  # 置くカード・答えを待っている（使い終えていない）
            problems.append(f"{e['turn']} 番のカツラのクイズ その1 の使用が、トラッシュで終わっていない {kinds}")
            continue
        expected = ["quiz_card_set", "quiz_name_hint", "quiz_height_answer", "quiz_height_reveal"]
        if kinds[:4] != expected or kinds[-2:] != ["set_aside_returned", "discard_trainer"] or any(k != "draw" for k in kinds[4:-2]) or len(kinds) > 7:
            problems.append(f"{e['turn']} 番のカツラのクイズ その1 の並び {kinds} が、置く → 名前 → 答え → 表にする → 引く → もどす → トラッシュではない")
            continue
        placed, hint, answer, reveal = window[:4]
        draws = window[4:-2]
        returned = window[-2]
        definition = state.printed_def(placed["card"])
        dex = definition.dex
        height = heights.get(dex[0]) if len(dex) == 1 else None
        if placed["player"] != user or definition.category != "pokemon" or height is None:
            problems.append(f"{e['turn']} 番に置いたカード {placed['card']} が、使ったプレイヤーの、参照値のある「ポケモン」のカードではない")
            continue
        if set(hint) != {"kind", "turn", "player", "name", "trainer_card"} or hint["name"] != definition.name_ja or hint["player"] != user:
            problems.append(f"{e['turn']} 番に伝えた名前 {hint.get('name')!r} が、置いたカードの名前だけではない")
        value = answer.get("answer_cm")
        if answer["player"] != 1 - user or type(value) is not int or value < 1 or set(answer) != {"kind", "turn", "player", "answer_cm", "trainer_card"}:
            problems.append(f"{e['turn']} 番の身長の答え {answer!r} が、相手プレイヤーの 1 以上の整数 cm ではない")
            continue
        correct = value == height.height_cm
        if (reveal["player"], reveal["card"], reveal["card_id"], reveal["name"], reveal["dex"], reveal["height_cm"], reveal["correct"]) != (
                user, placed["card"], state.cards[placed["card"]].card_id, definition.name_ja, height.dex, height.height_cm, correct):
            problems.append(f"{e['turn']} 番に表にしたカード・正解 {dict(reveal)!r} が、置いたカード・答え・参照値と合わない")
        drawer = 1 - user if correct else user
        if any(d["player"] != drawer for d in draws) or sum(len(d["cards"]) for d in draws) > 2 or len(draws) > 1:
            problems.append(f"{e['turn']} 番のクイズで引いた {[(d['player'], len(d['cards'])) for d in draws]} が、{'正解' if correct else '正解でない'}のときのプレイヤー {drawer} の 2 枚までではない")
        if tuple(returned["cards"]) != (placed["card"],) or returned["player"] != user or "cards" not in returned.get("face_up", ()):
            problems.append(f"{e['turn']} 番に手札にもどしたカード {returned['cards']} が、表にした置いたカードではない")
    return problems


V130_SWAP = ("PR1-027",)


def _without_reaction_steps(window: list[dict]) -> tuple[list[dict], bool]:
    """v0.132: 手札から使ったトレーナーの play_trainer のあとの並び ``window`` の先頭から、相手の［ちえくらべ］の答え・コイン・判定を除いたものと、「おもて」で使えず山札の上に置いたか。"""
    lead = 0
    while lead < len(window) and (window[lead]["kind"] in ("trainer_reaction_answered", "trainer_reaction_check")
                                  or (window[lead]["kind"] == "coin_flip" and window[lead].get("source") == "power" and lead
                                      and window[lead - 1]["kind"] == "trainer_reaction_answered")):
        lead += 1
    rest = window[lead:]
    return rest, bool(rest) and rest[0]["kind"] == "trainer_blocked"


def _zone_holders(state) -> dict[int, int]:
    """v0.130: 今の状態で、カードがあるゾーンの持ち主（uid → プレイヤー）。山札・手札・サイド・トラッシュ・場（重なり・ついているカード・のせたカード）・置いておく場所・使用中の
    トレーナー（持ち主）・場のスタジアム（出したプレイヤー）。カードの表の所有者の値は読まない。"""
    holders: dict[int, int] = {}
    for player, p in enumerate(state.players):
        for uid in (*p.deck, *p.hand, *p.prizes, *p.discard):
            holders[uid] = player
        for pokemon in p.in_play():
            for uid in (pokemon.card, *pokemon.evolution_stack, *pokemon.energy, *(t.card for t in pokemon.trainers),
                        *(() if pokemon.disguise is None else (pokemon.disguise,))):
                holders[uid] = player
    for group in state.set_aside:
        for uid in group.cards:
            holders[uid] = group.owner
    for used in (*state.trainer_stack, *(() if state.trainer_in_use is None else (state.trainer_in_use,))):
        holders[used.card] = used.player
    if state.stadium is not None:
        holders[state.stadium.card] = state.stadium.owner
    return holders


def v130_problems(state) -> list[str]:
    """v0.130（docs/trade-please-ownership-v0.130.md 9 章）: とりかえっこプリーズと対戦の中の所有者を、ログから組み立てて照らす（エンジンの不変条件・所有者の値とは別に）。

    - 使ってからトラッシュするまでの並びが、見る（使ったプレイヤーが相手の手札）→ 選ぶ（take）→ 見る（相手が使ったプレイヤーの手札）→ 選ぶ（give）→ 答え（相手）→ 交換（オーケー。
      選んだ 2 枚）か引く（オーケーでない。使ったプレイヤーが 2 枚まで）→ トラッシュ（持ち主のトラッシュ）
    - 所有者は、対戦開始時の持ち主（デッキリストの並びの uid の付け方）から始め、交換のログの 2 枚だけを受け取ったプレイヤーに変えて組み立て直す。組み立て直した所有者が、今の状態の
      カードのあるゾーンの持ち主・カードの表の所有者と同じ。出所は所有者の変わったカードだけが持ち、対戦開始時の持ち主と同じ。変更の記録（ownership_changes）が交換のログと同じ
    """
    log = list(state.log)
    problems: list[str] = []
    for i, e in enumerate(log):
        if e["kind"] != "play_trainer" or state.cards[e["card"]].card_id not in V130_SWAP:
            continue
        window = []
        for later in log[i + 1:]:
            window.append(later)
            if later["kind"] in ("discard_trainer", "halted", "game_end", "trainer_blocked") or (later["kind"] == "play_trainer" and later["card"] != e["card"]):
                break
        window, blocked = _without_reaction_steps(window)  # v0.132: 相手の［ちえくらべ］の答え・コイン・判定（効果の前の段階）
        if blocked:
            continue  # v0.132: 「おもて」で使えず山札の上（効果を処理していない。並びは v132_problems）
        lead = 0
        while lead < len(window) and (window[lead]["kind"] in ("chaos_check", "chaos_answered")
                                      or (window[lead]["kind"] == "coin_flip" and window[lead].get("source") == "stadium")
                                      or (window[lead]["kind"] == "discard_from_hand" and "stadium_card" in window[lead])):
            lead += 1
        if any(w["kind"] == "chaos_answered" and w.get("accepted") for w in window[:lead]):
            problems.append(f"{e['turn']} 番のとりかえっこプリーズを、錯乱ジムで相手が借りて使った（UQ-CHAOS-GYM-BORROWED-TURN で止めるはず）")
            continue
        user = e["player"]
        declined_borrow = any(w["kind"] == "chaos_answered" and not w.get("accepted") for w in window[:lead])
        window = window[lead:]
        kinds = [w["kind"] for w in window]
        head = ["look_at_hand", "exchange_selected", "look_at_hand", "exchange_selected", "request_answered"]
        if declined_borrow:
            # 錯乱ジムの「うら」で使ったプレイヤーは使えず、相手もかわりに使わなかった: 使わなかったカードは、すぐ持ち主のトラッシュに行く（下の所有者の照らしで確かめる）
            if kinds != ["discard_trainer"] or window[0].get("card") != e["card"]:
                problems.append(f"{e['turn']} 番のとりかえっこプリーズを錯乱ジムで使えず、相手も使わなかったのに、そのあとが {kinds}")
            continue
        if not window or window[-1]["kind"] != "discard_trainer" or window[-1].get("card") != e["card"]:
            waiting = state.trainer_in_use is not None and state.trainer_in_use.card == e["card"]
            if waiting and kinds in ([], head[:1], head[:3], head[:4]):  # v0.132: [] は相手の［ちえくらべ］の答えを待っている
                continue  # 選ぶ・答えを待っている（使い終えていない）
            if any(w["kind"] == "chaos_not_borrowable" for w in window) and kinds[-1:] == ["discard_trainer"]:
                continue  # 錯乱ジムの「うら」で使えなかった（持ち主のトラッシュ。下の所有者の照らしで確かめる）
            problems.append(f"{e['turn']} 番のとりかえっこプリーズの使用が、トラッシュで終わっていない {kinds}")
            continue
        if kinds[:5] != head or kinds[-1] != "discard_trainer" or not (kinds[5:-1] in (["cards_exchanged"], [], ["draw"])):
            problems.append(f"{e['turn']} 番のとりかえっこプリーズの並び {kinds} が、見る → 選ぶ → 見る → 選ぶ → 答え → 交換か引く → トラッシュではない")
            continue
        look1, take, look2, give, answer = window[:5]
        rest = window[5:-1]
        if (look1["player"], look1["owner"], look2["player"], look2["owner"]) != (user, 1 - user, 1 - user, user):
            problems.append(f"{e['turn']} 番のとりかえっこプリーズの手札を見たプレイヤーが、使ったプレイヤー → 相手の順ではない")
        if (take["player"], take["stage"], take["card"] in look1["cards"], give["player"], give["stage"], give["card"] in look2["cards"]) != (
                user, "take", True, 1 - user, "give", True):
            problems.append(f"{e['turn']} 番のとりかえっこプリーズで選んだカードが、それぞれ見た相手の手札のカードではない")
        if answer["player"] != 1 - user:
            problems.append(f"{e['turn']} 番のとりかえっこプリーズの答えが、相手プレイヤーのものではない")
        if answer.get("accepted"):
            if [w["kind"] for w in rest] != ["cards_exchanged"] or (rest[0]["given_card"], rest[0]["taken_card"], rest[0]["player"]) != (give["card"], take["card"], user):
                problems.append(f"{e['turn']} 番のオーケーの答えのあとが、選んだ 2 枚の交換ではない {[w['kind'] for w in rest]}")
        elif any(w["kind"] != "draw" or w["player"] != user for w in rest) or sum(len(w["cards"]) for w in rest) > 2:
            problems.append(f"{e['turn']} 番のオーケーでない答えのあとが、使ったプレイヤーの 2 枚までのドローではない {[w['kind'] for w in rest]}")
    # 所有者の組み立て直し
    try:
        initial = initial_owners(state)
    except ValueError as error:
        return problems + [str(error)]
    owner = dict(initial)
    changes = []
    for index, e in enumerate(log):
        if e["kind"] == "cards_exchanged":
            player = e["player"]
            for card, previous, new, origin in e["ownership"]:
                if owner.get(card) != previous or new != 1 - previous or origin != initial.get(card):
                    problems.append(f"{e['turn']} 番の交換 {e['exchange']} のカード {card} の所有者の変更 {(previous, new, origin)} が、組み立て直した持ち主 {owner.get(card)}・出所と合わない")
                owner[card] = new
                changes.append((card, state.cards[card].card_id, previous, new, origin, e["turn"], e["trainer_card"], e["exchange"]))
            if {x[0] for x in e["ownership"]} != {e["given_card"], e["taken_card"]} or len(e["ownership"]) != 2 or player not in (0, 1):
                problems.append(f"{e['turn']} 番の交換 {e['exchange']} の所有者の変更が、交換した 2 枚のものではない")
        elif e["kind"] == "discard_trainer" and e.get("card") in state.cards and state.cards[e["card"]].card_id in V130_SWAP and e["player"] != owner.get(e["card"]):
            problems.append(f"{e['turn']} 番にとりかえっこプリーズ {e['card']} をトラッシュしたプレイヤー {e['player']} が、組み立て直した持ち主 {owner.get(e['card'])} ではない")
    recorded = [(c.card, c.card_id, c.previous, c.owner, c.origin, c.turn, c.trainer_card, c.exchange) for c in state.ownership_changes]
    if recorded != changes:
        problems.append(f"所有者の変更の記録 {recorded} が、交換のログから組み立てた変更 {changes} と違う")
    holders = _zone_holders(state)
    changed = {c[0] for c in changes}
    for uid, card in state.cards.items():
        if card.owner != owner[uid]:
            problems.append(f"カード {uid} の所有者 {card.owner} が、組み立て直した持ち主 {owner[uid]} と違う")
        if holders.get(uid, owner[uid]) != owner[uid]:
            problems.append(f"カード {uid} が、組み立て直した持ち主 {owner[uid]} でないプレイヤー {holders.get(uid)} のゾーンにある")
        if getattr(card, "origin", None) != (initial[uid] if uid in changed else None):
            problems.append(f"カード {uid} の出所 {getattr(card, 'origin', None)} が、組み立て直した出所 {initial[uid] if uid in changed else None} と違う")
    return problems


def v127_problems(state) -> list[str]:
    """v0.127（docs/deferred-shortage-user-promos-v0.127.md 8 章）: ドライアップ・怪電波マシーンと途中停止を、ログから組み立てて状態と照らす（エンジンの不変条件とは別に、ログだけから数える）。

    - ドライアップ（宣言からワザの終わりまで）: 「うら」が出るまでのコインの最後の並びの「おもて」の数 H と、トラッシュした「水」エネルギーカードの数が同じ（途中停止した宣言はトラッシュが 0）。
      トラッシュしたカードは 1 匹のポケモン（選んだポケモン）の「水」エネルギーカード
    - 怪電波マシーン（使ってからトラッシュするまで）: 最後の並びの「おもて」の数と、相手の手札にもどした数が同じ。使い終えたら同じ番の ``discard_trainer`` のあと番を終える
    - 途中停止（ログの ``halted`` に ``interrupted``）: 状態の ``Halt.interruption`` とちょうど対応し、最後のログ。止めた宣言・使用のあとに、トラッシュ・手札にもどす・使用中のカードのトラッシュ・
      番の終わり・ポケモンチェック・サイド・きぜつ・別の宣言がない（番が進んでいない）。必要な数が最後の並びの「おもて」の数で、処理できる数が状態の対象の数（ドライアップは選んだポケモンの
      「水」エネルギーカード、怪電波マシーンは相手の対戦ポケモンのエネルギーカード）と同じで、必要な数より少ない（不足が本当にある）。怪電波マシーンなら使用中のカードが残り、トラッシュに
      ない。通常の停止・終局のログに ``interrupted`` はない"""
    from kyuura_engine.effects import attached_typed_energy_cards

    log = list(state.log)
    if not any(state.cards[uid].card_id in V127_MOLTRES + (V127_TWM,) for uid in state.cards):
        if any(e["kind"] == "halted" and e.get("interrupted") for e in log) or (state.halt is not None and state.halt.interruption is not None):
            return ["途中停止を許すカードのない対戦に、途中停止の記録がある"]
        return []
    problems: list[str] = []
    record = state.halt.interruption if state.halt is not None else None
    marked = [i for i, e in enumerate(log) if e["kind"] == "halted" and e.get("interrupted")]
    if (record is None) != (not marked) or len(marked) > 1 or (marked and marked[0] != len(log) - 1):
        problems.append(f"途中停止のログ {marked} と状態の記録 {record is not None} が対応しない（最後のログの 1 つだけ）")
        return problems
    halted_at = marked[0] if marked else None
    closers = ("attack", "turn_end", "turn_start", "pokemon_check", "take_prize", "knock_out", "play_trainer", "game_end", "halted")
    for i, e in enumerate(log):
        if e["kind"] == "attack" and (e.get("card_id") or state.cards[e["pokemon"]].card_id) in V127_MOLTRES and e.get("attack_index") == 0:
            window = []
            for later in log[i + 1:]:
                if later["kind"] in closers:
                    break
                window.append(later)
            interrupted = halted_at is not None and halted_at == i + 1 + len(window) and record.source.startswith(e.get("card_id") or state.cards[e["pokemon"]].card_id)
            own = [later for later in window if later["kind"] != "coin_flip" or (later.get("source") == "attack" and str(later.get("effect", "")).split("#")[0] in V127_MOLTRES)]
            heads = _v127_final_heads(own)  # こんらんのコインなど、ほかのコインは数えない
            discards = [later for later in window if later["kind"] == "discard_attached_energy" and str(later.get("effect", "")).split("#")[0] in V127_MOLTRES]
            if heads is None and not interrupted:
                if any(later["kind"] == "coin_flip" for later in own) or discards:
                    problems.append(f"{e['turn']} 番のドライアップのコインが、「うら」が出るまでの並びではない")
                continue
            if interrupted:
                if discards or heads != record.required:
                    problems.append(f"{e['turn']} 番の途中停止したドライアップで、トラッシュがある・必要な数 {record.required} が最後の「おもて」の数 {heads} と違う")
                continue
            expected = _s2a_short_count(window, heads, "discard_water_energy_cards", problems, e["turn"])  # v0.143: あるだけ処理した数（規約がなければ H）
            if len(discards) != expected or len({d["pokemon_id"] for d in discards}) > 1 or any(not state.printed_def(d["energy"]).is_basic_energy
                                                                                            or state.printed_def(d["energy"]).provides.value != "water" for d in discards):
                problems.append(f"{e['turn']} 番のドライアップでトラッシュしたカード {[d['energy'] for d in discards]} が、選んだ 1 匹の「水」エネルギーカード {expected} 枚（「おもて」{heads}）ではない")
        elif e["kind"] == "play_trainer" and state.cards[e["card"]].card_id == V127_TWM:
            window = []
            for later in log[i + 1:]:
                window.append(later)
                if later["kind"] in ("discard_trainer", "halted") and later.get("card", e["card"]) == e["card"]:
                    break
            end = window[-1] if window else {}
            heads = _v127_final_heads([w for w in window if w["kind"] != "coin_flip" or (w.get("source") == "trainer" and w.get("card") == e["card"])])
            returned = [uid for w in window if w["kind"] == "trainer_return_energy" and w.get("trainer_card") == e["card"] for uid in w["cards"]]
            if end.get("kind") == "halted" and end.get("interrupted"):
                if returned or heads != record.required or state.trainer_in_use is None or state.trainer_in_use.card != e["card"] or e["card"] in state.players[e["player"]].discard:
                    problems.append(f"{e['turn']} 番の途中停止した怪電波マシーンで、もどした・使用中のカードがない・必要な数が最後の「おもて」の数と違う")
            elif end.get("kind") == "discard_trainer":
                rest = log[i + 1 + len(window):]
                expected = _s2a_short_count(window, heads, "return_energy_cards_to_hand", problems, e["turn"])  # v0.143
                if heads is None or len(returned) != expected:
                    problems.append(f"{e['turn']} 番の怪電波マシーンでもどした枚数 {len(returned)} が「おもて」の数 {heads} と違う")
                if rest and not (rest[0]["kind"] == "trainer_turn_end" and rest[0].get("player") == e["player"]):
                    problems.append(f"{e['turn']} 番の怪電波マシーンを使い終えたあと、番を終えていない（{rest[0]['kind']}）")
    if record is not None:
        found = state.find_pokemon(record.target)
        if found is None or found[0] != record.target_owner:
            problems.append(f"途中停止の対象 {record.target} が状態にない")
        else:
            pokemon = found[1]
            if record.element == "discard_water_energy_cards":
                available = len(attached_typed_energy_cards(state, pokemon, __import__("kyuura_engine.cards", fromlist=["EnergyType"]).EnergyType.WATER))
            else:
                available = len([uid for uid in pokemon.energy if state.card_def(uid).category == "energy"])
            if available != record.available or not record.required > available:
                problems.append(f"途中停止の処理できる数（状態 {available}・記録 {record.available}）が、必要な数 {record.required} より少なくない")
        start = max((i for i, e in enumerate(log) if e["kind"] in ("attack", "play_trainer") and e.get("player") == record.player), default=None)
        if start is None or any(e["kind"] in ("turn_end", "turn_start", "pokemon_check", "take_prize", "knock_out", "discard_trainer") for e in log[start + 1:]):
            problems.append("途中停止の宣言・使用のあとに、番の終わり・ポケモンチェック・サイド・きぜつ・使用中のカードのトラッシュがある（番が進んだ）")
        if state.current_player != record.player or (start is not None and log[start]["turn"] != state.turn_number):
            problems.append("途中停止の状態の番が、止めた宣言・使用の番ではない")
    return problems


def _card_values(node, found: set) -> set:
    """観測（辞書・並び）の中の、カードの項目（``"card"``）の値（カードの uid）をすべて集める（v0.47）。"""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "card" and isinstance(value, int):
                found.add(value)
            else:
                _card_values(value, found)
    elif isinstance(node, (list, tuple)):
        for value in node:
            _card_values(value, found)
    return found


def _face_up_from_log(state) -> set[int]:
    """v0.63: ログから組み立てた、いまおもてのサイドのカード（prizes_revealed で加え、サイドをはなれたログで除く）。"""
    face_up: set[int] = set()
    for e in state.log:
        kind = e["kind"]
        if kind == "prizes_revealed":
            face_up.update(e["cards"])
        elif kind == "prize_revealed":
            face_up.add(e["card"])  # v0.80: カードめくりゲーム
        elif kind == "prizes_to_deck":
            face_up.difference_update(e["cards"])  # v0.80: にせオーキドの発明（サイドをはなれた）
        elif kind in ("take_prize", "trainer_take_prize"):
            face_up.discard(e["card"])
        elif kind == "swap_prize_with_hand":
            face_up.discard(e["to_hand"])
        elif kind == "swap_prize_with_deck_top" and "face_up_card" in e:
            face_up.discard(e["face_up_card"])
    return face_up


# v0.126: フラッシュでおもてにしたカードが、そのあと山札を動かないままでいるかを見るとき、カードを動かさないログ（見る・並べかえる・公開のおもて）
_FACE_UP_STILL = frozenset({"look_at_deck_top", "arrange_deck_top", "look_at_card", "reveal_deck_top", "flash_face_up", "face_up_deck_top"})


def face_up_deck_from_log(state) -> set[int]:
    """v0.126: ログから組み立てた、いまおもての山札のカード（エンジンの ``faceup`` を読まない）。フラッシュの並べかえ（``arrange_deck_top`` のすぐあとの ``flash_face_up``。
    その持ち主の前のおもてのカードはなくなり、並べた 5 枚がおもて）で加え、その持ち主の山札を切ったら（``shuffle``）すべて除く。おもてにしたあと、カードを動かさないログ
    （見る・並べかえる）のほかで uid が出たカードは山札をはなれた（引いた・取った・トラッシュした）ので除く。最後に、いま山札にないカードを除く。"""
    marks: dict[int, int] = {}  # uid → 持ち主
    prior = None
    for e in state.log:
        kind = e["kind"]
        if kind == "flash_face_up" and prior is not None and prior["kind"] == "arrange_deck_top" and prior["owner"] == e["owner"]:
            marks = {uid: o for uid, o in marks.items() if o != e["owner"]}
            marks.update({uid: e["owner"] for uid in prior["cards"]})
        elif kind == "shuffle":
            marks = {uid: o for uid, o in marks.items() if o != e["player"]}
        elif kind not in _FACE_UP_STILL and marks:
            named = _card_values(dict(e), set()) | {uid for name in ("cards", "discarded", "energy") if isinstance(e.get(name), (list, tuple)) for uid in e[name] if isinstance(uid, int)}
            for uid in named & set(marks):
                del marks[uid]
        prior = e
    in_decks = {uid for p in state.players for uid in p.deck}
    return {uid for uid in marks if uid in in_decks}


# v0.299（docs/audit-deck-none-reason-v0.299.md）: 山札からつけなかった理由（attach_energy_from_deck_none の reason）のうち、公開の情報で決まるもの（v0.150。つけることを防ぐ効果・
# 控えがいない・「おもて」がない・つけられるポケモンがいない・数が 0）。監査が独立に持つ表（エンジンの観測の表を読まない）。ここにない理由（選ばなかった
# declined・山札に選べるカードがない no_candidates など。山札の中身の情報）は本人だけ
PUBLIC_DECK_NONE_REASONS = frozenset({"attach_prevented", "no_bench", "no_heads", "no_target", "no_count"})


def _sees_private(event: dict, viewer) -> bool:
    """v0.47: 見えない項目のあるログのイベントで、その項目が ``viewer`` に見えてよいか（observation.PRIVATE_FIELDS とは別に、イベントの意味から書き直した規則）。"""
    kind = event["kind"]
    if kind == "attach_energy_from_deck_none" and event.get("reason") in PUBLIC_DECK_NONE_REASONS:
        return True
    if kind == "game_created":
        return False  # seed から山札の並び・コインがわかる
    if kind == "look_at_card":
        return viewer is not None and (viewer == event["player"] or (event["zone"] == "hand" and viewer == event["owner"]))
    if kind == "take_deck_top":
        return event.get("destination") == "discard" or (viewer is not None and viewer in (event.get("looker"), event.get("player")))
    if kind == "look_at_hand":
        return viewer is not None and viewer in (event["player"], event["owner"])  # v0.54: スパイ作戦（見たプレイヤーと、自分の手札を知っている持ち主）
    if kind == "opponent_hand_to_deck":
        return viewer is not None and viewer in (event["player"], event["looker"])  # v0.55: ロケット団のおねーさん（持ち主と、見て選んだプレイヤー）
    if kind == "exchange_selected":
        return viewer is not None and viewer in (event["player"], event["owner"])  # v0.130: とりかえっこプリーズで選んだカード（選んだプレイヤーと、手札の持ち主）
    if kind == "cards_exchanged":
        return viewer is not None and viewer in (event["player"], event["opponent"])  # v0.130: 交換したカード・所有者の変更（交換した 2 人。観戦者には見せない）
    if kind == "set_aside_hand":
        return False  # v0.63: くすぐりマシーンで置いたカードは、だれも見られない（持ち主も）
    if kind == "prizes_to_deck":
        return viewer is not None and viewer == event["looker"]  # v0.80: にせオーキドの発明（サイドを見たプレイヤーだけ。サイドの持ち主は見ていない）
    if kind in ("attack_evaded", "damage_guard_check", "reflect_shield_check", "timed_damage_guard_check"):
        # v0.95: 受けなかったダメージの量。基本となるダメージが見た手札の中身で決まるワザ（印 amount_private）なら、見たプレイヤーと手札の持ち主（対戦するプレイヤー）だけ
        # v0.109: 受けるときのコインで防ぐ期限つきの効果の判定（timed_damage_guard_check）も同じ
        return not event.get("amount_private") or viewer is not None
    return viewer is not None and viewer == event.get("player")


def _shift_color_keeps(state) -> bool:
    """v0.286（docs/play-convention-tr37-v0.286.md）: 状態の規約集合が、［へんしょく］で変えた色が続く続行規約 PC-SHIFT-COLOR-KEEPS@1 を持つか（エンジンの
    ``effects.shift_duration_continuation`` とは別に、状態の規約集合の中身から求める）。持つなら、いちばん上のカードが使ったときと同じ記録の色は、使った番のあと・ベンチに
    もどったあと・この力が消えているあいだも、1 つの読み方。"""
    identity = getattr(state, "conventions", None)
    return ("PC-SHIFT-COLOR-KEEPS", 1) in {(m, v) for m, v, _ in getattr(identity, "members", ())}


def _effective_from_state(state, pokemon) -> dict:
    """v0.48: 観測と照らす、場のポケモンの今有効な最大HP・色・弱点・抵抗力（エンジンの問い合わせ ``effects.max_hp`` などとは別に、状態の持続する効果・いちばん上の
    カードの特殊能力・特殊状態・かがくへんかガス・［へんしょく］の記録から求める。観測の形の値）。"""
    from kyuura_engine.continuous import power_suppressed

    definition = _form_from_state(state, pokemon)  # v0.49: 今の姿のカード
    effects = {type(effect): effect for effect in pokemon.persistent_effects}
    hp = definition.hp
    shift_works = False
    held = ([state.card_def(pokemon.disguise)] if pokemon.disguise is not None else []) + [state.card_def(pokemon.card)]
    if pokemon.disguise is None and definition is not state.card_def(pokemon.card):
        held.append(definition)  # v0.124: 変身して同じカードとしてあつかうカードの特殊能力も持つ（CR-TRANSFORM-COPIES-TOP-CARD）
    for power, owner_def in ((power, d) for d in held for power in d.powers):
        effect = state.effects.power_effect(owner_def.id, power)
        if isinstance(effect, MaxHpPerAttachedEnergyCards) and not power_suppressed(state, power):
            hp += effect.per * len([uid for uid in pokemon.energy
                                    if state.card_def(uid).is_basic_energy and state.card_def(uid).provides is effect.energy_type])
        if isinstance(effect, ShiftColor):
            shift_works = pokemon.conditions.exclusive is None and not power_suppressed(state, power)
    if state.stadium is not None:
        hideout = _trainer_effect_of(state, state.stadium.card)
        if isinstance(hideout, NamedMaxHpStadium) and definition.name_ja.startswith(hideout.prefix):
            hp += hideout.amount  # v0.81a: ロケット団のアジト（今の姿の名前が「わるい」で始まるポケモン。v0.81 は ``max_hp_now`` だけに足していた）
    if MaxHpSet in effects:
        hp = effects[MaxHpSet].amount  # 大きくする効果と同時にはたらく状態（MH2）にはならない（ログの組み立て直しの ``max_hp_now`` が確かめる）
    shift = pokemon.type_shift
    if shift is None:
        readings = [definition.pokemon_type]
    elif (shift.turn == state.turn_number and not shift.returned_to_bench and shift.source_card == pokemon.card and shift_works) \
            or shift.color is definition.pokemon_type or (shift.source_card == pokemon.card and _shift_color_keeps(state)):
        readings = [shift.color]
    else:
        readings = [shift.color, definition.pokemon_type]
    # v0.88: ［せんすい］の記録（``GameState.color_effects``）。発生源が使ったときのカードで場にいれば変えた色を先にし、力が消えている（CE1）・［へんしょく］の記録と
    # いっしょにある（CE2）なら変える前の読み方も加える（エンジンの ``type_readings`` とは別に、状態の記録と ``continuous.power_suppressed`` から求める）
    colors, stopped = [], []
    for record in state.color_effects:
        if record.kind != "pokemon_type" or record.target != pokemon.pokemon_id:
            continue
        found = state.find_pokemon(record.source)
        if found is None or record.source_card not in (found[1].card, found[1].disguise):
            continue
        colors.append(record.color)
        stopped.append(power_suppressed(state, state.definitions[state.cards[record.source_card].card_id].powers[record.power_index], found[1]))
    if colors:
        base = readings
        readings = list(dict.fromkeys(colors))
        if shift is not None or all(stopped):
            readings += [color for color in base if color not in readings]
    # v0.90: 色マーカー（状態の ``PokemonInPlay.markers`` から。エンジンの ``type_readings`` とは別に求める）。あれば印刷の色は読み方に入れず、色マーカーの色を先にし、［へんしょく］の
    # 記録・［せんすい］の記録の色を加える（CM1）
    painted = [m.color for m in pokemon.markers if m.kind == "color"]
    if painted:
        readings = list(dict.fromkeys(painted + ([shift.color] if shift is not None else []) + colors))
    weakness = effects[WeaknessChange].color if WeaknessChange in effects else definition.weakness
    resistance = effects[ResistanceChange].color if ResistanceChange in effects else definition.resistance

    def color(value):
        return None if value is None else value.value

    return {"hp": hp, "pokemon_type": color(readings[0]) if len(readings) == 1 else None, "pokemon_type_readings": [color(c) for c in readings],
            "weakness": color(weakness), "resistance": color(resistance), "resistance_value": _reduced_resistance_value(state, resistance, definition.resistance_value)}


def _reduced_resistance_value(state, resistance, value):
    """v0.57: 場の抵抗力低下ジム（登録の実装が ``ReduceResistanceStadium``）が、抵抗力のあるポケモンの数を ``amount`` へらす（0 で下限）。エンジンの ``resistance_of`` とは別に、
    場のスタジアムのカードと登録から求める。"""
    from kyuura_engine.effects import ReduceResistanceStadium

    stadium = state.stadium
    if stadium is None or resistance is None:
        return value
    effect = state.effects.trainer_effect(state.card_def(stadium.card))
    return max(0, value - effect.amount) if isinstance(effect, ReduceResistanceStadium) else value


def _form_from_state(state, pokemon):
    """v0.49: 観測と照らす、場のポケモンの今の姿のカードの定義（エンジンの ``effects.current_form`` とは別に、状態から求める）。「ばける」でのせたカードがあればそのカード、
    いちばん上のカードが［へんしん］を持ち、バトル場にいて、ねむり・マヒ・こんらんでなく、かがくへんかガスに消されていなければ相手の対戦ポケモンのいちばん上の
    カード、どちらでもなければいちばん上のカード。"""
    from kyuura_engine.continuous import power_suppressed

    if pokemon.disguise is not None:
        return state.card_def(pokemon.disguise)
    definition = state.card_def(pokemon.card)
    owner = next(o for o, p in enumerate(state.players) if any(q is pokemon for q in p.in_play()))
    # v0.124: 処理のあいだは固定した姿。［すごいへんしん］の変身のもとがあり、バトル場にいて（選んだあとはなれていない）、ねむり・マヒ・こんらんでなく、もとが場にいれば、選んだときの
    # もとのいちばん上のカード
    frozen = next((f for f in state.frozen_forms if f.pokemon == pokemon.pokemon_id), None)
    if frozen is not None:
        return state.card_def(frozen.card)
    record = pokemon.super_transform
    if record is not None and not record.left_active and state.players[owner].active is pokemon and pokemon.conditions.exclusive is None \
            and state.find_pokemon(record.source) is not None:
        return state.card_def(record.card)
    for power in definition.powers:
        if isinstance(state.effects.power_effect(definition.id, power), TransformIntoDefender) and state.players[owner].active is pokemon \
                and pokemon.conditions.exclusive is None and not power_suppressed(state, power) and state.players[1 - owner].active is not None:
            return state.card_def(state.players[1 - owner].active.card)
    return definition


# v0.124: 処理（ワザ・宣言する特殊能力・トレーナー）の終わりのあとに来るログ。固定した変身の姿を解除する（ワザのあとのきぜつ・番の終わり・使ったトレーナーのトラッシュ・次の自分の番の操作）
V124_FORM_RELEASES = frozenset({"knock_out", "turn_end", "pokemon_check", "game_end", "halted", "end_turn_without_attack", "discard_trainer", "attach_energy", "evolve",
                                "play_to_bench", "retreat", "promote_active"})

AUDIT_UID_FIELDS = frozenset({"pokemon", "card", "cards", "old_active", "new_active", "target", "active", "bench", "energy", "discarded", "discarded_energy"})


def _audit_masked(event, hidden):
    """v0.67: 監査の側で求めた、``hidden``（今うらのカードの uid）を除いたイベントの写し。カードの uid を書く項目（``pokemon``・``card``・``cards``・``…_card``・
    ``…_cards``）の値だけを None にする（ログの ``turn`` などの数は uid ではない）。"""
    if not hidden:
        return event
    masked = dict(event)
    for name, value in event.items():
        if not (name in AUDIT_UID_FIELDS or name.endswith(("_card", "_cards"))):
            continue
        if type(value) is int and value in hidden:
            masked[name] = None
        elif isinstance(value, (tuple, list)) and any(type(v) is int and v in hidden for v in value):
            masked[name] = type(value)(None if type(v) is int and v in hidden else v for v in value)
    return masked


def observation_problems(state) -> list[str]:
    """v0.47: プレイヤー（と観戦者）に渡す観測（``observation.observe``・``visible_log``。docs/fossil-hidden-info-v0.47.md 5 章）が、その人が見てよい情報だけを渡すか。

    - 手札: 持ち主か、相手の［おみとおし］がはたらいているとき（エンジンの ``hand_revealed_by`` とは別に、場のいちばん上のカード・ねむり・マヒ・こんらん・かがくへんかガス
      から求める）だけカードが見え、ほかは枚数だけ。山札・サイドは枚数だけ
    - 観測のどこにも、見えないカード（山札・サイド・見えない手札）の uid がない（uid の付け方からカードがわかる）。対戦準備のポケモンは表にするまで持ち主にだけ見える
    - 保留中の決定の選べるものは決めるプレイヤーだけに渡し、見えないカードの uid は、決めるプレイヤーが効果で見ている山札（``DECK_REVEALING_KINDS``）のときだけ
    - ログの写し: 見えない項目は、イベントの意味から決めた見てよい人（``_sees_private``）だけに残り、ほかには ``hidden`` に名前だけ。ほかのイベントは内部の記録と同じ
    """
    from kyuura_engine.continuous import power_suppressed
    from kyuura_engine.observation import DECK_REVEALING_KINDS, LOOKED_HAND_KINDS, OPTION_MEANINGS, PRIVATE_FIELDS, observe, visible_log, visible_segment_logs

    problems: list[str] = []
    revealed = {0: False, 1: False}
    for owner, p in enumerate(state.players):
        for pokemon in p.in_play():
            held = ([state.card_def(pokemon.disguise)] if pokemon.disguise is not None else []) + [state.card_def(pokemon.card)]  # v0.49
            for definition in held:
                for power in definition.powers:
                    effect = state.effects.power_effect(definition.id, power)
                    if isinstance(effect, RevealOpponentHand) and pokemon.conditions.exclusive is None and not power_suppressed(state, power):
                        revealed[1 - owner] = True
    used = state.trainer_in_use
    public = {uid for p in state.players for uid in p.discard} | ({used.card} if used is not None else set()) | (
        {state.stadium.card} if state.stadium is not None else set()) | {
        uid for p in state.players for pokemon in p.in_play() for uid in (*pokemon.cards(), *pokemon.energy, *(t.card for t in pokemon.trainers))}
    face_up = _face_up_from_log(state)  # v0.63
    deck_face_up = face_up_deck_from_log(state)  # v0.126
    if deck_face_up != set(state.face_up_deck):
        problems.append(f"おもての山札の記録 {sorted(state.face_up_deck)} が、ログから組み立てた {sorted(deck_face_up)} と違う")
    # v0.67: うらのカード（マチスの秘策）の本当のカードは持ち主だけに見える（場のカードでも公開ではない）
    face_down_owner = {pokemon.card: owner for owner, p in enumerate(state.players) for pokemon in p.in_play() if state.is_face_down(pokemon)}
    if set(face_down_owner) != set(state.face_down_cards):
        problems.append(f"うらのカードの一覧 {state.face_down_cards} が、場のうらのポケモン {sorted(face_down_owner)} と違う")
    public -= set(face_down_owner)
    for viewer in (0, 1, None):
        view = observe(state, viewer)
        visible = set(public) | {uid for uid, owner in face_down_owner.items() if owner == viewer}
        hidden_uids = {uid for uid, owner in face_down_owner.items() if owner != viewer}
        for owner, (p, pv) in enumerate(zip(state.players, view["players"])):
            shows = viewer == owner or revealed[owner]
            cards = pv["hand"]["cards"]
            if pv["hand"]["count"] != len(p.hand) or shows != (cards is not None):
                problems.append(f"観測（{viewer}）のプレイヤー {owner} の手札が、見えるか（{shows}）・枚数 {len(p.hand)} と合わない")
            if cards is not None and [c["card"] for c in cards] != list(p.hand):
                problems.append(f"観測（{viewer}）のプレイヤー {owner} の手札のカードが、状態の手札と違う")
            if shows:
                visible.update(p.hand)
            # v0.126: おもての山札（フラッシュ）は、ログから組み立てたおもてのカード（``face_up_deck_from_log``）で、枚数・いちばん上のカードの id（全員）・持ち主が自分で並べた
            # カードの位置と id（持ち主だけ）。2 枚目より下のおもてのカードは、持ち主でない人・観戦者に見せない。uid は書かない
            marked = [(i, uid) for i, uid in enumerate(p.deck) if uid in deck_face_up]
            expected_deck = {"count": len(p.deck)}
            if marked:
                expected_deck["face_up_count"] = len(marked)
                expected_deck["face_up_top"] = {"card_id": state.cards[p.deck[0]].card_id} if marked[0][0] == 0 else None
                if viewer == owner:
                    expected_deck["known_face_up"] = [{"position": i, "card_id": state.cards[uid].card_id} for i, uid in marked]
            if pv["deck"] != expected_deck:
                problems.append(f"観測（{viewer}）のプレイヤー {owner} の山札 {pv['deck']} が、ログから組み立てた {expected_deck} と違う")
            if set(pv["prizes"]) != {"count", "face_up"} or pv["prizes"]["count"] != len(p.prizes):
                problems.append(f"観測（{viewer}）のプレイヤー {owner} のサイドが、枚数（とおもてのサイド）だけではない")
            # v0.63: おもてのサイド（ロケット団参上!）は、ログから組み立てたおもてのカードだけを、位置とともに全員に見せる
            shown_face_up = [(f["position"], f["card"]) for f in pv["prizes"]["face_up"]]
            if shown_face_up != [(i, uid) for i, uid in enumerate(p.prizes) if uid in face_up]:
                problems.append(f"観測（{viewer}）のプレイヤー {owner} のおもてのサイド {shown_face_up} が、ログから組み立てたおもてのカードと違う")
            visible.update(uid for uid in p.prizes if uid in face_up)
            # v0.63: 一時的に置いておくカード。くすぐりマシーンはだれにも、挑戦状・クイズは持ち主にだけカードが見える（枚数は全員）
            groups = [g for g in state.set_aside if g.owner == owner]
            if [(g["kind"], g["count"]) for g in pv["set_aside"]] != [(g.kind, len(g.cards)) for g in groups]:
                problems.append(f"観測（{viewer}）のプレイヤー {owner} の置いておくカードの種類・枚数が、状態と違う")
            for g, gv in zip(groups, pv["set_aside"]):
                sees = viewer == owner and g.kind != "hand_set_aside"
                if (gv["cards"] is not None) != sees or (sees and [c["card"] for c in gv["cards"]] != list(g.cards)):
                    problems.append(f"観測（{viewer}）のプレイヤー {owner} の置いておくカード（{g.kind}）が、見えるか（{sees}）と合わない")
                if sees:
                    visible.update(g.cards)
            if state.turn_number == 0 and viewer != owner and p.active is not None and pv["active"] != {"face_down": True}:
                problems.append(f"観測（{viewer}）で、表にする前のプレイヤー {owner} の対戦準備のポケモンが見える")
            # v0.48: 見える場のポケモンの今有効な値（最大HP・色・弱点・抵抗力）が、状態から求めた値と同じ（観測とエンジンの処理が同じ値を使う）
            for pokemon, shown in zip(p.in_play(), [pv["active"], *pv["bench"]] if pv["active"] is not None else pv["bench"]):
                if state.turn_number == 0 and viewer != owner:
                    continue  # 対戦準備のポケモン（表にする前）は上で確かめた
                if bool(shown.get("face_down")) != state.is_face_down(pokemon):
                    problems.append(f"観測（{viewer}）の場のポケモン {pokemon.pokemon_id} のうらの印が、状態と違う")  # v0.67
                    continue
                if state.is_face_down(pokemon):
                    # v0.67: 本当のカードは持ち主だけ。HP・タイプ・ワザなどの決まらない値は書かない
                    real = shown.get("real")
                    if (real is not None) != (viewer == owner) or (real is not None and real.get("card") != pokemon.card):
                        problems.append(f"観測（{viewer}）のうらのカード {pokemon.pokemon_id} の本当のカードが、持ち主だけに見えるのではない")
                    if set(shown) - {"pokemon_id", "face_down", "damage", "energy", "trainers", "special_conditions", "persistent_effects", "markers", "real"}:
                        problems.append(f"観測（{viewer}）のうらのカード {pokemon.pokemon_id} に、うらのあいだは決まらない項目 {sorted(set(shown))} がある")
                    continue
                expected = _effective_from_state(state, pokemon)
                if {key: shown.get(key) for key in expected} != expected or shown.get("printed_hp") != state.card_def(pokemon.card).hp:
                    problems.append(f"観測（{viewer}）の場のポケモン {pokemon.pokemon_id} の今有効な値 {[shown.get(key) for key in expected]} が、"
                                    f"状態から求めた {list(expected.values())} と違う")
        # v0.134: 延長戦の区間だけ、今の区間の番号・サイドの枚数（監査の値）・終わった区間の結果を全員に見せる（最初の区間の観測は v0.133 と同じ項目）
        expected_segment = None if not state.segments else {
            "index": len(state.segments), "prize_count": _audit_prize_count(state),
            "previous": [{"index": r.index, "outcome": r.result.outcome, "conditions": [list(c) for c in r.result.conditions], "turns": r.turn_number} for r in state.segments]}
        if view.get("segment") != expected_segment or ("segment" in view) != bool(state.segments):
            problems.append(f"観測（{viewer}）の区間 {view.get('segment')} が、区間の記録から求めた {expected_segment} と違う")
        board = {key: value for key, value in view.items() if key != "decision"}
        leaked = _card_values(board, set()) - visible
        if leaked:
            problems.append(f"観測（{viewer}）に、見えないカードの uid {sorted(leaked)} がある")
        d, dv = state.decision, view["decision"]
        if d is not None:
            # v0.63: 選ぶ数・選べるものの数も見せない決定。v0.73: 化石の発掘・マスターボール（選べるものの数が山札の中身を漏らす）
            # v0.75: search_deck・attach_from_deck（くらげのむれ・しおまねきの選べるものの数が山札の中身を漏らす）
            hidden_count = d.kind in ("challenge_bench", "quiz_card", "quiz_attack", "search_deck_or_discard", "take_looked_pokemon", "bench_from_deck",
                                      "search_deck", "attach_from_deck", "take_looked_trainer",  # v0.74: bench_from_deck。v0.80: ポケモンギア
                                      # v0.81: 手札（見た相手の手札）から種類でしぼったカードを選ぶ決定（docs/pokemon-tools-stadiums-v0.81.md 2 章）
                                      "return_to_deck", "select_evolution_card", "attach_from_hand", "hand_to_active", "discard_from_hand",
                                      "opponent_hand_to_deck", "opponent_hand_to_bench",
                                      "take_looked_cards",  # v0.83: 見た山札の上のカードから選ぶ決定（docs/shining-gentle-pokemon-v0.83.md 3.1）
                                      "split_from_deck",  # v0.88: v0.87 の［ぶんれつ］（観測の HIDDEN_COUNT_KINDS にあり、監査の一覧から漏れていた）
                                      # v0.120: たまごの化石の手札・山札の選択（手札に出せるカードがあるかを漏らす）と、手札・山札から出すカード
                                      "revive_source", "bench_from_deck_or_hand")
            bounds = d.context_value("value_range")
            if bounds is not None:
                # v0.129: 値で答える決定（カツラのクイズ その1の身長）。どの見る人にも、種類・決める人・選ぶ数・範囲（単位 cm）・伝えた名前だけ（選べるもの・置いたカード・正解の値はない）
                expected = {"kind": d.kind, "player": d.player, "min_choices": 1, "max_choices": 1, "value_range": {"min": bounds[0], "max": bounds[1], "unit": "cm"},
                            "name": d.context_value("name"), **({"meaning": "value"} if viewer == d.player else {})}
                if d.kind != "quiz_height_answer" or dv != expected:
                    problems.append(f"観測（{viewer}）の値で答える決定 {dv!r} が、範囲と伝えた名前だけではない")
            elif viewer != d.player and ("options" in dv or (dv != {"kind": d.kind, "player": d.player} if hidden_count else dv.get("option_count") != len(d.options))):
                problems.append(f"観測（{viewer}）に、ほかのプレイヤー {d.player} の決定の選べるもの（の数）がある")
            if viewer == d.player and OPTION_MEANINGS[d.kind] == "card":
                for option in dv["options"]:
                    uid = option["value"]
                    # v0.55: 決めるプレイヤーが効果で見た相手の手札（LOOKED_HAND_KINDS）も、決めるプレイヤーには見えている
                    seen = d.kind in DECK_REVEALING_KINDS or (d.kind in LOOKED_HAND_KINDS and all(uid in state.players[1 - d.player].hand for uid in d.options))
                    if uid not in visible and not seen:
                        problems.append(f"観測（{viewer}）の決定 {d.kind} の選べるものに、見えないカード {uid} がある")
                    if ("card_id" in option) != (uid in visible or seen):
                        problems.append(f"観測（{viewer}）の決定 {d.kind} の選べるもの {uid} のカードの id の有無が、見えるかと合わない")
        # v0.134: 終わった区間のログの写し（visible_segment_logs）も同じ規則で確かめる。その区間の終わりにうらのままだった、見る人の相手のカードの uid は除く（所有者は
        # その区間の交換を最初のデッキの持ち主から組み立て直す）
        segment_views = visible_segment_logs(state, viewer)
        if [v["index"] for v in segment_views] != list(range(len(state.segments))):
            problems.append(f"終わった区間のログの写し（{viewer}）の区間の番号 {[v['index'] for v in segment_views]} が、区間の記録と合わない")
        pairs = []
        for record, view_record in zip(state.segments, segment_views):
            owners = dict(initial_owners(state))
            for change in _replayed_exchanges(state, [dict(e) for e in record.log], owners):
                owners[change[0]] = change[3]
            masked = {uid for uid in record.face_down_cards if owners.get(uid) != viewer}
            if len(view_record["log"]) != len(record.log):
                problems.append(f"終わった区間 {record.index} のログの写し（{viewer}）の長さが、記録と違う")
            pairs.extend((_audit_masked(event, masked), shown) for event, shown in zip(record.log, view_record["log"]))
        pairs.extend((_audit_masked(event, hidden_uids), shown) for event, shown in zip(state.log, visible_log(state, viewer)))
        for event, shown in pairs:
            # v0.67: 見る人の相手の今うらのカードの uid は、カードの uid を書く項目から除く（上で除いた）
            if event["kind"] in PRIVATE_FIELDS:
                # v0.63: おもてだったカードの項目（face_up）は全員に見える
                fields = [name for name in PRIVATE_FIELDS[event["kind"]][0] if name in event and name not in event.get("face_up", ())]
                if _sees_private(event, viewer) or not fields:
                    if shown != dict(event):
                        problems.append(f"ログの写し（{viewer}）の {event['kind']} が、見てよい内部の記録と違う")
                elif any(name in shown for name in fields) or set(shown.get("hidden", {})) != set(fields):
                    problems.append(f"ログの写し（{viewer}）の {event['kind']}（{event['turn']} 番）に、見えない項目 {fields} がある・hidden がない")
            elif shown != dict(event):
                problems.append(f"ログの写し（{viewer}）の公開のイベント {event['kind']} が、内部の記録と違う")
    return problems


# v0.132: 山札の上を変えるログ（使えなかったトレーナーを置いた山札の、次に引くカードの確かめを打ち切る）。監査が独立に持つ（エンジンの定義から読まない）
V132_DECK_TOUCHING = frozenset({
    "shuffle", "deck_top_to_discard", "discard_from_deck", "arrange_deck_top", "hand_to_deck_top", "put_discard_on_deck_top", "trainer_blocked", "return_to_deck",
    "swap_prize_with_deck_top", "deck_top_to_prizes", "revealed_hand_to_deck", "discard_to_deck", "deck_top_returned", "return_in_play_to_deck",
    "attached_trainer_to_deck", "discard_pile_to_deck", "look_at_deck_top", "reveal_deck_top", "flash_face_up", "search_deck", "bench_from_deck",
    "attach_energy_from_deck", "reveal_from_deck", "trainer_bench_from_deck", "stadium_bench_from_deck", "milled_to_hand", "looked_to_discard",
})


def _v132_card_mentioned(e: dict, card: int) -> bool:
    for name, value in e.items():
        if (name in AUDIT_UID_FIELDS or name.endswith(("_card", "_cards"))) and (value == card or (isinstance(value, (list, tuple)) and card in value)):
            return True
    return False


def v132_problems(state) -> list[str]:
    """v0.132（docs/slowking-mind-games-v0.132.md 9 章）: ［ちえくらべ］（使うかの答え・コイン・判定・使えなかったカードを山札の上に置く）を、ログから組み立てて照らす（エンジンの結論・
    決定の続きの情報は読まない。機会の有無は ``log_problems`` がログから組み立てた場の［ちえくらべ］で確かめる）。

    - 答え（trainer_reaction_answered）は、手札から使ったトレーナー（play_trainer。source_zone なし）のすぐあとで、同じカード・使ったプレイヤー（trainer_player）・決めたのはその相手。
      1 回の使用に答えは 1 回だけ（使わない・「うら」のあとに 2 回目の答え・コインがない）。答えたとき、ログから組み立てた場のスタジアムが錯乱ジムで、カードがスタジアムカード以外なら誤り（MG1）
    - 使う答えのすぐあとに、決めたプレイヤーの特殊能力のコイン 1 枚（source power・effect は答えの power）、そのすぐあとに同じ結果の判定（trainer_reaction_check）。使わない答えの
      あとにコイン・判定はない
    - 「おもて」なら、判定のすぐあとに、そのカードを使ったプレイヤーの山札の上に置いたログ（trainer_blocked。destination deck_top）。play_trainer から trainer_blocked までのあいだは答え・コイン・
      判定だけ（使うための条件の支払い・効果・スタジアムを出す・どうぐをつける・場に出すがない）。そのカードのトラッシュ（discard_trainer）・場に出すログがそのあとにもない
    - 置いたカードは、そのあとにログに出てこなければ、今の状態でそのプレイヤーの山札にある。そのプレイヤーの次の引くログ（あいだに山札の上を変えるログがない）は、そのカードから引く
    - 「うら」・使わないなら、trainer_blocked はなく、そのカードはふつうに使われる（トラッシュ・場・ついている・決定を待っている）
    """
    log = list(state.log)
    problems: list[str] = []
    stadium = None  # ログから組み立てた場のスタジアム（カードの uid）
    for i, e in enumerate(log):
        kind = e["kind"]
        if kind == "stadium_placed":
            stadium = e["card"]
        elif kind == "stadium_discarded" and stadium == e.get("card"):
            stadium = None
        if kind != "trainer_reaction_answered":
            if kind == "trainer_reaction_check" and (i < 2 or log[i - 1]["kind"] != "coin_flip" or log[i - 2]["kind"] != "trainer_reaction_answered"):
                problems.append(f"{e['turn']} 番の［ちえくらべ］の判定が、使う答えとコインのすぐあとではない")
            if kind == "trainer_blocked" and (i < 1 or log[i - 1]["kind"] != "trainer_reaction_check" or log[i - 1].get("result") != "heads"
                                              or log[i - 1].get("card") != e["card"]):
                problems.append(f"{e['turn']} 番に山札の上に置いたトレーナー {e['card']} が、そのカードへの［ちえくらべ］の「おもて」の判定のすぐあとではない")
            continue
        play = log[i - 1] if i else None
        card = e["card"]
        if play is None or play["kind"] != "play_trainer" or play["card"] != card or "source_zone" in play or play["player"] != e["trainer_player"] \
                or e["player"] != 1 - play["player"]:
            problems.append(f"{e['turn']} 番の［ちえくらべ］の答えが、相手が手札から使ったトレーナー（同じカード）のすぐあとの、その相手の答えではない")
            continue
        definition = state.printed_def(card)
        entry = state.effects.trainer_entry(definition.id)
        if stadium is not None and isinstance(_trainer_effect_of(state, stadium), E.TrainerCoinStadium) and (entry is None or not entry.effect.is_stadium):
            problems.append(f"{e['turn']} 番の［ちえくらべ］の答えが、場に錯乱ジムがあるときのスタジアムカード以外のトレーナー {card} にある（MG1 で止めるはず）")
        user = play["player"]
        rest = log[i + 1:]
        if not e["used"]:
            if rest[:1] and (rest[0]["kind"] in ("coin_flip", "trainer_reaction_check", "trainer_blocked", "trainer_reaction_answered")):
                problems.append(f"{e['turn']} 番の［ちえくらべ］を使わない答えのあとに {rest[0]['kind']} がある")
            continue
        if len(rest) < 2 or rest[0]["kind"] != "coin_flip" or rest[0].get("source") != "power" or rest[0]["player"] != e["player"] \
                or rest[0].get("effect") != e["power"] or rest[0].get("pokemon_id") != e["pokemon_id"]:
            problems.append(f"{e['turn']} 番の［ちえくらべ］を使う答えのすぐあとが、決めたプレイヤーのその特殊能力のコインではない")
            continue
        coin, check = rest[0], rest[1]
        if check["kind"] != "trainer_reaction_check" or check["result"] != coin["result"] or check["card"] != card or check["player"] != e["player"] \
                or check["power"] != e["power"]:
            problems.append(f"{e['turn']} 番の［ちえくらべ］のコイン（{coin['result']}）のすぐあとが、同じ結果の判定ではない")
            continue
        if len(rest) > 2 and rest[2]["kind"] == "coin_flip" and rest[2].get("effect") == e["power"]:
            problems.append(f"{e['turn']} 番の［ちえくらべ］のコインを 2 回投げた")
        after = rest[2:]
        blocked = after[:1] and after[0]["kind"] == "trainer_blocked"
        if coin["result"] != "heads":
            if any(x["kind"] == "trainer_blocked" and x["card"] == card for x in after[:1]):
                problems.append(f"{e['turn']} 番の［ちえくらべ］の「うら」のあとに、トレーナー {card} を山札の上に置いた")
            continue
        if not blocked or after[0]["card"] != card or after[0]["player"] != user or after[0].get("destination") != "deck_top" \
                or after[0].get("by_player") != e["player"] or after[0].get("pokemon_id") != e["pokemon_id"]:
            problems.append(f"{e['turn']} 番の［ちえくらべ］の「おもて」のすぐあとが、トレーナー {card} を使ったプレイヤー {user} の山札の上に置いたログではない")
            continue
        if state.cards[card].owner != user and not state.ownership_changes:
            problems.append(f"{e['turn']} 番に山札の上に置いたトレーナー {card} の持ち主が、使ったプレイヤーではない")
        later = after[1:]
        for j, x in enumerate(later):
            if x["kind"] in ("discard_trainer", "stadium_placed", "attach_trainer", "play_trainer_as_pokemon") and x.get("card") == card:
                problems.append(f"{e['turn']} 番に使えなかったトレーナー {card} を、そのあと {x['kind']} した（効果・支払いを処理していないはず）")
                break
            if x["kind"] == "play_trainer" and x["card"] == card:
                break
        mentioned = [x for x in later if _v132_card_mentioned(x, card)]
        if not mentioned and card not in state.players[user].deck:
            problems.append(f"{e['turn']} 番に山札の上に置いたトレーナー {card} が、そのあとログに出てこないのに、今プレイヤー {user} の山札にない")
        for x in later:
            if x["kind"] == "draw" and x["player"] == user:
                if x["cards"] and x["cards"][0] != card:
                    problems.append(f"{e['turn']} 番に山札の上に置いたトレーナー {card} のあと、プレイヤー {user} が最初に引いたカード {x['cards'][0]} がそのカードではない")
                break
            if x["kind"] in V132_DECK_TOUCHING and x.get("player") in (user, None):
                break
    return problems


# v0.133（docs/shining-tyranitar-v0.133.md 8 章）: ひかるバンギラスの 2 つのワザ。監査が独立に持つ（エンジンの定義・集計から読まない）
V133_MOUNTAIN_CRUSH, V133_DESTRUCTIVE_FIRE = "neo4-082#0", "neo4-082#1"
V133_CLOSERS = ("attack", "turn_end", "game_end", "halted", "turn_start")
V133_DAMAGE_STEPS = ("damage", "damage_prevented", "attack_evaded")  # 相手の対戦ポケモンへのダメージの要素のログ（受けた・防いだ・とうめい）
V133_EFFECT_VOIDS = ("effect_prevented", "attack_evaded", "energy_discard_voided", "flee_effect_skipped")  # 相手のトラッシュを防いだかもしれないログ


def _v133_final_flips(body: list[dict], key: str) -> tuple[str, ...] | None:
    """ワザ ``key`` の説明のコインの最後の並び（ナツメのESPでやり直したらやり直した並び）。コインがなければ None。"""
    flips = tuple(x["result"] for x in body if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == key)
    redo = [x for x in body if x["kind"] == "esp_redo" and x.get("effect") == key]
    if redo:
        return tuple(redo[-1]["redone"])
    return flips or None


def v133_snapshot(state, command) -> tuple | None:
    """v0.133: ワザの宣言の直前の、監査が照らす数（やり直しの状態から数える。エンジンの集計を読まない）: (ワザを使うプレイヤー, 相手の山札の枚数, ワザを使うポケモンの「炎」の基本
    エネルギーカードの枚数, 相手の対戦ポケモンのエネルギーカードの枚数)。``UseAttack`` でなければ None。"""
    from kyuura_engine.commands import UseAttack

    if not isinstance(command, UseAttack):
        return None
    player = command.player
    active, defender = state.players[player].active, state.players[1 - player].active
    fire = 0 if active is None else sum(1 for uid in active.energy if state.printed_def(uid).is_basic_energy and state.printed_def(uid).provides.value == "fire")
    energy = 0 if defender is None else sum(1 for uid in defender.energy if state.card_def(uid).category == "energy")
    return player, len(state.players[1 - player].deck), fire, energy


def v133_problems(state, before: dict[int, tuple] | None = None) -> list[str]:
    """v0.133（docs/shining-tyranitar-v0.133.md 8 章）: マウンテンクラッシュ・はかいのほのお（相手のワザとして使ったもの・［サイコリンク］で使ったものも）を、ログから組み立てて照らす。
    ``before`` は宣言の直前の数（``v133_snapshot``。宣言を処理する前のログの長さ → 数。正式な対戦の監査がやり直しの状態から渡す）。

    - マウンテンクラッシュ: コインは「うら」が出るまでの並び（最後だけ「うら」。山札の枚数で打ち切らない）で、すべてダメージの要素のあと。トラッシュは相手の山札のカードで、「おもて」の数 H
      以下。H より少なければ不足の記録（必要な数 H・処理した数）があり、多くなければない。``before`` があれば、トラッシュの枚数がちょうど min(H, 宣言の前の山札の枚数)。同じワザの中に
      山札切れの終局がない（山札がなくなっただけでは負けにしない）
    - はかいのほのお: コインの枚数が 1 以上（``before`` があれば、宣言の前の使い手の「炎」の基本エネルギーカードの枚数と同じ）。自分のトラッシュは使い手の「炎」の基本エネルギーカードで
      ちょうど H 枚、すべてダメージの要素の前。相手のトラッシュは相手のカードで H 以下、すべてダメージの要素のあと。H より少なければ不足の記録か、防いだ・きぜつのログがある。``before`` が
      あり、防いだ・きぜつのログがなければ、ちょうど min(H, 宣言の前の相手のエネルギーカードの枚数)"""
    log = list(state.log)
    starts: dict[int, tuple] = {}
    for position, snapshot in (before or {}).items():
        index = next((j for j in range(position, len(log)) if log[j]["kind"] == "attack"), None)
        if snapshot is not None and index is not None:
            starts[index] = snapshot
    problems: list[str] = []
    for index, e in enumerate(log):
        if e["kind"] != "attack":
            continue
        end = next((j for j in range(index + 1, len(log)) if log[j]["kind"] in V133_CLOSERS), len(log))
        body = log[index + 1:end]
        key = f"{e.get('card_id') or state.cards[e['pokemon']].card_id}#{e['attack_index']}"
        key = next((x["copied"] for x in body if x["kind"] == "copy_attack" and x.get("effect") == key), key)
        if key not in (V133_MOUNTAIN_CRUSH, V133_DESTRUCTIVE_FIRE):
            continue
        player, where = e["player"], f"{e['turn']} 番の {key}"
        flips = _v133_final_flips(body, key)
        heads = None if flips is None else flips.count("heads")
        coin_at = [i for i, x in enumerate(body) if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == key]  # こんらんのコインは数えない
        damage_at = [i for i, x in enumerate(body) if x["kind"] in V133_DAMAGE_STEPS and x.get("player") == 1 - player]
        shorts = [x for x in body if x["kind"] == "user_rule_count_short" and x.get("effect") == key]
        snapshot = starts.get(index)
        if snapshot is not None and snapshot[0] != player:
            problems.append(f"{where}: 宣言の前の数のプレイヤー {snapshot[0]} が、ワザを使ったプレイヤー {player} と違う")
            snapshot = None
        if key == V133_MOUNTAIN_CRUSH:
            milled = [uid for x in body if x["kind"] == "discard_from_deck" and x.get("effect") == key for uid in x["cards"]]
            if any(x["kind"] == "discard_from_deck" and x.get("effect") == key and (x["player"] != 1 - player or x.get("attacker") != player) for x in body):
                problems.append(f"{where}: 山札のトラッシュのプレイヤーが相手ではない")
            if any(state.cards[uid].owner != 1 - player for uid in milled):
                problems.append(f"{where}: トラッシュしたカード {milled} が相手のカードではない")
            if flips is None:
                if milled or shorts:
                    problems.append(f"{where}: コインがないのに山札をトラッシュした・不足の記録がある")
                continue
            redone = any(x["kind"] == "esp_redo" and x.get("effect") == key for x in body)
            redo = [x for x in body if x["kind"] == "esp_redo" and x.get("effect") == key]
            original = tuple(redo[-1]["original"]) if redo else flips  # やり直す前の並び（ログの esp_redo が持つ）
            logged = tuple(x["result"] for x in body if x["kind"] == "coin_flip" and x.get("source") == "attack" and x.get("effect") == key)
            if redone and logged != original + flips:
                problems.append(f"{where}: コインのログ {logged} が、やり直す前とやり直した並び {original}・{flips} と合わない")
            for sequence in (flips, original) if redone else (flips,):
                if sequence[-1] != "tails" or "tails" in sequence[:-1]:
                    problems.append(f"{where}: コインの並び {sequence} が「うら」が出るまでの並びではない（最後だけ「うら」）")
            if damage_at and coin_at and min(coin_at) < max(damage_at):
                problems.append(f"{where}: コインがダメージの要素より前にある（30 ダメージが先）")
            if len(milled) > heads:
                problems.append(f"{where}: トラッシュした {len(milled)} 枚が「おもて」の数 {heads} より多い")
            if len(milled) < heads and not any(x["required"] == heads and x["processed"] == len(milled) for x in shorts):
                problems.append(f"{where}: トラッシュした {len(milled)} 枚が「おもて」の数 {heads} より少ないのに、不足の記録がない")
            if len(milled) == heads and shorts:
                problems.append(f"{where}: 「おもて」の数どおりトラッシュしたのに、不足の記録がある")
            if snapshot is not None and len(milled) != min(heads, snapshot[1]):
                problems.append(f"{where}: トラッシュした {len(milled)} 枚が、min(「おもて」{heads}, 宣言の前の相手の山札 {snapshot[1]} 枚) と違う")
            if any(x["kind"] == "deck_out" for x in body):
                problems.append(f"{where}: 山札のトラッシュのあと、同じワザの中で山札切れの負けになった（負けは番の最初に引くとき）")
            continue
        # はかいのほのお
        own = [x for x in body if x["kind"] == "discard_energy" and x.get("effect") == key]
        opp = [x for x in body if x["kind"] == "discard_attached_energy" and x.get("effect") == key]
        own_at = [i for i, x in enumerate(body) if x in own]
        opp_at = [i for i, x in enumerate(body) if x in opp]
        if snapshot is not None and snapshot[2] == 0:
            problems.append(f"{where}: 使い手に「炎」エネルギーカードがないのに宣言を受け付けた（宣言の拒否のはず）")
        if flips is None:
            if own or opp or shorts:
                problems.append(f"{where}: コインがないのにトラッシュした・不足の記録がある")
            continue
        if snapshot is not None and len(flips) != snapshot[2]:
            problems.append(f"{where}: コイン {len(flips)} 枚が、宣言の前の使い手の「炎」エネルギーカード {snapshot[2]} 枚と違う")
        if len(own) != heads or any(x["player"] != player or not state.printed_def(x["energy"]).is_basic_energy
                                    or state.printed_def(x["energy"]).provides.value != "fire" for x in own):
            problems.append(f"{where}: 自分のトラッシュ {[x.get('energy') for x in own]} が、使い手の「炎」の基本エネルギーカード「おもて」{heads} 枚ではない")
        if damage_at and (any(i > min(damage_at) for i in own_at) or any(i < max(damage_at) for i in opp_at)):
            problems.append(f"{where}: 順番が、自分の炎のトラッシュ → ダメージ → 相手のトラッシュ ではない")
        if any(x["player"] != 1 - player or x.get("attacker") != player or state.cards[x["energy"]].owner != 1 - player for x in opp):
            problems.append(f"{where}: 相手のトラッシュのカードが、相手のエネルギーカードではない")
        if len(opp) > heads:
            problems.append(f"{where}: 相手のトラッシュ {len(opp)} 枚が「おもて」の数 {heads} より多い")
        guarded = any(x["kind"] in V133_EFFECT_VOIDS or (x["kind"] == "knock_out" and x.get("player") == 1 - player) for x in body)
        if len(opp) < heads and not guarded and not any(x["required"] == heads and x["processed"] == len(opp) for x in shorts):
            problems.append(f"{where}: 相手のトラッシュ {len(opp)} 枚が「おもて」の数 {heads} より少ないのに、不足の記録・防いだログがない")
        if len(opp) == heads and shorts:
            problems.append(f"{where}: 「おもて」の数どおり相手のトラッシュをしたのに、不足の記録がある")
        if snapshot is not None and not guarded and len(opp) != min(heads, snapshot[3]):
            problems.append(f"{where}: 相手のトラッシュ {len(opp)} 枚が、min(「おもて」{heads}, 宣言の前の相手のエネルギーカード {snapshot[3]} 枚) と違う")
    return problems


# ---------------------------------------------------------------- v0.135 拒否による情報漏れの比較検査（docs/quiz-answer-rejection-v0.135.md 6 章）


def public_view(state, viewer) -> tuple:
    """v0.135: プレイヤー ``viewer``（None は観戦者）の観測と、ログの写し（``observation.observe``・``visible_log``）。比べる 2 つの状態の公開の情報が同じかを見る値。"""
    from kyuura_engine.observation import observe, visible_log

    return observe(state, viewer), visible_log(state, viewer)


def command_outcome(state, command) -> tuple[tuple, object | None]:
    """v0.135: ``command`` を ``state`` に送った結果の印（受け付けたら ``("accepted",)``、拒否なら (例外の種類, コード, 理由の文)）と、受け付けたときの新しい状態（拒否なら None）。
    拒否のとき、渡した状態（書き出し・乱数・ログ）が変わっていないことも確かめる（変わっていれば印に ``"state_changed"`` を加える）。"""
    from kyuura_engine import apply_command
    from kyuura_engine.errors import EngineError
    from kyuura_engine.serialize import FORMAT_VERSIONS

    before = (repr(state_to_dict(state, format_version=max(FORMAT_VERSIONS))), state.rng.getstate(), len(state.log))
    try:
        after = apply_command(state, command)
    except EngineError as error:
        outcome: tuple = (type(error).__name__, error.code, error.message)
        after = None
    else:
        outcome = ("accepted",)
    if (repr(state_to_dict(state, format_version=max(FORMAT_VERSIONS))), state.rng.getstate(), len(state.log)) != before:
        outcome += ("state_changed",)
    return outcome, after


def owned_card_ids(state, player) -> tuple[str, ...]:
    """v0.137（docs/deck-search-oracle-v0.137.md 4 章）: プレイヤー ``player`` が所有するカードの id の多重集合（並べた組）。持ち主は、対戦開始時のデッキリスト（自分で出した）と、
    両者が見た所有者の変更（とりかえっこプリーズの交換）から知っている。観測（``observe``）には入っていないので、比べる検査で「持ち主が知っている」ことを明示して比べる値。相手・
    観戦者は知らない（相手のデッキリストは公開されない）。"""
    return tuple(sorted(card.card_id for card in state.cards.values() if card.owner == player))


def twin_command_problems(states, commands, viewers=(0, 1, None), *, until_public_difference: bool = True, owner_knowledge: bool = False) -> list[str]:
    """v0.135: 拒否による情報漏れの比較検査。ある見る人（``viewers`` のどれか）の公開の情報（``public_view``）が同じで、見えない情報だけが違う状態（``states``。2 つ以上）に、同じ
    コマンドの並び（``commands``。それぞれ状態を受け取りコマンドを返す関数でもよい）を順に送り、それぞれの段で、受理・拒否・拒否のコードと理由の文が状態によって変わらないか。

    正常なログの検査（ほかの ``*_problems``）は 1 つの対戦のログだけを見るので、拒否（状態を変えない）から見えない情報が漏れても見つけられない。この検査は、同じ公開の情報から
    同じ操作をしたときの結果の違いそのものを見る。

    - 始める前に、``viewers`` のそれぞれについて、すべての状態の公開の情報が同じであること（前提。同じでなければ前提の問題として返す）
    - 段ごとに結果の印（``command_outcome``）を比べる。違えば問題（どの段・どの見る人にも、受理・拒否が見えない情報に依存した）
    - 受け付けたら、``viewers`` の公開の情報を比べる。``until_public_difference`` なら、公開の情報が分かれた段（答えの正誤をおもてにするなど、説明どおりに公開した段）で比べるのを
      やめる（そこから先は公開の情報が違うので、比べる前提が成り立たない）。偽なら、違えば問題
    - どれかの段で全部が拒否されたら、そこで終わる（拒否の印は同じことを確かめた）
    - v0.137: ``owner_knowledge`` なら、前提に、``viewers`` のプレイヤーそれぞれが所有するカードの id の多重集合（``owned_card_ids``。持ち主だけが知っている）が状態によって同じことを
      加える（山札とサイドの配分だけが違う状態を比べる。持ち主の知っている集合が違う状態は比べない）
    """
    problems: list[str] = []
    states = list(states)
    if len(states) < 2:
        return ["比べる状態が 2 つ以上ない"]
    for viewer in viewers:
        views = [public_view(s, viewer) for s in states]
        if any(v != views[0] for v in views[1:]):
            return [f"比べる前提: 見る人 {viewer} の公開の情報（観測・ログの写し）が、状態によって違う"]
        if owner_knowledge and viewer is not None and any(owned_card_ids(s, viewer) != owned_card_ids(states[0], viewer) for s in states[1:]):
            return [f"比べる前提: 見る人 {viewer} が所有するカードの集合（デッキリストと所有者の変更から知っている）が、状態によって違う"]
    for step, command in enumerate(commands):
        built = [command(s) if callable(command) else command for s in states]
        if any(repr(b) != repr(built[0]) for b in built[1:]):
            problems.append(f"段 {step}: 送るコマンド {[repr(b) for b in built]} が状態によって違う（同じ操作ではない）")
            return problems
        results = [command_outcome(s, c) for s, c in zip(states, built)]
        outcomes = [r[0] for r in results]
        for outcome in outcomes:
            if "state_changed" in outcome:
                problems.append(f"段 {step}: 拒否したのに渡した状態が変わった（{outcome[:2]}）")
        if any(o != outcomes[0] for o in outcomes[1:]):
            problems.append(f"段 {step}: 同じ公開の情報から同じ操作 {built[0]!r} をしたのに、受理・拒否・理由が状態によって違う: {[o[:2] for o in outcomes]}")
            return problems
        if outcomes[0][0] != "accepted":
            return problems
        states = [r[1] for r in results]
        differs = [viewer for viewer in viewers if any(public_view(s, viewer) != public_view(states[0], viewer) for s in states[1:])]
        if differs:
            if until_public_difference:
                return problems
            problems.append(f"段 {step}: 受け付けたあとの見る人 {differs} の公開の情報が、状態によって違う")
            return problems
    return problems
