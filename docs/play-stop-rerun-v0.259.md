# 0.254.0 の監査で止まった 297 局のやり直し（0.259.0・TR12）

2026-12-16。0.254.0 の[全デッキの監査](all-decks-audit-v0.254.md)（2,144 局）のうち、選んだ行動が拒否された局と通常の終局でなかった局を、同じデッキ・席・seed・方策のまま、エンジン 0.259.0 と集合 `CS-KYUURA-PLAY-TR12@1` でやり直して、拒否の件数を比べた記録です。

- **結果:** 拒否は 1,412 件から 1,215 件に減りました（197 件・14% 減）。拒否のあった局は 295 局から 215 局になりました。
- **0 件になったもの:** 0.255.0〜0.259.0 で扱った 13 種類・259 件は、すべて 0 件になりました。
- **増えたもの:** ［でんせつのからだ］（LB1）は 571 件から 632 件に増えました（局の数は 14 のまま）。局の流れが変わり、同じ局の中でくり返す拒否が増えたためです。
- **簡易の実行:** 局のあとの照合（check_game）・関門は行っていません。やり直したのは 297 局だけで、0.254.0 で拒否のなかった 1,847 局は行っていません。
- **変えていないもの:** リポジトリのコード・台帳・カードデータ。この文書は記録だけです。
- **数値の一覧:** [同名の JSON](play-stop-rerun-v0.259.json)。

## 1. 条件

| 項目 | 0.254.0 の監査 | やり直し |
|---|---|---|
| エンジン・道具 | 0.254.0（`a3d3042`） | 0.259.0（`1d5f11e`） |
| 規約の集合 | `CS-KYUURA-PLAY-TR8@1` | `CS-KYUURA-PLAY-TR12@1` |
| 方策 | rules-v12 | 同じ |
| デッキ・席・seed・受理の上限 | 計画のとおり | 同じ（計画の命令から、出力先・計画の名前・コミット・集合だけを変えた） |
| 局 | 2,144 | 297（拒否のあった 295 局と、通常の終局でなかった 6 局。重なり 4 局） |
| 局のあとの照合 | check_game・分析・関門 | 行っていない |

- **証跡:** `kyuura-engine-verification-v0.259/tr12-rerun/`（計画 `tr12r-p…`。手順 `scripts/rerun_tr12.py`、比較 `out/comparison.json`）。
- **数え方:** 0.254.0 の側は、監査の分析（`analysis/tr8a_call<N>.json` の `M2_rejected_by_code`）の値です。やり直しの側は、局の記録（`actors/*.jsonl`）の、提出が拒否された試みを同じ形（停止コードと区分）で数えました。

## 2. 全体

| | 0.254.0（TR8） | 0.259.0（TR12） |
|---|---|---|
| 拒否の件数 | 1,412 | 1,215 |
| 拒否のあった局 | 295 | 215 |
| 拒否の種類 | 57 | 44 |
| 通常の終局（game_over） | 291 | 292 |
| 避けられない停止で終わった局 | 1（FC1。W44 対 A49） | 0 |
| 受理の上限 1,000 回で終わった局 | 2 | 2 |
| 同じ場面で進まなくなった局 | 3 | 3 |

通常の終局でない 5 局は、どれも検証用 AI の側の打ち切りで、0.254.0 と同じ局・同じ終わり方です。

## 3. 0 件になった停止（13 種類・259 件）

| 停止コード | 0.254.0 の件数 | 局 |
|---|---|---|
| `UNRESOLVED_FERVOR_RAINBOW_ENERGY` | 49 | 6 |
| `UNRESOLVED_POWER_ZERO_CARDS` | 44 | 18 |
| `UNRESOLVED_RAINBOW_ATTACH_AS_TYPE` | 38 | 7 |
| `UNRESOLVED_STATED_CARDS_SHORT` | 34 | 14 |
| `UNRESOLVED_DISCARD_DECK_SHORT` | 31 | 11 |
| `UNRESOLVED_BENCH_TARGETS_ZERO_CHOICE` | 31 | 13 |
| `UNRESOLVED_DISCARD_ANY_NUMBER_ZERO` | 17 | 15 |
| `UNRESOLVED_TRAINER_UP_TO_ZERO_CHOICE` | 5 | 4 |
| `UNRESOLVED_ATTACH_FROM_DISCARD_ZERO` | 4 | 3 |
| `UNRESOLVED_DISCARD_UP_TO_ZERO` | 2 | 1 |
| `UNRESOLVED_NIGHTLY_GARBAGE_RUN_ZERO_CHOICE` | 2 | 2 |
| `UNRESOLVED_ROCKETS_TRAP_ZERO_CHOICE` | 1 | 1 |
| `UNRESOLVED_SUPER_ENERGY_RETRIEVAL_ZERO_CHOICE` | 1 | 1 |

規約を当てた記録は、`PC-UP-TO-ZERO-CHOICE` 59 回・`PC-POWER-ZERO-CARDS` 40 回・`PC-STATED-CARDS-SHORT` 21 回・`PC-DISCARD-DECK-SHORT` 11 回でした（ほかに、今までの規約が 22 回）。場の外のレインボーエネルギーの 2 種類（FV1・RB2）は、0.255.0 で既定の動作になったので、記録はありません。

