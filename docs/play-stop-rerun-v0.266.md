# 0.266.0 で止まる場面がどれだけ減ったか（0.254.0 の監査で止まった 297 局のやり直し）

2026-12-18。エンジン 0.266.0（コミット `14fbf6d`）・規約の集合 `CS-KYUURA-PLAY-TR19@1`。

- **比べたもの:** [0.262.0・TR15 のやり直し](play-stop-rerun-v0.262.md)と同じ 297 局（0.254.0 の全デッキの監査で、選んだ行動が拒否された局と、通常の終局でなかった局）を、同じデッキ・席・seed・方策（rules-v12）のまま、やり直しました。
- **簡易の実行:** 局のあとの検査（`check_game`）・関門は行っていません。件数を比べるための実行です。
- **数の意味:** 検証用 AI の選び方での数で、人の対戦での頻度とは違います。規約で局の進み方が変わるので、同じ局でも別の場面に出会います。0.254.0 の監査で拒否のなかった 1,847 局は、やり直していません。
- **数値の一覧:** [同名の JSON](play-stop-rerun-v0.266.json)。証跡は `kyuura-engine-verification-v0.266/tr19-rerun/`（リポジトリの外）。

## 1. 結果

| | 0.254.0・TR8 | 0.259.0・TR12 | 0.262.0・TR15 | 0.266.0・TR19 |
|---|---|---|---|---|
| 拒否の件数 | 1,412 | 1,215 | 428 | 269 |
| 拒否のあった局 | 295 | 215 | 135 | 92 |
| 勝敗で終わった局 | 291 | 292 | 293 | 293 |
| 受理の上限で終わった局 | 2 | 2 | 1 | 1 |
| 進まなくなって終わった局 | 3 | 3 | 3 | 3 |

- **0.263.0〜0.266.0 でなくなった停止:** A11（62 件）・HX1（42 件）・CD4（32 件）・MM2（24 件）は 0 件になりました。MM2 は、エネルギーの部分だけを入れています。条件をみたさないための停止は、この 297 局では出ませんでした。
- **ふえた停止:** `UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE` が 1 件から 2 件になりました（局の進み方が変わって出会った場面です）。ほかのコードの件数は、0.262.0・TR15 と同じです。
- **進まなくなった 3 局:** 今までと同じ 3 局です（同じ局面のくり返しの上限）。
- **規約を当てた回数:** `PC-EXTRA-ENERGY-COLORLESS` 65 回、`PC-UP-TO-ZERO-CHOICE` 63 回、`PC-HYPER-TEXTURE-UNMARKED` 52 回、`PC-CONFUSION-DAMAGE-AS-ATTACK` 41 回、`PC-POWER-ZERO-CARDS` 39 回、`PC-LEGEND-BODY-TRAINER-TARGET` 37 回、`PC-OPPONENT-POKEMON-COUNTERS-ACTIVE` 34 回、`PC-LEAVE-KNOCKOUT-ORDER` 29 回、ほか 75 回。

## 2. 残っている拒否（269 件・36 種類）

- **未裁定の停止:** 236 件・30 種類。決まっていて実装していない項目はありません（D13 の条件の部分は、この 297 局では 0 件です）。
- **エンジンの未対応:** 30 件。
- **不正な操作（方策の側の手）:** 3 件。

