# 0.272.0 で止まる場面がどれだけ減ったか（0.254.0 の監査で止まった 297 局のやり直し）

2026-12-19。エンジン 0.272.0（コミット `8829b9d`。`main` の `3338299` と内容は同じ）・規約の集合 `CS-KYUURA-PLAY-TR25@1`。

- **比べたもの:** [0.266.0・TR19 のやり直し](play-stop-rerun-v0.266.md)と同じ 297 局（0.254.0 の全デッキの監査で、選んだ行動が拒否された局と、通常の終局でなかった局）を、同じデッキ・席・seed・方策（rules-v12）のまま、やり直しました。
- **簡易の実行:** 局のあとの検査（`check_game`）・関門は行っていません。件数を比べるための実行です。
- **数の意味:** 検証用 AI の選び方での数で、人の対戦での頻度とは違います。規約で局の進み方が変わるので、同じ局でも別の場面に出会います。0.254.0 の監査で拒否のなかった 1,847 局は、やり直していません。
- **数値の一覧:** [同名の JSON](play-stop-rerun-v0.272.json)。証跡は `kyuura-engine-verification-v0.272/tr25-rerun/`（リポジトリの外）。

## 1. 結果

| | 0.254.0・TR8 | 0.259.0・TR12 | 0.262.0・TR15 | 0.266.0・TR19 | 0.272.0・TR25 |
|---|---|---|---|---|---|
| 拒否の件数 | 1,412 | 1,215 | 428 | 269 | 172 |
| 拒否のあった局 | 295 | 215 | 135 | 92 | 58 |
| 勝敗で終わった局 | 291 | 292 | 293 | 293 | 293 |
| 受理の上限で終わった局 | 2 | 2 | 1 | 1 | 1 |
| 進まなくなって終わった局 | 3 | 3 | 3 | 3 | 3 |

- **0.267.0〜0.272.0 でなくなった停止:** JS1（31 件）・HC3（21 件）・v0.4b（17 件）・DF1（12 件）・PG1（9 件）・T19b の残り（6 件）は 0 件になりました（合わせて 96 件）。
- **変わった停止:** `UNRESOLVED_DARK_PULSE_TIMING`（DP1）が 8 件・1 局から 7 件・2 局になりました。DF1 で止まらなくなった局で 1 件ふえ、もとの局で 2 件へりました（局の進み方が変わったためとみています。もとの局でへった理由は、局ごとには確かめていません）。ほかのコードの件数は、0.266.0・TR19 と同じです。
- **勝敗で終わらなかった 4 局:** 今までと同じ 4 局です（受理の上限 1 局、同じ局面のくり返しの上限 3 局）。
- **規約を当てた回数:** 合わせて 522 回です。0.267.0〜0.272.0 で入れた規約は、`PC-BENCH-DAMAGE-WEAKNESS-RESISTANCE-NOT-APPLIED` 28 回、`PC-ABSENT-WEAKNESS-RESISTANCE-UNCHANGED` 21 回、`PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED` 16 回、`PC-SELF-EXCLUDING-POWER-ONE-WORKS` 11 回、`PC-PREVENTED-COIN-DAMAGE-FLIPPED` 10 回、`PC-EVADED-EFFECT-COIN-FLIPPED` 1 回です。記録の項目の並びによらない数え方で数えたので、0.266.0 までの文書の回数とは、数え方が違います。

## 2. 残っている拒否（172 件・30 種類）

- **未裁定の停止:** 139 件・24 種類。決まっていて実装していない項目は、この 297 局にはありません（E2・E6 の、監査の対局で出ていない箇所は、0 件です）。
- **エンジンの未対応:** 30 件・3 種類。
- **不正な操作（方策の側の手）:** 3 件・3 種類。

