# 0.262.0 で止まる場面がどれだけ減ったか（0.254.0 の監査で止まった 297 局のやり直し）

2026-12-17。エンジン 0.262.0（コミット `491b08e`）・規約の集合 `CS-KYUURA-PLAY-TR15@1`。

- **比べたもの:** [0.259.0・TR12 のやり直し](play-stop-rerun-v0.259.md)と同じ 297 局（0.254.0 の全デッキの監査で、選んだ行動が拒否された局と、通常の終局でなかった局）を、同じデッキ・席・seed・方策（rules-v12）のまま、やり直しました。
- **簡易の実行:** 局のあとの検査（`check_game`）・関門は行っていません。件数を比べるための実行です。
- **数の意味:** 検証用 AI の選び方での数で、人の対戦での頻度とは違います。規約で局の進み方が変わるので、同じ局でも別の場面に出会います。0.254.0 の監査で拒否のなかった 1,847 局は、やり直していません。
- **数値の一覧:** [同名の JSON](play-stop-rerun-v0.262.json)。証跡は `kyuura-engine-verification-v0.262/tr15-rerun/`（リポジトリの外）。

## 1. 結果

| | 0.254.0・TR8 | 0.259.0・TR12 | 0.262.0・TR15 |
|---|---|---|---|
| 拒否の件数 | 1,412 | 1,215 | 428 |
| 拒否のあった局 | 295 | 215 | 135 |
| 勝敗で終わった局 | 291 | 292 | 293 |
| 受理の上限で終わった局 | 2 | 2 | 1 |
| 進まなくなって終わった局 | 3 | 3 | 3 |

- **0.260.0〜0.262.0 でなくなった停止:** LB1（632 件）・RD9（104 件）・HC4（54 件）は 0 件になりました。
- **進まなくなった 3 局:** 0.254.0・0.259.0 と同じ 3 局です（同じ局面のくり返しの上限）。
- **規約を当てた回数:** `PC-EXTRA-ENERGY-COLORLESS` 65 回、`PC-UP-TO-ZERO-CHOICE` 63 回、`PC-POWER-ZERO-CARDS` 40 回、`PC-LEGEND-BODY-TRAINER-TARGET` 37 回、`PC-LEAVE-KNOCKOUT-ORDER` 29 回、`PC-STATED-CARDS-SHORT` 20 回、`PC-DISCARD-DECK-SHORT` 11 回、ほか 22 回。

## 2. 残っている拒否（428 件・40 種類）

- **未裁定の停止:** 395 件・34 種類。そのうち 160 件（4 種類）は、2026-12-17 に利用者が決めた項目（D3・D7・D10・D13）で、実装はまだです。
- **エンジンの未対応:** 30 件。
- **不正な操作（方策の側の手）:** 3 件。