| コード | 種類 | TR15 | TR19 | 局 | 次の決定 |
|---|---|---|---|---|---|
| `UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE` | 未裁定の停止 | 31 | 31 | 9 | 決定用の一覧の E1 |
| `UNSUPPORTED_COPIED_ATTACK` | エンジンの未対応 | 27 | 27 | 4 |  |
| `UNRESOLVED_PREVENTED_EFFECT_COIN` | 未裁定の停止 | 21 | 21 | 8 | 決定用の一覧の E2 |
| `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING` | 未裁定の停止 | 21 | 21 | 5 | 決定用の一覧の E4 |
| `UNRESOLVED_PREVENTED_COIN_DAMAGE` | 未裁定の停止 | 17 | 17 | 11 | 決定用の一覧の E2 |
| `UNRESOLVED_EFFECT_AFTER_NO_DAMAGE` | 未裁定の停止 | 14 | 14 | 6 | 決定用の一覧の E3 |
| `UNRESOLVED_TRANSFORM_ENERGY_COUNT` | 未裁定の停止 | 14 | 14 | 3 | 決定用の一覧の E5 |
| `UNRESOLVED_ENERGY_DRAIN_NO_ENERGY` | 未裁定の停止 | 12 | 12 | 1 | 決定用の一覧の E7 |
| `UNRESOLVED_SELF_EXCLUDING_POWER_COPIES` | 未裁定の停止 | 12 | 12 | 3 | 決定用の一覧の E6 |
| `UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE` | 未裁定の停止 | 9 | 9 | 3 | 決定用の一覧の E9 |
| `UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS` | 未裁定の停止 | 9 | 9 | 4 | 決定用の一覧の E8 |
| `UNRESOLVED_DARK_PULSE_TIMING` | 未裁定の停止 | 8 | 8 | 1 |  |
| `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT` | 未裁定の停止 | 8 | 8 | 5 | 決定用の一覧の E10 |
| `UNRESOLVED_TIME_TRAVEL_TIMING` | 未裁定の停止 | 7 | 7 | 3 |  |
| `UNRESOLVED_EVADED_EFFECT_COIN` | 未裁定の停止 | 6 | 6 | 3 | 決定用の一覧の E2 |
| `UNRESOLVED_ATTACK_CHECK_CONFUSION` | 未裁定の停止 | 5 | 5 | 3 |  |
| `UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE` | 未裁定の停止 | 5 | 5 | 2 |  |
| `UNRESOLVED_FOCUS_BAND_TIMING` | 未裁定の停止 | 5 | 5 | 2 |  |
| `UNRESOLVED_SHIFT_COLOR_DURATION` | 未裁定の停止 | 5 | 5 | 1 |  |
| `UNRESOLVED_TRANSFORM_COPIED_POWER` | 未裁定の停止 | 4 | 4 | 3 |  |
| `UNRESOLVED_DISCARD_ENERGY_TIMING` | 未裁定の停止 | 3 | 3 | 2 |  |
| `UNRESOLVED_MIRROR_MOVE_NON_ATTACK` | 未裁定の停止 | 3 | 3 | 3 |  |
| `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` | 未裁定の停止 | 3 | 3 | 2 |  |
| `UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER` | 未裁定の停止 | 3 | 3 | 1 |  |
| `UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON` | 未裁定の停止 | 3 | 3 | 1 |  |
| `UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE` | 未裁定の停止 | 1 | 2 | 2 |  |
| `UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER` | 未裁定の停止 | 2 | 2 | 1 |  |
| `UNSUPPORTED_MIRROR_MOVE_ATTACK` | エンジンの未対応 | 2 | 2 | 1 |  |
| `INSUFFICIENT_CARDS_IN_HAND` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_BENCH` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_DAMAGE_COUNTERS` | 不正な操作 | 1 | 1 | 1 |  |
| `UNRESOLVED_COPIED_ATTACK` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_GROUP_POWER_COIN_ORDER` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_RAINBOW_ENERGY_TYPE` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_TRANSPARENCY_COIN_ORDER` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNSUPPORTED_TRANSFORM_COPIED_POWER` | エンジンの未対応 | 1 | 1 | 1 |  |

## 3. 読み方

- **次の決定:** 件数の多い 12 種類（174 件。未裁定の停止の 74%）を、[決定用の一覧](play-stop-decision-sheet-v0.266.md)にまとめました。
- **写したワザの未対応（`UNSUPPORTED_COPIED_ATTACK`）:** 27 件・4 局で、規約ではなく実装が要ります。
- **見込みとの差:** 0.262.0 のやり直しでは、決定済みの 4 項目を入れたあとを 268 件と見込んでいました（足し引きの値）。やり直した数は 269 件です。