| コード | 種類 | TR19 | TR25 | 局 | 次の決定 |
|---|---|---|---|---|---|
| `UNSUPPORTED_COPIED_ATTACK` | エンジンの未対応 | 27 | 27 | 4 |  |
| `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING` | 未裁定の停止 | 21 | 21 | 5 | 0.266.0 の一覧の E4 |
| `UNRESOLVED_EFFECT_AFTER_NO_DAMAGE` | 未裁定の停止 | 14 | 14 | 6 | 0.266.0 の一覧の E3 |
| `UNRESOLVED_TRANSFORM_ENERGY_COUNT` | 未裁定の停止 | 14 | 14 | 3 | 0.266.0 の一覧の E5 |
| `UNRESOLVED_ENERGY_DRAIN_NO_ENERGY` | 未裁定の停止 | 12 | 12 | 1 | 0.266.0 の一覧の E7 |
| `UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS` | 未裁定の停止 | 9 | 9 | 4 | 0.266.0 の一覧の E8 |
| `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT` | 未裁定の停止 | 8 | 8 | 5 | 0.266.0 の一覧の E10 |
| `UNRESOLVED_DARK_PULSE_TIMING` | 未裁定の停止 | 8 | 7 | 2 | F1 |
| `UNRESOLVED_TIME_TRAVEL_TIMING` | 未裁定の停止 | 7 | 7 | 3 | F2 |
| `UNRESOLVED_ATTACK_CHECK_CONFUSION` | 未裁定の停止 | 5 | 5 | 3 | F5 |
| `UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE` | 未裁定の停止 | 5 | 5 | 2 | F4 |
| `UNRESOLVED_FOCUS_BAND_TIMING` | 未裁定の停止 | 5 | 5 | 2 | F2 |
| `UNRESOLVED_SHIFT_COLOR_DURATION` | 未裁定の停止 | 5 | 5 | 1 | F3 |
| `UNRESOLVED_TRANSFORM_COPIED_POWER` | 未裁定の停止 | 4 | 4 | 3 | 見送り（4 章） |
| `UNRESOLVED_DISCARD_ENERGY_TIMING` | 未裁定の停止 | 3 | 3 | 2 | F7 |
| `UNRESOLVED_MIRROR_MOVE_NON_ATTACK` | 未裁定の停止 | 3 | 3 | 3 | F6 |
| `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` | 未裁定の停止 | 3 | 3 | 2 | F10 |
| `UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER` | 未裁定の停止 | 3 | 3 | 1 | F8 |
| `UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON` | 未裁定の停止 | 3 | 3 | 1 | F9 |
| `UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE` | 未裁定の停止 | 2 | 2 | 2 | F11 |
| `UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER` | 未裁定の停止 | 2 | 2 | 1 | F10 |
| `UNSUPPORTED_MIRROR_MOVE_ATTACK` | エンジンの未対応 | 2 | 2 | 1 |  |
| `INSUFFICIENT_CARDS_IN_HAND` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_BENCH` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_DAMAGE_COUNTERS` | 不正な操作 | 1 | 1 | 1 |  |
| `UNRESOLVED_COPIED_ATTACK` | 未裁定の停止 | 1 | 1 | 1 | 見送り（4 章） |
| `UNRESOLVED_GROUP_POWER_COIN_ORDER` | 未裁定の停止 | 1 | 1 | 1 | 見送り（4 章） |
| `UNRESOLVED_RAINBOW_ENERGY_TYPE` | 未裁定の停止 | 1 | 1 | 1 | 見送り（4 章） |
| `UNRESOLVED_TRANSPARENCY_COIN_ORDER` | 未裁定の停止 | 1 | 1 | 1 | F10 |
| `UNSUPPORTED_TRANSFORM_COPIED_POWER` | エンジンの未対応 | 1 | 1 | 1 |  |

## 3. 読み方

- **次の決定:** 未裁定の停止 139 件のうち、78 件（6 種類）は [0.266.0 の一覧](play-stop-decision-sheet-v0.266.md)の E3・E4・E5・E7・E8・E10 で、まだ決まっていません。残りの 61 件（18 種類）を、[0.272.0 の一覧](play-stop-decision-sheet-v0.272.md)にまとめました。
- **写したワザの未対応（`UNSUPPORTED_COPIED_ATTACK`）:** 27 件・4 局で、規約ではなく実装が要ります。残っている拒否の中で、件数がいちばん多いコードです。
- **足し引きとの差:** 0.266.0 の 269 件から、入れた 6 種類の 96 件を引くと 173 件です。やり直した数は 172 件で、差の 1 件は DP1 です。