| コード | 種類 | TR12 | TR15 | 局 | 状態 |
|---|---|---|---|---|---|
| `UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS` | 未裁定の停止 | 62 | 62 | 14 | 決定済み（A11・D3）・未実装 |
| `UNRESOLVED_HYPER_TEXTURE_UNMARKED_TARGET` | 未裁定の停止 | 42 | 42 | 6 | 決定済み（HX1・D7）・未実装 |
| `UNRESOLVED_OPPONENT_POKEMON_COUNTERS` | 未裁定の停止 | 32 | 32 | 12 | 決定済み（CD4・D10）・未実装 |
| `UNRESOLVED_BENCH_DAMAGE_WEAKNESS_RESISTANCE` | 未裁定の停止 | 28 | 31 | 9 |  |
| `UNSUPPORTED_COPIED_ATTACK` | エンジンの未対応 | 27 | 27 | 4 |  |
| `UNRESOLVED_MIRROR_MOVE_ATTACK_CONDITIONS` | 未裁定の停止 | 24 | 24 | 15 | 決定済み（MM2・D13）・未実装 |
| `UNRESOLVED_PREVENTED_EFFECT_COIN` | 未裁定の停止 | 21 | 21 | 8 |  |
| `UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING` | 未裁定の停止 | 19 | 21 | 5 |  |
| `UNRESOLVED_PREVENTED_COIN_DAMAGE` | 未裁定の停止 | 17 | 17 | 11 |  |
| `UNRESOLVED_EFFECT_AFTER_NO_DAMAGE` | 未裁定の停止 | 15 | 14 | 6 |  |
| `UNRESOLVED_TRANSFORM_ENERGY_COUNT` | 未裁定の停止 | 14 | 14 | 3 |  |
| `UNRESOLVED_ENERGY_DRAIN_NO_ENERGY` | 未裁定の停止 | 12 | 12 | 1 |  |
| `UNRESOLVED_SELF_EXCLUDING_POWER_COPIES` | 未裁定の停止 | 12 | 12 | 3 |  |
| `UNRESOLVED_CHANGE_ABSENT_WEAKNESS_RESISTANCE` | 未裁定の停止 | 9 | 9 | 3 |  |
| `UNRESOLVED_DISCARDED_ENERGY_DAMAGE_BONUS` | 未裁定の停止 | 9 | 9 | 4 |  |
| `UNRESOLVED_DARK_PULSE_TIMING` | 未裁定の停止 | 8 | 8 | 1 |  |
| `UNRESOLVED_MIRROR_MOVE_LASTING_EFFECT` | 未裁定の停止 | 8 | 8 | 5 |  |
| `UNRESOLVED_TIME_TRAVEL_TIMING` | 未裁定の停止 | 6 | 7 | 3 |  |
| `UNRESOLVED_EVADED_EFFECT_COIN` | 未裁定の停止 | 6 | 6 | 3 |  |
| `UNRESOLVED_ATTACK_CHECK_CONFUSION` | 未裁定の停止 | 5 | 5 | 3 |  |
| `UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE` | 未裁定の停止 | 5 | 5 | 2 |  |
| `UNRESOLVED_FOCUS_BAND_TIMING` | 未裁定の停止 | 5 | 5 | 2 |  |
| `UNRESOLVED_SHIFT_COLOR_DURATION` | 未裁定の停止 | 5 | 5 | 1 |  |
| `UNRESOLVED_TRANSFORM_COPIED_POWER` | 未裁定の停止 | 4 | 4 | 3 |  |
| `UNRESOLVED_DISCARD_ENERGY_TIMING` | 未裁定の停止 | 3 | 3 | 2 |  |
| `UNRESOLVED_MIRROR_MOVE_NON_ATTACK` | 未裁定の停止 | 3 | 3 | 3 |  |
| `UNRESOLVED_MULTIPLE_DAMAGE_TRIGGERS` | 未裁定の停止 | 3 | 3 | 2 |  |
| `UNRESOLVED_NINJA_TRICK_ATTACK_COIN_ORDER` | 未裁定の停止 | 3 | 3 | 1 |  |
| `UNRESOLVED_NINJA_TRICK_LEAVES_WITH_POKEMON` | 未裁定の停止 | 2 | 3 | 1 |  |
| `UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER` | 未裁定の停止 | 2 | 2 | 1 |  |
| `UNSUPPORTED_MIRROR_MOVE_ATTACK` | エンジンの未対応 | 2 | 2 | 1 |  |
| `INSUFFICIENT_CARDS_IN_HAND` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_BENCH` | 不正な操作 | 1 | 1 | 1 |  |
| `NO_DAMAGE_COUNTERS` | 不正な操作 | 1 | 1 | 1 |  |
| `UNRESOLVED_COPIED_ATTACK` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_FACE_UP_DECK_HIDDEN_TAKE` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_GROUP_POWER_COIN_ORDER` | 未裁定の停止 | 3 | 1 | 1 |  |
| `UNRESOLVED_RAINBOW_ENERGY_TYPE` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNRESOLVED_TRANSPARENCY_COIN_ORDER` | 未裁定の停止 | 1 | 1 | 1 |  |
| `UNSUPPORTED_TRANSFORM_COPIED_POWER` | エンジンの未対応 | 1 | 1 | 1 |  |

## 3. 読み方

- **決定済みの 4 項目を入れたあとの見込み:** 428 件から 160 件を引いて 268 件です。足し引きの値で、やり直した数ではありません（局の進み方が変わると、別の停止に出会います。0.261.0 の RD9 の 44 局では、RD9 がなくなったあと、ほかの停止の件数は 11 件のままでした）。
- **残りの形:** 決定済みの 4 項目のほかは、1 種類あたり 31 件以下の停止が 30 種類並びます。まとめて決められる族は、この一覧では確かめていません。
- **写したワザの未対応（`UNSUPPORTED_COPIED_ATTACK`）:** 27 件・4 局で、規約ではなく実装が要ります。
