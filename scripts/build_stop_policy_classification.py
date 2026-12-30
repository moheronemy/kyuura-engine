"""停止の方針の分類台帳 docs/stop-policy-classification.json を作る・確かめる（調査・分類だけ。エンジンの動作は変えない）。

    python scripts/build_stop_policy_classification.py --write   # 台帳を書き出す
    python scripts/build_stop_policy_classification.py --check   # 現行コードから作り直した台帳と、書き出した台帳が同じか・不変条件を満たすか

台帳は、v0.133 の棚卸し（docs/pre-freeze-gap-inventory.json。基点・集計は書き換えない）の ID を参照し、モードの方針の軸を別に加える。棚卸しの各項目の
本文（到達条件・関連カード・研究の記録の写し）は複製しない（``inventory_ref`` で引く）。

方針の案はどれも利用者の承認を受けていない（``mode_policy_status`` は unconsidered・proposal・decision_required のどれか）。既存の利用者指定の
挙動の状態（承認・実装・検証）は ``existing_behavior_status`` に別に書く。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stop_policy_scan as scan

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "stop-policy-classification.json"
INVENTORY = ROOT / "docs" / "pre-freeze-gap-inventory.json"
RESEARCH = ROOT / "kyuura_engine" / "data" / "research_links.json"

BASE = {
    "commit": "3e25ac5eff0f90dbea224045e77c2b60e025bf2d",
    "version": "0.136.0",
    "branch_of_base": "origin/claude/v0.136-card-flip-game",
    "contains": ["v0.134 991db7b（main にマージ済み。PR #28）", "v0.135 450c2be・da9d4e9（origin/claude/v0.135-quiz-answer-rejection。PR #29 は未マージ）",
                 "v0.136 a81952f・465db7e・4a20aec・3e25ac5"],
    "origin_main": "07acf1788321e068a3582c284418ef618ed86a42",
    "origin_main_is_ancestor": True,
    "note": "origin/main は v0.135・v0.136 を含まない。main だけを基準にすると、v0.135・v0.136 で直した漏れを未修正と読み違えるので、基点は v0.136 の最後のコミットにした",
}
KYUURA = {
    "pinned_commit": "71d1728938fb4c8fefde9b82779cdef74beb612d",
    "pinned_by": ["scripts/extract_kyuura_cards.py の KYUURA_COMMIT", "kyuura_engine/data/research_links.json の research_commit・card_data_commit"],
    "checkout_observed": "b9e7cff6d2b2c6b4539ec45e61bf453879adab3a",
    "checkout_relation": "C:/dev/kyuura の checkout（main。未コミットの変更なし）は固定コミットの祖先（固定コミットより古い）。この作業では kyuura を読んだだけで、分類の根拠には固定コミットの記録（エンジンの写し）を使った",
    "read_only": True,
}

STRICT_DEFINITIONS = {
    "STRICT-A": {"name": "公式の根拠だけ", "rule": "2000.02.14 版の公式ルールと、既存の公式資料（最新の説明・エラッタ・裁定）だけを使い、それ以外（利用者指定・エンジンの簡略化・実装上の仮定）"
                 "で決めている処理も止める"},
    "STRICT-B": {"name": "固定したルールセット", "rule": "公式の根拠に、明示的に承認された利用者指定・記録済みの簡略化・実装上の仮定を加えた、版で固定したルールセットに厳密にしたがう"
                 "（集合に入っていない処理は止める）"},
}
PLAY_DEFINITION = ("プレイ用モード: 厳密モードのルールセットに、項目ごとに承認したプレイ用の規約を加える。すべての停止をなくすことは目的にしない。安全に続けられない経路・未実装の経路は止める候補のまま")

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# モードの定義の合意（2026-11-03。docs/ruleset-mode-design.md 2 章）。根拠は本会話の利用者の指示で、公式の裁定・kyuura の研究上の解決ではない。
# 合意したのはこの 6 項目だけ。規約集合の識別・採用の単位・途中の変更・旧保存状態・不足した構成の開始・個々の続行規約は未決（docs/ruleset-mode-decisions.md）
# ---------------------------------------------------------------------------------------------------------------------------------------------------
AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-03", "where": "本会話の利用者の指示（作業ブランチ claude/ruleset-mode-design の依頼の「合意済みの定義」）",
                    "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（UQ- の論点は解決済みにしない）"}
AGREEMENTS = [
    {"id": "AGR-MODE-SHARED-ENGINE", "statement": "同じ処理基盤に、採用する規約集合を渡す。",
     "reading": "モードごとに別のエンジン・別の分岐を持たない。モードの違いは、渡す規約集合の中身の違いとして表す"},
    {"id": "AGR-MODE-STRICT", "statement": "厳密モードは、未決の裁定に当たったら停止する検証用モード。",
     "reading": "未決の裁定（研究の停止コード UNRESOLVED_*・コードのない問いのうち止めている場面）に当たったら、今のエンジンと同じく止める（拒否・HALTED・途中停止の区別も今のまま）"},
    {"id": "AGR-MODE-PLAY", "statement": "プレイ用モードは、未決の裁定を事前に定めた続行規約で処理し、実際の対戦を進めるモード。",
     "reading": "続行規約は対戦の前に集合に入れておくもの（対戦の途中で決めない）。どの未決の裁定にどの規約を当てるかは未決（個々の続行規約は 1 つも採っていない）"},
    {"id": "AGR-MODE-BASELINE-USER", "statement": "既存の承認済み利用者指定は、両モードに共通する基礎集合に含める。",
     "reading": "台帳の conventions のうち、利用者が明示的に指定した記録（baseline_category が user_specified）だけ。指定の対象・範囲は記録のまま（広げない・無効化しない）。"
                "エンジンの簡略化・実装上の仮定・データの訂正は、この合意に含まれない（DEC-BASELINE-NONUSER・DEC-CARD-DATA-CORRECTIONS）"},
    {"id": "AGR-MODE-SAFETY", "statement": "情報漏れ、状態破損、不正入力、実装不足、計算上限は、プレイ用だから無視してよいものではない。",
     "reading": "両モードで同じ安全境界（safety_boundaries の SB-*）を保つ。プレイ用の規約で漏れ・破損・未実装・上限の超過を解消したことにしない"},
    {"id": "AGR-MODE-PRIORITY", "statement": "続行規約の整備は、対戦全体を終端にする項目から優先する。",
     "reading": "準備の HALTED・ポケモンチェックの HALTED・途中停止（5 章の 14 コード）を、選択肢を 1 つ減らすだけの拒否より先に扱う。どの規約を採るかは決めていない"},
]
AGREEMENT_IDS = {a["id"] for a in AGREEMENTS}
# v0.142（docs/ruleset-foundation-v0.142.md 1 章）: 規約集合の識別・版の管理の設計方針の承認（利用者の指示。エンジンの設計方針で、公式の裁定ではない）。モードの定義の合意（AGREEMENTS）とは
# 別の日・別の依頼の承認なので、別の出典で記録する（モードの定義の 6 項目に加えない）
RULESET_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-04",
                            "where": "本会話の利用者の指示（作業ブランチ claude/ruleset-s1-foundation の依頼の「採用する設計方針」。この指示を設計方針への承認として記録する、と明記）",
                            "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（エンジンの設計方針。個々の続行規約・未承認の仮定の採用ではない）"}
RULESET_AGREEMENTS = [
    {"id": "AGR-RULESET-IDENTITY", "statement": "規約集合は、集合ID・版・含まれる規約IDと各版・内容ハッシュで識別する。",
     "reading": "conventions.ConventionSetIdentity（集合 ID・版・照合値・区分・含む規約の ID と版と照合値）。照合値は意味の内容の正規化した JSON の SHA-256（内容の識別で、署名・認証ではない）"},
    {"id": "AGR-RULESET-IMMUTABLE", "statement": "同じ集合IDと版の内容は不変とする。",
     "reading": "conventions.PINNED_CONVENTION_DIGESTS・PINNED_SET_DIGESTS に固定し、計算した値と違えば構成の誤り（対戦を始めない・状態を続けない）。内容を変えるときは版を上げる"},
    {"id": "AGR-RULESET-VERSIONING", "statement": "規約の意味の変更と、エンジンの不具合修正を区別する。",
     "reading": "照合値は規約の意味の記録（利用者の指定の登録の記録・今の挙動の記録）だけに付け、エンジンのコードには付けない。不具合の修正はエンジンの版（書き出しの engine_version）の変更"},
    {"id": "AGR-RULESET-NO-MIDGAME-CHANGE", "statement": "対戦開始後の規約集合の変更は禁止する。",
     "reading": "new_game で受け取り GameState.conventions に置く。変えるコマンドを作らない"},
    {"id": "AGR-RULESET-SUDDEN-DEATH", "statement": "サドン・デスへ同じ規約集合を引き継ぐ。",
     "reading": "sudden_death.SEGMENT_FIELD_POLICY の keep"},
    {"id": "AGR-RULESET-LEGACY", "statement": "規約集合の記録がない旧状態は、旧来の固定集合として扱う。現在のプレイ用集合へ自動変換しない。",
     "reading": "記録のない状態（v0.141 までの pickle）は、扱える条件（new_game で作った対戦のログ）を確かめて CS-KYUURA-LEGACY-UNRECORDED@1 に対応付け、満たさなければ拒否する"},
    {"id": "AGR-RULESET-DEVELOPMENT", "statement": "規約がそろわない構成は開発用として区別し、通常のプレイ用として完成扱いにしない。",
     "reading": "集合の区分 usage（standard・development・legacy）と完全性の主張（この版は halts_at_undecided だけ。play_complete の判定は未実装で受け付けない）"},
]
# v0.143（docs/play-policy-s2a-v0.143.md 1 章）: S2a の続行規約 5 件の採用（利用者の指示。公式の裁定・エラッタ・kyuura の研究上の解決ではない）。規約集合の設計方針の承認・
# 進め方の承認（docs/play-policy-s2a-spec.md 2 章）とは別の依頼なので、別の出典で記録する。採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1 の 5 規約の中身だけ（厳密側の集合・
# ほかの未決の場面・未承認の仮定は変えない）
CONTINUATION_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-04",
                                 "where": ("本会話の利用者の指示（作業ブランチ claude/play-policy-s2a-impl の依頼「5規約をまとめて採用し、S2a-0〜4を一つの実装タスクとして進める案を採用します。」"
                                           "と、その指示の採用仕様）"),
                                 "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS = [
    {"id": "AGR-PLAY-S2A-SET", "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1（今の挙動の集合の規約 12 件と S2a の 5 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-S2A@1（usage development・completeness halts_at_undecided）。厳密側 CS-KYUURA-CURRENT@1 は同じ ID・版・中身のまま"},
    {"id": "AGR-PLAY-S2A-MULLIGAN-COUNT", "statement": "PC-SETUP-MULLIGAN-COUNT@1: 片方だけが切り直した回 1 回につき、もう一方に補償 1 回（0〜2 枚・受けるプレイヤーが選ぶ。サイドのあと・ジャンケンの前）。両方の回は数えない。",
     "reading": "UNRESOLVED_MULLIGAN_COMPENSATION#initial-setup・#sudden-death-segment（engine._deal_opening_hands）"},
    {"id": "AGR-PLAY-S2A-PLAY-AS-POKEMON", "statement": "PC-SETUP-PLAY-AS-POKEMON@1: ポケモンとして場に出せるトレーナー（登録の型で識別）を初手のたねポケモンに数えず、ほかにたね・ベイビィがなければ切り直す。初期配置で選べば規約による不正な操作として拒否する。",
     "reading": "UNRESOLVED_PLAY_AS_POKEMON_SETUP#initial-setup・#sudden-death-segment・#setup-placement（engine._deal_opening_hands・_place_starting_pokemon。拒否は NOT_BASIC_POKEMON）"},
    {"id": "AGR-PLAY-S2A-SIDE-ORDER", "statement": "PC-CHECK-SIDE-ORDER@1: ポケモンチェックの両方のねむり・両方の場のくろこげマーカーのコインは、番を終えたプレイヤーから、それぞれバトル場 → ベンチの順。ねむりは 1 枚ずつ反映。",
     "reading": "UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER・UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER（procedures）。BY1・コインの上限・両方のきぜつ・一般の同時効果・サイドの順番は対象外。v0.538: くろこげマーカーのコインは、番を終えたプレイヤーに聞くので当たらない（公式ルール p.323）"},
    {"id": "AGR-PLAY-S2A-COIN-COUNT-SHORT", "statement": "PC-COIN-COUNT-SHORT@1: ドライアップ（DU1）・怪電波マシーン（TW1）で、おもての数 H が対象の枚数 N より多ければ min(H, N) 枚を処理する。H は丸めずにログに残す。",
     "reading": "UNRESOLVED_DRY_UP_WATER_ENERGY_SHORT・UNRESOLVED_THOUGHT_WAVE_MACHINE_ENERGY_SHORT（interruption.check_quantity）。TW2・途中停止の再開・ほかのカードへの一般化は対象外"},
    {"id": "AGR-PLAY-S2A-KO-POINT", "statement": "PC-CHECK-KO-POINT@1: ポケモンチェックの 1 と 2 を終えてから、きぜつを 1 回だけ判定する（HP 以上になっても判定まで場に残る）。",
     "reading": "UNRESOLVED_POKEMON_CHECK_MID_KNOCKOUT（procedures._pokemon_check_plan）。両方のきぜつ・SC1・AL1・AL3・PO1〜PO3・KA1・VS1・DE1・BY1 は対象外"},
]
# v0.145（docs/poison-mist-play-po-v0.145.md 1 章）: PO1〜PO3 の続行規約 3 件の採用（利用者の指示。S2a とは別の依頼なので、項目ごとの出典 ``source`` で記録する）。採用したのは
# 開発用の部分的な集合 CS-KYUURA-PLAY-PO@1 の 3 規約の中身だけ（厳密側・S2a の集合・#power-lost・ほかの未決の場面は変えない）
PO_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-05",
                       "where": ("本会話の利用者の指示（作業ブランチ claude/poison-mist-play-po の依頼「方針を採用します。」と、その指示の採用仕様。仕様案は "
                                 "docs/poison-mist-play-policy-spec.md）"),
                       "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-PO-SET", "source": PO_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-PO@1（今の挙動の集合の規約 12 件・S2a の 5 規約・PO の 3 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-PO@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・CS-KYUURA-PLAY-S2A@1 は同じ ID・版・中身のまま"},
    {"id": "AGR-PLAY-PO-AMOUNT-ORDER", "source": PO_AGREEMENT_SOURCE,
     "statement": "PC-POISON-AMOUNT-ORDER@1: どくの量はポケモンチェックの時点で、どく状態の性質 → ［ポイズンミスト］→ 鋼エネルギーの順に当てはめて決める。",
     "reading": "UNRESOLVED_POISON_CHANGE_ORDER（effects.poison_check_amount・_poison_orders）。TP3・キョウのどくの順番・KA1・PX1 は対象外"},
    {"id": "AGR-PLAY-PO-MIST-TARGETS", "source": PO_AGREEMENT_SOURCE,
     "statement": "PC-POISON-MIST-TARGETS@1: ［ポイズンミスト］は、ポケモンチェックの時点でどく状態のすべてのポケモンに当てはまる（使った時点でどくだったかは問わない）。",
     "reading": "UNRESOLVED_POISON_MIST_EARLIER_POISON（effects.poison_check_amount）。どく状態になるか自体の未決の停止は対象外"},
    {"id": "AGR-PLAY-PO-MIST-SOURCE-LEFT", "source": PO_AGREEMENT_SOURCE,
     "statement": "PC-POISON-MIST-SOURCE-LEFT@1: ［ポイズンミスト］を使ったポケモンが場をはなれたら、その発生源の記録の効果は終わる。発生源が場にいるまま力が消えた記録（#power-lost）は対象外。",
     "reading": "UNRESOLVED_POISON_MIST_SOURCE#source-left（effects.poison_check_amount）。#power-lost・ほかの特殊能力の発生源・効果の重複の細部は対象外"},
]
# v0.186（docs/play-convention-tr3-v0.186.md）: 突風・ポケモンいれかえ・きずぐすりの続行規約 3 件の採用（2026-11-15 の利用者の指示。S2a・PO とは別の依頼なので項目ごとの出典 ``source``）。
# 採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR3@1 の 3 規約の中身だけ（厳密側・既存の集合・対象外の未裁定は変えない）。採用は 0.186.0 の時点のもので、この記録は台帳の生成の入力へ
# 後から写したもの（docs/stop-ledger-drift-audit.md 8 章。新しい採用ではない）
TR3_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-15",
                        "where": ("本会話の利用者の指示（作業ブランチ claude/play-convention-tr3-impl の依頼の採用方針: 3 条件とも使用不可・カード消費なし・通常使用と代用使用に同じ条件・"
                                  "明示的に選択した新しいプレイ用規約集合だけで有効。判断一覧は docs/play-convention-three-trainers.md）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR3-SET", "source": TR3_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR3@1（CS-KYUURA-PLAY-PO@1 の 20 規約と TR3 の 3 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR3@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1 は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR3-GUST", "source": TR3_AGREEMENT_SOURCE,
     "statement": "PC-GUST-WITHOUT-OPPONENT-BENCH@1: 突風は、使う人の相手のベンチが空なら使えない（規約による不正な操作 NO_OPPONENT_BENCH。カードを消費しない）。通常の使用と代用の使用に同じ条件。",
     "reading": "UNRESOLVED_GUST_WITHOUT_OPPONENT_BENCH（effects.SwitchOpponentWithBench.check_playable）。厳密側の停止（GW5）は active のまま。AL2・SG1・MH1・MG1・受理のあとの対象の喪失は対象外"},
    {"id": "AGR-PLAY-TR3-SWITCH", "source": TR3_AGREEMENT_SOURCE,
     "statement": "PC-SWITCH-WITHOUT-BENCH@1: ポケモンいれかえは、使う人のベンチが空なら使えない（規約による不正な操作 NO_BENCH。カードを消費しない）。通常の使用と代用の使用に同じ条件。",
     "reading": "UNRESOLVED_SWITCH_WITHOUT_BENCH（effects.SwitchWithBench.check_playable）。厳密側の停止は active のまま。AL2・MH1・MG1 は対象外"},
    {"id": "AGR-PLAY-TR3-POTION", "source": TR3_AGREEMENT_SOURCE,
     "statement": "PC-POTION-WITHOUT-DAMAGE@1: きずぐすりは、使う人の場にダメージのあるポケモンがいなければ使えない（規約による不正な操作 NO_DAMAGE_COUNTERS。カードを消費しない）。通常の使用と代用の使用に同じ条件。",
     "reading": ("UNRESOLVED_POTION_WITHOUT_DAMAGE（effects.RemoveDamageCounters.check_playable）。厳密側の停止は active のまま。"
                 "ダメージのないポケモンを選んだとき（UNRESOLVED_POTION_UNDAMAGED_TARGET。受理のあとの未裁定）・MG1 は対象外")},
]
# v0.195（docs/play-convention-tr4-v0.195.md）: エネルギー回収の 0 枚の答えの続行規約の採用（2026-11-21 の利用者の指示。設計 docs/er9-energy-retrieval-zero-design.md の案 B）。
# 採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR4@1 の 1 規約の中身だけ（厳密側・既存の集合・ほかの「最大N」の場面・初回の範囲の外の経路は変えない）。この記録は実装と同じ単位で入力へ
TR4_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-21",
                        "where": ("本会話の利用者の指示（作業ブランチ claude/er9-zero-choice-v0195 の依頼の採用方針: 案 B「0 枚を受理して、エネルギー回収の使用を終える」・手札から"
                                  "通常に使ったエネルギー回収と再録の版だけ・明示的に選択した新しいプレイ用規約集合だけで有効。設計は docs/er9-energy-retrieval-zero-design.md）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR4-SET", "source": TR4_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR4@1（CS-KYUURA-PLAY-TR3@1 の 23 規約と TR4 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR4@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1 は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR4-ENERGY-RETRIEVAL-ZERO", "source": TR4_AGREEMENT_SOURCE,
     "statement": ("PC-ENERGY-RETRIEVAL-ZERO@1: 手札から通常に使ったエネルギー回収（再録の版をふくむ）の回収の決定で 0 枚と答えたら、受理して使い終える（費用はもどさない・手札に加えない・"
                   "このカードは持ち主のトラッシュ・同じ番にもどる。使用の取り消しではない）。"),
     "reading": ("UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE（effects.DiscardFromHandThenRetrieveEnergy.resume の空の答え。経路は effects.retrieval_from_hand）。厳密側の停止（ER9）は active のまま。"
                 "錯乱ジム・サイキックコントロール・［ちえくらべ］を聞いた使用・ER10・超エネルギー回収（SR2）・ワザの UNRESOLVED_RECOVER_ZERO_ENERGY・ほかの「最大N」の場面は対象外")},
]
# v0.196（docs/play-convention-tr6-v0.196.md）: エナジーへんかんの 0 枚の答えの続行規約の採用（2026-11-21 の利用者の指示。設計 docs/h4-recover-zero-design.md の案 B）。
# 採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR6@1 の 1 規約の中身だけ（厳密側・既存の集合・ほかの「最大N」の場面・メタモンの［へんしん］の経路は変えない）。この記録は実装と同じ単位で入力へ
TR6_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-21",
                        "where": ("本会話の利用者の指示（作業ブランチ claude/h4-zero-v0196 の依頼の採用方針: 案 B「0 枚を受理して、自分への 10 ダメージへ進む」・ゴース（PMCG3-029）自身の"
                                  "エナジーへんかんと、ピッピ・ピクシーのゆびをふるがそのワザを実行する経路だけ・メタモンの［へんしん］は対象外・明示的に選択した新しいプレイ用規約集合"
                                  "CS-KYUURA-PLAY-TR6@1 だけで有効。設計は docs/h4-recover-zero-design.md）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR6-SET", "source": TR6_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR6@1（CS-KYUURA-PLAY-TR4@1 の 24 規約と TR6 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR6@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1 は同じ ID・版・中身のまま。"
                 "既定の集合は変えない。TR5 は ER10 の設計の案の名前なので使わない")},
    {"id": "AGR-PLAY-TR6-ENERGY-CONVERSION-ZERO", "source": TR6_AGREEMENT_SOURCE,
     "statement": ("PC-ENERGY-CONVERSION-ZERO@1: エナジーへんかんの回収の決定で 0 枚と答えたら、受理して何も手札に加えずにワザの続き（自分への 10 ダメージ）へ進む。ワザを使ったポケモン自身の"
                   "印刷のエナジーへんかんと、ピッピ・ピクシーのゆびをふるで相手のポケモン自身のエナジーへんかんを使う経路だけ。"),
     "reading": ("UNRESOLVED_RECOVER_ZERO_ENERGY（resolution.programs.RecoverEnergy.resume の空の答え。経路は RecoverEnergy._zero_convention_path）。厳密側の停止（H4）は active のまま。"
                 "メタモンの［へんしん］・ほかのワザのコピー・トラッシュにエネルギーがないとき（H5）・ER9・ER10・SR2・ほかの「最大N」の場面は対象外")},
]
# v0.197（docs/play-convention-tr7-v0.197.md）: 「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約の採用（2026-11-22 の利用者の指示。設計
# docs/t19b-evaded-effect-coin-design.md の案 B）。採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR7@1 の 1 規約の中身だけ（厳密側・既存の集合・ほかの T19b の箇所・
# PC-NULLIFIED-ELEMENT-COIN のほかの停止コードは変えない）。この記録は実装と同じ単位で入力へ
TR7_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-22",
                        "where": ("本会話の利用者の指示（作業ブランチ claude/t19b-status-coin-v0197 の依頼の採用方針: 案 B「「とうめい」の「おもて」でワザのダメージと特殊状態を受けないと"
                                  "決まったら、ワザを使った側がコインを 1 回投げ、結果を効果に使わず、ワザの処理を続ける」・規約 PC-T19B-NULLIFIED-STATUS-COIN@1・特殊状態の要素の T19b の"
                                  "分岐だけ・ConfuseOnHeads を対象とし、PoisonOnHeads・ParalyzeOnHeads は構築盤面とソースで同じ無効化の条件と再開先を確かめた型だけ・明示的に選択した"
                                  "新しいプレイ用規約集合 CS-KYUURA-PLAY-TR7@1 だけで有効。設計は docs/t19b-evaded-effect-coin-design.md）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR7-SET", "source": TR7_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR7@1（CS-KYUURA-PLAY-TR6@1 の 25 規約と TR7 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR7@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR7-NULLIFIED-STATUS-COIN", "source": TR7_AGREEMENT_SOURCE,
     "statement": ("PC-T19B-NULLIFIED-STATUS-COIN@1: 相手の対戦ポケモンがワザのダメージの要素で「とうめい」の「おもて」になり、そのワザのダメージと効果を受けないと決まったら、特殊状態に"
                   "するかだけを決めるワザのコインを、ワザを使った側が 1 回投げ、結果を使わずにワザの続きへ進む。効果の登録の型 ConfuseOnHeads・PoisonOnHeads・ParalyzeOnHeads の"
                   "元のワザだけ。"),
     "reading": ("UNRESOLVED_EVADED_EFFECT_COIN（resolution.programs.Status.run のこの要素のコインの前の T19b の分岐。経路は Status._nullified_coin_path）。厳密側の停止（T19b）は active の"
                 "まま。ほかの T19b の箇所・ほかの型の特殊状態の要素・コピーや［へんしん］で持つワザ・PC-NULLIFIED-ELEMENT-COIN のほかの停止コードは対象外")},
]
# v0.198（docs/play-convention-tr8-v0.198.md）: ラッキースタジアムの別の個体の同じ番の使用の続行規約の採用（2026-11-23 の利用者の指示。設計
# docs/rs1-lucky-stadium-replacement-design.md 12 章）。採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR8@1 の 1 規約の中身だけ（厳密側・既存の集合・RS1 の事例 #other・
# PC-ONCE-PER-TURN-IDENTITY の案は変えない）。この記録は実装と同じ単位で入力へ
TR8_AGREEMENT_SOURCE = {"by": "user", "on": "2026-11-23",
                        "where": ("本会話の利用者の指示（作業ブランチ claude/rs1-lucky-convention-tr8 の依頼「RS1 の限定規約を TR8 に実装し、V1〜V13 で検証する」: 対象版のラッキースタジアムを"
                                  "使ったあと、同じ番に対象版の別個体へ入れ替えた場合、その個体を 1 回使える。規約 PC-LUCKY-STADIUM-REPLACEMENT@1・集合 CS-KYUURA-PLAY-TR8@1（TR7@1 の"
                                  "26 規約 + 1）・TR8 を明示選択した対戦だけで有効。設計は docs/rs1-lucky-stadium-replacement-design.md 12 章）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR8-SET", "source": TR8_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR8@1（CS-KYUURA-PLAY-TR7@1 の 26 規約と TR8 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR8@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1 は同じ ID・"
                 "版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR8-LUCKY-STADIUM-REPLACEMENT", "source": TR8_AGREEMENT_SOURCE,
     "statement": ("PC-LUCKY-STADIUM-REPLACEMENT@1: 「自分の番ごとに1回」と書かれたラッキースタジアムをこの番に使ったあと、同じ名前の別のカードに入れかわったとき、新しいカードの効果を"
                   "1 回使える。回数はプレイヤー・自分の番・カードの個体で数える。場のカードと、この番の同じ名前の記録のすべてのカードが、効果の登録の型 CoinDrawStadium で"
                   "once_stated のときだけ。"),
     "reading": ("UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT#lucky-once-stated-replacement（effects._check_stadium_use_count の RS1 の分岐。事例は effects.stadium_reuse_case）。"
                 "厳密側の停止（RS1）は active のまま。事例 #other（エネルギースタジアム・キョウの忍者ジム・いやしの野原・ラジオとう・PRN-027 を使った記録がある入れかえ）・"
                 "同じ個体の 2 回目・SX2・STB1・LK1・FG1 は対象外")},
]
# v0.256（docs/play-convention-tr9-v0.256.md）: 山札の上から決まった枚数をトラッシュする効果で山札が足りないときの続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧
# docs/play-stop-decision-sheet-v0.254.md の G2 のうち D11）。採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR9@1 の 1 規約の中身だけ（厳密側・既存の集合・FC1 と族のほかの
# コード・PC-STATED-COUNT-SHORT の案は変えない）。この記録は実装と同じ単位で入力へ
TR9_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                        "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2「決まった数に足りないときは、あるだけ処理する」を採用。範囲は FC1 の全部と HC6、"
                                  "入れ方は続行規約（新しい規約集合）。この版は HC6（D11）だけを実装し、FC1（D9）は次の版に分けた。規約 PC-DISCARD-DECK-SHORT@1・集合 "
                                  "CS-KYUURA-PLAY-TR9@1（TR8@1 の 27 規約 + 1）・TR9 を明示選択した対戦だけで有効）"),
                        "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR9-SET", "source": TR9_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR9@1（CS-KYUURA-PLAY-TR8@1 の 27 規約と TR9 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR9@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1 は"
                 "同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR9-DISCARD-DECK-SHORT", "source": TR9_AGREEMENT_SOURCE,
     "statement": ("PC-DISCARD-DECK-SHORT@1: 山札の上から決まった枚数のカードをトラッシュする効果で、その山札の枚数が足りないとき、山札にあるだけ（0 枚をふくむ）をトラッシュして、"
                   "そのあとの処理を行う。トラッシュしたカードを読む処理は、実際にトラッシュしたカードだけで行う。"),
     "reading": ("UNRESOLVED_DISCARD_DECK_SHORT（HC6 を投げる 7 か所: 熱血!・［あばれんぼう］・［おたけび］・要素 MillOwnDeck・MillOpponentDeck・DiscardOwnEnergy の deck_limit の"
                 "決定と答え。照会は effects.deck_short_continuation、記録は effects.deck_discard_count）。厳密側の停止（HC6）は active のまま。FC1・族のほかのコード"
                 "（山札の上から見る・引く効果の不足）・「好きなだけはがしてすてる」の 0 枚（HC5）は対象外")},
]
# v0.257（docs/play-convention-tr10-v0.257.md）: 決まった数に選べるものが足りないとき（FC1）の続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の G2 のうち D9 と、
# 選べるものが 0 のトレーナーの扱い）。採用したのは開発用の部分的な集合 CS-KYUURA-PLAY-TR10@1 の 1 規約の中身だけ（厳密側・既存の集合・族のほかのコード・
# PC-STATED-COUNT-SHORT と PC-HIDDEN-SEARCH-EMPTY の案は変えない）。この記録は実装と同じ単位で入力へ
TR10_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G2「決まった数に足りないときは、あるだけ処理する」を採用。範囲は FC1 の全部と HC6、"
                                   "入れ方は続行規約（新しい規約集合）。FC1 の、選ぶ数が 1 で選べるものが 0 のトレーナー 4 枚は「使えない」（採用済みの「対象がなければ使えない」と"
                                   "同じ形）。規約 PC-STATED-CARDS-SHORT@1・集合 CS-KYUURA-PLAY-TR10@1（TR9@1 の 28 規約 + 1）・TR10 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR10-SET", "source": TR10_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR10@1（CS-KYUURA-PLAY-TR9@1 の 28 規約と TR10 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR10@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR10-STATED-CARDS-SHORT", "source": TR10_AGREEMENT_SOURCE,
     "statement": ("PC-STATED-CARDS-SHORT@1: 説明が決まった数のカード・ポケモンを選ばせるとき、選べるものがその数より少なければ、あるだけを選んで、そのあとの処理を行う。"
                   "選べるものが 0 で、それが使う前に公開の情報で分かるトレーナーは使えない（カードは手札のまま）。ワザの効果で 0 なら、その内容を処理しない。"),
     "reading": ("UNRESOLVED_STATED_CARDS_SHORT の事例 #public-counts・#deck-contents（FC1 を投げるトレーナー 8 枚の型とワザの要素 9 つ。照会は effects.stated_short_continuation、"
                 "記録は effects.stated_count、使えない場面は effects.stated_none_rejection）。利用者が明示して決めたのは、あるだけ処理することと、0 のトレーナー 4 枚"
                 "（カツラのクイズ その2・カードめくりゲーム・ロケット団の暗躍・エネルギー増幅装置）が使えないこと。メンテナンス・クルミ・超エネルギーリムーブの 0 の場面を"
                 "同じ形（使えない）にしたこと、ワザの効果の 0 の場面（ラッキーたまご・おどろかす）で山札を切らないこと、エネルギーアークの 0 枚で山札を切ることは、"
                 "その決定を当てた実装の読み方。厳密側の停止（FC1）は active のまま")},
]
# v0.258（docs/play-convention-tr11-v0.258.md）: 「最大 N」「好きなだけ」で 0 を選べる続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の G1。範囲は族の全部）。
# この版で入れたのは、特殊能力の PW3 を除く 10 の停止コード（開発用の部分的な集合 CS-KYUURA-PLAY-TR11@1 の 1 規約）。PW3 は次の版。この記録は実装と同じ単位で入力へ
TR11_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1「「最大 N」「好きなだけ」は、選べるものがあっても 0 を選べる」を採用。"
                                   "範囲は族 PF-UP-TO-ZERO の全部（D6・D12・D14 と、残りの 8 コード）。入れ方は G2 と同じ続行規約（新しい規約集合）。D6（PW3）の、選べるカードが"
                                   "そもそもない場面は「場所で分ける」（見えない場所は使えて何も選ばずに終える。公開の情報で対象がなければ使えない）。規約 PC-UP-TO-ZERO-CHOICE@1・"
                                   "集合 CS-KYUURA-PLAY-TR11@1（TR10@1 の 29 規約 + 1）・TR11 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR11-SET", "source": TR11_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR11@1（CS-KYUURA-PLAY-TR10@1 の 29 規約と TR11 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR11@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR11-UP-TO-ZERO-CHOICE", "source": TR11_AGREEMENT_SOURCE,
     "statement": ("PC-UP-TO-ZERO-CHOICE@1: 説明の「最大 N」「好きなだけ」（「のぞむなら」「てよい」がない）で、選べるものがあっても 0 を選べる。選んだ数（0）だけ処理して、"
                   "そのあとの処理（山札を切る・コインなど）に進む。"),
     "reading": ("停止コード 10 個（GS1・HC5・HC7・RKB1・HZ1・NG1・PD2・RT1・SR2・UPZ1）の、0 の答えを止める箇所（照会は effects.zero_choice_continuation、記録は "
                 "effects.zero_choice_accepted、ワザの要素は programs.zero_choice）。利用者が明示して決めたのは、0 を選べることと、範囲が族の全部であること。"
                 "0 を選んだあとに山札を切る・コインを投げるなどのそのあとの処理を行うことは、決定用の一覧の案 A の文（選んだ数だけ処理して、そのあとの処理に進む）のとおり。"
                 "選べるものが公開の情報で 0 のトレーナー（夜の廃品回収・カツラのギャンブルの型・ロケット団のワナ）を使えないとしたことは、D6 の決定（公開の情報で対象が"
                 "なければ使えない）と同じ形を当てた実装の読み方。超エネルギー回収は、エネルギー回収の規約と同じく手札からの通常の使用だけ。特殊能力の PW3 はこの版に"
                 "入れていない（次の版）。採用済みの ER9・H4 の規約とその経路は変えていない。厳密側の停止は active のまま")},
]
# v0.259（docs/play-convention-tr12-v0.259.md）: 特殊能力で選ぶカードが 0 枚になるとき（PW3）の続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の G1 の D6:
# 場所で分ける）。開発用の部分的な集合 CS-KYUURA-PLAY-TR12@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR12_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の G1「0 を選べる」を族の全部で採用。D6（PW3）の、選べるカードが"
                                   "そもそもない場面は「場所で分ける」: 山札など見えない場所に選べるカードがないなら、使えて何も選ばずに終える（山札は切る）。公開の情報で対象が"
                                   "なければ使えない。入れ方は G2 と同じ続行規約（新しい規約集合）。規約 PC-POWER-ZERO-CARDS@1・集合 CS-KYUURA-PLAY-TR12@1（TR11@1 の 30 規約 + 1）・"
                                   "TR12 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR12-SET", "source": TR12_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR12@1（CS-KYUURA-PLAY-TR11@1 の 30 規約と TR12 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR12@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR12-POWER-ZERO-CARDS", "source": TR12_AGREEMENT_SOURCE,
     "statement": ("PC-POWER-ZERO-CARDS@1: 特殊能力で選ぶカードが 0 枚になるとき、選べるものがあるのに 0 枚を選ぶなら受け付ける。山札に選べるカードがないなら、使えて、"
                   "選ばずに山札を切って終える。公開の情報で選ぶもの・見るものがないなら使えない。"),
     "reading": ("停止コード UNRESOLVED_POWER_ZERO_CARDS（PW3）を投げる特殊能力の 16 の型（照会は effects.power_zero_continuation、記録は effects.power_zero_accepted、使えない場面は "
                 "effects.power_zero_unusable、山札の場面は effects.power_deck_search_problem・power_search_none、場に出たときの特殊能力は entry_blocked）。利用者が明示して"
                 "決めたのは、0 枚を選べること・見えない場所は使えて何も選ばずに終えること・公開の情報で対象がなければ使えないこと。山札が 0 枚（公開の枚数）を使えない側に"
                 "したこと、ベンチに空きがない［てしたをよぶ］・山札が 0 枚の場に出たときの特殊能力で使う機会を出さないこと、自分の手札に進化カードがない「ばける」を使えない側に"
                 "したこと（手札は使うプレイヤーが見ている）、山札に選べるカードがあるときの「1 枚選び出し」はかならず 1 枚選ぶことは、その決定を当てた実装の読み方。"
                 "厳密側の停止（PW3）は active のまま")},
]
# v0.260（docs/play-convention-tr13-v0.260.md）: ［でんせつのからだ］のポケモンを対象にするトレーナー（LB1）の続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の D1 の
# 案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR13@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR13_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D1 の案 A: 対象に選べて、トレーナーは使ったことになる。そのポケモンへの"
                                   "効果だけが起こらない。入れ方は続行規約・1 項目 1 版。規約 PC-LEGEND-BODY-TRAINER-TARGET@1・集合 CS-KYUURA-PLAY-TR13@1（TR12@1 の 31 規約 + 1）・"
                                   "TR13 を明示選択した対戦だけで有効。同じ決定で D2（RD9）・D4（HC4）も案 A に決まった。実装は次の版から）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR13-SET", "source": TR13_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR13@1（CS-KYUURA-PLAY-TR12@1 の 31 規約と TR13 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR13@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR13-LEGEND-BODY-TRAINER-TARGET", "source": TR13_AGREEMENT_SOURCE,
     "statement": ("PC-LEGEND-BODY-TRAINER-TARGET@1: ［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンを対象にするトレーナーは、選べて使える。"
                   "トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。"),
     "reading": ("停止コード UNRESOLVED_LEGEND_BODY_TRAINER_TARGET（LB1）で止める箇所のうち、効果の登録の型に印（TrainerEffect.legend_body_no_effect）のある 7 つの型"
                 "（照会は effects.legend_body_no_effect_lookup、段の処理は engine._trainer_step、決定の選択は decisions.push_trainer_decision・engine._resume_trainer、"
                 "記録は effects.legend_body_no_effect_record）。利用者が明示して決めたのは、選べて使えること・そのポケモンへの効果だけが起こらないこと。入れ替えで控えの側も"
                 "動かないこと、つけて使うトレーナーをつけずにトラッシュすること、規約がはたらく型を対象 1 匹への 1 つの効果だけの型に限ったこと（同じ段に条件の支払い・"
                 "コインがある型は今までどおり止める）は、その決定を当てた実装の読み方。厳密側の停止（LB1）は active のまま")},
]
# v0.261（docs/play-convention-tr14-v0.261.md）: ワザの効果でバトル場のポケモンをもどすときのきぜつの順番（RD9）の続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の D2 の
# 案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR14@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR14_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D2 の案 A: きぜつの処理（サイドを取る・勝ち負けの判定）を先に行う。"
                                   "対戦が続くなら、次の番のプレイヤーから、空いたバトル場にポケモンを出す。入れ方は続行規約・1 項目 1 版。規約 PC-LEAVE-KNOCKOUT-ORDER@1・集合 "
                                   "CS-KYUURA-PLAY-TR14@1（TR13@1 の 32 規約 + 1）・TR14 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR14-SET", "source": TR14_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR14@1（CS-KYUURA-PLAY-TR13@1 の 32 規約と TR14 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR14@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR14-LEAVE-KNOCKOUT-ORDER", "source": TR14_AGREEMENT_SOURCE,
     "statement": ("PC-LEAVE-KNOCKOUT-ORDER@1: ワザの効果でバトル場のポケモンを山札・手札にもどし、同じワザで HP 以上になったポケモンがいるとき、きぜつの処理（サイド・勝ち負け）を"
                   "先に行い、対戦が続くなら、次の番のプレイヤーから空いたバトル場にポケモンを出す。"),
     "reading": ("停止コード UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT（RD9）で止める箇所のうち、バトル場のポケモンをもどすワザの要素の 6 つの型（照会は "
                 "resolution.programs.leave_knockout_lookup、記録は leave_knockout_record。そのあとはワザのあとの既存の処理 resolution.flow）。利用者が明示して決めたのは、"
                 "ワザを使ったポケモンが自分を山札にもどす場面の順番。相手の対戦ポケモンをもどすワザ・行き先が手札のワザに同じ順番を当てたこと、もどす効果をワザの中で処理する"
                 "ことは、その決定を当てた実装の読み方。ワザの途中でかわりの対戦ポケモンを出すワザ・控えポケモンを山札にもどすワザは今までどおり止める。厳密側の停止（RD9）は "
                 "active のまま")},
]
# v0.262（docs/play-convention-tr15-v0.262.md）: 無色がまざるワザの多いエネルギーの数え方（HC4）の続行規約の採用（2026-12-16 の利用者の決定。決定用の一覧の D4 の案 A）。
# 開発用の部分的な集合 CS-KYUURA-PLAY-TR15@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR15_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-16",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D4 の案 A: 無色のぶんを「水」以外のエネルギーから先に払ったものとして、"
                                   "残った「水」エネルギーを数える。入れ方は続行規約・1 項目 1 版。規約 PC-EXTRA-ENERGY-COLORLESS@1・集合 CS-KYUURA-PLAY-TR15@1（TR14@1 の 33 規約 + 1）・"
                                   "TR15 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR15-SET", "source": TR15_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR15@1（CS-KYUURA-PLAY-TR14@1 の 33 規約と TR15 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR15@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR15-EXTRA-ENERGY-COLORLESS", "source": TR15_AGREEMENT_SOURCE,
     "statement": ("PC-EXTRA-ENERGY-COLORLESS@1: 必要なエネルギーに無色がまざるワザの「ワザに必要なエネルギーよりも多くついている」その色のエネルギーの数は、無色のぶんをほかの色の"
                   "エネルギーから先に払ったものとして、残ったその色のエネルギーを数える。"),
     "reading": ("停止コード UNRESOLVED_EXTRA_ENERGY_COLORLESS（HC4）で止める箇所（resolution.programs.ExtraEnergyMixed.value。効果の登録の型 ExtraEnergyDamageMixed の 7 つのワザ）。"
                 "利用者が明示して決めたのは、無色のぶんを「水」以外から先に払うこと。「水」エネルギーだけがついているときに、無色のぶんも「水」で払った数にすることは、"
                 "その決定を当てた実装の読み方。厳密側の停止（HC4）は active のまま")},
]
# v0.263（docs/play-convention-tr16-v0.263.md）: こんらんの 20 ダメージを「ワザによるダメージ」として扱う（A11）続行規約の採用（2026-12-17 の利用者の決定。決定用の一覧の D3 の案 A と、
# その範囲）。開発用の部分的な集合 CS-KYUURA-PLAY-TR16@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR16_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-17",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D3 の案 A: こんらんの 20 ダメージにプラスパワー・ディフェンダーを当てはめる。"
                                   "同じ日に、同じ問いで止めていたほかの効果にも広げると決めた。入れ方は続行規約・1 項目 1 版。規約 PC-CONFUSION-DAMAGE-AS-ATTACK@1・集合 "
                                   "CS-KYUURA-PLAY-TR16@1（TR15@1 の 34 規約 + 1）・TR16 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR16-SET", "source": TR16_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR16@1（CS-KYUURA-PLAY-TR15@1 の 34 規約と TR16 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR16@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR16-CONFUSION-DAMAGE-AS-ATTACK", "source": TR16_AGREEMENT_SOURCE,
     "statement": ("PC-CONFUSION-DAMAGE-AS-ATTACK@1: こんらんしたワザでワザを使ったポケモン自身が受ける 20 ダメージは「ワザによるダメージ」として、ダメージを変える効果を当てはめて"
                   "計算する。"),
     "reading": ("停止コード UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS（A11）で止める箇所（procedures.confusion_damage_ruling。解決の基盤 resolution.flow と v0.13 の確かめが使う）。"
                 "利用者が明示して決めたのは、プラスパワー・ディフェンダーを当てはめることと、同じ問いで止めていたほかの効果に広げること。効果をワザのダメージの計算の段階のまま"
                 "当てはめること・HP 以上の原因として記録するのを「こうてつか」を持つポケモンだけにすること・計算の順番の決定が要る場面を今までどおり止めることは、"
                 "その決定を当てた実装の読み方。厳密側の停止（A11）は active のまま")},
]
# v0.264（docs/play-convention-tr17-v0.264.md）: 色マーカーののっていないポケモンを選んだ「ハイパーテクスチャー」（HX1）の続行規約の採用（2026-12-17 の利用者の決定。決定用の一覧の
# D7 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR17@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR17_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-17",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D7 の案 A: 色マーカーがのっていなければ何もしない。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-HYPER-TEXTURE-UNMARKED@1・集合 CS-KYUURA-PLAY-TR17@1（TR16@1 の 35 規約 + 1）・TR17 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR17-SET", "source": TR17_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR17@1（CS-KYUURA-PLAY-TR16@1 の 35 規約と TR17 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR17@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR17-HYPER-TEXTURE-UNMARKED", "source": TR17_AGREEMENT_SOURCE,
     "statement": ("PC-HYPER-TEXTURE-UNMARKED@1: 「ハイパーテクスチャー」で色マーカーののっていないポケモンを選んだときは、何もしない（色を選ばず、色マーカーをのせない）。"),
     "reading": ("停止コード UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET（HX1）で止める箇所（resolution.programs.RemoveChosenMarker。選ぶと止めるポケモンの印・相手のワザとして使うときの"
                 "確かめ・選んだあとの処理）。利用者が明示して決めたのは、のっていなければ何もしないこと。どのポケモンにものっていなくてもワザを宣言できること・のっていない"
                 "ポケモンの「ワザをうけない」状態・「とうめい」を評価しないこと・相手のワザとして使うときも同じにすることは、その決定を当てた実装の読み方。"
                 "厳密側の停止（HX1）は active のまま")},
]
# v0.265（docs/play-convention-tr18-v0.265.md）: 「相手のポケモンにのっているダメージカウンター」を相手の対戦ポケモンだけで数える（CD4）続行規約の採用（2026-12-17 の利用者の決定。
# 決定用の一覧の D10 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR18@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR18_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-17",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D10 の案 A: 相手の対戦ポケモンのダメージカウンターだけを数える。入れ方は"
                                   "続行規約・1 項目 1 版。規約 PC-OPPONENT-POKEMON-COUNTERS-ACTIVE@1・集合 CS-KYUURA-PLAY-TR18@1（TR17@1 の 36 規約 + 1）・TR18 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR18-SET", "source": TR18_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR18@1（CS-KYUURA-PLAY-TR17@1 の 36 規約と TR18 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR18@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR18-OPPONENT-POKEMON-COUNTERS-ACTIVE", "source": TR18_AGREEMENT_SOURCE,
     "statement": ("PC-OPPONENT-POKEMON-COUNTERS-ACTIVE@1: 「相手のポケモンにのっているダメージカウンター×N のダメージを追加する」ワザの追加ダメージは、相手の対戦ポケモンに"
                   "のっているダメージカウンターだけで数える。"),
     "reading": ("停止コード UNRESOLVED_OPPONENT_POKEMON_COUNTERS（CD4）で止める箇所（resolution.programs.PlusDefenderCounters。相手の控えポケモンにダメージカウンターがのっていて、"
                 "読み方で基本となるダメージが変わるとき）。利用者が明示して決めたのは、相手の対戦ポケモンのぶんだけを数えること。こんらんのコインの前に止めないこと・相手の"
                 "ワザとして使うときも同じ式にすること・ダメージを受けない相手でも数えるところまでは同じにすることは、その決定を当てた実装の読み方。"
                 "厳密側の停止（CD4）は active のまま")},
]
# v0.266（docs/play-convention-tr19-v0.266.md）: 「オウムがえし」で出すワザに必要なエネルギーを求めない（MM2 のエネルギーの部分）続行規約の採用（2026-12-17 の利用者の決定。
# 決定用の一覧の D13 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR19@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR19_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-17",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D13 の案 A: 写すワザのエネルギー・条件は求めない。入れ方は"
                                   "続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1・集合 CS-KYUURA-PLAY-TR19@1（TR18@1 の 37 規約 + 1）・TR19 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR19-SET", "source": TR19_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR19@1（CS-KYUURA-PLAY-TR18@1 の 37 規約と TR19 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR19@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR19-MIRROR-MOVE-ENERGY-NOT-REQUIRED", "source": TR19_AGREEMENT_SOURCE,
     "statement": ("PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1: 「前の相手の番で受けた「ワザ」と同じ「ワザ」をだす」ワザは、出すワザに必要なエネルギーがこのカードについていなくても、"
                   "出せる。"),
     "reading": ("停止コード UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS（MM2）で止める箇所のうち、出すワザに必要なエネルギーを払えないとき（resolution.programs.RepeatReceivedAttack）。"
                 "利用者が明示して決めたのは、写すワザのエネルギー・条件を求めないこと。そのうちエネルギーの部分だけを入れた。出すワザの説明が書く条件をみたさないときは、"
                 "みたさない条件のあとの処理が決定に書かれていないので、規約に入れず、TR19 でも MM2 で止める。条件を先に確かめる順番・ついているエネルギーで決まる処理を"
                 "このカードのエネルギーで計算することは、その決定を当てた実装の読み方。厳密側の停止（MM2）は active のまま")},
]
# v0.267（docs/play-convention-tr20-v0.267.md）: 説明が弱点・抵抗力について書いていない控えへのダメージに弱点・抵抗力を計算しない（JS1）続行規約の採用（2026-12-18 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E1 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR20@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR20_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E1 の案 A: 説明に「「弱点・抵抗力」に関係なく」のない控えへの"
                                   "ダメージに、弱点・抵抗力を計算しない。入れ方は続行規約・1 項目 1 版。規約 PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1・集合 CS-KYUURA-PLAY-TR20@1"
                                   "（TR19@1 の 38 規約 + 1）・TR20 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR20-SET", "source": TR20_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR20@1（CS-KYUURA-PLAY-TR19@1 の 38 規約と TR20 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR20@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR20-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED", "source": TR20_AGREEMENT_SOURCE,
     "statement": ("PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1: 説明が弱点・抵抗力について書いていないワザの控えポケモンへのダメージには、弱点・抵抗力を計算しない。"),
     "reading": ("停止コード UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE（JS1）で止める箇所（resolution.programs の BenchDamage・ChosenBenchDamage・TargetDamage）。"
                 "利用者が明示して決めたのは、決定用の一覧の E1（場面の例は第1弾のダグトリオの「じしん」）で弱点・抵抗力を計算しないこと。JS1 で止めていたすべての箇所"
                 "（じばく・スパーク・相手が選ぶねこパンチなど）に当てること・記録をダメージの要素ごとに書くことは、その決定を当てた実装の読み方。"
                 "厳密側の停止（JS1）は active のまま")},
]
# v0.268（docs/play-convention-tr21-v0.268.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決めるこの要素のコインを説明どおり投げる（HC3 の一部）続行規約の採用
# （2026-12-18 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR21@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR21_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になる効果やダメージを決めるコインは、説明どおり"
                                   "投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR21@1"
                                   "（TR20@1 の 39 規約 + 1）・TR21 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR21-SET", "source": TR21_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR21@1（CS-KYUURA-PLAY-TR20@1 の 39 規約と TR21 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR21@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR21-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED", "source": TR21_AGREEMENT_SOURCE,
     "statement": ("PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1: ワザの効果を受けない相手の対戦ポケモンへの効果だけを決める、その要素のコインは、説明どおり投げる。結果は使わない。"),
     "reading": ("停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、その要素のコイン 1 枚の前の確かめ（resolution.programs の prevented_effect_coin）。"
                 "利用者が明示して決めたのは、決定用の一覧の E2（停止コード 3 つ）でコインを説明どおり投げ、結果を使わないこと。この版でこの箇所だけに当てること・"
                 "コインのあとに今の受けるかの評価を通すことは、その決定を当てた実装の読み方。HC3 のほかの箇所（ワザ全体のコインなど）・UNRESOLVED_PREVENTED_COIN_DAMAGE・"
                 "UNRESOLVED_EVADED_EFFECT_COIN の残りは、この規約に入っていない。厳密側の停止（HC3）は active のまま")},
]
# v0.269（docs/play-convention-tr22-v0.269.md）: ダメージを受けないポケモンへのダメージの量だけを決めるコインを説明どおり投げる（v0.4b の一部）続行規約の採用
# （2026-12-18 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR22@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR22_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になる効果やダメージを決めるコインは、説明どおり"
                                   "投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-COIN-DAMAGE-FLIPPED@1・集合 CS-KYUURA-PLAY-TR22@1"
                                   "（TR21@1 の 40 規約 + 1）・TR22 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR22-SET", "source": TR22_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR22@1（CS-KYUURA-PLAY-TR21@1 の 40 規約と TR22 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR22@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR22-PREVENTED-COIN-DAMAGE-FLIPPED", "source": TR22_AGREEMENT_SOURCE,
     "statement": ("PC-PREVENTED-COIN-DAMAGE-FLIPPED@1: ダメージを受けないポケモンへのダメージの量だけを決めるコインは、説明どおり投げる。結果は使わない。"),
     "reading": ("停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）で止める箇所のうち、3 か所の確かめ（resolution.programs の void_coin_question の相手の対戦ポケモンへの"
                 "ダメージ・控えへのダメージと、Damage.run のコインの前。prevented_coin_damage_stop）。利用者が明示して決めたのは、決定用の一覧の E2（停止コード 3 つ）でコインを"
                 "説明どおり投げ、結果を使わないこと。この版でこの 3 か所だけに当てること・コインのあとに今のダメージの処理を通すことは、その決定を当てた実装の読み方。"
                 "v0.4b のほかの箇所（控えポケモンを選ぶダメージ・配るダメージなど）・UNRESOLVED_EVADED_EFFECT_COIN の残りは、この規約に入っていない。"
                 "厳密側の停止（v0.4b）は active のまま")},
]
# v0.270（docs/play-convention-tr23-v0.270.md）: 「とうめい」で受けないと決まったあとの効果を決めるコインを説明どおり投げる（T19b の 2 つの経路）続行規約の採用
# （2026-12-18 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR23@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR23_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E2 の案 A: 無効になる効果やダメージを決めるコインは、説明どおり"
                                   "投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-EVADED-EFFECT-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR23@1"
                                   "（TR22@1 の 41 規約のうち PC-T19B-NULLIFIED-STATUS-COIN@1 を入れかえた 41 規約）・TR23 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR23-SET", "source": TR23_AGREEMENT_SOURCE,
     "statement": ("続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR23@1（CS-KYUURA-PLAY-TR22@1 の 41 規約のうち、PC-T19B-NULLIFIED-STATUS-COIN@1 を TR23 の 1 規約に"
                   "入れかえた 41 規約）を登録する。完成したプレイ用とは表示しない。"),
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR23@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1 は同じ ID・版・中身のまま。既定の集合は変えない。"
                 "規約を入れかえたのは、1 つの場面に 2 つの規約を置けない（集合の検査）ためで、利用者が明示して決めたことではない（実装の読み方）")},
    {"id": "AGR-PLAY-TR23-EVADED-EFFECT-COIN-FLIPPED", "source": TR23_AGREEMENT_SOURCE,
     "statement": ("PC-EVADED-EFFECT-COIN-FLIPPED@1: 相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、効果を決めるコインは、説明どおり投げる。"
                   "結果は使わない。"),
     "reading": ("停止コード UNRESOLVED_EVADED_EFFECT_COIN（T19b）で止める箇所のうち、v0.197 の経路（特殊状態の要素のコイン。PC-T19B-NULLIFIED-STATUS-COIN@1 と同じ処理）と、"
                 "新しい 2 つの経路（「にげる」の禁止だけを決めるその要素のコイン・特殊状態の要素 1 つだけを決めるワザ全体のコイン。resolution.programs の evaded_effect_coin_stop）。"
                 "利用者が明示して決めたのは、決定用の一覧の E2（停止コード 3 つ）でコインを説明どおり投げ、結果を使わないこと。この版でこの 2 つの経路だけに当てること・"
                 "v0.197 の規約を入れかえること・経路を規約の内容の paths で照会することは、その決定を当てた実装の読み方。T19b のほかの箇所は、この規約に入っていない。"
                 "厳密側の停止（T19b）は active のまま")},
]
# v0.271（docs/play-convention-tr24-v0.271.md）: 弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザ（PG1）の続行規約の採用（2026-12-18 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E9 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR24@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR24_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E9 の案 A: 弱点・抵抗力がなければ何もしない。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED@1・集合 CS-KYUURA-PLAY-TR24@1（TR23@1 の 41 規約 + 1）・TR24 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR24-SET", "source": TR24_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR24@1（CS-KYUURA-PLAY-TR23@1 の 41 規約と TR24 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR24@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR24-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED", "source": TR24_AGREEMENT_SOURCE,
     "statement": ("PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED@1: 弱点（抵抗力）を好きな色に「かえる」ワザで、そのポケモンに弱点（抵抗力）がないときは、何もしない"
                   "（色を選ばず、弱点・抵抗力を持たせない）。"),
     "reading": ("停止コード UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE（PG1）で止める箇所（resolution.programs の absent_weakness_resistance_stop。相手の対戦ポケモンの"
                 "弱点をかえる要素・ワザを使ったポケモン自身の抵抗力をかえる要素）。利用者が明示して決めたのは、弱点・抵抗力がなければ何もしないこと。「変えてよい」ワザでも"
                 "色を選ぶ決定を出さないこと・相手の対戦ポケモンの弱点では今までの停止と同じ位置（「ワザをうけない」状態・「とうめい」の評価のあと）で規約を当てること・"
                 "相手のワザとして使うときも同じにすることは、その決定を当てた実装の読み方。厳密側の停止（PG1）は active のまま")},
]
# v0.272（docs/play-convention-tr25-v0.272.md）: 同じ力が 2 匹以上ではたらきうるとき（DF1）の続行規約の採用（2026-12-18 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E6 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR25@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR25_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-18",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E6 の案 A: 1 つだけはたらく（効果は 1 匹ぶん）。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-SELF-EXCLUDING-POWER-ONE-WORKS@1・集合 CS-KYUURA-PLAY-TR25@1（TR24@1 の 42 規約 + 1）・TR25 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR25-SET", "source": TR25_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR25@1（CS-KYUURA-PLAY-TR24@1 の 42 規約と TR25 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR25@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1 は同じ ID・版・中身のまま。"
                 "既定の集合は変えない")},
    {"id": "AGR-PLAY-TR25-SELF-EXCLUDING-POWER-ONE-WORKS", "source": TR25_AGREEMENT_SOURCE,
     "statement": ("PC-SELF-EXCLUDING-POWER-ONE-WORKS@1: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く同じ力が、自分の場の 2 匹以上ではたらきうるとき、"
                   "1 つだけはたらく（効果は 1 匹ぶん）。"),
     "reading": ("停止コード UNRESOLVED_SELF_EXCLUDING_POWER_COPIES（DF1）で止める箇所のうち、［わるいはどう］の箇所（resolution.kernel の dark_pulse_modifier）。利用者が明示して"
                 "決めたのは、1 つだけはたらくこと（効果は 1 匹ぶん）。当てる箇所を監査の対局で出た［わるいはどう］の箇所だけにすること・候補の追加の量が同じときだけ続けること・"
                 "どれがはたらくかを決めずに、コインの記録に書く持ち主を候補の最初にすること（結果は変わらない）は、その決定を当てた実装の読み方。［DARK df］・［NORMAL df］ の"
                 "ダメージの計算の 3 か所（どれがはたらくかで受けるダメージ・要る決定が変わるときに止める）は、この規約に入っていない。厳密側の停止（DF1）は active のまま")},
]
# v0.273（docs/play-convention-tr26-v0.273.md）: ワザの処理が終わって変身がもどったポケモンのきぜつの時点（TK1）の続行規約の採用（2026-12-19 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E4 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR26@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR26_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E4 の案 A: その処理のきぜつといっしょに判定する。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1・集合 CS-KYUURA-PLAY-TR26@1（TR25@1 の 43 規約 + 1）・TR26 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR26-SET", "source": TR26_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR26@1（CS-KYUURA-PLAY-TR25@1 の 43 規約と TR26 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR26@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1 は同じ ID・版・中身のまま。"
                 "既定の集合は変えない")},
    {"id": "AGR-PLAY-TR26-TRANSFORM-REVERT-KNOCKOUT-TOGETHER", "source": TR26_AGREEMENT_SOURCE,
     "statement": ("PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1: ワザの処理が終わって変身の状態が変わり、HP がのっているダメージ以下になったポケモンのきぜつは、"
                   "そのワザのきぜつといっしょに判定する。"),
     "reading": ("停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、ワザの要素のあと・きぜつの判定の前に固定した変身の状態を解除する箇所"
                 "（resolution.flow の _finish_attack → effects.release_frozen_forms）。利用者が明示して決めたのは、その処理のきぜつといっしょに判定すること。当てる箇所を"
                 "監査の対局で多く出たワザの終わりの解除だけにすること・HP がのっているダメージ以下になる向きだけにすること（以下でなくなる向きは止める）は、その決定を当てた"
                 "実装の読み方。特殊能力・トレーナー・スタジアムの処理の終わりの解除、きぜつの処理などで姿が変わって最大HPが下がる場面の確かめ、ポケモンチェックの中の TK1 は、"
                 "この規約に入っていない。厳密側の停止（TK1）は active のまま")},
]
# v0.274（docs/play-convention-tr27-v0.274.md）: 「ダメージを与えた後、…」の効果で、ダメージを与えなかったとき（Z23）の続行規約の採用（2026-12-19 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E3 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR27@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR27_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.266.md の E3 の案 A: ダメージを与えなくても、あとの効果は与える。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-EFFECT-AFTER-NO-DAMAGE-APPLIES@1・集合 CS-KYUURA-PLAY-TR27@1（TR26@1 の 44 規約 + 1）・TR27 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR27-SET", "source": TR27_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR27@1（CS-KYUURA-PLAY-TR26@1 の 44 規約と TR27 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR27@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1 は同じ ID・版・中身のまま。"
                 "既定の集合は変えない")},
    {"id": "AGR-PLAY-TR27-EFFECT-AFTER-NO-DAMAGE-APPLIES", "source": TR27_AGREEMENT_SOURCE,
     "statement": ("PC-EFFECT-AFTER-NO-DAMAGE-APPLIES@1: 説明が「ダメージを与えた後、…」の効果は、そのダメージの要素がダメージを与えなかったときも与える"
                   "（「後」は順番として読む）。"),
     "reading": ("停止コード UNRESOLVED_EFFECT_AFTER_NO_DAMAGE（Z23）で止める 4 つの要素（特殊状態・相手の入れ替え・自分の入れ替え・自分を山札にもどす。"
                 "resolution.programs の effect_after_no_damage）。利用者が明示して決めたのは、ダメージを与えなくても、あとの効果は与えること。止めずにあとの効果の要素を"
                 "今までどおり続けること（その要素のほかの確かめは変えない）・受けるポケモンがうらのカードで、おもてにしてトラッシュした場面（Z23-d。対象がいない）を"
                 "入れないこと（止める）は、その決定を当てた実装の読み方。厳密側の停止（Z23）は active のまま")},
]
# v0.275（docs/play-convention-tr28-v0.275.md）: ［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき（TE1）の続行規約の
# 採用（2026-12-19 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E5 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR28@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR28_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E5 の案 A: 数える・トラッシュするときも、どの色としても扱う。範囲は監査の対局で"
                                   "止まった箇所だけ。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR@1・集合 CS-KYUURA-PLAY-TR28@1（TR27@1 の 45 規約 + 1）・"
                                   "TR28 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR28-SET", "source": TR28_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR28@1（CS-KYUURA-PLAY-TR27@1 の 45 規約と TR28 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR28@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR28-TRANSFORM-ENERGY-ANY-COLOR", "source": TR28_AGREEMENT_SOURCE,
     "statement": ("PC-TRANSFORM-ENERGY-ANY-COLOR@1: ［へんしん］のメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・"
                   "トラッシュするときも、どの色としても扱う。"),
     "reading": ("停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）で止める箇所のうち、監査の対局で止まった 2 つの要素（resolution.programs の ExtraEnergy・"
                 "DiscardOwnEnergy。transform_any_color）。利用者が明示して決めたのは、数える・トラッシュするときもどの色としても扱うことと、範囲を監査の対局で"
                 "止まった箇所だけにすること。ついているカードがすべて基本エネルギーカードのときだけ当てること（特殊エネルギーは TE2 の問い）・色の範囲の"
                 "どの読み方にも入っている色だけに当てること（TC1）・［すごいへんしん］（SV5）を入れないこと・その箇所のほかの確かめを変えないことは、"
                 "その決定を当てた実装の読み方。厳密側の停止（TE1）は active のまま")},
]
# v0.276（docs/play-convention-tr29-v0.276.md）: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき（DR13）の続行規約の採用
# （2026-12-19 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E7 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR29@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR29_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E7 の案 A: コインは投げ、結果は使わない。入れ方は続行規約・"
                                   "1 項目 1 版。規約 PC-ENERGY-DRAIN-NO-ENERGY-COIN@1・集合 CS-KYUURA-PLAY-TR29@1（TR28@1 の 46 規約 + 1）・TR29 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR29-SET", "source": TR29_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR29@1（CS-KYUURA-PLAY-TR28@1 の 46 規約と TR29 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR29@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1・TR28@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR29-ENERGY-DRAIN-NO-ENERGY-COIN", "source": TR29_AGREEMENT_SOURCE,
     "statement": ("PC-ENERGY-DRAIN-NO-ENERGY-COIN@1: ［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき、持ち主はコインを説明どおり 1 回投げる。"
                   "結果にかかわらず何もトラッシュしない。"),
     "reading": ("停止コード UNRESOLVED_ENERGY_DRAIN_NO_ENERGY（DR13）で止める 1 か所（resolution.kernel.drain_energy_from_damage_source）。利用者が明示して決めたのは、"
                 "コインを投げて結果を使わないこと。今までと同じ判定の記録（energy_drain_check）を書くこと・「おもて」でも決定を出さないこと・ダメージを与えたポケモンに"
                 "［KEEP］もはたらく場面（KP2 と重なる）を入れないこと（止める）・DR8 の確かめを先にすること（今までの順）は、その決定を当てた実装の読み方。"
                 "厳密側の停止（DR13）は active のまま")},
]
# v0.277（docs/play-convention-tr30-v0.277.md）: 「じごくのほのお」でトラッシュする悪エネルギーの「+10」（DK1）の続行規約の採用
# （2026-12-19 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E8 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR30@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR30_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E8 の案 A: トラッシュする悪エネルギーの「+10」も、このワザのダメージに"
                                   "当てはめる。入れ方は続行規約・1 項目 1 版。規約 PC-DISCARDED-ENERGY-BONUS-APPLIES@1・集合 CS-KYUURA-PLAY-TR30@1（TR29@1 の 47 規約 + 1）・"
                                   "TR30 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR30-SET", "source": TR30_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR30@1（CS-KYUURA-PLAY-TR29@1 の 47 規約と TR30 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR30@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1・TR28@1・TR29@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR30-DISCARDED-ENERGY-BONUS-APPLIES", "source": TR30_AGREEMENT_SOURCE,
     "statement": ("PC-DISCARDED-ENERGY-BONUS-APPLIES@1: ワザの効果でトラッシュする悪エネルギーの「+10」は、そのワザの相手の対戦ポケモンへのダメージに当てはめる"
                   "（説明どおりトラッシュはする）。"),
     "reading": ("停止コード UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS（DK1）で止める 1 か所（resolution.programs.DiscardTypeCardForBonus）。利用者が明示して決めたのは、"
                 "トラッシュする悪エネルギーの「+10」を当てはめること。トラッシュする前に計算した値を同じ段階（5 段階）で加えること・決定をまたいでも同じ値を使うこと・"
                 "ワザが使われた時の特殊状態で決める特殊能力がバトル場ではたらく場面（CP1 の比べと重なる）と加算でない変更効果を入れないこと（止める）は、"
                 "その決定を当てた実装の読み方。厳密側の停止（DK1）は active のまま")},
]
# v0.278（docs/play-convention-tr31-v0.278.md）: オニスズメの「オウムがえし」（受けたダメージと効果を与えるワザ）の続行規約 2 件（OM1・OM2）の採用
# （2026-12-19 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E10 の案 A と F6 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR31@1 の 2 規約。
# この記録は実装と同じ単位で入力へ
TR31_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-19",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.272.md の E10 の案 A: 受けたものを 1 度だけ与える。与えた効果はふつうに続く。"
                                   "F6 の案 A: 相手のワザで受けたダメージ・効果だけを与える。入れ方は続行規約で、F6 は E10 といっしょに入れる。規約 PC-MIRROR-MOVE-REFLECT-ONCE@1・"
                                   "PC-MIRROR-MOVE-ATTACK-ONLY@1・集合 CS-KYUURA-PLAY-TR31@1（TR30@1 の 48 規約 + 2）・TR31 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR31-SET", "source": TR31_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR31@1（CS-KYUURA-PLAY-TR30@1 の 48 規約と TR31 の 2 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR31@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1・TR28@1・TR29@1・"
                 "TR30@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR31-MIRROR-MOVE-REFLECT-ONCE", "source": TR31_AGREEMENT_SOURCE,
     "statement": ("PC-MIRROR-MOVE-REFLECT-ONCE@1: 受けたダメージと効果を与えるワザは、受けた続く効果（ねむり・こんらん）を 1 度だけ与え、与えた効果はふつうに続く。"),
     "reading": ("停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める 1 か所（resolution.programs.ReflectCheck）。利用者が明示して決めたのは、受けたものを 1 度だけ"
                 "与え、与えた効果はふつうに続くこと。当てる場面を、受けた続く効果がねむり・こんらんのどちらか 1 つだけのときにすること（どく（どくの量が受けた記録にない）・"
                 "持続する効果（与える処理がない）・2 つ以上の特殊状態（与える順番が要る）は止める）・受けたダメージのあとに特殊状態を与えることは、その決定を当てた実装の読み方。"
                 "厳密側の停止（OM1）は active のまま")},
    {"id": "AGR-PLAY-TR31-MIRROR-MOVE-ATTACK-ONLY", "source": TR31_AGREEMENT_SOURCE,
     "statement": ("PC-MIRROR-MOVE-ATTACK-ONLY@1: 受けたダメージと効果を与えるワザは、相手のワザで受けたダメージ・効果だけを与える（ワザ以外で受けたものは与えない）。"),
     "reading": ("停止コード UNRESOLVED_MIRROR_MOVE_NON_ATTACK（OM2）で止める 1 か所（resolution.programs.ReflectCheck）。利用者が明示して決めたのは、相手のワザで受けた"
                 "ダメージ・効果だけを与えること。相手のワザを受けていなければ与えるものがない（何もしない）こと・相手のワザで受けたものの扱い（OM1・エンジンの未対応の効果）を"
                 "今までどおりにすることは、その決定を当てた実装の読み方。厳密側の停止（OM2）は active のまま")},
]
# v0.281（docs/play-convention-tr32-v0.281.md）: ［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたとき（DP1 の 1 つの経路）の続行規約の採用
# （2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F1）。開発用の部分的な集合 CS-KYUURA-PLAY-TR32@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR32_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F1: 相手がダメージを受けない場面でも、コインは投げ、結果は使わない。"
                                   "入れ方は続行規約・1 項目 1 版。規約 PC-DARK-PULSE-VOIDED-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR32@1（TR31@1 の 50 規約 + 1）・"
                                   "TR32 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR32-SET", "source": TR32_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR32@1（CS-KYUURA-PLAY-TR31@1 の 50 規約と TR32 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR32@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1・TR28@1・TR29@1・"
                 "TR30@1・TR31@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR32-DARK-PULSE-VOIDED-COIN-FLIPPED", "source": TR32_AGREEMENT_SOURCE,
     "statement": ("PC-DARK-PULSE-VOIDED-COIN-FLIPPED@1: ワザのダメージを与えるときにコインを投げてダメージを追加する力は、そのダメージの要素が無効になったときも、"
                   "コインを説明どおり投げる。結果は使わない。"),
     "reading": ("停止コード UNRESOLVED_DARK_PULSE_TIMING（DP1）で止める箇所のうち、ダメージの要素を無効にしたあとの 1 か所（resolution.kernel.dark_pulse_voided。経路 "
                 "voided_damage_element）。利用者が明示して決めたのは、相手がダメージを受けない場面でもコインを投げて結果を使わないこと。当てる場面を、ワザの枠の・相手の"
                 "ポケモンへの・このワザでまだコインを投げていないダメージにすること、2 段階までに 0 以下のダメージ・受けるときのコインで受けないことになりうるダメージを"
                 "入れないこと（止める）、結果をこのワザの終わりまで持つこと（同じワザのあとのダメージは今までどおり止まる）、同じ力が 2 匹以上のときに v0.272 の規約を"
                 "いっしょに当てることは、その決定を当てた実装の読み方。厳密側の停止（DP1）は active のまま")},
]
# v0.282（docs/play-convention-tr33-v0.282.md）: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を写したポケモンが持つ続行規約の採用
# （2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の G1）。開発用の部分的な集合 CS-KYUURA-PLAY-TR33@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR33_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の G1 の案 A: 写したワザの「次の自分の番、このカードは「（このワザ）」を"
                                   "使えない」の効果はワザを使ったポケモンが持ち、次の自分の番、どの方法でもそのワザを使えない（写して使うこともできない）。入れ方は続行規約・1 項目 1 版。"
                                   "規約 PC-COPIED-SELF-ATTACK-LOCK-HELD@1・集合 CS-KYUURA-PLAY-TR33@1（TR32@1 の 51 規約 + 1）・TR33 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR33-SET", "source": TR33_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR33@1（CS-KYUURA-PLAY-TR32@1 の 51 規約と TR33 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR33@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1・TR4@1・TR6@1・TR7@1・TR8@1・"
                 "TR9@1・TR10@1・TR11@1・TR12@1・TR13@1・TR14@1・TR15@1・TR16@1・TR17@1・TR18@1・TR19@1・TR20@1・TR21@1・TR22@1・TR23@1・TR24@1・TR25@1・TR26@1・TR27@1・TR28@1・TR29@1・"
                 "TR30@1・TR31@1・TR32@1 は同じ ID・版・中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR33-COPIED-SELF-ATTACK-LOCK-HELD", "source": TR33_AGREEMENT_SOURCE,
     "statement": ("PC-COPIED-SELF-ATTACK-LOCK-HELD@1: ほかのワザを自分のワザとして使うワザで、「次の自分の番、このカードは「（このワザ）」を使えない」と書くワザを使ったら、"
                   "その効果は使ったポケモンが持つ。その番、そのポケモンは、そのワザを写して使うこともできない。"),
     "reading": ("エンジンの未対応のコード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK で止める箇所のうち、写すワザの「使えない」の要素（resolution.programs.SelfAttackLock）"
                 "の 1 か所（経路 copied_self_attack_lock）。利用者が明示して決めたのは、効果を写したポケモンが持ち、次の自分の番に同じワザを写して使えないこと。効果を写した"
                 "ワザを印刷したカードの id とワザの位置で記録すること（v0.49 の attack_card）・使えない番はそのワザを選べないものにすること・使えなくなるのが別のワザ"
                 "（ワンリキーの「きあいいっぱつ」）の場面を入れないこと（止める）・選べるワザがほかにないときと「オウムがえし」で同じワザを受けていたときの扱いを今までどおりに"
                 "すること（HC9・MM2 の停止）は、その決定を当てた実装の読み方。厳密側の停止は active のまま")},
]
# v0.283（docs/play-convention-tr34-v0.283.md）: 2 匹以上の「とうめい」のコインを、バトル場 → ベンチの並びの順に投げる続行規約の採用（2026-12-20 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち T27）。開発用の部分的な集合 CS-KYUURA-PLAY-TR34@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR34_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A: 「ダメージを受けたとき」・きぜつしたときの力は持ち主の"
                                   "プレイヤーが順番を選び、［とうめい］のコインはバトル場 → ベンチの並びの順に投げる。入れ方は続行規約で、この版はそのうち T27 だけ。"
                                   "規約 PC-TRANSPARENCY-COIN-BOARD-ORDER@1・集合 CS-KYUURA-PLAY-TR34@1（TR33@1 の 52 規約 + 1）・TR34 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR34-SET", "source": TR34_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR34@1（CS-KYUURA-PLAY-TR33@1 の 52 規約と TR34 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR34@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR33@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR34-TRANSPARENCY-COIN-BOARD-ORDER", "source": TR34_AGREEMENT_SOURCE,
     "statement": ("PC-TRANSPARENCY-COIN-BOARD-ORDER@1: 1 つのワザで 2 匹以上の「とうめい」を持つポケモンがダメージ・効果を受けるとき、コインは、そのポケモンの持ち主の場の"
                   "バトル場 → ベンチの並びの順に投げる。"),
     "reading": ("停止コード UNRESOLVED_TRANSPARENCY_COIN_ORDER（T27）で止める 1 か所（resolution.kernel._evasion_order_continue）。利用者が明示して決めたのは、バトル場 → ベンチの"
                 "並びの順に投げること。処理の順が並びの順と同じときだけ続けること（違う順・場をはなれた・場所が変わったときは止める）・持ち主の違うポケモンの場面を入れないこと"
                 "（止める）は、その決定を当てた実装の読み方。厳密側の停止（T27）は active のまま")},
]
# v0.284（docs/play-convention-tr35-v0.284.md）: きぜつしたときに使える特殊能力の候補が 2 つ以上あるとき、持ち主が順番を選ぶ続行規約の採用（2026-12-20 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち P32）。開発用の部分的な集合 CS-KYUURA-PLAY-TR35@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR35_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A: 「ダメージを受けたとき」・きぜつしたときの力は持ち主の"
                                   "プレイヤーが順番を選ぶ（両方にあるときは、番のプレイヤーの側から）。入れ方は続行規約で、この版はそのうち P32 の同じ持ち主の場面だけ。"
                                   "規約 PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1・集合 CS-KYUURA-PLAY-TR35@1（TR34@1 の 53 規約 + 1）・TR35 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR35-SET", "source": TR35_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR35@1（CS-KYUURA-PLAY-TR34@1 の 53 規約と TR35 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR35@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR34@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR35-POST-KNOCKOUT-POWERS-OWNER-ORDER", "source": TR35_AGREEMENT_SOURCE,
     "statement": ("PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1: 同じきぜつの処理で、きぜつしたときに使える特殊能力の候補が 2 つ以上あるとき、持ち主のプレイヤーが、使う順番を選ぶ。"),
     "reading": ("停止コード UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER（P32）で止める 1 か所（resolution.kernel.capture_post_knockout。規約は post_knockout_order_lookup で引く）。"
                 "利用者が明示して決めたのは、持ち主が順番を選ぶこと。決定の形（残りのカードから次に使うものを 1 枚選ぶ。選ばなければ残りのどれも使わない）・持ち主の違う候補を"
                 "入れないこと（止める）は、その決定を当てた実装の読み方。厳密側の停止（P32）は active のまま")},
]
# v0.285（docs/play-convention-tr36-v0.285.md）: 1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主が順番を選ぶ続行規約の採用（2026-12-20 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A のうち C34・C35）。開発用の部分的な集合 CS-KYUURA-PLAY-TR36@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR36_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F10 の案 A: 「ダメージを受けたとき」・きぜつしたときの力は持ち主の"
                                   "プレイヤーが順番を選ぶ（両方にあるときは、番のプレイヤーの側から）。入れ方は続行規約で、この版はそのうち C34・C35 の同じ持ち主の場面だけ。"
                                   "規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER@1・集合 CS-KYUURA-PLAY-TR36@1（TR35@1 の 54 規約 + 1）・TR36 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR36-SET", "source": TR36_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR36@1（CS-KYUURA-PLAY-TR35@1 の 54 規約と TR36 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR36@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR35@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR36-DAMAGE-TRIGGERS-OWNER-ORDER", "source": TR36_AGREEMENT_SOURCE,
     "statement": ("PC-DAMAGE-TRIGGERS-OWNER-ORDER@1: 1 つのワザのダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、"
                   "処理する順番を選ぶ。"),
     "reading": ("停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）で止める箇所のうち、ワザの枠の窓（resolution.programs.fire_or_suspend。規約は "
                 "kernel.deferred_order_lookup で引く）。利用者が明示して決めたのは、持ち主が順番を選ぶこと。決定の形（次に処理する効果を持つポケモンを 1 匹選ぶ。新しい決定 "
                 "deferred_order）・持ち主の違う効果・1 匹に 2 つ以上の効果・前の窓で処理したあとの窓・返すダメージの枠・ワザの実装の途中の窓を入れないこと（止める）は、"
                 "その決定を当てた実装の読み方。厳密側の停止（C34・C35）は active のまま")},
]
# v0.286（docs/play-convention-tr37-v0.286.md）: ［へんしょく］で変えた色が続く続行規約の採用（2026-12-20 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md
# の F3 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR37@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR37_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F3 の案 A: ［へんしょく］で変えた色は、場をはなれる・進化する・"
                                   "もう一度変えるまで続く（ベンチにもどったあと・力が消えているあいだも）。入れ方は続行規約。規約 PC-SHIFT-COLOR-KEEPS@1・集合 CS-KYUURA-PLAY-TR37@1"
                                   "（TR36@1 の 55 規約 + 1）・TR37 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR37-SET", "source": TR37_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR37@1（CS-KYUURA-PLAY-TR36@1 の 55 規約と TR37 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR37@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR36@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR37-SHIFT-COLOR-KEEPS", "source": TR37_AGREEMENT_SOURCE,
     "statement": ("PC-SHIFT-COLOR-KEEPS@1: ［へんしょく］で変えた色は、場をはなれる・進化する・もう一度変えるまで続く（使った番のあと・ベンチにもどったあと・この力が消えているあいだも）。"),
     "reading": ("停止コード UNRESOLVED_SHIFT_COLOR_DURATION（VS1）を生む色の読み方 effects.type_readings（effects.type_shift_determined。規約は "
                 "effects.shift_duration_continuation で引く）。いちばん上のカードが使ったときと違う記録・［せんすい］の色・色マーカーといっしょの場面（CE1・CE2・CM1）は"
                 "今のまま。色を読むたびに当てるので、規約を当てた記録は書かない（実装の読み方）。厳密側の停止（VS1）は active のまま")},
]
# v0.287（docs/play-convention-tr38-v0.287.md）: 「いしなだれ」で相手の対戦ポケモンも選べ、別のダメージとして受ける続行規約の採用（2026-12-21 の利用者の決定。決定用の一覧
# docs/play-stop-decision-sheet-v0.280.md の F4 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR38@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR38_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-21",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F4 の案 A: 「いしなだれ」は、相手の対戦ポケモンも選べる。別の 10 ダメージ"
                                   "として受ける。入れ方は続行規約。規約 PC-CHOSEN-ACTIVE-EXTRA-DAMAGE@1・集合 CS-KYUURA-PLAY-TR38@1（TR37@1 の 56 規約 + 1）・TR38 を明示選択した"
                                   "対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR38-SET", "source": TR38_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR38@1（CS-KYUURA-PLAY-TR37@1 の 56 規約と TR38 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR38@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR37@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR38-CHOSEN-ACTIVE-EXTRA-DAMAGE", "source": TR38_AGREEMENT_SOURCE,
     "statement": ("PC-CHOSEN-ACTIVE-EXTRA-DAMAGE@1: 「相手のポケモンを1匹選び、そのポケモンにも、…ダメージ」（「いしなだれ」）は、相手の対戦ポケモンも選べる。選んだら、"
                   "目安のダメージと別のダメージとして受ける。"),
     "reading": ("停止コード UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE（SLD1）で止める 1 か所（resolution.programs.AlsoTargetDamage.choice_problem。規約は "
                 "chosen_active_extra_damage_lookup で引く）。選んだ対戦ポケモンへのダメージは対戦ポケモンへのダメージの経路（弱点・抵抗力に関係なく。受ける側の効果は"
                 "別のダメージとしてもう一度はたらく）で、選んだときだけ規約の記録を書く（実装の読み方）。厳密側の停止（SLD1）は active のまま")},
]
# v0.289（docs/play-convention-tr39-v0.289.md）: こんらん状態のポケモンが手順 4 でワザを失敗したら、こんらんのコインは投げない続行規約の採用（2026-12-20 の利用者の決定。決定用の
# 一覧 docs/play-stop-decision-sheet-v0.280.md の F5 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR39@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR39_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F5 の案 A: 手順 4 でワザが失敗したら、こんらんのコインは投げない。"
                                   "入れ方は続行規約。規約 PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN@1・集合 CS-KYUURA-PLAY-TR39@1（TR38@1 の 57 規約 + 1）・TR39 を明示選択した"
                                   "対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR39-SET", "source": TR39_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR39@1（CS-KYUURA-PLAY-TR38@1 の 57 規約と TR39 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR39@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR38@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR39-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN", "source": TR39_AGREEMENT_SOURCE,
     "statement": ("PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN@1: こんらん状態のポケモンが、ワザを失敗させる効果（p.309 の手順 4）のコインでワザを失敗したら、"
                   "こんらんのコイン（手順 5）は投げない。"),
     "reading": ("停止コード UNRESOLVED_ATTACK_CHECK_CONFUSION（AC6）で止める 1 か所（resolution.flow._attack_check_failed。規約は "
                 "effects.attack_check_confusion_continuation で引く）。止めずに手順 4 のコインを投げ、「うら」ならワザは失敗し（attack_failed のあとに規約の記録）、"
                 "「おもて」なら今までどおり手順 5 に進む（実装の読み方）。2 つ以上の手順 4 の効果（AC13）・厳密側の停止（AC6）は active のまま")},
]
# v0.290（docs/play-convention-tr40-v0.290.md）: 時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザで、はがすのをワザの効果として扱う続行規約の採用（2026-12-20 の
# 利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F7 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR40@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR40_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F7 の案 A: はがすのはワザの効果で、こんらん・手順 4・ベイビィポケモンの"
                                   "ルールのどのコインでも、ワザが失敗したらトラッシュしない・手札にもどさない。入れ方は続行規約。規約 PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT@1・集合 "
                                   "CS-KYUURA-PLAY-TR40@1（TR39@1 の 58 規約 + 1）・TR40 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR40-SET", "source": TR40_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR40@1（CS-KYUURA-PLAY-TR39@1 の 58 規約と TR40 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR40@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR39@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR40-ENERGY-REMOVAL-AS-ATTACK-EFFECT", "source": TR40_AGREEMENT_SOURCE,
     "statement": ("PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT@1: ワザを失敗させうるコイン（こんらん・相手のバトル場のベイビィポケモンのルール・p.309 の手順 4）のあるポケモンが、時点の"
                   "決まらない「はがしてすてる」・「はがして手札にもどす」ワザを使うとき、はがすのをワザの効果として扱い、コインでワザが失敗したら、はがさない。"),
     "reading": ("停止コード UNRESOLVED_DISCARD_ENERGY_TIMING（HC1）で止める、はがす要素の宣言のあとの確かめ（resolution.programs.discard_timing_check。規約は "
                 "effects.discard_energy_timing_continuation で引く）。止めずにコインを投げ、ワザが失敗したら（resolution.flow のベイビィ・手順 4・こんらんの失敗の 3 か所）"
                 "規約の記録を書き、はがす要素を処理しない。失敗しなければ、はがす要素をワザの効果として処理する（実装の読み方）。相手のワザとして使うときの不足の読み・"
                 "厳密側の停止（HC1）は active のまま")},
]
# v0.291（docs/play-convention-tr41-v0.291.md）: 変わり身の術の入れ替えを、ワザの要素より先に投げるコインの前に聞く続行規約の採用（2026-12-20 の利用者の決定。決定用の一覧
# docs/play-stop-decision-sheet-v0.280.md の F8 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR41@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR41_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-20",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F8 の案 A: 入れ替えが先。コインはそのあと。入れ方は続行規約。"
                                   "規約 PC-NINJA-TRICK-BEFORE-ATTACK-COINS@1・集合 CS-KYUURA-PLAY-TR41@1（TR40@1 の 59 規約 + 1）・TR41 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR41-SET", "source": TR41_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR41@1（CS-KYUURA-PLAY-TR40@1 の 59 規約と TR41 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR41@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR40@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR41-NINJA-TRICK-BEFORE-ATTACK-COINS", "source": TR41_AGREEMENT_SOURCE,
     "statement": ("PC-NINJA-TRICK-BEFORE-ATTACK-COINS@1: キョウ秘伝,変わり身の術の「相手がワザを使う時」の入れ替えは、ワザの要素より先に投げるコイン（ベイビィポケモンのルール・"
                   "p.309 の手順 4・5・クチバシティジム）より先に聞き、コインはそのあとに投げる。"),
     "reading": ("停止コード UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER（NT1）で止める 1 か所（resolution.flow._attack_body。規約は effects.ninja_trick_order_continuation で引く）。"
                 "止めずに規約の記録を書き、入れ替えの決定（続きの情報 before_coins）を出す。答えのあと、入れ替えたあとの相手のバトル場でコインを投げ、ワザの要素を処理する"
                 "（resolution.flow._after_declaration。入れ替えは聞き直さない。実装の読み方）。XP1・厳密側の停止（NT1）は active のまま")},
]
# v0.292（docs/play-convention-tr42-v0.292.md）: 変わり身の術がついたポケモンを山札・手札にもどすとき、変わり身の術もいっしょにもどす続行規約の採用（2026-12-21 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F9 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR42@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR42_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-21",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F9 の案 A: 変わり身の術も、ポケモンといっしょにもどす。入れ方は続行規約。"
                                   "規約 PC-NINJA-TRICK-RETURNS-WITH-POKEMON@1・集合 CS-KYUURA-PLAY-TR42@1（TR41@1 の 60 規約 + 1）・TR42 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR42-SET", "source": TR42_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR42@1（CS-KYUURA-PLAY-TR41@1 の 60 規約と TR42 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR42@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR41@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR42-NINJA-TRICK-RETURNS-WITH-POKEMON", "source": TR42_AGREEMENT_SOURCE,
     "statement": ("PC-NINJA-TRICK-RETURNS-WITH-POKEMON@1: キョウ秘伝,変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札にもどす効果では、"
                   "変わり身の術も、ほかのついているカードと同じくいっしょにもどす（「バトル場をはなれた時、このカードをトラッシュする」ははたらかせない）。"),
     "reading": ("停止コード UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON（NT2）で止める 3 か所（ワザの要素の問い resolution.programs.ninja_trick_leave_question・"
                 "もどす処理の最後の確かめ zones._ninja_trick_guard・セキチクシティジムの選べるもの。規約は effects.ninja_trick_returns_continuation で引く）。止めずに、"
                 "もどすログの直前に規約の記録を書き、変わり身の術をいっしょに持ち主の山札・手札にもどす（実装の読み方）。バトル場からベンチにもどるときのトラッシュ・"
                 "厳密側の停止（NT2）は active のまま")},
]
# v0.293（docs/play-convention-tr43-v0.293.md）: フラッシュでおもてにした山札のカードを見えないまま手札へ移すとき、相手にも見えるものとして進める続行規約の採用（2026-12-21 の
# 利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F11 の案 A）。開発用の部分的な集合 CS-KYUURA-PLAY-TR43@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR43_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-21",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F11 の案 A: 山札から移すおもてのカードは、相手にも見えるものとして進める。"
                                   "入れ方は続行規約。規約 PC-FACE-UP-DECK-TAKE-SHOWN@1・集合 CS-KYUURA-PLAY-TR43@1（TR42@1 の 61 規約 + 1）・TR43 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR43-SET", "source": TR43_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR43@1（CS-KYUURA-PLAY-TR42@1 の 61 規約と TR43 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR43@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR42@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR43-FACE-UP-DECK-TAKE-SHOWN", "source": TR43_AGREEMENT_SOURCE,
     "statement": ("PC-FACE-UP-DECK-TAKE-SHOWN@1: フラッシュでおもてにした山札のカードを、いちばん上として見えないまま手札へ移す処理（上から 2 枚以上をまとめて引く・取る、"
                   "山札の途中から取る）では、移すおもてのカードは相手にも見えるものとして進める。"),
     "reading": ("停止コード UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE（FU3）の 3 つの事例（#draw: 引く前の確かめ faceup.require_draw_through_face_up、#decision-halt: コマンドのあとの"
                 "確かめ faceup.command_problem と、決定への答えのどれでも当たるときの HALTED、#quiz-precheck: クイズ・カードめくりゲームの使う前の確かめ。規約は "
                 "faceup.hidden_take_continuation で引く）。止めずに手札へ移し、コマンドの終わりに、持ち主・事例ごとに規約の記録と face_up_deck_taken（全員に公開。移したカードの "
                 "uid・カードの id）を書く（faceup.settle。実装の読み方）。FU1・FU2・FU4〜FU6・厳密側の停止（FU3）は active のまま")},
]
# v0.294（docs/play-convention-tr44-v0.294.md）: きあいのハチマキのコインを、相手のワザのダメージで残りHPがなくなった時点で投げる続行規約の採用（2026-12-21 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1 のうち、きあいのハチマキの部分）。開発用の部分的な集合 CS-KYUURA-PLAY-TR44@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR44_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-21",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1: ［ときわたり］・きあいのハチマキのコインは、残りHPがなくなった時点で"
                                   "投げる。入れ方は続行規約。F2 を 2 つの版に分け、この版はきあいのハチマキ。規約 PC-FOCUS-BAND-COIN-AT-HP-ZERO@1・集合 CS-KYUURA-PLAY-TR44@1"
                                   "（TR43@1 の 62 規約 + 1）・TR44 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR44-SET", "source": TR44_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR44@1（CS-KYUURA-PLAY-TR43@1 の 62 規約と TR44 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR44@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR43@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR44-FOCUS-BAND-COIN-AT-HP-ZERO", "source": TR44_AGREEMENT_SOURCE,
     "statement": ("PC-FOCUS-BAND-COIN-AT-HP-ZERO@1: きあいのハチマキの「相手のワザによるダメージで、…残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる。"
                   "「おもて」なら残りHP 10 で同じワザのあとの処理を受け、「うら」なら HP 以上のままで、あとの効果は与えない。"),
     "reading": ("停止コード UNRESOLVED_FOCUS_BAND_TIMING（FB1）で止める 4 か所のうち、HP を変える前に止める 3 つの経路（attack_element_target: ワザの要素の対象 "
                 "resolution.programs の knocked_out、later_damage: さらにダメージを受ける kernel のダメージの処理、damage_source_effect: ダメージを与えたポケモンとして効果を受ける "
                 "kernel._damage_source。規約は continuation_for_path で引く）。止めずに規約の記録を書き、その時点でハチマキのコインを投げる（kernel.focus_band_now。v0.203 と同じ処理。"
                 "実装の読み方）。ダメージカウンターの経路（のせたあとに確かめる）・TW1・KS1・厳密側の停止（FB1）は active のまま")},
]
# v0.295（docs/play-convention-tr45-v0.295.md）: ［ときわたり］のコインを、相手のワザのダメージで残りHPがなくなった時点で投げる続行規約の採用（2026-12-21 の利用者の決定。
# 決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1 のうち、［ときわたり］の部分）。開発用の部分的な集合 CS-KYUURA-PLAY-TR45@1 の 1 規約。この記録は実装と同じ単位で入力へ
TR45_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-21",
                         "where": ("本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F2 の案 1: ［ときわたり］・きあいのハチマキのコインは、残りHPがなくなった時点で"
                                   "投げる。入れ方は続行規約。F2 を 2 つの版に分け、この版は［ときわたり］。規約 PC-TIME-TRAVEL-COIN-AT-HP-ZERO@1・集合 CS-KYUURA-PLAY-TR45@1"
                                   "（TR44@1 の 63 規約 + 1）・TR45 を明示選択した対戦だけで有効）"),
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR45-SET", "source": TR45_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR45@1（CS-KYUURA-PLAY-TR44@1 の 63 規約と TR45 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": ("conventions.SETS の CS-KYUURA-PLAY-TR45@1（usage development・completeness halts_at_undecided）。CS-KYUURA-CURRENT@1・S2A@1・PO@1・TR3@1〜TR44@1 は同じ ID・版・"
                 "中身のまま。既定の集合は変えない")},
    {"id": "AGR-PLAY-TR45-TIME-TRAVEL-COIN-AT-HP-ZERO", "source": TR45_AGREEMENT_SOURCE,
     "statement": ("PC-TIME-TRAVEL-COIN-AT-HP-ZERO@1: ［ときわたり］の「相手のワザのダメージで残りHPがなくなったとき、コインを投げる」は、残りHPがなくなった時点で投げる。"
                   "「おもて」ならその時点で山札にもどり、同じワザのあとの効果は与えない。「うら」なら HP 以上のままで、あとの効果は与えない。"),
     "reading": ("停止コード UNRESOLVED_TIME_TRAVEL_TIMING（TW1）で止める箇所のうち、HP 以上になったポケモンが同じワザの要素の対象になる経路（attack_element_target。"
                 "resolution.programs の knocked_out。規約は continuation_for_path で引く）。きぜつの判定の窓と同じ確かめ（TW2・持ち主の番・［ずらかる］は止める。このワザでもう"
                 "きあいのハチマキのコインを投げたポケモンも TW2）のあと、止めずに規約の記録を書き、その時点で［ときわたり］のコインを投げる（flow.time_travel_flip。v0.117 と同じ処理。"
                 "実装の読み方）。この番のきぜつの判定の窓では投げ直さない。ほかの経路・厳密側の停止（TW1）は active のまま")},
]
# v0.323（docs/play-convention-tr46-v0.323.md）: 写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつは、相手のきぜつと同時に判定する。きぜつのあとの交代で出して変身したポケモンのきぜつは、出したすぐあとに判定する続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H1 の案 A）。この記録は実装と同じ単位で入力へ
TR46_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H1 の案 A: 写したワザで相手をきぜつさせて姿がもどったメタモンのきぜつは、相手のきぜつと同時に判定する。交代で出したメタモンのきぜつは、バトル場に出たすぐあとに、別のきぜつとして判定する。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR46@1・TR46 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR46-SET", "source": TR46_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR46@1（CS-KYUURA-PLAY-TR45@1 の 64 規約のうち、PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1 を PC-TRANSFORM-CHANGE-KNOCKOUT@1 に入れかえた 64 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR46@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR46-TRANSFORM-CHANGE-KNOCKOUT", "source": TR46_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT@1: 変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンのきぜつは、ワザの処理の終わりなら、そのワザのきぜつといっしょに判定する。変身のもとがそのワザできぜつしたためなら、そのきぜつと同時に「きぜつ」する。きぜつのあとの交代でバトル場に出て変身したためなら、出たすぐあとに、別の「きぜつ」として判定する。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.273 のワザの終わりの解除の箇所（effects.release_frozen_forms）と、ワザのあとのきぜつの処理で変身のもとが場をはなれる経路（flow.transform_reverted_with）・きぜつのあとの交代で出したポケモンの経路（flow.transform_promoted_knockout）。新しい 2 つの経路は continuation_for_path で引く。ほかの箇所・厳密側の停止（TK1）は active のまま"},
]
# v0.324（docs/play-convention-tr47-v0.324.md）: 「やみのはどう」・「モクモク」の効果の間に場に出た・進化したポケモンの特殊能力も止まる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H6 の案 A）。この記録は実装と同じ単位で入力へ
TR47_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H6 の案 A: あとから場に出た・進化したポケモンの特殊能力も止まる。入れ方は続行規約・1 項目 1 版。規約 PC-FIELD-SUPPRESSION-NEW-POKEMON@1・集合 CS-KYUURA-PLAY-TR47@1・TR47 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR47-SET", "source": TR47_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR47@1（CS-KYUURA-PLAY-TR46@1 の 64 規約と TR47 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR47@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR47-FIELD-SUPPRESSION-NEW-POKEMON", "source": TR47_AGREEMENT_SOURCE,
     "statement": "PC-FIELD-SUPPRESSION-NEW-POKEMON@1: 「おたがいの場にいるすべてのポケモンは、特殊能力を使うことができず、その力も消える」という、期間のあるワザの効果（やみのはどう・モクモク）は、その期間に場に出た・進化したポケモンにも当たる。",
     "reading": "停止コード UNRESOLVED_DARK_WAVE_NEW_POKEMON（DW1）で止める箇所（effects.attack_field_power_suppression_entry_check）のうち、場に出す（enter）・進化させる（evolve）経路。continuation_for_path で引く。特殊能力が止まることは continuous.power_suppressed（場のすべてのポケモン）が決める。退化の経路・厳密側の停止（DW1）は active のまま"},
]
# v0.326（docs/play-convention-tr48-v0.326.md）: 相手のワザの途中で残りHPが「10」になったら、［ずらかる］はその時点ではたらく続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H7 の案 A）。この記録は実装と同じ単位で入力へ
TR48_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H7 の案 A: 残りHPが「10」になった時点（ダメージのすぐあと）ではたらく。相手がいなくなった処理は行わず、自分への処理は行う。入れ方は続行規約・1 項目 1 版。規約 PC-SCRAM-AT-REMAINING-HP@1・集合 CS-KYUURA-PLAY-TR48@1・TR48 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR48-SET", "source": TR48_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR48@1（CS-KYUURA-PLAY-TR47@1 の 65 規約と TR48 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR48@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR48-SCRAM-AT-REMAINING-HP", "source": TR48_AGREEMENT_SOURCE,
     "statement": "PC-SCRAM-AT-REMAINING-HP@1: ［ずらかる］の「残りHPが「10」になった時、必ずはたらく」は、相手のワザの途中なら、そのダメージの処理のすぐあとにはたらく。ワザの残りの処理のうち、山札にもどったポケモンへのものは、対象がいないので行わない。ワザを使ったポケモンへのものは行う。",
     "reading": "停止コード UNRESOLVED_SCRAM_TIMING（SC1）で止める箇所のうち、ワザの残りの要素がある箇所（kernel.settle_scram）で、もどるのがワザを使ったプレイヤーの相手のポケモン 1 匹だけの経路。事例 command で引く。もどしたポケモンは res.secret_lost に入れ、残りの要素では対象がいない扱い。ほかの箇所・厳密側の停止（SC1）は active のまま"},
]
# v0.328（docs/play-convention-tr49-v0.328.md）: ダメージを受けないポケモンを選んだときも、そのダメージを決めるコインは説明どおり投げる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H2 の案 A）。この記録は実装と同じ単位で入力へ
TR49_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H2 の案 A: 控えを選び、コインを投げる。結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR49@1・TR49 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR49-SET", "source": TR49_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR49@1（CS-KYUURA-PLAY-TR48@1 の 66 規約のうち、PC-PREVENTED-COIN-DAMAGE-FLIPPED@1 を PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 に入れかえた 66 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR49@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR49-NULLIFIED-DAMAGE-COIN-FLIPPED", "source": TR49_AGREEMENT_SOURCE,
     "statement": "PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1: ダメージを受けないポケモンへのダメージの量だけを決めるコインは、説明どおり投げる。先に選んだ 1 匹へのダメージだけを決めるコインも同じ。結果は使わない（ダメージは無効のまま）。",
     "reading": "停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）で止める箇所のうち、v0.269 の 2 つの確かめ（programs.prevented_coin_damage_stop）と、選んだ個体へのダメージの要素（programs.TargetDamage）のコインの前の確かめ。新しい経路は continuation_for_path で引く。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.329（docs/play-convention-tr50-v0.329.md）: ワザを使うときにコインを投げる効果を 2 つ以上受けていたら、効果ごとに 1 枚ずつ、受けた順に投げる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H8 の案 A）。この記録は実装と同じ単位で入力へ
TR50_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H8 の案 A: 効果ごとに 1 枚ずつ、受けた順に投げる。1 枚でも「うら」ならワザは失敗し、残りのコインは投げない。入れ方は続行規約・1 項目 1 版。規約 PC-ATTACK-CHECKS-ONE-COIN-EACH@1・集合 CS-KYUURA-PLAY-TR50@1・TR50 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR50-SET", "source": TR50_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR50@1（CS-KYUURA-PLAY-TR49@1 の 66 規約と TR50 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR50@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR50-ATTACK-CHECKS-ONE-COIN-EACH", "source": TR50_AGREEMENT_SOURCE,
     "statement": "PC-ATTACK-CHECKS-ONE-COIN-EACH@1: 「ワザを使うときにコインを投げ、「うら」ならワザは失敗する」という効果（p.309 の手順 4）を、ワザで 2 つ以上受けているポケモンは、効果ごとに 1 枚ずつ、受けた順に投げる。どれかが「うら」なら、そこでワザは失敗し、残りの効果のコインは投げない。すべて「おもて」なら次の手順に進む。",
     "reading": "停止コード UNRESOLVED_MULTIPLE_ATTACK_CHECKS（AC13）で止める箇所（flow._attack_check_failed）のうち、［はんこう］のない場面。最初の「うら」で失敗する。［はんこう］と重なる場面・厳密側の停止（AC13）は active のまま"},
]
# v0.330（docs/play-convention-tr51-v0.330.md）: ［へんしん］のメタモンのエネルギーは、必要なエネルギーに無色がまじるワザの「多いエネルギー」でも、どの色としても数える続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H3 の案 A）。この記録は実装と同じ単位で入力へ
TR51_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H3 の案 A: この要素にも広げる（ついているエネルギーを、どの色としても数える）。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1・集合 CS-KYUURA-PLAY-TR51@1・TR51 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR51-SET", "source": TR51_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR51@1（CS-KYUURA-PLAY-TR50@1 の 67 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR@1 を PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 に入れかえた 67 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR51@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR51-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", "source": TR51_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1: ［へんしん］のメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・トラッシュするときも、どの色としても扱う。必要なエネルギーに無色がまじるワザの、多い「○」エネルギーの数も同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）で止める箇所のうち、v0.275 の 2 つの要素と、programs.ExtraEnergyMixed。新しい経路は continuation_for_path で引く。ほかの箇所・厳密側の停止（TE1）は active のまま"},
]
# v0.331（docs/play-convention-tr52-v0.331.md）: オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・ワザを使うときのコインの効果も、1 度だけ与える続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H4 の案 A）。この記録は実装と同じ単位で入力へ
TR52_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H4 の案 A: 3 つとも、受けたものを 1 度だけ与える。与えた効果は、もとの効果と同じ長さだけ続く。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1・集合 CS-KYUURA-PLAY-TR52@1・TR52 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR52-SET", "source": TR52_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR52@1（CS-KYUURA-PLAY-TR51@1 の 67 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE@1 を PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 に入れかえた 67 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR52@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR52-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", "source": TR52_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1: オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けたねむり・こんらん・どく・「にげる」の禁止・ワザを使うときのコインの効果のうち、受けた 1 つを、1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.278 の場面と、どく・「にげる」の禁止・手順 4 のコインの効果だけを受けた場面。新しい経路は continuation_for_path で引き、量・期間は受けたワザの登録の要素（programs.received_element）から求める。ほかの場面・厳密側の停止（OM1）は active のまま"},
]
# v0.332（docs/play-convention-tr53-v0.332.md）: 「きぜつ」しない効果（こらえる・こうてつか）は、残りHPがなくなった時点で残りHPを「10」にする続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H9 の案 A）。この記録は実装と同じ単位で入力へ
TR53_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H9 の案 A: 残りHPがなくなった時点で「10」にする。ワザの残りの効果は、残りHP「10」のポケモンが受ける。入れ方は続行規約・1 項目 1 版。規約 PC-KO-SURVIVAL-AT-HP-ZERO@1・集合 CS-KYUURA-PLAY-TR53@1・TR53 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR53-SET", "source": TR53_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR53@1（CS-KYUURA-PLAY-TR52@1 の 67 規約と TR53 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR53@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR53-KO-SURVIVAL-AT-HP-ZERO", "source": TR53_AGREEMENT_SOURCE,
     "statement": "PC-KO-SURVIVAL-AT-HP-ZERO@1: 「ワザによるダメージで残りHPがなくなっても「きぜつ」しない。その場合、残りHPは「10」になる」という効果は、残りHPがなくなった時点ではたらく。同じワザのダメージ以外の効果は、残りHPが「10」のポケモンが受ける。",
     "reading": "停止コード UNRESOLVED_KO_SURVIVAL_TIMING（KS1）で止める箇所のうち、HP 以上になったポケモンが同じワザの要素の対象になる経路（programs の knocked_out から kernel.knockout_survival_now）。continuation_for_path で引く。きぜつの判定の窓と同じ確かめ（KS2・TW2・［ずらかる］）を通す。ほかの経路・厳密側の停止（KS1）は active のまま"},
]
# v0.333（docs/play-convention-tr54-v0.333.md）: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーカードとして数える・選べる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H10 の案 A）。この記録は実装と同じ単位で入力へ
TR54_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H10 の案 A: 「雷」エネルギーカードとして数える・選べる（範囲は、ワザを使うポケモンについているカードを数える・選ぶワザ）。入れ方は続行規約・1 項目 1 版。規約 PC-RAINBOW-AS-TYPED-OWN-CARD@1・集合 CS-KYUURA-PLAY-TR54@1・TR54 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR54-SET", "source": TR54_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR54@1（CS-KYUURA-PLAY-TR53@1 の 68 規約と TR54 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR54@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR54-RAINBOW-AS-TYPED-OWN-CARD", "source": TR54_AGREEMENT_SOURCE,
     "statement": "PC-RAINBOW-AS-TYPED-OWN-CARD@1: ワザの説明が、ワザを使うポケモンについている「○」エネルギーカードを数える・選ぶ（トラッシュする・つけかえるなど）とき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカードとして数える・選べる。",
     "reading": "停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）で止める箇所のうち、programs.transform_energy_question を own_cards で呼ぶ要素（自分のエネルギーカードのトラッシュ・つけかえ・枚数）。continuation_for_path で引き、数える・選べるカードは effects.attached_basic_energy が、記録のあるワザのあいだだけ広げる。ほかの箇所・厳密側の停止（RB1）は active のまま"},
]
# v0.334（docs/play-convention-tr55-v0.334.md）: ［とうめい］で受けないと決まったあとの、「おもて」と「うら」で別の特殊状態にするコインも、説明どおり投げる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H5 の案 A）。この記録は実装と同じ単位で入力へ
TR55_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H5 の案 A: ［とうめい］が「おもて」になっても、ワザのコインを投げる。結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1・集合 CS-KYUURA-PLAY-TR55@1・TR55 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR55-SET", "source": TR55_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR55@1（CS-KYUURA-PLAY-TR54@1 の 69 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED@1 を PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 に入れかえた 69 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR55@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR55-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", "source": TR55_AGREEMENT_SOURCE,
     "statement": "PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1: 相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、効果を決めるコインは、説明どおり投げる。「おもて」と「うら」で別の特殊状態にするコインも同じ。結果は使わない（効果は無効のまま）。",
     "reading": "停止コード UNRESOLVED_EVADED_EFFECT_COIN（T19b）で止める箇所のうち、v0.270 の経路と、特殊状態の要素（programs.Status）の「うら」の効果のあるコイン。continuation_for_path で引く。ほかの箇所・厳密側の停止（T19b）は active のまま"},
]
# v0.335（docs/play-convention-tr56-v0.335.md）: 「みらいよち」で山札が 3 枚より少なければ、あるだけ見て並べかえる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H11 の案 A）。この記録は実装と同じ単位で入力へ
TR56_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H11 の案 A: あるだけ見て、並べかえる。0 枚なら何もしない。入れ方は続行規約・1 項目 1 版。規約 PC-ARRANGE-DECK-TOP-SHORT@1・集合 CS-KYUURA-PLAY-TR56@1・TR56 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR56-SET", "source": TR56_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR56@1（CS-KYUURA-PLAY-TR55@1 の 69 規約と TR56 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR56@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR56-ARRANGE-DECK-TOP-SHORT", "source": TR56_AGREEMENT_SOURCE,
     "statement": "PC-ARRANGE-DECK-TOP-SHORT@1: 「自分または相手の山札の上から3枚のカードを見る。その後、その3枚を好きな順番に入れ替えて、もとの山札の上にもどす」というワザで、選んだ山札が 3 枚より少なければ、あるだけ見て並べかえる。0 枚なら何もしない。",
     "reading": "停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）で止める箇所のうち、programs.ArrangeDeckTop（ちょうどの枚数）。continuation_for_path で引く。ほかのワザ・厳密側の停止（LT1）は active のまま"},
]
# v0.336（docs/play-convention-tr57-v0.336.md）: バトル場をはなれられないポケモンをもどす・入れ替えるかを決めるワザのコインは、説明どおり投げる。はなれない続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H12 の案 A）。この記録は実装と同じ単位で入力へ
TR57_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H12 の案 A: コインは投げる。「おもて」でも、山札にもどらない。ダメージは与える（ワザのコインだけ）。入れ方は続行規約・1 項目 1 版。規約 PC-LEAVE-LOCKED-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR57@1・TR57 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR57-SET", "source": TR57_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR57@1（CS-KYUURA-PLAY-TR56@1 の 70 規約と TR57 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR57@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR57-LEAVE-LOCKED-COIN-FLIPPED", "source": TR57_AGREEMENT_SOURCE,
     "statement": "PC-LEAVE-LOCKED-COIN-FLIPPED@1: 「バトル場をはなれられない」効果を受けているポケモンを、山札や手札にもどす・控えと入れ替えるかだけを決める、ワザのコインは、説明どおり投げる。はなれさせる面でも、はなれない。ワザのほかの部分は行う。",
     "reading": "停止コード UNRESOLVED_LEAVE_LOCK_NO_EFFECT（AL2）で止める箇所のうち、programs._leave_prevented の、その要素のコイン。continuation_for_path で引く。ワザ全体のコイン・トレーナー・特殊能力・厳密側の停止（AL2）は active のまま"},
]
# v0.337（docs/play-convention-tr58-v0.337.md）: きあいのハチマキのコインを先に投げ、「うら」で「きぜつ」するときだけ学習装置を使える続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H13 の案 A）。この記録は実装と同じ単位で入力へ
TR58_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H13 の案 A: 先に、きあいのハチマキのコインを投げる。「うら」で「きぜつ」するときだけ、学習装置を使える。入れ方は続行規約・1 項目 1 版。規約 PC-FOCUS-BAND-BEFORE-EXP-ALL@1・集合 CS-KYUURA-PLAY-TR58@1・TR58 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR58-SET", "source": TR58_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR58@1（CS-KYUURA-PLAY-TR57@1 の 71 規約と TR58 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR58@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR58-FOCUS-BAND-BEFORE-EXP-ALL", "source": TR58_AGREEMENT_SOURCE,
     "statement": "PC-FOCUS-BAND-BEFORE-EXP-ALL@1: きあいのハチマキのついた対戦ポケモンが、相手のワザのダメージで残りHPをなくし、同じ持ち主の学習装置もはたらきうるとき、先にきあいのハチマキのコインを投げる。「おもて」なら「きぜつ」しないので学習装置は使えない。「うら」で「きぜつ」するとき、学習装置を使うかを聞く。",
     "reading": "停止コード UNRESOLVED_KO_PREVENTION_ORDER（G40・G16）で止める箇所のうち、ワザのあとのきぜつの判定の窓（flow._finish_attack）で、候補が同じ対戦ポケモンのきあいのハチマキ 1 つと学習装置だけの場面（flow.band_before_exp_all）。continuation_for_path で引く。ほかの組み合わせ・厳密側の停止は active のまま"},
]
# v0.338（docs/play-convention-tr59-v0.338.md）: 「ダメージシフト」で相手が効果を受けないとき、自分の側のダメージカウンターはとりのぞき、相手にはのせない続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H14 の案 A）。この記録は実装と同じ単位で入力へ
TR59_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H14 の案 A: 自分の側のダメージカウンターはとりのぞく。相手にはのせない。入れ方は続行規約・1 項目 1 版。規約 PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1・集合 CS-KYUURA-PLAY-TR59@1・TR59 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR59-SET", "source": TR59_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR59@1（CS-KYUURA-PLAY-TR58@1 の 72 規約と TR59 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR59@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR59-COUNTER-SHIFT-OWN-SIDE-ONLY", "source": TR59_AGREEMENT_SOURCE,
     "statement": "PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1: 「自分と自分の控えポケモン全員から、ダメージカウンターを1つずつとりのぞき、とりのぞいたダメージカウンターをすべて、相手にのせる」というワザで、相手がその効果を受けないとき、自分の側からはとりのぞき、相手にはのせない。",
     "reading": "停止コード UNRESOLVED_COUNTER_TRANSFER_PROTECTED（CX1）で止める箇所のうち、programs.ShiftCountersToOpponent。continuation_for_path で引く。取り替える・のせかえるワザ・厳密側の停止（CX1）は active のまま"},
]
# v0.351（docs/play-convention-tr60-v0.351.md）: ポケモンチェックで、悪エネルギーのダメージもふくめて両方のプレイヤーのポケモンがきぜつするとき、どくまで終えてから、同時のきぜつとして判定する続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J7 の案 A）。この記録は実装と同じ単位で入力へ
TR60_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J7 の案 A: 悪エネルギーと「どく」のダメージをすべて終えてから 1 回だけ判定し、同時のきぜつとして扱う。サイドを取る順番と、バトル場に出す順番は v0.253 と同じ。入れ方は続行規約・1 項目 1 版。規約 PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1・集合 CS-KYUURA-PLAY-TR60@1・TR60 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR60-SET", "source": TR60_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR60@1（CS-KYUURA-PLAY-TR59@1 の 73 規約と TR60 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR60@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR60-CHECK-DOUBLE-KNOCKOUT-AT-END", "source": TR60_AGREEMENT_SOURCE,
     "statement": "PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1: ポケモンチェックの悪エネルギーの効果と「どく」のダメージで、両方のプレイヤーのポケモンがきぜつするとき、「どく」のダメージまで終えてから 1 回だけ判定し、同時の「きぜつ」として扱う。サイドを先に取るプレイヤーは番を終えたプレイヤーが選び、バトル場には次の番のプレイヤーから出す。",
     "reading": "停止コード UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT で止める箇所のうち、procedures._pokemon_check_plan の、1 の「指示されたこと」が悪エネルギーの効果だけの分岐。continuation_for_path で引く。ほかの場面・厳密側の停止は active のまま"},
]
# v0.352（docs/play-convention-tr61-v0.352.md）: トレーナー・特殊能力の処理のあとや、ポケモンチェックで、変身の姿が変わって HP がのっているダメージ以下になったポケモンを、すぐあと（ポケモンチェックでは変身のもとと同時）に「きぜつ」させる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J1 の案 A）。この記録は実装と同じ単位で入力へ
TR61_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J1 の案 A: トレーナー・特殊能力で姿が変わったときは、その処理のすぐあとに判定する。ポケモンチェックで変身のもとがきぜつしたときは、そのきぜつと同時に判定する。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1・集合 CS-KYUURA-PLAY-TR61@1・TR61 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR61-SET", "source": TR61_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR61@1（CS-KYUURA-PLAY-TR60@1 の 74 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT@1 を PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 に入れかえた 74 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR61@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR61-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", "source": TR61_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1: 変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンの「きぜつ」は、トレーナーカード・宣言する特殊能力の処理のためなら、その処理のすぐあとに判定する。ポケモンチェックで変身のもとが「きぜつ」したためなら、その「きぜつ」と同時に「きぜつ」する。ワザの処理の終わり・ワザによる変身のもとの「きぜつ」・「きぜつ」のあとの交代は、PC-TRANSFORM-CHANGE-KNOCKOUT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.323 の経路と、effects.release_frozen_forms の effect_end（トレーナー・特殊能力の処理の終わり）・flow._pokemon_check のきぜつの処理。continuation_for_path で引く。ほかの箇所・厳密側の停止（TK1）は active のまま"},
]
# v0.353（docs/play-convention-tr62-v0.353.md）: 「おいうち」を受けたポケモンが「にげる」とき、入れ替えのあと、ベンチで受けるダメージにする続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J13 の案 A）。この記録は実装と同じ単位で入力へ
TR62_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J13 の案 A: 入れ替えのあと、ベンチで受ける（10 ダメージ）。入れ方は続行規約・1 項目 1 版。規約 PC-PURSUIT-AFTER-SWITCH@1・集合 CS-KYUURA-PLAY-TR62@1・TR62 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR62-SET", "source": TR62_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR62@1（CS-KYUURA-PLAY-TR61@1 の 74 規約と TR62 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR62@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR62-PURSUIT-AFTER-SWITCH", "source": TR62_AGREEMENT_SOURCE,
     "statement": "PC-PURSUIT-AFTER-SWITCH@1: 「次の相手の番、このワザを受けた相手が「にげる」とき、「弱点・抵抗力」に関係なく、10ダメージ」という効果のダメージは、入れ替えのあと、ベンチにもどったポケモンが受けるダメージとして計算する。",
     "reading": "停止コード UNRESOLVED_RETREAT_REACTION_TIMING（RR1）で止める箇所のうち、engine._retreat_reaction_check の、「おいうち」のダメージが場所で違う分岐。continuation_for_path で引く。こんらん状態・厳密側の停止は active のまま"},
]
# v0.354（docs/play-convention-tr63-v0.354.md）: 残りHPが「10」のまま力がもどった［ずらかる］は、はたらかない続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J14 の案 A）。この記録は実装と同じ単位で入力へ
TR63_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J14 の案 A: ねむりなどがさめて力がもどっても、はたらかない。入れ方は続行規約・1 項目 1 版。規約 PC-SCRAM-NOT-ON-POWER-RETURN@1・集合 CS-KYUURA-PLAY-TR63@1・TR63 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR63-SET", "source": TR63_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR63@1（CS-KYUURA-PLAY-TR62@1 の 75 規約と TR63 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR63@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR63-SCRAM-NOT-ON-POWER-RETURN", "source": TR63_AGREEMENT_SOURCE,
     "statement": "PC-SCRAM-NOT-ON-POWER-RETURN@1: ［ずらかる］の「残りHPが「10」になった時、必ずはたらく」は、残りHPが「10」になった時点だけを指す。その時に特殊状態などで力が消えていたら、残りHPが「10」のまま力がもどっても、はたらかない。残りHPが変わってからもう一度「10」になれば、はたらく。",
     "reading": "停止コード UNRESOLVED_SCRAM_POWER_RESTORED（SC2）で止める箇所のすべて。continuation_for で引き、記録を effects.scram_passed が読む。厳密側の停止は active のまま"},
]
# v0.355（docs/play-convention-tr64-v0.355.md）: ［きせきのかぜ］がはたらいているあいだは、ミラクルエネルギーのトラッシュする効果も消え、場に残る続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J15 の案 A）。この記録は実装と同じ単位で入力へ
TR64_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J15 の案 A: トラッシュする効果も消えるので、場に残る。風が止んだあとも、過ぎた番の終わりのトラッシュは、あとから起こらない。入れ方は続行規約・1 項目 1 版。規約 PC-MIRACLE-ENERGY-KEPT-UNDER-WIND@1・集合 CS-KYUURA-PLAY-TR64@1・TR64 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR64-SET", "source": TR64_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR64@1（CS-KYUURA-PLAY-TR63@1 の 76 規約と TR64 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR64@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR64-MIRACLE-ENERGY-KEPT-UNDER-WIND", "source": TR64_AGREEMENT_SOURCE,
     "statement": "PC-MIRACLE-ENERGY-KEPT-UNDER-WIND@1: ［きせきのかぜ］の「持っている効果は、すべて消える」は、ミラクルエネルギーの「つけた番の終わりにトラッシュする」「つけているポケモンが「ひかるポケモン」または「やさしいポケモン」でないとき、トラッシュする」にも当たる。つけた番の終わりに効果が消えていたら場に残り、［きせきのかぜ］が止んだあとの番の終わりにもトラッシュしない。つけているポケモンによるトラッシュは、［きせきのかぜ］が止めば、またはたらく。",
     "reading": "停止コード UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND（MEW1）で止める箇所のすべて。continuation_for で引き、残したカードは effects.miracle_kept が記録から読む。厳密側の停止は active のまま"},
]
# v0.356（docs/play-convention-tr65-v0.356.md）: 「かみなりショック」で、ひらいしんマーカーのある相手の対戦ポケモンは、10 ダメージと 20 ダメージを、別々のダメージとして受ける続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J8 の案 A）。この記録は実装と同じ単位で入力へ
TR65_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J8 の案 A: 10 と 20 を、別々のダメージとして計算する。入れ方は続行規約・1 項目 1 版。規約 PC-MARKED-DEFENDER-DAMAGES-SEPARATE@1・集合 CS-KYUURA-PLAY-TR65@1・TR65 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR65-SET", "source": TR65_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR65@1（CS-KYUURA-PLAY-TR64@1 の 77 規約と TR65 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR65@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR65-MARKED-DEFENDER-DAMAGES-SEPARATE", "source": TR65_AGREEMENT_SOURCE,
     "statement": "PC-MARKED-DEFENDER-DAMAGES-SEPARATE@1: ワザの目安のダメージと、「「ひらいしんマーカー」をのせているすべてのポケモンに、それぞれ20ダメージ」の両方を、相手の対戦ポケモンが受けるとき、2 つを別々のダメージとして計算する。ダメージを増やす・減らす効果も、「ダメージを受けたとき」の効果も、ダメージごとに当てはめる。",
     "reading": "停止コード UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS（HR1）で止める箇所（programs.DamageUnitsCheck）。continuation_for で引く。厳密側の停止は active のまま"},
]
# v0.357（docs/play-convention-tr66-v0.357.md）: ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーの数にも入れる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J3 の案 A）。この記録は実装と同じ単位で入力へ
TR66_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J3 の案 A: 「水」エネルギー 1 個として数える（範囲は、ワザを使うポケモンについているエネルギーを数えるワザ）。入れ方は続行規約・1 項目 1 版。規約 PC-RAINBOW-AS-TYPED-OWN-ENERGY@1・集合 CS-KYUURA-PLAY-TR66@1・TR66 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR66-SET", "source": TR66_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR66@1（CS-KYUURA-PLAY-TR65@1 の 78 規約のうち、PC-RAINBOW-AS-TYPED-OWN-CARD@1 を PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 に入れかえた 78 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR66@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR66-RAINBOW-AS-TYPED-OWN-ENERGY", "source": TR66_AGREEMENT_SOURCE,
     "statement": "PC-RAINBOW-AS-TYPED-OWN-ENERGY@1: ワザの説明が、ワザを使うポケモンについている「○」エネルギーの数を数えるとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギー 1 個として数える。「○」エネルギーカードを数える・選ぶワザは、PC-RAINBOW-AS-TYPED-OWN-CARD@1 と同じ。",
     "reading": "停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）で止める箇所のうち、v0.333 の経路と、programs.transform_energy_question の cards=False（ワザを使ったポケモン）。continuation_for_path で引く。ほかの箇所・厳密側の停止（RB1）は active のまま"},
]
# v0.358（docs/play-convention-tr67-v0.358.md）: ［とうめい］で受けないと決まったあとの、2 つの特殊状態や、ダメージの決まった「どく」を決めるコインも、説明どおり投げる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J2 の案 A）。この記録は実装と同じ単位で入力へ
TR67_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J2 の案 A: 説明どおりの枚数を投げる。結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1・集合 CS-KYUURA-PLAY-TR67@1・TR67 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR67-SET", "source": TR67_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR67@1（CS-KYUURA-PLAY-TR66@1 の 78 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 を PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 に入れかえた 78 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR67@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR67-EVADED-EFFECT-COIN-FLIPPED-STATUSES", "source": TR67_AGREEMENT_SOURCE,
     "statement": "PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1: 相手の対戦ポケモンが「とうめい」でそのワザのダメージと効果を受けないと決まったあとの、特殊状態を決めるコインは、説明どおりの枚数を投げる。2 つ以上の特殊状態を決めるコインも、受けるダメージの決まった「どく」を決めるコインも同じ。結果は使わない（効果は無効のまま）。ほかは PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_EVADED_EFFECT_COIN（T19b）で止める箇所のうち、v0.334 の経路と、programs.void_coin_question の特殊状態だけのコイン・programs.Status の受けるダメージの決まった「どく」のコイン。continuation_for_path で引く。ほかの箇所・厳密側の停止（T19b）は active のまま"},
]
# v0.359（docs/play-convention-tr68-v0.359.md）: ［だつりょくえき］は、ダメージを与えたポケモンの残りHPがなくなっていても、説明どおりコインを投げ、「おもて」ならエネルギーカードをトラッシュする続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J9 の案 A）。この記録は実装と同じ単位で入力へ
TR68_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J9 の案 A: 説明どおりコインを投げる。「おもて」なら、エネルギーカードを 1 枚トラッシュする。入れ方は続行規約・1 項目 1 版。規約 PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE@1・集合 CS-KYUURA-PLAY-TR68@1・TR68 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR68-SET", "source": TR68_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR68@1（CS-KYUURA-PLAY-TR67@1 の 78 規約と TR68 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR68@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR68-ENERGY-DRAIN-KNOCKED-OUT-SOURCE", "source": TR68_AGREEMENT_SOURCE,
     "statement": "PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE@1: ［だつりょくえき］で、ダメージを与えたポケモンが、同じワザの処理ですでに HP 以上のダメージを受けていても、きぜつの処理の前なので、説明どおりコインを投げ、「おもて」なら、そのポケモンについているエネルギーカードを 1 枚選んでトラッシュする。",
     "reading": "停止コード UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT（DR8）で止める箇所（resolution.kernel.drain_energy_from_damage_source）。continuation_for で引く。厳密側の停止は active のまま"},
]
# v0.360（docs/play-convention-tr69-v0.360.md）: 相手のワザを自分のワザとして使い、「はがして手札にもどす」エネルギーカードがついていなければ、ワザは失敗する続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J10 の選び直した案）。この記録は実装と同じ単位で入力へ
TR69_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J10 の選び直した案: 「ゆびをふる」は使えるが、もどすカードがないので、ワザは失敗する。ダメージは与えない（範囲は、条件を書かない写すワザと、「手札にもどす」ワザ）。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1・集合 CS-KYUURA-PLAY-TR69@1・TR69 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR69-SET", "source": TR69_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR69@1（CS-KYUURA-PLAY-TR68@1 の 79 規約と TR69 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR69@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR69-COPIED-RETURN-WITHOUT-CARD-FAILS", "source": TR69_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1: 「相手の対戦ポケモンの「ワザ」の中から1つを選び、それを自分の「ワザ」としてつかう」のように、ほかに必要な条件を書かないワザで、「自分についている「○」エネルギーカードを1枚選び、はがして手札にもどす」ワザを選んだとき、もどすカードがついていなければ、ワザは失敗する。ダメージなど、ワザのほかの部分も行わない。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める箇所のうち、programs.ReturnOwnEnergyToHand の copy_problem（条件を書かない写すワザ）。continuation_for_path で引く。ほかの場面・厳密側の停止は active のまま"},
]
# v0.361（docs/play-convention-tr70-v0.361.md）: 「みずかき」で山札が 3 枚より少ないプレイヤーは、あるだけ見る続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J4 の案 A）。この記録は実装と同じ単位で入力へ
TR70_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J4 の案 A: あるだけ見る。0 枚のプレイヤーは何もしない。入れ方は続行規約・1 項目 1 版。規約 PC-ATTACK-DECK-TOP-SHORT@1・集合 CS-KYUURA-PLAY-TR70@1・TR70 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR70-SET", "source": TR70_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR70@1（CS-KYUURA-PLAY-TR69@1 の 80 規約のうち、PC-ARRANGE-DECK-TOP-SHORT@1 を PC-ATTACK-DECK-TOP-SHORT@1 に入れかえた 80 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR70@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR70-ATTACK-DECK-TOP-SHORT", "source": TR70_AGREEMENT_SOURCE,
     "statement": "PC-ATTACK-DECK-TOP-SHORT@1: 「おたがいのプレイヤーは、それぞれ、自分の山札の上からカードを3枚見る。その後、それぞれ、見た中にある「基本エネルギーカード」を好きなだけ選び出し、…」というワザで、山札が 3 枚より少ないプレイヤーは、あるだけ見て、そのあとの処理を行う。0 枚のプレイヤーは何もしない。「みらいよち」は、PC-ARRANGE-DECK-TOP-SHORT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）で止める箇所のうち、v0.335 の経路と、programs.EachPlayerLooksTakesBasicEnergy。continuation_for_path で引く。ほかのワザ・厳密側の停止（LT1）は active のまま"},
]
# v0.362（docs/play-convention-tr71-v0.362.md）: ［とうめい］のポケモンが、ワザの効果で［とうめい］のポケモンと入れ替わるとき、［とうめい］のコインは、ワザの処理で受ける順に投げる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J5 の案 A）。この記録は実装と同じ単位で入力へ
TR71_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J5 の案 A: ワザの処理で受ける順に投げる（先に入れ替え、次に「どく」）。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1・集合 CS-KYUURA-PLAY-TR71@1・TR71 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR71-SET", "source": TR71_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR71@1（CS-KYUURA-PLAY-TR70@1 の 80 規約のうち、PC-TRANSPARENCY-COIN-BOARD-ORDER@1 を PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1 に入れかえた 80 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR71@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR71-TRANSPARENCY-COIN-RECEIVING-ORDER", "source": TR71_AGREEMENT_SOURCE,
     "statement": "PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1: 1 つのワザで、「とうめい」を持つ対戦ポケモンが入れ替えの効果を受け、「その後」、入れ替わった「とうめい」を持つポケモンが別の効果を受けるとき、「とうめい」のコインは、受ける順（入れ替え、次にその後の効果）に投げる。ほかの場面は、PC-TRANSPARENCY-COIN-BOARD-ORDER@1 と同じ（バトル場 → ベンチの並びの順）。",
     "reading": "停止コード UNRESOLVED_TRANSPARENCY_COIN_ORDER（T27）で止める 1 か所（resolution.kernel._evasion_order_continue）。v0.283 の場面は continuation_for、入れ替わったポケモンは continuation_for_path で引く。ほかの場面・厳密側の停止（T27）は active のまま"},
]
# v0.363（docs/play-convention-tr72-v0.363.md）: まきちらせ!ベトベトガスは、使った時に場にいたポケモンの特殊能力だけを止める。あとから進化した・場に出たポケモンの特殊能力は止まらない続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J11 の案 B（書き落としていた記録を加えて聞き直した））。この記録は実装と同じ単位で入力へ
TR72_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J11 の案 B（書き落としていた記録を加えて聞き直した）: 使った時に場にいたポケモンだけが止まる。入れ方は続行規約・1 項目 1 版。規約 PC-GOOP-GAS-IN-PLAY-AT-USE@1・集合 CS-KYUURA-PLAY-TR72@1・TR72 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR72-SET", "source": TR72_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR72@1（CS-KYUURA-PLAY-TR71@1 の 80 規約と TR72 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR72@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR72-GOOP-GAS-IN-PLAY-AT-USE", "source": TR72_AGREEMENT_SOURCE,
     "statement": "PC-GOOP-GAS-IN-PLAY-AT-USE@1: まきちらせ!ベトベトガスの「次の相手の番が終わるまで、おたがいの場のすべてのポケモンは特殊能力を使うことができず、その力も消える。」は、使った時に場にいたポケモンだけに当たる。そのあとに場に出た・進化したポケモンの特殊能力は、使うことができ、はたらく。",
     "reading": "停止コード UNRESOLVED_GOOP_GAS_NEW_POKEMON（GG1）で止める箇所（effects.goop_gas_entry_check）のうち、場に出す・進化させる経路。continuation_for_path で引き、止まる範囲は continuous.goop_gas_stops が記録から決める。退化・厳密側の停止は active のまま"},
]
# v0.364（docs/play-convention-tr73-v0.364.md）: ピジョンの「オウムがえし」は、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、そのワザを出せる続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J6 の案 A）。この記録は実装と同じ単位で入力へ
TR73_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J6 の案 A: 条件を求めず、ワザを出す（範囲は、「…の時だけ、使える」の条件だけのワザ）。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1・集合 CS-KYUURA-PLAY-TR73@1・TR73 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR73-SET", "source": TR73_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR73@1（CS-KYUURA-PLAY-TR72@1 の 81 規約のうち、PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1 を PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1 に入れかえた 81 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR73@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR73-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED", "source": TR73_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1: 「前の相手の番で受けた「ワザ」と同じ「ワザ」をだす」ワザは、出すワザに必要なエネルギーがこのカードについていなくても、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、出せる（必要なのは、宣言したワザそのものに必要なエネルギーだけ）。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS（MM2）で止める箇所（programs.RepeatReceivedAttack）のうち、エネルギーは continuation_for、使うための条件だけの要素（condition_only）は continuation_for_path で引く。ほかの条件・厳密側の停止は active のまま"},
]
# v0.365（docs/play-convention-tr74-v0.365.md）: ［へんしん］のメタモンは、タケシのキュウコンの姿になっても、写した［ばける］を使えない続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J12 の案 A）。この記録は実装と同じ単位で入力へ
TR74_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J12 の案 A: メタモンはタケシのキュウコンの姿になるが、写した［ばける］は使えない（範囲は、進化カードがのっていないタケシのキュウコン）。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-SHAPESHIFT-NOT-USABLE@1・集合 CS-KYUURA-PLAY-TR74@1・TR74 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR74-SET", "source": TR74_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR74@1（CS-KYUURA-PLAY-TR73@1 の 81 規約と TR74 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR74@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR74-COPIED-SHAPESHIFT-NOT-USABLE", "source": TR74_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-SHAPESHIFT-NOT-USABLE@1: ［へんしん］のメタモンの相手の対戦ポケモンが、進化カードののっていない「ばける」を持つカードのとき、メタモンはその姿になる。［へんしん］の「このカードに進化カードをつけることはできない」により、写した「ばける」は使えない。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）で止める箇所のうち、effects.copied_form_problems の、写した「ばける」。continuation_for_path で引く。ほかの場面・厳密側の停止は active のまま"},
]
# v0.366（docs/play-convention-tr75-v0.366.md）: ［おとしあな］のダメージは、入れ替えのあとにベンチで受けるので、控えのタケシのサイドンの［ベンチガード］を使える続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J16 の案 A）。この記録は実装と同じ単位で入力へ
TR75_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J16 の案 A: 使える（入れ替えのあと、ベンチで受ける）。入れ方は続行規約・1 項目 1 版。規約 PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH@1・集合 CS-KYUURA-PLAY-TR75@1・TR75 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR75-SET", "source": TR75_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR75@1（CS-KYUURA-PLAY-TR74@1 の 82 規約と TR75 の 1 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR75@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR75-SINKHOLE-BENCH-GUARD-AFTER-SWITCH", "source": TR75_AGREEMENT_SOURCE,
     "statement": "PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH@1: わるいダグトリオの［おとしあな］のダメージは、入れ替えのあと、ベンチにもどったポケモンが受ける。自分の控えポケモンが受けるダメージなので、控えのタケシのサイドンの［ベンチガード］を使うかを、にげたプレイヤーが決める。",
     "reading": "停止コード UNRESOLVED_SINKHOLE_TIMING（SH1）で止める箇所のうち、engine._sinkhole_check の、控えに使える［ベンチガード］がある分岐。continuation_for_path で引く。こんらん状態・受ける量が違う場面・厳密側の停止は active のまま"},
]
# v0.367（docs/play-convention-tr76-v0.367.md）: オニスズメの「オウムがえし」で、受けた「いやなおと」の「+20」の効果も、1 度だけ与える続行規約の採用（2026-12-22 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J17 の案 A）。この記録は実装と同じ単位で入力へ
TR76_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-22",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J17 の案 A: 1 度だけ与える。与えた「+20」は、もとの説明と同じ長さだけ続く。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1・集合 CS-KYUURA-PLAY-TR76@1・TR76 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR76-SET", "source": TR76_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR76@1（CS-KYUURA-PLAY-TR75@1 の 83 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1 を PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 に入れかえた 83 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR76@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR76-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN", "source": TR76_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1: オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けた続く効果が、ねむり・こんらん・どく・「にげる」の禁止・ワザを使うときのコインの効果・受けるワザのダメージが増える効果のどれか 1 つだけのとき、それを 1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.331 の場面と、受けるワザのダメージが増える効果だけを受けた場面。continuation_for_path で引き、量・期間は受けたワザの登録の要素（programs.received_element）から求める。ほかの場面・厳密側の停止は active のまま"},
]
# v0.368（docs/play-convention-tr77-v0.368.md）: 返すダメージで 2 つ以上の「ダメージを受けたとき」の効果がはたらくときも、持ち主が順番を選ぶ続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J18 の案 A）。この記録は実装と同じ単位で入力へ
TR77_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J18 の案 A: 返すダメージの場面でも、持ち主が順番を選ぶ。入れ方は続行規約・1 項目 1 版。規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1・集合 CS-KYUURA-PLAY-TR77@1・TR77 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR77-SET", "source": TR77_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR77@1（CS-KYUURA-PLAY-TR76@1 の 83 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER@1 を PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 に入れかえた 83 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR77@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR77-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED", "source": TR77_AGREEMENT_SOURCE,
     "statement": "PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1: 1 つのワザのダメージ、または返すダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、処理する順番を選ぶ。",
     "reading": "停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）で止める箇所のうち、v0.285 の場面と、返すダメージの枠の窓（kernel.fire_returned）。kernel.returned_order_lookup が経路 returned_damage で引き、枠の残りは決定の続きの情報の returned で運ぶ。持ち主の違う効果・1 匹に 2 つ以上の効果・前の窓で処理したあとの窓・厳密側の停止は active のまま"},
]
# v0.372（docs/play-convention-tr78-v0.372.md）: ［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュなどを決めるコインも、説明どおり投げる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（T19b） の案 A）。この記録は実装と同じ単位で入力へ
TR78_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（T19b） の案 A: コインは説明どおり投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1・集合 CS-KYUURA-PLAY-TR78@1・TR78 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR78-SET", "source": TR78_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR78@1（CS-KYUURA-PLAY-TR77@1 の 83 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 をこの規約に入れかえた 83 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR78@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR78-EVADED-EFFECT-COIN-FLIPPED-CARDS", "source": TR78_AGREEMENT_SOURCE,
     "statement": "PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1: ワザのダメージの要素の「とうめい」で相手の対戦ポケモンがそのワザを受けないと決まったあと、その相手のエネルギーカードのトラッシュ・ついているカードを手札にもどす効果・自分のカウンターをとりのぞいたあとの特殊状態だけを決めるコインも、説明どおり投げ、結果は使わない。ほかの場面は、PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1 と同じ。",
     "reading": "停止コード UNRESOLVED_EVADED_EFFECT_COIN（T19b）で止める箇所のうち、v0.358 の経路と、DiscardOpponentEnergy・ReturnAttachedCardsToHand・Status のこの要素のコイン（programs.evaded_effect_coin_stop の新しい経路 3 つ）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.373（docs/play-convention-tr79-v0.373.md）: ダメージを受けないポケモンへの、［XXXXX］のコインと、「ほのおのかぜ」のコインも、説明どおり投げる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（v0.4b） の案 A）。この記録は実装と同じ単位で入力へ
TR79_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1（v0.4b） の案 A: コインは説明どおり投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1・集合 CS-KYUURA-PLAY-TR79@1・TR79 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR79-SET", "source": TR79_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR79@1（CS-KYUURA-PLAY-TR78@1 の 83 規約のうち、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 をこの規約に入れかえた 83 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR79@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR79-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS", "source": TR79_AGREEMENT_SOURCE,
     "statement": "PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1: ダメージを受けないポケモンへのダメージだけを決めるコインは、ワザといっしょに使う特殊能力の「うら」が出るまでのコインと、ダメージのあとに選んだ控えへのコインも、説明どおり投げ、結果は使わない。ほかの場面は、PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）で止める箇所のうち、v0.328 の場面と、programs.declared_power_amounts・ChosenBenchCoinDamage のコイン（programs.prevented_coin_path_stop）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.374（docs/play-convention-tr80-v0.374.md）: ［KEEP］でなくなる、エネルギーカードのトラッシュだけを決めるコインも、説明どおり投げる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K2 の案 A）。この記録は実装と同じ単位で入力へ
TR80_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K2 の案 A: コインは説明どおり投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR80@1・TR80 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR80-SET", "source": TR80_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR80@1（CS-KYUURA-PLAY-TR79@1 の 83 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR80@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR80-KEEP-VOIDED-DISCARD-COIN-FLIPPED", "source": TR80_AGREEMENT_SOURCE,
     "statement": "PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED@1: ワザのコインが、相手のポケモンのエネルギーカードをトラッシュする効果だけを決め、その効果が［KEEP］でどれもなくなるときも、コインを説明どおり投げ、結果は使わない。",
     "reading": "停止コード UNRESOLVED_KEEP_VOIDED_DISCARD_COIN（KP2）で止める箇所のうち、programs.DiscardOpponentEnergy.run のこの要素のコイン。選ぶと止める答え（choice_problem）・［だつりょくえき］・厳密側の停止は active のまま"},
]
# v0.375（docs/play-convention-tr81-v0.375.md）: ［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるコインも、説明どおり投げる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K3 の案 A）。この記録は実装と同じ単位で入力へ
TR81_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K3 の案 A: コインは説明どおり投げ、結果は使わない。入れ方は続行規約・1 項目 1 版。規約 PC-DISCARD-PROTECTED-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR81@1・TR81 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR81-SET", "source": TR81_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR81@1（CS-KYUURA-PLAY-TR80@1 の 84 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR81@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR81-DISCARD-PROTECTED-COIN-FLIPPED", "source": TR81_AGREEMENT_SOURCE,
     "statement": "PC-DISCARD-PROTECTED-COIN-FLIPPED@1: ワザのコインが、トラッシュにあるカードを動かす効果だけを決め、そのカードが［アレルギーほうし］で効果を受けないときも、コインを説明どおり投げ、結果は使わない。",
     "reading": "停止コード UNRESOLVED_DISCARD_PROTECTED_COIN（AP1）で止める 2 か所（programs.Coin.run・OpponentDiscardToDeckTop.run）。programs.protected_discard_coin が引く。はなれられないポケモンの移動もいっしょに決めるコイン・AP2・厳密側の停止は active のまま"},
]
# v0.376（docs/play-convention-tr82-v0.376.md）: 「ゆびをふる」で、ベンチに空きがないときの「いっしょにあそぼ」を写すと、写せて、ワザは失敗する続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K10 の案 A）。この記録は実装と同じ単位で入力へ
TR82_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K10 の案 A: 写せる。ベンチに空きがないので、ワザは失敗する。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1・集合 CS-KYUURA-PLAY-TR82@1・TR82 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR82-SET", "source": TR82_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR82@1（CS-KYUURA-PLAY-TR81@1 の 85 規約のうち、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 をこの規約に入れかえた 85 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR82@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR82-COPIED-ATTACK-FAILS-BY-ITS-TEXT", "source": TR82_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1: 「ほかに必要な条件がたりないときには使えない」と書く写すワザで、「自分のベンチに空きがないとき、このワザは失敗する」と書くワザを、ベンチに空きがないときも写せる。写したワザは、説明どおり失敗する。ほかの場面は、PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める箇所のうち、v0.360 の経路と、programs.BenchFromDeck.copy_problem の、失敗と書くワザでベンチに空きがないとき。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.377（docs/play-convention-tr83-v0.377.md）: 「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなればきぜつする続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K6 の案 A）。この記録は実装と同じ単位で入力へ
TR83_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K6 の案 A: きぜつして、トラッシュに置く。入れ方は続行規約・1 項目 1 版。規約 PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT@1・集合 CS-KYUURA-PLAY-TR83@1・TR83 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR83-SET", "source": TR83_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR83@1（CS-KYUURA-PLAY-TR82@1 の 85 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR83@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR83-LEAVE-LOCKED-POKEMON-KNOCKED-OUT", "source": TR83_AGREEMENT_SOURCE,
     "statement": "PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT@1: きぜつの例外を書いていない「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなれば、「きぜつ」してトラッシュに置く。",
     "reading": "停止コード UNRESOLVED_LEAVE_LOCK_KNOCKOUT（AL1）で止める箇所（flow.leave_lock_knockout_question・flow._leave_lock_knockout_error・procedures のポケモンチェック）。どれも persistent.leave_lock の knock_out を読み、記録は procedures.knock_out が書く。AL3・厳密側の停止は active のまま"},
]
# v0.378（docs/play-convention-tr84-v0.378.md）: ワザを使うときのコインを、［XXXXX］のコインより先に投げ、ワザが失敗したら［XXXXX］のコインは投げない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K8 の案 A）。この記録は実装と同じ単位で入力へ
TR84_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K8 の案 A: ワザを使うときのコイン（こんらん・「えんまく」・ベイビィポケモンのルール・クチバシティジム）が先。入れ方は続行規約・1 項目 1 版。規約 PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS@1・集合 CS-KYUURA-PLAY-TR84@1・TR84 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR84-SET", "source": TR84_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR84@1（CS-KYUURA-PLAY-TR83@1 の 86 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR84@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR84-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS", "source": TR84_AGREEMENT_SOURCE,
     "statement": "PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS@1: ワザを使うときのコイン（こんらん・ワザを失敗させる効果・ベイビィポケモンのルール・クチバシティジム）を先に投げる。ワザが失敗したら、［XXXXX］のコインは投げない。",
     "reading": "停止コード UNRESOLVED_GROUP_POWER_COIN_ORDER（XP1）で止める箇所（flow._attack_body）。続行規約があれば、記録を書いて、今までの順（_after_declaration のコイン → ダメージの要素の中の特殊能力のコイン）で処理する。厳密側の停止は active のまま"},
]
# v0.379（docs/play-convention-tr85-v0.379.md）: 先攻の最初の番の「スケッチ」は、使うことはできるが失敗する続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K9 の案 A）。この記録は実装と同じ単位で入力へ
TR85_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K9 の案 A: 失敗する（番は終わる）。入れ方は続行規約・1 項目 1 版。規約 PC-SKETCH-FAILS-ON-FIRST-TURN@1・集合 CS-KYUURA-PLAY-TR85@1・TR85 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR85-SET", "source": TR85_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR85@1（CS-KYUURA-PLAY-TR84@1 の 87 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR85@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR85-SKETCH-FAILS-ON-FIRST-TURN", "source": TR85_AGREEMENT_SOURCE,
     "statement": "PC-SKETCH-FAILS-ON-FIRST-TURN@1: 先攻の最初の番に「スケッチ」を使うと、前の相手の番がないので、ワザは失敗する。",
     "reading": "停止コード UNRESOLVED_SKETCH_PRESENCE（SK1）で止める箇所（programs.UseLastOpponentAttack）。続行規約は、前の相手の番がないとき（経路 first_turn）だけに当てる。ほかの SK1・厳密側の停止は active のまま"},
]
# v0.380（docs/play-convention-tr86-v0.380.md）: 「やみのはどう」を受けない相手のポケモンの特殊能力は、止まらない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K7 の案 A）。この記録は実装と同じ単位で入力へ
TR86_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K7 の案 A: 受けないポケモンの特殊能力は止まらず、ほかのポケモンの特殊能力は止まる。入れ方は続行規約・1 項目 1 版。規約 PC-FIELD-SUPPRESSION-SPARES-PROTECTED@1・集合 CS-KYUURA-PLAY-TR86@1・TR86 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR86-SET", "source": TR86_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR86@1（CS-KYUURA-PLAY-TR85@1 の 88 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR86@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR86-FIELD-SUPPRESSION-SPARES-PROTECTED", "source": TR86_AGREEMENT_SOURCE,
     "statement": "PC-FIELD-SUPPRESSION-SPARES-PROTECTED@1: 「やみのはどう」を使ったとき、相手のワザの効果を受けないポケモンの特殊能力は止まらない。ほかのポケモンの特殊能力は止まる。",
     "reading": "停止コード UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON（DW2）で止める箇所（programs.FieldPowerSuppression._protected_question）。続行規約があれば記録を書き、continuous.field_suppression_spares がその記録を読んで、記録のポケモンの特殊能力を止めない。受けるかをコインで決める「とうめい」の控え・厳密側の停止は active のまま"},
]
# v0.381（docs/play-convention-tr87-v0.381.md）: 写したワザの「次の自分の番の、別のワザのダメージを変える」効果は、写したポケモンが持つ続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K15 の案 A）。この記録は実装と同じ単位で入力へ
TR87_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K15 の案 A: 使える。次の自分の番に、また同じカードのワザを写して使ったら、ダメージが変わる。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-NEXT-TURN-EFFECTS-HELD@1・集合 CS-KYUURA-PLAY-TR87@1・TR87 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR87-SET", "source": TR87_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR87@1（CS-KYUURA-PLAY-TR86@1 の 89 規約のうち、PC-COPIED-SELF-ATTACK-LOCK-HELD@1 をこの規約に入れかえた 89 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR87@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR87-COPIED-NEXT-TURN-EFFECTS-HELD", "source": TR87_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-NEXT-TURN-EFFECTS-HELD@1: ほかのワザを自分のワザとして使うワザで、「次の自分の番、このカードが使う（別のワザ）のダメージは…」と書くワザを使ったら、その効果は使ったポケモンが持つ。次の自分の番に、そのポケモンが同じカードのその別のワザを写して使ったら、ダメージが変わる。ほかの場面は、PC-COPIED-SELF-ATTACK-LOCK-HELD@1 と同じ。",
     "reading": "エンジンの未対応の停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK で止める箇所のうち、v0.282 の経路と、SelfNextTurnAttackDamage の写すときの確かめ（経路 copied_next_turn_damage）。ほかの未対応・厳密側の停止は active のまま"},
]
# v0.382（docs/play-convention-tr88-v0.382.md）: はんげきのツメのダメージカウンターによるきぜつを、ワザによるきぜつと同時のきぜつとして処理する続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K4 の案 A）。この記録は実装と同じ単位で入力へ
TR88_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K4 の案 A: 同時のきぜつとして処理し、勝ち負けの表で決める。入れ方は続行規約・1 項目 1 版。規約 PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR88@1・TR88 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR88-SET", "source": TR88_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR88@1（CS-KYUURA-PLAY-TR87@1 の 89 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR88@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR88-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT", "source": TR88_AGREEMENT_SOURCE,
     "statement": "PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1: ワザのダメージできぜつするポケモンのはんげきのツメで、ワザを使ったポケモンもきぜつするとき、2 つを同時のきぜつとして処理し、勝ち負けを p.311 の表で決める。",
     "reading": "停止コード UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT（C18）で止める箇所のうち、kernel.counters_to_damage_source_on_heads（はんげきのツメ）。同じきぜつの判定のほかの効果と重なる場面・kernel.check_simultaneous の停止・厳密側は active のまま"},
]
# v0.383（docs/play-convention-tr89-v0.383.md）: ［こんじょう］を、残りHPがなくなった時点で使い、「おもて」なら同じワザの残りの効果を受ける続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K5 の案 A）。この記録は実装と同じ単位で入力へ
TR89_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K5 の案 A: 残りHPがなくなった時点で使うかを決める。「おもて」なら残りHP「10」になり、そのあとの効果も受ける。入れ方は続行規約・1 項目 1 版。規約 PC-GUTS-AT-HP-ZERO@1・集合 CS-KYUURA-PLAY-TR89@1・TR89 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR89-SET", "source": TR89_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR89@1（CS-KYUURA-PLAY-TR88@1 の 90 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR89@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR89-GUTS-AT-HP-ZERO", "source": TR89_AGREEMENT_SOURCE,
     "statement": "PC-GUTS-AT-HP-ZERO@1: 相手のワザのダメージで残りHPがなくなったポケモンが、同じワザの効果の対象になるとき、［こんじょう］を使うかをその直前に決める。「おもて」なら残りHPが「10」になり、そのあとの効果も受ける。",
     "reading": "停止コード UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT（G37）で止める箇所のうち、programs.AttackRun.ko_prevention_conflict（経路 attack_element_target）。要素を始める前にもどって決定を出し、答えのあとに同じ要素を始めから処理する。kernel.trainer_poison_after_damage・ほかの効果と重なる場面・厳密側の停止は active のまま"},
]
# v0.384（docs/play-convention-tr90-v0.384.md）: 「オウムがえし」は、ほかのワザを使うワザを受けたとき、実際に処理したワザを出す続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K12 の案 A）。この記録は実装と同じ単位で入力へ
TR90_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K12 の案 A: 実際に処理したワザ（「みずでっぽう」）を出す。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-USES-PROCESSED-ATTACK@1・集合 CS-KYUURA-PLAY-TR90@1・TR90 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR90-SET", "source": TR90_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR90@1（CS-KYUURA-PLAY-TR89@1 の 91 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR90@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR90-MIRROR-MOVE-USES-PROCESSED-ATTACK", "source": TR90_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-USES-PROCESSED-ATTACK@1: ほかのワザを自分のワザとして使うワザを受けたポケモンが、次の自分の番に「オウムがえし」を使うと、宣言したワザではなく、実際に処理したワザを出す。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK（MM1）で止める箇所のうち、programs.RepeatReceivedAttack の、宣言したワザと処理したワザが違うとき（経路 copied_attack）。ダメージだけを受けなかった箇所・厳密側の停止は active のまま"},
]
# v0.385（docs/play-convention-tr91-v0.385.md）: 「スケッチ」で写した「オウムがえし」を、ドーブルのワザとして説明どおり使う続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K11 の案 A）。この記録は実装と同じ単位で入力へ
TR91_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K11 の案 A: 「オウムがえし」を、ドーブルのワザとして説明どおり使う。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1・集合 CS-KYUURA-PLAY-TR91@1・TR91 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR91-SET", "source": TR91_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR91@1（CS-KYUURA-PLAY-TR90@1 の 92 規約のうち、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 をこの規約に入れかえた 92 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR91@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR91-COPIED-ATTACK-FOLLOWS-ITS-TEXT", "source": TR91_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1: 「スケッチ」で「オウムがえし」を使うと、使ったポケモンが前の相手の番に受けたワザと同じワザを出す。受けたワザがなければ、何も起こらない。ほかの場面は、PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める箇所のうち、v0.376 の経路と、programs.UseLastOpponentAttack の、写すワザが RepeatReceivedAttack だけのとき（経路 sketch_mirror_move）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.386（docs/play-convention-tr92-v0.386.md）: おもてのカードがある山札の上に置くカードは、うらにする続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K14 の案 A）。この記録は実装と同じ単位で入力へ
TR92_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K14 の案 A: のせるカードはうらにして置き、下のおもてのカードはおもてのままにする。入れ方は続行規約・1 項目 1 版。規約 PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK@1・集合 CS-KYUURA-PLAY-TR92@1・TR92 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR92-SET", "source": TR92_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR92@1（CS-KYUURA-PLAY-TR91@1 の 92 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR92@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR92-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK", "source": TR92_AGREEMENT_SOURCE,
     "statement": "PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK@1: 「フラッシュ」でおもてにしたカードがある山札の上に別のカードを置くとき、置くカードはうらにする。下のおもてのカードはおもてのままで、上のカードがなくなれば、また見える。",
     "reading": "停止コード UNRESOLVED_FACE_UP_DECK_PLACE_TOP（FU4）で止める箇所（faceup.require_place_top・note_place_top・effects.trainer_reaction_use_stop・faceup.command_problem）。山札の並びの不変条件（faceup.prefix_problems）は、うらで置いたカードの下からおもてのカードが続く形を認める。厳密側の停止は active のまま"},
]
# v0.387（docs/play-convention-tr93-v0.387.md）: ［すごいへんしん］のメタモンは、［へんしん］のメタモンの姿になっても、写した［へんしん］を使えない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K13 の案 A）。この記録は実装と同じ単位で入力へ
TR93_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K13 の案 A: 選んだメタモンと同じカードとしてあつかう。ただし、写した［へんしん］は使えない。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-TRANSFORM-NOT-USABLE@1・集合 CS-KYUURA-PLAY-TR93@1・TR93 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR93-SET", "source": TR93_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR93@1（CS-KYUURA-PLAY-TR92@1 の 93 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR93@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR93-COPIED-TRANSFORM-NOT-USABLE", "source": TR93_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-TRANSFORM-NOT-USABLE@1: ［すごいへんしん］で［へんしん］を持つメタモンを選ぶと、そのメタモンと同じカードとしてあつかう。写した［へんしん］は使えず、続けて相手の対戦ポケモンの姿にはならない。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）で止める箇所のうち、effects.copied_form_problems の、写す特殊能力が TransformIntoDefender のとき（経路 copied_transform）。SuperTransformPower・Shapeshift・使用回数の箇所・厳密側の停止は active のまま"},
]
# v0.390（docs/play-convention-tr94-v0.390.md）: ［とうめい］で受けないと決まったあとの、相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L1 の案 A）。この記録は実装と同じ単位で入力へ
TR94_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L1 の案 A: コインは説明どおり投げ、結果は使わない。相手の対戦ポケモンへの効果を決めるほかのコインも同じ。入れ方は続行規約・1 項目 1 版。規約 PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1・集合 CS-KYUURA-PLAY-TR94@1・TR94 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR94-SET", "source": TR94_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR94@1（CS-KYUURA-PLAY-TR93@1 の 94 規約のうち、PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 をこの規約に入れかえた 94 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR94@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR94-EVADED-EFFECT-COIN-FLIPPED-OPPONENT", "source": TR94_AGREEMENT_SOURCE,
     "statement": "PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1: ワザのダメージの要素の「とうめい」で相手の対戦ポケモンがそのワザを受けないと決まったあと、その相手への効果だけを決めるコインは、効果の種類やワザのほかの処理（自分へのダメージなど）によらず、説明どおり投げ、結果は使わない。今までの場面は、PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_EVADED_EFFECT_COIN（T19b）で止める箇所のうち、相手の対戦ポケモンへの効果だけを決めるコイン（programs.evaded_opponent_coin・void_coin_question）。控えポケモンへの効果の箇所・厳密側の停止は active のまま"},
]
# v0.391（docs/play-convention-tr95-v0.391.md）: ピクシーの「ゆびをふる」は、相手のどのワザも必要な条件がたりなければ使えない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L4 の案 A）。この記録は実装と同じ単位で入力へ
TR95_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L4 の案 A: 必要な条件がたりないので、「ゆびをふる」を使えない。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1・集合 CS-KYUURA-PLAY-TR95@1・TR95 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR95-SET", "source": TR95_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR95@1（CS-KYUURA-PLAY-TR94@1 の 94 規約のうち、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 をこの規約に入れかえた 94 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR95@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR95-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS", "source": TR95_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1: 説明が「ほかに必要な条件…がたりないときには使えない」と書くワザで、相手のワザの条件（決まった枚数のエネルギーカードをトラッシュするなど）がたりないなら、そのワザを選べない。どのワザもたりないなら使えない。ほかの場面は、PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める場面のうち、説明が CANNOT_USE の写すワザで、相手のワザの条件がたりないとき（programs.copy_usage_problem・DiscardOwnEnergy.copy_problem。経路 requirements_lacking）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.392（docs/play-convention-tr96-v0.392.md）: 「どく」のポケモンが、ダメージの違う「どく」を受けたら、新しく受けた「どく」に置きかわる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L7 の案 A）。この記録は実装と同じ単位で入力へ
TR96_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L7 の案 A: 新しく受けた「どく」に置きかわる。入れ方は続行規約・1 項目 1 版。規約 PC-NEW-POISON-REPLACES@1・集合 CS-KYUURA-PLAY-TR96@1・TR96 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR96-SET", "source": TR96_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR96@1（CS-KYUURA-PLAY-TR95@1 の 94 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR96@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR96-NEW-POISON-REPLACES", "source": TR96_AGREEMENT_SOURCE,
     "statement": "PC-NEW-POISON-REPLACES@1: 「どく」状態のポケモンが、ポケモンチェックで受けるダメージの違う「どく」状態にするワザの効果を受けたら、新しく受けた「どく」に置きかわる。",
     "reading": "停止コード UNRESOLVED_SPECIAL_POISON_OVERWRITE（TP3）で止める箇所（programs.Status の、どく状態の性質が違うとき）。trainer_poison_order（KG1）・厳密側の停止は active のまま"},
]
# v0.393（docs/play-convention-tr97-v0.393.md）: ［へんしん］のメタモンは、「炎」「雷」などのエネルギーカードをトラッシュするワザで、どの色のカードでも選べる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L2 の案 A）。この記録は実装と同じ単位で入力へ
TR97_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L2 の案 A: どの色のカードでも、「炎」「雷」エネルギーカードとして選べる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1・集合 CS-KYUURA-PLAY-TR97@1・TR97 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR97-SET", "source": TR97_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR97@1（CS-KYUURA-PLAY-TR96@1 の 95 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 をこの規約に入れかえた 95 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR97@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR97-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", "source": TR97_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1: ［へんしん］のメタモンについている基本エネルギーカードは、「○」エネルギーカードを色ごとに 1 枚ずつトラッシュするワザと、のぞむなら決まった枚数までトラッシュして追加のダメージを決めるワザでも、どの色としても選べる。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）で止める箇所のうち、programs.DiscardEachType.options・OptionalDiscardForBonus.candidates（経路 discard_each_type・optional_discard_bonus）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.394（docs/play-convention-tr98-v0.394.md）: 1 つのワザで 2 匹の［ずらかる］が同時にはたらくなら、2 匹とも山札にもどしてから、まとめて 1 回切る続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L3 の案 A）。この記録は実装と同じ単位で入力へ
TR98_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L3 の案 A: ワザのダメージをすべて与えたあと、2 匹とも山札にもどし、まとめて 1 回切る。入れ方は続行規約・1 項目 1 版。規約 PC-SCRAM-TOGETHER@1・集合 CS-KYUURA-PLAY-TR98@1・TR98 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR98-SET", "source": TR98_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR98@1（CS-KYUURA-PLAY-TR97@1 の 95 規約のうち、PC-SCRAM-AT-REMAINING-HP@1 をこの規約に入れかえた 95 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR98@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR98-SCRAM-TOGETHER", "source": TR98_AGREEMENT_SOURCE,
     "statement": "PC-SCRAM-TOGETHER@1: 1 つのワザのダメージで、［ずらかる］を持つ 2 匹以上のポケモンの残りHPが同時に「10」になったら、ダメージをすべて与えたあとに、すべて山札にもどし、持ち主ごとに山札を 1 回切る。1 匹のときは、PC-SCRAM-AT-REMAINING-HP@1 と同じ。",
     "reading": "停止コード UNRESOLVED_SCRAM_TIMING#command（SC1）で止める場面のうち、kernel.settle_scram の、2 匹以上が同時にもどるとき（経路 together）。「10」を通りすぎる場面・ワザの外の場面・厳密側の停止は active のまま"},
]
# v0.395（docs/play-convention-tr99-v0.395.md）: ［すごいへんしん］のメタモンは、もう 1 匹の［すごいへんしん］のメタモンも選べる。力は 1 つだけ持つ続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L5 の案 A）。この記録は実装と同じ単位で入力へ
TR99_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L5 の案 A: 選べる。［すごいへんしん］は 1 つだけ持ち、次に使えるのは次の自分の番。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1・集合 CS-KYUURA-PLAY-TR99@1・TR99 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR99-SET", "source": TR99_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR99@1（CS-KYUURA-PLAY-TR98@1 の 95 規約のうち、PC-COPIED-TRANSFORM-NOT-USABLE@1 をこの規約に入れかえた 95 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR99@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR99-COPIED-TRANSFORM-POWERS-NOT-USABLE", "source": TR99_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1: ［すごいへんしん］で、変身していないもう 1 匹の［すごいへんしん］のメタモンを選ぶと、そのメタモンと同じカードとしてあつかう。［すごいへんしん］は自分の 1 つだけを持ち、次の自分の番から使える。［へんしん］のメタモンを選ぶ場面は、PC-COPIED-TRANSFORM-NOT-USABLE@1 と同じ。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）で止める箇所のうち、effects.copied_form_problems の、写す特殊能力が SuperTransformPower のとき（経路 copied_super_transform）。使用回数の箇所・厳密側の停止は active のまま"},
]
# v0.396（docs/play-convention-tr100-v0.396.md）: ［すごいへんしん］で選んだポケモンがあとで進化したら、メタモンも進化したあとの姿になる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L6 の案 A）。この記録は実装と同じ単位で入力へ
TR100_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L6 の案 A: メタモンも、進化したあとの姿と同じカードになる。入れ方は続行規約・1 項目 1 版。規約 PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION@1・集合 CS-KYUURA-PLAY-TR100@1・TR100 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR100-SET", "source": TR100_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR100@1（CS-KYUURA-PLAY-TR99@1 の 95 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR100@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR100-SUPER-TRANSFORM-FOLLOWS-EVOLUTION", "source": TR100_AGREEMENT_SOURCE,
     "statement": "PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION@1: ［すごいへんしん］で選んだポケモン（変身のもと）が場で進化したら、メタモンも、進化したあとのいちばん上のカードと同じカードとしてあつかう。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE（SV2）で止める箇所（effects.copied_form_problems）のうち、変身のもとが進化したとき（経路 source_evolved）。退化・ばける・変身・［エネエネ］・厳密側の停止は active のまま"},
]
# v0.402（docs/play-convention-tr101-v0.402.md）: 「にげる」で変身の姿が変わって HP がのっているダメージ以下になったポケモンを、「にげる」のすぐあとに「きぜつ」させる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M1 の案 A）。この記録は実装と同じ単位で入力へ
TR101_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M1 の案 A: 「にげる」のすぐあとに、きぜつさせる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1・集合 CS-KYUURA-PLAY-TR101@1・TR101 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR101-SET", "source": TR101_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR101@1（CS-KYUURA-PLAY-TR100@1 の 96 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 をこの規約に入れかえた 96 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR101@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR101-TRANSFORM-CHANGE-KNOCKOUT-RETREAT", "source": TR101_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1: 変身の姿がもどって（変わって）HP がのっているダメージ以下になったポケモンの「きぜつ」は、「にげる」の入れ替えのためなら、「にげる」のすぐあとに判定する。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.352 の経路と、engine._retreat_transform_knockouts の「にげる」の入れ替え（経路 retreat）。ほかの反応のダメージがかかわる場面・厳密側の停止は active のまま"},
]
# v0.403（docs/play-convention-tr102-v0.403.md）: ［へんしん］のメタモンは、相手の対戦ポケモンが［すごいへんしん］のメタモンでも同じ姿になる。写した［すごいへんしん］は使えない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M7 の案 A）。この記録は実装と同じ単位で入力へ
TR102_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M7 の案 A: ［へんしん］のメタモンは、［すごいへんしん］のメタモンの姿になる。写した［すごいへんしん］は使えない。相手がほかのポケモンに変身したら、その姿になる。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1・集合 CS-KYUURA-PLAY-TR102@1・TR102 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR102-SET", "source": TR102_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR102@1（CS-KYUURA-PLAY-TR101@1 の 96 規約のうち、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 をこの規約に入れかえた 96 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR102@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR102-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM", "source": TR102_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1: ［へんしん］のメタモンの相手の対戦ポケモンが［すごいへんしん］のメタモンのとき、その今の姿（変身していなければ［すごいへんしん］のメタモン、変身していれば変身した姿）と同じカードとしてあつかう。写した［すごいへんしん］は使えない。「ばける」を持つカードの場面は、PC-COPIED-SHAPESHIFT-NOT-USABLE@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）で止める箇所のうち、effects.copied_form_problems の、写す特殊能力が SuperTransformPower のとき（経路 copied_super_transform_power）。特殊能力を消す力・循環・使用回数・厳密側の停止は active のまま"},
]
# v0.404（docs/play-convention-tr103-v0.404.md）: ［へんしん］のメタモンは、「たねポケモン」としてあつかう進化カードの姿になり、種類も「たねポケモン」としてあつかう続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M6 の案 A）。この記録は実装と同じ単位で入力へ
TR103_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M6 の案 A: メタモンは、その進化カードの姿（HP・ワザ・特殊能力）になる。種類は「たねポケモン」としてあつかう。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-COPIES-BASIC-ENTRY@1・集合 CS-KYUURA-PLAY-TR103@1・TR103 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR103-SET", "source": TR103_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR103@1（CS-KYUURA-PLAY-TR102@1 の 96 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR103@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR103-TRANSFORM-COPIES-BASIC-ENTRY", "source": TR103_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-COPIES-BASIC-ENTRY@1: ［へんしん］のメタモンの相手の対戦ポケモンが、進化元を重ねずに出して「たねポケモン」としてあつかう進化カードのとき、メタモンはそのカードと同じカードとしてあつかう。種類は、変身のもとと同じ「たねポケモン」としてあつかう。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVIVED_BASIC（TF3）で止める箇所（effects.copied_form_problems。経路 revived_basic）。FE1・厳密側の停止は active のまま"},
]
# v0.405（docs/play-convention-tr104-v0.405.md）: ワザの効果を受けない相手に「ペイント」を使うとき、コインは説明どおり投げ、結果は使わない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M3 の案 A）。この記録は実装と同じ単位で入力へ
TR104_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M3 の案 A: コインは投げ、結果は使わない。「おもて」でも色は選ばず、色マーカーものせない。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR104@1・TR104 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR104-SET", "source": TR104_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR104@1（CS-KYUURA-PLAY-TR103@1 の 97 規約のうち、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 をこの規約に入れかえた 97 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR104@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR104-PREVENTED-EFFECT-MARKER-COIN-FLIPPED", "source": TR104_AGREEMENT_SOURCE,
     "statement": "PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1: ワザの効果を受けない相手の対戦ポケモンにのせるマーカーだけを決めるコインは、説明どおり投げる。結果は使わない（「おもて」でも、色を選ばず、マーカーをのせない）。効果だけを決めるその要素のコインは、PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、v0.268 の箇所と、programs.void_coin_question の、マーカーだけを決めるとき（経路 whole_attack_marker_coin）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.406（docs/play-convention-tr105-v0.406.md）: ［へんしん］のメタモンは、「○」エネルギーの数ぶんコインを投げるワザでも、どの色のエネルギーも数える続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M4 の案 A）。この記録は実装と同じ単位で入力へ
TR105_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M4 の案 A: どの色のエネルギーも「水」として数え、その数だけコインを投げる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1・集合 CS-KYUURA-PLAY-TR105@1・TR105 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR105-SET", "source": TR105_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR105@1（CS-KYUURA-PLAY-TR104@1 の 97 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 をこの規約に入れかえた 97 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR105@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR105-TRANSFORM-ENERGY-ANY-COLOR-COINS", "source": TR105_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1: ［へんしん］のメタモンについている基本エネルギーカードは、自分についている「○」エネルギーの数ぶんコインを投げるワザでも、どの色としても数える。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）で止める箇所のうち、v0.393 の箇所と、programs.Coin の per_own_typed・programs.PlusHeadsPerAttachedType・programs.HeadsPerOwnTypedEnergy（経路 own_energy_coins）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.407（docs/play-convention-tr106-v0.407.md）: スタジアムが入れかわって最大HP がのっているダメージ以下に下がったポケモンを、スタジアムを出したすぐあとに「きぜつ」させる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M2 の案 A）。この記録は実装と同じ単位で入力へ
TR106_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M2 の案 A: スタジアムを出したすぐあとに、きぜつさせる。両方のプレイヤーのポケモンが下がったら、同時のきぜつとする。入れ方は続行規約・1 項目 1 版。規約 PC-STADIUM-REPLACED-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR106@1・TR106 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR106-SET", "source": TR106_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR106@1（CS-KYUURA-PLAY-TR105@1 の 97 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR106@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR106-STADIUM-REPLACED-KNOCKOUT", "source": TR106_AGREEMENT_SOURCE,
     "statement": "PC-STADIUM-REPLACED-KNOCKOUT@1: 手札から出した「スタジアムカード」と入れかわって古いスタジアムの効果がなくなり、最大HP がのっているダメージ以下に下がったポケモンは、スタジアムを出したすぐあとに「きぜつ」する。2 匹以上なら同時に「きぜつ」する。",
     "reading": "停止コード UNRESOLVED_MAX_HP_DROP（MH1）で止める箇所のうち、engine._play_stadium の、古いスタジアムの効果がなくなるとき（経路 stadium_replaced）。ほかの原因・厳密側の停止は active のまま"},
]
# v0.408（docs/play-convention-tr107-v0.408.md）: 相手の「ドライアップ」は、［へんしん］のメタモンについているどの色のエネルギーカードも「水」としてトラッシュさせる続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M5 の案 A）。この記録は実装と同じ単位で入力へ
TR107_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M5 の案 A: どの色のカードも「水」エネルギーカードとしてトラッシュさせる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1・集合 CS-KYUURA-PLAY-TR107@1・TR107 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR107-SET", "source": TR107_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR107@1（CS-KYUURA-PLAY-TR106@1 の 98 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 をこの規約に入れかえた 98 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR107@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR107-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD", "source": TR107_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1: ［へんしん］のメタモンについている基本エネルギーカードは、相手のワザがコインの「おもて」の数ぶんの「○」エネルギーカードをトラッシュさせるときも、どの色のカードとしてもあつかう。ほかの場面は、PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）で止める箇所のうち、v0.406 の箇所と、programs.DiscardChosenTypedEnergyUntilTails（経路 opponent_discard_until_tails）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.413（docs/play-convention-tr108-v0.413.md）: 「場に出てから、1回しか使えない」ワザを写せる。写したポケモンも、場に出てから 1 回だけ使える続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N1 の案 A）。この記録は実装と同じ単位で入力へ
TR108_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N1 の案 A: 使える。「このカード」は写したポケモンのこととして読み、写したポケモンも、場に出てから 1 回だけ使える。もとのポケモンが使った回数は関係しない。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1・集合 CS-KYUURA-PLAY-TR108@1・TR108 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR108-SET", "source": TR108_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR108@1（CS-KYUURA-PLAY-TR107@1 の 98 規約のうち、PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 をこの規約に入れかえた 98 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR108@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR108-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD", "source": TR108_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1: 「このワザは、このカードが場に出てから、1回しか使えない」と書くワザを、ほかのポケモンが自分のワザとして使ってよい。使ったポケモンは、場に出てから、同じ版のカードのそのワザを 1 回だけ使える。もとのポケモンが使った回数は関係しない。ほかの場面は、PC-COPIED-NEXT-TURN-EFFECTS-HELD@1 と同じ。",
     "reading": "停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の、v0.381 の経路と、programs.copy_status の 1 回だけのワザ（経路 copied_once_attack）。UNRESOLVED_VIRTUAL_ONCE_ATTACK（VA1。effects._attack_option）も同じ経路。厳密側の停止は active のまま"},
]
# v0.414（docs/play-convention-tr109-v0.414.md）: ［すごいへんしん］のメタモンのエネルギーカードは、数える・トラッシュするときも、どの色としてもあつかう続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N3 の案 A）。この記録は実装と同じ単位で入力へ
TR109_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N3 の案 A: ［へんしん］のメタモンと同じに、数えるときも選ぶときも、どの色としてもあつかう。入れ方は続行規約・1 項目 1 版。規約 PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1・集合 CS-KYUURA-PLAY-TR109@1・TR109 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR109-SET", "source": TR109_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR109@1（CS-KYUURA-PLAY-TR108@1 の 98 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR109@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR109-SUPER-TRANSFORM-ENERGY-ANY-COLOR", "source": TR109_AGREEMENT_SOURCE,
     "statement": "PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1: ［すごいへんしん］で変身しているメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギー（カード）を数える・トラッシュするときも、どの色のカードとしてもあつかう。［へんしん］のメタモンの規約（PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1）と同じ箇所に当てる。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS（SV5）で止める箇所のうち、TE1 の規約と同じ 7 つの経路（programs.transform_any_color）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.415（docs/play-convention-tr110-v0.415.md）: ［すごいへんしん］で、タケシのキュウコンを選べる。写した［ばける］は使えない続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N2 の案 A）。この記録は実装と同じ単位で入力へ
TR110_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N2 の案 A: 選べる。タケシのキュウコンの姿になる。写した［ばける］は使えない。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-CHANGING-POWERS-NOT-USABLE@1・集合 CS-KYUURA-PLAY-TR110@1・TR110 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR110-SET", "source": TR110_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR110@1（CS-KYUURA-PLAY-TR109@1 の 99 規約のうち、PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR110@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR110-COPIED-CHANGING-POWERS-NOT-USABLE", "source": TR110_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-CHANGING-POWERS-NOT-USABLE@1: ［すごいへんしん］で、［ばける］を持つ、ばけていないポケモンを選ぶと、そのポケモンと同じカードとしてあつかう。写した［ばける］は使えない。ほかの場面は、PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1 と同じ。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）で止める箇所のうち、v0.395 の経路と、［ばける］を持つカードの姿（effects.copied_form_problems。経路 copied_super_shapeshift）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.416（docs/play-convention-tr111-v0.416.md）: ［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら、「たねポケモン」だけとしてあつかう続行規約の採用（2026-12-23 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N4 の案 A）。この記録は実装と同じ単位で入力へ
TR111_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-23",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N4 の案 A: ［へんしん］とそろえて、「たねポケモン」だけとしてあつかう。「進化ポケモン」を条件にする効果には当たらない。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORMS-COPY-BASIC-ENTRY@1・集合 CS-KYUURA-PLAY-TR111@1・TR111 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR111-SET", "source": TR111_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR111@1（CS-KYUURA-PLAY-TR110@1 の 99 規約のうち、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR111@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR111-TRANSFORMS-COPY-BASIC-ENTRY", "source": TR111_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORMS-COPY-BASIC-ENTRY@1: ［すごいへんしん］で、進化元を重ねずに出して「たねポケモン」としてあつかう進化カードを選んだメタモンは、種類も「たねポケモン」としてだけあつかう。［へんしん］の場面は、PC-TRANSFORM-COPIES-BASIC-ENTRY@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVIVED_BASIC（TF3）で止める箇所（effects.copied_form_problems。経路 revived_basic）と、［すごいへんしん］の種類（effects.copies_basic_entry。経路 super_revived_basic。止まらない場面）。FE1・厳密側の停止は active のまま"},
]
# v0.418（docs/play-convention-tr112-v0.418.md）: バトル場をはなれて「きょだいか」の効果が消え、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O1 の案 A）。この記録は実装と同じ単位で入力へ
TR112_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O1 の案 A: はなれられる。控えにもどったすぐあとに、きぜつさせる。相手はサイドを 1 枚取る。入れ方は続行規約・1 項目 1 版。規約 PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR112@1・TR112 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR112-SET", "source": TR112_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR112@1（CS-KYUURA-PLAY-TR111@1 の 99 規約のうち、PC-STADIUM-REPLACED-KNOCKOUT@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR112@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR112-LEFT-ACTIVE-MAX-HP-KNOCKOUT", "source": TR112_AGREEMENT_SOURCE,
     "statement": "PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1: バトル場をはなれて最大HP を決まった数にする効果が消え、最大HP がのっているダメージ以下に下がったポケモンは、控えにもどったすぐあと（入れ替えた「にげる」・トレーナー・特殊能力の処理の終わり）に「きぜつ」する。スタジアムが入れかわる場面は、PC-STADIUM-REPLACED-KNOCKOUT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MAX_HP_DROP（MH1）で止める箇所のうち、v0.407 の経路と、「にげる」（engine._retreat_knockouts）・トレーナーと特殊能力の入れ替え（effects._switch_active_with_bench）で「きょだいか」の効果が消える場面（経路 left_active）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.419（docs/play-convention-tr113-v0.419.md）: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］は、はたらかない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O2 の案 A）。この記録は実装と同じ単位で入力へ
TR113_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O2 の案 A: ［ずらかる］ははたらかず、バトル場に残る。「はなれられない」効果がなくなったあとにも、はたらかない。入れ方は続行規約・1 項目 1 版。規約 PC-SCRAM-NOT-WHILE-LEAVE-LOCKED@1・集合 CS-KYUURA-PLAY-TR113@1・TR113 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR113-SET", "source": TR113_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR113@1（CS-KYUURA-PLAY-TR112@1 の 99 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR113@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR113-SCRAM-NOT-WHILE-LEAVE-LOCKED", "source": TR113_AGREEMENT_SOURCE,
     "statement": "PC-SCRAM-NOT-WHILE-LEAVE-LOCKED@1: 「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になったポケモンの［ずらかる］は、はたらかない。残りHPが変わらないあいだ、効果がなくなったあとにもはたらかない。残りHPが変わってからもう一度「10」になれば、その時の条件で決まる。",
     "reading": "停止コード UNRESOLVED_LEAVE_LOCK_SCRAM（AL3）で止める箇所（kernel.settle_scram・procedures._pokemon_check_leave_lock_stop）。SC1・SC2・AL1・AL2・厳密側の停止は active のまま"},
]
# v0.420（docs/play-convention-tr114-v0.420.md）: 変身しているメタモンの「デンキとばし」は、どの色の基本エネルギーカードも「雷」として、控えにつけかえられる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O3 の案 A）。この記録は実装と同じ単位で入力へ
TR114_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O3 の案 A: どの色の基本エネルギーカードも「雷」として選び、控えにつけられる。［すごいへんしん］のメタモンも同じ。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1・集合 CS-KYUURA-PLAY-TR114@1・TR114 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR114-SET", "source": TR114_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR114@1（CS-KYUURA-PLAY-TR113@1 の 100 規約のうち、PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1 と PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR114@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR114-TRANSFORMED-ENERGY-ANY-COLOR-MOVED", "source": TR114_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1: 変身しているメタモンについている基本エネルギーカードは、ワザの説明が「○」エネルギーカードを 1 枚選んではがし、控えにつけるときも、どの色のカードとしてもあつかう。ほかの場面は、［へんしん］なら PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1、［すごいへんしん］なら PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）・UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS（SV5）で止める箇所のうち、v0.408・v0.414 の経路と、programs.MoveOneEnergyToBench（経路 move_one_energy）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.421（docs/play-convention-tr115-v0.421.md）: オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果も、1 度だけ与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O4 の案 A）。この記録は実装と同じ単位で入力へ
TR115_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O4 の案 A: ダメージといっしょに、その効果も 1 度だけ与える。相手は、次の相手の番が終わるまで、バトル場をはなれられない。コインは投げない。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1・集合 CS-KYUURA-PLAY-TR115@1・TR115 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR115-SET", "source": TR115_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR115@1（CS-KYUURA-PLAY-TR114@1 の 99 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR115@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR115-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK", "source": TR115_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1: オニスズメの「オウムがえし」は、前の相手の番に相手のワザで受けた続く効果が「バトル場をはなれられない」効果 1 つだけのときも、それを 1 度だけ与える。与えた効果は、もとのワザの説明と同じ長さだけ続く。効果を決めるコインは投げない。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.367 の経路と、受けた「バトル場をはなれられない」効果（経路 leave_lock）。ほかの続く効果・厳密側の停止は active のまま"},
]
# v0.422（docs/play-convention-tr116-v0.422.md）: 「チェンジダメージ」で相手が効果を受けないときは、取り替えず、どちらのダメージカウンターも変えない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O5 の案 A）。この記録は実装と同じ単位で入力へ
TR116_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O5 の案 A: 取り替えない。どちらのダメージカウンターも変わらない。入れ方は続行規約・1 項目 1 版。規約 PC-COUNTER-SWAP-NOT-DONE@1・集合 CS-KYUURA-PLAY-TR116@1・TR116 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR116-SET", "source": TR116_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR116@1（CS-KYUURA-PLAY-TR115@1 の 99 規約のうち、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 をこの規約に入れかえた 99 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR116@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR116-COUNTER-SWAP-NOT-DONE", "source": TR116_AGREEMENT_SOURCE,
     "statement": "PC-COUNTER-SWAP-NOT-DONE@1: 「自分にのっているダメージカウンターすべてと、相手にのっているダメージカウンターすべてを、取り替える」というワザで、相手がその効果を受けないとき、取り替えず、どちらのダメージカウンターも変えない。自分の側からとりのぞいて相手にのせるワザは、PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COUNTER_TRANSFER_PROTECTED（CX1）で止める箇所のうち、v0.338 の経路と、programs.SwapCounters（経路 swap_with_opponent）。のせかえるワザ・厳密側の停止は active のまま"},
]
# v0.423（docs/play-convention-tr117-v0.423.md）: ブラッキーの「だましうち」は、だれの効果も計算せず、書いてあるとおり 30 ダメージを与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O6 の案 A）。この記録は実装と同じ単位で入力へ
TR117_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O6 の案 A: 30 ダメージ。「その他の効果」には、自分についているカードの効果も入る。ふやす効果も、減らす効果も計算しない。入れ方は続行規約・1 項目 1 版。規約 PC-FEINT-ATTACK-NO-EFFECTS@1・集合 CS-KYUURA-PLAY-TR117@1・TR117 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR117-SET", "source": TR117_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR117@1（CS-KYUURA-PLAY-TR116@1 の 99 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR117@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR117-FEINT-ATTACK-NO-EFFECTS", "source": TR117_AGREEMENT_SOURCE,
     "statement": "PC-FEINT-ATTACK-NO-EFFECTS@1: ワザの説明が、だれの効果かを限らずに「「弱点・抵抗力・特殊能力・その他の効果」に関係なく」と書くダメージは、だれの効果も計算しない。ふやす効果・減らす効果・ダメージを受けなくする効果のどれも当てはめず、書いてある数のダメージを与える。",
     "reading": "停止コード UNRESOLVED_IGNORED_EFFECTS_SCOPE（FA1）で止める箇所のうち、kernel.deal_damage・programs.TargetDamage（経路 all_effects_ignored）。［ベンチガード］がはたらきうる場面・くろこげマーカーのダメージ（procedures._run_char）・厳密側の停止は active のまま"},
]
# v0.427（docs/play-convention-tr118-v0.427.md）: ベイビィポケモンのルールのコインを先に投げ、「うら」なら、こんらんなどのコインは投げない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P1 の案 A）。この記録は実装と同じ単位で入力へ
TR118_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P1 の案 A: ベイビィポケモンのコインを先に投げる。「うら」ならワザは失敗し、こんらんのコインは投げない。「おもて」なら、こんらんのコインを投げる。入れ方は続行規約・1 項目 1 版。規約 PC-BABY-RULE-COIN-FIRST@1・集合 CS-KYUURA-PLAY-TR118@1・TR118 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR118-SET", "source": TR118_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR118@1（CS-KYUURA-PLAY-TR117@1 の 100 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR118@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR118-BABY-RULE-COIN-FIRST", "source": TR118_AGREEMENT_SOURCE,
     "statement": "PC-BABY-RULE-COIN-FIRST@1: 相手のバトル場のベイビィポケモンのルールのコインは、ワザを失敗させる効果のコイン（p.309 の手順 4）とこんらんのコイン（手順 5）より先に投げる。「うら」ならワザは失敗し、手順 4・5 のコインは投げない。「おもて」なら手順 4・5 に進む。",
     "reading": "停止コード UNRESOLVED_BABY_RULE_COIN_ORDER（BQ1）で止める箇所（flow._baby_rule_failed）。［はんこう］のある場面・厳密側の停止は active のまま"},
]
# v0.428（docs/play-convention-tr119-v0.428.md）: ［へんしん］のメタモンは、わるいオーダイルの姿にもなる。写した［いあつ］も、書いてあるとおりはたらく続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P2 の案 A）。この記録は実装と同じ単位で入力へ
TR119_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P2 の案 A: 進化できる。メタモンの［いあつ］もはたらき、メタモンから見た相手の場のベイビィポケモンが、ワザと特殊能力を使えなくなる。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-POWERS-SCARE-WORKS@1・集合 CS-KYUURA-PLAY-TR119@1・TR119 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR119-SET", "source": TR119_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR119@1（CS-KYUURA-PLAY-TR118@1 の 101 規約のうち、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 をこの規約に入れかえた 101 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR119@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR119-COPIED-POWERS-SCARE-WORKS", "source": TR119_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-POWERS-SCARE-WORKS@1: ［へんしん］のメタモンの相手の対戦ポケモンが［いあつ］を持つカードのとき、そのカードと同じカードとしてあつかい、写した［いあつ］も、書いてあるとおりはたらく。ほかの場面は、PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）で止める箇所（effects.copied_form_problems）のうち、v0.403 の経路と、［いあつ］（経路 copied_scare）。ほかの力・循環・厳密側の停止は active のまま"},
]
# v0.429（docs/play-convention-tr120-v0.429.md）: 相手のポケモンについているレインボーエネルギーも、ワザの説明の「○」エネルギーカードとして数え、選べる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P3 の案 A）。この記録は実装と同じ単位で入力へ
TR120_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P3 の案 A: レインボーエネルギーも「水」エネルギーカードとして数え、選べる。入れ方は続行規約・1 項目 1 版。規約 PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1・集合 CS-KYUURA-PLAY-TR120@1・TR120 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR120-SET", "source": TR120_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR120@1（CS-KYUURA-PLAY-TR119@1 の 101 規約のうち、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 をこの規約に入れかえた 101 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR120@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR120-RAINBOW-AS-TYPED-OPPONENT-CARD", "source": TR120_AGREEMENT_SOURCE,
     "statement": "PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1: ワザの説明が、相手のポケモンについている「○」エネルギーカードを数える・選ぶとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカード 1 枚として数え、選べる。ワザを使うポケモンについているものは、PC-RAINBOW-AS-TYPED-OWN-ENERGY@1 と同じ。",
     "reading": "停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）で止める箇所のうち、v0.357 の経路と、programs.DiscardChosenTypedEnergyUntilTails・programs.OpponentFieldEnergyCardsTimes（経路 opponent_attached_cards）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.430（docs/play-convention-tr121-v0.430.md）: 「バトル場は穴だらけ!」のダメージにも、受けるダメージを減らす効果を当てはめる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P5 の案 A）。この記録は実装と同じ単位で入力へ
TR121_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P5 の案 A: 当てはめる。「ふくらむ」のプクリンが受けるダメージは 0 になる。入れ方は続行規約・1 項目 1 版。規約 PC-TRAINER-DAMAGE-REDUCED@1・集合 CS-KYUURA-PLAY-TR121@1・TR121 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR121-SET", "source": TR121_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR121@1（CS-KYUURA-PLAY-TR120@1 の 101 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR121@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR121-TRAINER-DAMAGE-REDUCED", "source": TR121_AGREEMENT_SOURCE,
     "statement": "PC-TRAINER-DAMAGE-REDUCED@1: トレーナーカードのダメージを受けるポケモンが、受けるダメージを減らす効果を持っていて、その説明が「ワザによるダメージ」に限っていないなら、そのダメージにも当てはめる。",
     "reading": "停止コード UNRESOLVED_TRAINER_DAMAGE_REDUCTION（TD1）で止める箇所（effects.trainer_damage）。ふやす効果・厳密側の停止は active のまま"},
]
# v0.431（docs/play-convention-tr122-v0.431.md）: ワザの途中で決定を待つときも、［ショックボム］などで両方がきぜつするなら、同時のきぜつとして処理する続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P6 の案 A）。この記録は実装と同じ単位で入力へ
TR122_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P6 の案 A: 同時のきぜつとして処理する。おたがいがサイドを取り、勝ち負けは p.311 の表で決める。入れ方は続行規約・1 項目 1 版。規約 PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR122@1・TR122 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR122-SET", "source": TR122_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR122@1（CS-KYUURA-PLAY-TR121@1 の 102 規約のうち、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 をこの規約に入れかえた 102 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR122@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR122-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT", "source": TR122_AGREEMENT_SOURCE,
     "statement": "PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1: ワザのダメージと、それを受けてはたらいた特殊能力のダメージで、両方のポケモンの残りHPがなくなり、ワザの残りの処理が決定を待つときも、ワザのあとに、同時のきぜつとして処理し、勝ち負けを p.311 の表で決める。はんげきのツメの場面は、PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT（C18）で止める箇所のうち、v0.382 の場面と、ワザの途中の決定の前（kernel.check_simultaneous。経路 decision_after_power_damage）。ほかのきぜつの判定の効果がある場面・厳密側の停止は active のまま"},
]
# v0.432（docs/play-convention-tr123-v0.432.md）: ワザの効果を受けない相手に「ロックオン」を使っても、自分への効果ははたらく続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P4 の案 A）。この記録は実装と同じ単位で入力へ
TR123_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P4 の案 A: 使える。効果ははたらく。「このワザを受けた相手」は、そのとき相手のバトル場にいたポケモンのことと読む。入れ方は続行規約・1 項目 1 版。規約 PC-LOCK-ON-PROTECTED-TARGET@1・集合 CS-KYUURA-PLAY-TR123@1・TR123 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR123-SET", "source": TR123_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR123@1（CS-KYUURA-PLAY-TR122@1 の 102 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR123@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR123-LOCK-ON-PROTECTED-TARGET", "source": TR123_AGREEMENT_SOURCE,
     "statement": "PC-LOCK-ON-PROTECTED-TARGET@1: 「ロックオン」の、次の自分の番に「でんじほう」が失敗しない効果は、ワザを使ったポケモン自身への効果なので、相手がワザの効果を受けないときも与える。「このワザを受けた相手」は、そのとき相手のバトル場にいたポケモンとする。",
     "reading": "停止コード UNRESOLVED_LOCK_ON_PROTECTED_TARGET（LO1）で止める箇所（programs.SelfFailureWaiver）。厳密側の停止は active のまま"},
]
# v0.433（docs/play-convention-tr124-v0.433.md）: オニスズメの「オウムがえし」で、受けた「くいつく」の効果も、1 度だけ与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P7 の案 A）。この記録は実装と同じ単位で入力へ
TR124_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P7 の案 A: 効果も与える。「このカード」は、オニスズメのことと読む。相手は、次の相手の番、オニスズメがバトル場にいるかぎり、バトル場をはなれられない。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1・集合 CS-KYUURA-PLAY-TR124@1・TR124 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR124-SET", "source": TR124_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR124@1（CS-KYUURA-PLAY-TR123@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR124@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR124-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK", "source": TR124_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1: オニスズメの「オウムがえし」は、受けた続く効果が、「このカードがバトル場にいるかぎり」と書く「バトル場をはなれられない」効果 1 つだけのときも、それを 1 度だけ与える。「このカード」は、「オウムがえし」を使ったポケモンとする。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.421 の経路と、受けた「くいつく」の効果（経路 leave_lock_source_active）。ほかの続く効果・厳密側の停止は active のまま"},
]
# v0.434（docs/play-convention-tr125-v0.434.md）: ［いなびかり］・［つるでひっぱる］で控えにもどって最大HP が下がったポケモンを、同じ時点の反応がすべて終わってから「きぜつ」させる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P8 の案 A）。この記録は実装と同じ単位で入力へ
TR125_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P8 の案 A: 入れ替える。同じ時点に起こるほかの反応（控えから出たポケモンへの［まきびし］など）がすべて終わってから、きぜつさせる。入れ方は続行規約・1 項目 1 版。規約 PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR125@1・TR125 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR125-SET", "source": TR125_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR125@1（CS-KYUURA-PLAY-TR124@1 の 103 規約のうち、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR125@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR125-REACTION-SWITCH-MAX-HP-KNOCKOUT", "source": TR125_AGREEMENT_SOURCE,
     "statement": "PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1: ほかの反応と同じ時点に起こる特殊能力（［いなびかり］・［つるでひっぱる］）で控えにもどり、最大HP を決まった数にする効果が消えて、最大HP がのっているダメージ以下に下がったポケモンは、同じ時点に起こる反応がすべて終わってから「きぜつ」する。ほかの場面は、PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MAX_HP_DROP（MH1）で止める箇所のうち、v0.418 の経路と、反応の特殊能力の入れ替え（reactions._lightning_burst・_vine_pull）で「きょだいか」の効果が消える場面（経路 left_active_reaction）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.438（docs/play-convention-tr126-v0.438.md）: ワザの効果を受けない相手に「しんけいどく」を使うとき、コインは説明どおり投げ、結果は使わない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q7 の案 A）。この記録は実装と同じ単位で入力へ
TR126_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q7 の案 A: 使える。コインは投げる。「おもて」でも、相手は「どく」にも「マヒ」にもならない。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR126@1・TR126 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR126-SET", "source": TR126_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR126@1（CS-KYUURA-PLAY-TR125@1 の 103 規約のうち、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR126@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR126-PREVENTED-EFFECT-STATUS-COIN-FLIPPED", "source": TR126_AGREEMENT_SOURCE,
     "statement": "PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1: ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体のコイン 1 枚も、説明どおり投げる。結果は使わない（特殊状態にならない）。ほかの箇所は、PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、v0.405 の箇所と、programs.void_coin_question の、特殊状態だけをコイン 1 枚で決めるとき（経路 whole_attack_protected_status_coin）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.439（docs/play-convention-tr127-v0.439.md）: 山札が 3 枚より少ないときの「フラッシュサーチ」は、あるだけ見て、1 枚を手札に加える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q8 の案 A）。この記録は実装と同じ単位で入力へ
TR127_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q8 の案 A: 使える。あるだけ見て、その中から 1 枚を手札に加える。残りがあれば、山札を切る。入れ方は続行規約・1 項目 1 版。規約 PC-FLASH-SEARCH-DECK-SHORT@1・集合 CS-KYUURA-PLAY-TR127@1・TR127 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR127-SET", "source": TR127_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR127@1（CS-KYUURA-PLAY-TR126@1 の 103 規約のうち、PC-ATTACK-DECK-TOP-SHORT@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR127@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR127-FLASH-SEARCH-DECK-SHORT", "source": TR127_AGREEMENT_SOURCE,
     "statement": "PC-FLASH-SEARCH-DECK-SHORT@1: 「自分の山札の上からカードを3枚見る。その中から好きなカードを1枚選び出し、自分の手札に加える。その後、その山札をよく切る。」というワザで、山札が 3 枚より少なければ、あるだけ見て、その中から 1 枚を手札に加え、山札を切る。0 枚なら何もしない。「みらいよち」「みずかき」は、PC-ATTACK-DECK-TOP-SHORT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）で止める箇所（programs.attack_deck_top_short）のうち、v0.361 の経路と、programs.LookTopTakeOne（経路 own_take_one_looked）。厳密側の停止は active のまま"},
]
# v0.440（docs/play-convention-tr128-v0.440.md）: オニスズメの「オウムがえし」で、受けた「なきごえ」の「-10」の効果も、1 度だけ与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q2 の案 A）。この記録は実装と同じ単位で入力へ
TR128_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q2 の案 A: 効果を与える。「このカード」は、オニスズメのことと読む。相手が、次の相手の番にオニスズメに与えるダメージは「-10」される。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1・集合 CS-KYUURA-PLAY-TR128@1・TR128 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR128-SET", "source": TR128_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR128@1（CS-KYUURA-PLAY-TR127@1 の 103 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR128@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR128-MIRROR-MOVE-REFLECT-ONCE-GROWL", "source": TR128_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1: オニスズメの「オウムがえし」は、受けた続く効果が、「次の相手の番でこのカードにダメージを与える時、そのダメージが「-10」される」効果 1 つだけのときも、それを 1 度だけ与える。「このカード」は、「オウムがえし」を使ったポケモンとする。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.433 の経路と、受けた「なきごえ」の効果（経路 reduced_damage）。ほかの続く効果・厳密側の停止は active のまま"},
]
# v0.441（docs/play-convention-tr129-v0.441.md）: 「きあいいっぱつ」を写せる。次の自分の番に写す「どつく」が、2 倍になるか、使えなくなる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q4 の案 A）。この記録は実装と同じ単位で入力へ
TR129_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q4 の案 A: 使える。「この「ワンリキー」」は、写したポケモンのことと読む。次の自分の番にまた同じカードの「どつく」を写すと、「おもて」ならダメージが 2 倍になり、「うら」なら選べない。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1・集合 CS-KYUURA-PLAY-TR129@1・TR129 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR129-SET", "source": TR129_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR129@1（CS-KYUURA-PLAY-TR128@1 の 103 規約のうち、PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 をこの規約に入れかえた 103 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR129@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR129-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD", "source": TR129_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1: ほかのポケモンが自分のワザとして使ったワザの「「うら」なら、次の自分の番、この「○」は「（別のワザ）」を使えない」も、写したポケモンが持つ。次の自分の番、写したポケモンは、同じカードのそのワザを写して使えない。「おもて」の、別のワザのダメージが 2 倍になる効果は、今までと同じ。ほかの場面は、PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1 と同じ。",
     "reading": "停止コード UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の、v0.413 の経路と、programs.SelfAttackLock の別のワザを使えなくする形（経路 copied_other_attack_lock）。「ロックオン」・厳密側の停止は active のまま"},
]
# v0.442（docs/play-convention-tr130-v0.442.md）: 「ぱっときえる」を使ったポケモンについているトレーナーカードは、トラッシュする続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q5 の案 A）。この記録は実装と同じ単位で入力へ
TR130_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q5 の案 A: ゴースとエネルギーカードは手札にもどす。ほかについているカードは、持ち主がトラッシュする。入れ方は続行規約・1 項目 1 版。規約 PC-VANISH-OTHER-ATTACHED-DISCARDED@1・集合 CS-KYUURA-PLAY-TR130@1・TR130 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR130-SET", "source": TR130_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR130@1（CS-KYUURA-PLAY-TR129@1 の 103 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR130@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR130-VANISH-OTHER-ATTACHED-DISCARDED", "source": TR130_AGREEMENT_SOURCE,
     "statement": "PC-VANISH-OTHER-ATTACHED-DISCARDED@1: 「自分と、自分についているすべてのエネルギーカードを、持ち主の手札にもどす。」というワザで、ワザを使ったポケモンにトレーナーカードがついていれば、そのトレーナーカードは持ち主のトラッシュに置く。ポケモンとエネルギーカードは、説明どおり手札にもどす。",
     "reading": "停止コード UNRESOLVED_VANISH_OTHER_ATTACHED（VH1）で止める箇所（programs.ReturnAttackerToHand）のうち、エネルギーカードでないカードがトレーナーカードだけのとき。ほかの場面・厳密側の停止は active のまま"},
]
# v0.443（docs/play-convention-tr131-v0.443.md）: クチバシティジムのコインは、ワザを失敗させるコインのあとに投げる。ワザが失敗したら投げない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q6 の案 A）。この記録は実装と同じ単位で入力へ
TR131_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q6 の案 A: 手順 4・5 のコインを先に投げる。どれかでワザが失敗したら、クチバシティジムのコインは投げない（10 ダメージもない）。入れ方は続行規約・1 項目 1 版。規約 PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1・集合 CS-KYUURA-PLAY-TR131@1・TR131 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR131-SET", "source": TR131_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR131@1（CS-KYUURA-PLAY-TR130@1 の 104 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR131@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR131-VERMILION-GYM-COIN-AFTER-FAILURE-COINS", "source": TR131_AGREEMENT_SOURCE,
     "statement": "PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1: クチバシティジムのコインは、ベイビィポケモンのルールのコイン・ワザを失敗させる効果のコイン（p.309 の手順 4）・こんらんのコイン（手順 5）のあとに投げる。どれかでワザが失敗したら、クチバシティジムのコインは投げず、「+10」も自分への 10 ダメージもない。",
     "reading": "停止コード UNRESOLVED_VERMILION_GYM_ATTACK_ORDER（VM1）で止める箇所（flow._baby_rule_failed・flow._stadium_attack_coin）。［はんこう］・ワザの説明による失敗・厳密側の停止は active のまま"},
]
# v0.444（docs/play-convention-tr132-v0.444.md）: オニスズメの「オウムがえし」で、受けた回復も、同じ数だけ相手に与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q3 の案 A）。この記録は実装と同じ単位で入力へ
TR132_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q3 の案 A: 受けたのと同じ数のダメージカウンターを、相手からとりのぞく（足りなければ、あるだけ）。そのあと、相手を「ねむり」にする。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-HEAL@1・集合 CS-KYUURA-PLAY-TR132@1・TR132 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR132-SET", "source": TR132_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR132@1（CS-KYUURA-PLAY-TR131@1 の 105 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR132@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR132-MIRROR-MOVE-REFLECT-HEAL", "source": TR132_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-HEAL@1: オニスズメの「オウムがえし」は、前の相手の番に相手のワザでとりのぞかれたダメージカウンターと同じ数を、相手の対戦ポケモンからとりのぞく（足りなければ、あるだけ）。いっしょに受けたダメージは先に、特殊状態はあとに与える。",
     "reading": "停止コード UNSUPPORTED_MIRROR_MOVE_EFFECT で止める箇所（programs.ReflectCheck）のうち、与え方のない効果が回復だけのとき。ほかの効果・厳密側の停止は active のまま"},
]
# v0.445（docs/play-convention-tr133-v0.445.md）: オニスズメの「オウムがえし」で、受けた「選んだワザを使えない」効果を、相手のワザを新しく 1 つ選んで与える続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q1 の案 A）。この記録は実装と同じ単位で入力へ
TR133_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q1 の案 A: 「オウムがえし」を使うプレイヤーが、相手のワザを新しく 1 つ選ぶ。相手は、次の相手の番、そのワザを使えない。コインは投げない。入れ方は続行規約・1 項目 1 版。規約 PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1・集合 CS-KYUURA-PLAY-TR133@1・TR133 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR133-SET", "source": TR133_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR133@1（CS-KYUURA-PLAY-TR132@1 の 106 規約のうち、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 をこの規約に入れかえた 106 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR133@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR133-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK", "source": TR133_AGREEMENT_SOURCE,
     "statement": "PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1: オニスズメの「オウムがえし」は、受けた続く効果が、「相手のワザを1つ選ぶ。次の相手の番、そのワザを使えない」効果 1 つだけのときも、それを 1 度だけ与える。使えなくなるワザは、「オウムがえし」を使うプレイヤーが、相手の対戦ポケモンのワザから新しく 1 つ選ぶ。ほかの場面は、PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）で止める箇所（programs.ReflectCheck）のうち、v0.440 の経路と、選んだワザを次の相手の番に使えなくする効果（経路 attack_lock）。ほかの続く効果・厳密側の停止は active のまま"},
]
# v0.451（docs/play-convention-tr134-v0.451.md）: ワザの効果を受けない相手に「げんかくおんぱ」を使うとき、コインは 2 枚とも投げ、結果は使わない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R2 の案 A）。この記録は実装と同じ単位で入力へ
TR134_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R2 の案 A: 使える。コインは 2 枚とも投げる。「おもて」が出ても、ミュウはダメージも「こんらん」も受けない。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1・集合 CS-KYUURA-PLAY-TR134@1・TR134 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR134-SET", "source": TR134_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR134@1（CS-KYUURA-PLAY-TR133@1 の 106 規約のうち、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 をこの規約に入れかえた 106 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR134@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR134-PREVENTED-EFFECT-STATUS-COINS-FLIPPED", "source": TR134_AGREEMENT_SOURCE,
     "statement": "PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1: ワザの効果を受けない相手の対戦ポケモンの特殊状態だけを決める、ワザ全体の 2 枚以上のコインも、説明どおり投げる。結果は使わない（特殊状態にならない）。ほかの箇所は、PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、v0.438 の箇所と、programs.void_coin_question の、特殊状態だけを 2 枚以上のコインで決めるとき（経路 whole_attack_protected_status_coins）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.452（docs/play-convention-tr135-v0.452.md）: ベイビィポケモンに「いかく」を使うとき、ベイビィポケモンは「たねポケモン」に入らない続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R1 の案 A）。この記録は実装と同じ単位で入力へ
TR135_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R1 の案 A: ベイビィポケモンは「たねポケモン」に入らない。「いかく」は使えるが、効果はなく、番が終わる。入れ方は続行規約・1 項目 1 版。規約 PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK@1・集合 CS-KYUURA-PLAY-TR135@1・TR135 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR135-SET", "source": TR135_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR135@1（CS-KYUURA-PLAY-TR134@1 の 106 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR135@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR135-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK", "source": TR135_AGREEMENT_SOURCE,
     "statement": "PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK@1: ネオのカードの説明の「相手が「たねポケモン」なら、相手のワザを1つ選ぶ」で、場のベイビィポケモンは「たねポケモン」に当たらない。ワザは使えるが、効果を与えない。",
     "reading": "停止コード UNRESOLVED_NEO_TEXT_BASIC_BABY（NB1）で止める箇所のうち、programs.OpponentAttackLock の「相手が「たねポケモン」なら」（経路 attack_lock_if_basic）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.453（docs/play-convention-tr136-v0.453.md）: ワザで HP がのっているダメージ以下になった変身のポケモンは、ワザの終わりにもとの姿にもどっても、もどる前の姿の HP で「きぜつ」させる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R4 の案 A）。この記録は実装と同じ単位で入力へ
TR136_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R4 の案 A: きぜつする。ワザのダメージによるきぜつは、もどる前の姿の HP で判定する。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1・集合 CS-KYUURA-PLAY-TR136@1・TR136 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR136-SET", "source": TR136_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR136@1（CS-KYUURA-PLAY-TR135@1 の 107 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 をこの規約に入れかえた 107 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR136@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR136-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END", "source": TR136_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1: 変身しているポケモンが、ワザのために HP がのっているダメージ以下になり、ワザの終わりに姿がもどって（変わって）以下でなくなるとき、もどる前の姿の HP で判定し、そのワザの「きぜつ」として処理する。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.402 の経路と、effects.release_frozen_forms のワザの終わりの解除で HP がのっているダメージ以下でなくなる向き（経路 attack_end_knocked_out）。きぜつの判定の効果が重なる場面・ほかの箇所・厳密側の停止は active のまま"},
]
# v0.454（docs/play-convention-tr137-v0.454.md）: 「ちょうのうりょく」で相手の「ちょうのうりょく」を選んだら、もう一度コインを 3 枚投げる続行規約の採用（2026-12-24 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R3 の案 A）。この記録は実装と同じ単位で入力へ
TR137_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-24",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R3 の案 A: 選べる。「ちょうのうりょく」を自分のワザとして使い、もう一度コインを 3 枚投げて、その結果を処理する。また「おもて」が 3 枚なら、同じことをくり返す。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-ATTACK-REPEATS-COPYING@1・集合 CS-KYUURA-PLAY-TR137@1・TR137 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR137-SET", "source": TR137_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR137@1（CS-KYUURA-PLAY-TR136@1 の 107 規約のうち、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 をこの規約に入れかえた 107 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR137@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR137-COPIED-ATTACK-REPEATS-COPYING", "source": TR137_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-ATTACK-REPEATS-COPYING@1: コインの「おもて」の数で相手のワザを写すワザが、同じ形のワザを選んだら、自分のワザとして説明どおりもう一度処理する。くり返しに回数の上限はない。ほかの場面は、PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める箇所のうち、v0.391 の経路と、programs.CopyOpponentAttack の、「おもて」の数で写すワザが同じ形のワザを選ぶとき（経路 same_copying_attack）。ほかの写すワザ・厳密側の停止は active のまま"},
]
# v0.461（docs/play-convention-tr138-v0.461.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げ、結果は使わない続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S1 の案 A）。この記録は実装と同じ単位で入力へ
TR138_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S1 の案 A: 使える。コインは説明どおり投げ、結果は使わない。カードや控えを選ぶこともしない。コインが相手の対戦ポケモンへの効果だけを決める、同じ形のワザにもまとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1・集合 CS-KYUURA-PLAY-TR138@1・TR138 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR138-SET", "source": TR138_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR138@1（CS-KYUURA-PLAY-TR137@1 の 107 規約のうち、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 をこの規約に入れかえた 107 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR138@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR138-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT", "source": TR138_AGREEMENT_SOURCE,
     "statement": "PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1: ワザの効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、効果の種類によらず、説明どおり投げる。結果は使わない（カードや控えも選ばない）。ほかの箇所は、PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、v0.451 の箇所と、programs.void_coin_question の、相手の対戦ポケモンへの効果だけを決めるとき（経路 whole_attack_protected_effect_coin）、programs.DiscardOpponentEnergy の、相手の対戦ポケモンだけのとき（経路 energy_discard_protected_coin）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.462（docs/play-convention-tr139-v0.462.md）: こんらんのコインで「にげる」が失敗しても、「ふうせんのみ」をトラッシュする続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S2 の案 A）。この記録は実装と同じ単位で入力へ
TR139_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S2 の案 A: 失敗しても、トラッシュする。エネルギーは要らない。そのポケモンは、その番はもう「にげる」を宣言できない。入れ方は続行規約・1 項目 1 版。規約 PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT@1・集合 CS-KYUURA-PLAY-TR139@1・TR139 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR139-SET", "source": TR139_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR139@1（CS-KYUURA-PLAY-TR138@1 の 107 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR139@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR139-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT", "source": TR139_AGREEMENT_SOURCE,
     "statement": "PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT@1: ふうせんのみの「「にげる」とき、このカードをトラッシュする」は、こんらんのコインの「うら」で「にげる」が失敗したときにも当てはまる。失敗したら、入れ替えずに、ふうせんのみをトラッシュする。",
     "reading": "停止コード UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT（BB1）で止める、こんらん状態のポケモンの「にげる」の確かめ。厳密側の停止は active のまま"},
]
# v0.466（docs/play-convention-tr140-v0.466.md）: ［カブトアーマー］を、「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U1 の案 A）。この記録は実装と同じ単位で入力へ
TR140_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U1 の案 A: 当てはめる。20 は 10 に、ふつうの「どく」の 10 は 0 になる。レインボーエネルギーをつけたときの 10 ダメージ・「ロケット団の爆発ジム」のダメージ・悪エネルギーがポケモンチェックで与えるダメージにも、まとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE@1・集合 CS-KYUURA-PLAY-TR140@1・TR140 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR140-SET", "source": TR140_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR140@1（CS-KYUURA-PLAY-TR139@1 の 108 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR140@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR140-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE", "source": TR140_AGREEMENT_SOURCE,
     "statement": "PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE@1: 受けるダメージ全体を書き、ワザに限っていない常にはたらく特殊能力（［カブトアーマー］など）は、ポケモンチェックの「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる。",
     "reading": "停止コード UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER（KA1）・UNRESOLVED_RAINBOW_DAMAGE_RECEIVED_POWER（RB4）・UNRESOLVED_MINEFIELD_DAMAGE_RECEIVED_POWER（EX1）・UNRESOLVED_DARKNESS_DAMAGE_RECEIVED_POWER（DE1）で止める場面のうち、当てはめる順番で最終の量が変わらないとき。厳密側の停止は active のまま"},
]
# v0.467（docs/play-convention-tr141-v0.467.md）: ［とうめい］のポケモンがいるときも、1 匹に 1 枚ずつのワザのコインを、先にすべて投げる続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U2 の案 A）。この記録は実装と同じ単位で入力へ
TR141_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U2 の案 A: ワザのコインを先に全員ぶん投げる。そのあと、「おもて」のポケモンに順にダメージを与える。［とうめい］のコインは、ゴーストがダメージを受ける時に投げる。同じ形の 4 つのワザにまとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-ALL-ATTACK-COINS-BEFORE-DAMAGE@1・集合 CS-KYUURA-PLAY-TR141@1・TR141 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR141-SET", "source": TR141_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR141@1（CS-KYUURA-PLAY-TR140@1 の 109 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR141@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR141-ALL-ATTACK-COINS-BEFORE-DAMAGE", "source": TR141_AGREEMENT_SOURCE,
     "statement": "PC-ALL-ATTACK-COINS-BEFORE-DAMAGE@1: ポケモン 1 匹に 1 枚ずつコインを投げるワザは、［とうめい］のポケモンがいるときも、ワザのコインを先にすべて投げ、そのあと「おもて」のポケモンに順にダメージを与える。［とうめい］のコインは、そのポケモンがダメージを受ける時に投げる。",
     "reading": "停止コード UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER（TS1）で止める 4 つの要素（programs.CoinPerOpponentBench・CoinPerOpponentPokemon・CoinPerBenchPokemon・CoinPerPokemonInPlay）。厳密側の停止は active のまま"},
]
# v0.468（docs/play-convention-tr142-v0.468.md）: 相手の「サイコクラッシュ」などは、［へんしん］のメタモンについているどの色のエネルギーカードも、その色として数える続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U3 の案 A）。この記録は実装と同じ単位で入力へ
TR142_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U3 の案 A: バトル場の［へんしん］のメタモンについているカードは、どれも「超」として数える。相手のワザがメタモンのエネルギーの色を見る、「ろうでん」と「コアストリーム」にもまとめて当てる。「コアストリーム」は、どの色を選んでもメタモンに当たる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1・集合 CS-KYUURA-PLAY-TR142@1・TR142 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR142-SET", "source": TR142_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR142@1（CS-KYUURA-PLAY-TR141@1 の 110 規約のうち、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 をこの規約に入れかえた 110 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR142@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR142-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS", "source": TR142_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1: ［へんしん］のメタモンについている基本エネルギーカードは、相手のワザが「○」エネルギーカードの枚数・「○」エネルギーの数を数えるときと、選んだ色のエネルギーがついているかを見るときも、どの色としてもあつかう。ほかの場面は、PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）・UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS（SV5）で止める箇所のうち、v0.420 の経路と、［へんしん］についての programs.OpponentFieldEnergyCardsTimes・TargetTypedEnergyTimes・color_filter_hit（経路 opponent_energy_cards・opponent_energy_units・opponent_energy_presence）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.471（docs/play-convention-tr143-v0.471.md）: アンノーンの［DARK df］などが 2 匹以上ではたらきうるとき、1 つだけはたらく続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V2 の案 A）。この記録は実装と同じ単位で入力へ
TR143_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V2 の案 A: 1 つだけはたらく。ダメージは「-30」。同じ書き方の、アンノーン[N] の［NORMAL df］とアンノーンM の［METAL df］にもまとめて当てる。どちらのアンノーンがはたらいても結果が同じときだけ当てる。入れ方は続行規約・1 項目 1 版。規約 PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1・集合 CS-KYUURA-PLAY-TR143@1・TR143 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR143-SET", "source": TR143_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR143@1（CS-KYUURA-PLAY-TR142@1 の 110 規約のうち、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 をこの規約に入れかえた 110 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR143@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR143-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS", "source": TR143_AGREEMENT_SOURCE,
     "statement": "PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1: 「自分の場のほかの…がはたらいているとき、この力は、はたらかない」と書く、受けるダメージをへらす同じ力が、自分の場の 2 匹以上ではたらきうるとき、1 つだけはたらく。［わるいはどう］の場面は、PC-SELF-EXCLUDING-POWER-ONE-WORKS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_SELF_EXCLUDING_POWER_COPIES（DF1）で止める箇所のうち、［わるいはどう］の箇所と、受けるワザのダメージの計算（経路 damage_modifier）で候補による違いがないとき。ほかの場面・厳密側の停止は active のまま"},
]
# v0.472（docs/play-convention-tr144-v0.472.md）: ［ガスのからだ］の最大 HP が下がってダメージ以下になったポケモンは、カードを使い終わったすぐあとにきぜつする続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V3 の案 A）。この記録は実装と同じ単位で入力へ
TR144_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V3 の案 A: カードを使い終わったすぐあとに、きぜつさせる。相手がサイドを 1 枚取り、番は続く。同じように止まる、ほかのカードと「にげる」にもまとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-HP-POWER-WEAKENED-KNOCKOUT@1・集合 CS-KYUURA-PLAY-TR144@1・TR144 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR144-SET", "source": TR144_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR144@1（CS-KYUURA-PLAY-TR143@1 の 110 規約のうち、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 をこの規約に入れかえた 110 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR144@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR144-HP-POWER-WEAKENED-KNOCKOUT", "source": TR144_AGREEMENT_SOURCE,
     "statement": "PC-HP-POWER-WEAKENED-KNOCKOUT@1: 最大HPを大きくする特殊能力（［ガスのからだ］）の大きくする数が、トレーナーの処理か「にげる」のエネルギーの支払いでへり、最大HP がのっているダメージ以下に下がったポケモンは、そのトレーナーを使い終わったすぐあと・「にげる」のすぐあとに「きぜつ」する。ほかの場面は、PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MAX_HP_DROP（MH1）で止める場面のうち、v0.434 の経路と、［ガスのからだ］の大きくする数がトレーナーの処理（経路 hp_power_trainer）・「にげる」の支払い（経路 hp_power_retreat）でへるとき。ほかの場面・厳密側の停止は active のまま"},
]
# v0.473（docs/play-convention-tr145-v0.473.md）: ワザで手札からベンチに出したポケモンにも、「ロケット団の爆発ジム」のコインを投げる続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V1 の案 A）。この記録は実装と同じ単位で入力へ
TR145_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V1 の案 A: コインを投げる。1 匹出すごとに、そのポケモンの持ち主が投げ、「うら」ならすぐに 20 ダメージ。そのあと、次のポケモンを出す。わるいヘルガーの「ぶきみなとおぼえ」にもまとめて当て、入れ替える前にコインを投げる。入れ方は続行規約・1 項目 1 版。規約 PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1・集合 CS-KYUURA-PLAY-TR145@1・TR145 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR145-SET", "source": TR145_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR145@1（CS-KYUURA-PLAY-TR144@1 の 110 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR145@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR145-MINEFIELD-ON-ATTACK-HAND-BENCH", "source": TR145_AGREEMENT_SOURCE,
     "statement": "PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1: ワザの効果で、手札の「たねポケモン」「ベイビィポケモン」をベンチに出すときも、「ロケット団の爆発ジム」が場にあれば、1 匹出すごとに、そのポケモンの持ち主がコインを投げ、「うら」ならすぐに 20 ダメージ。",
     "reading": "停止コード UNRESOLVED_ATTACK_HAND_BENCH_REACTION（HB1）で止める場面のうち、ロケット団の爆発ジムだけがかかわるとき（programs.attack_hand_bench_minefield）。ほかの場面・厳密側の停止は active のまま"},
]
# v0.477（docs/play-convention-tr146-v0.477.md）: ダメージも効果も受けない相手への、「からではさむ」などのコインを、説明どおり投げる続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y2 の案 A）。この記録は実装と同じ単位で入力へ
TR146_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y2 の案 A: 使える。コインは説明どおり投げる。守られた相手は、ダメージも効果も受けない。「うら」なら失敗するワザは、「うら」なら失敗する。同じ形の 9 つのワザにまとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1・集合 CS-KYUURA-PLAY-TR146@1・TR146 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR146-SET", "source": TR146_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR146@1（CS-KYUURA-PLAY-TR145@1 の 111 規約のうち、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 をこの規約に入れかえた 111 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR146@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR146-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED", "source": TR146_AGREEMENT_SOURCE,
     "statement": "PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1: ダメージも効果も受けない相手の対戦ポケモンへの、ダメージと効果（またはそのワザの成否）だけを決めるコインは、説明どおり投げる。相手はダメージも効果も受けない。ほかの箇所は、PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1 と同じ。",
     "reading": "停止コード UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）で止める箇所のうち、v0.461 の規約と同じ箇所と、ワザ全体のコインが相手の対戦ポケモンへのダメージと効果（またはそのワザの成否）だけを決め、どちらも無効なとき。ほかの場面・厳密側の停止は active のまま"},
]
# v0.478（docs/play-convention-tr147-v0.478.md）: きあいのハチマキをつけた 2 匹以上が残りHPをなくしたとき、バトル場 → ベンチの順に 1 匹ずつコインを投げる続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y1 の案 A）。この記録は実装と同じ単位で入力へ
TR147_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y1 の案 A: ハチマキの持ち主が、バトル場 → ベンチの並びの順に、1 匹につき 1 枚ずつコインを投げる。「おもて」のポケモンだけが残りHP「10」で残る。全員ぶん投げたあと、「うら」のポケモンが同時にきぜつする。入れ方は続行規約・1 項目 1 版。規約 PC-FOCUS-BANDS-IN-BOARD-ORDER@1・集合 CS-KYUURA-PLAY-TR147@1・TR147 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR147-SET", "source": TR147_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR147@1（CS-KYUURA-PLAY-TR146@1 の 111 規約のうち、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 をこの規約に入れかえた 111 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR147@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR147-FOCUS-BANDS-IN-BOARD-ORDER", "source": TR147_AGREEMENT_SOURCE,
     "statement": "PC-FOCUS-BANDS-IN-BOARD-ORDER@1: 1 つのワザで、きあいのハチマキをつけた 2 匹以上のポケモンが残りHPをなくしたとき、持ち主が、バトル場 → ベンチの並びの順に、1 匹につき 1 枚ずつコインを投げる。「うら」のポケモンは、全員ぶん投げたあとに同時にきぜつする。きあいのハチマキ 1 つと学習装置の場面は、PC-FOCUS-BAND-BEFORE-EXP-ALL@1 と同じ。",
     "reading": "停止コード UNRESOLVED_KO_PREVENTION_ORDER（G40・G16）で止める場面のうち、v0.337 の規約と同じ場面と、同じ持ち主の 2 匹以上のきあいのハチマキ（と対戦ポケモンの学習装置）だけのとき（flow.focus_bands_in_order）。ほかの場面・厳密側の停止は active のまま"},
]
# v0.479（docs/play-convention-tr148-v0.479.md）: 「サイコデュープ」などで「ゆびをふる」を選んだら、自分のワザとして使い、相手のワザを 1 つ選ぶ続行規約の採用（2026-12-25 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y3 の案 A）。この記録は実装と同じ単位で入力へ
TR148_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-25",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y3 の案 A: 選べる。「ゆびをふる」をミュウのワザとして説明どおり使い、相手の対戦ポケモンのワザを 1 つ選ぶ。写すワザで「ゆびをふる」（ピクシー・ピッピ・トゲピー）・「おおきくゆびをふる」・「ちょうのうりょく」を選ぶ場面に、まとめて当てる。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-ATTACK-CHOOSES-COPYING@1・集合 CS-KYUURA-PLAY-TR148@1・TR148 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR148-SET", "source": TR148_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR148@1（CS-KYUURA-PLAY-TR147@1 の 111 規約のうち、PC-COPIED-ATTACK-REPEATS-COPYING@1 をこの規約に入れかえた 111 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR148@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR148-COPIED-ATTACK-CHOOSES-COPYING", "source": TR148_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-ATTACK-CHOOSES-COPYING@1: 相手のワザを選んで写すワザで、「ゆびをふる」「おおきくゆびをふる」「ちょうのうりょく」を選んだら、自分のワザとして説明どおり使い、そのワザの範囲から相手のワザを選ぶ。2 段めまで。ほかの場面は、PC-COPIED-ATTACK-REPEATS-COPYING@1 と同じ。",
     "reading": "停止コード UNRESOLVED_COPIED_ATTACK（HC9）で止める場面のうち、v0.454 の規約と同じ場面と、相手のワザを選んで写すワザで、必要なエネルギーを問わない同じ種類のワザを選ぶとき（経路 copying_attack_chosen。2 段めまで）。ほかの場面・厳密側の停止は active のまま"},
]
# v0.483（docs/play-convention-tr149-v0.483.md）: 「まきちらせ!ベトベトガス」を使った時、バトル場で［でんせつのからだ］がはたらいているポケモンの特殊能力は止まらない続行規約の採用（2026-12-26 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.482.md の AA1 の案 A）。この記録は実装と同じ単位で入力へ
TR149_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-26",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.482.md の AA1 の案 A: 使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンは、効果を受けない。その力は止まらない。ほかのすべてのポケモンの特殊能力は止まる。入れ方は続行規約・1 項目 1 版。規約 PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS@1・集合 CS-KYUURA-PLAY-TR149@1・TR149 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR149-SET", "source": TR149_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR149@1（CS-KYUURA-PLAY-TR148@1 の 111 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR149@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR149-LEGEND-BODY-KEPT-UNDER-GOOP-GAS", "source": TR149_AGREEMENT_SOURCE,
     "statement": "PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS@1: まきちらせ!ベトベトガスを使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンは、その効果を受けず、特殊能力は止まらない。その時に場にいたほかのポケモンの特殊能力は止まる。控えで効果を受けた［でんせつのからだ］のポケモンは、効果のあいだにバトル場に出ても、力は止まったまま。",
     "reading": "停止コード UNRESOLVED_LEGEND_BODY_GOOP_GAS（LB2）で止める箇所（effects.legend_body_goop_gas_problem）。続行規約があれば、使った時に決めた記録（effects.add_trainer_turn_effect）を continuous.goop_gas_spared が読み、止める範囲から除く。厳密側の停止は active のまま"},
]
# v0.516（docs/play-convention-tr150-v0.516.md）: ワザの効果で変わる「受けるダメージ」を、特殊能力のダメージにも当てはめる続行規約の採用（2026-12-27 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.515.md の AB1 の案 A）。この記録は実装と同じ単位で入力へ
TR150_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-27",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.515.md の AB1 の案 A: 説明がワザに限っていない「受けるダメージ」の効果は、特殊能力のダメージにもすべて当てはめる。今まで止めずに当てはめていなかった「ちいさくなる」「リフレクター」「かたくなる」なども当てはめる。「もろばバサミ」のあとの「バトル場は穴だらけ!」も 2 倍にする。入れ方は続行規約・1 項目 1 版。規約 PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1・集合 CS-KYUURA-PLAY-TR150@1・TR150 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR150-SET", "source": TR150_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR150@1（CS-KYUURA-PLAY-TR149@1 の 112 規約のうち、PC-TRAINER-DAMAGE-REDUCED@1 をこの規約に入れかえた 112 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR150@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR150-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE", "source": TR150_AGREEMENT_SOURCE,
     "statement": "PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1: ワザで与えた、受けるダメージを変える持続する効果は、説明がワザに限っていなければ、特殊能力のダメージにも当てはめる。トレーナーカードのダメージは、PC-TRAINER-DAMAGE-REDUCED@1 と同じに減らし、2 倍にする効果も当てはめる。",
     "reading": "停止コード UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE・UNRESOLVED_INFLATE_NON_ATTACK_DAMAGE・UNRESOLVED_GROWL_NON_ATTACK_DAMAGE で止める箇所（effects.received_power_damage）と、UNRESOLVED_TRAINER_DAMAGE_REDUCTION で止める箇所（effects.trainer_damage）。厳密側の停止は active のまま"},
]
# v0.536（docs/play-convention-tr151-v0.536.md）: ポケモンチェックの途中で HP に届いたポケモンを、「どく」まで終えてから 1 回だけ判定する続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.536.md の AC1 の案 A）。この記録は実装と同じ単位で入力へ
TR151_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.536.md の AC1 の案 A: 1 と 2（「どく」）を終えてから、まとめて 1 回だけ判定する。途中で HP に届いたポケモンも、きのみで回復すれば場に残る。入れ方は続行規約・1 項目 1 版。規約 PC-CHECK-BERRY-AFTER-REACHING-HP@1・集合 CS-KYUURA-PLAY-TR151@1・TR151 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR151-SET", "source": TR151_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR151@1（CS-KYUURA-PLAY-TR150@1 の 112 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR151@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR151-CHECK-BERRY-AFTER-REACHING-HP", "source": TR151_AGREEMENT_SOURCE,
     "statement": "PC-CHECK-BERRY-AFTER-REACHING-HP@1: ポケモンチェックでは、1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」を終えてから、1 回だけきぜつを判定する。1 の途中で HP 以上になったポケモンも場に残り、きのみがはたらく。",
     "reading": "停止コード UNRESOLVED_POKEMON_CHECK_BERRY_ORDER で止める箇所（procedures._step_one_stop）。順番を決めるプレイヤーは p.323 で決まっているので、この規約の範囲ではない。厳密側の停止は active のまま"},
]
# v0.542（docs/play-convention-tr152-v0.542.md）: きのみやくろこげマーカーがあるポケモンチェックでも、両方のきぜつを、すべて終えてから同時に判定する続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD1 の案 A）。この記録は実装と同じ単位で入力へ
TR152_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD1 の案 A: きのみ・マーカーがあっても、1 と 2 をすべて終えてから 1 回だけ判定し、同時のきぜつにする。サイドを取る順番と、バトル場に出す順番は J7 と同じ。入れ方は続行規約・1 項目 1 版。規約 PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1・集合 CS-KYUURA-PLAY-TR152@1・TR152 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR152-SET", "source": TR152_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR152@1（CS-KYUURA-PLAY-TR151@1 の 113 規約のうち、PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1 をこの規約に入れかえた 113 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR152@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR152-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL", "source": TR152_AGREEMENT_SOURCE,
     "statement": "PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1: ポケモンチェックの 1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」で、両方のプレイヤーのポケモンがきぜつするとき、2 まで終えてから 1 回だけ判定し、同時の「きぜつ」として扱う。サイドを先に取るプレイヤーは番を終えたプレイヤーが選び、バトル場には次の番のプレイヤーから出す。",
     "reading": "停止コード UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT で止める箇所（procedures._pokemon_check_plan）。経路 darkness_and_poison は v0.351 と同じ。厳密側の停止は active のまま"},
]
# v0.543（docs/play-convention-tr153-v0.543.md）: 相手がバトル場に出したポケモンで姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD7 の案 A）。この記録は実装と同じ単位で入力へ
TR153_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD7 の案 A: 相手がバトル場に出したすぐあとに、メタモンをきぜつさせる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1・集合 CS-KYUURA-PLAY-TR153@1・TR153 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR153-SET", "source": TR153_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR153@1（CS-KYUURA-PLAY-TR152@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 をこの規約に入れかえた 113 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR153@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR153-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED", "source": TR153_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1: きぜつなどのあとの交代で、相手がバトル場に出したポケモンの姿になり、HP がのっているダメージ以下になった変身のポケモンを、出したすぐあとに「きぜつ」させる。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.453 の経路と、flow._resume_promote で向かい合う変身のポケモンの姿が変わる向き（経路 facing_promoted）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.544（docs/play-convention-tr154-v0.544.md）: 「ねむり・マヒ」から回復して姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD3 の案 A）。この記録は実装と同じ単位で入力へ
TR154_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD3 の案 A: 回復して姿が変わったすぐあとに、きぜつさせる。入れ方は続行規約・1 項目 1 版。規約 PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1・集合 CS-KYUURA-PLAY-TR154@1・TR154 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR154-SET", "source": TR154_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR154@1（CS-KYUURA-PLAY-TR153@1 の 113 規約のうち、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 をこの規約に入れかえた 113 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR154@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR154-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED", "source": TR154_AGREEMENT_SOURCE,
     "statement": "PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1: ポケモンチェックで「ねむり・マヒ」から回復して相手の対戦ポケモンの姿になり、HP がのっているダメージ以下になった変身のポケモンを、回復のすぐあとに「きぜつ」させてから、次の番を始める。ほかの場面は、PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）で止める箇所のうち、v0.543 の経路と、procedures._recovered_state_stop で回復したポケモンの変身の姿が変わる向き（経路 recovered）。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.545（docs/play-convention-tr155-v0.545.md）: ポケモンチェックの途中で残りHPが「10」になったら、その時点で［ずらかる］をはたらかせる続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD4 の案 A）。この記録は実装と同じ単位で入力へ
TR155_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD4 の案 A: 「10」になった時点ではたらく。残りの悪エネルギー・きのみ・「どく」は、オコリザルがいないので処理しない。入れ方は続行規約・1 項目 1 版。規約 PC-SCRAM-DURING-POKEMON-CHECK@1・集合 CS-KYUURA-PLAY-TR155@1・TR155 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR155-SET", "source": TR155_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR155@1（CS-KYUURA-PLAY-TR154@1 の 113 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR155@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR155-SCRAM-DURING-POKEMON-CHECK", "source": TR155_AGREEMENT_SOURCE,
     "statement": "PC-SCRAM-DURING-POKEMON-CHECK@1: ポケモンチェックの 1 の「指示されたこと」（悪エネルギーの効果・くろこげマーカーのダメージ・きのみ）と 2 の「どく」を 1 つ処理するごとに、残りHPが「10」になった［ずらかる］をその時点ではたらかせる。もどったポケモンには、残りの処理をしない。",
     "reading": "停止コード UNRESOLVED_SCRAM_TIMING（SC1）の事例 pokemon-check で止める箇所（procedures._pokemon_check_plan）。1 つの処理で 2 匹以上が同時に「10」になる場面・厳密側の停止は active のまま"},
]
# v0.546（docs/play-convention-tr156-v0.546.md）: ［ポイズンミスト］を使ったポケモンの力が消えたら、その効果も終わる続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD6 の案 A）。この記録は実装と同じ単位で入力へ
TR156_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD6 の案 A: 効果も終わる。「どく」のダメージは 10。入れ方は続行規約・1 項目 1 版。規約 PC-POISON-MIST-POWER-LOST@1・集合 CS-KYUURA-PLAY-TR156@1・TR156 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR156-SET", "source": TR156_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR156@1（CS-KYUURA-PLAY-TR155@1 の 114 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR156@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR156-POISON-MIST-POWER-LOST", "source": TR156_AGREEMENT_SOURCE,
     "statement": "PC-POISON-MIST-POWER-LOST@1: ［ポイズンミスト］を使ったポケモン（記録の発生源の場の番号）が場にいるまま、その特殊能力が消えたら、その発生源の記録の効果は終わる（そのあとのポケモンチェックで当てはめない）。",
     "reading": "停止コード UNRESOLVED_POISON_MIST_SOURCE（PO3）の事例 power-lost で止める箇所（effects.poison_check_amount）。厳密側の停止は active のまま"},
]
# v0.547（docs/play-convention-tr157-v0.547.md）: ［へんしん］のメタモンは、やさしいカイリューの姿にもなり、写した［きせきのかぜ］も書いてあるとおりはたらく続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD8 の案 A）。この記録は実装と同じ単位で入力へ
TR157_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD8 の案 A: 書いてあるとおりはたらく。カイリューの［きせきのかぜ］も同時にはたらいているので、2 つあっても効果は 1 つのときと同じになる。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-POWERS-WIND-WORKS@1・集合 CS-KYUURA-PLAY-TR157@1・TR157 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR157-SET", "source": TR157_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR157@1（CS-KYUURA-PLAY-TR156@1 の 115 規約のうち、PC-COPIED-POWERS-SCARE-WORKS@1 をこの規約に入れかえた 115 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR157@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR157-COPIED-POWERS-WIND-WORKS", "source": TR157_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-POWERS-WIND-WORKS@1: ［へんしん］のメタモンの相手の対戦ポケモンが［きせきのかぜ］を持つカードのとき、そのカードと同じカードとしてあつかい、写した［きせきのかぜ］も、書いてあるとおりはたらく。ほかの場面は、PC-COPIED-POWERS-SCARE-WORKS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）で止める箇所（effects.copied_form_problems）のうち、v0.428 の経路と、［きせきのかぜ］（経路 copied_miraculous_wind）。ほかの力・循環・厳密側の停止は active のまま"},
]
# v0.548（docs/play-convention-tr158-v0.548.md）: うらのカードについた悪エネルギーは、ポケモンチェックでおもてにしてから処理する続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD2 の案 A）。この記録は実装と同じ単位で入力へ
TR158_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD2 の案 A: おもてにしてから、そのカードで判断する。入れ方は続行規約・1 項目 1 版。規約 PC-FACE-DOWN-DARKNESS-REVEALED@1・集合 CS-KYUURA-PLAY-TR158@1・TR158 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR158-SET", "source": TR158_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR158@1（CS-KYUURA-PLAY-TR157@1 の 115 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR158@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR158-FACE-DOWN-DARKNESS-REVEALED", "source": TR158_AGREEMENT_SOURCE,
     "statement": "PC-FACE-DOWN-DARKNESS-REVEALED@1: マチスの秘策でうらにしてベンチに出したカードに、ポケモンチェックのたびの効果のある悪エネルギーがついているとき、ポケモンチェックの始めにそのカードをおもてにし（「たねポケモン」でなければ、ついているカードごとトラッシュする）、おもてのカードで「悪」「わるい」ポケモンかを判断する。",
     "reading": "停止コード UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY（FD1）で止める場面のうち、ポケモンチェックの悪エネルギー（effects.darkness_exempt）。ほかの項目を読む場面・厳密側の停止は active のまま"},
]
# v0.549（docs/play-convention-tr159-v0.549.md）: 「ぶきみなとおぼえ」で手札から出させられたアンノーンの、場に出した時の特殊能力を、持ち主が使える続行規約の採用（2026-12-28 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD5 の案 A）。この記録は実装と同じ単位で入力へ
TR159_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-28",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD5 の案 A: 出したすぐあと、入れ替える前に、そのポケモンの持ち主が使うかを決める。入れ方は続行規約・1 項目 1 版。規約 PC-ATTACK-HAND-BENCH-REACTIONS@1・集合 CS-KYUURA-PLAY-TR159@1・TR159 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR159-SET", "source": TR159_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR159@1（CS-KYUURA-PLAY-TR158@1 の 116 規約のうち、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 をこの規約に入れかえた 116 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR159@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR159-ATTACK-HAND-BENCH-REACTIONS", "source": TR159_AGREEMENT_SOURCE,
     "statement": "PC-ATTACK-HAND-BENCH-REACTIONS@1: ワザの効果で相手の手札からベンチに出したポケモンが「手札から場に出したとき」に使える特殊能力を持つなら、出したすぐあと、対戦ポケモンと入れ替える前に、そのポケモンの持ち主が使うかを決める。ほかの場面は、PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1 と同じ。",
     "reading": "停止コード UNRESOLVED_ATTACK_HAND_BENCH_REACTION（HB1）で止める箇所のうち、v0.473 の場面と、programs.OpponentHandToBenchThenSwitch（経路 entry_power）。ほかの場面・厳密側の停止は active のまま"},
]
# v0.556（docs/play-convention-tr160-v0.556.md）: ［へんしん］のメタモンは、「きぜつ」したとき、写した「ふしちょう」を使える続行規約の採用（2026-12-29 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD9 の案 A）。この記録は実装と同じ単位で入力へ
TR160_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-29",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD9 の案 A: 使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。入れ方は続行規約・1 項目 1 版。規約 PC-COPIED-POWERS-REBIRTH-USABLE@1・集合 CS-KYUURA-PLAY-TR160@1・TR160 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR160-SET", "source": TR160_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR160@1（CS-KYUURA-PLAY-TR159@1 の 116 規約のうち、PC-COPIED-POWERS-WIND-WORKS@1 をこの規約に入れかえた 116 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR160@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR160-COPIED-POWERS-REBIRTH-USABLE", "source": TR160_AGREEMENT_SOURCE,
     "statement": "PC-COPIED-POWERS-REBIRTH-USABLE@1: ［へんしん］のメタモンが、「きぜつ」したときに使える特殊能力（「ふしちょう」）を持つカードの姿で「きぜつ」したとき、その特殊能力を使える。使えるかは、「きぜつ」するときの姿と状態で決める。使うと、このメタモンのカードをトラッシュから手札に加える。ほかの場面は、PC-COPIED-POWERS-WIND-WORKS@1 と同じ。",
     "reading": "停止コード UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）で止める箇所のうち、v0.547 の経路と、「ふしちょう」（経路 copied_rebirth。resolution.kernel.capture_post_knockout）。［すごいへんしん］・ほかの力・循環・厳密側の停止は active のまま"},
]
# v0.557（docs/play-convention-tr161-v0.557.md）: ［すごいへんしん］のメタモンも、「きぜつ」したとき、写した「ふしちょう」を使える続行規約の採用（2026-12-29 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD10 の案 A）。この記録は実装と同じ単位で入力へ
TR161_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-29",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD10 の案 A: 使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。入れ方は続行規約・1 項目 1 版。規約 PC-SUPER-COPIED-REBIRTH-USABLE@1・集合 CS-KYUURA-PLAY-TR161@1・TR161 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR161-SET", "source": TR161_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR161@1（CS-KYUURA-PLAY-TR160@1 の 116 規約のうち、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 をこの規約に入れかえた 116 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR161@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR161-SUPER-COPIED-REBIRTH-USABLE", "source": TR161_AGREEMENT_SOURCE,
     "statement": "PC-SUPER-COPIED-REBIRTH-USABLE@1: ［すごいへんしん］のメタモンが、「きぜつ」したときに使える特殊能力（「ふしちょう」）を持つカードの姿で「きぜつ」したとき、その特殊能力を使える。使えるかは、「きぜつ」するときの姿と状態で決める。使うと、このメタモンのカードをトラッシュから手札に加える。ほかの場面は、PC-COPIED-CHANGING-POWERS-NOT-USABLE@1 と同じ。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）で止める箇所のうち、v0.415 の経路と、「ふしちょう」（経路 copied_super_rebirth。resolution.kernel.capture_post_knockout）。ほかの力・厳密側の停止は active のまま"},
]
# v0.564（docs/play-convention-tr162-v0.564.md）: 錯乱ジムなどを通して使ったエネルギー回収・超エネルギー回収でも、0 枚を選べる続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE3 の案 A）。この記録は実装と同じ単位で入力へ
TR162_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE3 の案 A: どの使い方でも、0 枚を選べる。使うためにトラッシュしたカードはもどさない。入れ方は続行規約・1 項目 1 版。規約 PC-UP-TO-ZERO-CHOICE-ANY-USE@1・集合 CS-KYUURA-PLAY-TR162@1・TR162 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR162-SET", "source": TR162_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR162@1（CS-KYUURA-PLAY-TR161@1 の 116 規約のうち、PC-ENERGY-RETRIEVAL-ZERO@1 と PC-UP-TO-ZERO-CHOICE@1 をこの規約に入れかえた 115 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR162@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR162-UP-TO-ZERO-CHOICE-ANY-USE", "source": TR162_AGREEMENT_SOURCE,
     "statement": "PC-UP-TO-ZERO-CHOICE-ANY-USE@1: エネルギー回収・超エネルギー回収の基本エネルギーカードの選択で、選べるカードがあっても 0 枚を選べる。手札からふつうに使ったときも、錯乱ジム・［ちえくらべ］・ナツメのサイキックコントロールを通して使ったときも同じ。0 枚を選んだら、手札に加えずに使い終える（使うためにトラッシュしたカードはもどさない）。ほかの「最大 N」「好きなだけ」の場面は、PC-UP-TO-ZERO-CHOICE@1 と同じ。",
     "reading": "停止コード UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE（ER9）・UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE（SR2）の、手札からの通常の使用のほかの経路（retrieval_any_use）と、前の 2 つの規約の場面。厳密側の停止は active のまま"},
]
# v0.565（docs/play-convention-tr163-v0.565.md）: ［でんせつのからだ］のポケモンに、お上品攻撃やマチスなど、残りのトレーナーも使える続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE1 の案 A）。この記録は実装と同じ単位で入力へ
TR163_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE1 の案 A: 選べて使える。トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。入れ方は続行規約・1 項目 1 版。規約 PC-LEGEND-BODY-TRAINER-TARGET-ALL@1・集合 CS-KYUURA-PLAY-TR163@1・TR163 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR163-SET", "source": TR163_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR163@1（CS-KYUURA-PLAY-TR162@1 の 115 規約のうち、PC-LEGEND-BODY-TRAINER-TARGET@1 をこの規約に入れかえた 115 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR163@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR163-LEGEND-BODY-TRAINER-TARGET-ALL", "source": TR163_AGREEMENT_SOURCE,
     "statement": "PC-LEGEND-BODY-TRAINER-TARGET-ALL@1: ［でんせつのからだ］で「トレーナーカード」の効果を受けないバトル場のポケモンに関わるトレーナーは、選べて使える。トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。コインは投げ、ほかのポケモンの分はふつうに処理する。",
     "reading": "停止コード UNRESOLVED_LEGEND_BODY_TRAINER_TARGET（LB1）で止める箇所のうち、v0.260 の型と、効果の登録に経路の印がある型。印のない型・厳密側の停止は active のまま"},
]
# v0.566（docs/play-convention-tr164-v0.566.md）: おもてのカードがある山札を見てもどすとき、おもて・うらを変えない続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE2 の案 A）。この記録は実装と同じ単位で入力へ
TR164_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE2 の案 A: おもてのカードはおもてのまま、うらのカードはうらのままもどす。並べ替えても、それぞれの向きは変えない。入れ方は続行規約・1 項目 1 版。規約 PC-FACE-UP-DECK-LOOK-KEEPS-FACING@1・集合 CS-KYUURA-PLAY-TR164@1・TR164 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR164-SET", "source": TR164_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR164@1（CS-KYUURA-PLAY-TR163@1 の 115 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR164@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR164-FACE-UP-DECK-LOOK-KEEPS-FACING", "source": TR164_AGREEMENT_SOURCE,
     "statement": "PC-FACE-UP-DECK-LOOK-KEEPS-FACING@1: 「フラッシュ」でおもてにしたカードがある山札の上を見て、山札にもどす・並べ替えるとき、おもてのカードはおもてのまま、うらのカードはうらのままもどす。並べ替えても、それぞれのカードの向きは変えない。",
     "reading": "停止コード UNRESOLVED_FACE_UP_DECK_LOOK_RETURN（FU5）で止める場面のすべて。FU2・FU6・厳密側の停止は active のまま"},
]
# v0.567（docs/play-convention-tr165-v0.567.md）: 「たたきつけろ!挑戦状」で、おもてになっている山札のカードも選べる続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE8 の案 A）。この記録は実装と同じ単位で入力へ
TR165_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE8 の案 A: 選んだカードは、うらにして置く。お互いが出し終わったら、おもてにする。入れ方は続行規約・1 項目 1 版。規約 PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN@1・集合 CS-KYUURA-PLAY-TR165@1・TR165 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR165-SET", "source": TR165_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR165@1（CS-KYUURA-PLAY-TR164@1 の 116 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR165@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR165-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN", "source": TR165_AGREEMENT_SOURCE,
     "statement": "PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN@1: 「フラッシュ」でおもてにした山札のカードを、「たたきつけろ!挑戦状」で選び出したら、お互いが出し終わるまで、うらにして置く。どのカードを選んだかは、相手に見せない。",
     "reading": "停止コード UNRESOLVED_FACE_UP_DECK_MOVE（FU6）で止める場面のうち、うらにしてベンチに出すカード（経路 face_down_bench）。サイドなどへ移す場面・厳密側の停止は active のまま"},
]
# v0.568（docs/play-convention-tr166-v0.568.md）: 自分の場のレインボーエネルギーを、控えのカードを選ぶワザや特殊能力でも「○」エネルギーカードとして数え、選べる続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE4 の案 A）。この記録は実装と同じ単位で入力へ
TR166_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE4 の案 A: 自分の場についているレインボーエネルギーは、「○」エネルギーカードとして数え、選べる。［いなびかり］は、手札のカードの種類を見るので、はたらかない。入れ方は続行規約・1 項目 1 版。規約 PC-RAINBOW-AS-TYPED-OWN-FIELD@1・集合 CS-KYUURA-PLAY-TR166@1・TR166 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR166-SET", "source": TR166_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR166@1（CS-KYUURA-PLAY-TR165@1 の 117 規約のうち、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 をこの規約に入れかえた 117 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR166@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR166-RAINBOW-AS-TYPED-OWN-FIELD", "source": TR166_AGREEMENT_SOURCE,
     "statement": "PC-RAINBOW-AS-TYPED-OWN-FIELD@1: ワザ・特殊能力の説明が、自分の場のポケモンについている「○」エネルギーカードを数える・選ぶとき、「どの色の基本エネルギーカードとして使ってもよい」レインボーエネルギーも、「○」エネルギーカード 1 枚として数え、選べる。「手札から「○」エネルギーカードをつけたとき」にはたらく特殊能力は、レインボーエネルギーをつけてもはたらかない。ほかの場面は、PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1 と同じ。",
     "reading": "停止コード UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）で止める箇所のうち、v0.429 の経路と、own_bench_cards・power_field_cards・max_hp_cards・attach_from_hand。ほかの箇所・厳密側の停止は active のまま"},
]
# v0.569（docs/play-convention-tr167-v0.569.md）: 失敗することがあるワザ「かまいたち」でも、クチバシティジムのコインを投げられる続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE7 の案 A）。この記録は実装と同じ単位で入力へ
TR167_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE7 の案 A: ジムのコインを先に、「かまいたち」のコインをあとに投げる。ワザが失敗したら、「+10」も自分への 10 ダメージもない。入れ方は続行規約・1 項目 1 版。規約 PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1・集合 CS-KYUURA-PLAY-TR167@1・TR167 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR167-SET", "source": TR167_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR167@1（CS-KYUURA-PLAY-TR166@1 の 117 規約のうち、PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1 をこの規約に入れかえた 117 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR167@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR167-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT", "source": TR167_AGREEMENT_SOURCE,
     "statement": "PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1: クチバシティジムのコインは、ベイビィポケモンのルールのコイン・ワザを失敗させる効果のコイン（p.309 の手順 4）・こんらんのコイン（手順 5）のあと、ワザの説明の処理の前に投げる。前のコインでワザが失敗したら、投げない。ワザの説明でワザが失敗したら、「+10」も自分への 10 ダメージもない。",
     "reading": "停止コード UNRESOLVED_VERMILION_GYM_ATTACK_ORDER（VM1）で止める場面のうち、v0.443 の場面と、ワザの説明が失敗を決めるワザ（経路 attack_text_failure）。［はんこう］のある場面・厳密側の停止は active のまま"},
]
# v0.570（docs/play-convention-tr168-v0.570.md）: 1 匹のポケモンに「ダメージを受けたとき」の効果が 2 つあるときも、持ち主が順番を選ぶ続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE5 の案 A）。この記録は実装と同じ単位で入力へ
TR168_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE5 の案 A: 持ち主が順番を選ぶ。入れ方は続行規約・1 項目 1 版。規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1・集合 CS-KYUURA-PLAY-TR168@1・TR168 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR168-SET", "source": TR168_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR168@1（CS-KYUURA-PLAY-TR167@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1 をこの規約に入れかえた 117 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR168@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR168-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON", "source": TR168_AGREEMENT_SOURCE,
     "statement": "PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1: 1 つのワザのダメージ、または返すダメージの要素のあとに、2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主のプレイヤーが、処理する順番を選ぶ。1 匹のポケモンに違う効果が 2 つ以上あるときも同じ。先に処理した効果で、ポケモンが場をはなれたら、そのポケモンの残りの効果ははたらかない。",
     "reading": "停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）で止める箇所のうち、v0.368 の場面と、1 匹に違う効果が 2 つ以上ある場面（経路 same_pokemon_effects。kernel.deferred_order_lookup）。同じ効果が 2 回はたらく場面・厳密側の停止は active のまま"},
]
# v0.571（docs/play-convention-tr169-v0.571.md）: 1 つのワザで 2 回ダメージを受けたら、「ダメージを受けたとき」の効果は受けるたびにはたらく続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE6 の案 A）。この記録は実装と同じ単位で入力へ
TR169_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE6 の案 A: 受けるたびに 1 回ずつはたらく。「カウンター」「こうらがえし」は、そのとき受けたダメージで決める。「はんげきのツメ」は、トラッシュしたら終わる。入れ方は続行規約・1 項目 1 版。規約 PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1・集合 CS-KYUURA-PLAY-TR169@1・TR169 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR169-SET", "source": TR169_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR169@1（CS-KYUURA-PLAY-TR168@1 の 117 規約のうち、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 をこの規約に入れかえた 117 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR169@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR169-DAMAGE-TRIGGERS-EACH-DAMAGE", "source": TR169_AGREEMENT_SOURCE,
     "statement": "PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1: 同じポケモンが 1 つのワザの 2 つのダメージを受け、「ダメージを受けたとき」の効果を持つとき、その効果は、受けるたびに 1 回ずつ、受けた順にはたらく。受けたダメージで決まる効果は、そのとき受けたダメージで決める。先の 1 回で効果がなくなったら（「はんげきのツメ」をトラッシュした）、残りははたらかない。ほかの場面は、PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1 と同じ。",
     "reading": "停止コード UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）で止める箇所のうち、v0.570 の場面と、1 匹の同じ効果が 2 回以上はたらく場面（経路 each_damage）。厳密側の停止は active のまま"},
]
# v0.572（docs/play-convention-tr170-v0.572.md）: 「まきちらせ!ベトベトガス」で力が消えたら、［すごいへんしん］はメタモンにもどる続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE10 の案 A）。この記録は実装と同じ単位で入力へ
TR170_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE10 の案 A: メタモンにもどる。効果が終わっても、自動では変身しない。入れ方は続行規約・1 項目 1 版。規約 PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM@1・集合 CS-KYUURA-PLAY-TR170@1・TR170 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR170-SET", "source": TR170_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR170@1（CS-KYUURA-PLAY-TR169@1 の 117 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR170@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR170-GOOP-GAS-REVERTS-SUPER-TRANSFORM", "source": TR170_AGREEMENT_SOURCE,
     "statement": "PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM@1: ［すごいへんしん］で変身しているメタモンの力を「まきちらせ!ベトベトガス」が消したら、メタモンにもどる。ベトベトガスの効果が終わっても、自動では変身しない。",
     "reading": "停止コード UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM（SV4）で止める箇所のうち、「まきちらせ!ベトベトガス」が力を消した場面（経路 goop_gas）。写した力で循環する場面・ほかの効果・厳密側の停止は active のまま"},
]
# v0.573（docs/play-convention-tr171-v0.573.md）: 「オールクリア」は、ポケモンにかかっている効果だけを消す続行規約の採用（2026-12-30 の利用者の決定。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE9 の案 A）。この記録は実装と同じ単位で入力へ
TR171_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE9 の案 A: ポケモンにかかっている効果（［へんしょく］で変わった色をふくむ）は消える。プレイヤーや場の全体に続いている効果は残る。入れ方は続行規約・1 項目 1 版。規約 PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY@1・集合 CS-KYUURA-PLAY-TR171@1・TR171 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR171-SET", "source": TR171_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR171@1（CS-KYUURA-PLAY-TR170@1 の 118 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR171@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR171-ALL-CLEAR-POKEMON-EFFECTS-ONLY", "source": TR171_AGREEMENT_SOURCE,
     "statement": "PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY@1: ポリゴンの「オールクリア」の「おたがいの場にいるポケモン全員を…「その他の効果」から、すべて回復させる」は、ポケモンにかかっている効果（［へんしょく］で変わった色をふくむ）を消し、プレイヤーや場の全体に続いている効果（「まきちらせ!ベトベトガス」「見えない壁」「ふしぎなガス」「やみのはどう」など）は残す。",
     "reading": "停止コード UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS（ZC1）で止める箇所の全部。化石のカード（ZC3）・ワザを持たなくなる場面（ZC2）・厳密側の停止は active のまま"},
]
# v0.577（docs/play-convention-tr172-v0.577.md）: ［エネエネ］のつける先のうらのカードがトラッシュしても、マルマインはきぜつする続行規約の採用（2026-12-30 の利用者の決定。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の［エネエネ］、提案のとおり）。この記録は実装と同じ単位で入力へ
TR172_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の［エネエネ］、提案のとおり: うらのカードをトラッシュし、マルマインもきぜつして、エネルギーはどこにもつかない。入れ方は続行規約・1 項目 1 版。規約 PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1・集合 CS-KYUURA-PLAY-TR172@1・TR172 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR172-SET", "source": TR172_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR172@1（CS-KYUURA-PLAY-TR171@1 の 119 規約 + 1）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR172@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR172-BUZZAP-LOST-TARGET-KNOCKED-OUT", "source": TR172_AGREEMENT_SOURCE,
     "statement": "PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1: ［エネエネ］でつける先に選んだ自分のうらのカード（マチスの秘策）が、「たねポケモン」でなくトラッシュしたら、マルマインも「きぜつ」し、エネルギーはどこにもつかない。",
     "reading": "停止コード UNSUPPORTED_SECRET_PLAN_LOST_TARGET で止める箇所のうち、［エネエネ］のつける先の決定（経路 buzzap_target）。ほかの効果・厳密側の停止は active のまま"},
]
# v0.578（docs/play-convention-tr173-v0.578.md）: うらのカードごとトラッシュしたエネルギーでは、「超エネルギーリムーブ」の条件を満たさない続行規約の採用（2026-12-30 の利用者の決定。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の「超エネルギーリムーブ」、提案のとおり）。この記録は実装と同じ単位で入力へ
TR173_AGREEMENT_SOURCE = {"by": "user", "on": "2026-12-30",
                         "where": "本会話の利用者の決定（v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章の「超エネルギーリムーブ」、提案のとおり: うらのカードごとトラッシュするので「はがしてすてる」を満たさず、相手のエネルギーははがせない。入れ方は続行規約・1 項目 1 版。規約 PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1・集合 CS-KYUURA-PLAY-TR173@1・TR173 を明示選択した対戦だけで有効）",
                         "not_recorded_as": "公式の裁定・最新の説明・エラッタ・kyuura の研究上の解決（続行側の集合の規約の採用。厳密側の集合・ほかの未決の場面の判断ではない）"}
CONTINUATION_AGREEMENTS += [
    {"id": "AGR-PLAY-TR173-SET", "source": TR173_AGREEMENT_SOURCE,
     "statement": "続行側として、開発用の部分的な集合 CS-KYUURA-PLAY-TR173@1（CS-KYUURA-PLAY-TR172@1 の 120 規約のうち、PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 をこの規約に入れかえた 120 規約）を登録する。完成したプレイ用とは表示しない。",
     "reading": "conventions.SETS の CS-KYUURA-PLAY-TR173@1（usage development・completeness halts_at_undecided）。これまでの集合は同じ ID・版・中身のまま。既定の集合は変えない"},
    {"id": "AGR-PLAY-TR173-BUZZAP-AND-REMOVAL-COST-LOST-TARGET", "source": TR173_AGREEMENT_SOURCE,
     "statement": "PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1: 「超エネルギーリムーブ」で、「たねポケモン」でない自分のうらのカード（マチスの秘策）についているエネルギーカードを選んだら、うらのカードごとトラッシュするので「はがしてすてることによって」を満たさず、相手のエネルギーカードははがせない。［エネエネ］のつける先の場面は、PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1 と同じ。",
     "reading": "停止コード UNSUPPORTED_SECRET_PLAN_LOST_TARGET で止める箇所のうち、「超エネルギーリムーブ」の条件の決定（経路 energy_removal_cost）。厳密側の停止は active のまま"},
]
AGREED_CONVENTION_STATUS ="user_agreed"  # 規約（conventions）だけが使える。合意 AGR-MODE-BASELINE-USER で基礎集合に入れた利用者指定。続行規約の採用ではない
MODE_DEFINITIONS_HISTORY = {
    "STRICT-A": "厳密モードの定義としては採用しない（過去の検討案。AGR-MODE-STRICT・AGR-MODE-BASELINE-USER と合わない）。研究・照合の用途の集合として別に作るかは決めていない",
    "STRICT-B": "AGR-MODE-STRICT・AGR-MODE-BASELINE-USER に置きかえた。STRICT-B が含めていたエンジンの簡略化・実装上の仮定を基礎集合に入れるかは未決（DEC-BASELINE-NONUSER）",
    "families_strict_columns": "族の strict の 2 列（STRICT-A・STRICT-B）は分類の時点の案のまま残す。合意後の厳密モードは、未決の裁定に当たったら止める（今の止め方。STRICT-B の列と同じ動き）",
    "play_at_classification": PLAY_DEFINITION,
}

# 判断事項の置き場所（見出し ``### <ID>`` が置き場所の文書にちょうど 1 つある。--check が確かめる）。DEC-STRICT-DEFINITION は合意で決まった（履歴として元の文書に残す）
STOP_DECISIONS_DOC = "docs/stop-policy-decisions.md"
RULESET_DECISIONS_DOC = "docs/ruleset-mode-decisions.md"
RULESET_DESIGN_DOC = ROOT / "docs" / "ruleset-mode-design.md"
RULESET_DECISIONS = [
    "DEC-RULESET-IDENTITY", "DEC-RULESET-VERSIONING", "DEC-CONVENTION-GRANULARITY", "DEC-CONVENTION-CONFLICTS", "DEC-MODE-CHANGE-DURING-GAME", "DEC-LEGACY-STATES",
    "DEC-PLAY-CONFIG-INCOMPLETE-START", "DEC-PLAY-DEBUG-PARTIAL", "DEC-BASELINE-NONUSER", "DEC-BASELINE-CENSUS", "DEC-CARD-DATA-CORRECTIONS", "DEC-RESUME-WITH-OTHER-RULESET",
    "DEC-EXISTING-USER-SPECS",
]
DECISION_STATUS = {
    "DEC-STRICT-DEFINITION": {"status": "agreed", "agreements": ["AGR-MODE-STRICT", "AGR-MODE-PLAY", "AGR-MODE-BASELINE-USER"],
                              "note": "STRICT-A は厳密モードの定義として採用しない（過去の検討案）。STRICT-B は合意済みの定義に置きかえた"},
    "DEC-RULESET-IDENTITY": {"status": "agreed", "agreements": ["AGR-RULESET-IDENTITY", "AGR-RULESET-IMMUTABLE"],
                             "note": "v0.142（2026-11-04）に承認。推奨案 D（ID・版・含む規約・照合値）と同じ。綴り・正規化は docs/ruleset-foundation-v0.142.md 4 章"},
    "DEC-RULESET-VERSIONING": {"status": "agreed", "agreements": ["AGR-RULESET-VERSIONING"], "note": "v0.142（2026-11-04）に承認。推奨案（意味で分ける）と同じ"},
    "DEC-MODE-CHANGE-DURING-GAME": {"status": "agreed", "agreements": ["AGR-RULESET-NO-MIDGAME-CHANGE", "AGR-RULESET-SUDDEN-DEATH"],
                                    "note": "v0.142（2026-11-04）に承認。推奨案（変えられない・延長戦は引き継ぐ）と同じ。別の集合での再開は DEC-RESUME-WITH-OTHER-RULESET（未決）"},
    "DEC-LEGACY-STATES": {"status": "agreed", "agreements": ["AGR-RULESET-LEGACY"],
                          "note": ("v0.142（2026-11-04）に承認。分類・設計の時点の推奨案（作成した版が分かる場合だけ、その版の集合に対応付ける）とは違い、旧来の固定集合として扱う。"
                                   "作成した版は推測せず、扱える条件を満たさない状態は拒否する")},
    "DEC-PLAY-DEBUG-PARTIAL": {"status": "partly_agreed", "agreements": ["AGR-RULESET-DEVELOPMENT", "AGR-PLAY-S2A-SET"],
                               "note": ("v0.142: 規約がそろわない構成を開発用として区別することは承認。開発用の集合を実際に設けるか・どの規約を入れるかは未決（この版に開発用の集合はない）。"
                                        "v0.143: 開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1（S2a の 5 規約）を登録した。ほかの開発用の構成は未決")},
    "DEC-PLAY-CONFIG-INCOMPLETE-START": {"status": "partly_agreed", "agreements": ["AGR-RULESET-DEVELOPMENT", "AGR-PLAY-S2A-SET"],
                                         "note": ("v0.142: 規約がそろわない構成を通常のプレイ用として完成扱いにしないことは承認。そうした構成で対戦を始められるか・止まったときの表示は未決。"
                                                  "v0.143: 開発用の集合 CS-KYUURA-PLAY-S2A@1 で対戦を始める（利用者の採用の指示）。止まったときの表示は今の停止と同じ（停止コード）。通常のプレイ用の構成の扱いは未決")},
    "DEC-MULLIGAN-COMPENSATION": {"status": "partly_agreed", "agreements": ["AGR-PLAY-S2A-MULLIGAN-COUNT"],
                                  "note": "v0.143: 続行側の集合 CS-KYUURA-PLAY-S2A@1 の規約 PC-SETUP-MULLIGAN-COUNT@1 として採用。厳密側（今の挙動の集合）は今のまま止める。研究上の未解決は未解決のまま"},
    "DEC-PLAY-AS-POKEMON": {"status": "partly_agreed", "agreements": ["AGR-PLAY-S2A-PLAY-AS-POKEMON"],
                            "note": "v0.143: PF1（準備）だけを続行側の規約 PC-SETUP-PLAY-AS-POKEMON@1 として採用。PF2（にげる）・PF3（育て屋）・MG2（ちえくらべ）・厳密側は未決のまま"},
    "DEC-SLEEP-COIN-ORDER": {"status": "partly_agreed", "agreements": ["AGR-PLAY-S2A-SIDE-ORDER"],
                             "note": "v0.143: 続行側の規約 PC-CHECK-SIDE-ORDER@1（番を終えたプレイヤーから）として採用。厳密側は今のまま止める"},
    "DEC-STATED-COUNT-SHORT": {"status": "partly_agreed", "agreements": ["AGR-PLAY-S2A-COIN-COUNT-SHORT", "AGR-PLAY-TR9-DISCARD-DECK-SHORT",
                                                                         "AGR-PLAY-TR10-STATED-CARDS-SHORT", "AGR-PLAY-TR56-ARRANGE-DECK-TOP-SHORT", "AGR-PLAY-TR70-ATTACK-DECK-TOP-SHORT"],
                               "note": ("v0.143: DU1・TW1 だけを続行側の規約 PC-COIN-COUNT-SHORT@1（あるだけ）として採用。ほかのコード・使う前に決まる不足・厳密側は未決のまま。"
                                        "v0.256: HC6（山札の上から決まった枚数をトラッシュする効果で山札が足りない）だけを、続行側の集合 CS-KYUURA-PLAY-TR9@1 の規約 "
                                        "PC-DISCARD-DECK-SHORT@1（あるだけ。P-SCS-1 の形）として採用。FC1・族のほかのコード・PC-STATED-COUNT-SHORT の案・厳密側は未決のまま。"
                                        "v0.257: FC1（事例 #public-counts・#deck-contents）を、続行側の集合 CS-KYUURA-PLAY-TR10@1 の規約 PC-STATED-CARDS-SHORT@1（あるだけ。0 のトレーナーは"
                                        "使えない）として採用。族のほかのコード（山札の上から見る・引く効果の不足など）・2 つの案・厳密側は未決のまま。v0.335: UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）のうち、ちょうどの枚数を見て並べかえるワザを、CS-KYUURA-PLAY-TR56@1 の規約 PC-ARRANGE-DECK-TOP-SHORT@1（あるだけ見て並べかえる）として採用。ほかの LT1 のワザ・厳密側は未決のまま。v0.361: UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）のうち、「みずかき」を、CS-KYUURA-PLAY-TR70@1 の規約 PC-ATTACK-DECK-TOP-SHORT@1（あるだけ見る。v0.335 の規約と入れかえ）として採用。「フラッシュサーチ」・厳密側は未決のまま")},
    "DEC-ENERGY-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR15-EXTRA-ENERGY-COLORLESS", "AGR-PLAY-TR37-SHIFT-COLOR-KEEPS", "AGR-PLAY-TR54-RAINBOW-AS-TYPED-OWN-CARD", "AGR-PLAY-TR66-RAINBOW-AS-TYPED-OWN-ENERGY"],
                            "note": ("v0.262: HC4（無色がまざるワザの多いエネルギーの数え方）を、続行側の集合 CS-KYUURA-PLAY-TR15@1 の規約 PC-EXTRA-ENERGY-COLORLESS@1（無色のぶんを"
                                     "ほかの色のエネルギーから先に払ったものとして数える）として採用。v0.286: UNRESOLVED_SHIFT_COLOR_DURATION（VS1）を、CS-KYUURA-PLAY-TR37@1 の規約 "
                                     "PC-SHIFT-COLOR-KEEPS@1（［へんしょく］で変えた色は、場をはなれる・進化する・もう一度変えるまで続く）として採用。ほかのエネルギーの色の読み方・"
                                     "［せんすい］・色マーカーの読み方（CE1・CE2・CM1）・厳密側は未決のまま。v0.333: UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）のうち、ワザを使ったポケモンについているカードを数える・選ぶ経路を、CS-KYUURA-PLAY-TR54@1 の規約 PC-RAINBOW-AS-TYPED-OWN-CARD@1（「○」エネルギーカードとして数える・選べる）として採用。ほかの経路・厳密側は未決のまま。v0.357: UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）のうち、「○」エネルギーの数を数えるワザの経路を、CS-KYUURA-PLAY-TR66@1 の規約 PC-RAINBOW-AS-TYPED-OWN-ENERGY@1（v0.333 の規約と入れかえ）として採用。ほかの箇所・厳密側は未決のまま")},
    "DEC-COPY-SCOPE": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR28-TRANSFORM-ENERGY-ANY-COLOR", "AGR-PLAY-TR33-COPIED-SELF-ATTACK-LOCK-HELD", "AGR-PLAY-TR51-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", "AGR-PLAY-TR52-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", "AGR-PLAY-TR69-COPIED-RETURN-WITHOUT-CARD-FAILS", "AGR-PLAY-TR73-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED", "AGR-PLAY-TR74-COPIED-SHAPESHIFT-NOT-USABLE", "AGR-PLAY-TR76-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN"],
                       "note": ("v0.275: TE1（［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき）のうち、監査の対局で止まった "
                                "2 つの要素を、続行側の集合 CS-KYUURA-PLAY-TR28@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR@1（どの色としても扱う）として採用。TE1 のほかの箇所・"
                                "特殊エネルギーがついているとき（TE2）・写す範囲のほかの問い・厳密側は未決のまま。"
                                "v0.282: 写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」（UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の 1 つの経路）を、"
                                "続行側の集合 CS-KYUURA-PLAY-TR33@1 の規約 PC-COPIED-SELF-ATTACK-LOCK-HELD@1（写したポケモンが持ち、その番は同じワザを写せない）として採用。"
                                "使えなくなるのが別のワザの場面・ほかの未対応の要素・厳密側は未決のまま。v0.330: TE1 のうち、必要なエネルギーに無色がまじるワザの多いエネルギーを数える要素を、CS-KYUURA-PLAY-TR51@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1（v0.275 の規約と入れかえ）として採用。TE1 のほかの箇所・厳密側は未決のまま。v0.331: OM1 のうち、どく・「にげる」の禁止・手順 4 のコインの効果を受けた場面を、CS-KYUURA-PLAY-TR52@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1（v0.278 の規約と入れかえ）として採用。ほかの続く効果・厳密側は未決のまま。v0.360: UNRESOLVED_COPIED_ATTACK（HC9）のうち、写したワザで手札にもどすエネルギーカードがない場面を、CS-KYUURA-PLAY-TR69@1 の規約 PC-COPIED-RETURN-WITHOUT-CARD-FAILS@1（ワザは失敗する）として採用。ほかの場面・厳密側は未決のまま。v0.364: UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS（MM2）のうち、「…の時だけ、使える」の条件だけのワザを、CS-KYUURA-PLAY-TR73@1 の規約 PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1（条件を求めない。v0.266 の規約と入れかえ）として採用。条件が処理もかねるワザ・厳密側は未決のまま。v0.365: UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）のうち、写した「ばける」を、CS-KYUURA-PLAY-TR74@1 の規約 PC-COPIED-SHAPESHIFT-NOT-USABLE@1（姿にはなるが、使えない）として採用。ほかの場面・厳密側は未決のまま。v0.367: OM1 のうち、受けるワザのダメージが増える効果を受けた場面を、CS-KYUURA-PLAY-TR76@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1（v0.331 の規約と入れかえ）として採用。ほかの続く効果・厳密側は未決のまま")},
    "DEC-KNOCKOUT-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-S2A-KO-POINT", "AGR-PLAY-TR14-LEAVE-KNOCKOUT-ORDER",
                                                                        "AGR-PLAY-TR26-TRANSFORM-REVERT-KNOCKOUT-TOGETHER", "AGR-PLAY-TR44-FOCUS-BAND-COIN-AT-HP-ZERO", "AGR-PLAY-TR46-TRANSFORM-CHANGE-KNOCKOUT", "AGR-PLAY-TR53-KO-SURVIVAL-AT-HP-ZERO", "AGR-PLAY-TR60-CHECK-DOUBLE-KNOCKOUT-AT-END", "AGR-PLAY-TR61-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED"],
                              "note": ("v0.143: PK1（ポケモンチェックの 1 と 2 のあいだ）だけを続行側の規約 PC-CHECK-KO-POINT@1 として採用。ほかのきぜつの読み方・厳密側は未決のまま。"
                                       "v0.261: RD9（ワザの効果でバトル場のポケモンをもどすときのきぜつの順番）を、続行側の集合 CS-KYUURA-PLAY-TR14@1 の規約 PC-LEAVE-KNOCKOUT-ORDER@1"
                                       "（きぜつの処理を先に行い、次の番のプレイヤーからバトル場に出す。6 つの型のワザの要素）として採用。ほかのきぜつの読み方・厳密側は未決のまま。"
                                       "v0.273: TK1（変身がもどって HP がダメージ以下になったポケモンのきぜつの時点）のうち、ワザの終わりの解除の箇所を、続行側の集合 "
                                       "CS-KYUURA-PLAY-TR26@1 の規約 PC-TRANSFORM-REVERT-KNOCKOUT-TOGETHER@1（そのワザのきぜつといっしょに判定する）として採用。"
                                       "TK1 のほかの箇所・ほかのきぜつの読み方・厳密側は未決のまま。v0.294: FB1（きあいのハチマキのコインの時点）のうち、HP を変える前に止める 3 つの"
                                       "経路を、続行側の集合 CS-KYUURA-PLAY-TR44@1 の規約 PC-FOCUS-BAND-COIN-AT-HP-ZERO@1（残りHPがなくなった時点で投げる）として採用。FB1 の"
                                       "ダメージカウンターの経路・TW1（［ときわたり］）・ほかのきぜつの読み方・厳密側は未決のまま。v0.323: TK1 のうち、変身のもとが写したワザできぜつする経路と、きぜつのあとの交代で出したポケモンの経路を、CS-KYUURA-PLAY-TR46@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT@1（v0.273 の規約と入れかえ）として採用。TK1 のほかの箇所・厳密側は未決のまま。v0.332: UNRESOLVED_KO_SURVIVAL_TIMING（KS1）のうち、ワザの要素の対象の経路を、CS-KYUURA-PLAY-TR53@1 の規約 PC-KO-SURVIVAL-AT-HP-ZERO@1（残りHPがなくなった時点で「10」にする）として採用。KS1 のほかの経路・KS2・厳密側は未決のまま。v0.351: UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT のうち、悪エネルギーの効果をふくむ場面を、CS-KYUURA-PLAY-TR60@1 の規約 PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1（どくまで終えてから同時のきぜつ）として採用。くろこげマーカー・きのみの場面・厳密側は未決のまま。v0.352: TK1 のうち、トレーナー・宣言する特殊能力の処理の終わりと、ポケモンチェックでの変身のもとのきぜつの経路を、CS-KYUURA-PLAY-TR61@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1（v0.323 の規約と入れかえ）として採用。TK1 のほかの箇所・厳密側は未決のまま")},
    "DEC-DAMAGE-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-PO-AMOUNT-ORDER", "AGR-PLAY-TR16-CONFUSION-DAMAGE-AS-ATTACK",
                                                                      "AGR-PLAY-TR20-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED",
                                                                      "AGR-PLAY-TR30-DISCARDED-ENERGY-BONUS-APPLIES", "AGR-PLAY-TR38-CHOSEN-ACTIVE-EXTRA-DAMAGE", "AGR-PLAY-TR65-MARKED-DEFENDER-DAMAGES-SEPARATE"],
                            "note": ("v0.145: PO1（どくの量を変える効果の順番）だけを続行側の規約 PC-POISON-AMOUNT-ORDER@1 として採用。ほかのダメージの読み方・KA1・厳密側は未決のまま。"
                                     "v0.263: A11（こんらんの 20 ダメージが「ワザによるダメージ」か）を、続行側の集合 CS-KYUURA-PLAY-TR16@1 の規約 PC-CONFUSION-DAMAGE-AS-ATTACK@1"
                                     "（ワザによるダメージとして、ダメージを変える効果を当てはめる）として採用。ほかのダメージの読み方・厳密側は未決のまま。"
                                     "v0.267: JS1（説明が弱点・抵抗力について書いていない控えへのダメージ）を、続行側の集合 CS-KYUURA-PLAY-TR20@1 の規約 "
                                     "PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED@1（弱点・抵抗力を計算しない）として採用。ほかのダメージの読み方・厳密側は未決のまま。"
                                     "v0.277: DK1（ワザの効果でトラッシュする悪エネルギーの「+10」）を、続行側の集合 CS-KYUURA-PLAY-TR30@1 の規約 "
                                     "PC-DISCARDED-ENERGY-BONUS-APPLIES@1（そのワザのダメージに当てはめる）として採用。ほかのダメージの読み方・厳密側は未決のまま。"
                                     "v0.287: SLD1（「いしなだれ」で、目安のダメージを受けた相手の対戦ポケモンを選べるか）を、続行側の集合 CS-KYUURA-PLAY-TR38@1 の規約 "
                                     "PC-CHOSEN-ACTIVE-EXTRA-DAMAGE@1（選べる。別のダメージとして受ける）として採用。ほかのダメージの読み方・厳密側は未決のまま。v0.356: UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS（HR1）を、CS-KYUURA-PLAY-TR65@1 の規約 PC-MARKED-DEFENDER-DAMAGES-SEPARATE@1（別々のダメージとして計算する）として採用。厳密側は未決のまま")},
    "DEC-TEXT-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-PO-MIST-TARGETS", "AGR-PLAY-TR13-LEGEND-BODY-TRAINER-TARGET",
                                                                    "AGR-PLAY-TR17-HYPER-TEXTURE-UNMARKED", "AGR-PLAY-TR18-OPPONENT-POKEMON-COUNTERS-ACTIVE",
                                                                    "AGR-PLAY-TR19-MIRROR-MOVE-ENERGY-NOT-REQUIRED",
                                                                    "AGR-PLAY-TR24-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED",
                                                                    "AGR-PLAY-TR25-SELF-EXCLUDING-POWER-ONE-WORKS",
                                                                    "AGR-PLAY-TR31-MIRROR-MOVE-REFLECT-ONCE", "AGR-PLAY-TR31-MIRROR-MOVE-ATTACK-ONLY",
                                                                    "AGR-PLAY-TR42-NINJA-TRICK-RETURNS-WITH-POKEMON"],
                          "note": ("v0.145: PO2（［ポイズンミスト］の当てはまる相手）だけを続行側の規約 PC-POISON-MIST-TARGETS@1 として採用。ほかの文面の読み方・厳密側は未決のまま。"
                                   "v0.260: LB1（［でんせつのからだ］のポケモンを対象にするトレーナー）を、続行側の集合 CS-KYUURA-PLAY-TR13@1 の規約 "
                                   "PC-LEGEND-BODY-TRAINER-TARGET@1（選べて使える。そのポケモンへの効果だけが起こらない。印のある 7 つの型）として採用。印のない型・LB2・"
                                   "ほかの文面の読み方・厳密側は未決のまま。v0.264: HX1（「ハイパーテクスチャー」で色マーカーののっていないポケモンを選んだとき）を、続行側の集合 "
                                   "CS-KYUURA-PLAY-TR17@1 の規約 PC-HYPER-TEXTURE-UNMARKED@1（何もしない）として採用。ほかの文面の読み方・厳密側は未決のまま。"
                                   "v0.265: CD4（「ヨガのポーズ」の「相手のポケモンにのっているダメージカウンター」）を、続行側の集合 CS-KYUURA-PLAY-TR18@1 の規約 "
                                   "PC-OPPONENT-POKEMON-COUNTERS-ACTIVE@1（相手の対戦ポケモンだけ）として採用。ほかの文面の読み方・厳密側は未決のまま。"
                                   "v0.266: MM2（「オウムがえし」で出すワザのエネルギー・条件）のうちエネルギーの部分を、続行側の集合 CS-KYUURA-PLAY-TR19@1 の規約 "
                                   "PC-MIRROR-MOVE-ENERGY-NOT-REQUIRED@1（必要なエネルギーがついていなくても出せる）として採用。MM2 の条件の部分・ほかの文面の読み方・"
                                   "厳密側は未決のまま。v0.271: PG1（弱点・抵抗力のないポケモンの弱点・抵抗力を「かえる」ワザ）を、続行側の集合 "
                                   "CS-KYUURA-PLAY-TR24@1 の規約 PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED@1（何もしない）として採用。ほかの文面の読み方・厳密側は未決のまま。"
                                   "v0.272: DF1（同じ力が 2 匹以上ではたらきうるとき）のうち［わるいはどう］の箇所を、続行側の集合 CS-KYUURA-PLAY-TR25@1 の規約 "
                                   "PC-SELF-EXCLUDING-POWER-ONE-WORKS@1（1 つだけはたらく）として採用。DF1 のダメージの計算の箇所・ほかの文面の読み方・厳密側は未決のまま。"
                                   "v0.278: OM1（オニスズメの「オウムがえし」で続く効果を与えるとき）のうちねむり・こんらんの場面と、OM2（ワザ以外で受けたものを含むか）を、"
                                   "続行側の集合 CS-KYUURA-PLAY-TR31@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE@1（1 度だけ与え、与えた効果はふつうに続く）・"
                                   "PC-MIRROR-MOVE-ATTACK-ONLY@1（相手のワザで受けたものだけを与える）として採用。OM1 のどく・持続する効果・2 つ以上の特殊状態の場面・"
                                   "ほかの文面の読み方・厳密側は未決のまま。v0.292: NT2（変わり身の術がついたポケモンを、ついているすべてのカードといっしょに山札・手札に"
                                   "もどすとき）を、続行側の集合 CS-KYUURA-PLAY-TR42@1 の規約 PC-NINJA-TRICK-RETURNS-WITH-POKEMON@1（変わり身の術もいっしょにもどす）として採用。"
                                   "ほかの文面の読み方・厳密側は未決のまま")},
    "DEC-FACE-UP-DECK": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR43-FACE-UP-DECK-TAKE-SHOWN"],
                         "note": ("v0.293: FU3（いちばん上として見えないまま、おもてのカードを手札へ移す）を、続行側の集合 CS-KYUURA-PLAY-TR43@1 の規約 "
                                  "PC-FACE-UP-DECK-TAKE-SHOWN@1（移すおもてのカードは相手にも見えるものとして進める）として採用。FU1・FU2・FU4〜FU6・PC-FACE-UP-DECK の案の"
                                  "ほかの部分・厳密側は未決のまま")},
    "DEC-LASTING-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-PO-MIST-SOURCE-LEFT", "AGR-PLAY-TR8-LUCKY-STADIUM-REPLACEMENT", "AGR-PLAY-TR47-FIELD-SUPPRESSION-NEW-POKEMON", "AGR-PLAY-TR57-LEAVE-LOCKED-COIN-FLIPPED", "AGR-PLAY-TR64-MIRACLE-ENERGY-KEPT-UNDER-WIND", "AGR-PLAY-TR72-GOOP-GAS-IN-PLAY-AT-USE"],
                             "note": ("v0.145: PO3 の #source-left（発生源が場をはなれた［ポイズンミスト］の記録）だけを続行側の規約 PC-POISON-MIST-SOURCE-LEFT@1 として採用。#power-lost・"
                                      "ほかの持続する効果の発生源（PC-LASTING-SOURCE-CHANGE の候補）・厳密側は未決のまま。v0.198: RS1 の #lucky-once-stated-replacement（「自分の番ごとに1回」の"
                                      "ラッキースタジアムの別の個体）だけを、続行側の集合 CS-KYUURA-PLAY-TR8@1 の規約（個体で数えて 1 回使える）として採用。RS1 の #other・SX2・FG1・"
                                      "PC-ONCE-PER-TURN-IDENTITY の案・厳密側は未決のまま。v0.324: UNRESOLVED_DARK_WAVE_NEW_POKEMON（DW1）のうち、場に出す・進化させる経路を、CS-KYUURA-PLAY-TR47@1 の規約 PC-FIELD-SUPPRESSION-NEW-POKEMON@1（あとから出た・進化したポケモンの特殊能力も止まる）として採用。退化の経路・GG1・MG1・厳密側は未決のまま。v0.336: UNRESOLVED_LEAVE_LOCK_NO_EFFECT（AL2）のうち、ワザの要素のコインの経路を、CS-KYUURA-PLAY-TR57@1 の規約 PC-LEAVE-LOCKED-COIN-FLIPPED@1（コインは投げ、はなれない）として採用。AL2 のほかの問い・厳密側は未決のまま。v0.355: UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND（MEW1）を、CS-KYUURA-PLAY-TR64@1 の規約 PC-MIRACLE-ENERGY-KEPT-UNDER-WIND@1（トラッシュする効果も消え、場に残る）として採用。厳密側は未決のまま。v0.363: UNRESOLVED_GOOP_GAS_NEW_POKEMON（GG1）のうち、場に出す・進化させる経路を、CS-KYUURA-PLAY-TR72@1 の規約 PC-GOOP-GAS-IN-PLAY-AT-USE@1（使った時に場にいたポケモンだけが止まる。kyuura の card_differences の二次資料の説明に合わせた）として採用。退化・厳密側は未決のまま")},
    "DEC-USE-WITHOUT-EFFECT": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR3-GUST", "AGR-PLAY-TR3-SWITCH", "AGR-PLAY-TR3-POTION",
                                                                          "AGR-PLAY-TR29-ENERGY-DRAIN-NO-ENERGY-COIN"],
                               "note": ("v0.186: GW5・UNRESOLVED_SWITCH_WITHOUT_BENCH・UNRESOLVED_POTION_WITHOUT_DAMAGE の 3 場面だけを、続行側の集合 CS-KYUURA-PLAY-TR3@1 の規約（使えない。"
                                        "P-UWE-1 の形）として採用。ほかのコード（PF-USE-WITHOUT-EFFECT の残り）・PC-USE-WITHOUT-TARGET の案・厳密側は未決のまま。"
                                        "v0.276: DR13（［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき）を、続行側の集合 CS-KYUURA-PLAY-TR29@1 の"
                                        "規約 PC-ENERGY-DRAIN-NO-ENERGY-COIN@1（コインは投げ、結果は使わない）として採用。自動的にはたらく特殊能力の場面で、使える・使えないの"
                                        "形ではない")},
    "DEC-UP-TO-ZERO": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR4-ENERGY-RETRIEVAL-ZERO", "AGR-PLAY-TR6-ENERGY-CONVERSION-ZERO",
                                                                 "AGR-PLAY-TR11-UP-TO-ZERO-CHOICE", "AGR-PLAY-TR12-POWER-ZERO-CARDS"],
                       "note": ("v0.195: UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE（ER9）の 1 場面の、手札からの通常の使用だけを、続行側の集合 CS-KYUURA-PLAY-TR4@1 の規約（0 枚を受理して使い終える。"
                                "P-UTZ-2 の形）として採用。v0.196: UNRESOLVED_RECOVER_ZERO_ENERGY（H4）の 1 場面の、エナジーへんかん自身とゆびをふるの経路だけを、続行側の集合 "
                                "CS-KYUURA-PLAY-TR6@1 の規約（0 枚を受理して自分へのダメージへ進む。P-UTZ-2 の形）として採用。v0.258: 利用者が族の全部で 0 を選べると決めた"
                                "（2026-12-16。決定用の一覧の G1）。そのうち 10 コード（GS1・HC5・HC7・RKB1・HZ1・NG1・PD2・RT1・SR2・UPZ1）を、続行側の集合 CS-KYUURA-PLAY-TR11@1 の"
                                "規約 PC-UP-TO-ZERO-CHOICE@1 として実装。v0.259: 特殊能力の PW3 を、続行側の集合 CS-KYUURA-PLAY-TR12@1 の規約 PC-POWER-ZERO-CARDS@1（場所で分ける）として"
                                "実装。残りは、採用済みの ER9・H4 の規約の経路の外。PC-UP-TO-ZERO の案・厳密側は未決のまま")},
    "DEC-TIMING-READINGS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR32-DARK-PULSE-VOIDED-COIN-FLIPPED", "AGR-PLAY-TR40-ENERGY-REMOVAL-AS-ATTACK-EFFECT",
                                                                      "AGR-PLAY-TR45-TIME-TRAVEL-COIN-AT-HP-ZERO", "AGR-PLAY-TR48-SCRAM-AT-REMAINING-HP", "AGR-PLAY-TR62-PURSUIT-AFTER-SWITCH", "AGR-PLAY-TR63-SCRAM-NOT-ON-POWER-RETURN", "AGR-PLAY-TR68-ENERGY-DRAIN-KNOCKED-OUT-SOURCE", "AGR-PLAY-TR75-SINKHOLE-BENCH-GUARD-AFTER-SWITCH"],
                            "note": ("v0.281: UNRESOLVED_DARK_PULSE_TIMING（DP1）の、ダメージの要素を無効にしたあとの 1 か所を、続行側の集合 CS-KYUURA-PLAY-TR32@1 の規約 "
                                     "PC-DARK-PULSE-VOIDED-COIN-FLIPPED@1（コインを説明どおり投げ、結果は使わない）として採用。DP1 のほかの場面（同じワザの 2 つめのダメージ・"
                                     "自分の場へのダメージ・2 段階までに 0 以下・受けないことになりうる・6 段階の順番・ワザの枠でないダメージ）・ほかの時点の読み方・厳密側は未決のまま。"
                                     "v0.290: UNRESOLVED_DISCARD_ENERGY_TIMING（HC1。「はがしてすてる」・「はがして手札にもどす」の時点）を、CS-KYUURA-PLAY-TR40@1 の規約 "
                                     "PC-ENERGY-REMOVAL-AS-ATTACK-EFFECT@1（はがすのはワザの効果。コインでワザが失敗したら、はがさない）として採用。相手のワザとして使うときの不足の読み・"
                                     "厳密側は未決のまま。v0.295: UNRESOLVED_TIME_TRAVEL_TIMING（TW1）のうち、ワザの要素の対象の経路を、CS-KYUURA-PLAY-TR45@1 の規約 "
                                     "PC-TIME-TRAVEL-COIN-AT-HP-ZERO@1（残りHPがなくなった時点で［ときわたり］のコインを投げる）として採用。TW1 のほかの経路・TW2・厳密側は未決のまま。v0.326: UNRESOLVED_SCRAM_TIMING（SC1）のうち、相手のワザの残りの要素がある経路を、CS-KYUURA-PLAY-TR48@1 の規約 PC-SCRAM-AT-REMAINING-HP@1（残りHPが「10」になった時点ではたらく）として採用。SC1 のほかの経路・厳密側は未決のまま。v0.353: UNRESOLVED_RETREAT_REACTION_TIMING（RR1）のうち、「おいうち」のダメージの場所を、CS-KYUURA-PLAY-TR62@1 の規約 PC-PURSUIT-AFTER-SWITCH@1（入れ替えのあと、ベンチで受ける）として採用。こんらん状態の「にげる」・厳密側は未決のまま。v0.354: UNRESOLVED_SCRAM_POWER_RESTORED（SC2）を、CS-KYUURA-PLAY-TR63@1 の規約 PC-SCRAM-NOT-ON-POWER-RETURN@1（力がもどっても、はたらかない）として採用。厳密側は未決のまま。v0.359: UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT（DR8）を、CS-KYUURA-PLAY-TR68@1 の規約 PC-ENERGY-DRAIN-KNOCKED-OUT-SOURCE@1（説明どおりコインを投げ、トラッシュする）として採用。厳密側は未決のまま。v0.366: UNRESOLVED_SINKHOLE_TIMING（SH1）のうち、［ベンチガード］を使えるかを、CS-KYUURA-PLAY-TR75@1 の規約 PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH@1（入れ替えのあとなので、使える）として採用。こんらん状態の「にげる」・厳密側は未決のまま")},
    "DEC-ORDER-RULE": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR34-TRANSPARENCY-COIN-BOARD-ORDER", "AGR-PLAY-TR35-POST-KNOCKOUT-POWERS-OWNER-ORDER",
                                                       "AGR-PLAY-TR36-DAMAGE-TRIGGERS-OWNER-ORDER", "AGR-PLAY-TR39-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN",
                                                       "AGR-PLAY-TR41-NINJA-TRICK-BEFORE-ATTACK-COINS", "AGR-PLAY-TR50-ATTACK-CHECKS-ONE-COIN-EACH", "AGR-PLAY-TR58-FOCUS-BAND-BEFORE-EXP-ALL", "AGR-PLAY-TR71-TRANSPARENCY-COIN-RECEIVING-ORDER", "AGR-PLAY-TR77-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED"],
                       "note": ("v0.283: UNRESOLVED_TRANSPARENCY_COIN_ORDER（T27）を、続行側の集合 CS-KYUURA-PLAY-TR34@1 の規約 PC-TRANSPARENCY-COIN-BOARD-ORDER@1"
                                "（バトル場 → ベンチの並びの順にコインを投げる。処理の順が並びの順と同じときだけ）として採用。v0.284: UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER（P32）を、"
                                "CS-KYUURA-PLAY-TR35@1 の規約 PC-POST-KNOCKOUT-POWERS-OWNER-ORDER@1（持ち主が順番を選ぶ。同じ持ち主の候補だけ）として採用。v0.285: "
                                "UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）を、CS-KYUURA-PLAY-TR36@1 の規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER@1（持ち主が順番を選ぶ。ワザの枠の"
                                "1 つの窓の、同じ持ち主の効果だけ）として採用。F10 の決定の「両方にあるときは、番のプレイヤーの側から」の場面は、まだ規約にしていない。"
                                "v0.289: UNRESOLVED_ATTACK_CHECK_CONFUSION（AC6。手順 4 の失敗と、こんらんのコイン）を、CS-KYUURA-PLAY-TR39@1 の規約 "
                                "PC-ATTACK-CHECK-FAILED-NO-CONFUSION-COIN@1（手順 4 でワザが失敗したら、こんらんのコインは投げない）として採用。AC13 は止まるまま。"
                                "v0.291: UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER（NT1。変わり身の術の入れ替えと、ワザの要素より先に投げるコイン）を、CS-KYUURA-PLAY-TR41@1 の規約 "
                                "PC-NINJA-TRICK-BEFORE-ATTACK-COINS@1（入れ替えが先。コインはそのあと）として採用。厳密側は未決のまま。v0.329: UNRESOLVED_MULTIPLE_ATTACK_CHECKS（AC13）のうち、ワザで受けた効果だけの場面を、CS-KYUURA-PLAY-TR50@1 の規約 PC-ATTACK-CHECKS-ONE-COIN-EACH@1（効果ごとに 1 枚ずつ、受けた順）として採用。［はんこう］と重なる場面・厳密側は未決のまま。v0.337: UNRESOLVED_KO_PREVENTION_ORDER（G40・G16）のうち、同じ対戦ポケモンのきあいのハチマキと学習装置の順番を、CS-KYUURA-PLAY-TR58@1 の規約 PC-FOCUS-BAND-BEFORE-EXP-ALL@1（きあいのハチマキが先）として採用。ほかの組み合わせ・厳密側は未決のまま。v0.362: UNRESOLVED_TRANSPARENCY_COIN_ORDER（T27）のうち、同じワザの効果で入れ替わったポケモンの場面を、CS-KYUURA-PLAY-TR71@1 の規約 PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1（受ける順。v0.283 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま。v0.368: UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）のうち、返すダメージの窓の場面を、CS-KYUURA-PLAY-TR77@1 の規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1（持ち主が順番を選ぶ。v0.285 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま")},
    "DEC-NULLIFIED-COINS": {"status": "partly_agreed", "agreements": ["AGR-PLAY-TR7-NULLIFIED-STATUS-COIN", "AGR-PLAY-TR21-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED",
                                                                            "AGR-PLAY-TR22-PREVENTED-COIN-DAMAGE-FLIPPED", "AGR-PLAY-TR23-EVADED-EFFECT-COIN-FLIPPED",
                                                                            "AGR-PLAY-TR27-EFFECT-AFTER-NO-DAMAGE-APPLIES", "AGR-PLAY-TR49-NULLIFIED-DAMAGE-COIN-FLIPPED", "AGR-PLAY-TR55-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", "AGR-PLAY-TR59-COUNTER-SHIFT-OWN-SIDE-ONLY", "AGR-PLAY-TR67-EVADED-EFFECT-COIN-FLIPPED-STATUSES"],
                            "note": ("v0.197: UNRESOLVED_EVADED_EFFECT_COIN（T19b）の 1 場面の、特殊状態の要素の経路（ConfuseOnHeads・PoisonOnHeads・ParalyzeOnHeads の元のワザ）だけを、"
                                     "続行側の集合 CS-KYUURA-PLAY-TR7@1 の規約（ワザのコインを 1 回投げ、結果を使わずに続ける）として採用。T19b のほかの箇所・ほかのコード"
                                     "（UNRESOLVED_PREVENTED_COIN_DAMAGE・UNRESOLVED_PREVENTED_EFFECT_COIN など）・PC-NULLIFIED-ELEMENT-COIN の案・厳密側は未決のまま。"
                                     "v0.268: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）の、その要素のコイン 1 枚が相手の対戦ポケモンへの効果だけを決める箇所を、"
                                     "続行側の集合 CS-KYUURA-PLAY-TR21@1 の規約 PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1（コインを説明どおり投げ、結果は使わない）として採用。"
                                     "v0.269: UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）の 3 か所の確かめ（ワザ全体のコインなどの前の、相手の対戦ポケモンへのダメージ・"
                                     "控えへのダメージと、ダメージの要素のコインの前）を、続行側の集合 CS-KYUURA-PLAY-TR22@1 の規約 PC-PREVENTED-COIN-DAMAGE-FLIPPED@1"
                                     "（コインを説明どおり投げ、結果は使わない）として採用。HC3 のほかの箇所・v0.4b のほかの箇所・T19b の残りは、利用者の決定（2026-12-18。E2）は"
                                     "あるが、規約としては未実装。厳密側は未決のまま。"
                                     "v0.270: UNRESOLVED_EVADED_EFFECT_COIN（T19b）の 2 つの経路（「にげる」の禁止だけを決めるその要素のコイン・特殊状態の要素 1 つだけを決める"
                                     "ワザ全体のコイン）を、続行側の集合 CS-KYUURA-PLAY-TR23@1 の規約 PC-EVADED-EFFECT-COIN-FLIPPED@1 として採用（v0.197 の規約を、その経路を持つ"
                                     "この規約に入れかえた）。HC3・v0.4b・T19b のほかの箇所は、利用者の決定（2026-12-18。E2）はあるが、規約としては未実装のまま。"
                                     "v0.274: UNRESOLVED_EFFECT_AFTER_NO_DAMAGE（Z23。台帳がこの決定に結んでいるコード）を、続行側の集合 CS-KYUURA-PLAY-TR27@1 の規約 "
                                     "PC-EFFECT-AFTER-NO-DAMAGE-APPLIES@1（ダメージを与えなくても、あとの効果は与える）として採用。受けるポケモンがいなくなった場面（Z23-d）・"
                                     "厳密側は未決のまま。v0.328: UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）のうち、先に選んだ 1 匹へのダメージだけを決めるコインの経路を、CS-KYUURA-PLAY-TR49@1 の規約 PC-NULLIFIED-DAMAGE-COIN-FLIPPED@1（v0.269 の規約と入れかえ）として採用。ほかの箇所・厳密側は未決のまま。v0.334: UNRESOLVED_EVADED_EFFECT_COIN（T19b）のうち、「おもて」と「うら」で別の特殊状態にするコインの経路を、CS-KYUURA-PLAY-TR55@1 の規約 PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1（v0.270 の規約と入れかえ）として採用。ほかの箇所・厳密側は未決のまま。v0.338: UNRESOLVED_COUNTER_TRANSFER_PROTECTED（CX1）のうち、自分の側からとりのぞいて相手にのせるワザを、CS-KYUURA-PLAY-TR59@1 の規約 PC-COUNTER-SHIFT-OWN-SIDE-ONLY@1（自分の側だけとりのぞく）として採用。取り替える・のせかえるワザ・厳密側は未決のまま。v0.358: UNRESOLVED_EVADED_EFFECT_COIN（T19b）のうち、2 つ以上の特殊状態を決めるワザ全体のコインと、ダメージの決まった「どく」のコインの経路を、CS-KYUURA-PLAY-TR67@1 の規約 PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1（v0.334 の規約と入れかえ）として採用。ほかの箇所・厳密側は未決のまま")},
    "DEC-EXISTING-USER-SPECS": {"status": "partly_agreed", "agreements": ["AGR-MODE-BASELINE-USER"],
                                "note": "利用者指定（12 件・USER-ID 9 つ）は基礎集合に入れる。エンジンの簡略化・実装上の仮定・データの訂正の扱いは DEC-BASELINE-NONUSER・DEC-CARD-DATA-CORRECTIONS で未決"},
    # v0.473（docs/play-convention-tr145-v0.473.md）: 族 PF-REACTION-DURING-PROCESS の、はじめての採用
    "DEC-REACTION-READINGS": {"status": "partly_agreed", "agreements": [], "note": "処理の途中の反応の族。族の全体の決定はない"},
}
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR78-EVADED-EFFECT-COIN-FLIPPED-CARDS")  # v0.372
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.372: UNRESOLVED_EVADED_EFFECT_COIN（T19b）のうち、エネルギーのトラッシュ・カードをもどす効果・自分のカウンターをとりのぞいたあとの特殊状態を決めるコインを、CS-KYUURA-PLAY-TR78@1 の規約 PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1（コインは説明どおり投げ、結果は使わない。v0.358 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR79-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS")  # v0.373
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.373: UNRESOLVED_PREVENTED_COIN_DAMAGE（v0.4b）のうち、［XXXXX］のコインと、ダメージのあとに選んだ控えへのコインを、CS-KYUURA-PLAY-TR79@1 の規約 PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1（コインは説明どおり投げ、結果は使わない。v0.328 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR80-KEEP-VOIDED-DISCARD-COIN-FLIPPED")  # v0.374
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.374: UNRESOLVED_KEEP_VOIDED_DISCARD_COIN（KP2）のうち、ワザの、相手のエネルギーカードのトラッシュだけを決めるコインを、CS-KYUURA-PLAY-TR80@1 の規約 PC-KEEP-VOIDED-DISCARD-COIN-FLIPPED@1（コインは説明どおり投げ、結果は使わない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR81-DISCARD-PROTECTED-COIN-FLIPPED")  # v0.375
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.375: UNRESOLVED_DISCARD_PROTECTED_COIN（AP1）のうち、トラッシュのカードを動かすことだけを決めるワザのコインを、CS-KYUURA-PLAY-TR81@1 の規約 PC-DISCARD-PROTECTED-COIN-FLIPPED@1（コインは説明どおり投げ、結果は使わない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR82-COPIED-ATTACK-FAILS-BY-ITS-TEXT")  # v0.376
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.376: UNRESOLVED_COPIED_ATTACK（HC9）のうち、ベンチに空きがないと失敗するワザを写す場面を、CS-KYUURA-PLAY-TR82@1 の規約 PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1（写せる。ベンチに空きがないので、ワザは失敗する。v0.360 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-LASTING-READINGS"]["agreements"].append("AGR-PLAY-TR83-LEAVE-LOCKED-POKEMON-KNOCKED-OUT")  # v0.377
DECISION_STATUS["DEC-LASTING-READINGS"]["note"] += "。v0.377: UNRESOLVED_LEAVE_LOCK_KNOCKOUT（AL1）のうち、例外を書いていない効果を受けたポケモンのきぜつを、CS-KYUURA-PLAY-TR83@1 の規約 PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT@1（きぜつして、トラッシュに置く）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR84-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS")  # v0.378
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.378: UNRESOLVED_GROUP_POWER_COIN_ORDER（XP1）のうち、［XXXXX］のコインと、ワザを使うときのコインの順番を、CS-KYUURA-PLAY-TR84@1 の規約 PC-ATTACK-FAILURE-COINS-BEFORE-POWER-COINS@1（ワザを使うときのコイン（こんらん・「えんまく」・ベイビィポケモンのルール・クチバシティジム）が先）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR85-SKETCH-FAILS-ON-FIRST-TURN")  # v0.379
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.379: UNRESOLVED_SKETCH_PRESENCE（SK1）のうち、先攻の最初の番の「スケッチ」を、CS-KYUURA-PLAY-TR85@1 の規約 PC-SKETCH-FAILS-ON-FIRST-TURN@1（失敗する（番は終わる））として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-SUPPRESSION-READINGS"] = {"status": "partly_agreed", "agreements": [], "note": "DW1（やみのはどうの間に場に出たポケモン。v0.324）の規約は DEC-LASTING-READINGS に記録した"}
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["agreements"].append("AGR-PLAY-TR86-FIELD-SUPPRESSION-SPARES-PROTECTED")  # v0.380
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["note"] += "。v0.380: UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON（DW2）のうち、「やみのはどう」を受けないポケモンの特殊能力を、CS-KYUURA-PLAY-TR86@1 の規約 PC-FIELD-SUPPRESSION-SPARES-PROTECTED@1（受けないポケモンの特殊能力は止まらず、ほかのポケモンの特殊能力は止まる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR87-COPIED-NEXT-TURN-EFFECTS-HELD")  # v0.381
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.381: UNSUPPORTED_COPIED_ATTACK（HC9）のうち、写したワザの、次の自分の番に別のワザのダメージを変える効果を、CS-KYUURA-PLAY-TR87@1 の規約 PC-COPIED-NEXT-TURN-EFFECTS-HELD@1（使える。次の自分の番に、また同じカードのワザを写して使ったら、ダメージが変わる。v0.282 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR88-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT")  # v0.382
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.382: UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT（C18）のうち、はんげきのツメによるきぜつとワザによるきぜつを、CS-KYUURA-PLAY-TR88@1 の規約 PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1（同時のきぜつとして処理し、勝ち負けの表で決める）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR89-GUTS-AT-HP-ZERO")  # v0.383
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.383: UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT（G37）のうち、［こんじょう］を使う時点と、同じワザの効果を、CS-KYUURA-PLAY-TR89@1 の規約 PC-GUTS-AT-HP-ZERO@1（残りHPがなくなった時点で使うかを決める。「おもて」なら残りHP「10」になり、そのあとの効果も受ける）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR90-MIRROR-MOVE-USES-PROCESSED-ATTACK")  # v0.384
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.384: UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK（MM1）のうち、ほかのワザを使うワザを受けたあとの「オウムがえし」を、CS-KYUURA-PLAY-TR90@1 の規約 PC-MIRROR-MOVE-USES-PROCESSED-ATTACK@1（実際に処理したワザ（「みずでっぽう」）を出す）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR91-COPIED-ATTACK-FOLLOWS-ITS-TEXT")  # v0.385
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.385: UNRESOLVED_COPIED_ATTACK（HC9）のうち、「スケッチ」で「オウムがえし」を使う場面を、CS-KYUURA-PLAY-TR91@1 の規約 PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1（「オウムがえし」を、ドーブルのワザとして説明どおり使う。v0.376 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-FACE-UP-DECK"]["agreements"].append("AGR-PLAY-TR92-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK")  # v0.386
DECISION_STATUS["DEC-FACE-UP-DECK"]["note"] += "。v0.386: UNRESOLVED_FACE_UP_DECK_PLACE_TOP（FU4）のうち、おもてのカードがある山札の上に置くカードを、CS-KYUURA-PLAY-TR92@1 の規約 PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK@1（のせるカードはうらにして置き、下のおもてのカードはおもてのままにする）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR93-COPIED-TRANSFORM-NOT-USABLE")  # v0.387
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.387: UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）のうち、［すごいへんしん］で［へんしん］のメタモンを選ぶ場面を、CS-KYUURA-PLAY-TR93@1 の規約 PC-COPIED-TRANSFORM-NOT-USABLE@1（選んだメタモンと同じカードとしてあつかう。ただし、写した［へんしん］は使えない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR94-EVADED-EFFECT-COIN-FLIPPED-OPPONENT")  # v0.390
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.390: UNRESOLVED_EVADED_EFFECT_COIN（T19b）のうち、相手の対戦ポケモンへの効果だけを決めるコインのすべてを、CS-KYUURA-PLAY-TR94@1 の規約 PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1（コインは説明どおり投げ、結果は使わない。相手の対戦ポケモンへの効果を決めるほかのコインも同じ。v0.372 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR95-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS")  # v0.391
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.391: UNRESOLVED_COPIED_ATTACK（HC9）のうち、ピクシーの「ゆびをふる」で、相手のどのワザも条件がたりない場面を、CS-KYUURA-PLAY-TR95@1 の規約 PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1（必要な条件がたりないので、「ゆびをふる」を使えない。v0.385 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR96-NEW-POISON-REPLACES")  # v0.392
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.392: UNRESOLVED_SPECIAL_POISON_OVERWRITE（TP3）のうち、ダメージの違う「どく」が重なる場面を、CS-KYUURA-PLAY-TR96@1 の規約 PC-NEW-POISON-REPLACES@1（新しく受けた「どく」に置きかわる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR97-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS")  # v0.393
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.393: UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）のうち、［へんしん］のメタモンのエネルギーカードを、色ごと・のぞむならトラッシュする場面を、CS-KYUURA-PLAY-TR97@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1（どの色のカードでも、「炎」「雷」エネルギーカードとして選べる。v0.330 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TIMING-READINGS"]["agreements"].append("AGR-PLAY-TR98-SCRAM-TOGETHER")  # v0.394
DECISION_STATUS["DEC-TIMING-READINGS"]["note"] += "。v0.394: UNRESOLVED_SCRAM_TIMING#command（SC1）のうち、1 つのワザで 2 匹以上の［ずらかる］が同時にはたらく場面を、CS-KYUURA-PLAY-TR98@1 の規約 PC-SCRAM-TOGETHER@1（ワザのダメージをすべて与えたあと、2 匹とも山札にもどし、まとめて 1 回切る。v0.326 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR99-COPIED-TRANSFORM-POWERS-NOT-USABLE")  # v0.395
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.395: UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）のうち、［すごいへんしん］で、同じメタモンを選ぶ場面を、CS-KYUURA-PLAY-TR99@1 の規約 PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1（選べる。［すごいへんしん］は 1 つだけ持ち、次に使えるのは次の自分の番。v0.387 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR100-SUPER-TRANSFORM-FOLLOWS-EVOLUTION")  # v0.396
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.396: UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE（SV2）のうち、［すごいへんしん］の変身のもとが進化した場面を、CS-KYUURA-PLAY-TR100@1 の規約 PC-SUPER-TRANSFORM-FOLLOWS-EVOLUTION@1（メタモンも、進化したあとの姿と同じカードになる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR101-TRANSFORM-CHANGE-KNOCKOUT-RETREAT")  # v0.402
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.402: UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）のうち、「にげる」で変身の姿が変わる場面を、CS-KYUURA-PLAY-TR101@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1（「にげる」のすぐあとに、きぜつさせる。v0.352 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR102-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM")  # v0.403
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.403: UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）のうち、［へんしん］で、［すごいへんしん］のメタモンを写す場面を、CS-KYUURA-PLAY-TR102@1 の規約 PC-COPIED-POWERS-NOT-USABLE-BY-TRANSFORM@1（［へんしん］のメタモンは、［すごいへんしん］のメタモンの姿になる。写した［すごいへんしん］は使えない。相手がほかのポケモンに変身したら、その姿になる。v0.365 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR103-TRANSFORM-COPIES-BASIC-ENTRY")  # v0.404
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.404: UNRESOLVED_TRANSFORM_REVIVED_BASIC（TF3）のうち、［へんしん］で、「たねポケモン」としてあつかう進化カードを写す場面を、CS-KYUURA-PLAY-TR103@1 の規約 PC-TRANSFORM-COPIES-BASIC-ENTRY@1（メタモンは、その進化カードの姿（HP・ワザ・特殊能力）になる。種類は「たねポケモン」としてあつかう）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR104-PREVENTED-EFFECT-MARKER-COIN-FLIPPED")  # v0.405
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.405: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）のうち、相手の対戦ポケモンにのせるマーカーだけを決めるワザ全体のコインを、CS-KYUURA-PLAY-TR104@1 の規約 PC-PREVENTED-EFFECT-MARKER-COIN-FLIPPED@1（コインは投げ、結果は使わない。「おもて」でも色は選ばず、色マーカーものせない。v0.268 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR105-TRANSFORM-ENERGY-ANY-COLOR-COINS")  # v0.406
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.406: UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）のうち、自分についている「○」エネルギーの数ぶんコインを投げる要素を、CS-KYUURA-PLAY-TR105@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR-COINS@1（どの色のエネルギーも「水」として数え、その数だけコインを投げる。v0.393 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR106-STADIUM-REPLACED-KNOCKOUT")  # v0.407
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.407: UNRESOLVED_MAX_HP_DROP（MH1）のうち、手札から出したスタジアムと入れかわって最大HP が下がる場面を、CS-KYUURA-PLAY-TR106@1 の規約 PC-STADIUM-REPLACED-KNOCKOUT@1（スタジアムを出したすぐあとに、きぜつさせる。両方のプレイヤーのポケモンが下がったら、同時のきぜつとする）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR107-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD")  # v0.408
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.408: UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1）のうち、相手のワザが、［へんしん］のメタモンの「○」エネルギーカードをトラッシュさせる要素を、CS-KYUURA-PLAY-TR107@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-DISCARD@1（どの色のカードも「水」エネルギーカードとしてトラッシュさせる。v0.406 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR108-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD")  # v0.413
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.413: UNSUPPORTED_COPIED_ATTACK（VA1）のうち、場に出てから 1 回しか使えないワザを写す場面を、CS-KYUURA-PLAY-TR108@1 の規約 PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1（使える。「このカード」は写したポケモンのこととして読み、写したポケモンも、場に出てから 1 回だけ使える。もとのポケモンが使った回数は関係しない。v0.381 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR109-SUPER-TRANSFORM-ENERGY-ANY-COLOR")  # v0.414
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.414: UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS（SV5）のうち、ワザが、［すごいへんしん］のメタモンの「○」エネルギー（カード）を数える・トラッシュする要素を、CS-KYUURA-PLAY-TR109@1 の規約 PC-SUPER-TRANSFORM-ENERGY-ANY-COLOR@1（［へんしん］のメタモンと同じに、数えるときも選ぶときも、どの色としてもあつかう）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR110-COPIED-CHANGING-POWERS-NOT-USABLE")  # v0.415
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.415: UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）のうち、［すごいへんしん］で、［ばける］を持つポケモンを選ぶ場面を、CS-KYUURA-PLAY-TR110@1 の規約 PC-COPIED-CHANGING-POWERS-NOT-USABLE@1（選べる。タケシのキュウコンの姿になる。写した［ばける］は使えない。v0.395 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR111-TRANSFORMS-COPY-BASIC-ENTRY")  # v0.416
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.416: UNRESOLVED_TRANSFORM_REVIVED_BASIC（TF3）のうち、［すごいへんしん］で、「たねポケモン」としてあつかう進化カードを選ぶ場面を、CS-KYUURA-PLAY-TR111@1 の規約 PC-TRANSFORMS-COPY-BASIC-ENTRY@1（［へんしん］とそろえて、「たねポケモン」だけとしてあつかう。「進化ポケモン」を条件にする効果には当たらない。v0.404 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR112-LEFT-ACTIVE-MAX-HP-KNOCKOUT")  # v0.418
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.418: UNRESOLVED_MAX_HP_DROP（MH1）のうち、バトル場をはなれて「きょだいか」の効果が消える場面を、CS-KYUURA-PLAY-TR112@1 の規約 PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1（はなれられる。控えにもどったすぐあとに、きぜつさせる。相手はサイドを 1 枚取る。v0.407 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-LASTING-READINGS"]["agreements"].append("AGR-PLAY-TR113-SCRAM-NOT-WHILE-LEAVE-LOCKED")  # v0.419
DECISION_STATUS["DEC-LASTING-READINGS"]["note"] += "。v0.419: UNRESOLVED_LEAVE_LOCK_SCRAM（AL3）のうち、「バトル場をはなれられない」効果を受けたポケモンの［ずらかる］の全体を、CS-KYUURA-PLAY-TR113@1 の規約 PC-SCRAM-NOT-WHILE-LEAVE-LOCKED@1（［ずらかる］ははたらかず、バトル場に残る。「はなれられない」効果がなくなったあとにも、はたらかない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR114-TRANSFORMED-ENERGY-ANY-COLOR-MOVED")  # v0.420
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.420: UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1・SV5）のうち、1 枚選んで控えにつけかえる場面を、CS-KYUURA-PLAY-TR114@1 の規約 PC-TRANSFORMED-ENERGY-ANY-COLOR-MOVED@1（どの色の基本エネルギーカードも「雷」として選び、控えにつけられる。［すごいへんしん］のメタモンも同じ。v0.408・v0.414 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR115-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK")  # v0.421
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.421: UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）のうち、受けた「バトル場をはなれられない」効果を与える場面を、CS-KYUURA-PLAY-TR115@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-LEAVE-LOCK@1（ダメージといっしょに、その効果も 1 度だけ与える。相手は、次の相手の番が終わるまで、バトル場をはなれられない。コインは投げない。v0.367 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR116-COUNTER-SWAP-NOT-DONE")  # v0.422
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.422: UNRESOLVED_COUNTER_TRANSFER_PROTECTED（CX1）のうち、取り替えるワザで、相手が効果を受けない場面を、CS-KYUURA-PLAY-TR116@1 の規約 PC-COUNTER-SWAP-NOT-DONE@1（取り替えない。どちらのダメージカウンターも変わらない。v0.338 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR117-FEINT-ATTACK-NO-EFFECTS")  # v0.423
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.423: UNRESOLVED_IGNORED_EFFECTS_SCOPE（FA1）のうち、ワザのダメージで、だれの効果かを限らない書き方の場面を、CS-KYUURA-PLAY-TR117@1 の規約 PC-FEINT-ATTACK-NO-EFFECTS@1（30 ダメージ。「その他の効果」には、自分についているカードの効果も入る。ふやす効果も、減らす効果も計算しない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR118-BABY-RULE-COIN-FIRST")  # v0.427
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.427: UNRESOLVED_BABY_RULE_COIN_ORDER（BQ1）のうち、［はんこう］のない場面を、CS-KYUURA-PLAY-TR118@1 の規約 PC-BABY-RULE-COIN-FIRST@1（ベイビィポケモンのコインを先に投げる。「うら」ならワザは失敗し、こんらんのコインは投げない。「おもて」なら、こんらんのコインを投げる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR119-COPIED-POWERS-SCARE-WORKS")  # v0.428
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.428: UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）のうち、［いあつ］を持つカードの姿になる場面を、CS-KYUURA-PLAY-TR119@1 の規約 PC-COPIED-POWERS-SCARE-WORKS@1（進化できる。メタモンの［いあつ］もはたらき、メタモンから見た相手の場のベイビィポケモンが、ワザと特殊能力を使えなくなる。v0.403 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ENERGY-READINGS"]["agreements"].append("AGR-PLAY-TR120-RAINBOW-AS-TYPED-OPPONENT-CARD")  # v0.429
DECISION_STATUS["DEC-ENERGY-READINGS"]["note"] += "。v0.429: UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）のうち、相手のポケモンについている「○」エネルギーカードを、ワザが数える・選ぶ場面を、CS-KYUURA-PLAY-TR120@1 の規約 PC-RAINBOW-AS-TYPED-OPPONENT-CARD@1（レインボーエネルギーも「水」エネルギーカードとして数え、選べる。v0.357 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-DAMAGE-READINGS"]["agreements"].append("AGR-PLAY-TR121-TRAINER-DAMAGE-REDUCED")  # v0.430
DECISION_STATUS["DEC-DAMAGE-READINGS"]["note"] += "。v0.430: UNRESOLVED_TRAINER_DAMAGE_REDUCTION（TD1）のうち、受けるダメージを減らす効果の場面を、CS-KYUURA-PLAY-TR121@1 の規約 PC-TRAINER-DAMAGE-REDUCED@1（当てはめる。「ふくらむ」のプクリンが受けるダメージは 0 になる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR122-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT")  # v0.431
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.431: UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT（C18）のうち、ワザの途中の決定の前に、ワザと特殊能力のダメージで両方の残りHPがなくなった場面を、CS-KYUURA-PLAY-TR122@1 の規約 PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1（同時のきぜつとして処理する。おたがいがサイドを取り、勝ち負けは p.311 の表で決める。v0.382 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-LASTING-READINGS"]["agreements"].append("AGR-PLAY-TR123-LOCK-ON-PROTECTED-TARGET")  # v0.432
DECISION_STATUS["DEC-LASTING-READINGS"]["note"] += "。v0.432: UNRESOLVED_LOCK_ON_PROTECTED_TARGET（LO1）のうち、停止コードの全体を、CS-KYUURA-PLAY-TR123@1 の規約 PC-LOCK-ON-PROTECTED-TARGET@1（使える。効果ははたらく。「このワザを受けた相手」は、そのとき相手のバトル場にいたポケモンのことと読む）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR124-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK")  # v0.433
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.433: UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）のうち、受けた「くいつく」の効果を与える場面を、CS-KYUURA-PLAY-TR124@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-SOURCE-LOCK@1（効果も与える。「このカード」は、オニスズメのことと読む。相手は、次の相手の番、オニスズメがバトル場にいるかぎり、バトル場をはなれられない。v0.421 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR125-REACTION-SWITCH-MAX-HP-KNOCKOUT")  # v0.434
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.434: UNRESOLVED_MAX_HP_DROP（MH1）のうち、反応の特殊能力の入れ替えで「きょだいか」の効果が消える場面を、CS-KYUURA-PLAY-TR125@1 の規約 PC-REACTION-SWITCH-MAX-HP-KNOCKOUT@1（入れ替える。同じ時点に起こるほかの反応（控えから出たポケモンへの［まきびし］など）がすべて終わってから、きぜつさせる。v0.418 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR126-PREVENTED-EFFECT-STATUS-COIN-FLIPPED")  # v0.438
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.438: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）のうち、相手の対戦ポケモンの特殊状態だけを決めるワザ全体のコイン 1 枚を、CS-KYUURA-PLAY-TR126@1 の規約 PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1（使える。コインは投げる。「おもて」でも、相手は「どく」にも「マヒ」にもならない。v0.405 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-STATED-COUNT-SHORT"]["agreements"].append("AGR-PLAY-TR127-FLASH-SEARCH-DECK-SHORT")  # v0.439
DECISION_STATUS["DEC-STATED-COUNT-SHORT"]["note"] += "。v0.439: UNRESOLVED_ATTACK_DECK_TOP_SHORT（LT1）のうち、自分の山札の上を見て 1 枚を手札に加えるワザを、CS-KYUURA-PLAY-TR127@1 の規約 PC-FLASH-SEARCH-DECK-SHORT@1（使える。あるだけ見て、その中から 1 枚を手札に加える。残りがあれば、山札を切る。v0.361 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR128-MIRROR-MOVE-REFLECT-ONCE-GROWL")  # v0.440
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.440: UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）のうち、受けた「なきごえ」の効果を与える場面を、CS-KYUURA-PLAY-TR128@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-GROWL@1（効果を与える。「このカード」は、オニスズメのことと読む。相手が、次の相手の番にオニスズメに与えるダメージは「-10」される。v0.433 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR129-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD")  # v0.441
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.441: UNSUPPORTED_COPIED_ATTACK（HC9）のうち、「きあいいっぱつ」を写す場面を、CS-KYUURA-PLAY-TR129@1 の規約 PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1（使える。「この「ワンリキー」」は、写したポケモンのことと読む。次の自分の番にまた同じカードの「どつく」を写すと、「おもて」ならダメージが 2 倍になり、「うら」なら選べない。v0.413 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR130-VANISH-OTHER-ATTACHED-DISCARDED")  # v0.442
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.442: UNRESOLVED_VANISH_OTHER_ATTACHED（VH1）のうち、ついているのがトレーナーカードだけの場面を、CS-KYUURA-PLAY-TR130@1 の規約 PC-VANISH-OTHER-ATTACHED-DISCARDED@1（ゴースとエネルギーカードは手札にもどす。ほかについているカードは、持ち主がトラッシュする）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR131-VERMILION-GYM-COIN-AFTER-FAILURE-COINS")  # v0.443
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.443: UNRESOLVED_VERMILION_GYM_ATTACK_ORDER（VM1）のうち、［はんこう］も、ワザの説明による失敗もない場面を、CS-KYUURA-PLAY-TR131@1 の規約 PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1（手順 4・5 のコインを先に投げる。どれかでワザが失敗したら、クチバシティジムのコインは投げない（10 ダメージもない））として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR132-MIRROR-MOVE-REFLECT-HEAL")  # v0.444
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.444: UNSUPPORTED_MIRROR_MOVE_EFFECT（UQ-COPIED-ATTACK）のうち、受けた回復を与える場面を、CS-KYUURA-PLAY-TR132@1 の規約 PC-MIRROR-MOVE-REFLECT-HEAL@1（受けたのと同じ数のダメージカウンターを、相手からとりのぞく（足りなければ、あるだけ）。そのあと、相手を「ねむり」にする）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR133-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK")  # v0.445
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.445: UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT（OM1）のうち、受けた「選んだワザを使えない」効果を与える場面を、CS-KYUURA-PLAY-TR133@1 の規約 PC-MIRROR-MOVE-REFLECT-ONCE-ATTACK-LOCK@1（「オウムがえし」を使うプレイヤーが、相手のワザを新しく 1 つ選ぶ。相手は、次の相手の番、そのワザを使えない。コインは投げない。v0.440 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR134-PREVENTED-EFFECT-STATUS-COINS-FLIPPED")  # v0.451
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.451: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）のうち、相手の対戦ポケモンの特殊状態だけを決めるワザ全体の 2 枚以上のコインを、CS-KYUURA-PLAY-TR134@1 の規約 PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1（使える。コインは 2 枚とも投げる。「おもて」が出ても、ミュウはダメージも「こんらん」も受けない。v0.438 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR135-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK")  # v0.452
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.452: UNRESOLVED_NEO_TEXT_BASIC_BABY（NB1）のうち、「いかく」を場のベイビィポケモンに使う場面を、CS-KYUURA-PLAY-TR135@1 の規約 PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK@1（ベイビィポケモンは「たねポケモン」に入らない。「いかく」は使えるが、効果はなく、番が終わる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR136-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END")  # v0.453
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.453: UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）のうち、ワザの終わりに変身の姿がもどり、HP がダメージ以下でなくなる場面を、CS-KYUURA-PLAY-TR136@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1（きぜつする。ワザのダメージによるきぜつは、もどる前の姿の HP で判定する。v0.402 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR137-COPIED-ATTACK-REPEATS-COPYING")  # v0.454
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.454: UNRESOLVED_COPIED_ATTACK（HC9）のうち、「ちょうのうりょく」で相手の「ちょうのうりょく」を選ぶ場面を、CS-KYUURA-PLAY-TR137@1 の規約 PC-COPIED-ATTACK-REPEATS-COPYING@1（選べる。「ちょうのうりょく」を自分のワザとして使い、もう一度コインを 3 枚投げて、その結果を処理する。また「おもて」が 3 枚なら、同じことをくり返す。v0.391 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR138-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT")  # v0.461
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.461: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）のうち、相手の対戦ポケモンへの効果だけを決めるコインを、CS-KYUURA-PLAY-TR138@1 の規約 PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1（使える。コインは説明どおり投げ、結果は使わない。カードや控えを選ぶこともしない。コインが相手の対戦ポケモンへの効果だけを決める、同じ形のワザにもまとめて当てる。v0.451 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TIMING-READINGS"]["agreements"].append("AGR-PLAY-TR139-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT")  # v0.462
DECISION_STATUS["DEC-TIMING-READINGS"]["note"] += "。v0.462: UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT（BB1）のうち、ふうせんのみをつけた、こんらん状態のポケモンの「にげる」を、CS-KYUURA-PLAY-TR139@1 の規約 PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT@1（失敗しても、トラッシュする。エネルギーは要らない。そのポケモンは、その番はもう「にげる」を宣言できない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-DAMAGE-READINGS"]["agreements"].append("AGR-PLAY-TR140-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE")  # v0.466
DECISION_STATUS["DEC-DAMAGE-READINGS"]["note"] += "。v0.466: UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER（KA1・RB4・EX1・DE1）のうち、当てはめる順番で量が変わらない場面（RB4・EX1・DE1 もふくむ）を、CS-KYUURA-PLAY-TR140@1 の規約 PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE@1（当てはめる。20 は 10 に、ふつうの「どく」の 10 は 0 になる。レインボーエネルギーをつけたときの 10 ダメージ・「ロケット団の爆発ジム」のダメージ・悪エネルギーがポケモンチェックで与えるダメージにも、まとめて当てる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR141-ALL-ATTACK-COINS-BEFORE-DAMAGE")  # v0.467
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.467: UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER（TS1）のうち、1 匹に 1 枚ずつコインを投げるワザの場面を、CS-KYUURA-PLAY-TR141@1 の規約 PC-ALL-ATTACK-COINS-BEFORE-DAMAGE@1（ワザのコインを先に全員ぶん投げる。そのあと、「おもて」のポケモンに順にダメージを与える。［とうめい］のコインは、ゴーストがダメージを受ける時に投げる。同じ形の 4 つのワザにまとめて当てる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR142-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS")  # v0.468
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.468: UNRESOLVED_TRANSFORM_ENERGY_COUNT（TE1・SV5）のうち、相手のワザが［へんしん］のメタモンのエネルギーの色を見る場面を、CS-KYUURA-PLAY-TR142@1 の規約 PC-TRANSFORM-ENERGY-ANY-COLOR-OPPONENT-COUNTS@1（バトル場の［へんしん］のメタモンについているカードは、どれも「超」として数える。相手のワザがメタモンのエネルギーの色を見る、「ろうでん」と「コアストリーム」にもまとめて当てる。「コアストリーム」は、どの色を選んでもメタモンに当たる。v0.420 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR143-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS")  # v0.471
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.471: UNRESOLVED_SELF_EXCLUDING_POWER_COPIES（DF1）のうち、受けるワザのダメージの計算の箇所を、CS-KYUURA-PLAY-TR143@1 の規約 PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1（1 つだけはたらく。ダメージは「-30」。同じ書き方の、アンノーン[N] の［NORMAL df］とアンノーンM の［METAL df］にもまとめて当てる。どちらのアンノーンがはたらいても結果が同じときだけ当てる。v0.272 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR144-HP-POWER-WEAKENED-KNOCKOUT")  # v0.472
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.472: UNRESOLVED_MAX_HP_DROP（MH1）のうち、［ガスのからだ］の最大HP がトレーナー・「にげる」で下がる場面を、CS-KYUURA-PLAY-TR144@1 の規約 PC-HP-POWER-WEAKENED-KNOCKOUT@1（カードを使い終わったすぐあとに、きぜつさせる。相手がサイドを 1 枚取り、番は続く。同じように止まる、ほかのカードと「にげる」にもまとめて当てる。v0.434 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-REACTION-READINGS"]["agreements"].append("AGR-PLAY-TR145-MINEFIELD-ON-ATTACK-HAND-BENCH")  # v0.473
DECISION_STATUS["DEC-REACTION-READINGS"]["note"] += "。v0.473: UNRESOLVED_ATTACK_HAND_BENCH_REACTION（HB1）のうち、ロケット団の爆発ジムだけがかかわる場面を、CS-KYUURA-PLAY-TR145@1 の規約 PC-MINEFIELD-ON-ATTACK-HAND-BENCH@1（コインを投げる。1 匹出すごとに、そのポケモンの持ち主が投げ、「うら」ならすぐに 20 ダメージ。そのあと、次のポケモンを出す。わるいヘルガーの「ぶきみなとおぼえ」にもまとめて当て、入れ替える前にコインを投げる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-NULLIFIED-COINS"]["agreements"].append("AGR-PLAY-TR146-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED")  # v0.477
DECISION_STATUS["DEC-NULLIFIED-COINS"]["note"] += "。v0.477: UNRESOLVED_PREVENTED_EFFECT_COIN（HC3）のうち、ダメージと効果・ワザの成否を決めるコインを、CS-KYUURA-PLAY-TR146@1 の規約 PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1（使える。コインは説明どおり投げる。守られた相手は、ダメージも効果も受けない。「うら」なら失敗するワザは、「うら」なら失敗する。同じ形の 9 つのワザにまとめて当てる。v0.461 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR147-FOCUS-BANDS-IN-BOARD-ORDER")  # v0.478
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.478: UNRESOLVED_KO_PREVENTION_ORDER（G40・G16）のうち、2 つ以上のきあいのハチマキの場面を、CS-KYUURA-PLAY-TR147@1 の規約 PC-FOCUS-BANDS-IN-BOARD-ORDER@1（ハチマキの持ち主が、バトル場 → ベンチの並びの順に、1 匹につき 1 枚ずつコインを投げる。「おもて」のポケモンだけが残りHP「10」で残る。全員ぶん投げたあと、「うら」のポケモンが同時にきぜつする。v0.337 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR148-COPIED-ATTACK-CHOOSES-COPYING")  # v0.479
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.479: UNRESOLVED_COPIED_ATTACK（HC9）のうち、写すワザで「ゆびをふる」などを選ぶ場面を、CS-KYUURA-PLAY-TR148@1 の規約 PC-COPIED-ATTACK-CHOOSES-COPYING@1（選べる。「ゆびをふる」をミュウのワザとして説明どおり使い、相手の対戦ポケモンのワザを 1 つ選ぶ。写すワザで「ゆびをふる」（ピクシー・ピッピ・トゲピー）・「おおきくゆびをふる」・「ちょうのうりょく」を選ぶ場面に、まとめて当てる。v0.454 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["agreements"].append("AGR-PLAY-TR149-LEGEND-BODY-KEPT-UNDER-GOOP-GAS")  # v0.483
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["note"] += "。v0.483: UNRESOLVED_LEGEND_BODY_GOOP_GAS（LB2）のうち、まきちらせ!ベトベトガスと［でんせつのからだ］を、CS-KYUURA-PLAY-TR149@1 の規約 PC-LEGEND-BODY-KEPT-UNDER-GOOP-GAS@1（使った時に、バトル場で［でんせつのからだ］がはたらいているポケモンは、効果を受けない。その力は止まらない。ほかのすべてのポケモンの特殊能力は止まる）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-DAMAGE-READINGS"]["agreements"].append("AGR-PLAY-TR150-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE")  # v0.516
DECISION_STATUS["DEC-DAMAGE-READINGS"]["note"] += "。v0.516: UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE（DB1・IF1・GN1・TD1）のうち、ワザで与えた効果を、特殊能力のダメージと「もろばバサミ」のあとのトレーナーのダメージに当てはめる場面を、CS-KYUURA-PLAY-TR150@1 の規約 PC-RECEIVED-DAMAGE-EFFECTS-APPLY-TO-POWER-DAMAGE@1（説明がワザに限っていない「受けるダメージ」の効果は、特殊能力のダメージにもすべて当てはめる。今まで止めずに当てはめていなかった「ちいさくなる」「リフレクター」「かたくなる」なども当てはめる。「もろばバサミ」のあとの「バトル場は穴だらけ!」も 2 倍にする。v0.430 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR151-CHECK-BERRY-AFTER-REACHING-HP")  # v0.536
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.536: UNRESOLVED_POKEMON_CHECK_BERRY_ORDER（BY1）のうち、ポケモンチェックの 1 の途中で HP 以上になったポケモンが、そのあとのきのみで HP より小さくなる場面を、CS-KYUURA-PLAY-TR151@1 の規約 PC-CHECK-BERRY-AFTER-REACHING-HP@1（1 と 2（「どく」）を終えてから、まとめて 1 回だけ判定する。途中で HP に届いたポケモンも、きのみで回復すれば場に残る）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR152-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL")  # v0.542
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.542: UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT（ポケモンチェックの両方のきぜつ）のうち、きのみのある場と、くろこげマーカーのダメージをふくむポケモンチェックで、両方のプレイヤーのポケモンがきぜつする場面を、CS-KYUURA-PLAY-TR152@1 の規約 PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1（きのみ・マーカーがあっても、1 と 2 をすべて終えてから 1 回だけ判定し、同時のきぜつにする。サイドを取る順番と、バトル場に出す順番は J7 と同じ。v0.351 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR153-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED")  # v0.543
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.543: UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）のうち、きぜつなどのあとの交代で相手が出したポケモンの姿になり、HP がダメージ以下になる場面を、CS-KYUURA-PLAY-TR153@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1（相手がバトル場に出したすぐあとに、メタモンをきぜつさせる。v0.453 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["agreements"].append("AGR-PLAY-TR154-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED")  # v0.544
DECISION_STATUS["DEC-KNOCKOUT-READINGS"]["note"] += "。v0.544: UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING（TK1）のうち、ポケモンチェックで「ねむり・マヒ」から回復した変身のポケモンの姿が変わり、HP がダメージ以下になる場面を、CS-KYUURA-PLAY-TR154@1 の規約 PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1（回復して姿が変わったすぐあとに、きぜつさせる。v0.543 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TIMING-READINGS"]["agreements"].append("AGR-PLAY-TR155-SCRAM-DURING-POKEMON-CHECK")  # v0.545
DECISION_STATUS["DEC-TIMING-READINGS"]["note"] += "。v0.545: UNRESOLVED_SCRAM_TIMING#pokemon-check（SC1）のうち、ポケモンチェックの 1・2 の途中で残りHPが「10」になる場面を、CS-KYUURA-PLAY-TR155@1 の規約 PC-SCRAM-DURING-POKEMON-CHECK@1（「10」になった時点ではたらく。残りの悪エネルギー・きのみ・「どく」は、オコリザルがいないので処理しない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-LASTING-READINGS"]["agreements"].append("AGR-PLAY-TR156-POISON-MIST-POWER-LOST")  # v0.546
DECISION_STATUS["DEC-LASTING-READINGS"]["note"] += "。v0.546: UNRESOLVED_POISON_MIST_SOURCE#power-lost（PO3）のうち、使ったポケモンが場にいるまま、特殊能力が消えた場面を、CS-KYUURA-PLAY-TR156@1 の規約 PC-POISON-MIST-POWER-LOST@1（効果も終わる。「どく」のダメージは 10）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR157-COPIED-POWERS-WIND-WORKS")  # v0.547
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.547: UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）のうち、［へんしん］のメタモンが［きせきのかぜ］を持つカードの姿になる場面を、CS-KYUURA-PLAY-TR157@1 の規約 PC-COPIED-POWERS-WIND-WORKS@1（書いてあるとおりはたらく。カイリューの［きせきのかぜ］も同時にはたらいているので、2 つあっても効果は 1 つのときと同じになる。v0.428 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR158-FACE-DOWN-DARKNESS-REVEALED")  # v0.548
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.548: UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY（FD1）のうち、うらのカードに悪エネルギーがついたまま、ポケモンチェックになる場面を、CS-KYUURA-PLAY-TR158@1 の規約 PC-FACE-DOWN-DARKNESS-REVEALED@1（おもてにしてから、そのカードで判断する）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TIMING-READINGS"]["agreements"].append("AGR-PLAY-TR159-ATTACK-HAND-BENCH-REACTIONS")  # v0.549
DECISION_STATUS["DEC-TIMING-READINGS"]["note"] += "。v0.549: UNRESOLVED_ATTACK_HAND_BENCH_REACTION（HB1）のうち、「ぶきみなとおぼえ」で手札から出したポケモンの、場に出た時の特殊能力の機会を、CS-KYUURA-PLAY-TR159@1 の規約 PC-ATTACK-HAND-BENCH-REACTIONS@1（出したすぐあと、入れ替える前に、そのポケモンの持ち主が使うかを決める。v0.473 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR160-COPIED-POWERS-REBIRTH-USABLE")  # v0.556
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.556: UNRESOLVED_TRANSFORM_COPIED_POWER（TF1）のうち、［へんしん］のメタモンが、写した「ふしちょう」を使えるまま「きぜつ」する場面を、CS-KYUURA-PLAY-TR160@1 の規約 PC-COPIED-POWERS-REBIRTH-USABLE@1（使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。v0.547 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-COPY-SCOPE"]["agreements"].append("AGR-PLAY-TR161-SUPER-COPIED-REBIRTH-USABLE")  # v0.557
DECISION_STATUS["DEC-COPY-SCOPE"]["note"] += "。v0.557: UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER（SV3）のうち、［すごいへんしん］のメタモンが、写した「ふしちょう」を使えるまま「きぜつ」する場面を、CS-KYUURA-PLAY-TR161@1 の規約 PC-SUPER-COPIED-REBIRTH-USABLE@1（使える。メタモンをトラッシュから手札にもどし、相手はサイドを取る。v0.415 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-UP-TO-ZERO"]["agreements"].append("AGR-PLAY-TR162-UP-TO-ZERO-CHOICE-ANY-USE")  # v0.564
DECISION_STATUS["DEC-UP-TO-ZERO"]["note"] += "。v0.564: UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE（ER9・SR2）のうち、エネルギー回収・超エネルギー回収を、錯乱ジム・［ちえくらべ］・ナツメのサイキックコントロールを通して使い、0 枚を選ぶ場面を、CS-KYUURA-PLAY-TR162@1 の規約 PC-UP-TO-ZERO-CHOICE-ANY-USE@1（どの使い方でも、0 枚を選べる。使うためにトラッシュしたカードはもどさない。v0.195・v0.258 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-USE-WITHOUT-EFFECT"]["agreements"].append("AGR-PLAY-TR163-LEGEND-BODY-TRAINER-TARGET-ALL")  # v0.565
DECISION_STATUS["DEC-USE-WITHOUT-EFFECT"]["note"] += "。v0.565: UNRESOLVED_LEGEND_BODY_TRAINER_TARGET（LB1）のうち、つけて使う・特殊状態にする・マチス・払う・コインを投げる・2 匹以上を選べるトレーナーが、［でんせつのからだ］のポケモンに関わる場面を、CS-KYUURA-PLAY-TR163@1 の規約 PC-LEGEND-BODY-TRAINER-TARGET-ALL@1（選べて使える。トレーナーは使ったことになり、そのポケモンへの効果だけが起こらない。v0.260 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-FACE-UP-DECK"]["agreements"].append("AGR-PLAY-TR164-FACE-UP-DECK-LOOK-KEEPS-FACING")  # v0.566
DECISION_STATUS["DEC-FACE-UP-DECK"]["note"] += "。v0.566: UNRESOLVED_FACE_UP_DECK_LOOK_RETURN（FU5）のうち、おもてのカードがある山札の上を見て、もどす・並べ替える場面を、CS-KYUURA-PLAY-TR164@1 の規約 PC-FACE-UP-DECK-LOOK-KEEPS-FACING@1（おもてのカードはおもてのまま、うらのカードはうらのままもどす。並べ替えても、それぞれの向きは変えない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-FACE-UP-DECK"]["agreements"].append("AGR-PLAY-TR165-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN")  # v0.567
DECISION_STATUS["DEC-FACE-UP-DECK"]["note"] += "。v0.567: UNRESOLVED_FACE_UP_DECK_MOVE（FU6）のうち、「たたきつけろ!挑戦状」で、おもてになっている山札のカードを選ぶ場面を、CS-KYUURA-PLAY-TR165@1 の規約 PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN@1（選んだカードは、うらにして置く。お互いが出し終わったら、おもてにする）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ENERGY-READINGS"]["agreements"].append("AGR-PLAY-TR166-RAINBOW-AS-TYPED-OWN-FIELD")  # v0.568
DECISION_STATUS["DEC-ENERGY-READINGS"]["note"] += "。v0.568: UNRESOLVED_RAINBOW_ENERGY_TYPE（RB1）のうち、自分の控えについているカードを選ぶワザ・自分の場のカードをつけかえる特殊能力・［ガスのからだ］・［いなびかり］の場面を、CS-KYUURA-PLAY-TR166@1 の規約 PC-RAINBOW-AS-TYPED-OWN-FIELD@1（自分の場についているレインボーエネルギーは、「○」エネルギーカードとして数え、選べる。［いなびかり］は、手札のカードの種類を見るので、はたらかない。v0.429 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR167-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT")  # v0.569
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.569: UNRESOLVED_VERMILION_GYM_ATTACK_ORDER（VM1）のうち、ワザの説明が失敗を決めるワザ（マチスのオニスズメの「かまいたち」）で、クチバシティジムのコインを投げる場面を、CS-KYUURA-PLAY-TR167@1 の規約 PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1（ジムのコインを先に、「かまいたち」のコインをあとに投げる。ワザが失敗したら、「+10」も自分への 10 ダメージもない。v0.443 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR168-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON")  # v0.570
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.570: UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C34・C35）のうち、1 匹のポケモンに、違う「ダメージを受けたとき」の効果が 2 つ以上ある場面を、CS-KYUURA-PLAY-TR168@1 の規約 PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1（持ち主が順番を選ぶ。v0.368 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-ORDER-RULE"]["agreements"].append("AGR-PLAY-TR169-DAMAGE-TRIGGERS-EACH-DAMAGE")  # v0.571
DECISION_STATUS["DEC-ORDER-RULE"]["note"] += "。v0.571: UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS（C35・S7）のうち、同じポケモンが 1 つのワザで 2 回ダメージを受け、同じ「ダメージを受けたとき」の効果が 2 回はたらきうる場面（「いしなだれ」）を、CS-KYUURA-PLAY-TR169@1 の規約 PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1（受けるたびに 1 回ずつはたらく。「カウンター」「こうらがえし」は、そのとき受けたダメージで決める。「はんげきのツメ」は、トラッシュしたら終わる。v0.570 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["agreements"].append("AGR-PLAY-TR170-GOOP-GAS-REVERTS-SUPER-TRANSFORM")  # v0.572
DECISION_STATUS["DEC-SUPPRESSION-READINGS"]["note"] += "。v0.572: UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM（SV4）のうち、［すごいへんしん］のメタモンが変身しているときに、「まきちらせ!ベトベトガス」で力が消える場面を、CS-KYUURA-PLAY-TR170@1 の規約 PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM@1（メタモンにもどる。効果が終わっても、自動では変身しない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-LASTING-READINGS"]["agreements"].append("AGR-PLAY-TR171-ALL-CLEAR-POKEMON-EFFECTS-ONLY")  # v0.573
DECISION_STATUS["DEC-LASTING-READINGS"]["note"] += "。v0.573: UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS（ZC1）のうち、ポリゴンの「オールクリア」を使うときに、［へんしょく］で色を変えたポケモンか、プレイヤー・場の全体に続く効果がある場面を、CS-KYUURA-PLAY-TR171@1 の規約 PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY@1（ポケモンにかかっている効果（［へんしょく］で変わった色をふくむ）は消える。プレイヤーや場の全体に続いている効果は残る）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-TEXT-READINGS"]["agreements"].append("AGR-PLAY-TR172-BUZZAP-LOST-TARGET-KNOCKED-OUT")  # v0.577
DECISION_STATUS["DEC-TEXT-READINGS"]["note"] += "。v0.577: UNSUPPORTED_SECRET_PLAN_LOST_TARGET（v0.574 の 4 章）のうち、［エネエネ］のつける先に、自分の、「たねポケモン」でないうらのカードを選んだ場面を、CS-KYUURA-PLAY-TR172@1 の規約 PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1（うらのカードをトラッシュし、マルマインもきぜつして、エネルギーはどこにもつかない）として採用。ほかの場面・厳密側は未決のまま"
DECISION_STATUS["DEC-USE-WITHOUT-EFFECT"]["agreements"].append("AGR-PLAY-TR173-BUZZAP-AND-REMOVAL-COST-LOST-TARGET")  # v0.578
DECISION_STATUS["DEC-USE-WITHOUT-EFFECT"]["note"] += "。v0.578: UNSUPPORTED_SECRET_PLAN_LOST_TARGET（v0.574 の 4 章）のうち、「超エネルギーリムーブ」の条件に、自分の、「たねポケモン」でないうらのカードについたエネルギーカードを選んだ場面を、CS-KYUURA-PLAY-TR173@1 の規約 PC-BUZZAP-AND-REMOVAL-COST-LOST-TARGET@1（うらのカードごとトラッシュするので「はがしてすてる」を満たさず、相手のエネルギーははがせない。v0.577 の規約と入れかえ）として採用。ほかの場面・厳密側は未決のまま"

SAFETY_CONDITIONS = {
    "SC-CARD": "カードの消失・重複・不正な領域移動がない",
    "SC-SECRET": "秘密情報が受理可否・エラー・候補から漏れない",
    "SC-RNG": "乱数の結果や分布を都合よく変えない",
    "SC-OPTIONS": "合法な選択肢を黙って削らない",
    "SC-TEXT-SEAT": "原文と異なる結果、先攻・席による偏りが生じない（生じるなら明示して承認を受ける）",
    "SC-RECORD": "保存・復元・再生・監査に必要な情報を保持できる",
    "SC-HALT-KIND": "拒否と、処理済みの途中停止を混同しない",
}

PLAY_GROUPS = {
    "1": "明示的な規約を決めれば続行できる",
    "2": "プレイヤーの選択を実装すれば続行できる（誰がいつ選べるか自体が未裁定なら、まず 1 の判断が必要）",
    "3": "機能・データの追加が必要（モード切替だけでは解決しない）",
    "4": "計算方法・探索の改善が必要（枝を黙って削る・未探索を安全とみなす方法は採用案にしない）",
    "5": "両モードで保護・拒否が必要（情報漏れ・カード保存則の破損・壊れた状態・不正入力など）",
    "6": "対象外・将来拡張・追加確認待ち",
}

REACHABILITY = {
    "legal_sequence": "初期状態（new_game）からの合法な操作の列で発生を観測した（対戦の道具の記録）",
    "constructed_board": "構築した盤面（テスト専用の build_test_state など）で発生を確かめた、またはテストが発生を表明する。その盤面に合法な操作の列で着くかは別",
    "test_only_mutation": "テスト専用の改変（合成した登録表・状態の直接の書き換え）でだけ確かめた",
    "static_only": "定義・参照・raise を静的に確かめただけ（発生は未確認）",
    "unknown": "確かめていない（到達しないという意味ではない）",
}

STOP_MECHANISMS = {
    "command_rejection": "コマンドを受け付けない（複製の上で処理するので、渡した状態・乱数・ログは変わらない）。手番のプレイヤーはほかの操作を選べる。"
                         "決定への答え・準備の最後で、どの答えでも同じ止め方になるなら、答えのない決定を残さずにその前の状態で HALTED にする（engine._apply_once の共通処理）",
    "answer_rejection": "決定への答えの一部を受け付けない（ほかの答えは受け付ける）",
    "setup_halt": "対戦の準備で HALTED（終端。再開の操作はない）",
    "pokemon_check_halt": "ポケモンチェック・番の終わりの処理で HALTED（どの操作でも避けられないので、コマンドを拒否せずに止める。終端）",
    "deferred_interruption": "途中停止（DeferredShortage。そこまでのコイン・処理を残した終端の HALTED と interruption の記録。拒否ではない）",
    "dynamic_halt_conversion": "ほかのコードの拒否を、どの答えでも止まる決定・ポケモンチェックの途中で HALTED に変える経路（コードは元の拒否のもの）",
    "deck_validation": "デッキの検査で拒否（INVALID_DECK の問題の文。対戦は始まらない）",
    "internal_error": "内部例外（RuntimeError・StateIntegrityError など）。未対応・未裁定ではなく、エンジンの不具合か壊れた状態を示す",
    "not_raised": "現行コードでは投げない（コメント・履歴だけ）",
    "unclassified": "静的に止め方を決めなかった",
}

MODE_POLICY_STATUS = ("unconsidered", "proposal", "decision_required")  # 今回の台帳では approved・implemented・verified を使わない
EXISTING_BEHAVIOR_STATUS = ("user_approved", "implemented", "verified")

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# 研究の停止コード（固定研究基準の対応表 316 件）の族。メンバーはコードの UNRESOLVED_ を除いた名前。族は方針を書く単位で、コードの改名・分割はしない
# ---------------------------------------------------------------------------------------------------------------------------------------------------

FAMILY_MEMBERS = {
    "PF-USE-WITHOUT-EFFECT": """POTION_WITHOUT_DAMAGE POTION_UNDAMAGED_TARGET SWITCH_WITHOUT_BENCH GUST_WITHOUT_OPPONENT_BENCH COMPUTER_SEARCH_EMPTY_DECK
        ENERGY_RETRIEVAL_WITHOUT_TARGET POWER_HEAL_WITHOUT_DAMAGE POWER_SWITCH_WITHOUT_OPPONENT_BENCH POWER_DISCARD_WITHOUT_HAND TRAINER_WITHOUT_TARGET
        DEVOLUTION_SPRAY_WITHOUT_TARGET REVIVE_WITHOUT_TARGET POKEMON_FLUTE_WITHOUT_TARGET MR_FUJI_WITHOUT_BENCH SCOOP_UP_LAST_POKEMON SEARCH_TRAINER_WITHOUT_TARGET
        ENERGY_REMOVAL_WITHOUT_TARGET SUPER_POTION_UNDAMAGED_TARGET FULL_HEAL_SCOPE LAST_RESORT_WITHOUT_TARGET LAST_RESORT_UNDAMAGED_TARGET SABRINA_WITHOUT_TWO_POKEMON
        SABRINA_SOURCE_WITHOUT_ENERGY LT_SURGE_WITHOUT_BASIC ROCKET_GRUNT_WITHOUT_BENCH MISTYS_WISH_WITHOUT_HAND CELADON_GYM_WITHOUT_CONDITION FUCHSIA_GYM_WITHOUT_TARGET
        BLAINES_QUIZ_WITHOUT_POKEMON FULL_HEAL_WITHOUT_CONDITION MAX_REVIVE_WITHOUT_TARGET SUPER_ENERGY_RETRIEVAL_WITHOUT_TARGET ENERGY_STADIUM_WITHOUT_TARGET
        NINJA_GYM_WITHOUT_TARGET POKEMON_TOWER_TRAINER_WITHOUT_EFFECT SUPER_ROD_WITHOUT_TARGET TRAINER_UP_TO_WITHOUT_TARGET DEVOLUTION_SPRAY_HYPER_WITHOUT_TARGET
        MOOMOO_MILK_UNDAMAGED_TARGET ALL_PURPOSE_POWDER_WITHOUT_TARGET HEALING_FIELD_WITHOUT_DAMAGE SOLAR_POWER_WITHOUT_CONDITION ENGAGE_EMPTY_HAND
        POWER_COUNTER_MOVE_WITHOUT_COUNTERS POWER_COUNTER_MOVE_TO_SAME_POKEMON POWER_RETURN_WITHOUT_TARGET TIME_SHIFT_WITHOUT_TARGET TRANSPORT_WITHOUT_CARDS
        OLD_ROD_WITHOUT_TARGET MISTYS_CARE_WITHOUT_TARGET WANT_WITHOUT_TARGET FOSSIL_GUIDE_WITHOUT_TARGET FOSSILIZE_WITHOUT_TARGET POKEMON_TOWER_POWER_WITHOUT_EFFECT
        HELPING_HAND_WITHOUT_CONDITION THOUGHT_WAVE_MACHINE_WITHOUT_TARGET ENERGY_DRAIN_NO_ENERGY""",
    "PF-UP-TO-ZERO": """RECOVER_ZERO_ENERGY ENERGY_RETRIEVAL_ZERO_CHOICE DISCARD_ANY_NUMBER_ZERO ATTACH_FROM_DISCARD_ZERO BENCH_TARGETS_ZERO_CHOICE POWER_ZERO_CARDS
        NIGHTLY_GARBAGE_RUN_ZERO_CHOICE ROCKETS_TRAP_ZERO_CHOICE POKEDEX_UP_TO_ZERO SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE TRAINER_UP_TO_ZERO_CHOICE DISCARD_UP_TO_ZERO
        HEAL_UP_TO_ZERO""",
    "PF-STATED-COUNT-SHORT": """DISCARD_DECK_SHORT STATED_CARDS_SHORT MISTYS_WRATH_SHORT_DECK VIRIDIAN_GYM_ONE_COUNTER MASTER_BALL_SHORT_DECK DECK_TOP_SHORT
        ATTACK_DECK_TOP_SHORT POWER_DECK_TOP_SHORT FLASH_DECK_SHORT DRY_UP_WATER_ENERGY_SHORT THOUGHT_WAVE_MACHINE_ENERGY_SHORT""",
    "PF-SIMULTANEOUS-ORDER": """POKEMON_CHECK_SLEEP_COIN_ORDER TRANSPARENCY_COIN_ORDER MULTIPLE_DAMAGE_TRIGGERS KO_PREVENTION_ORDER POST_KNOCKOUT_POWERS_ORDER
        SPECIAL_POISON_OVERWRITE KOGA_POISON_ORDER ATTACK_CHECK_CONFUSION MULTIPLE_ATTACK_CHECKS VERMILION_GYM_ATTACK_ORDER BENCH_COIN_TRANSPARENCY_ORDER
        NINJA_TRICK_ATTACK_COIN_ORDER METAL_ENERGY_POWER_ORDER POKEMON_CHECK_BERRY_ORDER COLOR_REPLACEMENT_ORDER POKEMON_CHECK_CHAR_COIN_ORDER BABY_RULE_COIN_ORDER
        POISON_CHANGE_ORDER GROUP_POWER_COIN_ORDER MIND_GAMES_CHAOS_GYM_ORDER DAMAGE_GUARD_OVERLAP REFLECT_SHIELD_OVERLAP KO_SURVIVAL_OVERLAP TIME_TRAVEL_OVERLAP
        COLOR_MARKER_PRECEDENCE MAX_HP_SET_AND_INCREASE""",
    "PF-KNOCKOUT-TIMING": """POKEMON_CHECK_DOUBLE_KNOCKOUT COUNTERATTACK_DOUBLE_KNOCKOUT RETALIATION_DOUBLE_KNOCKOUT DESTINY_BOND_KNOCKOUT RETURN_IN_PLAY_TO_DECK_KNOCKOUT
        PHOENIX_GAS_SOURCE_KNOCKOUT DEVOLUTION_INTERMEDIATE_KNOCKOUT POKEMON_CHECK_MID_KNOCKOUT KO_SURVIVAL_TIMING FOCUS_BAND_TIMING TRANSFORM_REVERT_KNOCKOUT_TIMING
        KO_PREVENTION_ATTACK_EFFECT ENERGY_DRAIN_ATTACKER_KNOCKED_OUT MAX_HP_DROP EVOLUTION_HP""",
    "PF-EFFECT-TIMING": """DAMAGE_TRIGGER_TIMING DISCARD_ENERGY_TIMING SINKHOLE_TIMING SCRAM_TIMING SCRAM_POWER_RESTORED REFLECT_SHIELD_TIMING SHELL_ARMOR_TIMING
        TIME_TRAVEL_TIMING VINE_PULL_TIMING DARK_PULSE_TIMING RETREAT_REACTION_TIMING REPARALYSIS_RECOVERY_TURN BALLOON_BERRY_FAILED_RETREAT""",
    "PF-PROTECTED-TARGET-EFFECT": """PREVENTED_COIN_DAMAGE EVADED_EFFECT_COIN PREVENTED_EFFECT_COIN KEEP_VOIDED_DISCARD_COIN DISCARD_PROTECTED_COIN COUNTER_TRANSFER_PROTECTED
        KEEP_PROTECTED_TARGET LOCK_ON_PROTECTED_TARGET POWER_DAMAGE_PREVENTED DISCARD_PROTECTED_POWER_USE KEEP_DETACHED_ENERGY_DISCARD EFFECT_AFTER_NO_DAMAGE""",
    "PF-DAMAGE-SCOPE": """CONFUSION_DAMAGE_MODIFIERS BENCH_DAMAGE_WEAKNESS_RESISTANCE POWER_DAMAGE_WEAKNESS_RESISTANCE POISON_DAMAGE_RECEIVED_POWER
        MINEFIELD_DAMAGE_RECEIVED_POWER RAINBOW_DAMAGE_RECEIVED_POWER TRAINER_DAMAGE_REDUCTION DOUBLED_DAMAGE_POWER_DAMAGE DARKNESS_DAMAGE_RECEIVED_POWER
        POWER_DAMAGE_RECEIVED_POWER GROWL_NON_ATTACK_DAMAGE INFLATE_NON_ATTACK_DAMAGE REDUCED_DAMAGE_BENCH_TARGET MISTY_SELF_DAMAGE CHARITY_BELOW_ZERO
        HARD_SHELL_NONPOSITIVE LIGHTNING_BOLT_DEFENDER_UNITS CHOSEN_ACTIVE_EXTRA_DAMAGE DISCARDED_ENERGY_DAMAGE_BONUS COMMAND_DAMAGE_SCOPE PRIMAL_DREAM_DAMAGE_STEP
        CALMING_AROMA_RETALIATION""",
    "PF-ENERGY-TYPE": """EXTRA_ENERGY_COLORLESS RAINBOW_ENERGY_TYPE RAINBOW_ATTACH_AS_TYPE RAINBOW_AS_BASIC_ENERGY_CARD TRANSFORM_SPECIAL_ENERGY BUZZAP_ENERGY_CARD_TYPE
        BUZZAP_COLOR FERVOR_RAINBOW_ENERGY RAINBOW_RECOVER_AS_TYPE MIRACLE_ENERGY_AS_TYPE MIRACLE_ENERGY_UNDER_WIND MIRACULOUS_WIND_CONVERTED_ENERGY
        MIRACULOUS_WIND_ENERGY_BURN ENERGY_BURN_TRANSFER COLOR_CHANGED_ENERGY_CARD COLOR_EFFECT_CONTINUATION SHIFT_COLOR_DURATION RETREAT_COST_FLOOR RETREAT_OVERPAY
        TRANSFORM_ENERGY_COLOR_LIST SUPER_TRANSFORM_ENERGY_COLORS""",
    "PF-COPY-TRANSFORM": """COPIED_ATTACK TRANSFORM_ENERGY_COUNT TRANSFORM_COPIED_POWER TRANSFORM_MODIFIED_DEFENDER SHAPESHIFT_SUPPRESSED SHAPESHIFT_ENTRY_POWER SHAPESHIFT_AGAIN
        VIRTUAL_ONCE_ATTACK RECALL_WITHOUT_PRE_EVOLUTION_ATTACK RECALL_EARLIER_STAGE RECALL_TARGET_CHANGED RECALL_FORM DEVOLUTION_TARGET_DISGUISED BUZZAP_DISGUISED
        MIRROR_MOVE_RECEIVED_ATTACK MIRROR_MOVE_ATTACK_CONDITIONS MIRROR_MOVE_LASTING_EFFECT MIRROR_MOVE_NON_ATTACK SKETCH_PRESENCE SKETCH_COPIED_ATTACK
        ALL_CLEAR_ATTACK_SOURCE TRANSFORM_BABY TRANSFORM_REVIVED_BASIC TRANSFORM_BABY_AND_BASIC SUPER_TRANSFORM_TARGET SUPER_TRANSFORM_SOURCE_CHANGE
        SUPER_TRANSFORM_COPIED_POWER SUPER_TRANSFORM_SUPPRESSED_FORM ESP_COPIED_ATTACK_COINS PRE_EVOLUTION_ATTACK_STAGE PRE_EVOLUTION_ATTACK_CONDITIONS
        PERMITTED_ATTACK_HELD VIRTUAL_ASLEEP_ONLY_ATTACK REACTIVE_SWITCH_TRANSFORMED_ATTACKER""",
    "PF-HISTORY-LASTING": """ATTACK_LOCK_SOURCE_RETURNED MEAN_LOOK_SOURCE_EVOLVED LEAVE_LOCK_KNOCKOUT LEAVE_LOCK_NO_EFFECT LEAVE_LOCK_SCRAM JAW_CLAMP_SOURCE_RETURNED
        JAW_CLAMP_SOURCE_EVOLVED CLAMPING_JAW_SOURCE_DEVOLVED PERISH_SONG_RECEIVED_ATTACK EVOLVE_AFTER_DEVOLUTION POWER_REUSE_AFTER_DEVOLUTION REVIVED_BASIC_DEVOLVED
        STADIUM_REUSE_AFTER_REPLACEMENT STADIUM_REUSE_AFTER_RETURN FUCHSIA_GYM_AFTER_REPLACEMENT BLAINE_SECOND_ATTACH POISON_MIST_EARLIER_POISON POISON_MIST_SOURCE
        RETREAT_AFTER_CONFUSION_CLEARED ATTACH_AFTER_POWER_ATTACH""",
    "PF-TEXT-READING": """OPPONENT_POKEMON_COUNTERS SPEED_STAR_SCOPE PROTECTIVE_FLAME_SCOPE ATTACH_BLOCK_SCOPE ATTACH_TRIGGER_SCOPE IGNORED_EFFECTS_SCOPE FULL_RECOVERY_COUNTERS
        HYPER_TEXTURE_UNMARKED_TARGET ALL_CLEAR_OTHER_EFFECTS ALL_CLEAR_FOSSIL_IN_PLAY BUZZAP_OPPONENT_TARGET LUCKY_STADIUM_UNSTATED_REPEAT SELF_EXCLUDING_POWER_COPIES
        CONDUCTIVITY_MULTIPLE_SOURCES MISTYS_CARE_OPPONENT_LAPRAS SECRETE_POISON_TARGET HOT_PLATE_BABY_EVOLUTION NEO_TEXT_BASIC_BABY NEO_TEXT_EVOLUTION_CARD_BABY
        FOSSIL_EVOLVED_READING HELPING_HAND_CHOICE PERFORM_DAMAGE_PLACES HAND_TRAINER_LOCK_BORROW CHAOS_GYM_BORROWED_TURN STADIUM_ACTIVATION_UNDER_TRAINER_BAN
        NINJA_TRICK_UNDER_TRAINER_BAN LEGEND_BODY_TRAINER_TARGET VANISH_OTHER_ATTACHED SCOOP_UP_ATTACHED_TRAINER NINJA_TRICK_LEAVES_WITH_POKEMON
        MIND_GAMES_BLOCKED_TURN_END REVIVE_HAND_BASIC_ENTRY EVOLUTION_PERMISSION_FROM_DECK CHANGE_ABSENT_WEAKNESS_RESISTANCE""",
    "PF-REACTION-DURING-PROCESS": """FLEE_DURING_OWN_ATTACK BENCH_GUARD_RECOMPUTE BENCH_GUARD_ZERO_DAMAGE_REACTION REACTION_BY_KNOCKED_OUT_POKEMON REACTION_AFTER_KNOCKOUT
        REACTION_CONDITION_CHANGED ENTRY_POWER_DURING_ATTACK BOLT_DURING_OWN_ATTACK ATTACK_HAND_BENCH_REACTION HOWL_OUTSIDE_OWN_TURN""",
    "PF-POWER-SUPPRESSION": """STRANGE_GAS_NEW_POKEMON STRANGE_GAS_PROTECTED_POKEMON GOOP_GAS_NEW_POKEMON DARK_WAVE_NEW_POKEMON DARK_WAVE_PROTECTED_POKEMON
        DARK_WAVE_KNOCKED_OUT_POWER LEGEND_BODY_GOOP_GAS SCARE_SUPPRESSION_CYCLE STOPPED_POWER_HOLDER QUICKEN_EFFECT_SUPPRESSED PRIMAL_DREAM_SUPPRESSED""",
    "PF-SETUP-PLAY-AS-POKEMON": """MULLIGAN_COMPENSATION PLAY_AS_POKEMON_SETUP PLAY_AS_POKEMON_RETREAT BREEDER_ON_PLAY_AS_POKEMON MIND_GAMES_PLAY_AS_POKEMON""",
    "PF-HIDDEN-INFORMATION": """SECRET_PLAN_HIDDEN_PROPERTY SECRET_PLAN_MINEFIELD HOT_PLATE_FACE_DOWN FACE_UP_DECK_CHECK FACE_UP_DECK_HIDDEN_TAKE FACE_UP_DECK_PLACE_TOP
        FACE_UP_DECK_LOOK_RETURN FACE_UP_DECK_MOVE""",
    "PF-ESP-REDO": """ESP_OPPONENT_COIN_TOSS ESP_MULTIPLE ESP_HOLDER_NOT_SABRINAS ESP_LEFT_BEFORE_COIN""",
}

# 族の方針（案）。strict は STRICT-A・STRICT-B の両方。play は候補（具体的な対象・時点・範囲・結果の違い）。どれも未承認
_COMMON_REGRESSION = ["止めている場面で、案の結果（状態・乱数・ログ・観測）を固定した盤面で確かめる", "隣の止めない場面（境界の反対側）の受理が変わらないこと",
                      "厳密モードで今の止め方（コード・拒否か HALTED か・状態を変えないこと）が変わらないこと", "両方の席・先攻後攻を入れかえた同じ盤面",
                      "保存・復元のあとで同じ結果（方針の識別子を含む）", "twin_command_problems（秘密だけが違う盤面の比較）"]

FAMILIES = {
    "PF-USE-WITHOUT-EFFECT": {
        "title": "対象・効果がない場面でカード・特殊能力を使えるか",
        "question": "使う対象（ダメージ・控え・手札・山札・トラッシュの選べるカードなど）がないとき、または使っても何も起こらないときに使えるか。使えるなら、カードのトラッシュ・回数の消費・コインはどうなるか",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方（使う前に UNRESOLVED_* で拒否）を保つ", "STRICT-B": "STRICT-A と同じ（承認済みの利用者指定はない）"},
        "play_candidates": [
            {"id": "P-UWE-1", "rule": "使えない（使う前に拒否）を規約として固定する", "target": "族のコードごとに、そのカード・特殊能力だけ（コードをまたいで一括にしない）",
             "timing": "使う宣言の時点（コイン・費用の前）", "result_difference": "結果は今と同じ（拒否の種類が規約による IllegalAction 相当になるだけ）",
             "safety": {"SC-SECRET": "停止の条件が非公開の領域（山札・サイド）の中身に依存するコードでは採らない（PSP-ST1-DECK-ORACLE の漏れをそのまま残す）", "SC-OPTIONS": "規約として明示すれば黙った削除にならない"}},
            {"id": "P-UWE-2", "rule": "使える。効果の対象がない部分は何もせず、カードはトラッシュ・回数は消費・コインは説明どおり投げる",
             "target": "族のコードごとに、そのカード・特殊能力だけ", "timing": "使う宣言を受け付け、効果の解決で対象がない要素を飛ばす",
             "result_difference": "カードの消費・回数・乱数の消費が今と変わる。山札を探す効果では、探して見つからないことが公開の結果になる（実際の対戦と同じ）",
             "safety": {"SC-RNG": "コインを投げる説明では乱数を 1 回以上消費する（分布は変えない）", "SC-SECRET": "探す効果では、山札を見たプレイヤーにだけ見つからないことが分かる形にする",
                        "SC-RECORD": "何もしなかった要素をログに残す"}},
        ],
        "requirements": {"research": "kyuura の UQ-CARD-USE-WITHOUT-TARGET 系の論点（カードごとに別の問い。ほかのカードの答えを流用しない記録がある）",
                         "user_decision": "コードごとに P-UWE-1・P-UWE-2 のどちらか（DEC-USE-WITHOUT-EFFECT）",
                         "implementation": "P-UWE-2 は、使用の受け付け・効果のない要素の処理・ログの共通化。P-UWE-1 は規約の記録と拒否の種類だけ"},
        "risks": ["一括の規約にすると、文面が違うカード（「てよい」「ことができる」の有無）を同じに扱う", "非公開の領域に依存する止め方（ST1 の山札・FC1 のエネルギーアーク）は、P-UWE-1 でも漏れが残る"],
        "regression": _COMMON_REGRESSION + ["対象がちょうど 1 つ・0 の境界", "非公開の領域の中身だけが違う 2 盤面"],
        "mode_policy_status": "proposal",
    },
    "PF-UP-TO-ZERO": {
        "title": "「最大N」「好きなだけ」に 0 を含むか",
        "question": "「最大N枚」「好きなだけ」（「てよい」「ことができる」がない）で、選べるものがあるのに 0 を選べるか",
        "play_groups": ["1", "2"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方（0 の答えを UNRESOLVED_* で拒否し、1 以上の答えは受け付ける。選べるものがなければ使う前に止めるコードもある）を保つ",
                   "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [
            {"id": "P-UTZ-1", "rule": "0 を選べない（1 以上）を規約として固定する", "target": "コードごと", "timing": "決定への答え",
             "result_difference": "今と同じ受理の範囲（0 の答えの拒否が規約による拒否になる）", "safety": {"SC-OPTIONS": "規約として明示する（0 が合法かは未裁定なので、黙った削除にしない）"}},
            {"id": "P-UTZ-2", "rule": "0 を選べる（選択肢に 0 を加える）", "target": "コードごと", "timing": "決定への答え",
             "result_difference": "0 を選んだとき、手札・トラッシュ・場が今と変わらずに効果が終わる", "safety": {"SC-RECORD": "0 を選んだことを決定の記録に残す"}},
        ],
        "requirements": {"research": "kyuura の UQ-UP-TO-ZERO-CHOICE（カードごとの問い）", "user_decision": "DEC-UP-TO-ZERO", "implementation": "P-UTZ-2 は決定の min_choices の変更と、0 のときの続き"},
        "risks": ["選べるものがない場面（0 しかない）と、あるのに 0 を選ぶ場面を混同する"],
        "regression": _COMMON_REGRESSION + ["0・1・最大の答え", "選べるものがない場面"],
        "mode_policy_status": "proposal",
    },
    "PF-STATED-COUNT-SHORT": {
        "title": "説明の決まった数に、処理できる数が足りない",
        "question": "「N枚」「N個」と決まった数を処理する説明で、山札・手札・エネルギーなどが N より少ないとき、あるだけ処理するか・使えないか・処理しないか",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方（使う前の拒否。DU1・TW1 はコインのあとの途中停止）を保つ", "STRICT-B": "STRICT-A と同じ。ひかるバンギラスの USER-MOUNTAIN-CRUSH-MILL-UP-TO-DECK はそのカードのワザだけで、この族へ広げない"},
        "play_candidates": [
            {"id": "P-SCS-1", "rule": "あるだけ処理する", "target": "コードごと。どの要素の数か（引く・トラッシュする・選ぶ・もどす）を明記する", "timing": "その要素を処理する時点（数量のチェック地点）",
             "result_difference": "足りない分を処理しない。DU1・TW1 では途中停止をせずに続く", "safety": {"SC-CARD": "処理しなかった分のカードは元の領域に残る", "SC-SECRET": "足りないかの判定は公開の数だけを使う"}},
            {"id": "P-SCS-2", "rule": "足りなければ使えない（使う前に拒否）", "target": "コードごと", "timing": "使う宣言の時点",
             "result_difference": "今の使う前の拒否と同じ結果。DU1・TW1 は使う前に分からない数（コインの「おもて」の数）なので採れない",
             "safety": {"SC-SECRET": "数が非公開の領域の中身で決まるとき（エネルギーアークの山札の基本エネルギー）は採らない", "SC-HALT-KIND": "途中停止（処理済み）と使う前の拒否を混同しない"}},
        ],
        "requirements": {"research": "kyuura の UQ-STATED-COUNT-SHORT（カードごと）", "user_decision": "DEC-STATED-COUNT-SHORT", "implementation": "P-SCS-1 は数量のチェック地点（interruption.check_quantity）の分岐と、要素ごとのあるだけの処理"},
        "risks": ["ひかるバンギラスの指定を自動的に広げる", "数が非公開の情報で決まる場面の使う前の拒否（漏れ）"],
        "regression": _COMMON_REGRESSION + ["N−1・N・N+1 の数", "途中停止の記録（interruption）が残らないこと（P-SCS-1）"],
        "mode_policy_status": "proposal",
    },
    "PF-SIMULTANEOUS-ORDER": {
        "title": "同時に起こる処理・コインの順番と、順番を決める人",
        "question": "同じ時点の 2 つ以上の処理（コイン・反応・効果・どく状態の上書きなど）の順番、またはその順番を決めるプレイヤーが原典から決まらない",
        "play_groups": ["1", "2"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ（順番で結果・乱数の割り当てが変わる場面だけ止めるコードと、場面だけで止めるコードがある。コードごとに確かめる）",
                   "STRICT-B": "STRICT-A と同じ。USER-DESTRUCTIVE-FIRE-DECLARE-ORDER-UP-TO・USER-MIND-GAMES-OPTIONAL-BEFORE-COST はそれぞれのカードだけ"},
        "play_candidates": [
            {"id": "P-SO-1", "rule": "順番を席によらない規則で固定する（例: 番のプレイヤーの側から。ポケモンチェックのようにどちらの番でもない処理では、その番のプレイヤーを基準にする）",
             "target": "コードごと", "timing": "その処理の時点", "result_difference": "決めた順番で乱数を割り当てる",
             "safety": {"SC-TEXT-SEAT": "席（プレイヤー 0・1）で決める規則は採らない。番のプレイヤーを基準にしても先攻・後攻で偏りうるので、偏りを記録して承認を受ける",
                        "SC-RNG": "順番で同じ乱数の列の割り当てが変わるので、規則を保存と記録に残す"}},
            {"id": "P-SO-2", "rule": "順番をプレイヤーが選ぶ（選ぶ人を規約で決める）", "target": "コードごと", "timing": "その処理の前の決定",
             "result_difference": "決定が 1 つ増える。選ぶ人の規約（P-SO-1 と同じ判断）が先に要る", "safety": {"SC-SECRET": "選ぶ人に見えない情報で順番の候補が変わらないこと"}},
            {"id": "P-SO-3", "rule": "すべての順番で結果が同じなら続ける（それ以外は止める）", "target": "コードごと（すでにそうしているコードは除く）", "timing": "その処理の前",
             "result_difference": "結果が同じ場面だけ止めなくなる", "safety": {"SC-RNG": "コインの数・順番が違えば同じ結果とみなさない（乱数の消費まで比べる）"}},
        ],
        "requirements": {"research": "kyuura の順番の論点（UQ-POKEMON-CHECK-SLEEP-COIN-ORDER・UQ-TRANSPARENCY-COIN-ORDER・UQ-MULTIPLE-DAMAGE-TRIGGERS-ONE-ATTACK など）",
                         "user_decision": "DEC-ORDER-RULE（とくに両側ねむり DEC-SLEEP-COIN-ORDER、錯乱ジム×ちえくらべ DEC-CHAOS-GYM-MIND-GAMES）",
                         "implementation": "P-SO-2 は順番の決定。P-SO-3 は全順番の比べ（探索の上限に注意）"},
        "risks": ["席で決める規則による偏り", "P-SO-3 の比べで乱数の消費の違いを見落とす"],
        "regression": _COMMON_REGRESSION + ["順番で結果が変わる盤面と変わらない盤面"],
        "mode_policy_status": "proposal",
    },
    "PF-KNOCKOUT-TIMING": {
        "title": "きぜつ・同時のきぜつ・残りHPと最大HPの判定の時点",
        "question": "きぜつの判定の時点、同時のきぜつか（p.324）、きぜつを避ける効果・最大HPが下がったときの判定の時点が原典から決まらない",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ（勝ち負けが変わりうる）", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [
            {"id": "P-KO-1", "rule": "コードごとに読み方を 1 つ固定する（例: 「同時のきぜつとして p.324 の表で勝ち負けを決める」か「順に処理する」）", "target": "コードごと",
             "timing": "きぜつの判定", "result_difference": "サイド・勝ち負け・サドン・デスへの移り方が変わる",
             "safety": {"SC-TEXT-SEAT": "番のプレイヤーに有利な読み方を一律に採らない", "SC-RECORD": "勝ち負けの理由に規約の ID を残す"}},
        ],
        "requirements": {"research": "p.311・p.323〜325 の記録と kyuura の KO 系の論点", "user_decision": "DEC-KNOCKOUT-READINGS", "implementation": "judge の表・きぜつの処理の順番の分岐"},
        "risks": ["勝敗が変わる規約なので、影響が大きい", "サドン・デス（v0.134）の開始条件が変わる"],
        "regression": _COMMON_REGRESSION + ["p.311 の勝ち負けの表（tests/test_simultaneous_ko.py）", "サドン・デスへの移り方"],
        "mode_policy_status": "proposal",
    },
    "PF-EFFECT-TIMING": {
        "title": "効果・反応・状態の回復の時点",
        "question": "ダメージの前後・番の終わり・決定のあとなど、効果がはたらく時点が原典から決まらない",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-ET-1", "rule": "コードごとに時点を 1 つ固定する", "target": "コードごと", "timing": "そのコードが書く時点",
                             "result_difference": "時点によってダメージ・きぜつ・コインの順番が変わる", "safety": {"SC-RNG": "時点でコインの順番が変わるときは規約に順番も書く"}}],
        "requirements": {"research": "各コードの研究の記録", "user_decision": "DEC-TIMING-READINGS", "implementation": "時点ごとの処理の分岐"},
        "risks": ["1 つの規約がほかの効果の時点の前提を変える"], "regression": _COMMON_REGRESSION, "mode_policy_status": "proposal",
    },
    "PF-PROTECTED-TARGET-EFFECT": {
        "title": "無効・保護された対象への効果と、それを決めるコイン",
        "question": "ダメージ・効果を受けない対象（とうめい・かたまる・KEEP など）について、無効になった要素だけを決めるコインを投げるか、残りの効果を処理するか",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ（投げるかで乱数の続きが変わる）", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [
            {"id": "P-PT-1", "rule": "無効になった要素のコインは投げない", "target": "コードごと", "timing": "その要素", "result_difference": "乱数の続きが今の止める前の想定と変わる",
             "safety": {"SC-RNG": "投げる・投げないで後の乱数の割り当てが変わる。規約を保存に残し、比較の道具で区別する"}},
            {"id": "P-PT-2", "rule": "無効になった要素のコインも投げる（結果は使わない）", "target": "コードごと", "timing": "その要素", "result_difference": "乱数を消費する",
             "safety": {"SC-RNG": "P-PT-1 と同じ"}},
        ],
        "requirements": {"research": "kyuura の UQ-COIN-IN-NULLIFIED-ELEMENT・UQ-EFFECT-AFTER-NO-DAMAGE", "user_decision": "DEC-NULLIFIED-COINS", "implementation": "要素ごとのコインの扱い"},
        "risks": ["どちらの案も、厳密モードとプレイ用モードで同じ seed から乱数の列がずれる"], "regression": _COMMON_REGRESSION + ["コインのログ・乱数の状態の比べ"],
        "mode_policy_status": "proposal",
    },
    "PF-DAMAGE-SCOPE": {
        "title": "ダメージの計算に当てはめる範囲",
        "question": "弱点・抵抗力、ダメージを変える効果（プラスパワー・特殊能力・トレーナー）を、ワザ以外のダメージ・控えへのダメージ・自分へのダメージに当てはめるか",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-DS-1", "rule": "コードごとに当てはめる・当てはめないを固定する", "target": "コードごと（同じ形でも別のカードの問いとして扱う）", "timing": "ダメージの計算",
                             "result_difference": "受けるダメージ・きぜつが変わる", "safety": {"SC-TEXT-SEAT": "原文の説明と違う結果になりうるので、規約の記録に読み方を書く"}}],
        "requirements": {"research": "kyuura の UQ-NON-ATTACK-DAMAGE-MODIFIERS・UQ-BENCH-DAMAGE-WEAKNESS-RESISTANCE など", "user_decision": "DEC-DAMAGE-READINGS",
                         "implementation": "ダメージの段階の分岐"},
        "risks": ["道具の対戦で頻度が高い（こんらんのダメージとプラスパワー・ディフェンダー）ので、規約の影響が広い"], "regression": _COMMON_REGRESSION + ["ダメージの 5 段階の表"],
        "mode_policy_status": "proposal",
    },
    "PF-ENERGY-TYPE": {
        "title": "特殊エネルギー・色・エネルギーの数え方",
        "question": "レインボー・ミラクル・色を変える効果のエネルギーが、どのタイプ・基本エネルギーカードとして数えられるか、にげるの支払い方",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-EN-1", "rule": "コードごとに読み方を 1 つ固定する", "target": "コードごと", "timing": "エネルギーを数える・支払う時点",
                             "result_difference": "ワザを使えるか・ダメージ・トラッシュするカードが変わる", "safety": {"SC-OPTIONS": "支払い方の選択肢を減らす規約は、減らすことを明記する"}}],
        "requirements": {"research": "kyuura の UQ-SPECIAL-ENERGY-AS-TYPED-ENERGY など", "user_decision": "DEC-ENERGY-READINGS", "implementation": "色の読み方の探索（上限 256 は PF 外の技術上限）"},
        "risks": ["色の読み方の組が増え、UNSUPPORTED_COLOR_READINGS_LIMIT に当たる"], "regression": _COMMON_REGRESSION, "mode_policy_status": "proposal",
    },
    "PF-COPY-TRANSFORM": {
        "title": "コピー・変身・ばける・思い出す・オウムがえし",
        "question": "写したワザ・特殊能力の範囲、写す元・写した姿が変わったときの扱い",
        "play_groups": ["1", "3"], "depends_on": ["PF-RUNTIME-COPY-GAPS"],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-CT-1", "rule": "コードごとに読み方を固定し、写した処理を実装する", "target": "コード・写すワザの型の組（R7 の対応行列のセル）", "timing": "写す時点・使う時点",
                             "result_difference": "写せるワザ・特殊能力が増える",
                             "safety": {"SC-OPTIONS": "写す対象から外す（黙って候補を削る）方法は採らない", "SC-RECORD": "写した元・姿の記録を保存に残す"}}],
        "requirements": {"research": "kyuura の UQ-COPIED-ATTACK・UQ-TRANSFORM-SCOPE・UQ-SHAPESHIFT-SCOPE・UQ-RECALL-SCOPE・すごいへんしんの論点",
                         "user_decision": "DEC-COPY-SCOPE", "implementation": "UNSUPPORTED_COPIED_ATTACK などの実装の不足（PF-RUNTIME-COPY-GAPS）を先に埋める"},
        "risks": ["規約だけ決めても、写した処理が未実装なら止まる（モード切替では解決しない）"], "regression": _COMMON_REGRESSION + ["写す元の離脱・進化・退化"],
        "mode_policy_status": "proposal",
    },
    "PF-HISTORY-LASTING": {
        "title": "前の番の記録と、持続する効果の供給元の変化",
        "question": "持続する効果を与えたポケモンが山札にもどる・進化・退化・きぜつしたとき、前の番の記録をどう読むか",
        "play_groups": ["1", "3"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-HL-1", "rule": "コードごとに効果が続く・終わるを固定する", "target": "コードごと", "timing": "供給元が変わった時点",
                             "result_difference": "ワザ・にげるの制限が続くか終わるかが変わる", "safety": {"SC-RECORD": "旧形式の保存に記録がない場合は推測で埋めない（UNSUPPORTED_HISTORY_* のまま）"}}],
        "requirements": {"research": "各コードの研究の記録", "user_decision": "DEC-LASTING-READINGS", "implementation": "記録が足りない旧状態の扱い（PF-RUNTIME-DATA）"},
        "risks": ["記録の足りない旧保存状態で、空値・0 で代用する"], "regression": _COMMON_REGRESSION, "mode_policy_status": "proposal",
    },
    "PF-TEXT-READING": {
        "title": "説明の読み方・範囲",
        "question": "「相手のポケモン」「その他の効果」などの範囲、ネオの文面の分類、場の効果の範囲が原典から決まらない",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-TR-1", "rule": "コードごとに読み方を 1 つ固定する", "target": "コードごと（同じ言い回しでも別のカードの問いは別に決める）", "timing": "そのコードの時点",
                             "result_difference": "読み方による", "safety": {"SC-TEXT-SEAT": "後年の裁定・英語版の文面を根拠として持ち込まない（規約として記録する）"}}],
        "requirements": {"research": "各コードの研究の記録", "user_decision": "DEC-TEXT-READINGS", "implementation": "読み方ごとの分岐"},
        "risks": ["同じ言い回しの別のカードへ自動的に広げる"], "regression": _COMMON_REGRESSION, "mode_policy_status": "proposal",
    },
    "PF-REACTION-DURING-PROCESS": {
        "title": "ワザ・処理の途中の反応",
        "question": "ワザの途中・自分の番以外・きぜつしたあとに、反応する特殊能力・効果を使えるか",
        "play_groups": ["1", "3"], "depends_on": ["PF-RUNTIME-CONTINUATION"],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-RD-1", "rule": "コードごとに使える・使えないを固定し、使える場合は反応の続きを実装する", "target": "コードごと", "timing": "反応の時点",
                             "result_difference": "反応の決定が増える・なくなる", "safety": {"SC-HALT-KIND": "反応を黙って飛ばす実装をしない", "SC-SECRET": "反応の候補が非公開の情報で変わらないこと"}}],
        "requirements": {"research": "kyuura の UQ-REACTIVE-SWITCH-DURING-ATTACK など", "user_decision": "DEC-REACTION-READINGS", "implementation": "反応の継続（R6）"},
        "risks": ["使えないと決めても、使える場合の続きが未実装の経路は止まる"], "regression": _COMMON_REGRESSION + ["決定をまたぐ保存・復元"], "mode_policy_status": "proposal",
    },
    "PF-POWER-SUPPRESSION": {
        "title": "特殊能力を消す効果の範囲",
        "question": "ふしぎなガス・やみのはどう・まきちらせ!ベトベトガスなどが、新しく出たポケモン・保護されたポケモン・きぜつしたポケモンの特殊能力に及ぶか、循環するか",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-PS-1", "rule": "コードごとに及ぶ・及ばないを固定する（循環は固定した優先で切る）", "target": "コードごと", "timing": "特殊能力の判定",
                             "result_difference": "特殊能力の可否が変わる", "safety": {"SC-TEXT-SEAT": "循環を切る優先を席で決めない"}}],
        "requirements": {"research": "各コードの研究の記録", "user_decision": "DEC-SUPPRESSION-READINGS", "implementation": "判定の分岐"},
        "risks": ["循環の切り方が先攻・後攻で偏る"], "regression": _COMMON_REGRESSION, "mode_policy_status": "proposal",
    },
    "PF-SETUP-PLAY-AS-POKEMON": {
        "title": "準備の切り直しの補償・なにかの化石・ピッピ人形",
        "question": "両者が切り直したあとの補償の数え方、ポケモンとして出すトレーナーの準備・にげる・育て屋の扱い",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ（準備の HALTED は対戦を始められない）", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [
            {"id": "P-SU-1", "rule": "切り直しの補償の数え方を固定する（補償を数える単位: 相手の切り直しの総数か、両者の差か。引く時点: 最初のポケモンを置く前か後か）",
             "target": "UNRESOLVED_MULLIGAN_COMPENSATION（最初の対戦と延長戦の区間の両方）", "timing": "準備",
             "result_difference": "準備が HALTED にならず、手札の枚数が決まる", "safety": {"SC-TEXT-SEAT": "先攻・後攻（ジャンケンの勝ち負け）で偏らない数え方にする", "SC-RNG": "引く枚数で山札の残りが変わる"}},
            {"id": "P-SU-2", "rule": "なにかの化石・ピッピ人形を準備で出せる・出せないを固定する", "target": "UNRESOLVED_PLAY_AS_POKEMON_SETUP ほか", "timing": "準備・にげる・進化",
             "result_difference": "最初のポケモンの選択肢が変わる", "safety": {"SC-OPTIONS": "出せないとするなら規約として明記する"}},
        ],
        "requirements": {"research": "p.308 の準備の規定（切り直し）と、PF1〜PF3 の記録", "user_decision": "DEC-MULLIGAN-COMPENSATION・DEC-PLAY-AS-POKEMON",
                         "implementation": "準備の処理の分岐。延長戦の区間（v0.134）にも同じ規約を当てはめる"},
        "risks": ["通常の固定デッキでも起こる（道具の対戦で準備の HALTED を観測）ので、規約の影響が広い"], "regression": _COMMON_REGRESSION + ["延長戦の区間の準備"],
        "mode_policy_status": "proposal",
    },
    "PF-HIDDEN-INFORMATION": {
        "title": "うらのカード・おもての山札（フラッシュ）と秘密の情報",
        "question": "うらのカードの決まらない項目を読む処理、おもてのカードのある山札から引く・置く・見る処理の読み方",
        "play_groups": ["1", "5"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ（v0.135・v0.136 のクイズ・カードめくりゲームの使う前の保守的な止め方を含む）", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-HI-1", "rule": "FU3 などの読み方を固定する（例: おもてのカードを引く順番・公開の範囲）", "target": "コードごと", "timing": "山札を動かす時点",
                             "result_difference": "引けるカード・公開の範囲が変わる",
                             "safety": {"SC-SECRET": "受理・拒否・候補・理由の文が秘密に依存しないこと（twin_command_problems で確かめる）。v0.135・v0.136 の保守的な止め方は、読み方を決めたあとに両方の結果を確かめ直してから外す"}}],
        "requirements": {"research": "kyuura の UQ-FLASH-FACE-UP-DECK・UQ-FACE-DOWN-CARD", "user_decision": "DEC-FACE-UP-DECK", "implementation": "読み方ごとの山札の処理と、公開の範囲の観測"},
        "risks": ["読み方の規約で止めを外すと、v0.135・v0.136 で塞いだ漏れが別の形で戻る"], "regression": _COMMON_REGRESSION + ["v0.135・v0.136 の対のテスト"],
        "mode_policy_status": "proposal",
    },
    "PF-ESP-REDO": {
        "title": "ナツメのESPのやり直し",
        "question": "相手のコイン・2 枚以上の ESP・ナツメのポケモン以外・コインの前に離れた ESP の扱い",
        "play_groups": ["1"], "depends_on": [],
        "strict": {"STRICT-A": "今の止め方を保つ", "STRICT-B": "STRICT-A と同じ"},
        "play_candidates": [{"id": "P-ESP-1", "rule": "コードごとにやり直せる・やり直せないを固定する", "target": "コードごと", "timing": "コインの直後",
                             "result_difference": "やり直しの決定が増える・なくなる", "safety": {"SC-RNG": "やり直しで乱数をもう一度使う。都合のよい結果を選ぶ回数を規約に書く"}}],
        "requirements": {"research": "kyuura の UQ-ESP-REDO", "user_decision": "DEC-ESP-READINGS", "implementation": "ESP の決定の分岐"},
        "risks": ["やり直しの回数で結果の分布が変わる"], "regression": _COMMON_REGRESSION + ["コインのログ"], "mode_policy_status": "proposal",
    },
    # 表外のコード（エンジンの未対応・技術上限・データ）の族
    "PF-RUNTIME-REGISTRY": {
        "title": "登録・契約のガード（未登録・チェック不適合・旧契約）",
        "question": "登録表にない・チェックに合わない・旧契約の経路のコマンドやカード",
        "play_groups": ["5"], "depends_on": [],
        "strict": {"STRICT-A": "拒否を保つ", "STRICT-B": "拒否を保つ"},
        "play_candidates": [], "no_play_reason": "未登録・不正な登録の処理を推測で進めない（効果がないものとして扱わない）。通常対戦の対象 1,374 枚の登録とは別のガード",
        "requirements": {"research": "", "user_decision": "", "implementation": ""}, "risks": ["ガードを外すと、未登録のカードを効果なしで処理する"],
        "regression": ["不正な登録表・未登録のカードで拒否が変わらないこと"], "mode_policy_status": "proposal",
    },
    "PF-RUNTIME-COPY-GAPS": {
        "title": "コピー・オウムがえし・履歴の実装の不足",
        "question": "写したワザ・特殊能力の型、オウムがえしで返す型、必要な番の履歴がない",
        "play_groups": ["3"], "depends_on": [],
        "strict": {"STRICT-A": "拒否を保つ", "STRICT-B": "拒否を保つ"},
        "play_candidates": [], "no_play_reason": "実装の不足なので、モードを切り替えても処理できない。写す対象から外す・無効化して続ける方法は採らない",
        "requirements": {"research": "", "user_decision": "", "implementation": "コピーの対応行列（R7）。研究の論点（PF-COPY-TRANSFORM）と分ける"},
        "risks": ["無効化して続けると原文と違う結果になる"], "regression": ["行列のセルごとの動作・無効化・供給元・保存"], "mode_policy_status": "proposal",
    },
    "PF-RUNTIME-CONTINUATION": {
        "title": "決定・反応の継続の実装の不足",
        "question": "返すダメージ・おいうち・ワザの途中のエネルギーの反応・でんせつのからだ・ミラクルエネルギーなど、決定をまたぐ継続を表せない",
        "play_groups": ["3"], "depends_on": [],
        "strict": {"STRICT-A": "拒否を保つ", "STRICT-B": "拒否を保つ"},
        "play_candidates": [], "no_play_reason": "継続の状態がないので、モード切替では続けられない。反応を黙って飛ばさない",
        "requirements": {"research": "", "user_decision": "", "implementation": "共通の継続の状態と供給元の情報（R6）"},
        "risks": ["反応を飛ばすと、相手の選択肢を黙って削る"], "regression": ["各コードの最小の合法な経路・供給元の離脱・両席・保存と復元"], "mode_policy_status": "proposal",
    },
    "PF-RUNTIME-SEARCH-LIMIT": {
        "title": "先読み・探索・組合せの上限",
        "question": "先読み 4096 葉、裏のカードの割当 512、色の読み方 256、くろこげのコイン 6 枚、きのみ 3 個、無限のコインの先読み",
        "play_groups": ["4"], "depends_on": [],
        "strict": {"STRICT-A": "拒否・HALTED を保つ", "STRICT-B": "拒否・HALTED を保つ"},
        "play_candidates": [], "no_play_reason": "上限を超えた枝を黙って削る・未探索を安全とみなす方法は採用案にしない。同値類・相関による計算の改善は両モード共通の作業",
        "requirements": {"research": "", "user_decision": "上限を増やすかは別の判断（DEC-SEARCH-LIMITS）", "implementation": "R3・R4・R9"},
        "risks": ["上限で続ける（fail-open）と、答えのない決定や情報漏れを残す"], "regression": ["上限の前後（4095・4096・4097 など）", "旧完全探索との一致"], "mode_policy_status": "proposal",
    },
    "PF-RUNTIME-DATA": {
        "title": "属性・旧形式・最初のデッキの情報の不足",
        "question": "図鑑番号・身長がない、旧保存状態に履歴の場所・番の記録・デッキリストがない",
        "play_groups": ["3", "5"], "depends_on": [],
        "strict": {"STRICT-A": "拒否を保つ", "STRICT-B": "拒否を保つ"},
        "play_candidates": [], "no_play_reason": "値を推測で埋めない（0・空で代用しない）。データの追加（研究）と移行を分ける",
        "requirements": {"research": "図鑑番号の研究（v0.129 の USER-QUIZ-HEIGHT-OFFICIAL-ZUKAN の範囲の外）", "user_decision": "", "implementation": "新形式で値を持つ。旧形式は拒否か根拠のある変換"},
        "risks": ["推測した値で出題・計算する"], "regression": ["旧形式の読み込み"], "mode_policy_status": "proposal",
    },
    "PF-RUNTIME-GENERIC": {
        "title": "汎用の未裁定コード UNRESOLVED_RULING",
        "question": "選ぶと止める選択（unresolved_choices）の既定のコード。個別のコードを渡さない決定・答えの続きのない決定で使う",
        "play_groups": ["6"], "depends_on": [],
        "strict": {"STRICT-A": "拒否を保つ", "STRICT-B": "拒否を保つ"},
        "play_candidates": [], "no_play_reason": "どの問いの停止かがコードから分からないので、規約の対象にできない。発生した経路ごとに個別のコードを確かめる（追加確認待ち）",
        "requirements": {"research": "", "user_decision": "", "implementation": "発生した場合の経路の特定"}, "risks": ["一括で無視すると、どの問いを決めたのか記録できない"],
        "regression": [], "mode_policy_status": "unconsidered",
    },
}

RUNTIME_FAMILY = {
    "UNSUPPORTED_ACTION": "PF-RUNTIME-REGISTRY", "UNSUPPORTED_ATTACK": "PF-RUNTIME-REGISTRY", "UNSUPPORTED_POKEMON_POWER": "PF-RUNTIME-REGISTRY",
    "UNSUPPORTED_TRAINER": "PF-RUNTIME-REGISTRY", "UNSUPPORTED_EVOLUTION": "PF-RUNTIME-REGISTRY", "UNSUPPORTED_EVOLUTION_LINEAGE": "PF-RUNTIME-DATA",
    "UNSUPPORTED_LEGACY_PREFLIGHT": "PF-RUNTIME-REGISTRY", "UNSUPPORTED_CARD": "PF-RUNTIME-REGISTRY",
    "UNSUPPORTED_COPIED_ATTACK": "PF-RUNTIME-COPY-GAPS", "UNSUPPORTED_TRANSFORM_COPIED_POWER": "PF-RUNTIME-COPY-GAPS", "UNSUPPORTED_MIRROR_MOVE_ATTACK": "PF-RUNTIME-COPY-GAPS",
    "UNSUPPORTED_MIRROR_MOVE_EFFECT": "PF-RUNTIME-COPY-GAPS", "UNSUPPORTED_HISTORY_TURN_RECORD_MISSING": "PF-RUNTIME-COPY-GAPS",
    "UNSUPPORTED_ATTACK_SOURCE_LEFT_PLAY": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_BENCH_GUARD_OUTSIDE_ATTACK": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_DAMAGE_OPTION_ELEMENT": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_DAMAGE_REDUCTION_DECISION": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_DAMAGE_STEP_ORDER": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_ENERGY_DRAIN_DECISION": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_ENERGY_REACTION_DURING_ATTACK": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_ESP_CONTINUATION": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_LEGEND_BODY_PENDING_DISCARD": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_MAX_HP_DROP_DURING_ATTACK": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_MIRACLE_ENERGY_DURING_EFFECT": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_PURSUIT_DAMAGE_REACTION": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_ATTACH_TRIGGER_ORDER": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_SECRET_PLAN_LOST_TARGET": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_FACE_UP_DECK_PATH": "PF-RUNTIME-CONTINUATION", "UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER": "PF-RUNTIME-CONTINUATION",
    "UNSUPPORTED_PREFLIGHT_LIMIT": "PF-RUNTIME-SEARCH-LIMIT", "UNSUPPORTED_SECRET_PLAN_IDENTITIES": "PF-RUNTIME-SEARCH-LIMIT",
    "UNSUPPORTED_COLOR_READINGS_LIMIT": "PF-RUNTIME-SEARCH-LIMIT", "UNSUPPORTED_BERRY_ORDER_LIMIT": "PF-RUNTIME-SEARCH-LIMIT",
    "UNSUPPORTED_POKEMON_CHECK_CHAR_COINS": "PF-RUNTIME-SEARCH-LIMIT", "UNSUPPORTED_UNBOUNDED_COIN_PREFLIGHT": "PF-RUNTIME-SEARCH-LIMIT",
    "UNSUPPORTED_QUIZ_HEIGHT_WITHOUT_DEX": "PF-RUNTIME-DATA", "UNSUPPORTED_QUIZ_HEIGHT_NOT_AVAILABLE": "PF-RUNTIME-DATA",
    "UNSUPPORTED_HISTORY_DAMAGE_PLACE_UNKNOWN": "PF-RUNTIME-DATA", "UNSUPPORTED_SUDDEN_DEATH_INITIAL_DECK": "PF-RUNTIME-DATA",
    "UNSUPPORTED_DECISION": "PF-RUNTIME-DATA",  # v0.140: この版が扱えない決定の再開先（後の版・前の版の状態の写し。docs/prize-order-user-rule-v0.140.md 3 章）
    "UNSUPPORTED_CONVENTION_SET": "PF-RUNTIME-DATA",  # v0.142: この版が扱えない状態の規約集合（登録と合わない・知らない集合・旧状態として扱えない記録なし。docs/ruleset-foundation-v0.142.md 6 章）
    "UNRESOLVED_RULING": "PF-RUNTIME-GENERIC",
}

# 1 つのコードに、発生条件・対処の違う事例が混在するもの（コードは改名・分割しない。台帳の下位の事例として分ける）
CASES = {
    # v0.145（docs/poison-mist-play-po-v0.145.md。docs/poison-mist-play-policy-spec.md の proposed_cases）: PO3 を、発生源が場にいない記録と、場にいるまま力が消えた記録に分ける
    "UNRESOLVED_POISON_MIST_SOURCE": [
        {"case": "source-left", "sites": [lambda: _site_line("kyuura_engine/effects.py", '("source", POISON_MIST_SOURCE_CODE, POISON_MIST_SOURCE_LEFT_CASE)')],
         "condition": "中断のある［ポイズンミスト］の記録の発生源（場の番号）のポケモンが、ポケモンチェックの時点で場にいない", "secret_dependency": "public_only",
         "note": "続行規約 PC-POISON-MIST-SOURCE-LEFT@1（CS-KYUURA-PLAY-PO@1）の場面。厳密側は今のまま止める。道具の対戦で観測（v0.144 の仕様案の 7 局）"},
        {"case": "power-lost", "sites": [lambda: _site_line("kyuura_engine/effects.py", 'return "halt", POISON_MIST_SOURCE_CODE')],
         "condition": "中断のある記録の発生源のポケモンが、ポケモンチェックの時点で場にいる（かがくへんかガス・退化・へんしんなどで力が消えた・消えていた）", "secret_dependency": "public_only",
         "note": "続行規約はない（両方の集合で止める。QK1 と同じ形の問い）。道具の対戦では観測していない"},
    ],
    "UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET": [
        {"case": "deck", "sites": ["kyuura_engine/effects.py:17340", "kyuura_engine/effects.py:40040"],
         "condition": "山札に選べるカードがあると、配分を読まない下限（effects.deck_target_lower_bound）で確かめられない（エネルギー転送・ボスのやりかた・タケシの育て方・遺跡の石版）",
         "secret_dependency": "owner_known_pool",
         "note": "v0.137 で修正（PSP-ST1-DECK-ORACLE）。本人に見えない自分のカードの集合と公開の枚数だけで決める。分類の時点（基点 3e25ac5。sites は effects.py:17289・:39921）は"
                 "実際の山札を読み、山札とサイドのどちらにあるかで受理・拒否が変わった（depends_on_hidden）。v0.137 の記録の sites は effects.py:17330・:39969（v0.138 の編集で行がずれた）"},
        {"case": "discard", "sites": ["kyuura_engine/effects.py:17553"], "condition": "トラッシュにカードがない（リサイクル）", "secret_dependency": "public_only", "note": "トラッシュは公開"},
    ],
    "UNRESOLVED_STATED_CARDS_SHORT": [
        # v0.257: sites を今のコードから求める形にした（手書きの行番号は v0.138 のあと古くなっていた）。#deck-contents に、山札の中身で決まるワザの要素（てじな・「おもて」の数ぶん
        # 山札からつける・はらだいこ）を加えた（v0.256 までは、ワザの要素の場面を事例に書いていなかった。意味は変えていない）
        {"case": "deck-contents", "sites": [lambda: _site_line("kyuura_engine/effects.py", 'エネルギーアークで、「おもて」は最大 {self.coins}: {DECK_TARGET_UNCONFIRMED_DETAIL}'),
                                            lambda: _site_line("kyuura_engine/resolution/programs.py", 'message=f"てじなで、もどしたあとの山札の基本エネルギーカードが、もどした枚数より少ない'),
                                            lambda: _site_line("kyuura_engine/resolution/programs.py", 'エネルギーカードが「おもて」の数 {heads} 枚より少ないかもしれない（{DECK_PRECHECK_NOTE}）'),
                                            lambda: _site_line("kyuura_engine/resolution/programs.py", '山札の基本エネルギーカードが {self.cards} 枚より少ないかもしれない（{DECK_PRECHECK_NOTE}）')],
         "condition": ("選べる数が山札の中身で決まる: エネルギーアークで、山札の基本エネルギーカードがコインの枚数以上あると、配分を読まない下限（effects.deck_target_lower_bound）で"
                       "確かめられない。ワザの要素（てじな・「おもて」の数ぶん山札からつける・はらだいこ）で、山札の選べるカードが決まった数より少ない（かもしれない）"),
         "secret_dependency": "owner_known_pool",
         "note": "v0.137 で修正（PSP-FC1-ENERGY-ARK-ORACLE）。分類の時点（基点 3e25ac5。effects.py:31101）は実際の山札の枚数を読み、理由の文にも枚数を書いていた（depends_on_hidden）。v0.137 の記録の site は effects.py:31143（v0.138 の編集で行がずれた）。v0.257: sites を今のコードの行にし、ワザの要素の場面（v0.151 で配分を読まない確かめにした。てじなは v0.252 で途中停止）を加えた"},
        {"case": "public-counts", "sites": [lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, f"メンテナンスで、このカードを除く手札が'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, f"相手の場のどのポケモンにも、エネルギーカードが'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, "エネルギー増幅装置で、手札にエネルギーカードがない"'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, f"クルミで、引いたあとの手札が'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, "カツラのクイズ その2 で、このカードを除く手札がない"'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, "カードめくりゲームで、うらになっている相手のサイドがない"'),
                                            lambda: _site_line("kyuura_engine/effects.py", 'raise stated_none_rejection(state, "ロケット団の暗躍で、相手の手札がない"'),
                                            lambda: _site_line("kyuura_engine/resolution/programs.py", 'raise run.res.question("stated_cards_short", detail)'),
                                            lambda: _site_line("kyuura_engine/resolution/programs.py", 'raise UnsupportedError(question.code, f"{question.message}（ワザ {run.key}・ついているエネルギーカード {len(attacker.energy)} 枚。2 枚をはがす）")')],
         "condition": "手札・場・サイドの枚数・相手の手札の枚数・トラッシュなど、公開の領域で決まる（メンテナンス・超エネルギーリムーブ・クルミ・クイズ・カードめくりゲーム・ロケット団の暗躍・エネルギー増幅装置の手札と、ワザの要素（たつまき・控えを決まった数選ぶ・おにびあつめ・ラッキーたまご・おどろかす・バブルジャンプ））", "secret_dependency": "unchecked_per_site",
         "note": "数を読む領域は静的に公開（枚数）と読んだが、行ごとの比較プローブはしていない。v0.137・v0.138 で変えていない（v0.137 の記録の sites は 17440・18370・31207・31309・31895・31964・32026。v0.138 の編集で行がずれた）。v0.257: sites を今のコードの行にし、ワザの要素の共通の停止（programs.stated_choice_count）とバブルジャンプを加えた。超エネルギーリムーブの段階 2 の選ぶと止める選択（決定の unresolved_code）は行に数えていない"},
    ],
    "UNRESOLVED_TRAINER_UP_TO_WITHOUT_TARGET": [
        {"case": "amplifier-deck", "sites": ["kyuura_engine/effects.py:31232", "kyuura_engine/effects.py:31237"],
         "condition": "エネルギー増幅装置で、特殊エネルギーカードをもどすとき、もどしたあとの山札に基本エネルギーカードがあると、配分を読まない下限（effects.deck_target_lower_bound）で確かめられない"
                      "（使う宣言: 手札のエネルギーカードがどれもそうなら。段階 1 の答え: その特殊エネルギーカードを選ぶと）",
         "secret_dependency": "owner_known_pool",
         "note": "v0.138 で修正（PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE）。v0.137 まで（effects.py:31209・_blocked）は実際の山札に基本エネルギーカードがあるかを読み、使う宣言・段階 1 の答えの受理・拒否が"
                 "山札とサイドのどちらにあるかで変わった（depends_on_hidden）。基本エネルギーカードをもどす答えはいつも止めない"},
        {"case": "public-zones", "sites": ["kyuura_engine/effects.py:31081", "kyuura_engine/effects.py:34598"],
         "condition": "エネルギーチャージのトラッシュのエネルギーカード、育て屋さんの組の場のポケモン（どちらも公開の領域）", "secret_dependency": "public_only",
         "note": "v0.138 で変えていない（行ごとの比較プローブはしていない）"},
    ],
    "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE": [
        {"case": "draw", "sites": ["kyuura_engine/faceup.py"], "condition": "おもてのカードが上からの並びの途中にある山札から 2 枚以上を引く（いちばん上だけは止めない）",
         "secret_dependency": "public_only", "note": "印（face_up_count）は公開"},
        {"case": "quiz-precheck", "sites": ["kyuura_engine/effects.py quiz_draw_outcome_stop"], "condition": "クイズその1〜3・性格判定・カードめくりゲームを使う前に、正誤の両方の引き方を確かめて止める（v0.135・v0.136）",
         "secret_dependency": "public_only", "note": "保守的な制限: 片方の結果だけなら進められる場面も止める。漏れは修正済み（GAP-*-REJECTION-ORACLE）。FU3 は未解決"},
        {"case": "decision-halt", "sites": ["kyuura_engine/engine.py:874"], "condition": "決定への答えのどれでも FU3 などに当たる", "secret_dependency": "public_only",
         "note": "答えのない決定を残さず、その前の状態で HALTED"},
    ],
    # v0.143: 準備の 2 つのコードの事例の行は、手書きの行番号（v0.142 で古くなった engine.py:494・515）をやめ、今のコードの止める分岐の行から求める（``_site_line``）
    "UNRESOLVED_MULLIGAN_COMPENSATION": [
        {"case": "initial-setup", "sites": [lambda: _site_line("kyuura_engine/engine.py", 'stop_without_continuation(state, "UNRESOLVED_MULLIGAN_COMPENSATION"')],
         "condition": "最初の対戦の準備", "secret_dependency": "public_only", "note": "道具の対戦で観測（legal_sequence）"},
        {"case": "sudden-death-segment", "sites": [lambda: _site_line("kyuura_engine/engine.py", 'stop_without_continuation(state, "UNRESOLVED_MULLIGAN_COMPENSATION"')],
         "condition": "v0.134 の延長戦の区間の準備（同じ処理）", "secret_dependency": "public_only",
         "note": "延長戦の区間のまま HALTED。止まった状態からは延長戦を始める操作も受け付けない（docs/sudden-death-v0.134.md 6 章）"},
    ],
    "UNRESOLVED_PLAY_AS_POKEMON_SETUP": [
        {"case": "initial-setup", "sites": [lambda: _site_line("kyuura_engine/engine.py", "stop_without_continuation(state, PLAY_AS_POKEMON_SETUP_CODE, _setup_case(state))")],
         "condition": "最初の対戦の準備で、手札になにかの化石・ピッピ人形がある", "secret_dependency": "public_only", "note": ""},
        {"case": "sudden-death-segment", "sites": [lambda: _site_line("kyuura_engine/engine.py", "stop_without_continuation(state, PLAY_AS_POKEMON_SETUP_CODE, _setup_case(state))")],
         "condition": "延長戦の区間の準備（同じ処理）", "secret_dependency": "public_only", "note": ""},
        {"case": "setup-placement", "sites": [lambda: _site_line("kyuura_engine/engine.py", "stop_without_continuation(state, PLAY_AS_POKEMON_SETUP_CODE, SETUP_PLACEMENT_CASE)")],
         "condition": "準備（最初の対戦・延長戦の区間）の PlaceStartingPokemon で、ポケモンとして場に出せるトレーナーを最初のポケモンに選んだ（拒否）", "secret_dependency": "public_only",
         "note": "v0.143 で加えた事例（docs/play-policy-s2a-spec.md の proposed_cases）。厳密側は UnsupportedError、続行側（PC-SETUP-PLAY-AS-POKEMON）は NOT_BASIC_POKEMON の拒否"},
    ],
    "UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK": [
        {"case": "coin-evolve-self-from-deck",
         "sites": [lambda: _site_line("kyuura_engine/effects.py", "raise UnsupportedError(PERMISSION_FROM_DECK_STOP_CODE, _PERMISSION_FROM_DECK_DETAIL)")],
         "condition": "キョウのコクーンの［うか］の使う前の確かめで、山札にあるかもしれない同じ名前のカード（effects.possible_deck_cards）と組を作るか",
         "secret_dependency": "owner_known_pool",
         "note": ("v0.147 で配分を読まない確かめにした（docs/deck-content-prechecks-v0.147.md。PSP-DECK-CONTENT-PRECHECKS）。v0.146 まで（分類の時点の site は effects.py:12383）は実際の山札を読んだ"
                  "（depends_on_hidden_static）。この経路は比較プローブで確かめていない（［うか］のキョウのコクーンは「サカキの」ポケモンではなく許可を受けないので、今の写しでは GV1 は起こらない）。"
                  "v0.148: 許可を手で与えた構築盤面の双子で、受理・拒否・コード・理由の文が配分によらないことを確かめた（tests/test_attack_deck_evolution_preflight_v0_148.py PowerCocoonTest）")},
        {"case": "other", "sites": [], "condition": "そのほかの経路", "secret_dependency": "unchecked_per_site", "note": ""},
    ],
    "UNRESOLVED_SCRAM_TIMING": [
        {"case": "pokemon-check", "sites": ["kyuura_engine/procedures.py:312"], "condition": "ポケモンチェックの途中で残りHPが「10」を通る", "secret_dependency": "public_only", "note": "HALTED"},
        {"case": "command", "sites": [], "condition": "コマンドの処理の中（道具の対戦で拒否を観測）", "secret_dependency": "public_only", "note": "拒否"},
    ],
    # v0.198（docs/play-convention-tr8-v0.198.md）: RS1 を、「自分の番ごとに1回」のラッキースタジアムの別の個体（続行規約 PC-LUCKY-STADIUM-REPLACEMENT の場面）とそのほかに分ける。
    # 停止コードと理由の文は同じ。事例は effects.stadium_reuse_case（効果の登録の型 CoinDrawStadium・once_stated。カード ID では分けない）
    "UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT": [
        {"case": "lucky-once-stated-replacement",
         "sites": [lambda: _site_line("kyuura_engine/effects.py", "lookup, case = _stadium_reuse_lookup(state, player, stadium)")],
         "condition": ("場のカードと、この番にそのプレイヤーが使った同じ名前のカードのすべてが、「自分の番ごとに1回」のラッキースタジアム（CoinDrawStadium・once_stated）。"
                       "このカードの記録がなく、トレーナーの使用の禁止がない"),
         "secret_dependency": "public_only",
         "note": ("記録のカードの版は CardInstance.card_id（使ったときに場に表で出ていた）で、場所は読まない。v0.198 で、記録のカードを手札・山札へ移した双子で、判定と公開の記録が"
                  "所在・並びによらないことを確かめた（tests/test_play_convention_tr8_v0_198.py）")},
        {"case": "other",
         "sites": [lambda: _site_line("kyuura_engine/effects.py", "stop_without_continuation(state, STADIUM_REUSE_AFTER_REPLACEMENT_CODE, case)")],
         "condition": "そのほかの RS1（エネルギースタジアム・キョウの忍者ジム・いやしの野原・ラジオとうの入れかえ、PRN-027 を使った記録がある入れかえ）",
         "secret_dependency": "public_only", "note": ""},
    ],
}

# v0.137（docs/deck-search-oracle-v0.137.md）: 利用者の承認（2026-11-02「情報漏れ2件を先に修正すること」。厳密モードの定義・不足時の規約・プレイ用の規約の承認ではない）を受けて直した
# 2 項目の記録。発見の記録（found_in・trigger・reachability・impact）は分類の時点のまま残し、修正の内容・制限・検証を加える
V137_FIX_COMMON = {
    "fix": ("使う前の確かめを、実際の山札の候補の数から、配分を読まない下限 effects.deck_target_lower_bound に替えた。本人に見えない自分のカード（山札のうら・うらのサイド・見られない"
            "置いておくカード。effects.unseen_card_pool）のうち目的のカードが K 枚、山札の外の見えないカードが C 枚なら、山札に少なくとも max(0, K - C) 枚（鳩の巣の原理）。K は 2 つを合わせた"
            "集合（持ち主が所有するカードから見えるカードを除いたもの。デッキリストと両者が見た所有者の変更から持ち主が知っている）、C は公開の枚数だけで決まり、配分によらない。"
            "下限が必要な枚数に足りなければ、既存のコードのまま使う前に止める（理由の文は決まった文）"),
    "fix_limitations": ["実際には山札に目的のカードがあっても、下限が足りなければ使う前に止める（保守的な制限）",
                        "フラッシュでおもてにした山札のカード・過去に見た山札の内容は数えない（保守的）",
                        ("受理（使った事実は公開）は、相手・観戦者に「使ったプレイヤーの見えないカードのうち目的のカードが C + 必要な枚数以上ある」ことを伝える（分類の時点は「山札に必要な枚数以上ある」。"
                         "どちらも使ったプレイヤーの非公開の情報で、相手は試せない。docs/deck-search-oracle-v0.137.md 4.4 節）")],
    "fix_verification": ["tests/test_deck_search_oracle_v0_137.py（twin_command_problems に owner_knowledge を加えて、配分だけが違う状態を比べる）",
                         "docs/deck-search-oracle-v0.137.md 2 章（修正の前の再現: 構築盤面と、new_game からの合法な操作の列 seed 18・1）・10 章（検証）"],
    "status_basis": "v0.137 で漏れを修正。研究の論点（ST1・FC1）は未解決のまま。厳密モードの定義・プレイ用の規約は決めていない",
}
V137_FIX_ST1 = {**V137_FIX_COMMON, "fix_sites": ["kyuura_engine/effects.py SearchDeckTrainer.check_playable", "kyuura_engine/effects.py BenchNameGroupFromDeckTrainer.check_playable"]}
V137_FIX_FC1 = {**V137_FIX_COMMON, "fix_sites": ["kyuura_engine/effects.py CoinsSearchBasicEnergyPerHeads.check_playable"]}
# v0.138（docs/oracle-leak-fixes-v0.138.md）: 利用者の承認（2026-11-03「v0.137 で新たに見つかった 2 件の情報漏れを、モード共通の不具合として修正すること」。厳密モードの定義・プレイ用の
# 規約・検索の不足時の処理の承認ではない）を受けて直した 2 項目の記録。発見の記録（found_in・trigger・reachability・impact）は v0.137 のまま残し、修正の内容・制限・検証を加える
V138_FIX_COMMON = {
    "fixed_in": "v0.138（docs/oracle-leak-fixes-v0.138.md。基点 903a9bd）",
    "status_basis": "v0.138 で漏れを修正。研究の論点（GG1・MG1・DW1・UPZ2・ST1）は未解決のまま。厳密モードの定義・プレイ用の規約・検索の不足時の処理は決めていない",
    "fix_verification": ["tests/test_oracle_leak_fixes_v0_138.py（twin_command_problems に owner_knowledge を加えて、配分だけが違う状態を比べる。修正の前の木では failures 49・errors 18）",
                         "docs/oracle-leak-fixes-v0.138.md 2 章（修正の前の再現: 構築盤面と合法な操作の列）・9 章（検証）"],
}
V138_FIX_RUIN_WALL = {**V138_FIX_COMMON,
    "fix": ("使う前の確かめを、実際の山札の候補（bench_entry_unresolved。どれも止めるなら最後のカードの理由の文）から、配分を読まない下限 effects.bench_entry_unconfirmed に替えた。本人に"
            "見えない自分のカードのうち、アンノーン（たね）でベンチに出しても止めない（goop_gas_entry_check に当たらない）カードが U 枚、山札の外の見えないカードが C 枚なら、山札に少なくとも"
            "max(0, U - C) 枚（effects.deck_lower_bound_where。止めるかはカードの定義と公開の場の効果・持ち主だけで決まる）。1 より少なければ、止める効果のコード（GG1・MG1・DW1）と決まった文"
            "（コードの決まった理由 + effects.BENCH_ENTRY_UNCONFIRMED_DETAIL。カードの名前・uid・特殊能力の名前・枚数を書かない）で止める"),
    "fix_sites": ["kyuura_engine/effects.py bench_entry_unconfirmed・deck_lower_bound_where", "kyuura_engine/effects.py BenchNameGroupFromDeckTrainer.check_playable"],
    "fix_limitations": [("写しのアンノーンはどれも特殊能力を持つので、受理・拒否・コードは v0.137 と同じ（変わったのは理由の文だけ）。止めないカードと止めるカードが混ざる候補（今の写しにはない）では、"
                        "止めないカードが実際には山札にあっても下限が足りなければ止める（保守的な制限。共通処理のテストで確かめる）"),
                        "選んだあとの決定（山札をさがすので本人が見る）の選ぶと止める選択・理由の文は、今までどおり実際の山札の候補で決める",
                        "同じ bench_entry_unresolved を使う［INCREASE］の使う機会は変えていない（PSP-INCREASE-ENTRY-PW3-ORACLE。別の項目）"],
}
V138_FIX_AMPLIFIER = {**V138_FIX_COMMON,
    "fix": ("使う宣言・段階 1（手札からもどすカード）の UPZ2 の印（_blocked）を、実際の山札の基本エネルギーカードの有無から、配分を読まない下限 effects.deck_target_lower_bound に替えた。"
            "基本エネルギーカードをもどす答えは、もどしたカードが山札の基本エネルギーカードになるのでいつも止めない。特殊エネルギーカードをもどす答えは、下限が 1 以上のときだけ止めない。"
            "手札のエネルギーカードのどれも止める印なら使う前に止める（コードは UPZ2 のまま。理由の文は決まった文 effects.AMPLIFIER_UNCONFIRMED_REASON）"),
    "fix_sites": ["kyuura_engine/effects.py ReturnHandEnergyThenCoinSearchBasicEnergy._blocked・check_playable・resolve"],
    "fix_limitations": [("実際には山札に基本エネルギーカードがあっても、下限が 0 なら、特殊エネルギーカードをもどす答え（手札がそれだけなら使う宣言）を止める（保守的な制限。"
                        "サイド 6 枚の間は、見えない基本エネルギーカード 7 枚以上が要る）"),
                        ("受理（使った事実・もどしたカードは公開）は、相手・観戦者に「特殊エネルギーカードをもどしたなら、使ったプレイヤーの見えない基本エネルギーカードが C + 1 枚以上ある」ことを"
                        "伝える（v0.137 までは「山札に基本エネルギーカードがある」。どちらも使ったプレイヤーの非公開の情報で、相手は試せない。docs 5.4 節）")],
}
V137_NEW_FINDINGS = [
    {"id": "PSP-RUIN-WALL-BLOCKED-REASON-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.137 の作業（PSP-DECK-CONTENT-PRECHECKS の比較プローブ。基点 897103e）", **V138_FIX_RUIN_WALL,
     "summary": "遺跡の石版で、山札の候補のアンノーンがどれもベンチに出すと止めるカード（ベトベトガスの GG1 など）のとき、拒否の理由の文が最後に確かめた山札のカードの名前・uid を書く",
     "trigger": "BenchNameGroupFromDeckTrainer.check_playable（kyuura_engine/effects.py:39973）の bench_entry_unresolved の理由の文（goop_gas_entry_check の文はカードの uid・名前を含む）",
     "related_cards": ["neo2-054", "neo2-057"], "related_codes": ["UNRESOLVED_GOOP_GAS_NEW_POKEMON"],
     "reachability": {"status": "constructed_board",
                      "evidence": ["docs/deck-search-oracle-v0.137.md 9 章（見えないアンノーン[E]・[R] がサイド 1 枚と山札に分かれる 2 つの状態で、受理・コードは同じ、理由の文が違う）"],
                      "note": "合法な操作の列での再現はしていない。同じ bench_entry_unresolved を使うほかの経路（effects.py:36663・:40085・:40097）はプローブしていない"},
     "impact": "カードを使わずに、山札に（サイドではなく）どのアンノーンがあるかが理由の文から分かる。受理・拒否・コードは配分によらない（アンノーンはどれも特殊能力を持つので、止めるかは同じ）",
     "play_groups": ["5"], "mode_policy": "両モードで塞ぐ候補（修正は別の作業。v0.137 では変えていない）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
    {"id": "PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.137 の作業（同じ型の横断。基点 897103e）", **V138_FIX_AMPLIFIER,
     "summary": "エネルギー増幅装置（neo4-102）の使う前の UPZ2 の拒否が、基本エネルギーカードが山札とサイドのどちらにあるかで変わる（手札のエネルギーカードが特殊エネルギーだけのとき）",
     "trigger": "ReturnHandEnergyThenCoinSearchBasicEnergy.check_playable（kyuura_engine/effects.py:31209）・_blocked（山札に基本エネルギーカードがあるかを実際の山札で読む）",
     "related_cards": ["neo4-102"], "related_codes": ["UNRESOLVED_TRAINER_UP_TO_WITHOUT_TARGET"],
     "reachability": {"status": "constructed_board",
                      "evidence": ["docs/deck-search-oracle-v0.137.md 9 章（手札に無色2個エネルギーだけ、炎エネルギー 1 枚が山札の盤面は受理、サイドの盤面は UPZ2。twin_command_problems が段 0 で検出）"],
                      "note": "合法な操作の列での再現はしていない"},
     "impact": "カードを使わずに、山札に基本エネルギーカードがあるか（＝サイドにあるか）を知れる", "play_groups": ["5"],
     "mode_policy": "両モードで塞ぐ候補（修正は別の作業。v0.137 では変えていない）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]
# v0.138 の作業で、今回触った共通処理（bench_entry_unresolved）のまわりと PSP-DECK-CONTENT-PRECHECKS の残りを比較プローブで確かめて見つけた項目（修正していない。承認の範囲の外）
# v0.147（docs/deck-content-prechecks-v0.147.md）: 利用者の指示（2026-11-05「秘密の山札の内容によって、使う前の受理・拒否・理由が変わる処理」を一つの調査・修正単位として、両モード共通の不具合を直す。
# 新しい続行規約は採用しない）を受けて直した項目の記録。発見の記録（found_in・trigger・reachability・impact）は見つけた版のまま残し、修正の内容・制限・検証を加える
V147_FIX_COMMON = {
    "fixed_in": "v0.147（docs/deck-content-prechecks-v0.147.md。基点 b155a7d）",
    "fix_verification": ["tests/test_deck_content_prechecks_v0_147.py（twin_command_problems に owner_knowledge を加えて、配分だけが違う双子を 3 つの集合で比べる。修正の前の木では failures 40・errors 9）",
                         "docs/deck-content-prechecks-v0.147.md 2 章（修正の前の再現: 構築盤面の 10 の場面）・6 章（検証）"],
    "status_basis": "v0.147 で漏れを修正。研究の論点（PW3・DV2・GV1・RB2・GG1・H1）は未解決のまま。新しい続行規約は採用していない",
}
V147_LOWER_BOUND_LIMITS = [
    ("実際には山札に対象があっても、配分を読まない下限が 1 より少なければ使う前に止める（保守的な制限。サイドがうら 6 枚の間は、見えない対象が 7 枚以上要る。"
     "「アンノーン」・「サカキ」はデッキに 4 枚までなので、サイドを 3 枚以上取るまで使えない）"),
    ("受理（使った事実は公開）は、相手・観戦者に「使ったプレイヤーの見えない対象のカードが C + 1 枚以上ある」ことを伝える（v0.146 までは「山札にある」。相手は試せない）。"
     "山札を見たあとの決定の選べるもの・選ぶと止める選択は実際の山札（本人が山札をさがして見る私的な情報。観測には出さない）"),
    "フラッシュでおもてにした山札のカード・過去に見た山札の内容は数えない（v0.137 の共通処理と同じ。保守的）",
]
V147_FIX_INCREASE = {**V147_FIX_COMMON,
    "fix": ("使う機会の答えの確かめ（accept_problem）を、実際の山札の候補から、配分を読まない下限（effects.deck_target_lower_bound）と、ベンチに出しても止めないカードの下限"
            "（effects.bench_entry_unconfirmed。v0.138）に替えた（v0.137 の ST1・v0.146 の忍者ジムと同じ共通処理）。1 より少なければ決まった理由の文の PW3、止めないカードを確かめられなければ"
            "決まった理由の文の GG1 など"),
    "fix_sites": ["kyuura_engine/effects.py BenchNameGroupFromDeckOnEntry.accept_problem"],
    "fix_limitations": [*V147_LOWER_BOUND_LIMITS,
                        "v0.97 の組の対戦（席の両方・seed 0〜3 の 32 局）で［INCREASE］を使った回数は 9 → 0（docs/deck-content-prechecks-v0.147.md 5 章）"]}
V147_FIX_COCOON = {**V147_FIX_COMMON,
    "fix": ("使う前（コインの前）の GV1・DV2 の確かめを、実際の山札から、山札にあるかもしれないカード（effects.possible_deck_cards。山札のすべてのカードと山札の外の見えないカード。"
            "持ち主が知っている集合）に替えた（組を作るカードがあれば止める）。H1（進化したあとの HP がダメージ以下）は、止めるカードがあるかもしれず、止めないカードが山札にあることを"
            "配分を読まない下限で確かめられなければ止める"),
    "fix_sites": ["kyuura_engine/effects.py CoinEvolveSelfFromDeck.check_usable"],
    "fix_limitations": ["実際にはキョウのスピアーがサイドにだけあっても、退化した番の［うか］は DV2 で止める（保守的な制限。v0.146 までは山札になければ使えた）",
                        "GV1・H1 の経路は比較プローブで確かめていない（GV1 は今の写しでは起こらない。H1 の盤面は通常のダメージでは作れない）。同じ変更で配分を読まない確かめにした"]}

V138_NEW_FINDINGS = [
    {"id": "PSP-INCREASE-ENTRY-PW3-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A", **V147_FIX_INCREASE,
     "found_in": "v0.138 の作業（bench_entry_unresolved を使うほかの経路の比較プローブ。基点 903a9bd）",
     "summary": "アンノーンI（neo2-023）の［INCREASE］の使う機会の決定で「使う」を答えると、山札に「アンノーン」がない（サイドにある）ときだけ PW3 で拒否される",
     "trigger": "BenchNameGroupFromDeckOnEntry.accept_problem（実際の山札の候補を読む）→ offer_entry_power の unresolved_choices（観測には出ないが、答えの受理・拒否で分かる）",
     "related_cards": ["neo2-023"], "related_codes": ["UNRESOLVED_POWER_ZERO_CARDS"],
     "reachability": {"status": "constructed_board",
                      "evidence": [("C:/dev/kyuura-engine-verification-v0.138/scripts/probe_routes_v0138.py (a)（見えないアンノーン[E] 1 枚が山札／サイド 1 枚。手札のアンノーンI をベンチに出す → "
                                   "「使う」の答えが受理／UNRESOLVED_POWER_ZERO_CARDS。twin_command_problems が段 1 で検出。「使わない」の答えは同じ）"),
                                   "docs/oracle-leak-fixes-v0.138.md 7 章"],
                      "note": "合法な操作の列での再現はしていない。基点と v0.138 で出力は同じ（v0.138 の修正はこの経路を変えていない）"},
     "impact": "アンノーンI を出すたびに、山札にアンノーンがあるか（＝サイドにあるか）を、拒否のあと「使わない」を答え直すことで、費用なしに知れる。まきちらせ!ベトベトガスなどのもとでは"
               "アンノーンI 自体を出せない（GG1 など）ので、［INCREASE］の「どれも止める」の理由の文の経路には届かない",
     "play_groups": ["5"], "mode_policy": "両モードで直した（v0.147。v0.138 では変えていなかった）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
    {"id": "PSP-COCOON-DV2-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A", **V147_FIX_COCOON,
     "found_in": "v0.138 の作業（PSP-DECK-CONTENT-PRECHECKS の残りの比較プローブ。基点 903a9bd）",
     "summary": "キョウのコクーン（PMCG6-011）の［うか］の使う前の DV2（今の番に退化した）の拒否が、キョウのスピアーが山札とサイドのどちらにあるかで変わる",
     "trigger": "CoinEvolveSelfFromDeck.check_usable（実際の山札の「キョウのスピアー」を deck_evolution_devolved_pairs に渡す。山札になければ組がなく、受理）",
     "related_cards": ["PMCG6-011", "PMCG6-018"], "related_codes": ["UNRESOLVED_EVOLVE_AFTER_DEVOLUTION"],
     "reachability": {"status": "constructed_board",
                      "evidence": [("C:/dev/kyuura-engine-verification-v0.138/scripts/probe_routes_v0138.py (b)（キョウのスピアーを退化スプレーで 1 枚はがした（合法な操作）キョウのコクーン。"
                                   "見えないキョウのスピアー 1 枚が山札／サイド 1 枚。使う宣言が UNRESOLVED_EVOLVE_AFTER_DEVOLUTION／受理。twin_command_problems が段 0 で検出）"),
                                   "docs/oracle-leak-fixes-v0.138.md 7 章"],
                      "note": "合法な操作の列（new_game から）での再現はしていない。GV1（PERMISSION_FROM_DECK）・UNRESOLVED_EVOLUTION_HP の経路はプローブしていない"},
     "impact": "退化スプレーのあと、カードを使わずに（拒否は状態を変えない）、山札にキョウのスピアーがあるかを知れる",
     "play_groups": ["5"], "mode_policy": "両モードで直した（v0.147。v0.138 では変えていなかった）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]
# v0.143 の作業で見つけ、v0.144 で直した両モード共通の不具合（壊れた状態。情報漏れではない）
V144_FIXED_DEFECTS = [
    {"id": "PSP-SC2-POKEMON-CHECK-INTEGRITY", "entry_kind": "state_integrity_defect", "status": "fixed", "classification": "A",
     "found_in": "v0.143 の作業（PC-CHECK-KO-POINT の盤面の調べ。基点 7b1d2dd。docs/play-policy-s2a-v0.143.md 10 章）",
     "fixed_in": "v0.144（docs/sc2-integrity-fix-v0.144.md。基点 7548ba4）",
     "summary": ("ポケモンチェックのどくでかがくへんかガスの発生源がきぜつし、残りHP「10」で力が消えていた［ずらかる］の力がもどる盤面で、SC2 の問いをどくのダメージのあと（きぜつの判定の窓）に"
                 "確かめて止めたので、HP 以上のポケモンが場に残った HALTED になり、状態の確かめ（StateIntegrityError）が番を終えるコマンドを受け付けなかった（両方の集合で同じ）"),
     "trigger": "resolution/flow.py の _pokemon_check（scram_restored_question。ダメージのあと）。ポケモンチェックの 1・2 の確かめ（procedures._pokemon_check_plan）がこの問いを見ていなかった",
     "related_cards": ["PMCG3-007", "PMCG5-051"], "related_codes": ["UNRESOLVED_SCRAM_POWER_RESTORED"],
     "fix": ("同じ判定（effects.scram_restored_by_leaving。きぜつの判定の窓の問いと共通）を、ポケモンチェックの 1・2 の確かめで状態の複製の上で行い、ダメージを与える前に同じコード "
             "UNRESOLVED_SCRAM_POWER_RESTORED で止める（procedures._knockout_scram_restored_stop）。SC2 の答え（はたらくか）は決めない"),
     "fix_sites": ["kyuura_engine/effects.py scram_restored_by_leaving", "kyuura_engine/procedures.py _pokemon_check_plan・_knockout_scram_restored_stop",
                   "kyuura_engine/resolution/kernel.py scram_restored_question（判定を共通の関数に移しただけ。問いの文・コードは同じ）"],
     "intended_difference": ("報告された盤面: 内部エラー（StateIntegrityError）→ ダメージの前の HALTED（UNRESOLVED_SCRAM_POWER_RESTORED）。くろこげマーカーの「うら」で同じ盤面になる組がある"
                             "ときは、コインの前の確かめが見つけて、コインを投げる前に止める（v0.143 までは「うら」なら内部エラー、「おもて」なら続いた）"),
     "reachability": {"status": "constructed_board",
                      "evidence": ["tests/test_sc2_integrity_v0_144.py（構築の盤面。修正の前の木で StateIntegrityError）",
                                   "docs/sc2-integrity-fix-v0.144.md 3 章（合法な操作の列の探索 1,200 局で再現なし。到達しないとは判断しない）"],
                      "note": "合法な操作の列での再現はしていない"},
     "impact": "対戦が内部エラーで進まない（壊れた状態は残らない。コマンドの拒否なので渡した状態は変わらない）。情報漏れではない",
     "play_groups": ["5"], "mode_policy": "両モードで直した（モードによらない不具合）", "decision_refs": []},
]

# v0.146 で直した両モード共通の情報漏れ（v0.142 の共通規約の設計案の調査で見つけ、設計案の文書 7 章に記録していたもの。台帳には未登録だった）
V146_FIXED_LEAKS = [
    {"id": "PSP-NJ1-NINJA-GYM-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "共通規約の設計案の調査（docs/play-policy-family-plan.md 7 章。check_activation の横断の比較プローブ）",
     "fixed_in": "v0.146（docs/play-set-verification-v0.146.md 3 章。基点 e766149）",
     "summary": "キョウの忍者ジム（PR1-067）の使う前（コインの前）の NJ1 の拒否が、キョウのたねポケモンが山札とサイドのどちらにあるかで変わる",
     "trigger": "CoinBenchOwnerBasicFromDeckStadium.check_activation（v0.145 までは実際の山札の候補 deck_cards_matching を読んだ）",
     "related_cards": ["PR1-067"], "related_codes": ["UNRESOLVED_NINJA_GYM_WITHOUT_TARGET"],
     "fix": ("山札に選べるカードがあることを、配分を読まない下限（effects.deck_target_lower_bound）で確かめ、1 より少なければ決まった理由の文の NJ1（v0.137 の ST1 と同じ）。"
             "ベンチに出しても止めない（GG1）カードの確かめも、配分を読まない下限（effects.bench_entry_unconfirmed。v0.138）に替えた。ベンチに空きがないときの NJ1 は今までどおり"),
     "fix_sites": ["kyuura_engine/effects.py CoinBenchOwnerBasicFromDeckStadium.check_activation"],
     "fix_limitations": [("実際には山札にキョウのたねポケモンがあっても、下限が 0 なら NJ1（保守的な制限。サイド 6 枚のうらの間は、見えないキョウのたねポケモン 7 枚以上が要る。"
                          "v0.145 までは山札に 1 枚あれば使えた）"),
                         ("受理（使った事実は公開）は、相手・観戦者に「使ったプレイヤーの見えないキョウのたねポケモンが C + 1 枚以上ある」ことを伝える（v0.145 までは「山札にある」。"
                          "相手は試せない）。「おもて」のあとの決定の選べるものは実際の山札（本人が山札をさがして見る私的な情報。観測には出さない）"),
                         "写しのキョウのたねポケモンはどれも特殊能力を持たないので、GG1 の確かめ（bench_entry_unconfirmed）は今の写しでは止めない（修正の前も届かなかった）"],
     "reachability": {"status": "legal_sequence",
                      "evidence": ["tests/test_ninja_gym_oracle_v0_146.py（new_game からの列: seed 1 はキョウのドガースが山札、seed 17 はサイド。修正の前は受理／NJ1。双子で検出）",
                                   "docs/play-set-verification-v0.146.md 3 章（修正の前後の再現）"]},
     "impact": "カードを使わずに（拒否は状態を変えない）、毎番、山札にキョウのたねポケモンがあるか（＝サイドにあるか）を知れた",
     "play_groups": ["5"], "mode_policy": "両モードで直した（モードによらない不具合）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]

# v0.148（docs/attack-deck-evolution-preflight-v0.148.md）: 利用者の指示（2026-11-06「ワザの宣言前の先読みによる山札情報の漏れを、両モード共通の不具合として調査・修正」。新しい続行規約は
# 採用しない）を受けて直した PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE の修正の記録。発見の記録（found_in・summary・trigger・reachability・impact）は v0.147 のまま残す
V148_FIX_ATTACK = {
    "fixed_in": "v0.148（docs/attack-deck-evolution-preflight-v0.148.md。基点 8d4beff。v0.147 の最後 581d7e1 と同じ木）",
    "status_basis": ("v0.148 で漏れを修正。研究の論点（DV2・GV1・H1・PW4・NB2）は未解決のまま。新しい続行規約は採用していない。発見の時点の範囲（たきのぼりしんかの DV2・GV1）に加えて、"
                     "同じ先読みの経路の要素（つきのちから・必ず重ねるワザ・しんかのほうし・しんかのうた）の組・H1・PW4・NB2 を調べて直した"),
    "fix": ("resolution/programs.py の山札から進化カードを重ねる要素の、山札を見る前の確かめ（宣言の前の先読みが試す枝を含む）を、実際の山札から、山札にあるかもしれないカード"
            "（effects.searchable_deck_cards。山札にうらのカードがなければ山札だけ）と配分を読まない下限（effects.deck_choice_may_only_stop。v0.137・v0.138 の deck_lower_bound_where）に替えた。"
            "組（GV1・DV2）は、山札にあるかもしれないカードに組があれば止める。どのカードも選ぶと止める（H1・PW4）は、止めるカードが山札にあるかもしれず、止めないカードが山札にあることを"
            "下限で確かめられなければ止める。しんかのほうしは、先に重ねるポケモンの数だけ止めないカードを余分に確かめる（reserve）。理由の文は決まった文（場のポケモンの番号だけ。山札のカードの"
            "uid・名前・枚数・位置を書かない）。山札を見たあと（決定 SEARCH_DECK）の選べるもの・選ぶと止める選択は、今までどおり実際の山札で決める"),
    "fix_sites": ["kyuura_engine/effects.py searchable_deck_cards・deck_choice_may_only_stop・evolution_card_fits・possible_pair_detail・deck_evolution_candidates（cards）",
                  ("kyuura_engine/resolution/programs.py EvolveAttackerFromDeck（run・_required_run・_possible_only_stops）・EvolveFromDeck.run・EvolveChosenFromDeck（resume・"
                   "_possible_only_stops・_next の理由の文）・EachPlayerEvolvesFromDeck._pokemon_problem・baby_evolution_cards_possible")],
    "fix_limitations": [
        ("実際には止めるカードが山札になくても（サイドにだけあっても）止める（たきのぼりしんか・つきのちから・しんかのうたの DV2・GV1・NB2）。退化スプレーを使った番に、退化したポケモンから"
         "進化するカードが見えないカード（山札・うらのサイド・見えない置いておくカード）に 1 枚でもあれば、たきのぼりしんか・つきのちからは宣言の前に止まる"),
        ("実際には止めないカードが山札にあっても、配分を読まない下限が足りなければ止める（つきのちからの PW4・H1、必ず重ねるワザ・しんかのほうしの H1・PW4、しんかのうたのポケモンの選択）。"
         "うらのサイドが 6 枚の間は、止めないカードが見えないカードに 7 枚以上要る（たとえば、ベンチにわるいハクリューがいて、わるいカイリューを山札・サイドに入れたデッキのつきのちからは、"
         "ほかの進化カードがよほど多くないとサイドを取るまで宣言の前に止まる）"),
        "フラッシュでおもてにした山札のカード・過去に見た山札の内容は下限に数えない（v0.137 の共通処理と同じ。保守的）",
        ("しんかのうたのベイビィ（NB2）の確かめは、山札とサイド（おもてのサイドを含む）から、山札にあるかもしれないカード（見えない置いておくカードを含み、おもてのサイドを除く。山札に"
         "うらのカードがなければ山札だけ）に替えた。おもてのサイド・山札にうらのカードがないときのサイドのカードでは止めなくなった（山札から選べないカードで、緩めたのは選べないカードの扱いだけ）"),
        ("しんかのほうしで、先に重ねた進化カードが場の効果を変えて止める条件が変わった場合だけ、山札を見たあとの確かめ（_next）が止めることがある（今の写しでは当たる組み合わせを"
         "見つけていない。理由の文は決まった文）"),
    ],
    "fix_verification": [("tests/test_attack_deck_evolution_preflight_v0_148.py（双子を 3 つの集合で比べる。修正の前の木では failures 22・errors 9。errors は新しい関数・文書がないもの、"
                           "failures は双子の受理・拒否・コード・理由の文の違いと境界の違い）"),
                          ("tests/test_deck_content_prechecks_v0_147.py RemainingAttackLeakTest（v0.147 で漏れを記録したテストを、同じ盤面で漏れがないことを確かめる回帰テストに替えた）"),
                          "docs/attack-deck-evolution-preflight-v0.148.md 2 章（修正の前の再現）・7 章（検証）"],
}
# v0.149（docs/optional-deck-evolution-presence-v0.149.md）: 利用者の指示（2026-11-06「任意の山札進化で、検索の決定が出るかどうかから山札の内容が分かる問題」と「秘密領域の候補集合が見えない
# 置いておくカードを含めているか」を一つの限定タスクとして扱う。続行規約の追加・未裁定の解決はしない）を受けて直した記録。発見の記録（found_in・summary・trigger・reachability・impact）は
# v0.148 のまま残す
V149_FIX_PRESENCE = {
    "fixed_in": "v0.149（docs/optional-deck-evolution-presence-v0.149.md 2 章。基点 c399045。v0.148 の最後）",
    "status_basis": ("v0.149 で漏れを修正。新しい続行規約は採用していない。研究の論点は決めていない。たきのぼりしんか（任意）は 0〜1 枚の決定のまま、つきのちからは v0.84 の A3 と同じ選べるもののない"
                     "決定（0〜0 枚）。答えのあとの結果（進化した・しなかった）は場の公開の情報で、原文の処理が公開するもの（つきのちからは「のせる」なので、選べるカードがあれば進化する）"),
    "fix": ("resolution/programs.py の EvolveAttackerFromDeck.run（任意の経路）・EvolveFromDeck.run を、山札にカードがあれば選べる進化カードがなくても決定 SEARCH_DECK を出して答えを待つ形にした"
            "（山札が 0 枚なら今までどおり決定を出さずに evolve_from_deck_none。枚数は公開）。たきのぼりしんかの 0 枚の答えのログは、選ばなかった・選べるカードがなかったのどちらも "
            "evolve_from_deck_declined で、理由（reason の declined・no_target）は本人だけが見る（observation.PRIVATE_FIELDS。v0.84 のみずかきの deck_top_take_declined と同じ）。"
            "つきのちからの選べるもののない決定の答えのあとは、今までどおり evolve_from_deck_none と切る。決定の形の確かめ（EvolveFromDeckOnHeads.decision_problems）は、選べるカードがなければ 0〜0 枚"),
    "fix_sites": ["kyuura_engine/resolution/programs.py EvolveAttackerFromDeck（run・resume）・EvolveFromDeck（run・resume）",
                  "kyuura_engine/observation.py PRIVATE_FIELDS（evolve_from_deck_declined の reason）・PUBLIC_EVENTS（evolve_from_deck_declined を移した）",
                  "kyuura_engine/effects.py EvolveFromDeckOnHeads.decision_problems"],
    "fix_limitations": [
        ("対戦の流れの変化: 山札にカードがあって選べる進化カードがないとき、たきのぼりしんか・つきのちから（「おもて」）は決定を 1 つ待つ（v0.148 までは決定なしで進んだ）。対戦の記録の"
         "コマンドの並びが 1 つ増える。たきのぼりしんかのこの場合のログは evolve_from_deck_none から evolve_from_deck_declined（reason no_target）に変わった"),
        "決定の観測は、相手・観戦者には種類と決めるプレイヤーだけ（SEARCH_DECK は HIDDEN_COUNT_KINDS。選べるものの数・空であることは見せない。v0.148 までと同じ）",
        ("つきのちからの答えのあとの結果（進化した evolve・しなかった evolve_from_deck_none）は、相手・観戦者に見える。「のせる」（「てよい」がない）ので、選べるカードがあれば必ず進化する。"
         "この違いは原文の処理が公開する結果（v0.84 の A3・v0.105 の必ず重ねるワザと同じ区別）で、修正の対象ではない"),
    ],
    "fix_verification": [("tests/test_optional_deck_evolution_presence_v0_149.py（双子を 3 つの集合で比べる。山札とサイド・山札と持ち主に見えない置いておくカード。修正の前の木（c399045）で"
                           "決定の有無・0 枚の答えのあとのログが違う）"),
                          ("tests/test_attack_deck_evolution_preflight_v0_148.py DecisionPresenceNoLeakTest（v0.148 の RemainingDecisionPresenceLeakTest。expectedFailure の印を外し、"
                           "相手と観戦者の観測とログが同じことを確かめる通常のテストにした）"),
                          "docs/optional-deck-evolution-presence-v0.149.md 2 章（再現）・5 章（検証）"],
}
V149_FIX_POOL = {
    "fixed_in": "v0.149（docs/optional-deck-evolution-presence-v0.149.md 4 章。基点 c399045）",
    "status_basis": "v0.149 で漏れを修正。FV1・RB1・NB1 の研究上の問いは決めていない。止めるコードは同じで、止める条件の候補集合を持ち主が知る山札にあるかもしれないカードにした",
    "fix": ("熱血!（DiscardDeckTopThenReturnTypeEnergy.check_playable の FV1）・マスターボール neo（LookTopTakePokemonThenShuffle.check_playable の NB1）・［おたけび］"
            "（DiscardDeckTopAttachTypeEnergyThenEndTurn.accept_problem の RB1・ミラクルエネルギー）の候補集合を、山札とすべてのサイドから effects.searchable_deck_cards（山札・うらのサイド・"
            "持ち主に見えない置いておくカード。おもてのサイドを含まない。山札にうらのカードがなければ山札だけ）に替えた。山札の上からトラッシュするワザの hidden_deck_pool（FV1・マグマラッシュの"
            "数の範囲）は、トラッシュしたカードと effects.possible_deck_cards（トラッシュしたあとの山札にうらのカードがなくても、トラッシュする前はあったので searchable_deck_cards は使わない）。"
            "［おたけび］・hidden_deck_pool の理由の文は、レインボーエネルギーの uid を書かない決まった文にした"),
    "fix_sites": [("kyuura_engine/effects.py DiscardDeckTopThenReturnTypeEnergy.check_playable・LookTopTakePokemonThenShuffle.check_playable・"
                   "DiscardDeckTopAttachTypeEnergyThenEndTurn.accept_problem"),
                  "kyuura_engine/resolution/programs.py hidden_deck_pool・milled_type_energy（理由の文）"],
    "fix_limitations": [
        ("持ち主に見えない置いておくカード（くすぐりマシーンで置いた自分の手札）にだけ止めるカードがあっても止める（山札にあるかもしれない。過去に手札で見た情報は使わない。v0.137 の共通処理と"
         "同じ保守的な扱い）。くすぐりマシーンで手札を置かれた番に、手札にあったレインボーエネルギー・ベイビィポケモンカードで、熱血!・［おたけび］・マスターボール neo・山札の上からトラッシュする"
         "ワザが止まるようになった"),
        ("おもてのサイド（ロケット団参上!）にだけ止めるカードがあるときは止めなくなった（山札の上にありえない。v0.148 までは山札とすべてのサイドを数えて止めた。緩めたのは山札から"
         "トラッシュ・見ることのできないカードの扱いだけで、FV1・RB1・NB1 の問いの条件は変えていない）"),
    ],
    "fix_verification": [("tests/test_optional_deck_evolution_presence_v0_149.py HiddenSetAsideTwinTest・SetAsideBoundaryTest（構築盤面から相手のくすぐりマシーンを合法な操作で使った盤面。"
                           "修正の前の木（c399045）で、山札と置いておくカードの双子は 4 つとも受理・拒否が違い、山札とサイドの双子は 4 つとも同じ）"),
                          "docs/optional-deck-evolution-presence-v0.149.md 3 章・4 章"],
}
V150_FIX_PRESENCE = {
    "fixed_in": "v0.150（docs/deck-search-decision-presence-v0.150.md 3 章。基点 c4b90b4。v0.149 の最後）",
    "status_basis": ("v0.150 で漏れを修正。新しい続行規約は採用していない。研究の論点は決めていない。山札にカードがあれば（実際にさがすとき）、選べるカードがなくても決定を出して答えを待つ"
                     "（v0.84 の A3・v0.149 と同じ）。山札が 0 枚・コインの「うら」・控えがいない・つけられない（クリスタルビーム）など、公開の情報だけで決まる「さがさない」は今までどおり決定を出さない"),
    "fix": ("resolution/programs.py の BenchFromDeck・RevealPokemonFromDeck・RevealNamedPokemonFromDeck・RevealTrainerFromDeck・ReturnHandThenRevealEnergy（段階 2）・AttachFromDeck・"
            "AttachFromDeckToBench（両方の順番）と、effects.py の CoinEvolveSelfFromDeck（［うか］）を、山札にカードがあれば選べるカードがなくても決定を出す形にした。必ず選ぶ説明は、選べるものが"
            "あれば今までどおり（1〜1 など）、なければ選べるもののない決定（0〜0。effects.required_search_choices）。「てよい」の説明は 0〜1 のまま（最大の数を選べるものの数で小さくしない。"
            "「好きなだけ」「最大N枚」は今までどおり 0〜選べるものの数。選ぶ数は HIDDEN_COUNT_KINDS で決めるプレイヤーだけ）。「てよい」の 0 枚の答えは、選ばなかった・選べるものがなかったを"
            "同じ公開のログにし（bench_from_deck_declined・reveal_from_deck_declined・attach_energy_from_deck_none）、理由（reason）は本人だけが見る（observation.PRIVATE_FIELDS。"
            "attach_energy_from_deck_none は declined・no_candidates だけ本人だけ。公開の情報で決まる理由は全員に見える）。必ず選ぶ説明の選べるもののない決定の答えのあとは、今までどおり "
            "…_none と切る。決定の形の確かめ（各 AttackEffect.decision_problems・CoinEvolveSelfFromDeck.decision_problems）に、選べるもののない決定と、山札が 0 枚のときの決定の禁止"
            "（effects.empty_search_problems）を加えた"),
    "fix_sites": [("kyuura_engine/resolution/programs.py BenchFromDeck・RevealPokemonFromDeck・RevealNamedPokemonFromDeck・RevealTrainerFromDeck・ReturnHandThenRevealEnergy・AttachFromDeck・"
                   "AttachFromDeckToBench（run・resume・dry_choices）"),
                  "kyuura_engine/effects.py CoinEvolveSelfFromDeck（resolve・resume・decision_problems）・required_search_choices・empty_search_problems・16 の AttackEffect.decision_problems",
                  ("kyuura_engine/observation.py PRIVATE_FIELDS（bench_from_deck_declined・reveal_from_deck_declined の reason、attach_energy_from_deck_none の reason の一部）・PUBLIC_EVENTS"
                   "（3 つを移した）")],
    "path_classification": [
        ("再現して修正（構築盤面の双子。修正の前の木 c4b90b4 で決定の有無が違った）: BenchFromDeck（bench_from_deck_none の 1 か所。なかまをよぶ 5 枚・たすけをよぶ（闘）・ヤミカラス・"
        "ハネッコ・いっしょにあそぼ（必ず）・たすけをよぶ（タケシ・カスミ。「てよい」・コイン））、RevealTrainerFromDeck（おつかい 4 枚・おつきみ（「てよい」）・ひらめく（必ず））、"
        "RevealNamedPokemonFromDeck（くらげのむれ（「てよい」）・りゅうのきずな 2 枚（必ず））、RevealPokemonFromDeck（でんれい。必ず）、ReturnHandThenRevealEnergy（てじなの段階 2。必ず）、"
        "AttachFromDeck（ひなたぼっこ・じゅうでん 2 枚（「てよい」）・もえあがる 2 枚（必ず）・しおまねき（「最大3枚」。コイン））、AttachFromDeckToBench（エナジーサポート・あたためる。必ず）、"
        "CoinEvolveSelfFromDeck（［うか］。必ず。v0.149 で再現）"),
        ("調べた範囲で問題なし（修正の前から決定の有無が山札の中身によらない。v0.84 の A3 の形。双子で確かめた）: AttachFromDeckUpToNamedCount（せいでんき。attach_energy_from_deck_none の 2 か所は"
        "公開の情報（数 0・つけられない）と 0 枚の答え）、RevealTrainerFromDeck の heads_of（みんなでおどる）。AttachFromDeckByHeads（ゆうでん）・AttachBasicEnergyFromDeckToSelf（はらだいこ）"
        "の決定の有無も A3 の形（ただし宣言の前の FC1・RB2 が実際の山札を読む。別件 PSP-DECK-SEARCH-STOP-ORACLES）"),
        ("数え直し: attach_energy_from_deck_none は 6 か所で 5 つの要素（AttachFromDeck._none・AttachFromDeckToBench._none・AttachFromDeckUpToNamedCount の 2 か所・AttachFromDeckByHeads._none・"
        "AttachBasicEnergyFromDeckToSelf._none）。bench_from_deck_none は 1 か所（BenchFromDeck。12 のワザ）。reveal_from_deck_none は 4 か所（おつかいの RevealTrainerFromDeck を含む。"
        "v0.149 の「ほかの 3 か所」は RevealPokemonFromDeck・RevealNamedPokemonFromDeck・ReturnHandThenRevealEnergy）。同じ要素を使うワザは 1 つの経路として数えた"),
    ],
    "fix_limitations": [
        ("対戦の流れの変化: 山札にカードがあって選べるカードがないとき、上の経路は決定を 1 つ待つ（v0.149 までは決定なしで進んだ）。対戦の記録のコマンドの並びが 1 つ増える。「てよい」の経路の"
         "この場合のログは …_none から …_declined（reason no_target。ひなたぼっこ・じゅうでんは attach_energy_from_deck_none の reason no_candidates のまま）に変わった"),
        "決定の観測は、相手・観戦者には種類と決めるプレイヤーだけ（BENCH_FROM_DECK・SEARCH_DECK・ATTACH_FROM_DECK は HIDDEN_COUNT_KINDS。v0.149 までと同じ）",
        ("必ず選ぶ経路の答えのあとの結果（出した・加えた・つけた・進化した／しなかった）は、相手・観戦者に見える。選べるカードがあれば必ず選ぶので、この違いは原文の処理が公開する結果"
         "（v0.84 の A3・v0.149 のつきのちからと同じ区別）で、修正の対象ではない"),
        "ひなたぼっこ・じゅうでんの理由 declined・no_candidates が相手・観戦者に見えなくなった（公開の情報で決まる理由 attach_prevented・no_bench・no_heads・no_target・no_count は見える）",
    ],
    "fix_verification": [("tests/test_deck_search_decision_presence_v0_150.py（18 の経路の双子を 3 つの集合で比べる。山札とサイド・山札と持ち主に見えない置いておくカード（代表 3 つ）。"
                           "修正の前の木（c4b90b4）で決定の有無が違う）"),
                          ("tests/test_optional_deck_evolution_presence_v0_149.py OtherDecisionPresenceNoLeakTest（v0.149 の RemainingDecisionPresenceLeakTest。expectedFailure の印を外した）"),
                          "docs/deck-search-decision-presence-v0.150.md 2 章（経路の表）・4 章（再現）・5 章（検証）"],
}
# v0.147 で見つけた項目（docs/deck-content-prechecks-v0.147.md）。使う前の確かめの横断（check_playable・check_usable・accept_problem・check_activation・usage_problem と、そこから呼ぶ同じクラスのメソッド）で
# 山札の中身を読む 23 のメソッドを挙げ、山札だけを読む 8 クラスを双子の比較プローブで確かめた。v0.138 までに分けた 2 項目のほかの 6 クラスを 1 つの項目にまとめる
V147_NEW_FINDINGS = [
    {"id": "PSP-POWER-PRECHECK-DECK-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.147 の作業（PSP-DECK-CONTENT-PRECHECKS の残りの横断と比較プローブ。基点 b155a7d）", **V147_FIX_COMMON,
     "summary": ("特殊能力の使う前（使う宣言・使う機会の答え。コインの前・山札を見る前）の PW3・RB2 の拒否が、対象のカードが山札とサイドのどちらにあるかで変わる"
                 "（しんかのひかり・てしたをよぶ・［ボスをよぶ］・［FIND］・［JOIN］・［YIELD］・［GIVE］・ファイヤーブースト）"),
     "trigger": ("SearchEvolutionCardToHand.check_usable・BenchBasicsFromDeckOnEntry.accept_problem・SearchNamedTrainerOnEntry.accept_problem・"
                 "SearchDeckWithBenchLettersToHand.check_usable・CoinAttachEnergyFromDeckToOwnPokemon.check_usable（実際の山札の候補を読む）、"
                 "CoinAttachFromDeckOnEntry.accept_problem（実際の山札のレインボーエネルギーを読み、理由の文に uid を書く）"),
     "related_cards": ["PMCG4-052", "PMCG4-053", "PMCG6-071", "neo2-026", "PRN-034", "neo3-033", "neo4-062", "PF1-006"],
     "related_codes": ["UNRESOLVED_POWER_ZERO_CARDS", "UNRESOLVED_RAINBOW_ATTACH_AS_TYPE"],
     "fix": ("山札に対象があることを読む確かめは、配分を読まない下限（effects.deck_lower_bound_where・deck_target_lower_bound）が 1 より少なければ同じコードで止める（理由の文は決まった文）。"
             "山札にあると止めるレインボーエネルギーは、山札にあるかもしれないカード（effects.possible_deck_cards）にあれば止める（ファイヤーブースト）。［YIELD］は、止めない「超」エネルギーカードを"
             "下限で確かめられなければ、山札にあるかもしれないカードにレインボーエネルギーがあれば RB2、なければ PW3（どちらも持ち主が知っている集合で決まる）"),
     "fix_sites": [("kyuura_engine/effects.py SearchEvolutionCardToHand.check_usable・BenchBasicsFromDeckOnEntry.accept_problem・SearchNamedTrainerOnEntry.accept_problem・"
                    "SearchDeckWithBenchLettersToHand.check_usable・CoinAttachEnergyFromDeckToOwnPokemon.check_usable・CoinAttachFromDeckOnEntry.accept_problem")],
     "fix_limitations": [*V147_LOWER_BOUND_LIMITS,
                         "ファイヤーブーストは、レインボーエネルギーがサイドにだけあっても止める（保守的な制限）",
                         ("たねポケモンの少ないデッキ（v0.43 の L43 はたねポケモン 8 枚）では、サイドがうら 6 枚の間はてしたをよぶをほとんど使えない（v0.43 の組の 48 局のポケモン育て屋さんの"
                          "経路 2 回は、どちらも使わない答えになった）")],
     "reachability": {"status": "constructed_board",
                      "evidence": ["tests/test_deck_content_prechecks_v0_147.py（TwinTest。対象 1 枚が山札／サイド。修正の前の木で受理／PW3 など）", "docs/deck-content-prechecks-v0.147.md 2 章"],
                      "note": "合法な操作の列（new_game から）での双子の再現はしていない"},
     "impact": "カードを使わずに（拒否は状態を変えない）、山札に対象のカードがあるか（＝サイドにあるか）を知れた。使う機会の答えは、拒否のあと「使わない」を答え直せた",
     "play_groups": ["5"], "mode_policy": "両モードで直した（モードによらない不具合）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
    {"id": "PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.147 の作業（使う前の確かめの横断で、ワザの宣言の前の先読みも山札を読むことを確かめた。基点 b155a7d）", **V148_FIX_ATTACK,
     "summary": "山札から進化カードを重ねるワザ（たきのぼりしんかなど）の宣言の拒否（DV2・GV1）が、進化カードが山札とサイドのどちらにあるかで変わる。理由の文に山札の進化カードの uid を書く",
     "trigger": ("ワザの宣言の前の先読み（resolution/preflight）が、resolution/programs.py の山札から重ねる要素（EvolveFromDeck.run・たきのぼりしんかの run・進化の歌の _pokemon_problem）の"
                 "deck_evolution_permission_pairs・deck_evolution_devolved_pairs（実際の山札）を通り、問いがあれば宣言を拒否する"),
     "related_cards": ["PMCG4-020"], "related_codes": ["UNRESOLVED_EVOLVE_AFTER_DEVOLUTION", "UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK"],
     "reachability": {"status": "constructed_board",
                      "evidence": [("tests/test_deck_content_prechecks_v0_147.py（RemainingAttackLeakTest。ギャラドスを退化スプレーではがしたコイキング（ロケット団）。見えないギャラドス 1 枚が"
                                    "山札／サイド。たきのぼりしんかの宣言が UNRESOLVED_EVOLVE_AFTER_DEVOLUTION／受理）"), "docs/deck-content-prechecks-v0.147.md 4 章"],
                      "note": ("合法な操作の列での再現はしていない。H1（HP）・PW4（場に出たときの特殊能力）・NB2（ベイビィ）など、同じ要素の山札の中身を読むほかの問いはプローブしていない"
                               "（v0.105 の self_deck_evolution_open_question は、必ず重ねるワザの問いを山札によらず決めるが、任意のワザの組で止める経路は変えていない）")},
     "impact": "ワザを使わずに（拒否は状態を変えない）、山札に進化カードがあるかと、その uid を知れる",
     "play_groups": ["5"], "mode_policy": "両モードで直した（v0.148。v0.147 では、ワザの先読みの経路は範囲が広がるので変えていなかった）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]
# v0.148 で見つけた項目（docs/attack-deck-evolution-preflight-v0.148.md 6 章）。宣言の前の先読みの修正の確かめの途中で、受理したあと（山札をさがし始めたあと）の観測の違いを見つけた（修正していない）
V148_NEW_FINDINGS = [
    {"id": "PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.148 の作業（PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE の修正の確かめ。基点 8d4beff）", **V149_FIX_PRESENCE,
     "summary": ("任意の山札からの進化（たきのぼりしんか・つきのちから）は、宣言を受理したあと、山札に選べる進化カードがなければ決定を出さずにログ evolve_from_deck_none で進む。"
                 "決定があるか・ログが相手・観戦者に見えるので、選べる進化カードが山札にあるか（＝サイドなどにあるか）が伝わる"),
     "trigger": ("resolution/programs.py EvolveAttackerFromDeck.run（required でない経路）・EvolveFromDeck.run の「選べるものがなければ決定を出さない」分岐。必ず重ねるワザ（required）は "
                 "v0.84 の A3（選べるもののない決定を出して答えを待つ）で、この分岐はない"),
     "related_cards": ["PMCG4-020", "PMCG5-060"], "related_codes": [],
     "reachability": {"status": "constructed_board",
                      "evidence": [("tests/test_attack_deck_evolution_preflight_v0_148.py（RemainingDecisionPresenceLeakTest。expectedFailure。ロケット団のコイキングのギャラドス・エリカのピッピの"
                                    "エリカのピクシー 1 枚が山札／サイド。受理のあとの相手の公開の情報が違う）"), "docs/attack-deck-evolution-preflight-v0.148.md 6 章"],
                      "note": "合法な操作の列での再現はしていない。宣言の受理・拒否は配分によらない（v0.148）。違うのは受理のあとの観測（山札をさがし始めたあと）"},
     "impact": "相手・観戦者が、ワザを使ったプレイヤーの山札に選べる進化カードがあるか（なければサイドなどにある）を知れる。使ったプレイヤー本人は山札を見るので、本人への漏れではない",
     "play_groups": ["5"], "mode_policy": "両モードで直した（v0.149。v0.148 では、決定の流れ・対戦の記録が変わるので変えていなかった）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]
# v0.149 で見つけた項目（docs/optional-deck-evolution-presence-v0.149.md）
V149_NEW_FINDINGS = [
    {"id": "PSP-HIDDEN-SET-ASIDE-DECK-POOL", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.149 の作業（v0.148 の 8 章の残り「熱血!・おたけび・マスターボール・hidden_deck_pool は見えない置いておくカードを数えない」の確かめ。基点 c399045）", **V149_FIX_POOL,
     "summary": ("熱血!・マスターボール neo・［おたけび］・山札の上からトラッシュするワザ（hidden_deck_pool）の使う前・宣言の前の確かめ（FV1・NB1・RB1）が、山札とすべてのサイドだけを候補にし、"
                 "持ち主に見えない置いておくカード（くすぐりマシーン）を含まない。止めるカードが山札と置いておくカードのどちらにあるかで受理・拒否が変わる。［おたけび］・hidden_deck_pool は"
                 "理由の文に見えないレインボーエネルギーの uid を書く"),
     "trigger": ("DiscardDeckTopThenReturnTypeEnergy.check_playable・LookTopTakePokemonThenShuffle.check_playable・DiscardDeckTopAttachTypeEnergyThenEndTurn.accept_problem・"
                 "programs.hidden_deck_pool（v0.148 までは (*deck, *prizes)）"),
     "related_cards": ["GD5-021", "NIP1-021", "NIP2-022", "neo3-010", "neo4-020", "ES3-031", "PMCG6-031", "PMCG6-084"],
     "related_codes": ["UNRESOLVED_FERVOR_RAINBOW_ENERGY", "UNRESOLVED_NEO_TEXT_BASIC_BABY", "UNRESOLVED_RAINBOW_ATTACH_AS_TYPE"],
     "reachability": {"status": "constructed_board",
                      "evidence": [("tests/test_optional_deck_evolution_presence_v0_149.py HiddenSetAsideTwinTest（構築盤面（番 6）から、相手がくすぐりマシーンを使い「おもて」で番を終える"
                                    "合法な操作のあと、止めるカード 1 枚が山札／持ち主に見えない置いておくカード。修正の前の木で拒否／受理）"), "docs/optional-deck-evolution-presence-v0.149.md 3 章"],
                      "note": ("new_game からの合法な操作の列での再現はしていない。双子は山札と置いておくカードを入れかえるテストだけの操作（置いたログの見えない項目も合わせる）。"
                               "山札とサイドだけの双子では、修正の前の木でも 4 つとも同じ（山札とサイドを合わせて読むので配分によらない）")},
     "impact": "カードを使わずに（拒否は状態を変えない）、くすぐりマシーンで置かれた手札の中身（止めるカードがあるか）と山札の中身の関係を知れた。理由の文から見えないカードの uid を知れた",
     "play_groups": ["5"], "mode_policy": "両モードで直した（モードによらない不具合）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
    {"id": "PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.149 の作業（PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE と同じ形の分岐の横断。基点 c399045）", **V150_FIX_PRESENCE,
     "v0150_followup": ("v0.150 で、v0.149 の静的な候補（attach_energy_from_deck_none・bench_from_deck_none・ほかの reveal_from_deck_none）を現行コードで数え直し、呼び出し元ごとに構築盤面の"
                        "双子で確かめた（path_classification）。v0.149 の summary・trigger・reachability は v0.149 の時点の記録として残す"),
     "summary": ("山札をさがす・山札から重ねるほかの効果も、山札に選べるカードがなければ決定を出さずに …_none で進む。決定の有無・ログが相手・観戦者に見える。構築盤面の双子で確かめたのは"
                 "エリカのフシギダネの「おつかい」（RevealTrainerFromDeck。任意。0 枚の答えの reveal_from_deck_declined と reveal_from_deck_none も公開で違う）と、キョウのコクーンの［うか］"
                 "（CoinEvolveSelfFromDeck。必ず重ねるので答えのあとの結果は公開されるが、決定の有無はその前に分かれる）"),
     "trigger": ("resolution/programs.py RevealTrainerFromDeck.run・effects.py CoinEvolveSelfFromDeck.resolve の「選べるものがなければ決定を出さない」分岐。同じ形の候補（確かめていない）: "
                 "attach_energy_from_deck_none（6 か所）・bench_from_deck_none（1 か所）・ほかの reveal_from_deck_none（3 か所）"),
     "related_cards": ["PMCG5-007", "ES3-010", "QSG-009", "PMCG6-011"], "related_codes": [],
     "reachability": {"status": "constructed_board",
                      "evidence": [("tests/test_optional_deck_evolution_presence_v0_149.py RemainingDecisionPresenceLeakTest（expectedFailure。キズぐすり・キョウのスピアー 1 枚が山札／サイド。"
                                    "受理のあとの相手の公開の情報が違う）"), "docs/optional-deck-evolution-presence-v0.149.md 6 章"],
                      "note": "合法な操作の列での再現はしていない。挙げた同じ形の候補は静的な横断だけで、漏れとも安全とも数えない"},
     "impact": "相手・観戦者が、効果を使ったプレイヤーの山札に選べるカードがあるか（なければサイドなどにある）を知れる。使ったプレイヤー本人は山札を見るので、本人への漏れではない",
     "play_groups": ["5"], "mode_policy": "両モードで直した（v0.150。v0.149 では範囲（任意の山札からの進化のワザ・秘密領域の候補集合）の外なので記録だけ）", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]
V151_FIX_STOP_ORACLES = {
    "fixed_in": "v0.151（docs/deck-search-stop-oracles-v0.151.md 3 章。基点 144d4c5。v0.150 の最後）",
    "status_basis": ("v0.151 で漏れを修正。新しい続行規約は採用していない。RB2・FC1 の研究上の問いは決めていない（止めるコードは同じ。止める条件が、実際の山札ではなく持ち主の知っている集合と"
                     "配分を読まない下限で決まるようになった）。山札を見る前の止める判定は、持ち主がその時点で知る情報（山札にあるかもしれないカード・公開の枚数）だけで決める"),
    "fix": ("effects.py に deck_rainbow_possible（山札にあるかもしれないカード searchable_deck_cards にレインボーエネルギーがあるか）と deck_count_may_fall_short（山札の対象の枚数が 1 枚以上"
            "説明の枚数より少なくなる配分がありうるか。配分を読まない下限 deck_lower_bound_where と、山札にあるかもしれない枚数で決める）を加えた。resolution/programs.py の RB2 は、山札から"
            "つける 3 つの要素（AttachFromDeck・AttachFromDeckToBench・AttachFromDeckUpToNamedCount の candidates）で rainbow_deck_attach_question（決まった理由の文）にした。ゆうでん"
            "（AttachFromDeckByHeads.run）は、下限が「おもて」の数より少ないときだけ、レインボーエネルギーがあるかもしれなければ RB2、なければ足りないかもしれなければ FC1。はらだいこ"
            "（AttachBasicEnergyFromDeckToSelf.run）の FC1 と、てじなの段階 1（ReturnHandThenRevealEnergy.resume。もどすカードの基本エネルギーカードは山札に入ることが分かっている）の FC1 も"
            "同じ確かめにし、先読みの答えの候補（dry_choices）も同じ確かめで除く。確かめを通ったのに実際の山札が足りないことは起こらない（不変条件として RuntimeError）。理由の文に uid・"
            "山札の枚数を書かない"),
    "fix_sites": [("kyuura_engine/resolution/programs.py rainbow_deck_attach_question・DECK_PRECHECK_NOTE・AttachFromDeck.candidates・AttachFromDeckToBench.candidates・"
                   "AttachFromDeckUpToNamedCount.candidates・AttachFromDeckByHeads.run・AttachBasicEnergyFromDeckToSelf.run・ReturnHandThenRevealEnergy（_may_fall_short・resume・dry_choices）"),
                  "kyuura_engine/effects.py deck_rainbow_possible・deck_count_may_fall_short",
                  ("tools/existing_effect_games.py（道具の予期した停止 _v113_attract_short・_v113_static_rainbow・_v116_belly_drum_short と、てじなのもどす枚数の方策を、エンジンと同じ配分を"
                   "読まない条件にした。v0.150 までは実際の山札を数えた）")],
    "path_classification": [
        ("再現して修正（構築盤面の双子。修正の前の木 144d4c5 で受理・拒否・理由の文が違った）: RB2 の宣言（ひなたぼっこ・じゅうでん・もえあがる・しおまねき（コイン）・エナジーサポート・"
         "あたためる（控えが先）・せいでんき・ゆうでん（コイン 3 枚）。山札とうらのサイド・山札と持ち主に見えない置いておくカード）、FC1 の宣言（はらだいこ・ゆうでん）、FC1 の段階 1 の答え"
         "（てじな。答えを選び直す問い合わせを含む）"),
        ("比べた: ゆうでんは v0.150 の比較プローブだけだったが、双子で再現して同じ確かめにした（RB2・FC1 とも）。せいでんき・じゅうでん・もえあがる・しおまねき・エナジーサポート・あたためるは"
         "v0.150 の未確認（同じ rainbow_attach_question）で、双子で再現した"),
        ("範囲の外（変えていない）: rainbow_attach_question のトラッシュ・手札の呼び出し元（公開・本人に見えるカード）、FC1 の公開の枚数の呼び出し元（相手のエネルギー・控え・手札の枚数・"
         "自分の手札・トラッシュ）。FC1・RB2 の停止コード全体の監査はしていない"),
    ],
    "fix_limitations": [
        ("保守的な停止が増えた: RB2 は、持ち主のレインボーエネルギーがうらのサイド・持ち主に見えない置いておくカードにあって山札にないときも、山札からつける 7 つのワザ（ゆうでんを除く）で"
         "宣言の前に止める（v0.150 までは実際に山札にあるときだけ）。ゆうでんの RB2・FC1 と、はらだいこ・てじなの FC1 は、配分を読まない下限（見えない対象の枚数 − 山札の外の見えない枚数）が"
         "説明の枚数（ゆうでんはコインの枚数 3。はらだいこは 2。てじなはもどす枚数）より少なく、山札に対象があるかもしれなければ止める（実際に山札に足りていても止める）。てじなの 1 枚を"
         "もどす答えと、対象がどこにもない（持ち主に分かる）場合は、配分によらず受理する"),
        ("使える範囲への影響: うらのサイドが 6 枚なら、ゆうでんは見えない「雷」の基本エネルギーカードが 9 枚以上、はらだいこは見えない基本エネルギーカードが 8 枚以上、てじなで 2 枚・3 枚を"
         "もどすには見えない基本エネルギーカード（もどすものを除く）が 8 枚・9 枚以上（もどすカードの基本エネルギーカードの枚数ぶん少なくてよい）ないと使えない。サイドが減ると下限が上がる。"
         "道具の自然対戦（L113 対 D113・seed 103）では、せいでんきが止まって流れが変わった（v0.113 のテストの seed を 106 にした。5.4 節）"),
        ("止める理由の選び方は変えていない: 選ぶと止める選択肢として山札のレインボーエネルギーを出す形（ゆうでん）を、ほかの山札からつけるワザに広げることは、研究上の停止の範囲を変えるので"
         "していない（残る選択肢として文書の 6 章に書いた）"),
    ],
    "fix_verification": [("tests/test_deck_search_stop_oracles_v0_151.py（8 つの RB2 の経路・はらだいこ・ゆうでん・てじなの双子を 3 つの集合で比べる。修正の前の木（144d4c5）で双子の違い 73 件の"
                           "失敗、新しい関数・文書がないエラー 24 件）"),
                          "tests/test_deck_search_decision_presence_v0_150.py SeparateStopOracleTest（v0.150 の expectedFailure の印を外した）",
                          "docs/deck-search-stop-oracles-v0.151.md 2 章・5 章"],
}

# v0.150 で見つけた項目（docs/deck-search-decision-presence-v0.150.md 6 章）。決定の有無の経路の確かめの途中で、同じ要素の研究上の停止が実際の山札を読むことを見つけた（v0.150 では修正して
# いない。v0.151 で修正。v0.150 の summary・trigger・reachability は v0.150 の時点の記録として残す）
V150_NEW_FINDINGS = [
    {"id": "PSP-DECK-SEARCH-STOP-ORACLES", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A",
     "found_in": "v0.150 の作業（PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS の経路の確かめ。基点 c4b90b4）", **V151_FIX_STOP_ORACLES,
     "v0151_followup": ("v0.151 で、各呼び出し元（ワザと処理段階）ごとに構築盤面の双子で再現し、持ち主の知っている集合と配分を読まない下限で決める形に直した（path_classification）。"
                        "v0.150 の summary・trigger・reachability・mode_policy の記録は v0.150 の時点のもの。停止コード全体（FC1・RB2）とは組にしない（DEFECT_COUPLING は変えない）"),
     "summary": ("山札から決まったカードをつける・加えるワザの、山札をさがす前の研究上の停止（RB2・FC1）が実際の山札を読み、山札とサイドの配分で宣言・答えの受理・拒否が変わる。理由の文に"
                 "山札のレインボーエネルギーの uid・山札の基本エネルギーカードの枚数を書く。決定の有無の漏れとは別の形（v0.147・v0.148 の使う前の確かめの形）"),
     "trigger": ("resolution/programs.py rainbow_attach_question（AttachFromDeck・AttachFromDeckToBench・AttachFromDeckUpToNamedCount の candidates、AttachFromDeckByHeads.run。宣言の前の"
                 "先読みが通る）、AttachBasicEnergyFromDeckToSelf.run・AttachFromDeckByHeads.run の stated_cards_short（FC1。先読みが通る）、ReturnHandThenRevealEnergy.resume の段階 1 の FC1"
                 "（手札をもどす答え。山札を見る前。決定は待ったまま）"),
     "related_cards": ["PMCG4-032", "neo2-016", "neo3-028", "PMCG6-046"], "related_codes": ["UNRESOLVED_RAINBOW_ATTACH_AS_TYPE", "UNRESOLVED_STATED_CARDS_SHORT"],
     "reachability": {"status": "constructed_board",
                      "evidence": [("tests/test_deck_search_decision_presence_v0_150.py SeparateStopOracleTest（expectedFailure。ひなたぼっこのレインボーエネルギー・はらだいこの基本エネルギーカード・"
                                    "てじなの基本エネルギーカード 1 枚が山札／サイド。宣言・段階 1 の答えが RB2・FC1 で拒否／受理）"), "docs/deck-search-decision-presence-v0.150.md 6 章"],
                      "note": ("合法な操作の列での再現はしていない。ゆうでんの FC1 は比較プローブだけ（テストにしていない）。同じ rainbow_attach_question を通るほかのワザ（じゅうでん・もえあがる・"
                               "しおまねき・エナジーサポート・あたためる・せいでんき・ゆうでん）の RB2 は個別に確かめていない。続行規約の集合（CS-KYUURA-PLAY-S2A@1 の FC1 の規約など）での違いは"
                               "確かめていない")},
     "impact": "ワザを使わずに（宣言の拒否は状態を変えない）、または答えを選び直して、山札にレインボーエネルギー・基本エネルギーカードがあるか・何枚あるかと、その uid を知れる。拒否は本人だけに返る",
     "play_groups": ["5"], "mode_policy": ("両モードで直した（v0.151。v0.150 では両モードで塞ぐ候補として記録だけ（決定の有無の範囲の外。v0.147・v0.148 の共通処理"
                                            "（possible_deck_cards・deck_lower_bound_where）の形で直す候補））"),
     "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
]

# 分類の後の更新（基点・集計の履歴は BASE・COUNTS_AT_CLASSIFICATION に残し、書き換えない）
UPDATES = [
    {"version": "0.137.0", "work": "情報漏れ 2 件の修正（PSP-ST1-DECK-ORACLE・PSP-FC1-ENERGY-ARK-ORACLE）", "document": "docs/deck-search-oracle-v0.137.md",
     "base": {"commit": "897103e4b67f670d1c223bb83d9a0a95c394cd2f", "branch_of_base": "main（PR #30 のマージ。v0.134〜v0.136 と停止の方針の分類を含む）"},
     "approval": "利用者の承認は「情報漏れ2件を先に修正すること」だけ。厳密モードの定義・不足時の規約・プレイ用の規約・既存の利用者指定の扱いは decision_required のまま",
     "changed_entries": ["PSP-ST1-DECK-ORACLE（fixed）", "PSP-FC1-ENERGY-ARK-ORACLE（fixed）", "UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET#deck・UNRESOLVED_STATED_CARDS_SHORT#deck-contents（secret_dependency）",
                         "PSP-DECK-CONTENT-PRECHECKS（v0137_followup）"],
     "new_entries": ["PSP-RUIN-WALL-BLOCKED-REASON-ORACLE（active。修正していない）", "PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE（active。修正していない）"],
     "unchanged": "研究の停止コード（ST1・FC1 を含む）は active のまま（停止コードを修正済みにしない）。族・規約・判断事項・方針の案は変えていない"},
    {"version": "0.138.0", "work": "情報漏れ 2 件の修正（PSP-RUIN-WALL-BLOCKED-REASON-ORACLE・PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE）", "document": "docs/oracle-leak-fixes-v0.138.md",
     "base": {"commit": "903a9bdce6505c1881fbca154c38ff0761c49ba4", "branch_of_base": "main（PR #31 のマージ。v0.137 の最後 6473470 と同じ木）"},
     "approval": "利用者の承認は「v0.137 で新たに見つかった 2 件の情報漏れを、モード共通の不具合として修正すること」だけ（2026-11-03）。厳密モードの定義・プレイ用の規約・検索の不足時の処理は"
                 "decision_required のまま",
     "changed_entries": ["PSP-RUIN-WALL-BLOCKED-REASON-ORACLE（fixed）", "PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE（fixed）", "UNRESOLVED_TRAINER_UP_TO_WITHOUT_TARGET（事例 amplifier-deck・public-zones を加えた）",
                         "PSP-DECK-CONTENT-PRECHECKS（v0138_followup）",
                         "事例の sites の行番号（ST1 #deck・#discard、FC1 #deck-contents・#public-counts。effects.py の編集で行がずれただけ。意味は変えていない。前の行は note に残した）"],
     "new_entries": ["PSP-INCREASE-ENTRY-PW3-ORACLE（active。修正していない）", "PSP-COCOON-DV2-ORACLE（active。修正していない）"],
     "unchanged": "研究の停止コード（GG1・MG1・DW1・UPZ2・ST1 を含む）は active のまま（停止コードを修正済みにしない）。族・規約・判断事項・方針の案は変えていない"},
    {"version": "0.138.0（版は変えない。文書・台帳・作成スクリプトだけ）", "work": "モードの定義の合意の反映と、規約集合の設計（docs/ruleset-mode-design.md・docs/ruleset-mode-decisions.md）",
     "document": "docs/ruleset-mode-design.md",
     "base": {"commit": "1bf94a13cae33ac4e07082fc88f0f07b431908b8", "branch_of_base": "main（PR #32 のマージ。v0.138 の最後 42e00f6 と同じ木）"},
     "approval": ("利用者の合意は mode_agreements の 6 項目（2026-11-03。本会話の利用者の指示。公式の裁定・kyuura の研究上の解決ではない）。規約集合の識別・採用の単位・途中の変更・"
                  "旧保存状態・不足した構成の開始・デバッグ用の構成・個々の続行規約は decision_required のまま"),
     "changed_entries": ["mode_definitions（合意済みの定義。STRICT-A・STRICT-B は履歴）", "conventions（baseline_category・対象・効果・承認の記録。利用者指定 12 件は user_agreed、ほかの 6 件は decision_required）",
                         "conventions の user_ids（簡略ルールの 4 対象を登録と同じ 1 つずつに直した）", "decision_status（DEC-STRICT-DEFINITION は agreed、DEC-EXISTING-USER-SPECS は partly_agreed）"],
     "new_entries": ["mode_agreements（AGR-MODE-* の 6 項目）", "判断事項 8 つ（DEC-RULESET-VERSIONING ほか。docs/ruleset-mode-decisions.md）"],
     "unchanged": "停止コード・事例・問題の項目・族・安全境界・方針の案は変えていない。エンジン・既存のテスト・カードデータ・保存形式は変えていない"},
    {"version": "0.142.0", "work": "規約集合の識別・版の管理の確定と、共通処理基盤 S1（規約集合を対戦へ渡し状態に持つ。今の挙動の集合だけ）",
     "document": "docs/ruleset-foundation-v0.142.md",
     "base": {"commit": "0a3ee994f3d9a89a5e3a536e7b0ab9be9900a5fa", "branch_of_base": "claude/play-policy-family-plan（v0.141 の 8164194 と共通規約の設計案を含む。main には未取り込み）"},
     "approval": ("利用者の承認は ruleset_agreements の 7 項目（2026-11-04。エンジンの設計方針）。DEC-RULESET-IDENTITY・DEC-RULESET-VERSIONING・DEC-MODE-CHANGE-DURING-GAME・"
                  "DEC-LEGACY-STATES は agreed、DEC-PLAY-DEBUG-PARTIAL・DEC-PLAY-CONFIG-INCOMPLETE-START は partly_agreed。個々の続行規約・共通規約の案 27 件・未承認の仮定は採用していない"),
     "changed_entries": ["decision_status（上の 6 つ）", "停止箇所の行番号（エンジンの編集で動いただけ）"],
     "new_entries": ["ruleset_agreements（AGR-RULESET-* の 7 項目）", "UNSUPPORTED_CONVENTION_SET（PF-RUNTIME-DATA。状態の規約集合を扱えないときの拒否）"],
     "unchanged": "研究の停止コード・事例・問題の項目・族・安全境界・規約（conventions）・方針の案は変えていない。止め方・乱数・選択肢は変えていない"},
    {"version": "0.143.0", "work": "S2a の続行規約 5 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-S2A@1）",
     "document": "docs/play-policy-s2a-v0.143.md",
     "base": {"commit": "7b1d2dd471675adb9f981d5846c8a21d6d245286", "branch_of_base": "claude/play-policy-s2a-spec（v0.142 の fcb8bc8 と S2a の仕様案を含む。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の 6 項目（2026-11-04。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。DEC-MULLIGAN-COMPENSATION・"
                  "DEC-PLAY-AS-POKEMON・DEC-SLEEP-COIN-ORDER・DEC-STATED-COUNT-SHORT・DEC-KNOCKOUT-READINGS を partly_agreed（続行側の対象の場面だけ）にした。厳密側・ほかの未決の場面・"
                  "未承認の仮定は変えていない"),
     "changed_entries": ["decision_status（上の 5 つと DEC-PLAY-DEBUG-PARTIAL・DEC-PLAY-CONFIG-INCOMPLETE-START の経過）",
                         "UNRESOLVED_MULLIGAN_COMPENSATION・UNRESOLVED_PLAY_AS_POKEMON_SETUP の事例の sites（手書きの行番号をやめ、今のコードから求める）", "停止箇所の行番号（エンジンの編集で動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-S2A-* の 6 項目）", "事例 UNRESOLVED_PLAY_AS_POKEMON_SETUP#setup-placement（準備の配置の拒否）"],
     "unchanged": "研究の停止コードは active のまま（停止コードを修正済みにしない。厳密側では今のまま止まる）。族・安全境界・規約（conventions）・方針の案は変えていない"},
    {"version": "0.144.0", "work": "SC2 の状態の整合の不具合の修正（両モード共通）と、［ポイズンミスト］とどくの量（PO1〜PO3）の続行規約の仕様案",
     "document": "docs/sc2-integrity-fix-v0.144.md",
     "base": {"commit": "7548ba46b37142983414688a215f4cbdef45161e", "branch_of_base": "claude/play-policy-s2a-impl（v0.143 の最後。main には未取り込み）"},
     "approval": ("利用者の指示は作業の進め方（SC2 の不具合の修正・PO1〜PO3 の仕様案の作成・lockstep の記録の技術課題の記録）だけ（2026-11-05）。PO1〜PO3・TK1・SC2 の裁定、"
                  "仕様案（docs/poison-mist-play-policy-spec.md。proposal・not_approved）の中身は承認されていない"),
     "changed_entries": ["UNRESOLVED_SCRAM_POWER_RESTORED の current_stop（ポケモンチェックの HALTED の箇所 procedures._knockout_scram_restored_stop が加わった。コードは同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["PSP-SC2-POKEMON-CHECK-INTEGRITY（fixed。v0.143 で見つけた両モード共通の不具合）"],
     "unchanged": ("研究の停止コード（SC2 の UNRESOLVED_SCRAM_POWER_RESTORED・PO1〜PO3 を含む）は active のまま。止めるコードは同じで、止める位置だけがダメージの前になった。"
                   "族・規約・判断事項・方針の案・合意の記録は変えていない。PO の規約は登録していない")},
    {"version": "0.145.0", "work": "PO1〜PO3 の続行規約 3 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-PO@1）",
     "document": "docs/poison-mist-play-po-v0.145.md",
     "base": {"commit": "f03238c39067502909dbfccb46ace3e8f0b6ca96", "branch_of_base": "claude/sc2-integrity-poison-mist-spec（v0.144。S2a と PO の仕様案を含む。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-PO-* の 4 項目（2026-11-05。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-DAMAGE-READINGS・DEC-TEXT-READINGS・DEC-LASTING-READINGS を partly_agreed（続行側の対象の場面だけ）にした。厳密側・S2a の集合・#power-lost・ほかの未決の場面は変えていない"),
     "changed_entries": ["decision_status（上の 3 つ）", "停止箇所の行番号（エンジンの編集で動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-PO-* の 4 項目。項目ごとの出典 source）",
                     "事例 UNRESOLVED_POISON_MIST_SOURCE#source-left・#power-lost（PO3 を 2 つに分けた）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案は変えていない"},
    {"version": "0.146.0", "work": "プレイ用集合の検証基盤（比較の記録の規約集合）・キョウの忍者ジムの情報漏れの修正（両モード共通）・PO の集合の境界の検証",
     "document": "docs/play-set-verification-v0.146.md",
     "base": {"commit": "e7661495c5bba4ab14087a58f70281a6d11c5e6a", "branch_of_base": "claude/poison-mist-play-po（v0.145 の最後。main には未取り込み）"},
     "approval": ("利用者の指示は作業の進め方（比較・再生の記録の規約集合・忍者ジムの漏れの修正・PO の集合の境界の検証）だけ（2026-11-05）。新しい続行規約は採用していない。"
                  "NJ1 の研究上の問い（対象がないときに使えるか）は決めない"),
     "changed_entries": ["停止箇所の行番号（エンジンの編集で動いただけ）"],
     "new_entries": ["PSP-NJ1-NINJA-GYM-ORACLE（fixed。共通規約の設計案の調査で見つけ、台帳に未登録だった情報漏れ）"],
     "unchanged": ("研究の停止コード（NJ1 の UNRESOLVED_NINJA_GYM_WITHOUT_TARGET を含む）は active のまま。止めるコードは同じで、止める条件が配分を読まない下限になった。"
                   "PSP-INCREASE-ENTRY-PW3-ORACLE・PSP-COCOON-DV2-ORACLE は active、PSP-DECK-CONTENT-PRECHECKS は unverified のまま（この版では直していない）。"
                   "族・規約・判断事項・方針の案・合意の記録は変えていない")},
    {"version": "0.147.0", "work": "秘密の山札の内容で使う前の受理・拒否・理由が変わる処理の調査・修正（両モード共通）", "document": "docs/deck-content-prechecks-v0.147.md",
     "base": {"commit": "b155a7de8365909b3d57a5d85551d614027a59c1", "branch_of_base": "claude/play-set-verification-ninja-gym（v0.146 の最後。main には未取り込み）"},
     "approval": ("利用者の指示は作業の進め方（秘密の山札の内容で使う前の受理・拒否・理由が変わる処理を一つの単位として調べ、同じ原因・共通処理で安全に直せるものを直す）だけ（2026-11-05）。"
                  "新しい続行規約は採用していない。PW3・DV2・GV1・RB2・GG1・H1 の研究上の問いは決めない"),
     "changed_entries": ["PSP-INCREASE-ENTRY-PW3-ORACLE（fixed）", "PSP-COCOON-DV2-ORACLE（fixed）", "PSP-DECK-CONTENT-PRECHECKS（fixed。v0147_followup）",
                         "UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK#coin-evolve-self-from-deck（secret_dependency を owner_known_pool に。sites を今のコードから求める）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["PSP-POWER-PRECHECK-DECK-ORACLE（fixed。同じ横断で見つけた 6 クラス）", "PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE（active。修正していない）"],
     "unchanged": ("研究の停止コード（PW3・DV2・GV1・RB2・GG1・H1 を含む）は active のまま。止めるコードは同じで、止める条件が配分を読まない確かめになった。"
                   "族・規約・判断事項・方針の案・合意の記録は変えていない")},
    {"version": "0.148.0", "work": "ワザの宣言の前の先読みによる山札の情報漏れの調査・修正（両モード共通）", "document": "docs/attack-deck-evolution-preflight-v0.148.md",
     "base": {"commit": "8d4beffd9e4cc77367df8a4eae1657c04ca824d0", "branch_of_base": "main（PR #36 のマージ。v0.147 の最後 581d7e1 と同じ木）"},
     "approval": ("利用者の指示は作業の進め方（ワザの宣言の前の先読みで秘密の山札の配分によって宣言の受理・拒否・理由の文が変わる処理を、両モード共通の不具合として調べて直す。同じ共通処理で"
                  "安全に扱えるものはまとめる）だけ（2026-11-06）。新しい続行規約は採用していない。DV2・GV1・H1・PW4・NB2 の研究上の問いは決めない"),
     "changed_entries": ["PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE（fixed）", "PSP-DECK-CONTENT-PRECHECKS（v0148_followup。v0.147 の fixed の範囲と、［うか］の GV1・H1 の確かめ）",
                         "UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK#coin-evolve-self-from-deck（note に v0.148 の確かめを加えた。secret_dependency は同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE（active。修正していない。受理のあとの観測の違い）"],
     "unchanged": ("研究の停止コード（DV2・GV1・H1・PW4・NB2 を含む）は active のまま。止めるコードは同じで、止める条件が配分を読まない確かめになった。"
                   "族・規約・判断事項・合意の記録は変えていない。方針の案（docs/play-policy-family-plan.json）は、直した不具合の対象の印だけを変えた（候補の対象の組・状態は同じ）")},
    {"version": "0.149.0", "work": "任意の山札進化の決定の有無と、秘密領域の候補集合の見えない置いておくカードの情報漏れの修正（両モード共通）",
     "document": "docs/optional-deck-evolution-presence-v0.149.md",
     "base": {"commit": "c399045af6016b37dbf221405d79595fbac16349", "branch_of_base": "claude/attack-deck-evolution-preflight（v0.148 の最後。main には未マージ）"},
     "approval": ("利用者の指示は作業の進め方（任意の山札進化で検索の決定の有無から山札の内容が分かる問題と、秘密領域の候補集合が見えない置いておくカードを含めるかを、一つの限定タスクとして"
                  "両モード共通に直す）だけ（2026-11-06）。新しい続行規約は採用していない。FV1・RB1・NB1 などの研究上の問いは決めない"),
     "changed_entries": ["PSP-OPTIONAL-DECK-EVOLUTION-DECISION-PRESENCE（fixed）",
                         "PSP-DECK-CONTENT-PRECHECKS（v0149_followup。v0.147 の配分によらないとした確かめのうち、置いておくカードの双子で変わったもの）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["PSP-HIDDEN-SET-ASIDE-DECK-POOL（fixed）", "PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS（active。修正していない。おつかい・［うか］で再現。ほかは静的な候補）"],
     "unchanged": "研究の停止コード（FV1・RB1・NB1 を含む）は active のまま。止めるコードは同じ。族・規約・判断事項・合意の記録は変えていない"},
    {"version": "0.150.0", "work": "山札をさがす効果の決定の有無による情報漏れの、処理の種類ごとの修正（両モード共通）",
     "document": "docs/deck-search-decision-presence-v0.150.md",
     "base": {"commit": "c4b90b473c7ad9a1827f99304b1476a9997963e6", "branch_of_base": "claude/optional-deck-evolution-presence（v0.149 の最後。main には未マージ）"},
     "approval": ("利用者の指示は作業の進め方（山札検索の決定の有無による漏れを処理の種類ごとにまとめて監査・修正する）だけ（2026-11-06）。新しい続行規約は採用していない。"
                  "FC1・RB2 などの研究上の問いは決めない"),
     "changed_entries": ["PSP-DECK-SEARCH-DECISION-PRESENCE-OTHERS（fixed。v0150_followup・path_classification）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["PSP-DECK-SEARCH-STOP-ORACLES（active。修正していない。RB2・FC1 の研究上の停止が実際の山札を読む）"],
     "unchanged": "研究の停止コード（FC1・RB2 を含む）は active のまま。止めるコード・条件は変えていない。族・規約・判断事項・合意の記録は変えていない"},
    {"version": "0.151.0", "work": "山札をさがす前の研究上の停止（RB2・FC1）が実際の山札を読む情報漏れの修正（両モード共通）",
     "document": "docs/deck-search-stop-oracles-v0.151.md",
     "base": {"commit": "144d4c57188302a93c60f61d71fb88468b00c843", "branch_of_base": "claude/deck-search-decision-presence（v0.150 の最後。main には未マージ）"},
     "approval": ("利用者の指示は作業の進め方（v0.150 で残った PSP-DECK-SEARCH-STOP-ORACLES を調査・修正し、全体テストを 1 回実行する）だけ（2026-11-06）。新しい続行規約は採用していない。"
                  "FC1・RB2 などの研究上の問いは決めない"),
     "changed_entries": ["PSP-DECK-SEARCH-STOP-ORACLES（fixed。v0151_followup・path_classification）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": [],
     "unchanged": ("研究の停止コード（FC1・RB2 を含む）は active のまま。止めるコードは同じで、山札を見る前の止める条件が配分を読まない確かめになった（保守的に止める場合が増えた）。"
                   "族・規約・判断事項・合意の記録は変えていない")},
    {"version": "0.186.0", "work": "突風・ポケモンいれかえ・きずぐすりの続行規約 3 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR3@1）",
     "document": "docs/play-convention-tr3-v0.186.md",
     "base": {"commit": "6df781fffb731d9eca2fb07126aaadd772f6baa5", "branch_of_base": "claude/play-convention-three-trainers（v0.185 と判断一覧を含む。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR3-* の 4 項目（2026-11-15。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-USE-WITHOUT-EFFECT を partly_agreed（続行側の 3 場面だけ）にした。厳密側・既存の集合・対象外の未裁定は変えていない。"
                  "この項目と採用の記録は、0.186.0 のあとの生成の道具の修正の単位（docs/stop-ledger-drift-audit.md 8 章）で入力に写した（台帳は 0.186.0 の時点では作り直していない）"),
     "changed_entries": ["decision_status（DEC-USE-WITHOUT-EFFECT）",
                         "3 つの停止コードの implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった。PO の前例と同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR3-* の 4 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案は変えていない"},
    {"version": "0.187.0", "work": "停止の方針の台帳・設計案・実行時の場面の索引の正式な同期（案 B: テスト・道具だけの語の役割と schema_version 2）",
     "document": "docs/token-sync-v0.187.md",
     "base": {"commit": "c2c50e86eff0fe335bad70bf250c74fbd4681bab", "branch_of_base": "claude/test-only-token-impl（生成の道具・分類の入力 d83f8f3 を含む。main には未取り込み）"},
     "approval": ("利用者の採用は案 B（2026-11-16。台帳の分類の方針の採用で、ゲームの裁定・規約の採用ではない）と、その正式な同期と版上げの指示（2026-11-16）。"
                  "新しい分類の方針は加えていない。0.186.0 のあとに入力へ写した蓄積の差の修正（docs/stop-ledger-drift-audit.md）と TR3 の採用の記録も、この同期で初めて正式な台帳に入った"),
     "changed_entries": ["テスト・道具だけの 12 件の status・token_role・token_role_basis（fixture 9・mutation_operand 1・non_code_identifier 1 は test_only、historical_engine_code 1 は historical）",
                         "蓄積の差（停止箇所の行番号・テストの参照・current_stop・implementation_sites・到達可能性。docs/stop-ledger-drift-audit.md の A〜D と F の修正）"],
     "new_entries": ["token_classification（入力・役割の意味・状態・問題）", "counts.test_tool_only_by_role", "schema_version 2"],
     "unchanged": ("研究の停止コード・事例・族・安全境界・規約（conventions）・方針の案は変えていない。停止コード → 場面の対応と current_behavior は同じで、"
                   "実行時の場面の索引からテスト・道具だけの 8 件が消えた（新規 4 件は入らない）。ゲームの処理・裁定・規約の内容は変えていない")},
    {"version": "0.195.0", "work": "エネルギー回収の 0 枚の答えの続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR4@1）",
     "document": "docs/play-convention-tr4-v0.195.md",
     "base": {"commit": "a4863dc3097dd2f326d9b77d93070ca1ce1b487e", "branch_of_base": "claude/er9-zero-choice-design（0.194.0 と ER9 の設計。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR4-* の 2 項目（2026-11-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-UP-TO-ZERO を partly_agreed（続行側の 1 場面の手札からの通常の使用だけ）にした。厳密側・既存の集合・ほかの「最大N」の場面は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-UP-TO-ZERO）",
                         "UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった。PO・TR3 の前例と同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR4-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3 の集合と、初回の範囲の外の経路では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-UP-TO-ZERO は proposal のまま）は変えていない")},
    {"version": "0.196.0", "work": "エナジーへんかんの 0 枚の答えの続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR6@1）",
     "document": "docs/play-convention-tr6-v0.196.md",
     "base": {"commit": "4caa8b1049af526dfa4e5b71c8b66d0077d8cb6f", "branch_of_base": "claude/h4-recover-zero-design（0.195.0 と H4 の設計。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR6-* の 2 項目（2026-11-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-UP-TO-ZERO の partly_agreed に H4 の 1 場面を加えた。厳密側・既存の集合・ほかの「最大N」の場面は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-UP-TO-ZERO）",
                         "UNRESOLVED_RECOVER_ZERO_ENERGY の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった。TR4 の前例と同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR6-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4 の集合と、対象の外の経路では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-UP-TO-ZERO は proposal のまま）は変えていない")},
    {"version": "0.197.0", "work": "「とうめい」で受けないと決まったあとの特殊状態のワザのコインの続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR7@1）",
     "document": "docs/play-convention-tr7-v0.197.md",
     "base": {"commit": "a90ef86f748876a1581e71f4e469834e6c7939be", "branch_of_base": "claude/t19b-evaded-effect-coin-design（0.196.0 と T19b の設計。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR7-* の 2 項目（2026-11-22。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-NULLIFIED-COINS を partly_agreed にし、T19b の 1 場面の特殊状態の要素の経路を加えた。厳密側・既存の集合・ほかの T19b の箇所・ほかのコードは変えていない。"
                  "採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-NULLIFIED-COINS）",
                         "UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった。TR4・TR6 の前例と同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR7-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6 の集合と、対象の外の経路では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-NULLIFIED-ELEMENT-COIN は proposal のまま）は変えていない")},
    {"version": "0.198.0", "work": "ラッキースタジアムの別の個体の同じ番の使用の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR8@1）と、RS1 の事例の分割",
     "document": "docs/play-convention-tr8-v0.198.md",
     "base": {"commit": "a1bd346d50c55776c841a2ea21acf28417c91cfc", "branch_of_base": "claude/rs1-lucky-convention-design（0.197.0 と RS1 の設計。main には未取り込み）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR8-* の 2 項目（2026-11-23。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-LASTING-READINGS に RS1 の 1 事例を加えた。厳密側・既存の集合・RS1 の #other・ほかのコードは変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-LASTING-READINGS）",
                         "UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT を 2 つの事例（#lucky-once-stated-replacement・#other）に分けた（停止コード・理由の文は同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR8-* の 2 項目。項目ごとの出典 source）", "CASES の UNRESOLVED_STADIUM_REUSE_AFTER_REPLACEMENT（2 事例）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7 の集合と、事例 #other では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-ONCE-PER-TURN-IDENTITY は proposal のまま）は変えていない")},
    {"version": "0.256.0", "work": "山札の上から決まった枚数をトラッシュする効果で山札が足りないときの続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR9@1）",
     "document": "docs/play-convention-tr9-v0.256.md",
     "base": {"commit": "94b9a0f210f61f4634d0be29ac8deb361f80d8d7", "branch_of_base": "main（0.255.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR9-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-STATED-COUNT-SHORT に HC6 を加えた。厳密側・既存の集合・FC1・族のほかのコードは変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-STATED-COUNT-SHORT）",
                         "UNRESOLVED_DISCARD_DECK_SHORT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった。TR4・TR6・TR7 の前例と同じ）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR9-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8 の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-STATED-COUNT-SHORT は proposal のまま）は変えていない")},
    {"version": "0.257.0", "work": "決まった数に選べるものが足りないとき（FC1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR10@1）",
     "document": "docs/play-convention-tr10-v0.257.md",
     "base": {"commit": "696a89b7758d380318f25a6c1cdc05ffbd7d08ac", "branch_of_base": "main（0.256.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR10-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-STATED-COUNT-SHORT に FC1 を加えた。厳密側・既存の集合・族のほかのコードは変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-STATED-COUNT-SHORT）",
                         "UNRESOLVED_STATED_CARDS_SHORT の事例 #public-counts・#deck-contents の sites・condition（今のコードの行。#deck-contents にワザの要素の山札の場面を加えた）と "
                         "implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR10-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9 の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-STATED-COUNT-SHORT・PC-HIDDEN-SEARCH-EMPTY は proposal のまま）は変えていない")},
    {"version": "0.258.0", "work": "「最大 N」「好きなだけ」で 0 を選べる続行規約 1 件の採用・実装（10 の停止コード。開発用の部分的な集合 CS-KYUURA-PLAY-TR11@1）",
     "document": "docs/play-convention-tr11-v0.258.md",
     "base": {"commit": "c84586c", "branch_of_base": "main（0.257.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR11-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-UP-TO-ZERO に 10 コードを加えた。厳密側・既存の集合・PW3・採用済みの ER9・H4 の規約は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-UP-TO-ZERO）",
                         "10 の停止コードの implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR11-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10 の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-UP-TO-ZERO は proposal のまま）は変えていない")},
    {"version": "0.259.0", "work": "特殊能力で選ぶカードが 0 枚になるとき（PW3）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR12@1）と、0.258.0 の規約の記録の修正",
     "document": "docs/play-convention-tr12-v0.259.md",
     "base": {"commit": "e8366af", "branch_of_base": "main（0.258.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR12-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-UP-TO-ZERO に PW3 を加えた。厳密側・既存の集合は変えていない。0.258.0 の規約 PC-UP-TO-ZERO-CHOICE@1 の記録は、相手に見せない決定の選べる数を書かない"
                  "ようにした（不具合の修正。規約の内容・照合値は同じ）。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-UP-TO-ZERO）",
                         "UNRESOLVED_POWER_ZERO_CARDS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR12-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11 の集合では今のまま止まる）。族・安全境界・規約（conventions）・方針の案"
                   "（PC-UP-TO-ZERO は proposal のまま）は変えていない")},
    {"version": "0.260.0", "work": "［でんせつのからだ］のポケモンを対象にするトレーナー（LB1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR13@1）",
     "document": "docs/play-convention-tr13-v0.260.md",
     "base": {"commit": "1d5f11e", "branch_of_base": "main（0.259.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR13-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に LB1 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_LEGEND_BODY_TRAINER_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR13-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12 の集合では今のまま止まる）。族・安全境界・規約（conventions）・"
                   "方針の案は変えていない")},
    {"version": "0.261.0", "work": "ワザの効果でバトル場のポケモンをもどすときのきぜつの順番（RD9）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR14@1）",
     "document": "docs/play-convention-tr14-v0.261.md",
     "base": {"commit": "b5c7fce", "branch_of_base": "main（0.260.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR14-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-KNOCKOUT-READINGS に RD9 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-KNOCKOUT-READINGS）",
                         "UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR14-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13 の集合では今のまま止まる）。族・安全境界・規約（conventions）・"
                   "方針の案は変えていない")},
    {"version": "0.262.0", "work": "無色がまざるワザの多いエネルギーの数え方（HC4）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR15@1）",
     "document": "docs/play-convention-tr15-v0.262.md",
     "base": {"commit": "56100a8", "branch_of_base": "main（0.261.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR15-* の 2 項目（2026-12-16。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ENERGY-READINGS に HC4 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ENERGY-READINGS）",
                         "UNRESOLVED_EXTRA_ENERGY_COLORLESS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR15-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14 の集合では今のまま止まる）。族・安全境界・規約"
                   "（conventions）・方針の案は変えていない")},
    {"version": "0.263.0", "work": "こんらんの 20 ダメージをワザによるダメージとして扱う（A11）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR16@1）",
     "document": "docs/play-convention-tr16-v0.263.md",
     "base": {"commit": "72f5a0b", "branch_of_base": "main（0.262.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR16-* の 2 項目（2026-12-17。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-DAMAGE-READINGS に A11 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-DAMAGE-READINGS）",
                         "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR16-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15 の集合では今のまま止まる）。族・安全境界・規約"
                   "（conventions）・方針の案は変えていない")},
    {"version": "0.264.0", "work": "色マーカーののっていないポケモンを選んだ「ハイパーテクスチャー」（HX1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR17@1）",
     "document": "docs/play-convention-tr17-v0.264.md",
     "base": {"commit": "4b1ea54", "branch_of_base": "main（0.263.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR17-* の 2 項目（2026-12-17。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に HX1 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR17-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16 の集合では今のまま止まる）。族・安全境界・規約"
                   "（conventions）・方針の案は変えていない")},
    {"version": "0.265.0", "work": "「相手のポケモンにのっているダメージカウンター」を相手の対戦ポケモンだけで数える（CD4）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR18@1）",
     "document": "docs/play-convention-tr18-v0.265.md",
     "base": {"commit": "d7754b5", "branch_of_base": "main（0.264.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR18-* の 2 項目（2026-12-17。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に CD4 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_OPPONENT_POKEMON_COUNTERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR18-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17 の集合では今のまま止まる）。族・安全境界・規約"
                   "（conventions）・方針の案は変えていない")},
    {"version": "0.266.0", "work": "「オウムがえし」で出すワザに必要なエネルギーを求めない（MM2 のエネルギーの部分）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR19@1）",
     "document": "docs/play-convention-tr19-v0.266.md",
     "base": {"commit": "1dabb37", "branch_of_base": "main（0.265.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR19-* の 2 項目（2026-12-17。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に MM2 のエネルギーの部分を加えた。MM2 の条件の部分は入れていない。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR19-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18 の集合では今のまま止まる）。族・安全境界・"
                   "規約（conventions）・方針の案は変えていない")},
    {"version": "0.267.0", "work": "説明が弱点・抵抗力について書いていない控えへのダメージに弱点・抵抗力を計算しない（JS1）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR20@1）",
     "document": "docs/play-convention-tr20-v0.267.md",
     "base": {"commit": "0dc7a76", "branch_of_base": "main（0.266.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR20-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-DAMAGE-READINGS に JS1 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-DAMAGE-READINGS）",
                         "UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR20-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19 の集合では今のまま止まる）。族・"
                   "安全境界・規約（conventions）・方針の案は変えていない")},
    {"version": "0.268.0", "work": "効果を受けない相手の対戦ポケモンへの効果だけを決めるこの要素のコインを説明どおり投げる（HC3 の一部）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR21@1）",
     "document": "docs/play-convention-tr21-v0.268.md",
     "base": {"commit": "2b9eace", "branch_of_base": "main（0.267.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR21-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-NULLIFIED-COINS に HC3 のこの要素のコインの箇所を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-NULLIFIED-COINS）",
                         "UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR21-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20 の集合では今のまま止まる）。族・"
                   "安全境界・規約（conventions）・方針の案は変えていない")},
    {"version": "0.269.0", "work": "ダメージを受けないポケモンへのダメージの量だけを決めるコインを説明どおり投げる（v0.4b の一部）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR22@1）",
     "document": "docs/play-convention-tr22-v0.269.md",
     "base": {"commit": "2189d14", "branch_of_base": "main（0.268.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR22-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-NULLIFIED-COINS に v0.4b の 3 か所の確かめを加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-NULLIFIED-COINS）",
                         "UNRESOLVED_PREVENTED_COIN_DAMAGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わり、3 か所の確かめが 1 つの関数になった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR22-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21 の集合では今のまま止まる）。族・"
                   "安全境界・規約（conventions）・方針の案は変えていない")},
    {"version": "0.270.0", "work": "「とうめい」で受けないと決まったあとの効果を決めるコインを説明どおり投げる（T19b の 2 つの経路）続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR23@1）",
     "document": "docs/play-convention-tr23-v0.270.md",
     "base": {"commit": "79e8618", "branch_of_base": "main（0.269.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR23-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-NULLIFIED-COINS に T19b の 2 つの経路を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-NULLIFIED-COINS）",
                         "UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わり、2 か所の確かめが 1 つの関数になった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR23-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22 の集合の動作は"
                   "変えていない）。族・安全境界・方針の案は変えていない。規約の照会に、経路ごとの照会（continuation_for_path）を足した（今までの照会は同じ）")},
    {"version": "0.271.0", "work": "弱点（抵抗力）のないポケモンの弱点（抵抗力）を「かえる」ワザ（PG1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR24@1）",
     "document": "docs/play-convention-tr24-v0.271.md",
     "base": {"commit": "ce86ac2", "branch_of_base": "main（0.270.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR24-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に PG1 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わり、2 か所の確かめが 1 つの関数になった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR24-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23 の集合では"
                   "今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.272.0", "work": "同じ力が 2 匹以上ではたらきうるとき（DF1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR25@1）",
     "document": "docs/play-convention-tr25-v0.272.md",
     "base": {"commit": "e7392ef", "branch_of_base": "main（0.271.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR25-* の 2 項目（2026-12-18。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS に DF1 の［わるいはどう］の箇所を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_SELF_EXCLUDING_POWER_COPIES の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR25-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24 の"
                   "集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.273.0", "work": "ワザの処理が終わって変身がもどったポケモンのきぜつの時点（TK1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR26@1）",
     "document": "docs/play-convention-tr26-v0.273.md",
     "base": {"commit": "33518cb", "branch_of_base": "main（0.272.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR26-* の 2 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-KNOCKOUT-READINGS に TK1 のワザの終わりの解除の箇所を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-KNOCKOUT-READINGS）",
                         "UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR26-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.274.0", "work": "「ダメージを与えた後、…」の効果で、ダメージを与えなかったとき（Z23）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR27@1）",
     "document": "docs/play-convention-tr27-v0.274.md",
     "base": {"commit": "a347d01", "branch_of_base": "main（0.273.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR27-* の 2 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-NULLIFIED-COINS に Z23 を加えた。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-NULLIFIED-COINS）",
                         "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE の implementation_sites・current_stop（停止の 4 か所を 1 つの関数にまとめ、規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR27-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.275.0", "work": "［へんしん］のメタモンのワザの説明が、ついている「○」エネルギー（カード）を数える・トラッシュするとき（TE1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR28@1）",
     "document": "docs/play-convention-tr28-v0.275.md",
     "base": {"commit": "98f25ea", "branch_of_base": "main（0.274.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR28-* の 2 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-COPY-SCOPE を partly_agreed にした。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-COPY-SCOPE）",
                         "UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR28-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26・TR27 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.276.0", "work": "［だつりょくえき］で、ダメージを与えたポケモンにエネルギーカードがついていないとき（DR13）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR29@1）",
     "document": "docs/play-convention-tr29-v0.276.md",
     "base": {"commit": "2d3cfba", "branch_of_base": "main（0.275.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR29-* の 2 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-USE-WITHOUT-EFFECT の合意に 1 項目を足した。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-USE-WITHOUT-EFFECT）",
                         "UNRESOLVED_ENERGY_DRAIN_NO_ENERGY の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR29-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26・TR27・TR28 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.277.0", "work": "「じごくのほのお」でトラッシュする悪エネルギーの「+10」（DK1）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR30@1）",
     "document": "docs/play-convention-tr30-v0.277.md",
     "base": {"commit": "f9f65d6", "branch_of_base": "main（0.276.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR30-* の 2 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-DAMAGE-READINGS の合意に 1 項目を足した。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-DAMAGE-READINGS）",
                         "UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR30-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26・TR27・TR28・TR29 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.278.0", "work": "オニスズメの「オウムがえし」（OM1・OM2）の続行規約 2 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR31@1）",
     "document": "docs/play-convention-tr31-v0.278.md",
     "base": {"commit": "c025c26", "branch_of_base": "main（0.277.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR31-* の 3 項目（2026-12-19。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS の合意に 2 項目を足した。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS）",
                         "UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT・UNRESOLVED_MIRROR_MOVE_NON_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR31-* の 3 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26・TR27・TR28・TR29・TR30 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.279.0", "work": "番をまたぐ効果を与えるワザを、相手のワザとして使えるようにする（返す効果・「どくをだす」・相手のワザを使えなくする効果・「おいうち」。エンジンの未対応の一部の実装）",
     "document": "docs/copied-lasting-effects-v0.279.md",
     "base": {"commit": "f7a1262", "branch_of_base": "main（0.278.0）"},
     "approval": ("利用者の依頼（2026-12-19。エンジンの未対応 UNSUPPORTED_COPIED_ATTACK の実装）。続行規約の採用ではない。ルールの読み方・規約・規約の集合・"
                  "decision_status・continuation_agreements は変えていない"),
     "changed_entries": ["停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": [],
     "unchanged": ("研究の停止コードは active のまま。UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK は、写したポケモンのカードにないワザを指す効果・"
                   "場に出てから 1 回しか使えないワザでは今のまま止まる。族・安全境界・方針の案は変えていない")},
    {"version": "0.280.0", "work": "リポジトリの外の検証の証跡の場所を、固定の C:/dev/... から、環境変数 KYUURA_EXTERNAL_ROOT（なければリポジトリの親のフォルダ）の下にする（Linux への移行の準備）",
     "document": "docs/external-paths-v0.280.md",
     "base": {"commit": "3ae957a", "branch_of_base": "main（0.279.0）"},
     "approval": ("利用者の依頼（2026-12-20。固定パスの直し）。エンジンの動作・ルールの読み方・規約・規約の集合・"
                  "decision_status・continuation_agreements は変えていない"),
     "changed_entries": ["evidence.tool_evidence_root を、場所によらない書き方 $KYUURA_EXTERNAL_ROOT/kyuura-engine-verification にした（証跡の中身・sha256 は変えていない）"],
     "new_entries": [],
     "unchanged": "停止コード・事例・族・安全境界・方針の案は変えていない。過去の記録の中の C:/dev/... の文は、記録した時点の場所としてそのまま残す"},
    {"version": "0.281.0", "work": "［わるいはどう］がはたらきうるワザのダメージの要素を無効にしたとき（DP1 の 1 つの経路）の続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR32@1）",
     "document": "docs/play-convention-tr32-v0.281.md",
     "base": {"commit": "b3a7dbd", "branch_of_base": "main（0.280.0）。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md のコミットの上"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR32-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TIMING-READINGS を decision_required から partly_agreed にした（合意 1 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TIMING-READINGS）",
                         "UNRESOLVED_DARK_PULSE_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR32-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("研究の停止コードは active のまま（厳密側・S2a・PO・TR3・TR4・TR6・TR7・TR8・TR9・TR10・TR11・TR12・TR13・TR14・TR15・TR16・TR17・TR18・TR19・TR20・TR21・TR22・TR23・TR24・"
                   "TR25・TR26・TR27・TR28・TR29・TR30・TR31 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.282.0", "work": "写したワザの「次の自分の番、このカードは「（このワザ）」を使えない」を写したポケモンが持つ続行規約 1 件の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR33@1）",
     "document": "docs/play-convention-tr33-v0.282.md",
     "base": {"commit": "1fe69a8", "branch_of_base": "main（0.281.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR33-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-COPY-SCOPE の合意に 1 項目を足した。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-COPY-SCOPE）",
                         "UNSUPPORTED_COPIED_ATTACK・UNSUPPORTED_MIRROR_MOVE_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR33-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": ("停止コードは active のまま（厳密側・S2a・PO・TR3〜TR32 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない")},
    {"version": "0.283.0", "work": "2 匹以上の「とうめい」のコインを、バトル場 → ベンチの並びの順に投げる続行規約 1 件（T27）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR34@1）",
     "document": "docs/play-convention-tr34-v0.283.md",
     "base": {"commit": "c6cebb1", "branch_of_base": "main（0.282.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR34-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ORDER-RULE を decision_required から partly_agreed にした（合意 1 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ORDER-RULE）",
                         "UNRESOLVED_TRANSPARENCY_COIN_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR34-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR33 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.284.0", "work": "きぜつしたときに使える特殊能力の候補が 2 つ以上あるとき、持ち主が順番を選ぶ続行規約 1 件（P32）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR35@1）",
     "document": "docs/play-convention-tr35-v0.284.md",
     "base": {"commit": "04f0625", "branch_of_base": "main（0.283.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR35-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ORDER-RULE は partly_agreed のまま（合意 2 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ORDER-RULE の合意・注記）",
                         "UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR35-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR34 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.285.0", "work": "1 つのワザで 2 つ以上の「ダメージを受けたとき」の効果がはたらくとき、持ち主が順番を選ぶ続行規約 1 件（C34・C35）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR36@1）",
     "document": "docs/play-convention-tr36-v0.285.md",
     "base": {"commit": "79f365c", "branch_of_base": "main（0.284.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR36-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ORDER-RULE は partly_agreed のまま（合意 3 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ORDER-RULE の合意・注記）",
                         "UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR36-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR35 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.286.0", "work": "［へんしょく］で変えた色が、場をはなれる・進化する・もう一度変えるまで続く続行規約 1 件（VS1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR37@1）",
     "document": "docs/play-convention-tr37-v0.286.md",
     "base": {"commit": "4941038", "branch_of_base": "main（0.285.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR37-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ENERGY-READINGS は partly_agreed のまま（合意 2 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ENERGY-READINGS の合意・注記）",
                         "UNRESOLVED_SHIFT_COLOR_DURATION の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR37-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR36 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.287.0", "work": "「いしなだれ」で相手の対戦ポケモンも選べ、別のダメージとして受ける続行規約 1 件（SLD1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR38@1）",
     "document": "docs/play-convention-tr38-v0.287.md",
     "base": {"commit": "007d92b", "branch_of_base": "main（0.286.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR38-* の 2 項目（2026-12-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-DAMAGE-READINGS は partly_agreed のまま（合意 5 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-DAMAGE-READINGS の合意・注記）",
                         "UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR38-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR37 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.288.0", "work": "全体のテストを複数のプロセスで並べて実行する道具（tools/test_runner.py --jobs）と、カードデータの採用の記録の検査（scripts/check_card_sources.py）の 2 乗の時間の直し",
     "document": "docs/parallel-tests-v0.288.md",
     "base": {"commit": "1f0f21b", "branch_of_base": "main（0.287.0）"},
     "approval": ("利用者の依頼（2026-12-21。テストの並列化）。エンジンの動作・ルールの読み方・規約・規約の集合・"
                  "decision_status・continuation_agreements は変えていない"),
     "changed_entries": [],
     "new_entries": [],
     "unchanged": "停止コード・事例・族・安全境界・方針の案・停止箇所の行番号は変えていない"},
    {"version": "0.289.0", "work": "こんらん状態のポケモンが手順 4 でワザを失敗したら、こんらんのコインは投げない続行規約 1 件（AC6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR39@1）",
     "document": "docs/play-convention-tr39-v0.289.md",
     "base": {"commit": "1f0f21b", "branch_of_base": "main（0.287.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR39-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ORDER-RULE は partly_agreed のまま（合意 4 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ORDER-RULE の合意・注記）",
                         "UNRESOLVED_ATTACK_CHECK_CONFUSION の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR39-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR38 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.290.0", "work": "時点の決まらない「はがしてすてる」・「はがして手札にもどす」ワザで、はがすのをワザの効果として扱う続行規約 1 件（HC1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR40@1）",
     "document": "docs/play-convention-tr40-v0.290.md",
     "base": {"commit": "1ebcaf6", "branch_of_base": "main（0.289.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR40-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TIMING-READINGS は partly_agreed のまま（合意 2 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TIMING-READINGS の合意・注記）",
                         "UNRESOLVED_DISCARD_ENERGY_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR40-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR39 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.291.0", "work": "変わり身の術の入れ替えを、ワザの要素より先に投げるコインの前に聞く続行規約 1 件（NT1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR41@1）",
     "document": "docs/play-convention-tr41-v0.291.md",
     "base": {"commit": "9298f87", "branch_of_base": "main（0.290.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR41-* の 2 項目（2026-12-20。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-ORDER-RULE は partly_agreed のまま（合意 5 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-ORDER-RULE の合意・注記）",
                         "UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR41-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR40 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.292.0", "work": "変わり身の術がついたポケモンを山札・手札にもどすとき、変わり身の術もいっしょにもどす続行規約 1 件（NT2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR42@1）",
     "document": "docs/play-convention-tr42-v0.292.md",
     "base": {"commit": "d40382d", "branch_of_base": "main（0.291.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR42-* の 2 項目（2026-12-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TEXT-READINGS は partly_agreed のまま（合意 10 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TEXT-READINGS の合意・注記）",
                         "UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR42-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR41 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.293.0", "work": "フラッシュでおもてにした山札のカードを見えないまま手札へ移すとき、相手にも見えるものとして進める続行規約 1 件（FU3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR43@1）",
     "document": "docs/play-convention-tr43-v0.293.md",
     "base": {"commit": "fc28037", "branch_of_base": "main（0.292.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR43-* の 2 項目（2026-12-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-FACE-UP-DECK を decision_required から partly_agreed にした（合意 1 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-FACE-UP-DECK の状態・合意・注記）",
                         "UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR43-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR42 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.294.0", "work": "きあいのハチマキのコインを、残りHPがなくなった時点で投げる続行規約 1 件（FB1。F2 のうちきあいのハチマキの部分）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR44@1）",
     "document": "docs/play-convention-tr44-v0.294.md",
     "base": {"commit": "3c342f1", "branch_of_base": "main（0.293.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR44-* の 2 項目（2026-12-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-KNOCKOUT-READINGS は partly_agreed のまま（合意 4 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-KNOCKOUT-READINGS の合意・注記）",
                         "UNRESOLVED_FOCUS_BAND_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR44-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR43 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {"version": "0.295.0", "work": "［ときわたり］のコインを、残りHPがなくなった時点で投げる続行規約 1 件（TW1。F2 のうち［ときわたり］の部分）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR45@1）",
     "document": "docs/play-convention-tr45-v0.295.md",
     "base": {"commit": "49ceb2a", "branch_of_base": "main（0.294.0）"},
     "approval": ("利用者の採用は continuation_agreements の AGR-PLAY-TR45-* の 2 項目（2026-12-21。続行側の集合の規約の採用で、公式の裁定・kyuura の研究上の解決ではない）。"
                  "DEC-TIMING-READINGS は partly_agreed のまま（合意 3 項目）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた"),
     "changed_entries": ["decision_status（DEC-TIMING-READINGS の合意・注記）",
                         "UNRESOLVED_TIME_TRAVEL_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）",
                         "停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）"],
     "new_entries": ["continuation_agreements（AGR-PLAY-TR45-* の 2 項目。項目ごとの出典 source）"],
     "unchanged": "研究の停止コードは active のまま（厳密側・S2a・PO・TR3〜TR44 の集合では今のまま止まる）。族・安全境界・方針の案は変えていない"},
    {'version': '0.323.0',
     'work': '写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつは、相手のきぜつと同時に判定する。きぜつのあとの交代で出して変身したポケモンのきぜつは、出したすぐあとに判定する続行規約 1 件（TK1。決定用の一覧の H1）の採用・実装（開発用の部分的な集合 '
             'CS-KYUURA-PLAY-TR46@1）',
     'document': 'docs/play-convention-tr46-v0.323.md',
     'base': {'commit': '76682fd', 'branch_of_base': 'main（0.322.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR46-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR46-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.324.0',
     'work': '「やみのはどう」・「モクモク」の効果の間に場に出た・進化したポケモンの特殊能力も止まる続行規約 1 件（DW1。決定用の一覧の H6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR47@1）',
     'document': 'docs/play-convention-tr47-v0.324.md',
     'base': {'commit': 'ae5db6c', 'branch_of_base': 'main（0.323.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR47-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_DARK_WAVE_NEW_POKEMON の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR47-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.326.0',
     'work': '相手のワザの途中で残りHPが「10」になったら、［ずらかる］はその時点ではたらく続行規約 1 件（SC1。決定用の一覧の H7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR48@1）',
     'document': 'docs/play-convention-tr48-v0.326.md',
     'base': {'commit': '4ab4cb1', 'branch_of_base': 'main（0.325.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR48-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_SCRAM_TIMING#command の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR48-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.328.0',
     'work': 'ダメージを受けないポケモンを選んだときも、そのダメージを決めるコインは説明どおり投げる続行規約 1 件（v0.4b。決定用の一覧の H2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR49@1）',
     'document': 'docs/play-convention-tr49-v0.328.md',
     'base': {'commit': 'b1b5729', 'branch_of_base': 'main（0.327.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR49-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_COIN_DAMAGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR49-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.329.0',
     'work': 'ワザを使うときにコインを投げる効果を 2 つ以上受けていたら、効果ごとに 1 枚ずつ、受けた順に投げる続行規約 1 件（AC13。決定用の一覧の H8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR50@1）',
     'document': 'docs/play-convention-tr50-v0.329.md',
     'base': {'commit': 'dab5a32', 'branch_of_base': 'main（0.328.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR50-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_MULTIPLE_ATTACK_CHECKS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR50-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.330.0',
     'work': '［へんしん］のメタモンのエネルギーは、必要なエネルギーに無色がまじるワザの「多いエネルギー」でも、どの色としても数える続行規約 1 件（TE1。決定用の一覧の H3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR51@1）',
     'document': 'docs/play-convention-tr51-v0.330.md',
     'base': {'commit': 'ac28378', 'branch_of_base': 'main（0.329.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR51-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR51-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.331.0',
     'work': 'オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・ワザを使うときのコインの効果も、1 度だけ与える続行規約 1 件（OM1。決定用の一覧の H4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR52@1）',
     'document': 'docs/play-convention-tr52-v0.331.md',
     'base': {'commit': 'a9808ef', 'branch_of_base': 'main（0.330.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR52-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR52-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.332.0',
     'work': '「きぜつ」しない効果（こらえる・こうてつか）は、残りHPがなくなった時点で残りHPを「10」にする続行規約 1 件（KS1。決定用の一覧の H9）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR53@1）',
     'document': 'docs/play-convention-tr53-v0.332.md',
     'base': {'commit': 'de11160', 'branch_of_base': 'main（0.331.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR53-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_KO_SURVIVAL_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR53-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.333.0',
     'work': 'ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーカードとして数える・選べる続行規約 1 件（RB1。決定用の一覧の H10）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR54@1）',
     'document': 'docs/play-convention-tr54-v0.333.md',
     'base': {'commit': 'a40bc62', 'branch_of_base': 'main（0.332.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR54-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ENERGY-READINGS の合意・注記）',
                         'UNRESOLVED_RAINBOW_ENERGY_TYPE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR54-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.334.0',
     'work': '［とうめい］で受けないと決まったあとの、「おもて」と「うら」で別の特殊状態にするコインも、説明どおり投げる続行規約 1 件（T19b。決定用の一覧の H5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR55@1）',
     'document': 'docs/play-convention-tr55-v0.334.md',
     'base': {'commit': '15a085b', 'branch_of_base': 'main（0.333.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR55-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR55-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.335.0',
     'work': '「みらいよち」で山札が 3 枚より少なければ、あるだけ見て並べかえる続行規約 1 件（LT1。決定用の一覧の H11）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR56@1）',
     'document': 'docs/play-convention-tr56-v0.335.md',
     'base': {'commit': 'eda4b4f', 'branch_of_base': 'main（0.334.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR56-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-STATED-COUNT-SHORT の合意・注記）',
                         'UNRESOLVED_ATTACK_DECK_TOP_SHORT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR56-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.336.0',
     'work': 'バトル場をはなれられないポケモンをもどす・入れ替えるかを決めるワザのコインは、説明どおり投げる。はなれない続行規約 1 件（AL2。決定用の一覧の H12）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR57@1）',
     'document': 'docs/play-convention-tr57-v0.336.md',
     'base': {'commit': 'dbdb245', 'branch_of_base': 'main（0.335.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR57-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_LEAVE_LOCK_NO_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR57-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.337.0',
     'work': 'きあいのハチマキのコインを先に投げ、「うら」で「きぜつ」するときだけ学習装置を使える続行規約 1 件（G40・G16。決定用の一覧の H13）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR58@1）',
     'document': 'docs/play-convention-tr58-v0.337.md',
     'base': {'commit': '62f90d4', 'branch_of_base': 'main（0.336.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR58-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_KO_PREVENTION_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR58-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.338.0',
     'work': '「ダメージシフト」で相手が効果を受けないとき、自分の側のダメージカウンターはとりのぞき、相手にはのせない続行規約 1 件（CX1。決定用の一覧の H14）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR59@1）',
     'document': 'docs/play-convention-tr59-v0.338.md',
     'base': {'commit': '038bf58', 'branch_of_base': 'main（0.337.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR59-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_COUNTER_TRANSFER_PROTECTED の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR59-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.351.0',
     'work': 'ポケモンチェックで、悪エネルギーのダメージもふくめて両方のプレイヤーのポケモンがきぜつするとき、どくまで終えてから、同時のきぜつとして判定する続行規約 1 件（ポケモンチェックの両方のきぜつ。決定用の一覧の J7）の採用・実装（開発用の部分的な集合 '
             'CS-KYUURA-PLAY-TR60@1）',
     'document': 'docs/play-convention-tr60-v0.351.md',
     'base': {'commit': 'bdb335a', 'branch_of_base': 'main（0.350.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR60-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR60-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.352.0',
     'work': 'トレーナー・特殊能力の処理のあとや、ポケモンチェックで、変身の姿が変わって HP がのっているダメージ以下になったポケモンを、すぐあと（ポケモンチェックでは変身のもとと同時）に「きぜつ」させる続行規約 1 件（TK1。決定用の一覧の J1）の採用・実装（開発用の部分的な集合 '
             'CS-KYUURA-PLAY-TR61@1）',
     'document': 'docs/play-convention-tr61-v0.352.md',
     'base': {'commit': '01aea82', 'branch_of_base': 'main（0.351.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR61-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR61-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.353.0',
     'work': '「おいうち」を受けたポケモンが「にげる」とき、入れ替えのあと、ベンチで受けるダメージにする続行規約 1 件（RR1。決定用の一覧の J13）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR62@1）',
     'document': 'docs/play-convention-tr62-v0.353.md',
     'base': {'commit': '7453cb8', 'branch_of_base': 'main（0.352.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR62-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_RETREAT_REACTION_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR62-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.354.0',
     'work': '残りHPが「10」のまま力がもどった［ずらかる］は、はたらかない続行規約 1 件（SC2。決定用の一覧の J14）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR63@1）',
     'document': 'docs/play-convention-tr63-v0.354.md',
     'base': {'commit': '815db79', 'branch_of_base': 'main（0.353.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR63-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_SCRAM_POWER_RESTORED の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR63-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.355.0',
     'work': '［きせきのかぜ］がはたらいているあいだは、ミラクルエネルギーのトラッシュする効果も消え、場に残る続行規約 1 件（MEW1。決定用の一覧の J15）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR64@1）',
     'document': 'docs/play-convention-tr64-v0.355.md',
     'base': {'commit': '10c6d80', 'branch_of_base': 'main（0.354.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR64-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_MIRACLE_ENERGY_UNDER_WIND の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR64-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.356.0',
     'work': '「かみなりショック」で、ひらいしんマーカーのある相手の対戦ポケモンは、10 ダメージと 20 ダメージを、別々のダメージとして受ける続行規約 1 件（HR1。決定用の一覧の J8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR65@1）',
     'document': 'docs/play-convention-tr65-v0.356.md',
     'base': {'commit': '2a7b9f6', 'branch_of_base': 'main（0.355.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR65-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-DAMAGE-READINGS の合意・注記）',
                         'UNRESOLVED_LIGHTNING_BOLT_DEFENDER_UNITS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR65-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.357.0',
     'work': 'ワザを使うポケモンについているレインボーエネルギーは、ワザの説明の「○」エネルギーの数にも入れる続行規約 1 件（RB1。決定用の一覧の J3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR66@1）',
     'document': 'docs/play-convention-tr66-v0.357.md',
     'base': {'commit': 'ba70da7', 'branch_of_base': 'main（0.356.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR66-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ENERGY-READINGS の合意・注記）',
                         'UNRESOLVED_RAINBOW_ENERGY_TYPE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR66-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.358.0',
     'work': '［とうめい］で受けないと決まったあとの、2 つの特殊状態や、ダメージの決まった「どく」を決めるコインも、説明どおり投げる続行規約 1 件（T19b。決定用の一覧の J2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR67@1）',
     'document': 'docs/play-convention-tr67-v0.358.md',
     'base': {'commit': '44aee83', 'branch_of_base': 'main（0.357.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR67-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR67-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.359.0',
     'work': '［だつりょくえき］は、ダメージを与えたポケモンの残りHPがなくなっていても、説明どおりコインを投げ、「おもて」ならエネルギーカードをトラッシュする続行規約 1 件（DR8。決定用の一覧の J9）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR68@1）',
     'document': 'docs/play-convention-tr68-v0.359.md',
     'base': {'commit': '2d555c2', 'branch_of_base': 'main（0.358.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR68-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_ENERGY_DRAIN_ATTACKER_KNOCKED_OUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR68-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.360.0',
     'work': '相手のワザを自分のワザとして使い、「はがして手札にもどす」エネルギーカードがついていなければ、ワザは失敗する続行規約 1 件（HC9。決定用の一覧の J10）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR69@1）',
     'document': 'docs/play-convention-tr69-v0.360.md',
     'base': {'commit': 'a85a94a', 'branch_of_base': 'main（0.359.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR69-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR69-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.361.0',
     'work': '「みずかき」で山札が 3 枚より少ないプレイヤーは、あるだけ見る続行規約 1 件（LT1。決定用の一覧の J4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR70@1）',
     'document': 'docs/play-convention-tr70-v0.361.md',
     'base': {'commit': 'acf887c', 'branch_of_base': 'main（0.360.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR70-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-STATED-COUNT-SHORT の合意・注記）',
                         'UNRESOLVED_ATTACK_DECK_TOP_SHORT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR70-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.362.0',
     'work': '［とうめい］のポケモンが、ワザの効果で［とうめい］のポケモンと入れ替わるとき、［とうめい］のコインは、ワザの処理で受ける順に投げる続行規約 1 件（T27。決定用の一覧の J5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR71@1）',
     'document': 'docs/play-convention-tr71-v0.362.md',
     'base': {'commit': 'fd4185e', 'branch_of_base': 'main（0.361.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR71-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_TRANSPARENCY_COIN_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR71-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.363.0',
     'work': 'まきちらせ!ベトベトガスは、使った時に場にいたポケモンの特殊能力だけを止める。あとから進化した・場に出たポケモンの特殊能力は止まらない続行規約 1 件（GG1。決定用の一覧の J11）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR72@1）',
     'document': 'docs/play-convention-tr72-v0.363.md',
     'base': {'commit': '391337f', 'branch_of_base': 'main（0.362.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR72-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_GOOP_GAS_NEW_POKEMON の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR72-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.364.0',
     'work': 'ピジョンの「オウムがえし」は、出すワザの説明が書く「…の時だけ、使える」の条件をみたしていなくても、そのワザを出せる続行規約 1 件（MM2。決定用の一覧の J6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR73@1）',
     'document': 'docs/play-convention-tr73-v0.364.md',
     'base': {'commit': '3b2eb06', 'branch_of_base': 'main（0.363.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR73-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR73-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.365.0',
     'work': '［へんしん］のメタモンは、タケシのキュウコンの姿になっても、写した［ばける］を使えない続行規約 1 件（TF1。決定用の一覧の J12）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR74@1）',
     'document': 'docs/play-convention-tr74-v0.365.md',
     'base': {'commit': '693f3da', 'branch_of_base': 'main（0.364.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR74-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR74-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.366.0',
     'work': '［おとしあな］のダメージは、入れ替えのあとにベンチで受けるので、控えのタケシのサイドンの［ベンチガード］を使える続行規約 1 件（SH1。決定用の一覧の J16）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR75@1）',
     'document': 'docs/play-convention-tr75-v0.366.md',
     'base': {'commit': 'b11b7a2', 'branch_of_base': 'main（0.365.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR75-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_SINKHOLE_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR75-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.367.0',
     'work': 'オニスズメの「オウムがえし」で、受けた「いやなおと」の「+20」の効果も、1 度だけ与える続行規約 1 件（OM1。決定用の一覧の J17）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR76@1）',
     'document': 'docs/play-convention-tr76-v0.367.md',
     'base': {'commit': '1471a18', 'branch_of_base': 'main（0.366.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR76-* の 2 項目（2026-12-22。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR76-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.368.0',
     'work': '返すダメージで 2 つ以上の「ダメージを受けたとき」の効果がはたらくときも、持ち主が順番を選ぶ続行規約 1 件（C34・C35。決定用の一覧の J18）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR77@1）',
     'document': 'docs/play-convention-tr77-v0.368.md',
     'base': {'commit': '53de809', 'branch_of_base': 'main（0.367.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR77-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR77-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.372.0',
     'work': '［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュなどを決めるコインも、説明どおり投げる続行規約 1 件（T19b。決定用の一覧の K1（T19b））の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR78@1）',
     'document': 'docs/play-convention-tr78-v0.372.md',
     'base': {'commit': 'a279699', 'branch_of_base': 'main（0.371.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR78-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR78-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.373.0',
     'work': 'ダメージを受けないポケモンへの、［XXXXX］のコインと、「ほのおのかぜ」のコインも、説明どおり投げる続行規約 1 件（v0.4b。決定用の一覧の K1（v0.4b））の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR79@1）',
     'document': 'docs/play-convention-tr79-v0.373.md',
     'base': {'commit': '916c3eb', 'branch_of_base': 'main（0.372.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR79-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_COIN_DAMAGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR79-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.374.0',
     'work': '［KEEP］でなくなる、エネルギーカードのトラッシュだけを決めるコインも、説明どおり投げる続行規約 1 件（KP2。決定用の一覧の K2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR80@1）',
     'document': 'docs/play-convention-tr80-v0.374.md',
     'base': {'commit': 'e901d8a', 'branch_of_base': 'main（0.373.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR80-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_KEEP_VOIDED_DISCARD_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR80-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.375.0',
     'work': '［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるコインも、説明どおり投げる続行規約 1 件（AP1。決定用の一覧の K3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR81@1）',
     'document': 'docs/play-convention-tr81-v0.375.md',
     'base': {'commit': '4309f1f', 'branch_of_base': 'main（0.374.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR81-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_DISCARD_PROTECTED_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR81-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.376.0',
     'work': '「ゆびをふる」で、ベンチに空きがないときの「いっしょにあそぼ」を写すと、写せて、ワザは失敗する続行規約 1 件（HC9。決定用の一覧の K10）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR82@1）',
     'document': 'docs/play-convention-tr82-v0.376.md',
     'base': {'commit': 'eb32b75', 'branch_of_base': 'main（0.375.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR82-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR82-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.377.0',
     'work': '「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなればきぜつする続行規約 1 件（AL1。決定用の一覧の K6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR83@1）',
     'document': 'docs/play-convention-tr83-v0.377.md',
     'base': {'commit': 'b162b05', 'branch_of_base': 'main（0.376.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR83-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_LEAVE_LOCK_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR83-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.378.0',
     'work': 'ワザを使うときのコインを、［XXXXX］のコインより先に投げ、ワザが失敗したら［XXXXX］のコインは投げない続行規約 1 件（XP1。決定用の一覧の K8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR84@1）',
     'document': 'docs/play-convention-tr84-v0.378.md',
     'base': {'commit': 'a9c679f', 'branch_of_base': 'main（0.377.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR84-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_GROUP_POWER_COIN_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR84-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.379.0',
     'work': '先攻の最初の番の「スケッチ」は、使うことはできるが失敗する続行規約 1 件（SK1。決定用の一覧の K9）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR85@1）',
     'document': 'docs/play-convention-tr85-v0.379.md',
     'base': {'commit': 'd625b2d', 'branch_of_base': 'main（0.378.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR85-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SKETCH_PRESENCE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR85-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.380.0',
     'work': '「やみのはどう」を受けない相手のポケモンの特殊能力は、止まらない続行規約 1 件（DW2。決定用の一覧の K7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR86@1）',
     'document': 'docs/play-convention-tr86-v0.380.md',
     'base': {'commit': '5c317c8', 'branch_of_base': 'main（0.379.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR86-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-SUPPRESSION-READINGS の合意・注記）',
                         'UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR86-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.381.0',
     'work': '写したワザの「次の自分の番の、別のワザのダメージを変える」効果は、写したポケモンが持つ続行規約 1 件（HC9。決定用の一覧の K15）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR87@1）',
     'document': 'docs/play-convention-tr87-v0.381.md',
     'base': {'commit': '3e672c5', 'branch_of_base': 'main（0.380.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR87-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNSUPPORTED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR87-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.382.0',
     'work': 'はんげきのツメのダメージカウンターによるきぜつを、ワザによるきぜつと同時のきぜつとして処理する続行規約 1 件（C18。決定用の一覧の K4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR88@1）',
     'document': 'docs/play-convention-tr88-v0.382.md',
     'base': {'commit': '8aff8cd', 'branch_of_base': 'main（0.381.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR88-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR88-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.383.0',
     'work': '［こんじょう］を、残りHPがなくなった時点で使い、「おもて」なら同じワザの残りの効果を受ける続行規約 1 件（G37。決定用の一覧の K5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR89@1）',
     'document': 'docs/play-convention-tr89-v0.383.md',
     'base': {'commit': '7279a98', 'branch_of_base': 'main（0.382.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR89-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR89-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.384.0',
     'work': '「オウムがえし」は、ほかのワザを使うワザを受けたとき、実際に処理したワザを出す続行規約 1 件（MM1。決定用の一覧の K12）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR90@1）',
     'document': 'docs/play-convention-tr90-v0.384.md',
     'base': {'commit': '27ab3a0', 'branch_of_base': 'main（0.383.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR90-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_RECEIVED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR90-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.385.0',
     'work': '「スケッチ」で写した「オウムがえし」を、ドーブルのワザとして説明どおり使う続行規約 1 件（HC9。決定用の一覧の K11）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR91@1）',
     'document': 'docs/play-convention-tr91-v0.385.md',
     'base': {'commit': '66a5e0a', 'branch_of_base': 'main（0.384.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR91-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR91-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.386.0',
     'work': 'おもてのカードがある山札の上に置くカードは、うらにする続行規約 1 件（FU4。決定用の一覧の K14）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR92@1）',
     'document': 'docs/play-convention-tr92-v0.386.md',
     'base': {'commit': '44c698f', 'branch_of_base': 'main（0.385.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR92-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-FACE-UP-DECK の合意・注記）',
                         'UNRESOLVED_FACE_UP_DECK_PLACE_TOP の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR92-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.387.0',
     'work': '［すごいへんしん］のメタモンは、［へんしん］のメタモンの姿になっても、写した［へんしん］を使えない続行規約 1 件（SV3。決定用の一覧の K13）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR93@1）',
     'document': 'docs/play-convention-tr93-v0.387.md',
     'base': {'commit': 'afd8b10', 'branch_of_base': 'main（0.386.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR93-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR93-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.390.0',
     'work': '［とうめい］で受けないと決まったあとの、相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げる続行規約 1 件（T19b。決定用の一覧の L1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR94@1）',
     'document': 'docs/play-convention-tr94-v0.390.md',
     'base': {'commit': '536e987', 'branch_of_base': 'main（0.389.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR94-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_EVADED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR94-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.391.0',
     'work': 'ピクシーの「ゆびをふる」は、相手のどのワザも必要な条件がたりなければ使えない続行規約 1 件（HC9。決定用の一覧の L4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR95@1）',
     'document': 'docs/play-convention-tr95-v0.391.md',
     'base': {'commit': '60ddc6d', 'branch_of_base': 'main（0.390.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR95-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR95-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.392.0',
     'work': '「どく」のポケモンが、ダメージの違う「どく」を受けたら、新しく受けた「どく」に置きかわる続行規約 1 件（TP3。決定用の一覧の L7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR96@1）',
     'document': 'docs/play-convention-tr96-v0.392.md',
     'base': {'commit': '663b409', 'branch_of_base': 'main（0.391.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR96-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_SPECIAL_POISON_OVERWRITE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR96-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.393.0',
     'work': '［へんしん］のメタモンは、「炎」「雷」などのエネルギーカードをトラッシュするワザで、どの色のカードでも選べる続行規約 1 件（TE1。決定用の一覧の L2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR97@1）',
     'document': 'docs/play-convention-tr97-v0.393.md',
     'base': {'commit': 'ba253dd', 'branch_of_base': 'main（0.392.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR97-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR97-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.394.0',
     'work': '1 つのワザで 2 匹の［ずらかる］が同時にはたらくなら、2 匹とも山札にもどしてから、まとめて 1 回切る続行規約 1 件（SC1。決定用の一覧の L3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR98@1）',
     'document': 'docs/play-convention-tr98-v0.394.md',
     'base': {'commit': 'e2c9e46', 'branch_of_base': 'main（0.393.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR98-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_SCRAM_TIMING#command の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR98-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.395.0',
     'work': '［すごいへんしん］のメタモンは、もう 1 匹の［すごいへんしん］のメタモンも選べる。力は 1 つだけ持つ続行規約 1 件（SV3。決定用の一覧の L5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR99@1）',
     'document': 'docs/play-convention-tr99-v0.395.md',
     'base': {'commit': 'fa151c6', 'branch_of_base': 'main（0.394.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR99-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR99-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.396.0',
     'work': '［すごいへんしん］で選んだポケモンがあとで進化したら、メタモンも進化したあとの姿になる続行規約 1 件（SV2。決定用の一覧の L6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR100@1）',
     'document': 'docs/play-convention-tr100-v0.396.md',
     'base': {'commit': 'a612040', 'branch_of_base': 'main（0.395.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR100-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR100-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.402.0',
     'work': '「にげる」で変身の姿が変わって HP がのっているダメージ以下になったポケモンを、「にげる」のすぐあとに「きぜつ」させる続行規約 1 件（TK1。決定用の一覧の M1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR101@1）',
     'document': 'docs/play-convention-tr101-v0.402.md',
     'base': {'commit': '24f07c0', 'branch_of_base': 'main（0.401.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR101-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR101-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.403.0',
     'work': '［へんしん］のメタモンは、相手の対戦ポケモンが［すごいへんしん］のメタモンでも同じ姿になる。写した［すごいへんしん］は使えない続行規約 1 件（TF1。決定用の一覧の M7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR102@1）',
     'document': 'docs/play-convention-tr102-v0.403.md',
     'base': {'commit': 'be0abb0', 'branch_of_base': 'main（0.402.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR102-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR102-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.404.0',
     'work': '［へんしん］のメタモンは、「たねポケモン」としてあつかう進化カードの姿になり、種類も「たねポケモン」としてあつかう続行規約 1 件（TF3。決定用の一覧の M6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR103@1）',
     'document': 'docs/play-convention-tr103-v0.404.md',
     'base': {'commit': '2e4a70d', 'branch_of_base': 'main（0.403.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR103-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVIVED_BASIC の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR103-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.405.0',
     'work': 'ワザの効果を受けない相手に「ペイント」を使うとき、コインは説明どおり投げ、結果は使わない続行規約 1 件（HC3。決定用の一覧の M3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR104@1）',
     'document': 'docs/play-convention-tr104-v0.405.md',
     'base': {'commit': '8e2521f', 'branch_of_base': 'main（0.404.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR104-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR104-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.406.0',
     'work': '［へんしん］のメタモンは、「○」エネルギーの数ぶんコインを投げるワザでも、どの色のエネルギーも数える続行規約 1 件（TE1。決定用の一覧の M4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR105@1）',
     'document': 'docs/play-convention-tr105-v0.406.md',
     'base': {'commit': '0845dba', 'branch_of_base': 'main（0.405.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR105-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR105-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.407.0',
     'work': 'スタジアムが入れかわって最大HP がのっているダメージ以下に下がったポケモンを、スタジアムを出したすぐあとに「きぜつ」させる続行規約 1 件（MH1。決定用の一覧の M2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR106@1）',
     'document': 'docs/play-convention-tr106-v0.407.md',
     'base': {'commit': '8a2b3b1', 'branch_of_base': 'main（0.406.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR106-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_MAX_HP_DROP の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR106-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.408.0',
     'work': '相手の「ドライアップ」は、［へんしん］のメタモンについているどの色のエネルギーカードも「水」としてトラッシュさせる続行規約 1 件（TE1。決定用の一覧の M5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR107@1）',
     'document': 'docs/play-convention-tr107-v0.408.md',
     'base': {'commit': '24fec37', 'branch_of_base': 'main（0.407.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR107-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR107-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.413.0',
     'work': '「場に出てから、1回しか使えない」ワザを写せる。写したポケモンも、場に出てから 1 回だけ使える続行規約 1 件（VA1。決定用の一覧の N1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR108@1）',
     'document': 'docs/play-convention-tr108-v0.413.md',
     'base': {'commit': 'ec14286', 'branch_of_base': 'main（0.412.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR108-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNSUPPORTED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR108-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.414.0',
     'work': '［すごいへんしん］のメタモンのエネルギーカードは、数える・トラッシュするときも、どの色としてもあつかう続行規約 1 件（SV5。決定用の一覧の N3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR109@1）',
     'document': 'docs/play-convention-tr109-v0.414.md',
     'base': {'commit': '0ba74d2', 'branch_of_base': 'main（0.413.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR109-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_ENERGY_COLORS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR109-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.415.0',
     'work': '［すごいへんしん］で、タケシのキュウコンを選べる。写した［ばける］は使えない続行規約 1 件（SV3。決定用の一覧の N2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR110@1）',
     'document': 'docs/play-convention-tr110-v0.415.md',
     'base': {'commit': '8c9af71', 'branch_of_base': 'main（0.414.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR110-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR110-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.416.0',
     'work': '［すごいへんしん］のメタモンも、「たねポケモン」としてあつかう進化カードの姿なら、「たねポケモン」だけとしてあつかう続行規約 1 件（TF3。決定用の一覧の N4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR111@1）',
     'document': 'docs/play-convention-tr111-v0.416.md',
     'base': {'commit': '7318860', 'branch_of_base': 'main（0.415.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR111-* の 2 項目（2026-12-23。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVIVED_BASIC の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR111-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.418.0',
     'work': 'バトル場をはなれて「きょだいか」の効果が消え、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる続行規約 1 件（MH1。決定用の一覧の O1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR112@1）',
     'document': 'docs/play-convention-tr112-v0.418.md',
     'base': {'commit': 'f8d36ee', 'branch_of_base': 'main（0.417.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR112-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_MAX_HP_DROP の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR112-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.419.0',
     'work': '「バトル場をはなれられない」効果を受けているあいだに残りHPが「10」になった［ずらかる］は、はたらかない続行規約 1 件（AL3。決定用の一覧の O2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR113@1）',
     'document': 'docs/play-convention-tr113-v0.419.md',
     'base': {'commit': '81f3b32', 'branch_of_base': 'main（0.418.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR113-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_LEAVE_LOCK_SCRAM の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR113-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.420.0',
     'work': '変身しているメタモンの「デンキとばし」は、どの色の基本エネルギーカードも「雷」として、控えにつけかえられる続行規約 1 件（TE1・SV5。決定用の一覧の O3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR114@1）',
     'document': 'docs/play-convention-tr114-v0.420.md',
     'base': {'commit': '9637317', 'branch_of_base': 'main（0.419.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR114-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR114-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.421.0',
     'work': 'オニスズメの「オウムがえし」で、受けた「バトル場をはなれられない」効果も、1 度だけ与える続行規約 1 件（OM1。決定用の一覧の O4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR115@1）',
     'document': 'docs/play-convention-tr115-v0.421.md',
     'base': {'commit': 'd527481', 'branch_of_base': 'main（0.420.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR115-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR115-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.422.0',
     'work': '「チェンジダメージ」で相手が効果を受けないときは、取り替えず、どちらのダメージカウンターも変えない続行規約 1 件（CX1。決定用の一覧の O5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR116@1）',
     'document': 'docs/play-convention-tr116-v0.422.md',
     'base': {'commit': 'da3ded1', 'branch_of_base': 'main（0.421.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR116-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_COUNTER_TRANSFER_PROTECTED の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR116-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.423.0',
     'work': 'ブラッキーの「だましうち」は、だれの効果も計算せず、書いてあるとおり 30 ダメージを与える続行規約 1 件（FA1。決定用の一覧の O6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR117@1）',
     'document': 'docs/play-convention-tr117-v0.423.md',
     'base': {'commit': '7749ae2', 'branch_of_base': 'main（0.422.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR117-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNRESOLVED_IGNORED_EFFECTS_SCOPE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR117-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.427.0',
     'work': 'ベイビィポケモンのルールのコインを先に投げ、「うら」なら、こんらんなどのコインは投げない続行規約 1 件（BQ1。決定用の一覧の P1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR118@1）',
     'document': 'docs/play-convention-tr118-v0.427.md',
     'base': {'commit': 'c583866', 'branch_of_base': 'main（0.426.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR118-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_BABY_RULE_COIN_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR118-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.428.0',
     'work': '［へんしん］のメタモンは、わるいオーダイルの姿にもなる。写した［いあつ］も、書いてあるとおりはたらく続行規約 1 件（TF1。決定用の一覧の P2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR119@1）',
     'document': 'docs/play-convention-tr119-v0.428.md',
     'base': {'commit': '4457878', 'branch_of_base': 'main（0.427.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR119-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR119-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.429.0',
     'work': '相手のポケモンについているレインボーエネルギーも、ワザの説明の「○」エネルギーカードとして数え、選べる続行規約 1 件（RB1。決定用の一覧の P3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR120@1）',
     'document': 'docs/play-convention-tr120-v0.429.md',
     'base': {'commit': '98f5c94', 'branch_of_base': 'main（0.428.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR120-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ENERGY-READINGS の合意・注記）',
                         'UNRESOLVED_RAINBOW_ENERGY_TYPE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR120-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.430.0',
     'work': '「バトル場は穴だらけ!」のダメージにも、受けるダメージを減らす効果を当てはめる続行規約 1 件（TD1。決定用の一覧の P5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR121@1）',
     'document': 'docs/play-convention-tr121-v0.430.md',
     'base': {'commit': 'b89f1ee', 'branch_of_base': 'main（0.429.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR121-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-DAMAGE-READINGS の合意・注記）',
                         'UNRESOLVED_TRAINER_DAMAGE_REDUCTION の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR121-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.431.0',
     'work': 'ワザの途中で決定を待つときも、［ショックボム］などで両方がきぜつするなら、同時のきぜつとして処理する続行規約 1 件（C18。決定用の一覧の P6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR122@1）',
     'document': 'docs/play-convention-tr122-v0.431.md',
     'base': {'commit': '13aba24', 'branch_of_base': 'main（0.430.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR122-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR122-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.432.0',
     'work': 'ワザの効果を受けない相手に「ロックオン」を使っても、自分への効果ははたらく続行規約 1 件（LO1。決定用の一覧の P4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR123@1）',
     'document': 'docs/play-convention-tr123-v0.432.md',
     'base': {'commit': '27543cd', 'branch_of_base': 'main（0.431.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR123-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_LOCK_ON_PROTECTED_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR123-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.433.0',
     'work': 'オニスズメの「オウムがえし」で、受けた「くいつく」の効果も、1 度だけ与える続行規約 1 件（OM1。決定用の一覧の P7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR124@1）',
     'document': 'docs/play-convention-tr124-v0.433.md',
     'base': {'commit': 'cff8057', 'branch_of_base': 'main（0.432.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR124-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR124-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.434.0',
     'work': '［いなびかり］・［つるでひっぱる］で控えにもどって最大HP が下がったポケモンを、同じ時点の反応がすべて終わってから「きぜつ」させる続行規約 1 件（MH1。決定用の一覧の P8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR125@1）',
     'document': 'docs/play-convention-tr125-v0.434.md',
     'base': {'commit': '74ef415', 'branch_of_base': 'main（0.433.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR125-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_MAX_HP_DROP の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR125-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.438.0',
     'work': 'ワザの効果を受けない相手に「しんけいどく」を使うとき、コインは説明どおり投げ、結果は使わない続行規約 1 件（HC3。決定用の一覧の Q7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR126@1）',
     'document': 'docs/play-convention-tr126-v0.438.md',
     'base': {'commit': 'a6b61cb', 'branch_of_base': 'main（0.437.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR126-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR126-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.439.0',
     'work': '山札が 3 枚より少ないときの「フラッシュサーチ」は、あるだけ見て、1 枚を手札に加える続行規約 1 件（LT1。決定用の一覧の Q8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR127@1）',
     'document': 'docs/play-convention-tr127-v0.439.md',
     'base': {'commit': '086ce69', 'branch_of_base': 'main（0.438.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR127-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-STATED-COUNT-SHORT の合意・注記）',
                         'UNRESOLVED_ATTACK_DECK_TOP_SHORT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR127-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.440.0',
     'work': 'オニスズメの「オウムがえし」で、受けた「なきごえ」の「-10」の効果も、1 度だけ与える続行規約 1 件（OM1。決定用の一覧の Q2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR128@1）',
     'document': 'docs/play-convention-tr128-v0.440.md',
     'base': {'commit': '8779d5c', 'branch_of_base': 'main（0.439.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR128-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR128-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.441.0',
     'work': '「きあいいっぱつ」を写せる。次の自分の番に写す「どつく」が、2 倍になるか、使えなくなる続行規約 1 件（HC9。決定用の一覧の Q4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR129@1）',
     'document': 'docs/play-convention-tr129-v0.441.md',
     'base': {'commit': '6cd8d2c', 'branch_of_base': 'main（0.440.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR129-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNSUPPORTED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR129-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.442.0',
     'work': '「ぱっときえる」を使ったポケモンについているトレーナーカードは、トラッシュする続行規約 1 件（VH1。決定用の一覧の Q5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR130@1）',
     'document': 'docs/play-convention-tr130-v0.442.md',
     'base': {'commit': '458a0be', 'branch_of_base': 'main（0.441.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR130-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNRESOLVED_VANISH_OTHER_ATTACHED の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR130-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.443.0',
     'work': 'クチバシティジムのコインは、ワザを失敗させるコインのあとに投げる。ワザが失敗したら投げない続行規約 1 件（VM1。決定用の一覧の Q6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR131@1）',
     'document': 'docs/play-convention-tr131-v0.443.md',
     'base': {'commit': 'b26f0c8', 'branch_of_base': 'main（0.442.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR131-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_VERMILION_GYM_ATTACK_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR131-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.444.0',
     'work': 'オニスズメの「オウムがえし」で、受けた回復も、同じ数だけ相手に与える続行規約 1 件（UQ-COPIED-ATTACK。決定用の一覧の Q3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR132@1）',
     'document': 'docs/play-convention-tr132-v0.444.md',
     'base': {'commit': 'de89ac8', 'branch_of_base': 'main（0.443.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR132-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNSUPPORTED_MIRROR_MOVE_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR132-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.445.0',
     'work': 'オニスズメの「オウムがえし」で、受けた「選んだワザを使えない」効果を、相手のワザを新しく 1 つ選んで与える続行規約 1 件（OM1。決定用の一覧の Q1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR133@1）',
     'document': 'docs/play-convention-tr133-v0.445.md',
     'base': {'commit': '0f81d13', 'branch_of_base': 'main（0.444.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR133-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR133-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.451.0',
     'work': 'ワザの効果を受けない相手に「げんかくおんぱ」を使うとき、コインは 2 枚とも投げ、結果は使わない続行規約 1 件（HC3。決定用の一覧の R2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR134@1）',
     'document': 'docs/play-convention-tr134-v0.451.md',
     'base': {'commit': '196e65d', 'branch_of_base': 'main（0.450.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR134-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR134-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.452.0',
     'work': 'ベイビィポケモンに「いかく」を使うとき、ベイビィポケモンは「たねポケモン」に入らない続行規約 1 件（NB1。決定用の一覧の R1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR135@1）',
     'document': 'docs/play-convention-tr135-v0.452.md',
     'base': {'commit': 'd9d7804', 'branch_of_base': 'main（0.451.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR135-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNRESOLVED_NEO_TEXT_BASIC_BABY の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR135-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.453.0',
     'work': 'ワザで HP がのっているダメージ以下になった変身のポケモンは、ワザの終わりにもとの姿にもどっても、もどる前の姿の HP で「きぜつ」させる続行規約 1 件（TK1。決定用の一覧の R4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR136@1）',
     'document': 'docs/play-convention-tr136-v0.453.md',
     'base': {'commit': '84c9233', 'branch_of_base': 'main（0.452.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR136-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR136-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.454.0',
     'work': '「ちょうのうりょく」で相手の「ちょうのうりょく」を選んだら、もう一度コインを 3 枚投げる続行規約 1 件（HC9。決定用の一覧の R3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR137@1）',
     'document': 'docs/play-convention-tr137-v0.454.md',
     'base': {'commit': 'ada5ae8', 'branch_of_base': 'main（0.453.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR137-* の 2 項目（2026-12-24。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR137-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.461.0',
     'work': '効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げ、結果は使わない続行規約 1 件（HC3。決定用の一覧の S1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR138@1）',
     'document': 'docs/play-convention-tr138-v0.461.md',
     'base': {'commit': 'e8da464', 'branch_of_base': 'main（0.460.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR138-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR138-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.462.0',
     'work': 'こんらんのコインで「にげる」が失敗しても、「ふうせんのみ」をトラッシュする続行規約 1 件（BB1。決定用の一覧の S2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR139@1）',
     'document': 'docs/play-convention-tr139-v0.462.md',
     'base': {'commit': 'a049c50', 'branch_of_base': 'main（0.461.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR139-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR139-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.466.0',
     'work': '［カブトアーマー］を、「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる続行規約 1 件（KA1・RB4・EX1・DE1。決定用の一覧の U1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR140@1）',
     'document': 'docs/play-convention-tr140-v0.466.md',
     'base': {'commit': '6f8f1ec', 'branch_of_base': 'main（0.465.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR140-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-DAMAGE-READINGS の合意・注記）',
                         'UNRESOLVED_POISON_DAMAGE_RECEIVED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR140-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.467.0',
     'work': '［とうめい］のポケモンがいるときも、1 匹に 1 枚ずつのワザのコインを、先にすべて投げる続行規約 1 件（TS1。決定用の一覧の U2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR141@1）',
     'document': 'docs/play-convention-tr141-v0.467.md',
     'base': {'commit': '0158fad', 'branch_of_base': 'main（0.466.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR141-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_BENCH_COIN_TRANSPARENCY_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR141-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.468.0',
     'work': '相手の「サイコクラッシュ」などは、［へんしん］のメタモンについているどの色のエネルギーカードも、その色として数える続行規約 1 件（TE1・SV5。決定用の一覧の U3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR142@1）',
     'document': 'docs/play-convention-tr142-v0.468.md',
     'base': {'commit': '10a042c', 'branch_of_base': 'main（0.467.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR142-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_ENERGY_COUNT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR142-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.471.0',
     'work': 'アンノーンの［DARK df］などが 2 匹以上ではたらきうるとき、1 つだけはたらく続行規約 1 件（DF1。決定用の一覧の V2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR143@1）',
     'document': 'docs/play-convention-tr143-v0.471.md',
     'base': {'commit': 'c1b0eda', 'branch_of_base': 'main（0.470.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR143-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNRESOLVED_SELF_EXCLUDING_POWER_COPIES の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR143-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.472.0',
     'work': '［ガスのからだ］の最大 HP が下がってダメージ以下になったポケモンは、カードを使い終わったすぐあとにきぜつする続行規約 1 件（MH1。決定用の一覧の V3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR144@1）',
     'document': 'docs/play-convention-tr144-v0.472.md',
     'base': {'commit': '67d30d8', 'branch_of_base': 'main（0.471.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR144-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_MAX_HP_DROP の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR144-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.473.0',
     'work': 'ワザで手札からベンチに出したポケモンにも、「ロケット団の爆発ジム」のコインを投げる続行規約 1 件（HB1。決定用の一覧の V1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR145@1）',
     'document': 'docs/play-convention-tr145-v0.473.md',
     'base': {'commit': 'ecde3e7', 'branch_of_base': 'main（0.472.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR145-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-REACTION-READINGS の合意・注記）',
                         'UNRESOLVED_ATTACK_HAND_BENCH_REACTION の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR145-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.477.0',
     'work': 'ダメージも効果も受けない相手への、「からではさむ」などのコインを、説明どおり投げる続行規約 1 件（HC3。決定用の一覧の Y2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR146@1）',
     'document': 'docs/play-convention-tr146-v0.477.md',
     'base': {'commit': '4631bb3', 'branch_of_base': 'main（0.476.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR146-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-NULLIFIED-COINS の合意・注記）',
                         'UNRESOLVED_PREVENTED_EFFECT_COIN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR146-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.478.0',
     'work': 'きあいのハチマキをつけた 2 匹以上が残りHPをなくしたとき、バトル場 → ベンチの順に 1 匹ずつコインを投げる続行規約 1 件（G40・G16。決定用の一覧の Y1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR147@1）',
     'document': 'docs/play-convention-tr147-v0.478.md',
     'base': {'commit': 'b855851', 'branch_of_base': 'main（0.477.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR147-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_KO_PREVENTION_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR147-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.479.0',
     'work': '「サイコデュープ」などで「ゆびをふる」を選んだら、自分のワザとして使い、相手のワザを 1 つ選ぶ続行規約 1 件（HC9。決定用の一覧の Y3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR148@1）',
     'document': 'docs/play-convention-tr148-v0.479.md',
     'base': {'commit': 'c8f89bd', 'branch_of_base': 'main（0.478.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR148-* の 2 項目（2026-12-25。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_COPIED_ATTACK の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR148-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.483.0',
     'work': '「まきちらせ!ベトベトガス」を使った時、バトル場で［でんせつのからだ］がはたらいているポケモンの特殊能力は止まらない続行規約 1 件（LB2。決定用の一覧の AA1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR149@1）',
     'document': 'docs/play-convention-tr149-v0.483.md',
     'base': {'commit': '0a7c9ca', 'branch_of_base': 'main（0.482.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR149-* の 2 項目（2026-12-26。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-SUPPRESSION-READINGS の合意・注記）',
                         'UNRESOLVED_LEGEND_BODY_GOOP_GAS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR149-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.516.0',
     'work': 'ワザの効果で変わる「受けるダメージ」を、特殊能力のダメージにも当てはめる続行規約 1 件（DB1・IF1・GN1・TD1。決定用の一覧の AB1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR150@1）',
     'document': 'docs/play-convention-tr150-v0.516.md',
     'base': {'commit': 'a67fde8', 'branch_of_base': 'main（0.515.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR150-* の 2 項目（2026-12-27。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-DAMAGE-READINGS の合意・注記）',
                         'UNRESOLVED_DOUBLED_DAMAGE_POWER_DAMAGE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR150-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.536.0',
     'work': 'ポケモンチェックの途中で HP に届いたポケモンを、「どく」まで終えてから 1 回だけ判定する続行規約 1 件（BY1。決定用の一覧の AC1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR151@1）',
     'document': 'docs/play-convention-tr151-v0.536.md',
     'base': {'commit': '9e83867', 'branch_of_base': 'main（0.535.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR151-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_POKEMON_CHECK_BERRY_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR151-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.542.0',
     'work': 'きのみやくろこげマーカーがあるポケモンチェックでも、両方のきぜつを、すべて終えてから同時に判定する続行規約 1 件（ポケモンチェックの両方のきぜつ。決定用の一覧の AD1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR152@1）',
     'document': 'docs/play-convention-tr152-v0.542.md',
     'base': {'commit': '56187a2', 'branch_of_base': 'main（0.541.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR152-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR152-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.543.0',
     'work': '相手がバトル場に出したポケモンで姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる続行規約 1 件（TK1。決定用の一覧の AD7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR153@1）',
     'document': 'docs/play-convention-tr153-v0.543.md',
     'base': {'commit': '5957f11', 'branch_of_base': 'main（0.542.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR153-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR153-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.544.0',
     'work': '「ねむり・マヒ」から回復して姿が変わり、HP がなくなったメタモンを、すぐあとに「きぜつ」させる続行規約 1 件（TK1。決定用の一覧の AD3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR154@1）',
     'document': 'docs/play-convention-tr154-v0.544.md',
     'base': {'commit': 'cf03e13', 'branch_of_base': 'main（0.543.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR154-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-KNOCKOUT-READINGS の合意・注記）',
                         'UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR154-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.545.0',
     'work': 'ポケモンチェックの途中で残りHPが「10」になったら、その時点で［ずらかる］をはたらかせる続行規約 1 件（SC1。決定用の一覧の AD4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR155@1）',
     'document': 'docs/play-convention-tr155-v0.545.md',
     'base': {'commit': '4841e71', 'branch_of_base': 'main（0.544.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR155-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_SCRAM_TIMING#pokemon-check の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR155-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.546.0',
     'work': '［ポイズンミスト］を使ったポケモンの力が消えたら、その効果も終わる続行規約 1 件（PO3。決定用の一覧の AD6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR156@1）',
     'document': 'docs/play-convention-tr156-v0.546.md',
     'base': {'commit': 'b0b455d', 'branch_of_base': 'main（0.545.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR156-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_POISON_MIST_SOURCE#power-lost の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR156-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.547.0',
     'work': '［へんしん］のメタモンは、やさしいカイリューの姿にもなり、写した［きせきのかぜ］も書いてあるとおりはたらく続行規約 1 件（TF1。決定用の一覧の AD8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR157@1）',
     'document': 'docs/play-convention-tr157-v0.547.md',
     'base': {'commit': '0c719aa', 'branch_of_base': 'main（0.546.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR157-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR157-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.548.0',
     'work': 'うらのカードについた悪エネルギーは、ポケモンチェックでおもてにしてから処理する続行規約 1 件（FD1。決定用の一覧の AD2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR158@1）',
     'document': 'docs/play-convention-tr158-v0.548.md',
     'base': {'commit': '43b25c1', 'branch_of_base': 'main（0.547.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR158-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR158-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.549.0',
     'work': '「ぶきみなとおぼえ」で手札から出させられたアンノーンの、場に出した時の特殊能力を、持ち主が使える続行規約 1 件（HB1。決定用の一覧の AD5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR159@1）',
     'document': 'docs/play-convention-tr159-v0.549.md',
     'base': {'commit': '099e68a', 'branch_of_base': 'main（0.548.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR159-* の 2 項目（2026-12-28。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TIMING-READINGS の合意・注記）',
                         'UNRESOLVED_ATTACK_HAND_BENCH_REACTION の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR159-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.556.0',
     'work': '［へんしん］のメタモンは、「きぜつ」したとき、写した「ふしちょう」を使える続行規約 1 件（TF1。決定用の一覧の AD9）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR160@1）',
     'document': 'docs/play-convention-tr160-v0.556.md',
     'base': {'commit': '6bfe604', 'branch_of_base': 'main（0.555.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR160-* の 2 項目（2026-12-29。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR160-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.557.0',
     'work': '［すごいへんしん］のメタモンも、「きぜつ」したとき、写した「ふしちょう」を使える続行規約 1 件（SV3。決定用の一覧の AD10）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR161@1）',
     'document': 'docs/play-convention-tr161-v0.557.md',
     'base': {'commit': 'a874803', 'branch_of_base': 'main（0.556.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR161-* の 2 項目（2026-12-29。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-COPY-SCOPE の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR161-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.564.0',
     'work': '錯乱ジムなどを通して使ったエネルギー回収・超エネルギー回収でも、0 枚を選べる続行規約 1 件（ER9・SR2。決定用の一覧の AE3）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR162@1）',
     'document': 'docs/play-convention-tr162-v0.564.md',
     'base': {'commit': 'ff37069', 'branch_of_base': 'main（0.563.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR162-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-UP-TO-ZERO の合意・注記）',
                         'UNRESOLVED_ENERGY_RETRIEVAL_ZERO_CHOICE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR162-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.565.0',
     'work': '［でんせつのからだ］のポケモンに、お上品攻撃やマチスなど、残りのトレーナーも使える続行規約 1 件（LB1。決定用の一覧の AE1）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR163@1）',
     'document': 'docs/play-convention-tr163-v0.565.md',
     'base': {'commit': '54db8cc', 'branch_of_base': 'main（0.564.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR163-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-USE-WITHOUT-EFFECT の合意・注記）',
                         'UNRESOLVED_LEGEND_BODY_TRAINER_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR163-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.566.0',
     'work': 'おもてのカードがある山札を見てもどすとき、おもて・うらを変えない続行規約 1 件（FU5。決定用の一覧の AE2）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR164@1）',
     'document': 'docs/play-convention-tr164-v0.566.md',
     'base': {'commit': 'b5cc18e', 'branch_of_base': 'main（0.565.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR164-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-FACE-UP-DECK の合意・注記）',
                         'UNRESOLVED_FACE_UP_DECK_LOOK_RETURN の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR164-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.567.0',
     'work': '「たたきつけろ!挑戦状」で、おもてになっている山札のカードも選べる続行規約 1 件（FU6。決定用の一覧の AE8）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR165@1）',
     'document': 'docs/play-convention-tr165-v0.567.md',
     'base': {'commit': '3cb2fac', 'branch_of_base': 'main（0.566.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR165-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-FACE-UP-DECK の合意・注記）',
                         'UNRESOLVED_FACE_UP_DECK_MOVE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR165-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.568.0',
     'work': '自分の場のレインボーエネルギーを、控えのカードを選ぶワザや特殊能力でも「○」エネルギーカードとして数え、選べる続行規約 1 件（RB1。決定用の一覧の AE4）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR166@1）',
     'document': 'docs/play-convention-tr166-v0.568.md',
     'base': {'commit': 'a38cb7b', 'branch_of_base': 'main（0.567.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR166-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ENERGY-READINGS の合意・注記）',
                         'UNRESOLVED_RAINBOW_ENERGY_TYPE の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR166-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.569.0',
     'work': '失敗することがあるワザ「かまいたち」でも、クチバシティジムのコインを投げられる続行規約 1 件（VM1。決定用の一覧の AE7）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR167@1）',
     'document': 'docs/play-convention-tr167-v0.569.md',
     'base': {'commit': '33d366b', 'branch_of_base': 'main（0.568.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR167-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_VERMILION_GYM_ATTACK_ORDER の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR167-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.570.0',
     'work': '1 匹のポケモンに「ダメージを受けたとき」の効果が 2 つあるときも、持ち主が順番を選ぶ続行規約 1 件（C34・C35。決定用の一覧の AE5）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR168@1）',
     'document': 'docs/play-convention-tr168-v0.570.md',
     'base': {'commit': '5d3ba2f', 'branch_of_base': 'main（0.569.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR168-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR168-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.571.0',
     'work': '1 つのワザで 2 回ダメージを受けたら、「ダメージを受けたとき」の効果は受けるたびにはたらく続行規約 1 件（C35・S7。決定用の一覧の AE6）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR169@1）',
     'document': 'docs/play-convention-tr169-v0.571.md',
     'base': {'commit': '926047c', 'branch_of_base': 'main（0.570.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR169-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-ORDER-RULE の合意・注記）',
                         'UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR169-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.572.0',
     'work': '「まきちらせ!ベトベトガス」で力が消えたら、［すごいへんしん］はメタモンにもどる続行規約 1 件（SV4。決定用の一覧の AE10）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR170@1）',
     'document': 'docs/play-convention-tr170-v0.572.md',
     'base': {'commit': '423bea9', 'branch_of_base': 'main（0.571.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR170-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-SUPPRESSION-READINGS の合意・注記）',
                         'UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR170-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.573.0',
     'work': '「オールクリア」は、ポケモンにかかっている効果だけを消す続行規約 1 件（ZC1。決定用の一覧の AE9）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR171@1）',
     'document': 'docs/play-convention-tr171-v0.573.md',
     'base': {'commit': '000b645', 'branch_of_base': 'main（0.572.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR171-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-LASTING-READINGS の合意・注記）',
                         'UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR171-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '研究の停止コードは active のまま（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.577.0',
     'work': '［エネエネ］のつける先のうらのカードがトラッシュしても、マルマインはきぜつする続行規約 1 件（v0.574 の 4 章。v0.574 の文書の 4 章の［エネエネ］）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR172@1）',
     'document': 'docs/play-convention-tr172-v0.577.md',
     'base': {'commit': '58243bb', 'branch_of_base': 'main（0.576.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR172-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-TEXT-READINGS の合意・注記）',
                         'UNSUPPORTED_SECRET_PLAN_LOST_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR172-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '停止コードは残る（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
    {'version': '0.578.0',
     'work': 'うらのカードごとトラッシュしたエネルギーでは、「超エネルギーリムーブ」の条件を満たさない続行規約 1 件（v0.574 の 4 章。v0.574 の文書の 4 章の「超エネルギーリムーブ」）の採用・実装（開発用の部分的な集合 CS-KYUURA-PLAY-TR173@1）',
     'document': 'docs/play-convention-tr173-v0.578.md',
     'base': {'commit': '59e69e7', 'branch_of_base': 'main（0.577.0）'},
     'approval': '利用者の採用は continuation_agreements の AGR-PLAY-TR173-* の 2 項目（2026-12-30。続行側の集合の規約の採用で、公式の裁定・kyuura '
                 'の研究上の解決ではない）。厳密側・既存の集合は変えていない。採用の記録は実装と同じ単位で入力へ入れた',
     'changed_entries': ['decision_status（DEC-USE-WITHOUT-EFFECT の合意・注記）',
                         'UNSUPPORTED_SECRET_PLAN_LOST_TARGET の implementation_sites・current_stop（規約の場面の宣言 conventions.py の箇所が加わった）',
                         '停止箇所の行番号・テストの参照（エンジンの編集・新しいテストで動いただけ）'],
     'new_entries': ['continuation_agreements（AGR-PLAY-TR173-* の 2 項目。項目ごとの出典 source）'],
     'unchanged': '停止コードは残る（厳密側・これまでの集合では今のまま止まる）。族・安全境界・方針の案は変えていない'},
]
# 分類の時点（基点 3e25ac5）の集計（counts）の写し。今の counts は現行コードから作り直した値
COUNTS_AT_CLASSIFICATION = {"research_stop_codes": 316, "runtime_codes_outside_table": 40, "runtime_codes_outside_table_active": 39, "test_tool_only_codes": 8, "cases": 15, "codes_with_cases": 7, "problems_new": 4, "problems_from_inventory": 28, "conventions": 18, "internal_guard_sites_current": 602, "internal_guard_sites_matched_to_inventory": 600, "internal_guard_sites_new_since_inventory": ["kyuura_engine/engine.py:445", "kyuura_engine/resolution/programs.py:10739"], "safety_boundaries": 8, "families": 23, "decisions": 29, "by_reachability": {"constructed_board": 145, "legal_sequence": 25, "static_only": 185}, "by_family": {"PF-COPY-TRANSFORM": 34, "PF-DAMAGE-SCOPE": 22, "PF-EFFECT-TIMING": 13, "PF-ENERGY-TYPE": 21, "PF-ESP-REDO": 4, "PF-HIDDEN-INFORMATION": 8, "PF-HISTORY-LASTING": 20, "PF-KNOCKOUT-TIMING": 15, "PF-POWER-SUPPRESSION": 11, "PF-PROTECTED-TARGET-EFFECT": 12, "PF-REACTION-DURING-PROCESS": 10, "PF-RUNTIME-CONTINUATION": 15, "PF-RUNTIME-COPY-GAPS": 5, "PF-RUNTIME-DATA": 5, "PF-RUNTIME-GENERIC": 1, "PF-RUNTIME-REGISTRY": 7, "PF-RUNTIME-SEARCH-LIMIT": 6, "PF-SETUP-PLAY-AS-POKEMON": 5, "PF-SIMULTANEOUS-ORDER": 26, "PF-STATED-COUNT-SHORT": 11, "PF-TEXT-READING": 34, "PF-UP-TO-ZERO": 13, "PF-USE-WITHOUT-EFFECT": 57}, "by_play_group": {"1": 316, "2": 39, "3": 89, "4": 6, "5": 20, "6": 1}, "by_mechanism": {"answer_rejection": 13, "command_rejection": 339, "deck_validation": 1, "deferred_interruption": 2, "pokemon_check_halt": 10, "setup_halt": 2}, "by_status": {"active": 402, "fixed": 5, "historical": 2, "unverified": 1}, "note": "停止コード・事例・規約・内部ガードは別の数。事例はコードの下位で、コードの数に足さない。棚卸しと同じ項目は独立した不足として数えない"}

# 新しく見つけた項目・後の版で変わった項目（v0.133 の棚卸しにない、またはその後に状態が変わったもの）
PROBLEMS = [
    {"id": "PSP-ST1-DECK-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A", "found_in": "この分類の作業（基点 3e25ac5）",
     "fixed_in": "v0.137（docs/deck-search-oracle-v0.137.md。基点 897103e）", **V137_FIX_ST1,
     "summary": "山札から決まったカードを選ぶトレーナー（エネルギー転送など。選ばなくてよいと書かれていないもの）の使う前の ST1 の拒否が、そのカードが山札とサイドのどちらにあるかで変わる",
     "trigger": "SearchDeckTrainer.check_playable（kyuura_engine/effects.py:17289）・BenchNameGroupFromDeckTrainer.check_playable（:39921）。使う人の山札に選べるカードがないと、使う前に UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET",
     "related_cards": ["PMCG3-044", "PMCG4-060", "PMCG5-077", "neo2-054", "neo2-057"], "related_codes": ["UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET"],
     "reachability": {"status": "constructed_board", "evidence": ["C:/dev/kyuura-engine-verification/stop-policy/probe_st1.py（エネルギー転送。炎エネルギーが山札の盤面は受理、サイドの盤面は ST1。twin_command_problems が段 0 で検出）"],
                      "note": "条件（必要なカードがサイドに入る）は通常の準備で起こりうるが、合法な操作の列での再現はしていない"},
     "impact": "カードを使わずに（費用・カードを消費せずに）、山札に目的のカードがあるか＝サイドにあるかを知れる。拒否は状態を変えないので、毎番くりかえせる",
     "play_groups": ["5", "1"], "mode_policy": "両モードで漏れを塞ぐ（PF-USE-WITHOUT-EFFECT の P-UWE-1 だけでは塞がらない）。塞ぎ方は v0.135・v0.136 と同じ型（公開の情報だけで決める・止める）か、P-UWE-2（使えて、探して見つからない）",
     "decision_refs": ["DEC-INFO-LEAK-FIXES", "DEC-USE-WITHOUT-EFFECT"], "inventory_root_cause": "QUIZ-CONDITIONAL-DRAW-REJECTION-ORACLE と同じ型（拒否の受理可否による漏れ）"},
    {"id": "PSP-FC1-ENERGY-ARK-ORACLE", "entry_kind": "silent_information_leak", "status": "fixed", "classification": "A", "found_in": "この分類の作業（基点 3e25ac5）",
     "fixed_in": "v0.137（docs/deck-search-oracle-v0.137.md。基点 897103e）", **V137_FIX_FC1,
     "summary": "エネルギーアーク（neo2-053）の使う前の FC1 の拒否が、基本エネルギーカードが山札とサイドのどちらにあるかで変わる",
     "trigger": "CoinsSearchBasicEnergyPerHeads.check_playable（kyuura_engine/effects.py:31101）。山札の基本エネルギーカードがコインの枚数（2）より少ないと UNRESOLVED_STATED_CARDS_SHORT",
     "related_cards": ["neo2-053"], "related_codes": ["UNRESOLVED_STATED_CARDS_SHORT"],
     "reachability": {"status": "constructed_board", "evidence": ["C:/dev/kyuura-engine-verification/stop-policy/probe_fc1.py（山札に 2 枚の盤面は受理、1 枚が山札・1 枚がサイドの盤面は FC1。twin_command_problems が段 0 で検出）"],
                      "note": "合法な操作の列での再現はしていない"},
     "impact": "カードを使わずに、山札の基本エネルギーカードが 2 枚以上あるかを知れる", "play_groups": ["5", "1"],
     "mode_policy": "両モードで漏れを塞ぐ。数の不足の規約（PF-STATED-COUNT-SHORT）の P-SCS-2 は、この事例では採らない",
     "decision_refs": ["DEC-INFO-LEAK-FIXES", "DEC-STATED-COUNT-SHORT"], "inventory_root_cause": "同上"},
    {"id": "PSP-DECK-CONTENT-PRECHECKS", "entry_kind": "information_leak_candidate", "status": "fixed", "classification": "A", "found_in": "この分類の作業（静的な横断）",
     "fixed_in": "v0.147（docs/deck-content-prechecks-v0.147.md。基点 b155a7d）",
     "status_basis": ("v0.147 で、横断を accept_problem・check_activation・usage_problem と呼ぶメソッドに広げ、山札だけを読む 8 クラスを比較プローブで確かめて直した"
                      "（PSP-INCREASE-ENTRY-PW3-ORACLE・PSP-COCOON-DV2-ORACLE・PSP-POWER-PRECHECK-DECK-ORACLE）。［うか］の GV1・H1 の経路は比較プローブで確かめていない"
                      "（漏れとも安全とも数えない。同じ変更で山札を読まない確かめにした）。ワザの宣言の前の先読みの経路は別の項目 PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE（active）"),
     "v0147_followup": ("docs/deck-content-prechecks-v0.147.md 1 章: 使う前の確かめ 23 のメソッドのうち、山札の枚数・空か・山札とサイドを合わせた集合・公開のおもてのカードだけを読む 15 は配分によらない。"
                        "山札だけを読む 8 クラス（10 の場面）は、修正の前の木で双子の受理・拒否・コードが違った。v0.146 の忍者ジムは直したもの"),
     "summary": "使う前の確かめ（check_playable・check_usable）が山札の中身を読んで UnsupportedError で止める、ほかの経路（比較プローブはしていない）",
     "trigger": "CoinEvolveSelfFromDeck.check_usable（effects.py:12375。山札の同じ名前のカードで GV1・DV2・UNRESOLVED_EVOLUTION_HP）、BenchNameGroupFromDeckTrainer の bench_entry_unresolved（effects.py:39924。山札の候補のどれもベンチに出すと止めるなら止める）",
     "v0137_followup": ("v0.137 で比較プローブをした: bench_entry_unresolved（遺跡の石版）は受理・コードは配分によらないが、理由の文が山札のカードの名前・uid を書く漏れを確認し、"
                        "PSP-RUIN-WALL-BLOCKED-REASON-ORACLE に分けた（修正していない）。CoinEvolveSelfFromDeck はプローブしていない（キョウのコクーン HP 60・キョウのスピアー HP 80 で、"
                        "UNRESOLVED_EVOLUTION_HP の盤面は通常のダメージでは作れない。GV1・DV2 の盤面も作っていない）。v0.137 の共通処理（deck_target_lower_bound）はこの 2 つの経路を変えていない"),
     "v0138_followup": ("v0.138 で PSP-RUIN-WALL-BLOCKED-REASON-ORACLE を修正した。CoinEvolveSelfFromDeck（キョウのコクーンの［うか］）の DV2 を比較プローブで確かめ、配分で受理・拒否が変わる漏れを"
                        "確認して PSP-COCOON-DV2-ORACLE に分けた（修正していない）。同じクラスの GV1（PERMISSION_FROM_DECK）・UNRESOLVED_EVOLUTION_HP の経路はプローブしていない（未確認の候補のまま）。"
                        "bench_entry_unresolved を使うほかの経路のうち、［INCREASE］の使う機会は PSP-INCREASE-ENTRY-PW3-ORACLE に分けた。［ぶんれつ］・［マグネット］は使う前に山札を読まない"
                        "（選んだあとの決定だけ。本人が山札を見る）"),
     "v0148_followup": ("v0.148（docs/attack-deck-evolution-preflight-v0.148.md 5 章）の記録の整理: v0.147 の fixed は、比較プローブで確かめて直した 8 クラス 10 の場面（PSP-INCREASE-ENTRY-PW3-ORACLE・"
                        "PSP-COCOON-DV2-ORACLE・PSP-POWER-PRECHECK-DECK-ORACLE）の意味で、［うか］の GV1・H1 の経路は v0.147 の時点では未確認だった（status_basis のとおり。漏れとも安全とも"
                        "数えていなかった）。v0.148 で、この 2 つを構築盤面の双子で確かめた: GV1 は許可を手で与えた構築盤面、H1 は判定（evolution_hp）を差しかえた構築盤面で、双子の受理・拒否・"
                        "コード・理由の文が同じ（v0.147 の確かめ（possible_deck_cards と下限）で、配分によらない。修正の前の木（v0.147 の最後）でも同じ）。どちらも今の写しの通常の対戦では"
                        "起こらない（キョウのコクーンは許可を受けない・HP の組で H1 の盤面を作れない）ので、確かめたのは構築盤面だけ。ワザの宣言の前の先読みの経路"
                        "（PSP-ATTACK-DECK-EVOLUTION-PREFLIGHT-ORACLE）は v0.148 で直した"),
     "v0149_followup": ("v0.149（docs/optional-deck-evolution-presence-v0.149.md 3 章）: v0.147 の 1 章で配分によらないとした「山札とサイドを合わせた集合」を読む確かめ（熱血!・マスターボール neo・"
                        "［おたけび］。impact の「熱血!は山札とサイドを合わせて読むので、分け方に依存しない」）は、山札とサイドの双子では配分によらないが、山札と持ち主に見えない置いておくカード"
                        "（くすぐりマシーン）の双子では受理・拒否が変わった（v0.147 の比較は山札とサイドの双子だけで、置いておくカードを試していなかった）。PSP-HIDDEN-SET-ASIDE-DECK-POOL に分けて"
                        "直した。前の記録は消していない"),
     "related_cards": ["neo2-054", "neo2-057"], "related_codes": ["UNRESOLVED_EVOLUTION_PERMISSION_FROM_DECK", "UNRESOLVED_EVOLVE_AFTER_DEVOLUTION", "UNRESOLVED_EVOLUTION_HP"],
     "reachability": {"status": "static_only", "evidence": ["scripts/stop_policy_scan.py の外で行った AST の横断（check_playable・check_usable で .deck・deck_cards_matching を読み UnsupportedError を投げる 19 クラスのうち、中身を読むもの）"]},
     "impact": "確かめれば PSP-ST1 と同じ型の漏れの可能性。熱血!（FV1。effects.py:29159）は山札とサイドを合わせて読むので、分け方に依存しない（候補から外した）",
     "play_groups": ["5"], "mode_policy": "比較プローブで確かめるまで、漏れとも安全とも数えない", "decision_refs": ["DEC-INFO-LEAK-FIXES"]},
    *V137_NEW_FINDINGS,
    *V138_NEW_FINDINGS,
    *V144_FIXED_DEFECTS,
    *V146_FIXED_LEAKS,
    *V147_NEW_FINDINGS,
    *V148_NEW_FINDINGS,
    *V149_NEW_FINDINGS,
    *V150_NEW_FINDINGS,
    {"id": "SUDDEN_DEATH_NOT_IMPLEMENTED", "entry_kind": "nonprefix_stop", "status": "fixed", "classification": "A", "found_in": "v0.133 の棚卸し（P0）",
     "summary": "v0.134 で StartSuddenDeath を加えた。サドン・デスの状態にほかのコマンドを送ると IllegalActionError SUDDEN_DEATH_NOT_STARTED（UnsupportedError ではない）",
     "trigger": "Phase.SUDDEN_DEATH", "related_cards": [], "related_codes": ["SUDDEN_DEATH_NOT_STARTED", "NOT_SUDDEN_DEATH", "UNSUPPORTED_SUDDEN_DEATH_INITIAL_DECK"],
     "reachability": {"status": "constructed_board", "evidence": ["tests/test_sudden_death_v0_134.py", "tools/sudden_death_games.py（v0.134 の正式な対戦）"]},
     "impact": "延長戦を始めない既存の経路は変えていない。延長戦は自動では始めない（外から StartSuddenDeath を送る契約）", "play_groups": ["6"],
     "mode_policy": "モードによらない（停止ではなく、外から開始の操作を送る契約）。USER-SUDDEN-DEATH-OWNERSHIP-RESET は CONV に記録", "decision_refs": ["DEC-STRICT-DEFINITION"],
     "inventory_ref": "SUDDEN_DEATH_NOT_IMPLEMENTED"},
]

# 採用済みの利用者指定・独自規約（既存の挙動。今回は無効化も公式扱いもしない）
CONVENTIONS_EXTRA = [
    {"id": "CONV:USER-SUDDEN-DEATH-OWNERSHIP-RESET", "kind": "user_specified_rule", "user_ids": ["USER-SUDDEN-DEATH-OWNERSHIP-RESET"], "related_cards": ["PR1-027"], "scope": "延長戦を始めるときの、とりかえっこプリーズで所有者が変わったカード",
     "source": "docs/sudden-death-v0.134.md 2.2 節（利用者の指定 2026-11-02）・kyuura_engine/sudden_death.py USER_SUDDEN_DEATH_OWNERSHIP_RESET",
     "inventory_ref": None, "note": "v0.133 の棚卸しの後に加わった。UQ-SWAP-PLEASE-OWNERSHIP は未解決のまま"},
    # v0.140（docs/prize-order-user-rule-v0.140.md 2 章）: カードによらないサイドを取る順番の利用者の指定 2 件（decisions.USER_PRIZE_ORDER_RULES）
    {"id": "CONV:USER-PRIZE-ORDER-ALWAYS-CHOSEN", "kind": "user_specified_procedure", "user_ids": ["USER-PRIZE-ORDER-ALWAYS-CHOSEN"], "related_cards": [],
     "scope": "同じきぜつの処理で両方のプレイヤーがサイドを取るとき（先に取るプレイヤーの決定 prize_first）",
     "source": "docs/prize-order-user-rule-v0.140.md 2 章（利用者の指定 2026-11-03）・kyuura_engine/decisions.py USER_PRIZE_ORDER_ALWAYS_CHOSEN", "inventory_ref": None,
     "note": "v0.139 の「おもてのサイドがあるときだけ」の条件と、v0.2f の正規化を置きかえた。p.325 の一般規定・その当てはめの導出とは別の記録"},
    {"id": "CONV:USER-PRIZE-ORDER-PER-PLAYER", "kind": "user_specified_procedure", "user_ids": ["USER-PRIZE-ORDER-PER-PLAYER"], "related_cards": [],
     "scope": "先に取るプレイヤーが選ばれたあとの、両方のサイドを取る並び",
     "source": "docs/prize-order-user-rule-v0.140.md 2 章（利用者の指定 2026-11-03）・kyuura_engine/decisions.py USER_PRIZE_ORDER_PER_PLAYER", "inventory_ref": None,
     "note": "v0.139 の「1 枚ごとに次の人を選ぶ」実装上の仮定（ADD-PRIZE-ORDER-UNIT-ASSUMPTION）を置きかえた"},
    {"id": "CONV:ENGINE-USER-CORRECTION:PR1-069/name.ja", "kind": "user_provided_data_correction", "user_ids": [], "related_cards": ["PR1-069"], "scope": "PR1-069 の名前（kyuura の値「？？？」をミュウにした）",
     "source": "research_links.json engine_user_corrections・scripts/extract_kyuura_cards.py ENGINE_USER_CORRECTIONS（v0.70）", "inventory_ref": None,
     "note": "データの修正で、裁定ではない。v0.133 の棚卸しの採用済み 16 件には入っていない"},
]
# 対象ごとの USER-ID（登録の記録 effects.USER_SIMPLIFICATIONS などの rule と同じ。--check が登録と照らす）。分類の時点（3e25ac5〜v0.138）は簡略ルールの 4 対象に 2 つの ID を
# 両方書いていたが、登録では誕生日（PR1-044・PR1-090）と発話（PR1-072）は別の対象。この作業で登録に合わせて直した（docs/ruleset-mode-design.md 4.3 節）
CONVENTION_USER_IDS = {
    "POLICY:user_simplified_text:PR1-044/attack/0": ["USER-BIRTHDAY-COIN-ONLY"],
    "POLICY:user_simplified_text:PR1-072/attack/0": ["USER-SPOKEN-CONDITION-IGNORED"],
    "POLICY:user_simplified_text:PR1-072/attack/1": ["USER-SPOKEN-CONDITION-IGNORED"],
    "POLICY:user_simplified_text:PR1-090/attack/0": ["USER-BIRTHDAY-COIN-ONLY"],
    "POLICY:user_specified_references:GD5-016/trainer": ["USER-QUIZ-HEIGHT-OFFICIAL-ZUKAN"],
    "POLICY:user_specified_rules:PR1-027/trainer": ["USER-SWAP-OWNERSHIP-RECEIVER"],
    "POLICY:user_specified_rules:neo1-049/power/0": ["USER-MIND-GAMES-OPTIONAL-BEFORE-COST"],
    "POLICY:user_specified_rules:neo4-082/attack/0": ["USER-MOUNTAIN-CRUSH-MILL-UP-TO-DECK"],
    "POLICY:user_specified_rules:neo4-082/attack/1": ["USER-DESTRUCTIVE-FIRE-DECLARE-ORDER-UP-TO"],
    "POLICY:user_specified_names:PR1-075/name": ["USER-BILINGUAL-NAME-JAPANESE"],
    "POLICY:user_specified_names:PR1-077/name": ["USER-BILINGUAL-NAME-JAPANESE"],
}

# 基礎集合の区分（docs/ruleset-mode-design.md 4 章）。conventions の各項目は、このどれか 1 つ
BASELINE_CATEGORIES = {
    "user_specified": "利用者が明示的に指定した記録（指定の文・日・根拠の文書がある）。AGR-MODE-BASELINE-USER で両モードの基礎集合に入れる",
    "engine_simplification": "エンジンが記録している簡略化（利用者の指定の記録はない）。基礎集合に入れるかは未決（DEC-BASELINE-NONUSER）",
    "implementation_assumption": "実装上の仮定・エンジンの採用の仕様（公式に決まったことにしない）。基礎集合に入れるかは未決（DEC-BASELINE-NONUSER）",
    "card_data_correction": "カードのデータの訂正（写しの作り直しで当てはめる）。規約集合ではなくカードデータの層で識別する案（DEC-CARD-DATA-CORRECTIONS）",
}
# 登録の記録（対象・効果を名前だけでなく確かめる。--check が、登録の対象の鍵と USER-ID が同じことを照らす）
REGISTRY_OF_KIND = {
    "user_simplified_text": "effects.USER_SIMPLIFICATIONS", "user_specified_references": "effects.USER_SPECIFIED_REFERENCES",
    "user_specified_rules": "effects.USER_SPECIFIED_RULES", "user_specified_names": "effects.USER_SPECIFIED_NAMES",
}
_BIRTHDAY = {"category": "user_specified",
             "approval": {"document": "docs/deferred-shortage-user-promos-v0.127.md 4.1 節", "on": "2026-11-01", "instruction": "のピカチュウについては誕生日の確認をせずに通常のコイントスのみ"},
             "effect": "おたんじょうびの「今日がこのカードの持ち主の誕生日なら」を処理にふくめない。どの日もコイン 1 枚、「おもて」なら 50 追加（30+50）",
             "affects": ["ワザのダメージ（コイン 1 枚）", "乱数（どの日もコインを投げる）"],
             "not_covered": ["誕生日・日付・実名の入力（作らない。「いつも誕生日」とは記録しない）", "コスト・こんらんのコイン・弱点・抵抗力・ESP のやり直し（通常どおり）", "ほかのカードの日付・現実の条件"]}
_SPOKEN = {"category": "user_specified",
           "approval": {"document": "docs/deferred-shortage-user-promos-v0.127.md 4.1 節", "on": "2026-11-01", "instruction": "ハマちゃんのヤドキングに関しては発話要件を無視して実装"},
           "affects": ["ワザを使えるか（発話の条件で拒否しない）"],
           "not_covered": ["発話の申告・回数・音声（作らない）", "ほかのカードの発話・動作の条件（PMCG6-074 は別の記録の engine_simplification）"]}
CONVENTION_DETAILS = {
    "POLICY:user_simplified_text:PR1-044/attack/0": {**_BIRTHDAY, "target": "_のピカチュウ PR1-044 のワザ 0（おたんじょうび）"},
    "POLICY:user_simplified_text:PR1-090/attack/0": {**_BIRTHDAY, "target": "_のピカチュウ PR1-090 のワザ 0（おたんじょうび）"},
    "POLICY:user_simplified_text:PR1-072/attack/0": {**_SPOKEN, "target": "ハマちゃんのヤドキング PR1-072 のワザ 0（こまったなあ）",
                                                     "effect": "「「こまったなぁ」と3回つぶやかないとこのワザは使えない」を処理にふくめない。自分と相手の対戦ポケモンをこんらんにする"},
    "POLICY:user_simplified_text:PR1-072/attack/1": {**_SPOKEN, "target": "ハマちゃんのヤドキング PR1-072 のワザ 1（どつく）",
                                                     "effect": "「「ええのかなあ」と3回つぶやかないとこのワザは使えない」を処理にふくめない。相手の対戦ポケモンに 20（通常の計算）"},
    "POLICY:user_specified_references:GD5-016/trainer": {
        "category": "user_specified", "target": "カツラのクイズ その1 GD5-016 の正解",
        "approval": {"document": "docs/blaines-quiz-heights-v0.129.md 3 章", "on": "2026-11-01", "instruction": "クイズの正解には、今回収集した全国図鑑No.001〜251の通常の姿の公式図鑑値を採用します。"},
        "effect": "置いたカードの全国図鑑番号の種族の身長（公式図鑑の整数 cm。kyuura 9242b9b の値）を正解にし、答えが完全に同じなら正解",
        "affects": ["クイズの正誤（どちらが 2 枚引くか）", "図鑑番号のないカードの扱い（GAP-QUIZ-REFERENCE-DATA）"],
        "not_covered": ["処理に使う文面（印刷のまま）", "印刷の身長・カードの時期の図鑑の値と同じとは確かめていない", "その2・その3（GD5 以外のクイズ）の正解"]},
    "POLICY:user_specified_rules:PR1-027/trainer": {
        "category": "user_specified", "target": "とりかえっこプリーズ PR1-027 で交換が成立した 2 枚",
        "approval": {"document": "docs/trade-please-ownership-v0.130.md 3 章", "on": "2026-11-01", "instruction": "交換が成立した2枚は、対戦終了まで、それぞれの受取側が所有者になります。"},
        "effect": "2 枚それぞれの対戦の中の所有者を、受け取ったプレイヤーにする（片方だけを変えない）。再交換も同じ規則。トラッシュ・山札・サイド・場に置く処理は新しい所有者を基準にする",
        "affects": ["カードの行き先（所有者のゾーン）", "保存形式 33 の ownership_changes・origin", "延長戦の開始（USER-SUDDEN-DEATH-OWNERSHIP-RESET が出所にもどす）"],
        "not_covered": ["実物の所有権・次の対戦（CR-SWAP-PLEASE-REAL-TRADE-SEPARATE）", "錯乱ジムでかわりに使うときの「あなた」「相手」（UQ-CHAOS-GYM-BORROWED-TURN。止める）",
                        "あとから重ねた進化カード・つけたエネルギー・どうぐの所有者（変えない）", "デッキの構築の制限の当てはめ直し（しない）"]},
    "POLICY:user_specified_rules:neo1-049/power/0": {
        "category": "user_specified", "target": "ヤドキング neo1-049 の［ちえくらべ］",
        "approval": {"document": "docs/slowking-mind-games-v0.132.md 3 章", "on": "2026-11-01", "instruction": "発動は任意とし、順序を次のようにします。"},
        "effect": "相手がトレーナーを手札から出して使うとき: 状態を変えずに使えるか確かめる → ヤドキング側が使うか選ぶ（任意）→ 使うならコイン 1 回 →「おもて」なら使えず相手の山札の上（コスト・効果なし）→「うら」・使わないなら通常どおり",
        "affects": ["トレーナーの使用の可否", "乱数（使うと選んだときだけコイン）", "決定（使うかの選択）"],
        "not_covered": ["錯乱ジムのコインとの前後（MG1 で止める。DEC-CHAOS-GYM-MIND-GAMES。この指定の延長として扱えるかは未決）", "ポケモンとして出すトレーナー（MG2）",
                        "使ったら番が終わるトレーナーが使えなかったときの番（MG3）", "おもてのカードのある山札の上の向き（FU4）", "使えないトレーナーの宣言では選択もコインも出さない"]},
    "POLICY:user_specified_rules:neo4-082/attack/0": {
        "category": "user_specified", "target": "ひかるバンギラス neo4-082 のワザ 0（マウンテンクラッシュ）",
        "approval": {"document": "docs/shining-tyranitar-v0.133.md 3.1 節", "on": "2026-11-01", "instruction": "おもての数と相手の残り山札枚数の少ない方だけ、山札の上からトラッシュする。"},
        "effect": "「うら」が出るまでコインを投げ（山札 0 枚でも省かない）、「おもて」の数と相手の山札の枚数の少ない方だけトラッシュ。山札が空になっただけでは負けにしない",
        "affects": ["相手の山札の枚数", "乱数（コインを省かない）"],
        "not_covered": ["ほかのカードの「足りなければあるだけ」（たつまき FC1・ドライアップ DU1・怪電波マシーン TW1/TW2・HC6・MW1・FU1 などの止め方は変えない）", "相手のポケモンへの防護を山札へ当てはめるか（当てはめない既存の扱い）"]},
    "POLICY:user_specified_rules:neo4-082/attack/1": {
        "category": "user_specified", "target": "ひかるバンギラス neo4-082 のワザ 1（はかいのほのお）",
        "approval": {"document": "docs/shining-tyranitar-v0.133.md 3.2 節", "on": "2026-11-01", "instruction": "以下の順序を採用します。"},
        "effect": "炎エネルギーカード 0 枚なら宣言を拒否（状態を変えない）。1 枚以上ならその枚数のコイン →「おもて」の数の自分の炎をトラッシュ → 50 → 「おもて」の数の相手のエネルギー（足りなければすべて）",
        "affects": ["ワザを使えるか", "要素の順番（p.309 の「まずダメージ」と違う並び）", "相手のエネルギーの枚数"],
        "not_covered": ["特殊エネルギーを「炎」エネルギーカードに数えるか（UQ-SPECIAL-ENERGY-AS-TYPED-ENERGY。既存の止め方）", "ほかのカードの順番・数の不足の扱い"]},
    "POLICY:user_specified_names:PR1-075/name": {
        "category": "user_specified", "target": "ナッシー［Exeggutor］PR1-075 の名前・進化元・ワザ名",
        "approval": {"document": "docs/exeggutor-bilingual-names-v0.131.md 3 章", "on": "2026-11-01", "instruction": "対象2枚の英語併記は翻訳表示として扱い、判定に使いません。"},
        "effect": "判定には日本語の部分（ナッシー・タマタマ・ふみつけ）を使い、英語の併記は翻訳の表示として判定に使わない",
        "affects": ["デッキの同じ名前 4 枚の数え方（通常のナッシーと合わせる）", "進化元（タマタマから進化）", "名前を指定する効果・同じ名前を比べる効果", "カツラのクイズ その1・その3 の答えと伝える名前",
                    "変身したあとの名前", "ワザ名で比べる効果・ログ・観測"],
        "not_covered": ["名前以外の性能（このカードの写しの値のまま。通常のナッシーに置きかえない）", "ほかのカードの括弧書き・英語の名前", "英語だけの「Exeggutor」を別名として受け付けること"],
        "display_only": False},
    "POLICY:user_specified_names:PR1-077/name": {
        "category": "user_specified", "target": "ナッシー［Exeggutor］PR1-077 の名前・進化元・ワザ名",
        "approval": {"document": "docs/exeggutor-bilingual-names-v0.131.md 3 章", "on": "2026-11-01", "instruction": "対象2枚の英語併記は翻訳表示として扱い、判定に使いません。"},
        "effect": "PR1-075 と同じ（判定には日本語の部分を使う）", "affects": ["PR1-075 と同じ（同名制限・進化・名前を指定する効果・クイズ・変身・ワザ名）"],
        "not_covered": ["PR1-075 と同じ"], "display_only": False},
    "POLICY:engine_simplified_text:PMCG6-074/attack/0": {
        "category": "engine_simplification", "target": "イマクニ？のドードー PMCG6-074 のワザ 0（ハモる）",
        "basis": "docs/final-pmcg-cards-v0.68.md 4 章（エンジンの簡略化した仕様。利用者の指定の記録はない）",
        "effect": "歌を歌う状態・歌い終わりの通知を作らず、ふつうのワザとして相手の対戦ポケモンに 30", "affects": ["ワザのダメージ"], "not_covered": ["ほかのカードの動作の条件"]},
    "POLICY:engine_simplified_text:PMCG6-074/power/0": {
        "category": "engine_simplification", "target": "イマクニ？のドードー PMCG6-074 の特殊能力（にげまくり）",
        "basis": "docs/final-pmcg-cards-v0.68.md 4 章（エンジンの簡略化した仕様。利用者の指定の記録はない）",
        "effect": "カードを投げる動作を処理にふくめない。特殊能力は状態・ログ・乱数を変えず宣言できない。にげるは通常の規定", "affects": ["特殊能力の宣言の可否"], "not_covered": ["ほかのカードの動作の条件"]},
    "POLICY:implementation_assumption:1": {
        "category": "implementation_assumption", "target": "「ふしちょう」とサイド・勝ち負け・バトル場に出すの順番（P27・P28・P30。UQ-PHOENIX-KO-PROCESS-ORDER）",
        "basis": "docs/post-knockout-powers-v0.12.md 3 章（どの順番でも行き先・サイド・出せるポケモン・勝ち負け・乱数が変わらないことを確かめた正規化）",
        "effect": "選ばせずに「サイド → 勝ち負けの判定 →（続くなら）ふしちょう → バトル場に出す」に正規化", "affects": ["決定の順番（結果は同じと確かめた範囲）"],
        "not_covered": ["同時のきぜつで、番のプレイヤーがバトル場に出すポケモンを選ぶときに、相手の「ふしちょう」の使用を知っているか（正規化した順番の 1 つ）"]},
    "POLICY:implementation_assumption:2": {
        "category": "implementation_assumption", "target": "キョウのベトベトン PMCG6-023 の［だつりょくえき］の宣言（DR1・DR12。UQ-ENERGY-DRAIN-DECLARATION）",
        "basis": ("docs/final-pmcg-cards-v0.68.md 3 章（エンジンの採用の仕様。根拠は 2002-05-24 の Q&A・『トレーナーズ』Vol.13 で、2000.02.14 版の裁定ではない。"
                  "後年の資料を根拠にした採用で、CLAUDE.md の「後年の裁定で補わない」との関係は未判断。利用者の指定の記録はない）"),
        "effect": "自動的にはたらく（使わない選択・「おもて」のあとトラッシュしない選択はない）", "affects": ["決定の有無", "乱数（条件を満たせば必ずコイン）"],
        "not_covered": ["2002 年のほかの変更（持ち込まない）", "ほかの特殊能力の宣言"]},
    "POLICY:implementation_assumption:3": {
        "category": "implementation_assumption", "target": "キョウのベトベトン PMCG6-023 の［だつりょくえき］を処理する時点（DR6。UQ-ENERGY-DRAIN-TIMING）",
        "basis": "docs/final-pmcg-cards-v0.68.md 3 章（p.89 のこうらがえしの解説の時点を当てはめた類推。エンジンの採用の仕様。利用者の指定の記録はない）",
        "effect": "そのワザのすべての対象へのダメージのあと、ダメージ以外の効果の前", "affects": ["効果の順番（ほかの効果の前提）"], "not_covered": ["ダメージとほかの効果を交互に与える並び（GK1 のまま）"]},
    "CONV:USER-SUDDEN-DEATH-OWNERSHIP-RESET": {
        "category": "user_specified", "target": "延長戦を始めるとき（StartSuddenDeath）の、とりかえっこプリーズで所有者が変わったカード",
        "approval": {"document": "docs/sudden-death-v0.134.md 2.2 節", "on": "2026-11-02", "instruction": "とりかえっこプリーズで交換したカードは、元の所有者へ戻す。"},
        "effect": "そのカードを最初のデッキに入れたプレイヤー（出所 origin）のデッキにもどす（交換の直前の所有者ではない。再交換があっても最初の出所）。新しい区間の所有者の変更の記録は空から",
        "affects": ["延長戦の区間のデッキの中身", "保存形式 34 の segments"], "not_covered": ["同じ区間の中の交換（USER-SWAP-OWNERSHIP-RECEIVER のまま）", "実物の所有権・対戦の外の返し方"],
        "registry": "sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET"},
    "CONV:USER-PRIZE-ORDER-ALWAYS-CHOSEN": {
        "category": "user_specified", "target": "同じきぜつの処理で両方のプレイヤーがサイドを取るとき",
        "approval": {"document": "docs/prize-order-user-rule-v0.140.md 2.1 節", "on": "2026-11-03", "instruction": "両方のプレイヤーがサイドを取る場合は、表向き・うら向きや特殊能力の有無によらず、番のプレイヤーが先に取る人を選ぶ。"},
        "effect": "いつも番のプレイヤーに先に取るプレイヤーの決定（prize_first）を出す。おもてのサイド・［おみとおし］・本人だけが知るサイドで出すかどうかを変えない",
        "affects": ["決定の有無", "サイドを取る順番", "決定の時点の観測"], "not_covered": ["一方だけが取るとき（決定を出さない）", "トレーナー・特殊能力でサイドを取る処理（マチスの交渉）", "取ったサイドの位置の観測（今のまま。承認ではない）"],
        "registry": "decisions.USER_PRIZE_ORDER_RULES['USER-PRIZE-ORDER-ALWAYS-CHOSEN']"},
    "CONV:USER-PRIZE-ORDER-PER-PLAYER": {
        "category": "user_specified", "target": "先に取るプレイヤーを選んだあとの、両方のサイドを取る並び",
        "approval": {"document": "docs/prize-order-user-rule-v0.140.md 2.1 節", "on": "2026-11-03", "instruction": "先に選ばれたプレイヤーが必要な枚数を取り終え、その後、もう一方が必要な枚数を取る。1枚ごとの交互取得は認めない。"},
        "effect": "先に選ばれたプレイヤーがその処理の分をすべて取ってから、もう一方が取る。1 枚ごとに選び直さない",
        "affects": ["サイドを取る順番", "決定の数", "決定の時点の観測"], "not_covered": ["勝ち負け・サドン・デスの判定（すべて取ってから。v0.2f のまま）", "p.325 で順番を決める単位の公式の読み"],
        "registry": "decisions.USER_PRIZE_ORDER_RULES['USER-PRIZE-ORDER-PER-PLAYER']"},
    "CONV:ENGINE-USER-CORRECTION:PR1-069/name.ja": {
        "category": "card_data_correction", "target": "PR1-069 の名前（kyuura の値「？？？」）",
        "basis": "research_links.json engine_user_corrections（v0.70。利用者がミュウと同定し画像と資料の URL を示した。エンジンは画像を見ていない。kyuura の記録ではない）",
        "effect": "写しの作り直しで名前を「ミュウ」にする", "affects": ["デッキの同じ名前 4 枚の数え方", "名前を指定する効果・同じ名前を比べる効果", "クイズで伝える名前・観測・ログ"],
        "not_covered": ["名前以外の値"], "display_only": False, "user_provided": True,
        "registry": "scripts/extract_kyuura_cards.py ENGINE_USER_CORRECTIONS"},
}

# 両モードで維持する安全境界（内部ガードを独立した未裁定として数えない。棚卸しの GUARD:* を参照する）
SAFETY_BOUNDARIES = [
    {"id": "SB-NO-SILENT-SKIP", "rule": "未対応・未裁定を「効果がないもの」として処理しない（UnsupportedError の原則。errors.py）。内部例外を一括捕捉して効果なしで続ける案を採らない",
     "applies": "両モード", "evidence": ["kyuura_engine/errors.py UnsupportedError の説明", "remediation-plan R10"]},
    {"id": "SB-REJECTION-PURITY", "rule": "拒否は状態・乱数・ログを変えない（複製の上で処理）。拒否と途中停止（DeferredShortage）・HALTED を区別する", "applies": "両モード",
     "evidence": ["kyuura_engine/errors.py の冒頭", "tests/log_audit.py command_outcome の state_changed の確かめ", "kyuura_engine/interruption.py"]},
    {"id": "SB-SECRET-INDEPENDENCE", "rule": "受理・拒否・コード・理由の文・候補が、見る人に見えない情報に依存しない（twin_command_problems・_identity_independent）", "applies": "両モード",
     "evidence": ["tests/log_audit.py twin_command_problems", "kyuura_engine/engine.py _apply_checked（うらのカード）", "PSP-ST1-DECK-ORACLE・PSP-FC1-ENERGY-ARK-ORACLE はこの境界の違反"]},
    {"id": "SB-STATE-INTEGRITY", "rule": "カードの保存則・場の形・決定と段階の対応などの不変条件（StateIntegrityError・check_invariants）", "applies": "両モード",
     "guard_selector": {"types": ["StateIntegrityError"], "paths": ["kyuura_engine/zones.py", "kyuura_engine/checks.py"]}, "evidence": ["kyuura_engine/checks.py", "tests/test_state_integrity.py"]},
    {"id": "SB-ENGINE-BUG-GUARDS", "rule": "「エンジンの不具合」を示す RuntimeError・NotImplementedError・UnsupportedByKernel（呼び出しの約束・登録の形・到達しないはずの分岐）。合法な操作の列で起きたら最小の再現を付けて A に再分類する",
     "applies": "両モード", "guard_selector": {"types": ["RuntimeError", "NotImplementedError", "UnsupportedByKernel"]}, "evidence": ["remediation-plan R10"]},
    {"id": "SB-INPUT-VALIDATION", "rule": "不正な入力（コマンドの項目・番・段階・デッキの検査）を IllegalActionError・DeckValidationError で拒否する（ルール上の不正で、停止の方針の対象ではない）",
     "applies": "両モード", "evidence": ["kyuura_engine/commands.py check_command_fields", "kyuura_engine/deck.py"]},
    {"id": "SB-RECORD-REPLAY", "rule": "保存・復元・ログ・観測に、結果を再現する情報（乱数の状態・決定・途中停止の記録・区間）を残す。旧形式で足りない値を推測で埋めない", "applies": "両モード",
     "evidence": ["kyuura_engine/serialize.py FORMAT_VERSIONS", "UNSUPPORTED_HISTORY_DAMAGE_PLACE_UNKNOWN", "UNSUPPORTED_SUDDEN_DEATH_INITIAL_DECK"]},
    {"id": "SB-NO-FAIL-OPEN-SEARCH", "rule": "探索の上限で、未探索の枝を安全とみなさない（今 fail-open の 3 経路は GAP-ANSWER-SEARCH-FAIL-OPEN として要調査）", "applies": "両モード",
     "evidence": ["GAP-ANSWER-SEARCH-FAIL-OPEN", "UNSUPPORTED_PREFLIGHT_LIMIT"]},
]

DECISIONS = [
    "DEC-STRICT-DEFINITION", "DEC-RULESET-IDENTITY", "DEC-EXISTING-USER-SPECS", "DEC-INFO-LEAK-FIXES", "DEC-MULLIGAN-COMPENSATION", "DEC-SLEEP-COIN-ORDER",
    "DEC-CHAOS-GYM-MIND-GAMES", "DEC-USE-WITHOUT-EFFECT", "DEC-UP-TO-ZERO", "DEC-STATED-COUNT-SHORT", "DEC-ORDER-RULE", "DEC-DEFERRED-RESUME", "DEC-SEARCH-LIMITS",
    "DEC-FACE-UP-DECK", "DEC-MODE-CHANGE-DURING-GAME", "DEC-LEGACY-STATES", "DEC-PLAY-AS-POKEMON", "DEC-KNOCKOUT-READINGS", "DEC-TIMING-READINGS", "DEC-NULLIFIED-COINS",
    "DEC-DAMAGE-READINGS", "DEC-ENERGY-READINGS", "DEC-COPY-SCOPE", "DEC-LASTING-READINGS", "DEC-TEXT-READINGS", "DEC-REACTION-READINGS", "DEC-SUPPRESSION-READINGS",
    "DEC-ESP-READINGS", "DEC-CONVENTION-GRANULARITY",
    # 規約集合の設計の作業（2026-11-03）で加えた判断事項（置き場所は docs/ruleset-mode-decisions.md）
    "DEC-RULESET-VERSIONING", "DEC-CONVENTION-CONFLICTS", "DEC-PLAY-CONFIG-INCOMPLETE-START", "DEC-PLAY-DEBUG-PARTIAL", "DEC-BASELINE-NONUSER", "DEC-BASELINE-CENSUS",
    "DEC-CARD-DATA-CORRECTIONS", "DEC-RESUME-WITH-OTHER-RULESET",
]

FAMILY_DECISION = {
    "PF-USE-WITHOUT-EFFECT": ["DEC-USE-WITHOUT-EFFECT"], "PF-UP-TO-ZERO": ["DEC-UP-TO-ZERO"], "PF-STATED-COUNT-SHORT": ["DEC-STATED-COUNT-SHORT", "DEC-DEFERRED-RESUME"],
    "PF-SIMULTANEOUS-ORDER": ["DEC-ORDER-RULE"], "PF-KNOCKOUT-TIMING": ["DEC-KNOCKOUT-READINGS"], "PF-EFFECT-TIMING": ["DEC-TIMING-READINGS"],
    "PF-PROTECTED-TARGET-EFFECT": ["DEC-NULLIFIED-COINS"], "PF-DAMAGE-SCOPE": ["DEC-DAMAGE-READINGS"], "PF-ENERGY-TYPE": ["DEC-ENERGY-READINGS"],
    "PF-COPY-TRANSFORM": ["DEC-COPY-SCOPE"], "PF-HISTORY-LASTING": ["DEC-LASTING-READINGS"], "PF-TEXT-READING": ["DEC-TEXT-READINGS"],
    "PF-REACTION-DURING-PROCESS": ["DEC-REACTION-READINGS"], "PF-POWER-SUPPRESSION": ["DEC-SUPPRESSION-READINGS"],
    "PF-SETUP-PLAY-AS-POKEMON": ["DEC-MULLIGAN-COMPENSATION", "DEC-PLAY-AS-POKEMON"], "PF-HIDDEN-INFORMATION": ["DEC-FACE-UP-DECK"], "PF-ESP-REDO": ["DEC-ESP-READINGS"],
    "PF-RUNTIME-SEARCH-LIMIT": ["DEC-SEARCH-LIMITS"],
}
CODE_DECISION = {"UNRESOLVED_MULLIGAN_COMPENSATION": ["DEC-MULLIGAN-COMPENSATION"], "UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER": ["DEC-SLEEP-COIN-ORDER"],
                 "UNRESOLVED_MIND_GAMES_CHAOS_GYM_ORDER": ["DEC-CHAOS-GYM-MIND-GAMES"], "UNRESOLVED_DRY_UP_WATER_ENERGY_SHORT": ["DEC-DEFERRED-RESUME"],
                 "UNRESOLVED_THOUGHT_WAVE_MACHINE_ENERGY_SHORT": ["DEC-DEFERRED-RESUME"], "UNRESOLVED_SEARCH_TRAINER_WITHOUT_TARGET": ["DEC-INFO-LEAK-FIXES"],
                 "UNRESOLVED_STATED_CARDS_SHORT": ["DEC-INFO-LEAK-FIXES"]}

# ---------------------------------------------------------------------------------------------------------------------------------------------------
# テスト・道具だけの語の役割（案 B。2026-11-16 の利用者の採用。docs/test-only-token-design.md 3 章）。台帳には役割と根拠つきで残し、実際の停止と区別する。
# 状態が active・unverified でないものは、場面の索引・設計案の場面に入らない（build_play_policy_family_plan.scenes_from_ledger の既存のフィルタ）
# ---------------------------------------------------------------------------------------------------------------------------------------------------
LEDGER_SCHEMA_VERSION = 2  # 2: テスト・道具だけの語の token_role・token_role_basis・状態 test_only、counts.test_tool_only_by_role、token_classification
TOKEN_ROLES_INPUT = ROOT / "scripts" / "stop_policy_token_roles.json"  # 明示の登録（.py でないのでスキャナの走査の外。登録が出現の証拠にならない）
TOKEN_ROLE_FIXTURE, TOKEN_ROLE_MUTATION, TOKEN_ROLE_HISTORICAL = "fixture", "mutation_operand", "historical_engine_code"
TOKEN_ROLE_IDENTIFIER, TOKEN_ROLE_UNCLASSIFIED = "non_code_identifier", "unclassified"
REGISTRABLE_TOKEN_ROLES = (TOKEN_ROLE_FIXTURE, TOKEN_ROLE_MUTATION, TOKEN_ROLE_HISTORICAL)
TOKEN_STATUS = {TOKEN_ROLE_FIXTURE: "test_only", TOKEN_ROLE_MUTATION: "test_only", TOKEN_ROLE_IDENTIFIER: "test_only",
                TOKEN_ROLE_HISTORICAL: "historical", TOKEN_ROLE_UNCLASSIFIED: "unverified"}  # 未分類は保守的に場面の索引に残す（実際の停止を落とさない）
TOKEN_ROLE_MEANINGS = {
    TOKEN_ROLE_FIXTURE: "テストが作った架空の値（エンジンでは投げない）",
    TOKEN_ROLE_MUTATION: "変異の道具の値（実在のコードの名前を誤らせる置きかえ。エンジンでは投げない）",
    TOKEN_ROLE_HISTORICAL: "過去にエンジンが投げた実在のコード（今はエンジンにない。外した版と文書を根拠に持つ。裁定の解決の記録ではない）",
    TOKEN_ROLE_IDENTIFIER: "停止コードでない識別子（テスト・道具の識別子の名前としてだけ出る。自動の判定）",
    TOKEN_ROLE_UNCLASSIFIED: "未分類（分類の入力の不足。--check が失敗する）",
}
# 診断の区分（--check の問題の先頭）。生成物の古さ（GENERATED_STALE）と分類の入力の不足・矛盾を分ける
TAG_INPUT_MISSING, TAG_CONFLICT, TAG_REVIEW, TAG_STALE_REGISTRATION = "分類の入力の不足", "分類の矛盾", "分類の要確認", "分類の登録が古い"
GENERATED_STALE = "生成物が古い"


def load_token_roles(path: pathlib.Path = TOKEN_ROLES_INPUT) -> dict:
    return load_json(path)["tokens"] if path.exists() else {}


def real_stop_codes() -> set[str]:
    """実在の停止コードの表（研究の対応表の stop_codes と、診断のカタログのコード）。棚卸しは使わない（v0.133 の棚卸しは架空の値も stop_code として載せている）。"""
    catalog = ROOT / "kyuura_engine" / "data" / "diagnostic_catalog.json"
    return set(load_json(RESEARCH)["stop_codes"]) | (set(load_json(catalog)["codes"]) if catalog.exists() else set())


def classify_test_only_tokens(codes: dict, registry: dict, real_codes: set[str], root: pathlib.Path = ROOT) -> tuple[dict, list[str]]:
    """エンジンに出ない語の役割を決め、矛盾・不足を問題にする（docs/test-only-token-design.md 3 章の判定の順）。``codes`` は ``stop_policy_scan.prefixed_codes`` の形。

    1. エンジンの literal・name に出る語は停止コード（ここでは扱わない。登録があれば矛盾）
    2. エンジンには comment・convention_note だけで出る語は要確認（止める箇所にも開発用にも自動ではしない）
    3. エンジンに出ず、実在の停止コードの表にある語は矛盾（未分類のまま残す）
    4. エンジンに出ず、テスト・道具では識別子（name）だけの語は non_code_identifier（自動）
    5. エンジンに出ず、テスト・道具の文字列にある語は、明示の登録の役割。登録がなければ unclassified
    返り値は (語 → {"role", "status", "basis"}, 問題の並び)。問題の文は TAG_* で始まる。"""
    roles: dict[str, dict] = {}
    problems: list[str] = []

    def files(occ: dict, kinds=("literal", "comment", "name")) -> set[str]:
        return {s.rsplit(":", 1)[0] for area in ("tests", "tools") for k in kinds for s in occ.get(area, {}).get(k, [])}

    for code in sorted(codes):
        engine = codes[code].get("engine", {})
        if engine and not (engine.get("literal") or engine.get("name")):
            problems.append(f"{TAG_REVIEW}: {code} はエンジンには説明（{'・'.join(sorted(engine))}）だけで出る。止める箇所か・開発用かを決めていない")
    test_only = sorted(c for c, v in codes.items() if not v.get("engine") and (v.get("tests") or v.get("tools")))
    for code in test_only:
        occ = codes[code]
        kinds = {k for area in ("tests", "tools") for k in occ.get(area, {})}
        reg = registry.get(code)
        if code in real_codes:
            roles[code] = {"role": TOKEN_ROLE_UNCLASSIFIED, "status": TOKEN_STATUS[TOKEN_ROLE_UNCLASSIFIED],
                           "basis": "実在の停止コードの表にあるのに、エンジンに出ない（停止コードが消えたか、名前の誤りの可能性）"}
            problems.append(f"{TAG_CONFLICT}: {code} は実在の停止コードの表（研究の対応表・診断のカタログ）にあるのに、エンジンに出ない")
            continue
        if kinds <= {"name"}:
            roles[code] = {"role": TOKEN_ROLE_IDENTIFIER, "status": TOKEN_STATUS[TOKEN_ROLE_IDENTIFIER],
                           "basis": f"テスト・道具の識別子の名前としてだけ出る（{', '.join(sorted(files(occ, ('name',))))}）。停止コードの値として使われない（自動の判定）"}
            if reg is not None:
                problems.append(f"{TAG_CONFLICT}: {code} は識別子としてだけ出る（自動の判定 {TOKEN_ROLE_IDENTIFIER}）のに、{reg.get('role')} として登録されている")
            continue
        if reg is None:
            roles[code] = {"role": TOKEN_ROLE_UNCLASSIFIED, "status": TOKEN_STATUS[TOKEN_ROLE_UNCLASSIFIED], "basis": "明示の登録がない"}
            problems.append(f"{TAG_INPUT_MISSING}: {code} はエンジンに出ず、テスト・道具の文字列に出る（{', '.join(sorted(files(occ)))}）が、"
                            f"{TOKEN_ROLES_INPUT.relative_to(ROOT).as_posix()} に役割の登録がない")
            continue
        role, ok = reg.get("role"), True
        where = files(occ)
        if role not in REGISTRABLE_TOKEN_ROLES:
            problems.append(f"{TAG_CONFLICT}: {code} の登録の役割 {role} は登録できない（{'・'.join(REGISTRABLE_TOKEN_ROLES)} のどれか）")
            ok = False
        if not reg.get("basis"):
            problems.append(f"{TAG_CONFLICT}: {code} の登録に根拠の文がない")
            ok = False
        evidence = reg.get("evidence") or []
        if not evidence or not set(evidence) <= where:
            problems.append(f"{TAG_CONFLICT}: {code} の登録の出現のファイル {evidence} が、スキャナの出現 {sorted(where)} にない")
            ok = False
        if role == TOKEN_ROLE_MUTATION:
            if reg.get("paired_code") not in real_codes:
                problems.append(f"{TAG_CONFLICT}: {code} の変異の対の実在のコード {reg.get('paired_code')} が、実在の停止コードの表にない")
                ok = False
            if "tools/mutants.py" not in evidence:
                problems.append(f"{TAG_CONFLICT}: {code} は変異の値なのに、変異の道具（tools/mutants.py）に出ない")
                ok = False
        if role == TOKEN_ROLE_HISTORICAL:
            documents = reg.get("documents") or []
            if not reg.get("removed_in") or not documents:
                problems.append(f"{TAG_CONFLICT}: {code} は過去の実在のコードなのに、外した版（removed_in）か文書（documents）がない")
                ok = False
            for doc in documents:
                path = root / doc
                if not path.exists() or code not in path.read_text(encoding="utf-8"):
                    problems.append(f"{TAG_CONFLICT}: {code} の根拠の文書 {doc} に、その語がない")
                    ok = False
        elif reg.get("removed_in") or reg.get("documents"):
            problems.append(f"{TAG_CONFLICT}: {code} は {role} なのに、過去の実在のコードの根拠（removed_in・documents）を持つ（区別できない）")
            ok = False
        if ok:
            basis = reg["basis"] + (f"（外した版 {reg['removed_in']}。文書 {', '.join(reg['documents'])}）" if role == TOKEN_ROLE_HISTORICAL else "")
            roles[code] = {"role": role, "status": TOKEN_STATUS[role], "basis": basis}
        else:
            roles[code] = {"role": TOKEN_ROLE_UNCLASSIFIED, "status": TOKEN_STATUS[TOKEN_ROLE_UNCLASSIFIED], "basis": "登録が条件を満たさない（--check の問題）"}
    for code in sorted(set(registry) - set(test_only)):
        engine = codes.get(code, {}).get("engine", {})
        if engine.get("literal") or engine.get("name"):
            problems.append(f"{TAG_CONFLICT}: 登録した {code} が、エンジンの止める箇所（literal・name）に出る（登録を外すか、停止コードとして扱う）")
        elif code not in codes:
            problems.append(f"{TAG_STALE_REGISTRATION}: 登録した {code} が、もうどこにも出ない")
    return roles, problems


# 道具の対戦の記録（初期状態からの合法な操作の列）。リポジトリの外の検証の証拠（v0.134〜v0.136 の検証の作業で保存）。ハッシュは --write の時点で計算して台帳に書く
# v0.280（docs/external-paths-v0.280.md）: 環境変数 KYUURA_EXTERNAL_ROOT（なければリポジトリの親のフォルダ）の下。台帳には場所によらない書き方を記録する
EXTERNAL_ROOT = pathlib.Path(os.environ.get("KYUURA_EXTERNAL_ROOT") or ROOT.parent)
TOOL_EVIDENCE_ROOT = EXTERNAL_ROOT / "kyuura-engine-verification"
TOOL_EVIDENCE_LABEL = "$KYUURA_EXTERNAL_ROOT/kyuura-engine-verification"
OBSERVATION_KEYS = ("halt_codes", "unresolved_rejections")
LABEL_CODE_RE = re.compile(r"(?:UNSUPPORTED|UNRESOLVED)_[A-Z0-9_]*[A-Z0-9]")  # 道具の記録のキー（stopped_PlayTrainer_UNRESOLVED_… の形）
TEST_ASSERT_RE = re.compile(r"assert|Raises|\.code\b")  # 表明らしい行（assert・assertRaises・例外の .code を比べる行）。halt_codes などの一覧の行は数えない


def _site_line(path: str, needle: str) -> str:
    """v0.143: ``path`` の中で ``needle`` をちょうど 1 回含む行の ``path:行番号``（事例の止める分岐の行。手書きの行番号が古くならないように、今のコードから求める）。"""
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    found = [i for i, line in enumerate(lines, start=1) if needle in line]
    if len(found) != 1:
        raise RuntimeError(f"{path} に {needle!r} の行がちょうど 1 つない（{found}）")
    return f"{path}:{found[0]}"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def content_sha256(path: pathlib.Path) -> str:
    """v0.137: リポジトリのファイルの sha256 を、改行を LF にそろえて求める（git の内容と同じ値。作業の木の改行の設定（core.autocrlf）によらない）。分類の時点の台帳の
    research_reference.sha256（de05b447…）は CRLF の作業の木で求めた値で、内容は v0.137 の基点と同じ（LF の値 74609c8d…）。"""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tool_observations() -> dict:
    """証拠の JSON の ``total.halt_codes``・``total.unresolved_rejections`` のキーから、コード → [(ファイル, 種類, 数)]。証拠がなければ空（--check は台帳の記録を使う）。"""
    observed: dict[str, list] = {}
    files = []
    if not TOOL_EVIDENCE_ROOT.exists():
        return {"available": False, "files": [], "codes": {}}
    for path in sorted(TOOL_EVIDENCE_ROOT.rglob("*.json")):
        name = path.relative_to(TOOL_EVIDENCE_ROOT).as_posix()
        if "fulltest" in name or name.endswith("compare.json"):
            continue
        try:
            data = load_json(path)
        except (ValueError, UnicodeDecodeError):
            continue
        total = data.get("total") if isinstance(data, dict) else None
        if not isinstance(total, dict):
            continue
        hit = False
        for key in OBSERVATION_KEYS:
            for label, count in (total.get(key) or {}).items():
                for code in LABEL_CODE_RE.findall(label):
                    observed.setdefault(code, []).append({"file": name, "key": key, "label": label, "count": count})
                    hit = True
        if hit:
            files.append({"file": name, "sha256": sha256(path)})
    return {"available": True, "files": files, "codes": observed}


def family_of(code: str) -> str | None:
    for family, members in FAMILY_MEMBERS.items():
        if code.removeprefix("UNRESOLVED_") in members.split():
            return family
    return RUNTIME_FAMILY.get(code)


# v0.251: 研究の停止コードのうち、エンジンがプレイ用の実装解釈で止めなくなったもの（定数は研究の記録の参照のために残す。現行の停止として数えない）
RESOLVED_BY_PLAY_INTERPRETATION = {
    "UNRESOLVED_CONDUCTIVITY_MULTIPLE_SOURCES": ("v0.251 から投げない。はたらきうるわるいデンリュウが 2 匹以上でも［かんでん］は 1 匹分だけで、発生源は場の並びで最初のはたらきうる個体"
                                                 "（プレイ用の実装解釈。docs/conductivity-single-source-v0.251.md）。研究の問い（CV1）は未解決のまま"),
    "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER": ("v0.538 から投げない。両方のくろこげマーカーのコインを、どちらの場から投げるかは、番を終えたプレイヤーが決める（公式ルール 2000.02.14版 "
                                                 "p.323。docs/char-coin-order-v0.538.md）。KK1 の記述の訂正で、プレイ用の実装解釈ではない"),
    "UNRESOLVED_RAINBOW_ATTACH_AS_TYPE": ("v0.255 から投げない。場の外（手札・山札・トラッシュ）のレインボーエネルギーは、説明の「「X」エネルギーカード」に当たらない色のない特殊"
                                          "エネルギーカードとして扱い、選べるものに入れない（プレイ用の実装解釈。docs/off-field-rainbow-v0.255.md）。研究の問い（RB2）は未解決のまま"),
    "UNRESOLVED_FERVOR_RAINBOW_ENERGY": ("v0.255 から投げない。山札の上からトラッシュしたレインボーエネルギーは、説明の「「X」エネルギーカード」に数えない・手札に加えない"
                                         "（プレイ用の実装解釈。docs/off-field-rainbow-v0.255.md）。研究の問い（FV1）は未解決のまま"),
}


def mechanisms(code: str, engine_sites: list[str], halt_codes: dict[str, list[str]]) -> list[dict]:
    found = []
    covered = set(halt_codes.get(code, {}).get("_span", []))
    for kind, sites in halt_codes.get(code, {}).items():
        if kind == "_span":
            continue
        found.append({"mechanism": kind, "sites": sites, "basis": "static: Halt(code=…)・check_quantity(code=…) の定数"})
    if code == "UNSUPPORTED_CARD":
        return [{"mechanism": "deck_validation", "sites": engine_sites, "basis": "static: deck.py の問題の文"}]
    if code == "UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER":
        return [{"mechanism": "not_raised", "sites": engine_sites, "basis": "static: コメントだけ（v0.34 で解消）"}]
    if code in RESOLVED_BY_PLAY_INTERPRETATION:
        return [{"mechanism": "not_raised", "sites": engine_sites, "basis": "static: 定数の定義だけ（" + RESOLVED_BY_PLAY_INTERPRETATION[code] + "）"}]
    family = family_of(code)
    others = [s for s in engine_sites if s not in covered]
    if others or not found:
        kind = "answer_rejection" if family == "PF-UP-TO-ZERO" else "command_rejection"
        found.append({"mechanism": kind, "sites": others[:12], "basis": "static: UnsupportedError の文字列・定数の位置（決定で HALTED に変わる共通処理を含む）"})
    return found


def halt_code_map(root: pathlib.Path) -> dict[str, dict[str, list[str]]]:
    import ast
    constants = scan.module_code_constants(root)
    result: dict[str, dict[str, list[str]]] = {}
    setup_scopes = ("_prepare_segment", "new_game", "_deal", "_setup", "_place_starting", "_mulligan")
    for path in scan.python_files(root, scan.ENGINE_DIR):
        _, tree, scopes = scan.parsed(path)
        for node in ast.walk(tree):
            name = scan._call_name(node)
            if name not in ("Halt", "check_quantity"):
                continue
            for kw in node.keywords:
                if kw.arg != "code":
                    continue
                value = kw.value
                code = None
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    code = value.value
                elif isinstance(value, ast.Name) and value.id.isupper():
                    code = constants.get(value.id)
                elif isinstance(value, ast.Attribute) and value.attr.isupper():
                    code = constants.get(value.attr)
                if not code:
                    continue
                site = f"{scan.rel(root, path)}:{node.lineno}"
                span = [f"{scan.rel(root, path)}:{line}" for line in range(node.lineno, (node.end_lineno or node.lineno) + 1)]
                if name == "check_quantity":
                    kind = "deferred_interruption"
                elif scan.rel(root, path) == "kyuura_engine/engine.py" and any(s in scopes.get(node.lineno, "") for s in setup_scopes):
                    kind = "setup_halt"
                elif scan.rel(root, path) == "kyuura_engine/engine.py":
                    kind = "setup_halt" if code in ("UNRESOLVED_MULLIGAN_COMPENSATION", "UNRESOLVED_PLAY_AS_POKEMON_SETUP") else "dynamic_halt_conversion"
                else:
                    kind = "pokemon_check_halt"
                result.setdefault(code, {}).setdefault(kind, []).append(site)
                result.setdefault(code, {}).setdefault("_span", []).extend(span)
    return result


_LINES: dict[str, list[str]] = {}


def test_evidence(code: str, occurrences: dict, constants_for_code: list[str], test_name_index: dict[str, list[str]]) -> dict:
    lines = list(occurrences.get("tests", {}).get("literal", []))
    for const in constants_for_code:
        lines += test_name_index.get(const, [])
    assert_like, other = [], []
    for ref in sorted(set(lines)):
        path, line = ref.rsplit(":", 1)
        if path not in _LINES:
            _LINES[path] = (ROOT / path).read_text(encoding="utf-8").splitlines()
        text = _LINES[path][int(line) - 1]
        (assert_like if TEST_ASSERT_RE.search(text) else other).append(ref)
    files = sorted({r.rsplit(":", 1)[0] for r in assert_like + other})
    return {"assert_like_lines": len(assert_like), "mention_lines": len(other), "files": files[:20], "files_total": len(files),
            "meaning": "静的な行の分類（表明らしい行・それ以外）。行の実行・発生・隣の受理枝は計測していない（v0.136 の全体のテスト 7,282 件・失敗 0 は同じ指紋のコード）",
            "adjacent_accept_branch": "unknown"}


def _convention(record: dict) -> dict:
    """規約（conventions）の 1 項目。基礎集合の区分・対象・効果・承認の記録（CONVENTION_DETAILS）を加え、合意 AGR-MODE-BASELINE-USER の利用者指定だけを user_agreed にする。"""
    detail = CONVENTION_DETAILS[record["id"]]
    category = detail["category"]
    user = category == "user_specified"
    record.update({key: value for key, value in detail.items() if key != "category"})
    record["baseline_category"] = category
    if "registry" not in record and record.get("kind") in REGISTRY_OF_KIND:
        record["registry"] = f"{REGISTRY_OF_KIND[record['kind']]}['{record['id'].split(':', 2)[2]}']"
    # 既存の挙動の状態（分類の時点と同じ）: 利用者指定と、利用者が示したデータの訂正（user_provided）は user_approved。区分（基礎集合の合意の対象か）とは別の軸
    record["existing_behavior_status"] = ["user_approved", "implemented", "verified"] if user or detail.get("user_provided") else ["implemented", "verified"]
    if user:
        record["mode_policy_status"] = AGREED_CONVENTION_STATUS
        record["agreement_refs"] = ["AGR-MODE-BASELINE-USER"]
        record["modes"] = {"strict": "基礎集合の一部として今のまま", "play": "基礎集合の一部として今のまま（続行規約ではない）"}
        record["decision_refs"] = []
    else:
        record["mode_policy_status"] = "decision_required"
        record["agreement_refs"] = []
        record["modes"] = {"strict": "今の挙動のまま（基礎集合に入れるかは未決。今回は無効化しない）", "play": "同じ"}
        record["decision_refs"] = ["DEC-CARD-DATA-CORRECTIONS"] if category == "card_data_correction" else ["DEC-BASELINE-NONUSER", "DEC-BASELINE-CENSUS"]
    record["extension"] = "ほかのカード・ほかのコード・隣の場面へ自動的に広げない（対象と not_covered は記録のまま）"
    return record


def build() -> dict:
    root = ROOT
    inventory = load_json(INVENTORY)
    research = load_json(RESEARCH)
    inv_entries = {e["id"]: e for e in inventory["entries"]}
    post_audit = {e["id"]: e for e in inventory.get("post_audit_entries", [])}
    codes = scan.prefixed_codes(root)
    constants = scan.module_code_constants(root)
    by_code: dict[str, list[str]] = {}
    for name, code in constants.items():
        by_code.setdefault(code, []).append(name.split("@")[0])
    test_name_index: dict[str, list[str]] = {}
    for path in scan.python_files(root, "tests"):
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            for name in re.findall(r"\b([A-Z][A-Z0-9_]*_(?:CODE|STOP_CODE))\b", line):
                test_name_index.setdefault(name, []).append(f"{scan.rel(root, path)}:{number}")
    halts = halt_code_map(root)
    observations = tool_observations()
    guards = scan.guard_sites(root)
    inv_guards: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for e in inventory["entries"]:
        if e["entry_kind"] == "internal_guard":
            tc = e["trigger_conditions"]
            inv_guards.setdefault((tc["path"], tc["source"]), []).append((e["id"], tc.get("scope", "")))
    # (ファイル, 文) で対応させる。同じ組が複数あれば、まず関数の名前（棚卸しの scope と、現行のいちばん内側の名前）が同じものを、残りは行の順に割り当てる
    guard_ref: dict[int, str | None] = {}
    for key, recorded in inv_guards.items():
        sites = sorted((i for i, g in enumerate(guards) if (g["path"], g["source"]) == key), key=lambda i: guards[i]["line"])
        remaining = sorted(recorded, key=lambda r: int(r[0].rsplit(":", 1)[1]))
        for site in list(sites):
            name = guards[site]["scope"].rsplit(".", 1)[-1]
            match = next((r for r in remaining if r[1] and r[1].rsplit(".", 1)[-1] == name), None) if len(sites) > 1 else None
            if match is not None:
                guard_ref[site] = match[0]
                remaining.remove(match)
                sites.remove(site)
        for site, record in zip(sites, remaining):
            guard_ref[site] = record[0]
    table = research["stop_codes"]

    entries = []

    def reach(code: str, test_ev: dict, inv: dict | None) -> dict:
        seen = observations["codes"].get(code, [])
        if seen:
            return {"status": "legal_sequence", "evidence": sorted({f"{o['file']}:{o['key']}" for o in seen})[:8], "evidence_total": len({o["file"] for o in seen}),
                    "basis": "対戦の道具（new_game の固定デッキ・合法なコマンドだけを送る方策）の記録に、このコードの停止・拒否がある"}
        if code == "UNRESOLVED_MIND_GAMES_CHAOS_GYM_ORDER":
            return {"status": "legal_sequence", "evidence": ["docs/slowking-mind-games-v0.132.md（v0.132 の正式な対戦 2 局の unexpected_rejection）", "v0.136 の前の版の組 v0.132（基点・現在の両方で同じ 2 件）"],
                    "basis": "道具の正式な対戦の記録（棚卸しの supported_by_existing_boundary_test_or_release_game_report）"}
        probes = [p["id"] for p in PROBLEMS if code in p.get("related_codes", []) and p["reachability"]["status"] == "constructed_board"
                  and p["entry_kind"] == "silent_information_leak"]
        if probes:
            return {"status": "constructed_board", "evidence": [f"{pid}（比較プローブ）" for pid in probes] + test_ev["files"][:3],
                    "basis": "比較プローブで発生を確かめた（構築盤面）"}
        if test_ev["assert_like_lines"]:
            return {"status": "constructed_board", "evidence": test_ev["files"][:5], "basis": "テストに表明らしい行がある（静的）。盤面の作り方・行の実行は個別に確かめていない"}
        if inv and inv.get("reachability", {}).get("status") not in (None, "unknown"):
            return {"status": "unknown", "evidence": inv["reachability"].get("evidence", []), "basis": f"棚卸しの記録 {inv['reachability']['status']}（現行で再確認していない）"}
        if code in codes and codes[code]["engine"].get("literal"):
            return {"status": "static_only", "evidence": codes[code]["engine"]["literal"][:3], "basis": "エンジンに定義・参照がある。発生は未確認"}
        return {"status": "unknown", "evidence": [], "basis": "確かめていない"}

    def code_entry(code: str, kind: str) -> dict:
        inv = inv_entries.get(code)
        occ = codes.get(code, {"engine": {}, "tests": {}, "tools": {}})
        engine_sites = sorted(set(occ["engine"].get("literal", []) + occ["engine"].get("name", [])))
        family = family_of(code)
        test_ev = test_evidence(code, occ, by_code.get(code, []), test_name_index)
        research_rec = table.get(code)
        decisions = sorted(set(FAMILY_DECISION.get(family, []) + CODE_DECISION.get(code, [])))
        entry = {
            "id": code, "entry_kind": kind, "inventory_ref": code if inv else None, "status": "active",
            "classification": inv["classification"] if inv else ("A" if code.startswith("UNSUPPORTED_") else "C"),
            "classification_basis": ("v0.133 の棚卸しの分類を保持" if inv else "v0.133 の後に加わったコード（棚卸しの基準で分類）"),
            "priority": inv["priority"] if inv else "P2",
            "family": family,
            "research": ({"in_stop_table": True, "ruling_ids": [r.get("ruling_id") for r in research_rec["engine_rulings"]],
                          "rulings_documents": sorted({r.get("document") for r in research_rec["engine_rulings"] if r.get("document")}),
                          "kyuura_issue": research_rec.get("kyuura_issue"), "kyuura_disposition": research_rec.get("kyuura_disposition"),
                          "checked": "固定研究基準 71d1728 の対応表とエンジンの記録（ruling の文書）を参照しただけ。公式資料の再調査・kyuura の後続の記録の照合はしていない",
                          "unverified_scope": "公式資料に記述がないことの再確認、kyuura の固定コミットより後の記録"}
                         if research_rec else {"in_stop_table": False, "note": "研究の対応表の外（エンジンの未対応・技術上限・データ・汎用）"}),
            "implementation_sites": engine_sites[:12], "implementation_sites_total": len(engine_sites),
            "current_stop": mechanisms(code, engine_sites, halts),
            "tests": test_ev,
            "stress": {"tool_observations": [{k: o[k] for k in ("file", "key", "count")} for o in observations["codes"].get(code, [])][:10]},
            "play_groups": FAMILIES[family]["play_groups"] if family else [],
            "decision_refs": decisions,
            "mode_policy_status": "decision_required" if decisions else (FAMILIES[family]["mode_policy_status"] if family else "unconsidered"),
            "policy_basis": "族の案（families）。承認されていない" if family else "未検討",
        }
        entry["reachability"] = reach(code, test_ev, inv)
        if code in CASES:
            entry["cases"] = [f"{code}#{c['case']}" for c in CASES[code]]
        return entry

    for code in sorted(table):
        entry = code_entry(code, "research_stop_code")
        if code in RESOLVED_BY_PLAY_INTERPRETATION:  # v0.251: 研究の問いは残るが、エンジンはプレイ用の実装解釈で止めない
            entry["status"] = "historical"  # UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER と同じ（停止コードは修正済みにしない）
            entry["status_basis"] = RESOLVED_BY_PLAY_INTERPRETATION[code]
        entries.append(entry)
    engine_codes = sorted(c for c, v in codes.items() if v["engine"].get("literal") or v["engine"].get("comment"))
    for code in engine_codes:
        if code in table or code == "UNSUPPORTED_COMMANDS":
            continue
        entry = code_entry(code, "runtime_stop_code")
        if code == "UNSUPPORTED_DECISION_AFTER_DAMAGE_TRIGGER":
            entry["status"] = "historical"
            entry["mode_policy_status"] = "unconsidered"
            entry["policy_basis"] = "現行では投げない（v0.34 で解消）。現行の停止として数えない"
        entries.append(entry)
    token_roles, token_problems = classify_test_only_tokens(codes, load_token_roles(), real_stop_codes())  # 案 B（schema 2）
    test_only = sorted(token_roles)
    for code in test_only:
        inv = inv_entries.get(code)
        entries.append({"id": code, "entry_kind": "test_tool_only_code", "inventory_ref": code if inv else None, "status": token_roles[code]["status"],
                        "token_role": token_roles[code]["role"], "token_role_basis": token_roles[code]["basis"],
                        "classification": inv["classification"] if inv else "E", "classification_basis": "テスト・道具の中だけのコード（合成した登録表・比べの印・文字列の断片）",
                        "family": None, "play_groups": ["6"], "decision_refs": [], "mode_policy_status": "unconsidered",
                        "reachability": {"status": "test_only_mutation", "evidence": (codes[code]["tests"].get("literal", []) + codes[code]["tools"].get("literal", []))[:3],
                                         "basis": "エンジンに定義・参照がない（静的）"},
                        "current_stop": [{"mechanism": "not_raised", "sites": [], "basis": "エンジンでは投げない"}]})
    for code, case_list in CASES.items():
        for case in case_list:
            sites = [site() if callable(site) else site for site in case["sites"]]  # v0.143: 今のコードから求める行
            entries.append({"id": f"{code}#{case['case']}", "entry_kind": "case", "parent": code, "status": "active", "condition": case["condition"], "sites": sites,
                            "secret_dependency": case["secret_dependency"], "note": case["note"]})
    for problem in PROBLEMS:
        record = dict(problem)
        record.setdefault("inventory_ref", None)
        record["mode_policy_status"] = "decision_required" if record.get("decision_refs") else "unconsidered"
        entries.append(record)
    # 棚卸しの構造上の問題（停止コード・ガード・採用済み以外）を参照する
    for inv in inventory["entries"]:
        if inv["entry_kind"] in ("stop_code", "internal_guard", "adopted_policy") or inv["id"] == "SUDDEN_DEATH_NOT_IMPLEMENTED":
            continue
        status = {"historical_resolved": "historical", "out_of_scope": "active"}.get(inv["entry_kind"], "active")
        if inv["id"] in ("GAP-QUIZ3-REJECTION-ORACLE", "GAP-QUIZ2-REJECTION-ORACLE", "GAP-PERSONALITY-REJECTION-ORACLE"):
            status = "fixed"
        groups = {"silent_information_leak": ["5"], "technical_limit": ["4"], "representation_limit": ["6"], "preflight_overrejection": ["4"], "terminal_limitation": ["3", "1"],
                  "data_limitation": ["3"], "historical_resolved": ["6"], "fallback_review": ["5"], "out_of_scope": ["6"], "metadata_limitation": ["6"], "codeless_question": ["6"],
                  "nonprefix_stop": ["6"]}.get(inv["entry_kind"], ["6"])
        decisions = {"GAP-DEFERRED-HALT-NO-RESUME": ["DEC-DEFERRED-RESUME"], "GAP-ANSWER-SEARCH-FAIL-OPEN": ["DEC-SEARCH-LIMITS"]}.get(inv["id"], [])
        if inv["id"].startswith("LIMIT:"):
            decisions = ["DEC-SEARCH-LIMITS"]
        entries.append({"id": inv["id"], "entry_kind": inv["entry_kind"], "inventory_ref": inv["id"], "status": status, "classification": inv["classification"],
                        "classification_basis": "v0.133 の棚卸しの分類を保持", "priority": inv["priority"], "play_groups": groups, "decision_refs": decisions,
                        "mode_policy_status": "decision_required" if decisions else "unconsidered",
                        "status_basis": ("v0.135 で修正（docs/quiz-answer-rejection-v0.135.md。FU3 は未解決）" if status == "fixed" else
                                         "v0.114 で修正済みの履歴（棚卸しの記録）" if status == "historical" else "現行で再確認していない（棚卸しの記録）"),
                        "reachability": {"status": "constructed_board" if status == "fixed" else "unknown", "evidence": inv.get("reachability", {}).get("evidence", []),
                                         "basis": f"棚卸しの記録 {inv.get('reachability', {}).get('status')}"}})
    for pid, post in post_audit.items():
        entries.append({"id": pid, "entry_kind": post["entry_kind"], "inventory_ref": f"post_audit_entries:{pid}", "status": "fixed", "classification": post["classification"],
                        "classification_basis": "棚卸しの post_audit_entries（v0.135 で発見・v0.136 で修正）", "play_groups": ["5"], "decision_refs": [],
                        "mode_policy_status": "unconsidered", "status_basis": "v0.136 で修正（docs/card-flip-answer-rejection-v0.136.md。FU3 は未解決）",
                        "reachability": {"status": "constructed_board", "evidence": ["tests/test_card_flip_answer_rejection_v0_136.py"], "basis": "対のテスト"}})

    conventions = []
    for inv in inventory["entries"]:
        if inv["entry_kind"] != "adopted_policy":
            continue
        conventions.append(_convention({"id": inv["id"], "inventory_ref": inv["id"], "user_ids": CONVENTION_USER_IDS.get(inv["id"], []), "kind": inv["id"].split(":")[1],
                                        "related_cards": inv.get("related_cards", []), "source": (inv.get("research") or {}).get("reference", "")}))
    for extra in CONVENTIONS_EXTRA:
        conventions.append(_convention(dict(extra)))

    boundaries = []
    for boundary in SAFETY_BOUNDARIES:
        record = dict(boundary)
        selector = record.pop("guard_selector", None)
        if selector:
            chosen = [i for i, g in enumerate(guards) if g["type"] in selector["types"]]
            selected = [guards[i] for i in chosen]
            refs = [guard_ref.get(i) for i in chosen]
            per_file: dict[str, int] = {}
            for g in selected:
                per_file[g["path"]] = per_file.get(g["path"], 0) + 1
            record["guards"] = {"current_sites": len(selected), "inventory_refs": sum(1 for r in refs if r), "new_since_inventory": [f"{g['path']}:{g['line']}" for g, r in zip(selected, refs) if not r],
                                "per_file": dict(sorted(per_file.items()))}
        boundaries.append(record)

    research_codes = [e for e in entries if e["entry_kind"] == "research_stop_code"]
    runtime_codes = [e for e in entries if e["entry_kind"] == "runtime_stop_code"]
    counts = {
        "research_stop_codes": len(research_codes),
        "runtime_codes_outside_table": len(runtime_codes),
        "runtime_codes_outside_table_active": sum(1 for e in runtime_codes if e["status"] == "active"),
        "test_tool_only_codes": sum(1 for e in entries if e["entry_kind"] == "test_tool_only_code"),
        "test_tool_only_by_role": {r: n for r in TOKEN_STATUS if (n := sum(1 for e in entries if e.get("token_role") == r))},
        "cases": sum(1 for e in entries if e["entry_kind"] == "case"),
        "codes_with_cases": len(CASES),
        "problems_new": len(PROBLEMS),
        "problems_from_inventory": sum(1 for e in entries if e.get("inventory_ref") and e["entry_kind"] not in ("research_stop_code", "runtime_stop_code", "test_tool_only_code", "case")),
        "conventions": len(conventions),
        "conventions_by_category": {c: sum(1 for x in conventions if x["baseline_category"] == c) for c in BASELINE_CATEGORIES},
        "internal_guard_sites_current": len(guards),
        "internal_guard_sites_matched_to_inventory": len(guard_ref),
        "internal_guard_sites_new_since_inventory": [f"{guards[i]['path']}:{guards[i]['line']}" for i in range(len(guards)) if i not in guard_ref],
        "safety_boundaries": len(boundaries),
        "families": len(FAMILIES),
        "decisions": len(DECISIONS),
        "by_reachability": {},
        "by_family": {},
        "by_play_group": {},
        "by_mechanism": {},
        "by_status": {},
        "note": "停止コード・事例・規約・内部ガードは別の数。事例はコードの下位で、コードの数に足さない。棚卸しと同じ項目は独立した不足として数えない",
    }
    for e in research_codes + [r for r in runtime_codes if r["status"] == "active"]:
        counts["by_reachability"][e["reachability"]["status"]] = counts["by_reachability"].get(e["reachability"]["status"], 0) + 1
        counts["by_family"][e["family"]] = counts["by_family"].get(e["family"], 0) + 1
        for m in e["current_stop"]:
            counts["by_mechanism"][m["mechanism"]] = counts["by_mechanism"].get(m["mechanism"], 0) + 1
        for g in e["play_groups"]:
            counts["by_play_group"][g] = counts["by_play_group"].get(g, 0) + 1
    for e in entries:
        counts["by_status"][e["status"]] = counts["by_status"].get(e["status"], 0) + 1
    for key in ("by_reachability", "by_family", "by_play_group", "by_mechanism", "by_status"):
        counts[key] = dict(sorted(counts[key].items(), key=lambda kv: str(kv[0])))

    return {
        "schema_version": LEDGER_SCHEMA_VERSION,
        "token_classification": {"input": TOKEN_ROLES_INPUT.relative_to(ROOT).as_posix(), "roles": TOKEN_ROLE_MEANINGS, "statuses": TOKEN_STATUS,
                                 "real_code_sources": ["kyuura_engine/data/research_links.json stop_codes", "kyuura_engine/data/diagnostic_catalog.json codes"],
                                 "problems": token_problems},
        "title": "停止コードと未対応処理の分類（厳密モード・プレイ用モードの将来の導入に向けて）",
        "scope": ("調査・分類・設計の記録。モードの実装・既存の動作・裁定・保存形式は変えていない。利用者と合意したのはモードの定義の 6 項目（mode_agreements）だけで、"
                  "既存の利用者指定を基礎集合に入れること以外の方針の案（族の候補・個々の続行規約・規約集合の識別など）は承認を受けていない"),
        "base": BASE, "kyuura": KYUURA,
        "updates": UPDATES,
        "counts_at_classification": COUNTS_AT_CLASSIFICATION,
        "inventory_reference": {"path": "docs/pre-freeze-gap-inventory.json", "baseline_commit": inventory["baseline"]["commit"], "sha256": content_sha256(INVENTORY),
                                "entries": len(inventory["entries"]), "post_audit_entries": len(inventory.get("post_audit_entries", [])),
                                "note": "v0.133 の棚卸しの基点・集計は履歴として保持し、書き換えない。この台帳は ID で参照する"},
        "research_reference": {"path": "kyuura_engine/data/research_links.json", "sha256": content_sha256(RESEARCH), "research_commit": research["research_commit"],
                               "card_data_commit": research["card_data_commit"], "declared_counts": research["counts"]},
        "axes": {"classification": inventory["methodology"]["classification"], "play_groups": PLAY_GROUPS, "reachability": REACHABILITY, "stop_mechanisms": STOP_MECHANISMS,
                 "mode_policy_status": list(MODE_POLICY_STATUS), "existing_behavior_status": list(EXISTING_BEHAVIOR_STATUS),
                 "entry_status": {"active": "現在有効", "fixed": "修正済み", "historical": "履歴項目", "unverified": "未確認（候補）"}},
        "mode_agreements": {"source": AGREEMENT_SOURCE, "agreements": AGREEMENTS},
        "ruleset_agreements": {"source": RULESET_AGREEMENT_SOURCE, "agreements": RULESET_AGREEMENTS},
        "continuation_agreements": {"source": CONTINUATION_AGREEMENT_SOURCE, "agreements": CONTINUATION_AGREEMENTS},
        "mode_definitions": {"strict": next(a["statement"] for a in AGREEMENTS if a["id"] == "AGR-MODE-STRICT"),
                             "play": next(a["statement"] for a in AGREEMENTS if a["id"] == "AGR-MODE-PLAY"),
                             "status": "agreed（AGR-MODE-STRICT・AGR-MODE-PLAY。2026-11-03）",
                             "strict_options_at_classification": STRICT_DEFINITIONS, "history": MODE_DEFINITIONS_HISTORY,
                             "design": "docs/ruleset-mode-design.md"},
        "baseline_categories": BASELINE_CATEGORIES,
        "safety_conditions": SAFETY_CONDITIONS,
        "families": FAMILIES,
        "safety_boundaries": boundaries,
        "conventions": conventions,
        "decisions": DECISIONS,
        "decision_status": {d: DECISION_STATUS.get(d, {"status": "decision_required"}) | {"document": RULESET_DECISIONS_DOC if d in RULESET_DECISIONS else STOP_DECISIONS_DOC}
                            for d in DECISIONS},
        "evidence": {"tool_observation_files": observations["files"], "tool_evidence_root": TOOL_EVIDENCE_LABEL,
                     "probes": ["PSP-ST1-DECK-ORACLE", "PSP-FC1-ENERGY-ARK-ORACLE"],
                     "v0137_probes": ["PSP-ST1-DECK-ORACLE", "PSP-FC1-ENERGY-ARK-ORACLE", "PSP-RUIN-WALL-BLOCKED-REASON-ORACLE", "PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE"],
                     "v0137_probe_scripts": "docs/deck-search-oracle-v0.137.md 2 章・9 章（リポジトリの外の C:/dev/kyuura-engine-verification-v0.137/。この台帳の道具の証拠の場所には置かない）",
                     "v0138_probes": ["PSP-RUIN-WALL-BLOCKED-REASON-ORACLE", "PSP-UPZ2-ENERGY-AMPLIFIER-ORACLE", "PSP-INCREASE-ENTRY-PW3-ORACLE", "PSP-COCOON-DV2-ORACLE"],
                     "v0138_probe_scripts": "docs/oracle-leak-fixes-v0.138.md 2 章・7 章（リポジトリの外の C:/dev/kyuura-engine-verification-v0.138/。この台帳の道具の証拠の場所には置かない）",
                     "probe_scripts": "docs/stop-policy-classification.md 付録（エンジンを変えない比較プローブ。tests/log_audit.py の twin_command_problems を使う）"},
        "scan": {"engine_prefixed_codes": len([c for c, v in codes.items() if v["engine"]]), "engine_literal_codes": len([c for c, v in codes.items() if v["engine"].get("literal")]),
                 "nonprefix_unsupported_literals": scan.nonprefix_unsupported(root), "halt_sites": len(scan.halt_sites(root)),
                 "guard_sites_by_type": {t: sum(1 for g in guards if g["type"] == t) for t in scan.GUARD_TYPES}},
        "counts": counts,
        "entries": entries,
    }


def check(ledger: dict, fresh: dict) -> list[str]:
    problems = []
    ids = [e["id"] for e in ledger["entries"]]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        problems.append(f"台帳の ID が重複: {duplicates}")
    known = set(ids)
    inventory_ids = {x["id"] for x in load_json(INVENTORY)["entries"]}
    for e in ledger["entries"]:
        for case in e.get("cases", []):
            if case not in known:
                problems.append(f"{e['id']}: 事例 {case} がない")
        if e["entry_kind"] == "case" and e["parent"] not in known:
            problems.append(f"{e['id']}: 親 {e['parent']} がない")
        for ref in e.get("decision_refs", []):
            if ref not in ledger["decisions"]:
                problems.append(f"{e['id']}: 判断事項 {ref} がない")
        family = e.get("family")
        if family is not None and family not in ledger["families"]:
            problems.append(f"{e['id']}: 族 {family} がない")
        if e["entry_kind"] in ("research_stop_code", "runtime_stop_code") and e["status"] == "active" and family is None:
            problems.append(f"{e['id']}: 族がない")
        if e.get("mode_policy_status") not in (None, *MODE_POLICY_STATUS):
            problems.append(f"{e['id']}: 方針の状態 {e.get('mode_policy_status')} は、今回の台帳で使わない（承認済み・実装済み・検証済みにしない）")
        if e.get("decision_refs") and e.get("mode_policy_status") != "decision_required":
            problems.append(f"{e['id']}: 判断事項があるのに decision_required でない")
        reach = e.get("reachability")
        if reach is not None:
            if reach["status"] not in REACHABILITY:
                problems.append(f"{e['id']}: 到達可能性 {reach['status']} が軸にない")
            if reach["status"] in ("legal_sequence", "constructed_board") and not reach.get("evidence"):
                problems.append(f"{e['id']}: 到達可能性 {reach['status']} に証拠がない")
        if "unreachable" in json.dumps(e, ensure_ascii=False):
            problems.append(f"{e['id']}: 到達不能の主張（根拠の軸がない）")
        if e.get("inventory_ref") and e["entry_kind"] != "case":
            ref = e["inventory_ref"]
            if not (ref.startswith("post_audit_entries:") or ref in inventory_ids):
                problems.append(f"{e['id']}: 棚卸しの参照 {ref} がない")
    for family, members in FAMILY_MEMBERS.items():
        for member in members.split():
            if f"UNRESOLVED_{member}" not in ledger_ids(ledger, "research_stop_code"):
                problems.append(f"族 {family} のメンバー UNRESOLVED_{member} が研究の対応表にない")
    all_members = [m for members in FAMILY_MEMBERS.values() for m in members.split()]
    if len(all_members) != len(set(all_members)):
        problems.append(f"族のメンバーが重複: {sorted({m for m in all_members if all_members.count(m) > 1})}")
    research_ids = ledger_ids(ledger, "research_stop_code")
    if research_ids != set(load_json(RESEARCH)["stop_codes"]):
        problems.append("研究の停止コードの集合が research_links.json と違う")
    current = scan.prefixed_codes(ROOT)
    engine_codes = {c for c, v in current.items() if v["engine"].get("literal") or v["engine"].get("comment")} - {"UNSUPPORTED_COMMANDS"}
    covered = research_ids | ledger_ids(ledger, "runtime_stop_code")
    if engine_codes - covered:
        problems.append(f"エンジンのコードが台帳にない: {sorted(engine_codes - covered)}")
    if covered - engine_codes:
        problems.append(f"台帳のコードがエンジンにない: {sorted(covered - engine_codes)}")
    if research_ids & ledger_ids(ledger, "runtime_stop_code"):
        problems.append("研究コードと表外コードが重なる")
    for e in ledger["entries"]:
        if e["status"] == "fixed" and e["entry_kind"] in ("research_stop_code", "runtime_stop_code"):
            problems.append(f"{e['id']}: 停止コードを修正済みにしない（修正済みは問題の項目）")
    problems += convention_problems(ledger)
    problems += agreement_problems(ledger)
    problems += decision_document_problems(ledger)
    problems += generated_block_problems(ledger)
    for family, spec in ledger["families"].items():
        for key in ("title", "play_groups", "strict", "requirements", "risks", "regression", "mode_policy_status"):
            if key not in spec:
                problems.append(f"族 {family}: {key} がない")
        if not spec.get("play_candidates") and not spec.get("no_play_reason"):
            problems.append(f"族 {family}: プレイ用の候補も、候補がない理由もない")
        for candidate in spec.get("play_candidates", []):
            for key in ("rule", "target", "timing", "result_difference", "safety"):
                if not candidate.get(key):
                    problems.append(f"族 {family} の {candidate.get('id')}: {key} がない")
            for sc in candidate.get("safety", {}):
                if sc not in SAFETY_CONDITIONS:
                    problems.append(f"族 {family} の {candidate.get('id')}: 安全条件 {sc} がない")
    if fresh is not None and stable(_without_tool(ledger)) != stable(_without_tool(fresh)):
        problems.append(f"{GENERATED_STALE}: 現行コードから作り直した台帳と、書き出した台帳が違う（--write で作り直して差を確かめる）")
    problems += token_classification_problems(ledger)
    if fresh is not None:
        problems += [p for p in token_classification_problems(fresh) if p not in problems]  # 書き出した台帳が古くても、今の分類の入力の不足・矛盾は知らせる
    return problems


def token_classification_problems(ledger: dict) -> list[str]:
    """v0.186 の後（案 B）: schema 2 の台帳のテスト・道具だけの語の検査。schema 1 の台帳（旧形式）は旧形式として扱い、何も足さない。
    未分類は、台帳に書いてあっても自動で承認しない（--write のあとの --check でも失敗する）。"""
    if ledger.get("schema_version", 1) < 2:
        return []
    problems = list((ledger.get("token_classification") or {}).get("problems", []))
    for e in ledger["entries"]:
        if e["entry_kind"] != "test_tool_only_code":
            continue
        role = e.get("token_role")
        if role not in TOKEN_STATUS:
            problems.append(f"{TAG_INPUT_MISSING}: {e['id']} の役割 {role} がない・知らない")
        elif e["status"] != TOKEN_STATUS[role]:
            problems.append(f"{TAG_CONFLICT}: {e['id']} の状態 {e['status']} が役割 {role} の状態 {TOKEN_STATUS[role]} と違う")
        elif role == TOKEN_ROLE_UNCLASSIFIED and not any(e["id"] in p for p in problems):
            problems.append(f"{TAG_INPUT_MISSING}: {e['id']} は未分類（unclassified）")
        if not e.get("token_role_basis"):
            problems.append(f"{TAG_INPUT_MISSING}: {e['id']} に役割の根拠がない")
    counts = ledger.get("counts", {})
    if sum(counts.get("by_status", {}).values()) != len(ledger["entries"]):
        problems.append("台帳の状態ごとの数の合計が、項目の数と違う")
    if sum(counts.get("test_tool_only_by_role", {}).values()) != counts.get("test_tool_only_codes"):
        problems.append("テスト・道具だけの語の役割ごとの数の合計が、test_tool_only_codes と違う")
    return problems


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# 規約集合の設計の作業（2026-11-03）で加えた確かめ。合意・規約・判断事項・設計文書の生成した表が、台帳と登録の記録と同じこと
# ---------------------------------------------------------------------------------------------------------------------------------------------------
# 判断事項を定義する行: 見出し「### DEC-…」か、表の最初の列「| DEC-… |」（族ごとの判断事項の表）。移した判断事項の履歴は「#### 」の見出しにして、定義に数えない
DECISION_HEADING_RE = re.compile(r"^(?:### |\| )(DEC-[A-Z0-9-]+)(?=\s)", re.MULTILINE)


def _engine_registries() -> dict:
    """登録の記録（対象の鍵 → 規則の ID）。カードの登録を名前だけでなく対象で照らすために読む（エンジンの動作は変えない）。"""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from kyuura_engine import decisions, effects, sudden_death
    registries = {name: {key: record.rule for key, record in getattr(effects, name.split(".", 1)[1]).items()} for name in set(REGISTRY_OF_KIND.values())}
    registries["sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET"] = {"": sudden_death.USER_SUDDEN_DEATH_OWNERSHIP_RESET.id}
    registries["decisions.USER_PRIZE_ORDER_RULES"] = {rule.id: rule.id for rule in decisions.USER_PRIZE_ORDER_RULES}  # v0.140
    return registries


def convention_problems(ledger: dict) -> list[str]:
    problems = []
    agreement_ids = {a["id"] for a in ledger.get("mode_agreements", {}).get("agreements", [])}
    registries = _engine_registries()
    seen: dict[str, set[str]] = {name: set() for name in registries}
    for c in ledger["conventions"]:
        cid, status, category = c["id"], c.get("mode_policy_status"), c.get("baseline_category")
        if category not in BASELINE_CATEGORIES:
            problems.append(f"{cid}: 基礎集合の区分 {category} がない")
        if status == AGREED_CONVENTION_STATUS:
            if category != "user_specified":
                problems.append(f"{cid}: {AGREED_CONVENTION_STATUS} は利用者指定（user_specified）だけ（区分 {category} は decision_required）")
            if "AGR-MODE-BASELINE-USER" not in c.get("agreement_refs", []):
                problems.append(f"{cid}: {AGREED_CONVENTION_STATUS} なのに合意 AGR-MODE-BASELINE-USER を参照しない")
            approval = c.get("approval") or {}
            if not (approval.get("document") and approval.get("on") and approval.get("instruction")):
                problems.append(f"{cid}: 利用者の指定の文書・日・指定の文がない")
            elif approval["instruction"] not in (ROOT / approval["document"].split(" ", 1)[0]).read_text(encoding="utf-8"):
                problems.append(f"{cid}: 指定の文が根拠の文書 {approval['document']} にない")
        elif status != "decision_required":
            problems.append(f"{cid}: 既存の規約の状態 {status} は使わない（{AGREED_CONVENTION_STATUS} は合意した利用者指定だけ、ほかは decision_required）")
        elif not c.get("decision_refs"):
            problems.append(f"{cid}: decision_required なのに判断事項がない")
        for ref in c.get("decision_refs", []):
            if ref not in ledger["decisions"]:
                problems.append(f"{cid}: 判断事項 {ref} がない")
        for ref in c.get("agreement_refs", []):
            if ref not in agreement_ids:
                problems.append(f"{cid}: 合意 {ref} がない")
        for key in ("target", "effect", "affects", "not_covered"):
            if not c.get(key):
                problems.append(f"{cid}: {key}（対象・効果・影響する判定・含まない場面）がない")
        if c.get("kind") == "user_specified_names" and c.get("display_only") is not False:
            problems.append(f"{cid}: 名前の扱いは判定（同じ名前・進化・クイズ）に影響する（表示だけにしない）")
        registry = c.get("registry", "")
        name = registry.split("[", 1)[0]
        if name in registries:
            key = registry.split("['", 1)[1].removesuffix("']") if "['" in registry else ""
            seen[name].add(key)
            rule = registries[name].get(key)
            if rule is None:
                problems.append(f"{cid}: 登録の記録 {registry} がない")
            elif c.get("user_ids") != [rule]:
                problems.append(f"{cid}: USER-ID {c.get('user_ids')} が登録の規則 {rule} と違う")
        elif category == "user_specified":
            problems.append(f"{cid}: 利用者指定なのに登録の記録（registry）を照らせない")
    for name, keys in registries.items():
        missing = sorted(set(keys) - seen[name])
        if missing:
            problems.append(f"登録の記録 {name} の対象 {missing} が台帳の conventions にない")
    return problems


def agreement_problems(ledger: dict) -> list[str]:
    problems = []
    block = ledger.get("mode_agreements") or {}
    source = block.get("source") or {}
    if source.get("by") != "user" or "公式" not in source.get("not_recorded_as", ""):
        problems.append("合意の出典は利用者の指示で、公式の裁定・kyuura の解決として記録しない")
    ids = [a.get("id") for a in block.get("agreements", [])]
    if not ids or len(ids) != len(set(ids)):
        problems.append(f"合意の ID が空か重複: {ids}")
    for a in block.get("agreements", []):
        if not (a.get("statement") and a.get("reading")):
            problems.append(f"{a.get('id')}: 合意の文・読み方がない")
    ruleset = ledger.get("ruleset_agreements") or {}
    if (ruleset.get("source") or {}).get("by") != "user" or "公式" not in (ruleset.get("source") or {}).get("not_recorded_as", ""):
        problems.append("規約集合の設計方針の承認の出典は利用者の指示で、公式の裁定・kyuura の解決として記録しない")
    for a in ruleset.get("agreements", []):
        if not (a.get("statement") and a.get("reading")) or a.get("id") in ids:
            problems.append(f"{a.get('id')}: 設計方針の承認の文・読み方がないか、ID が重複")
    ids = ids + [a.get("id") for a in ruleset.get("agreements", [])]
    continuation = ledger.get("continuation_agreements") or {}
    if (continuation.get("source") or {}).get("by") != "user" or "公式" not in (continuation.get("source") or {}).get("not_recorded_as", ""):
        problems.append("続行規約の採用の出典は利用者の指示で、公式の裁定・kyuura の解決として記録しない")
    for a in continuation.get("agreements", []):
        if not (a.get("statement") and a.get("reading")) or a.get("id") in ids:
            problems.append(f"{a.get('id')}: 続行規約の採用の文・読み方がないか、ID が重複")
        own = a.get("source")  # v0.145: 項目ごとの出典（別の依頼で採用した規約）
        if own is not None and (own.get("by") != "user" or not own.get("on") or "公式" not in own.get("not_recorded_as", "")):
            problems.append(f"{a.get('id')}: 続行規約の採用の出典は利用者の指示（日付つき）で、公式の裁定・kyuura の解決として記録しない")
    ids = ids + [a.get("id") for a in continuation.get("agreements", [])]
    statuses = ledger.get("decision_status", {})
    if set(statuses) != set(ledger["decisions"]):
        problems.append("判断事項と判断事項の状態の集合が違う")
    for d, status in statuses.items():
        if status["status"] not in ("decision_required", "agreed", "partly_agreed"):
            problems.append(f"{d}: 判断事項の状態 {status['status']} は使わない")
        if status["status"] != "decision_required" and not (status.get("agreements") and set(status["agreements"]) <= set(ids)):
            problems.append(f"{d}: 合意の参照 {status.get('agreements')} がない")
    return problems


def decision_document_problems(ledger: dict) -> list[str]:
    problems = []
    headings = {doc: DECISION_HEADING_RE.findall((ROOT / doc).read_text(encoding="utf-8")) for doc in (STOP_DECISIONS_DOC, RULESET_DECISIONS_DOC) if (ROOT / doc).exists()}
    for d, status in ledger.get("decision_status", {}).items():
        doc = status["document"]
        if headings.get(doc, []).count(d) != 1:
            problems.append(f"{d}: 置き場所 {doc} に見出しがちょうど 1 つない（{headings.get(doc, []).count(d)}）")
        for other, found in headings.items():
            if other != doc and d in found:
                problems.append(f"{d}: 置き場所でない {other} にも見出しがある（同じ判断事項を 2 か所に書かない）")
    for doc, found in headings.items():
        for d in found:
            if d not in ledger["decisions"]:
                problems.append(f"{doc}: 見出しの判断事項 {d} が台帳にない")
    return problems


def _markers(name: str) -> tuple[str, str]:
    return (f"<!-- generated:{name} begin（scripts/build_stop_policy_classification.py --write が台帳から書く。手で直さない） -->", f"<!-- generated:{name} end -->")


def _cell(value) -> str:
    text = "・".join(value) if isinstance(value, list) else str(value)
    return text.replace("|", "／").replace("\n", " ")


def render_agreements(ledger: dict) -> str:
    rows = ["| ID | 合意の文（利用者の指示のまま） | 台帳での読み方 |", "|---|---|---|"]
    rows += [f"| `{a['id']}` | {_cell(a['statement'])} | {_cell(a['reading'])} |" for a in ledger["mode_agreements"]["agreements"]]
    return "\n".join(rows)


def render_baseline(ledger: dict) -> str:
    labels = {"user_specified": "利用者指定", "engine_simplification": "エンジンの簡略化", "implementation_assumption": "実装上の仮定", "card_data_correction": "データの訂正"}
    rows = ["| 規約（台帳の ID） | 区分 | USER-ID | 対象 | 効果 | 影響する判定 | 基礎集合 |", "|---|---|---|---|---|---|---|"]
    for c in ledger["conventions"]:
        inclusion = "含める（AGR-MODE-BASELINE-USER）" if c["mode_policy_status"] == AGREED_CONVENTION_STATUS else f"未決（{'・'.join(c['decision_refs'])}）"
        rows.append(f"| `{c['id']}` | {labels[c['baseline_category']]} | {_cell(c['user_ids']) or '—'} | {_cell(c['target'])} | {_cell(c['effect'])} | {_cell(c['affects'])} | {inclusion} |")
    return "\n".join(rows)


GENERATED_BLOCKS = {"mode-agreements": render_agreements, "baseline-conventions": render_baseline}


def with_generated_blocks(text: str, ledger: dict) -> str:
    for name, render in GENERATED_BLOCKS.items():
        begin, end = _markers(name)
        if text.count(begin) != 1 or text.count(end) != 1 or text.index(begin) > text.index(end):
            raise ValueError(f"{RULESET_DESIGN_DOC.name}: 生成する表 {name} の印がちょうど 1 組ない")
        head, rest = text.split(begin, 1)
        _, tail = rest.split(end, 1)
        text = f"{head}{begin}\n{render(ledger)}\n{end}{tail}"
    return text


def generated_block_problems(ledger: dict) -> list[str]:
    if not RULESET_DESIGN_DOC.exists():
        return [f"{RULESET_DESIGN_DOC.name} がない"]
    text = RULESET_DESIGN_DOC.read_text(encoding="utf-8")
    try:
        expected = with_generated_blocks(text, ledger)
    except ValueError as error:
        return [str(error)]
    return [] if expected == text else [f"{RULESET_DESIGN_DOC.name} の生成した表が台帳と違う（--write で書き直す）"]


def stable(ledger: dict) -> str:
    return json.dumps({k: v for k, v in ledger.items() if k != "evidence"}, ensure_ascii=False, sort_keys=True)


def ledger_ids(ledger: dict, kind: str) -> set[str]:
    return {e["id"] for e in ledger["entries"] if e["entry_kind"] == kind}


def _without_tool(ledger: dict) -> dict:
    """証拠のファイル（リポジトリの外）がない環境でも比べられるように、道具の記録に由来する項目を除いた写し。"""
    copy = json.loads(json.dumps(ledger, ensure_ascii=False))
    for e in copy["entries"]:
        e.pop("stress", None)
        if e.get("reachability", {}).get("status") == "legal_sequence":
            e["reachability"] = {"status": "legal_sequence"}
    copy["counts"].pop("by_reachability", None)
    return copy


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fresh = build()
    if args.write:
        OUTPUT.write_text(json.dumps(fresh, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {OUTPUT.relative_to(ROOT).as_posix()}: {len(fresh['entries'])} entries")
        text = RULESET_DESIGN_DOC.read_text(encoding="utf-8")
        RULESET_DESIGN_DOC.write_text(with_generated_blocks(text, fresh), encoding="utf-8", newline="\n")
        print(f"wrote generated blocks of {RULESET_DESIGN_DOC.relative_to(ROOT).as_posix()}")
    ledger = load_json(OUTPUT)
    built = fresh
    if not TOOL_EVIDENCE_ROOT.exists():
        fresh = None  # 道具の証拠がない環境では、作り直した台帳との比べを省く（不変条件だけ確かめる）
    problems = check(ledger, fresh)
    problems += [p for p in token_classification_problems(built) if p not in problems]  # 分類の入力の不足・矛盾は、道具の証拠の有無によらず知らせる
    for problem in problems:
        print("PROBLEM", problem)
    print(json.dumps(ledger["counts"], ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