## 4. 残っている停止（44 種類・1,215 件）

| 停止コード | 0.254.0 | 0.259.0 | 局 |
|---|---|---|---|
| `UNRESOLVED_LEGEND_BODY_TRAINER_TARGET` | 571 | 632 | 14 |
| `UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT` | 102 | 104 | 44 |
| `UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS` | 62 | 62 | 14 |
| `UNRESOLVED_EXTRA_ENERGY_COLORLESS` | 56 | 54 | 27 |
| `UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET` | 42 | 42 | 6 |
| `UNRESOLVED_OPPONENT_POKEMON_COUNTERS` | 34 | 32 | 12 |
| `UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE` | 24 | 28 | 8 |
| `UNSUPPORTED_COPIED_ATTACK` | 27 | 27 | 4 |
| `UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS` | 24 | 24 | 15 |
| `UNRESOLVED_PREVENTED_EFFECT_COIN` | 21 | 21 | 8 |
| `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING` | 18 | 19 | 5 |
| `UNRESOLVED_PREVENTED_COIN_DAMAGE` | 18 | 17 | 11 |
| `UNRESOLVED_EFFECT_AFTER_NO_DAMAGE` | 15 | 15 | 7 |
| `UNRESOLVED_TRANSFORM_ENERGY_COUNT` | 14 | 14 | 3 |
| `UNRESOLVED_SELF_EXCLUDING_POWER_COPIES` | 12 | 12 | 3 |
| `UNRESOLVED_ENERGY_DRAIN_NO_ENERGY` | 12 | 12 | 1 |
| `UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS` | 9 | 9 | 4 |
| `UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE` | 9 | 9 | 3 |
| `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT` | 8 | 8 | 5 |
| `UNRESOLVED_DARK_PULSE_TIMING` | 8 | 8 | 1 |
| `UNRESOLVED_TIME_TRAVEL_TIMING` | 6 | 6 | 2 |
| `UNRESOLVED_EVADED_EFFECT_COIN` | 6 | 6 | 3 |
| `UNRESOLVED_ATTACK_CHECK_CONFUSION` | 5 | 5 | 3 |
| `UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE` | 5 | 5 | 2 |
| `UNRESOLVED_FOCUS_BAND_TIMING` | 5 | 5 | 2 |
| `UNRESOLVED_SHIFT_COLOR_DURATION` | 5 | 5 | 1 |
| `UNRESOLVED_TRANSFORM_COPIED_POWER` | 4 | 4 | 3 |
| `UNRESOLVED_GROUP_POWER_COIN_ORDER` | 3 | 3 | 2 |
| `UNRESOLVED_DISCARD_ENERGY_TIMING` | 4 | 3 | 2 |
| `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` | 3 | 3 | 2 |
| `UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER` | 3 | 3 | 1 |
| `UNRESOLVED_MIRROR_MOVE_NON_ATTACK` | 3 | 3 | 3 |
| `UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON` | 2 | 2 | 1 |
| `UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER` | 2 | 2 | 1 |
| `UNSUPPORTED_MIRROR_MOVE_ATTACK` | 2 | 2 | 1 |
| `UNRESOLVED_TRANSPARENCY_COIN_ORDER` | 1 | 1 | 1 |
| `UNRESOLVED_COPIED_ATTACK` | 1 | 1 | 1 |
| `UNSUPPORTED_TRANSFORM_COPIED_POWER` | 1 | 1 | 1 |
| `UNRESOLVED_RAINBOW_ENERGY_TYPE` | 1 | 1 | 1 |
| `NO_BENCH` | 1 | 1 | 1 |
| `NO_DAMAGE_COUNTERS` | 1 | 1 | 1 |
| `UNRESOLVED_LEAVE_LOCK_NO_EFFECT` | 1 | 1 | 1 |
| `INSUFFICIENT_CARDS_IN_HAND` | 1 | 1 | 1 |
| `UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE` | 1 | 1 | 1 |

- **決定用の一覧の 7 項目:** D1（LB1）・D2（RD9）・D3（A11）・D4（HC4）・D7（HX1）・D10（CD4）・D13（MM2）の計は 950 件で、残りの 78% です。
- **LB1 の内訳:** 632 件はどれも「トレーナーを使う」操作の拒否で、ポケモンいれかえ 338 件・プラスパワー 290 件・突風 2 件・きずぐすり 2 件です。
- **エンジンの未対応:** `UNSUPPORTED_…` の 3 種類（30 件）は、裁定ではなく実装の不足です。
- **不正な入力:** `NO_BENCH`・`NO_DAMAGE_COUNTERS`・`INSUFFICIENT_CARDS_IN_HAND` の 3 件は、規約による「使えない」で、停止ではありません。

## 5. この記録の限界

- **297 局だけ:** 拒否のなかった 1,847 局で、0.259.0・TR12 で新しい拒否が出ないことは確かめていません。
- **局の流れが変わる:** 拒否がなくなると、そのあとの行動と乱数の使い方が変わります。同じ局の同じ場面を比べた数ではありません（LB1 が増えたのはこのためです）。
- **検証用 AI の選び方での数:** 人の対戦での頻度とは違います。
- **照合を省いた:** 局のあとの check_game・分析・関門を行っていないので、0.254.0 の監査と同じ強さの確かめではありません。
